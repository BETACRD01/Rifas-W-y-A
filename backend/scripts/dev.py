"""Servicios de desarrollo aislados para macOS/Linux; no instala software del sistema."""

import argparse
import os
import secrets
import shutil
import subprocess
from pathlib import Path

STATE = Path.home() / ".local/share/rifas-wya"
KEYS = Path.home() / ".config/rifas-wya"


def command(binary):
    configured = os.getenv("RIFAS_PG_BIN")
    candidate = Path(configured or "/opt/homebrew/opt/postgresql@17/bin") / binary
    if binary in {"pg_ctl", "initdb", "psql", "createdb"} and candidate.exists():
        return str(candidate)
    result = shutil.which(binary)
    if not result:
        raise SystemExit(f"Falta {binary}. Instale PostgreSQL 17 y Redis o configure RIFAS_PG_BIN.")
    return result


def run(binary, *args, check=True, **kwargs):
    return subprocess.run([command(binary), *map(str, args)], check=check, **kwargs)


def keys():
    KEYS.mkdir(mode=0o700, parents=True, exist_ok=True)
    for name in ("django-secret-key", "jwt-signing-key"):
        path = KEYS / name
        try:
            fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            continue
        with os.fdopen(fd, "w") as file:
            file.write(secrets.token_urlsafe(64))
    print("Claves locales disponibles fuera del repositorio; no se muestran.")


def start():
    STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    STATE.chmod(0o700)
    keys()
    data = STATE / "postgres"
    if not (data / "PG_VERSION").exists():
        run("initdb", "-D", data, "-A", "trust", "--no-locale", "-E", "UTF8")
    status = run("pg_ctl", "-D", data, "status", check=False, capture_output=True)
    if status.returncode != 0:
        # Trust solo dentro de socket Unix en carpeta privada; no se abre TCP PostgreSQL.
        options = f"-k '{STATE}' -p 55439 -h ''"
        run("pg_ctl", "-D", data, "-l", STATE / "postgres.log", "-o", options, "start")
    existing = run(
        "psql",
        "-h",
        STATE,
        "-p",
        "55439",
        "-d",
        "postgres",
        "-At",
        "-c",
        "SELECT 1 FROM pg_database WHERE datname='rifas_wya'",
        capture_output=True,
        text=True,
    )
    if existing.stdout.strip() != "1":
        run("createdb", "-h", STATE, "-p", "55439", "rifas_wya")
    redis = run("redis-cli", "-s", STATE / "redis.sock", "ping", check=False, capture_output=True)
    if redis.returncode != 0:
        run(
            "redis-server",
            "--port",
            "0",
            "--unixsocket",
            STATE / "redis.sock",
            "--unixsocketperm",
            "700",
            "--daemonize",
            "yes",
            "--pidfile",
            STATE / "redis.pid",
            "--logfile",
            STATE / "redis.log",
            "--dir",
            STATE,
            "--save",
            "",
            "--appendonly",
            "no",
        )
    print(
        "Servicios aislados listos. PostgreSQL y Redis usan sockets privados, sin puertos de red."
    )


def stop():
    if (STATE / "redis.sock").exists():
        run(
            "redis-cli",
            "-s",
            STATE / "redis.sock",
            "shutdown",
            "nosave",
            check=False,
            capture_output=True,
        )
    if (STATE / "postgres/PG_VERSION").exists():
        run("pg_ctl", "-D", STATE / "postgres", "-m", "fast", "stop", check=False)
    print("Servicios de este proyecto detenidos; datos conservados.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["start", "stop", "keys"])
    args = parser.parse_args()
    {"start": start, "stop": stop, "keys": keys}[args.action]()
