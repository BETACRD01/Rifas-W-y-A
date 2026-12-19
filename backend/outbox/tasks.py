from datetime import timedelta

from celery import shared_task
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from audit.models import AuditEvent
from billing.models import Document

from .models import Event


def publish_event(event_id):
    try:
        process_event.delay(str(event_id))
    except Exception:
        # No almacenar mensajes del broker que pudieran contener credenciales.
        Event.objects.filter(pk=event_id, processed_at__isnull=True).update(
            last_error="broker_unavailable"
        )
        return False
    Event.objects.filter(pk=event_id, processed_at__isnull=True).update(
        dispatched_at=timezone.now(), last_error=""
    )
    return True


@shared_task
def dispatch_pending():
    stale = timezone.now() - timedelta(seconds=60)
    ids = (
        Event.objects.filter(processed_at__isnull=True)
        .filter(Q(dispatched_at__isnull=True) | Q(dispatched_at__lt=stale))
        .order_by("created_at")
        .values_list("pk", flat=True)[:100]
    )
    for event_id in list(ids):
        publish_event(str(event_id))


@shared_task(acks_late=True, reject_on_worker_lost=True)
def process_event(event_id):
    # Solo efectos locales simulados. No sostener esta transacción durante llamadas SRI futuras.
    with transaction.atomic():
        event = Event.objects.select_for_update().get(pk=event_id)
        if event.processed_at:
            return
        document = Document.objects.select_for_update().get(pk=event.document_id)
        if event.kind != "billing.simulate" or document.environment != "SIMULATION":
            event.last_error = "unsupported_integration"
            event.save(update_fields=["last_error"])
            return
        if document.stage != Document.Stage.QUEUED:
            event.last_error = "invalid_document_state"
            event.save(update_fields=["last_error"])
            return
        document.stage = Document.Stage.SIMULATED
        document.version += 1
        document.save(update_fields=["stage", "version", "updated_at"])
        AuditEvent.objects.create(
            document=document,
            action="billing.simulation_completed",
            metadata={"fiscal_status": "NOT_SENT", "warning": "SIN VALIDEZ TRIBUTARIA"},
        )
        event.processed_at = timezone.now()
        event.attempts += 1
        event.last_error = ""
        event.save(update_fields=["processed_at", "attempts", "last_error"])
