from copy import deepcopy

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.db import IntegrityError, transaction
from django.http import Http404
from rest_framework.test import APIClient

from billing.models import Document, IdempotencyRecord, Issuer, Series
from billing.services import validate_draft
from platforms.models import Membership, Platform, PlatformIssuer

BASE = "/api/v1/billing/documents/"
pytestmark = pytest.mark.django_db


def member(user, platform, **overrides):
    flags = dict(can_read=True, can_create=True, can_edit=True, can_validate=True, can_issue=True)
    flags.update(overrides)
    return Membership.objects.create(user=user, platform=platform, **flags)


def api(user, platform):
    result = APIClient(HTTP_X_PLATFORM_ID=str(platform.pk))
    result.force_authenticate(user)
    return result


@pytest.fixture
def other_platform(db):
    return Platform.objects.create(code="platform-b", name="Otra plataforma")


@pytest.fixture
def other_actor(other_platform):
    user = get_user_model().objects.create(username="plataforma-b")
    user.user_permissions.set(Permission.objects.filter(content_type__app_label="billing"))
    member(user, other_platform)
    return user


@pytest.fixture
def other_series(other_platform):
    issuer = Issuer.objects.create(
        legal_name="OTRO EMISOR SINTÉTICO", tax_id="0000000000001", address="TEST"
    )
    PlatformIssuer.objects.create(platform=other_platform, issuer=issuer)
    return Series.objects.create(
        issuer=issuer, environment="SIMULATION", establishment="001", point="001"
    )


def test_requires_explicit_platform_even_with_billing_permission(actor):
    client = APIClient()
    client.force_authenticate(actor)
    response = client.get(BASE)
    assert response.status_code == 400
    assert "X-Platform-ID" in response.data["fields"]


@pytest.mark.parametrize("identifier", ["invalid", "", "00000000-0000-0000-0000-000000000001"])
def test_invalid_or_unknown_platform_does_not_grant_access(client, identifier):
    response = client.get(BASE, HTTP_X_PLATFORM_ID=identifier)
    assert response.status_code in (400, 403)
    assert "results" not in response.data


def test_changing_header_cannot_impersonate_another_platform(client, other_platform):
    assert client.get(BASE, HTTP_X_PLATFORM_ID=str(other_platform.pk)).status_code == 403


def test_global_permissions_without_membership_are_not_enough(actor, other_platform):
    assert api(actor, other_platform).get(BASE).status_code == 403


@pytest.mark.parametrize("revoke", ["platform", "membership"])
def test_revocation_blocks_existing_jwt_scope(actor, client, platform, revoke):
    target = (
        platform if revoke == "platform" else Membership.objects.get(user=actor, platform=platform)
    )
    target.active = False
    target.save()
    assert client.get(BASE).status_code == 403


def test_different_platforms_can_use_same_origin_and_idempotency_key(
    client, payload, draft, other_actor, other_platform, other_series
):
    body = deepcopy(payload)
    body["series_id"] = other_series.pk
    response = api(other_actor, other_platform).post(
        BASE, body, format="json", HTTP_IDEMPOTENCY_KEY="draft-1"
    )
    assert response.status_code == 201
    assert response.data["id"] != draft["id"]
    assert response.data["issuer_id"] != draft["issuer_id"]
    assert response.data["platform_id"] != draft["platform_id"]
    assert client.get(BASE).data["count"] == 1
    assert api(other_actor, other_platform).get(BASE).data["count"] == 1
    assert Document.objects.count() == 2


def test_same_issuer_shared_by_platforms_still_isolates_documents(
    actor, payload, draft, other_platform, series
):
    member(actor, other_platform)
    PlatformIssuer.objects.create(platform=other_platform, issuer=series.issuer)
    client_b = api(actor, other_platform)
    response = client_b.post(BASE, payload, format="json", HTTP_IDEMPOTENCY_KEY="draft-1")
    assert response.status_code == 201
    assert response.data["issuer_id"] == draft["issuer_id"]
    assert response.data["platform_id"] != draft["platform_id"]
    assert client_b.get(BASE).data["count"] == 1
    assert client_b.get(f"{BASE}{draft['id']}/").status_code == 404


@pytest.mark.parametrize(
    "method,suffix",
    [("get", ""), ("get", "events/"), ("patch", ""), ("post", "validate/"), ("post", "issue/")],
)
def test_cross_platform_document_paths_return_404(
    actor, draft, payload, other_platform, series, method, suffix
):
    # Incluso el mismo usuario autorizado para ambas plataformas debe respetar el contexto.
    member(actor, other_platform)
    PlatformIssuer.objects.create(platform=other_platform, issuer=series.issuer)
    client_b = api(actor, other_platform)
    url = f"{BASE}{draft['id']}/{suffix}"
    if method == "get":
        response = client_b.get(url)
    else:
        body = (
            {"version": 1, "buyer": payload["buyer"], "lines": payload["lines"]}
            if method == "patch"
            else {"version": 1}
        )
        response = getattr(client_b, method)(
            url, body, format="json", HTTP_IDEMPOTENCY_KEY="foreign"
        )
    assert response.status_code == 404
    assert Document.objects.get(pk=draft["id"]).stage == "DRAFT"


