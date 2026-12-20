from copy import deepcopy
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.cache import cache
from rest_framework.test import APIClient

from billing.models import Issuer, Series, TaxCategory
from platforms.models import Membership, Platform, PlatformIssuer


@pytest.fixture(autouse=True)
def reset_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def platform(db):
    return Platform.objects.create(code="test-platform", name="Plataforma de pruebas")


@pytest.fixture
def actor(db, platform):
    user = get_user_model().objects.create(username="finanzas")
    user.user_permissions.set(Permission.objects.filter(content_type__app_label="billing"))
    Membership.objects.create(
        user=user,
        platform=platform,
        can_read=True,
        can_create=True,
        can_edit=True,
        can_validate=True,
        can_issue=True,
    )
    return user


@pytest.fixture
def outsider(db):
    return get_user_model().objects.create(username="participante")


@pytest.fixture
def client(actor, platform):
    client = APIClient(HTTP_X_PLATFORM_ID=str(platform.pk))
    client.force_authenticate(actor)
    return client


@pytest.fixture
def series(db, platform):
    issuer = Issuer.objects.create(
        legal_name="EMISOR SINTÉTICO", tax_id="0000000000000", address="TEST"
    )
    PlatformIssuer.objects.create(platform=platform, issuer=issuer)
    TaxCategory.objects.create(
        code="TEST15", label="Solo ejemplo de cálculo, no tarifa aprobada", rate=Decimal("15.00")
    )
    return Series.objects.create(
        issuer=issuer, environment="SIMULATION", establishment="001", point="001"
    )


@pytest.fixture
def payload(series):
    return {
        "origin_reference": "TEST-ORDER-1",
        "series_id": series.pk,
        "currency": "USD",
        "buyer": {
            "identification_type": "TEST",
            "identification": "TEST-BUYER",
            "name": "Comprador sintético",
            "email": "buyer@example.invalid",
            "address": "Dirección de prueba",
        },
        "lines": [
            {
                "code": "TEST",
                "description": "Concepto de prueba",
                "quantity": "2.000000",
                "unit_price": "10.005000",
                "discount": "1.01",
                "tax_code": "TEST15",
            }
        ],
    }


@pytest.fixture
def draft(client, payload):
    response = client.post(
        "/api/v1/billing/documents/",
        deepcopy(payload),
        format="json",
        HTTP_IDEMPOTENCY_KEY="draft-1",
    )
    assert response.status_code == 201, response.data
    return response.data


@pytest.fixture
def coworker(db, platform):
    user = get_user_model().objects.create(username="integracion-secundaria")
    user.user_permissions.set(Permission.objects.filter(content_type__app_label="billing"))
    Membership.objects.create(
        user=user,
        platform=platform,
        can_read=True,
        can_create=True,
        can_edit=True,
        can_validate=True,
        can_issue=True,
    )
    return user
