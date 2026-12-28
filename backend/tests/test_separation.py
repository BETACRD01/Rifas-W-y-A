import pytest
from django.apps import apps
from django.test import Client
from rest_framework.test import APIClient


@pytest.mark.django_db
def test_health_identifies_raffle_backend():
    response = Client().get("/health/")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "rifas-wya", "invoicing": "external-api"}


@pytest.mark.django_db
def test_invoice_engine_is_not_installed_or_exposed():
    for app in ("billing", "outbox", "platforms", "audit"):
        assert not apps.is_installed(app)
    client = APIClient()
    for path in ("/api/v1/billing/documents/", "/api/v1/billing/issuers/", "/api/v1/platforms/"):
        assert client.get(path).status_code == 404
