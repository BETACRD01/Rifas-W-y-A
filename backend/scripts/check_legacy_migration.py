"""Verifica migración 0.1 → 0.2 en una base PostgreSQL temporal, sin tocar datos reales."""

import os
import subprocess
import sys
import uuid
from pathlib import Path

import psycopg
from psycopg import sql

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
from django.conf import settings

SEED = """
import django
django.setup()
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
apps = MigrationExecutor(connection).loader.project_state([("billing", "0001_initial")]).apps
User = apps.get_model("accounts", "User")
Issuer = apps.get_model("billing", "Issuer")
Series = apps.get_model("billing", "Series")
Document = apps.get_model("billing", "Document")
Record = apps.get_model("billing", "IdempotencyRecord")
issuer = Issuer.objects.create(pk=1, legal_name="HISTORICO SINTETICO", tax_id="0000000000000", address="TEST")
series = Series.objects.create(issuer=issuer, environment="SIMULATION", establishment="001", point="001", next_number=3)
for number in (1, 2):
    user = User.objects.create(username=f"legacy-{number}")
    document = Document.objects.create(creator=user, issuer=issuer, series=series, environment="SIMULATION", origin_reference=f"old-order-{number}", buyer={"name":"SINTETICO"}, issuer_snapshot={"legal_name":"HISTORICO SINTETICO"}, lines=[], subtotal="10.00", discount="0.00", tax="0.00", total="10.00", stage="SIMULATED", sequence=number)
    Record.objects.create(actor=user, operation="create", key="same-key", payload_hash="0"*64, document=document)
assert Record.objects.count() == 2
"""
VERIFY = """
import django
django.setup()
from billing.models import Issuer, Series, Document, IdempotencyRecord
from platforms.models import Platform, Membership
legacy = Platform.objects.get(code="legacy-import")
assert legacy.active is False
assert Membership.objects.count() == 0
assert Document.objects.count() == 2
for doc in Document.objects.all():
    assert doc.platform_id == legacy.pk
    assert str(doc.total) == "10.00"
    assert doc.stage == "SIMULATED" and doc.fiscal_status == "NOT_SENT"
    assert doc.issuer_snapshot == {"legal_name":"HISTORICO SINTETICO"}
assert sorted(Document.objects.values_list("sequence", flat=True)) == [1,2]
assert Series.objects.get().next_number == 3
records = list(IdempotencyRecord.objects.all())
assert len(records) == 2 and len({x.key for x in records}) == 2
assert all(x.key.startswith(f"legacy:{x.actor_id}:") and x.platform_id == legacy.pk for x in records)
second = Issuer.objects.create(legal_name="SEGUNDO SINTETICO", tax_id="0000000000001", address="TEST")
assert second.pk > 1
print("OK: migración preserva 2 comprobantes, importes, estados, secuenciales y claves históricas; legado aislado sin membresías; segundo emisor autoincremental.")
"""


def main():
    name = "invoicing_migration_" + uuid.uuid4().hex[:12]
    config = settings.DATABASES["default"]
    env = {**os.environ, "PGDATABASE": name}
    connect = dict(
        dbname="postgres",
        host=config["HOST"],
        port=config["PORT"],
        user=config["USER"],
        password=config["PASSWORD"],
        autocommit=True,
    )
    with psycopg.connect(**connect) as maintenance:
        maintenance.execute(sql.SQL("CREATE DATABASE {} ").format(sql.Identifier(name)))
        try:
            commands = [
                [sys.executable, "manage.py", "migrate", "billing", "0001", "--noinput"],
                [sys.executable, "-c", SEED],
                [sys.executable, "manage.py", "migrate", "--noinput"],
                [sys.executable, "-c", VERIFY],
            ]
            for command in commands:
                result = subprocess.run(command, env=env, capture_output=True, text=True)
                if result.returncode:
                    print(result.stdout)
                    print(result.stderr)
                    raise SystemExit("Falló la comprobación de migración en la base temporal.")
                if command[-1] == VERIFY:
                    print(result.stdout.strip())
        finally:
            maintenance.execute(
                "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = %s AND pid <> pg_backend_pid()",
                (name,),
            )
            maintenance.execute(sql.SQL("DROP DATABASE {} ").format(sql.Identifier(name)))


if __name__ == "__main__":
    main()
