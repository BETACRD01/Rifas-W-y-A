import hashlib
import json
import re

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from rest_framework.exceptions import ValidationError

from audit.models import AuditEvent
from common.exceptions import Conflict, NotConfigured
from outbox.models import Event

from .calculations import calculate
from .models import Document, IdempotencyRecord, Series


def audit(actor, document, action, request_id="", **metadata):
    AuditEvent.objects.create(
        actor=actor, document=document, action=action, request_id=request_id, metadata=metadata
    )


def lock_actor(actor):
    # Primer escalón conservador: serializar mutaciones por actor evita carreras de idempotencia.
    get_user_model().objects.select_for_update().get(pk=actor.pk)


def key_value(key):
    if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,100}", key):
        raise ValidationError(
            {
                "Idempotency-Key": "Use de 1 a 100 caracteres alfanuméricos, punto, guion, dos puntos o guion bajo."
            }
        )
    return key


def fingerprint(data):
    payload = json.dumps(data, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(payload.encode()).hexdigest()


def replay(actor, operation, key, digest):
    record = (
        IdempotencyRecord.objects.filter(actor=actor, operation=operation, key=key)
        .select_related("document")
        .first()
    )
    if record and record.payload_hash != digest:
        raise Conflict("La clave de idempotencia ya se utilizó con otro contenido.")
    return record.document if record else None


def remember(actor, operation, key, digest, document):
    IdempotencyRecord.objects.create(
        actor=actor, operation=operation, key=key, payload_hash=digest, document=document
    )


@transaction.atomic
def create_draft(actor, data, key, request_id=""):
    key = key_value(key)
    digest = fingerprint(data)
    lock_actor(actor)
    previous = replay(actor, "create", key, digest)
    if previous:
        return previous, False
    try:
        series = Series.objects.select_related("issuer").get(pk=data["series_id"])
    except Series.DoesNotExist as exc:
        raise ValidationError({"series_id": "Serie no configurada."}) from exc
    issuer = series.issuer
    if series.environment != issuer.environment or series.document_type != "01":
        raise ValidationError({"series_id": "Serie y emisor incompatibles."})
    if issuer.environment != "SIMULATION":
        raise NotConfigured()
    values = calculate(data["lines"])
    try:
        with transaction.atomic():
            document = Document.objects.create(
                creator=actor,
                issuer=issuer,
                series=series,
                environment=issuer.environment,
                origin_reference=data["origin_reference"],
                currency=data["currency"],
                buyer=data["buyer"],
                issuer_snapshot={
                    "legal_name": issuer.legal_name,
                    "tax_id": issuer.tax_id,
                    "address": issuer.address,
                    "establishment": series.establishment,
                    "point": series.point,
                },
                **values,
            )
    except IntegrityError as exc:
        raise Conflict("Ya existe un comprobante para esa referencia de origen.") from exc
    remember(actor, "create", key, digest, document)
    audit(actor, document, "billing.draft_created", request_id)
    return document, True


def require_version(document, expected):
    if document.version != expected:
        raise Conflict("Versión desactualizada; consulte nuevamente el comprobante.")


@transaction.atomic
def replace_draft(actor, document_id, data, request_id=""):
    lock_actor(actor)
    document = Document.objects.select_for_update().get(pk=document_id)
    require_version(document, data["version"])
    if document.stage != Document.Stage.DRAFT:
        raise Conflict("Solo se pueden editar borradores sin validar ni numerar.")
    values = calculate(data["lines"])
    document.buyer = data["buyer"]
    for field, value in values.items():
        setattr(document, field, value)
    document.version += 1
    document.save()
    audit(actor, document, "billing.draft_replaced", request_id, version=document.version)
    return document


@transaction.atomic
def validate_draft(actor, document_id, version, request_id=""):
    lock_actor(actor)
    document = Document.objects.select_for_update().get(pk=document_id)
    require_version(document, version)
    if document.stage != Document.Stage.DRAFT:
        raise Conflict("El comprobante no es un borrador editable.")
    document.stage = Document.Stage.VALIDATED
    document.version += 1
    document.save(update_fields=["stage", "version", "updated_at"])
    audit(actor, document, "billing.validated", request_id, version=document.version)
    return document


@transaction.atomic
def issue_simulation(actor, document_id, version, key, request_id=""):
    key = key_value(key)
    operation = f"issue:{document_id}"
    digest = fingerprint({"version": version})
    lock_actor(actor)
    previous = replay(actor, operation, key, digest)
    if previous:
        return previous
    document = Document.objects.select_for_update().get(pk=document_id)
    if document.stage in {Document.Stage.QUEUED, Document.Stage.SIMULATED}:
        remember(actor, operation, key, digest, document)
        return document
    require_version(document, version)
    if document.stage != Document.Stage.VALIDATED:
        raise Conflict("Valide el borrador antes de solicitar simulación.")
    if document.environment != "SIMULATION":
        raise NotConfigured()
    series = Series.objects.select_for_update().select_related("issuer").get(pk=document.series_id)
    if (
        series.environment != document.environment
        or series.issuer.environment != document.environment
    ):
        raise Conflict("La configuración del ambiente cambió; requiere revisión.")
    if series.next_number > 999999999:
        raise Conflict("La serie agotó su numeración disponible.")
    document.sequence = series.next_number
    series.next_number += 1
    series.save(update_fields=["next_number"])
    document.stage = Document.Stage.QUEUED
    document.version += 1
    document.save(update_fields=["sequence", "stage", "version", "updated_at"])
    event = Event.objects.create(document=document)
    remember(actor, operation, key, digest, document)
    audit(actor, document, "billing.simulation_requested", request_id, sequence=document.sequence)
    # La respuesta depende del commit local. El evento sobrevive a cualquier caída del broker.
    from outbox.tasks import publish_event

    transaction.on_commit(lambda: publish_event(str(event.pk)), robust=True)
    return document
