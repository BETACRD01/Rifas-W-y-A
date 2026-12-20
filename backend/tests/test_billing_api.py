import pytest
from rest_framework.test import APIClient

from audit.models import AuditEvent
from billing.models import Document, IdempotencyRecord
from outbox.models import Event
from outbox.tasks import process_event

BASE = "/api/v1/billing/documents/"
pytestmark = pytest.mark.django_db


def test_decimal_totals_are_computed_server_side(client, draft):
    assert draft["subtotal"] == "20.01"
    assert draft["discount"] == "1.01"
    assert draft["tax"] == "2.85"
    assert draft["total"] == "21.85"
    assert draft["sequence"] is None
    assert draft["fiscal_status"] == "NOT_SENT"
    assert draft["is_simulation"] is True
    assert draft["lines"][0]["tax_rate"] == "15.00"


@pytest.mark.parametrize(
    "field,value",
    [
        ("total", "0.01"),
        ("stage", "AUTHORIZED"),
        ("sequence", 4),
        ("fiscal_status", "AUTHORIZED"),
        ("creator", "other"),
    ],
)
def test_rejects_server_controlled_fields(client, payload, field, value):
    payload[field] = value
    response = client.post(BASE, payload, format="json", HTTP_IDEMPOTENCY_KEY="invalid")
    assert response.status_code == 400
    assert field in response.data["fields"]
    assert Document.objects.count() == 0


@pytest.mark.parametrize(
    "field,value",
    [
        ("quantity", "0"),
        ("quantity", "-1"),
        ("unit_price", "NaN"),
        ("unit_price", 1.5),
        ("discount", "1000.00"),
        ("tax_code", "UNKNOWN"),
    ],
)
def test_invalid_lines_leave_no_document_or_number(client, payload, series, field, value):
    payload["lines"][0][field] = value
    response = client.post(BASE, payload, format="json", HTTP_IDEMPOTENCY_KEY="bad-line")
    assert response.status_code == 400
    assert Document.objects.count() == 0
    series.refresh_from_db()
    assert series.next_number == 1


def test_rejects_unknown_nested_fields(client, payload):
    payload["buyer"]["is_admin"] = True
    response = client.post(BASE, payload, format="json", HTTP_IDEMPOTENCY_KEY="nested")
    assert response.status_code == 400


def test_missing_idempotency_key_is_invalid(client, payload):
    assert client.post(BASE, payload, format="json").status_code == 400


def test_replay_returns_same_document_and_conflicting_body_rejected(client, payload, draft):
    replay = client.post(BASE, payload, format="json", HTTP_IDEMPOTENCY_KEY="draft-1")
    assert replay.status_code == 200
    assert replay.data["id"] == draft["id"]
    payload["buyer"]["name"] = "Different"
    conflict = client.post(BASE, payload, format="json", HTTP_IDEMPOTENCY_KEY="draft-1")
    assert conflict.status_code == 409
    assert Document.objects.count() == 1
    assert IdempotencyRecord.objects.count() == 1


def test_different_keys_do_not_duplicate_origin(client, payload, draft):
    response = client.post(BASE, payload, format="json", HTTP_IDEMPOTENCY_KEY="new-key")
    assert response.status_code == 409
    assert Document.objects.count() == 1


def test_replace_checks_version_and_recalculates(client, payload, draft):
    url = f"{BASE}{draft['id']}/"
    replacement = {"buyer": payload["buyer"], "lines": payload["lines"], "version": 1}
    replacement["lines"][0]["quantity"] = "1.000000"
    response = client.patch(url, replacement, format="json")
    assert response.status_code == 200
    assert response.data["version"] == 2
    assert response.data["total"] == "10.35"
    assert client.patch(url, replacement, format="json").status_code == 409


def test_patch_requires_complete_replacement(client, draft):
    response = client.patch(f"{BASE}{draft['id']}/", {"version": 1}, format="json")
    assert response.status_code == 400


