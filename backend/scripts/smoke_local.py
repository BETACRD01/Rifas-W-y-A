"""Prueba local HTTP + Redis + Celery real. Solo datos sintéticos; no SRI."""

import json
import os
import secrets
import socket
import subprocess
import time
import uuid
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
# Permite invocar este archivo desde la carpeta backend.
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import django

django.setup()


BASE = "http://127.0.0.1:8017/api/v1"
PLATFORM_ID = None


def request(method, path, data=None, token=None, key=None):
    headers = {"Content-Type": "application/json"}
    if PLATFORM_ID:
        headers["X-Platform-ID"] = PLATFORM_ID
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if key:
        headers["Idempotency-Key"] = key
    req = Request(
        BASE + path,
        data=json.dumps(data).encode() if data is not None else None,
        headers=headers,
        method=method,
    )
    with urlopen(req, timeout=5) as response:
        return response.status, json.load(response)


def main():
    global PLATFORM_ID
    from django.contrib.auth import get_user_model
    from django.core.management import call_command

    from outbox.models import Event
    from platforms.models import Platform

    with socket.socket() as probe:
        try:
            probe.bind(("127.0.0.1", 8017))
        except OSError as exc:
            raise SystemExit(
                "El puerto 8017 está ocupado; detenga la API antes de ejecutar el smoke."
            ) from exc
    username = f"smoke-{uuid.uuid4().hex[:12]}"
    password = secrets.token_urlsafe(24)
    call_command(
        "bootstrap_simulation", username=username, platform=username, enable_issue=True, verbosity=0
    )
    PLATFORM_ID = str(Platform.objects.get(code=username).pk)
    user = get_user_model().objects.get(username=username)
    user.set_password(password)
    user.save(update_fields=["password"])
    state = Path.home() / ".local/share/rifas-wya"
    log_path = state / "smoke-processes.log"
    python = sys.executable
    processes = []
    try:
        with log_path.open("a") as log:
            processes.append(
                subprocess.Popen(
                    [
                        python,
                        "-m",
                        "celery",
                        "-A",
                        "config",
                        "worker",
                        "--pool=solo",
                        "--concurrency=1",
                        "--loglevel=WARNING",
                        "--without-gossip",
                        "--without-mingle",
                        "--without-heartbeat",
                    ],
                    stdout=log,
                    stderr=log,
                )
            )
            processes.append(
                subprocess.Popen(
                    [python, "manage.py", "runserver", "127.0.0.1:8017", "--noreload"],
                    stdout=log,
                    stderr=log,
                )
            )
            for _ in range(50):
                try:
                    status, login = request(
                        "POST", "/auth/token/", {"username": username, "password": password}
                    )
                    break
                except URLError:
                    time.sleep(0.1)
            else:
                raise RuntimeError("No arrancó el servidor HTTP local.")
            assert status == 200
            token = login["access"]
            _, catalog = request("GET", "/billing/series/", token=token)
            series_id = catalog["results"][0]["id"]
            body = {
                "origin_reference": username,
                "series_id": series_id,
                "currency": "USD",
                "buyer": {
                    "identification_type": "TEST",
                    "identification": "TEST",
                    "name": "Comprador sintético",
                    "email": "smoke@example.invalid",
                    "address": "TEST",
                },
                "lines": [
                    {
                        "code": "DEMO",
                        "description": "Prueba real del worker, sin emisión SRI",
                        "quantity": "1.000000",
                        "unit_price": "7.250000",
                        "discount": "0.00",
                        "tax_code": "DEMO_ZERO",
                    }
                ],
            }
            status, draft = request("POST", "/billing/documents/", body, token, "create")
            assert status == 201
            status, replay = request("POST", "/billing/documents/", body, token, "create")
            assert status == 200 and replay["id"] == draft["id"]
            path = f"/billing/documents/{draft['id']}/"
            _, validated = request("POST", path + "validate/", {"version": draft["version"]}, token)
            status, queued = request(
                "POST", path + "issue/", {"version": validated["version"]}, token, "issue"
            )
            assert status == 202
            for _ in range(100):
                _, result = request("GET", path, token=token)
                if result["stage"] == "SIMULATED":
                    break
                time.sleep(0.1)
            else:
                raise RuntimeError("El worker no procesó el evento a tiempo.")
            assert result["fiscal_status"] == "NOT_SENT"
            assert result["total"] == "7.25"
            event = Event.objects.get(document_id=draft["id"])
            assert event.processed_at and event.attempts == 1
            print(
                "OK: HTTP/JWT → borrador → repetición idempotente → validación → cola Redis → worker Celery real → SIMULATED/NOT_SENT. Total 7.25; un evento procesado."
            )
    finally:
        for process in reversed(processes):
            process.terminate()
        for process in processes:
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        # El usuario efímero queda desactivado. Documento sintético conservado para auditoría.
        user.is_active = False
        user.set_unusable_password()
        user.save(update_fields=["is_active", "password"])


if __name__ == "__main__":
    main()