def test_cannot_use_unauthorized_issuer_series(client, payload, other_series):
    payload["series_id"] = other_series.pk
    response = client.post(BASE, payload, format="json", HTTP_IDEMPOTENCY_KEY="wrong-issuer")
    assert response.status_code == 404
    assert Document.objects.count() == 0


def test_payload_cannot_choose_own_platform(client, payload, other_platform):
    payload["platform_id"] = str(other_platform.pk)
    response = client.post(BASE, payload, format="json", HTTP_IDEMPOTENCY_KEY="spoof")
    assert response.status_code == 400


def test_catalogs_only_expose_granted_issuers_and_series(client, series, other_series):
    issuers = client.get("/api/v1/billing/issuers/").data["results"]
    assert [x["id"] for x in issuers] == [series.issuer_id]
    listed = client.get("/api/v1/billing/series/").data["results"]
    assert [x["id"] for x in listed] == [series.pk]
    assert (
        client.get(f"/api/v1/billing/issuer/?issuer_id={other_series.issuer_id}").status_code == 404
    )


def test_membership_scopes_differ_between_platforms(actor, payload, other_platform, other_series):
    member(actor, other_platform, can_create=False, can_issue=False)
    client_b = api(actor, other_platform)
    assert client_b.get("/api/v1/billing/issuers/").status_code == 200
    payload["series_id"] = other_series.pk
    assert (
        client_b.post(BASE, payload, format="json", HTTP_IDEMPOTENCY_KEY="not-allowed").status_code
        == 403
    )


def test_issue_permission_on_one_platform_does_not_allow_other_platform(
    actor, other_actor, other_platform, other_series, payload
):
    member(actor, other_platform, can_issue=False)
    payload["series_id"] = other_series.pk
    doc = (
        api(other_actor, other_platform)
        .post(BASE, payload, format="json", HTTP_IDEMPOTENCY_KEY="new")
        .data
    )
    response = api(actor, other_platform).post(
        f"{BASE}{doc['id']}/issue/", {"version": 1}, format="json", HTTP_IDEMPOTENCY_KEY="denied"
    )
    assert response.status_code == 403


def test_retries_survive_dedicated_account_rotation(coworker, platform, payload, draft):
    response = api(coworker, platform).post(
        BASE, payload, format="json", HTTP_IDEMPOTENCY_KEY="draft-1"
    )
    assert response.status_code == 200
    assert response.data["id"] == draft["id"]
    assert Document.objects.count() == 1
    assert IdempotencyRecord.objects.count() == 1


def test_revoked_issuer_hides_existing_documents_and_replays(
    client, draft, payload, platform, series
):
    grant = PlatformIssuer.objects.get(platform=platform, issuer=series.issuer)
    grant.active = False
    grant.save()
    assert client.get(BASE).data["count"] == 0
    assert client.get(f"{BASE}{draft['id']}/").status_code == 404
    assert (
        client.post(BASE, payload, format="json", HTTP_IDEMPOTENCY_KEY="draft-1").status_code == 404
    )


def test_service_layer_also_enforces_platform_boundary(actor, draft, other_platform, series):
    member(actor, other_platform)
    PlatformIssuer.objects.create(platform=other_platform, issuer=series.issuer)
    with pytest.raises(Http404):
        validate_draft(actor, draft["id"], 1, platform_id=other_platform.pk)
    assert Document.objects.get(pk=draft["id"]).stage == "DRAFT"


def test_multi_issuer_platform_must_choose_issuer(client, platform, series, other_series):
    PlatformIssuer.objects.create(platform=platform, issuer=other_series.issuer)
    assert client.get("/api/v1/billing/issuer/").status_code == 400
    response = client.get(f"/api/v1/billing/issuer/?issuer_id={series.issuer_id}")
    assert response.status_code == 200
    assert response.data["id"] == series.issuer_id
    assert client.get("/api/v1/billing/issuers/").data["count"] == 2


def test_ruc_uniqueness_and_auto_increment_support_multiple_issuers(series, other_series):
    assert series.issuer_id != other_series.issuer_id
    with pytest.raises(IntegrityError), transaction.atomic():
        Issuer.objects.create(legal_name="DUPLICADO", tax_id=series.issuer.tax_id, address="TEST")


def test_discovery_only_lists_own_active_platforms(actor, client, platform, other_platform):
    response = client.get("/api/v1/platforms/")
    assert response.status_code == 200
    assert [x["platform_id"] for x in response.data["results"]] == [str(platform.pk)]
    member(actor, other_platform, can_issue=False)
    response = client.get("/api/v1/platforms/")
    assert response.data["count"] == 2
    assert (
        next(x for x in response.data["results"] if x["code"] == other_platform.code)["can_issue"]
        is False
    )
    other_platform.active = False
    other_platform.save()
    assert client.get("/api/v1/platforms/").data["count"] == 1


def test_openapi_declares_platform_header_on_billing_operations(client):
    schema = client.get("/api/v1/schema/", HTTP_ACCEPT="application/vnd.oai.openapi+json").data
    for path, operations in schema["paths"].items():
        if "/billing/" not in path:
            continue
        for method, operation in operations.items():
            if method not in {"get", "post", "patch"}:
                continue
            headers = operation.get("parameters", [])
            assert any(
                x["name"] == "X-Platform-ID" and x["in"] == "header" and x["required"]
                for x in headers
            ), (method, path)