def test_validate_freezes_draft_without_numbering(client, payload, draft, series):
    base = f"{BASE}{draft['id']}/"
    response = client.post(base + "validate/", {"version": 1}, format="json")
    assert response.status_code == 200
    assert response.data["stage"] == "VALIDATED"
    assert response.data["version"] == 2
    assert response.data["sequence"] is None
    assert (
        client.patch(
            base,
            {"version": 2, "buyer": payload["buyer"], "lines": payload["lines"]},
            format="json",
        ).status_code
        == 409
    )
    series.refresh_from_db()
    assert series.next_number == 1


def test_cannot_issue_unvalidated_document(client, draft):
    response = client.post(
        f"{BASE}{draft['id']}/issue/", {"version": 1}, format="json", HTTP_IDEMPOTENCY_KEY="issue"
    )
    assert response.status_code == 409
    assert Event.objects.count() == 0


def test_issue_is_idempotent_and_worker_never_authorizes(client, draft, series):
    base = f"{BASE}{draft['id']}/"
    client.post(base + "validate/", {"version": 1}, format="json")
    first = client.post(
        base + "issue/", {"version": 2}, format="json", HTTP_IDEMPOTENCY_KEY="issue"
    )
    assert first.status_code == 202
    assert first["Location"] == base
    assert first.data["sequence"] == 1
    assert first.data["stage"] == "QUEUED"
    for key in ("issue", "new-key"):
        response = client.post(
            base + "issue/", {"version": 2}, format="json", HTTP_IDEMPOTENCY_KEY=key
        )
        assert response.status_code == 202
        assert response.data["sequence"] == 1
    assert Event.objects.count() == 1
    event = Event.objects.get()
    process_event(str(event.pk))
    process_event(str(event.pk))
    event.refresh_from_db()
    document = Document.objects.get()
    assert document.stage == "SIMULATED"
    assert document.fiscal_status == "NOT_SENT"
    assert event.attempts == 1
    assert AuditEvent.objects.filter(action="billing.simulation_completed").count() == 1
    series.refresh_from_db()
    assert series.next_number == 2


def test_issue_rejects_key_reused_with_different_body(client, draft):
    base = f"{BASE}{draft['id']}/"
    client.post(base + "validate/", {"version": 1}, format="json")
    client.post(base + "issue/", {"version": 2}, format="json", HTTP_IDEMPOTENCY_KEY="same")
    response = client.post(
        base + "issue/", {"version": 3}, format="json", HTTP_IDEMPOTENCY_KEY="same"
    )
    assert response.status_code == 409


def test_series_exhaustion_rolls_back_issue(client, draft, series):
    series.next_number = 1000000000
    series.save()
    base = f"{BASE}{draft['id']}/"
    client.post(base + "validate/", {"version": 1}, format="json")
    response = client.post(
        base + "issue/", {"version": 2}, format="json", HTTP_IDEMPOTENCY_KEY="exhausted"
    )
    assert response.status_code == 409
    assert Event.objects.count() == 0
    assert Document.objects.get().sequence is None


def test_real_sri_environment_is_blocked(client, payload, series):
    series.issuer.environment = "SRI_TEST"
    series.issuer.save()
    series.environment = "SRI_TEST"
    series.save()
    response = client.post(BASE, payload, format="json", HTTP_IDEMPOTENCY_KEY="real")
    assert response.status_code == 503
    assert Document.objects.count() == 0


def test_anonymous_cannot_read_or_write(payload):
    client = APIClient()
    assert client.get(BASE).status_code == 401
    assert client.post(BASE, payload, format="json").status_code == 401


def test_participant_cannot_list_or_read_finance_data(outsider, draft):
    client = APIClient()
    client.force_authenticate(outsider)
    assert client.get(BASE).status_code == 403
    assert client.get(f"{BASE}{draft['id']}/").status_code == 403
    assert client.get(f"{BASE}{draft['id']}/events/").status_code == 403
    assert client.get("/api/v1/billing/issuer/").status_code == 403


