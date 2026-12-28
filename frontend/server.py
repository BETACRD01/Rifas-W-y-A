"""Servidor de demostración de rifas: cliente HTTP del proveedor de facturación externo."""

import argparse
import base64
import hashlib
import json
import os
import re
import secrets
import signal
import stat
import threading
import time
from decimal import Decimal, InvalidOperation
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import Request, urlopen

API = (
    os.environ.get("DEMO_API_BASE_URL", "https://facturacionsri.duckdns.org/api/v1/").rstrip("/")
    + "/"
)
DESCRIPTION = "COMPRA DE BOLETOS DE EJEMPLO - SIN VALIDEZ TRIBUTARIA"
UUID = r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}"


class Api:
    def __init__(self, config, credential_path=None):
        self.config, self.token, self.token_time = config, None, 0
        self.credential_path = credential_path
        self.refresh_token = config.get("refresh_token")
        self.lock = threading.RLock()
        self.nonce = secrets.token_urlsafe(32)
        self.session = None

    def authenticate(self):
        # Renovar JWT evita repetir el inicio de sesión en cada renovación de acceso.
        for refresh in [True, False] if self.refresh_token else [False]:
            payload = (
                {"refresh": self.refresh_token}
                if refresh
                else {"username": self.config["username"], "password": self.config["password"]}
            )
            request = Request(
                API + ("auth/token/refresh/" if refresh else "auth/token/"),
                data=json.dumps(payload).encode(),
                headers={
                    "Content-Type": "application/json",
                    **({"X-Forwarded-Proto": "https"} if os.getenv("DEMO_PUBLIC_ORIGIN") else {}),
                },
                method="POST",
            )
            try:
                with urlopen(
                    request, timeout=60 if os.getenv("DEMO_PUBLIC_ORIGIN") else 10
                ) as response:
                    result = json.load(response)
            except HTTPError as error:
                if refresh and error.code == 401:
                    self.refresh_token = None
                    continue
                raise
            self.token = result["access"]
            self.refresh_token = result.get("refresh", self.refresh_token)
            self.token_time = time.monotonic()
            if self.credential_path and self.refresh_token:
                config = {**self.config, "refresh_token": self.refresh_token}
                temporary = self.credential_path.with_name(".demo-" + secrets.token_hex(8))
                fd = os.open(temporary, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
                try:
                    with os.fdopen(fd, "w") as stream:
                        json.dump(config, stream)
                    temporary.replace(self.credential_path)
                finally:
                    temporary.unlink(missing_ok=True)
                self.config = config
            return

    def request(self, method, path, body=None, key=None):
        with self.lock:
            for attempt in range(2):
                if self.token is None or time.monotonic() - self.token_time > 240:
                    self.authenticate()
                headers = {
                    **({"X-Forwarded-Proto": "https"} if os.getenv("DEMO_PUBLIC_ORIGIN") else {}),
                    "Authorization": "Bearer " + self.token,
                    "X-Platform-ID": self.config["platform_id"],
                }
                if body is not None:
                    headers["Content-Type"] = "application/json"
                if key:
                    headers["Idempotency-Key"] = key
                request = Request(
                    API + path,
                    data=json.dumps(body).encode() if body is not None else None,
                    headers=headers,
                    method=method,
                )
                try:
                    with urlopen(request, timeout=20) as response:
                        data = response.read(5_000_001)
                        if len(data) > 5_000_000:
                            raise ValueError("Respuesta demasiado grande")
                        return response.status, dict(response.headers), data
                except HTTPError as error:
                    if error.code == 401 and attempt == 0:
                        self.token = None
                        continue
                    return error.code, dict(error.headers), error.read(100_000)

    def bootstrap(self):
        if self.session:
            return self.session

        def get(path):
            status, _, data = self.request("GET", path)
            if status != 200:
                raise ValueError("No se pudo consultar la integración")
            return json.loads(data)

        issuer_id = self.config["issuer_id"]
        series = [
            row
            for row in get("billing/series/")["results"]
            if row["issuer_id"] == issuer_id and row["environment"] == "SRI_TEST"
        ]
        taxes = [
            row
            for row in get("billing/issuer-taxes/")["results"]
            if row["issuer_id"] == issuer_id and row["code"] == "IVA15_TEST"
        ]
        if len(series) != 1 or len(taxes) != 1:
            raise ValueError("Se requiere una serie y tarifa de pruebas explícitas")
        self.session = {
            "nonce": self.nonce,
            "environment": "SRI_TEST",
            "series_id": series[0]["id"],
            "establishment": series[0]["establishment"],
            "point": series[0]["point"],
            "tax_code": taxes[0]["code"],
            "tax_rate": taxes[0]["rate"],
        }
        return self.session


def make_handler(api, html_path, port):
    html = html_path.read_bytes()
    script = re.search(rb"<script>([\s\S]*?)</script>", html).group(1)
    script_hash = base64.b64encode(hashlib.sha256(script).digest()).decode()
    origins = {f"http://127.0.0.1:{port}", f"http://localhost:{port}"}
    hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
    public_origin = os.environ.get("DEMO_PUBLIC_ORIGIN", "")
    if public_origin:
        parsed_origin = urlsplit(public_origin)
        if (
            parsed_origin.scheme != "https"
            or not parsed_origin.netloc
            or parsed_origin.path
            or parsed_origin.query
            or parsed_origin.fragment
        ):
            raise ValueError("DEMO_PUBLIC_ORIGIN debe ser un origen HTTPS exacto.")
        origins.add(public_origin)

    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(20)

        def log_message(self, *args):
            pass

        def reply(self, status, data, mime="application/json", filename=None):
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header(
                "Content-Security-Policy",
                f"default-src 'none'; style-src 'unsafe-inline'; script-src 'sha256-{script_hash}'; connect-src 'self'; img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
            )
            if filename:
                self.send_header("Content-Disposition", 'attachment; filename="' + filename + '"')
            self.end_headers()
            self.wfile.write(data)

        def error(self, status, message):
            self.reply(status, json.dumps({"message": message}).encode())

        def handle_request(self):
            if (
                self.headers.get("Host") not in hosts
                or self.headers.get("Origin", next(iter(origins))) not in origins
            ):
                return self.error(403, "Origen no autorizado.")
            parsed = urlsplit(self.path)
            if self.command == "GET" and parsed.path in {"/", "/compra_boletos.html"}:
                return self.reply(200, html, "text/html; charset=utf-8")
            if self.command == "GET" and parsed.path == "/demo/session":
                return self.reply(200, json.dumps(api.bootstrap()).encode())
            if self.headers.get("X-Demo-Session") != api.nonce:
                return self.error(403, "Abre la demo local para iniciar la sesión.")
            match = re.fullmatch(
                r"/bridge/(documents/)(?:((?:"
                + UUID
                + r"))/((?:validate|issue|reconcile)/|files/(?:xml|ride|authorization|bundle)/)?)?",
                parsed.path,
            )
            if not match:
                return self.error(404, "Ruta no disponible en esta demo.")
            identifier, suffix = match.group(2), match.group(3) or ""
            valid = (self.command == "GET" and (not suffix or suffix.startswith("files/"))) or (
                self.command == "POST"
                and (
                    (not identifier and not suffix)
                    or suffix in {"validate/", "issue/", "reconcile/"}
                )
            )
            if not valid:
                return self.error(405, "Operación no permitida.")
            path = "billing/" + parsed.path.removeprefix("/bridge/")
            if parsed.query:
                query = parse_qs(parsed.query)
                if (
                    identifier
                    or set(query) != {"origin_reference"}
                    or len(query["origin_reference"]) != 1
                    or not re.fullmatch(r"BOLETOS-[0-9a-f-]{36}", query["origin_reference"][0])
                ):
                    return self.error(400, "Consulta inválida.")
                path += "?" + urlencode({"origin_reference": query["origin_reference"][0]})
            body = None
            if self.command == "POST":
                length = int(self.headers.get("Content-Length", "0"))
                if (
                    not 0 < length <= 65536
                    or self.headers.get("Content-Type", "").split(";")[0] != "application/json"
                ):
                    return self.error(400, "Se requiere JSON de tamaño limitado.")
                body = json.loads(self.rfile.read(length))
                if not identifier:
                    config = api.bootstrap()
                    lines = body.get("lines", [])
                    if (
                        body.get("series_id") != config["series_id"]
                        or body.get("currency") != "USD"
                        or body.get("payment_method") != "01"
                        or len(lines) != 1
                    ):
                        return self.error(
                            400,
                            "La demo solo admite la serie de pruebas y una línea de boletos.",
                        )
                    line = lines[0]
                    quantity = Decimal(line["quantity"])
                    if (
                        line.get("code") != "BOLETO-DEMO"
                        or line.get("description") != DESCRIPTION
                        or line.get("tax_code") != config["tax_code"]
                        or Decimal(line["unit_price"]) != 1
                        or Decimal(line["discount"]) != 0
                        or not quantity.is_finite()
                        or not 1 <= quantity <= 10
                        or quantity != quantity.to_integral_value()
                    ):
                        return self.error(
                            400,
                            "La demo admite de 1 a 10 boletos de USD 1,00, más el IVA de prueba.",
                        )
            key = self.headers.get("Idempotency-Key")
            if key and not re.fullmatch(r"[A-Za-z0-9_.:-]{1,100}", key):
                return self.error(400, "Clave de idempotencia inválida.")
            code, headers, data = api.request(self.command, path, body, key)
            filename = (
                {
                    "ride/": "factura-boletos-prueba.pdf",
                    "xml/": "factura-boletos-prueba.xml",
                    "bundle/": "factura-boletos-prueba.zip",
                    "authorization/": "autorizacion-boletos-prueba.xml",
                }.get(suffix.removeprefix("files/"))
                if code == 200 and suffix.startswith("files/")
                else None
            )
            self.reply(code, data, headers.get("Content-Type", "application/json"), filename)

        def do_GET(self):
            try:
                self.handle_request()
            except (BrokenPipeError, ConnectionResetError):
                pass
            except (OSError, ValueError, KeyError, TypeError, AttributeError, InvalidOperation):
                self.error(
                    503,
                    "El servicio de facturación local no está disponible o la configuración de pruebas requiere revisión.",
                )

        do_POST = do_GET

        def do_OPTIONS(self):
            self.error(405, "Esta demo no admite acceso desde otro origen.")

    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8020)
    options = parser.parse_args()
    credential_path = Path(
        os.environ.get(
            "DEMO_CREDENTIAL_FILE", str(Path.home() / ".config/rifas-wya-app/invoicing-demo.json")
        )
    )
    info = credential_path.stat()
    if (
        credential_path.is_symlink()
        or info.st_uid != os.getuid()
        or stat.S_IMODE(info.st_mode) & 0o077
    ):
        raise SystemExit("La credencial externa debe ser propia y privada (600).")
    api = Api(json.loads(credential_path.read_text()), credential_path=credential_path)

    def stop(signum, frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, stop)
    for _ in range(50):
        try:
            api.bootstrap()
            break
        except OSError:
            time.sleep(2)
    else:
        raise SystemExit("No se pudo conectar con la API local de pruebas.")
    server = ThreadingHTTPServer(
        ("127.0.0.1", options.port),
        make_handler(api, Path(__file__).with_name("index.html"), options.port),
    )
    print(
        f"Demo de compra de boletos: http://127.0.0.1:{options.port} | Solo SRI_TEST. Ctrl+C para detener.",
        flush=True,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