def test_view_permission_does_not_grant_issue(actor, draft):
    from django.contrib.auth.models import Permission

    actor.user_permissions.set(
        Permission.objects.filter(content_type__app_label="billing", codename="view_document")
    )
    client = APIClient()
    client.defaults["HTTP_X_PLATFORM_ID"] = str(draft["platform_id"])
    actor.refresh_from_db()
    # Django cachea permisos en instancia; nueva instancia como en autenticación JWT real.
    actor = type(actor).objects.get(pk=actor.pk)
    client.force_authenticate(actor)
    assert client.get(f"{BASE}{draft['id']}/").status_code == 200
    assert (
        client.post(
            f"{BASE}{draft['id']}/issue/",
            {"version": 1},
            format="json",
            HTTP_IDEMPOTENCY_KEY="denied",
        ).status_code
        == 403
    )


def test_list_pagination_and_request_id(client, draft):
    response = client.get(BASE)
    assert response.status_code == 200
    assert response.data["count"] == 1
    assert len(response.data["results"]) == 1
    assert response["X-Request-ID"]
    error = client.post(BASE, {}, format="json")
    assert error.data["request_id"] == error["X-Request-ID"]


def test_broker_outage_keeps_committed_event(
    client, draft, monkeypatch, django_capture_on_commit_callbacks
):
    def unavailable(*args, **kwargs):
        raise OSError("synthetic unavailable broker")

    monkeypatch.setattr("outbox.tasks.process_event.delay", unavailable)
    base = f"{BASE}{draft['id']}/"
    client.post(base + "validate/", {"version": 1}, format="json")
    with django_capture_on_commit_callbacks(execute=True):
        response = client.post(
            base + "issue/", {"version": 2}, format="json", HTTP_IDEMPOTENCY_KEY="outage"
        )
    assert response.status_code == 202
    event = Event.objects.get()
    assert event.last_error == "broker_unavailable"
    assert event.processed_at is None
    assert Document.objects.get().sequence == 1
    process_event(str(event.pk))
    assert Document.objects.get().stage == "SIMULATED"


def test_invalid_identification_rejected(client, payload):
    payload["buyer"]["identification_type"] = "CEDULA"
    response = client.post(BASE, payload, format="json", HTTP_IDEMPOTENCY_KEY="invalid-id")
    assert response.status_code == 400


def test_empty_lines_rejected(client, payload):
    payload["lines"] = []
    assert (
        client.post(BASE, payload, format="json", HTTP_IDEMPOTENCY_KEY="empty").status_code == 400
    )


def test_configuration_catalogs_require_explicit_permissions(client, outsider):
    assert client.get("/api/v1/billing/series/").status_code == 200
    assert client.get("/api/v1/billing/tax-categories/").status_code == 200
    client.force_authenticate(outsider)
    assert client.get("/api/v1/billing/series/").status_code == 403
    assert client.get("/api/v1/billing/tax-categories/").status_code == 403


def test_snapshots_survive_catalog_changes(client, draft, series):
    from billing.models import TaxCategory

    category = TaxCategory.objects.get(pk="TEST15")
    category.rate = "99.00"
    category.save()
    series.issuer.legal_name = "Cambio posterior"
    series.issuer.save()
    response = client.get(f"{BASE}{draft['id']}/")
    assert response.data["issuer_snapshot"]["legal_name"] == "EMISOR SINTÉTICO"
    assert response.data["lines"][0]["tax_rate"] == "15.00"
    assert response.data["total"] == "21.85"


def test_recovery_dispatches_pending_and_stale_but_not_completed(client, draft, monkeypatch):
    from datetime import timedelta

    from django.utils import timezone

    from outbox.tasks import dispatch_pending

    base = f"{BASE}{draft['id']}/"
    client.post(base + "validate/", {"version": 1}, format="json")
    client.post(base + "issue/", {"version": 2}, format="json", HTTP_IDEMPOTENCY_KEY="recover")
    event = Event.objects.get()
    delivered = []
    monkeypatch.setattr("outbox.tasks.publish_event", lambda event_id: delivered.append(event_id))
    dispatch_pending()
    assert delivered == [str(event.pk)]
    delivered.clear()
    event.dispatched_at = timezone.now()
    event.save()
    dispatch_pending()
    assert delivered == []
    event.dispatched_at = timezone.now() - timedelta(minutes=2)
    event.save()
    dispatch_pending()
    assert delivered == [str(event.pk)]
    delivered.clear()
    process_event(str(event.pk))
    dispatch_pending()
    assert delivered == []
