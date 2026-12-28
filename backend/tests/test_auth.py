import secrets

import pytest
from django.core.cache import cache
from rest_framework.test import APIClient

pytestmark = pytest.mark.django_db


def test_jwt_login_refresh_rotation_logout_and_profile(actor):
    password = secrets.token_urlsafe(24)
    actor.set_password(password)
    actor.save()
    client = APIClient()
    login = client.post(
        "/api/v1/auth/token/", {"username": actor.username, "password": password}, format="json"
    )
    assert login.status_code == 200, login.data
    initial_refresh = login.data["refresh"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
    assert client.get("/api/v1/me/").data["id"] == str(actor.pk)
    refresh = client.post(
        "/api/v1/auth/token/refresh/", {"refresh": initial_refresh}, format="json"
    )
    assert refresh.status_code == 200
    assert (
        client.post(
            "/api/v1/auth/token/refresh/", {"refresh": initial_refresh}, format="json"
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/v1/auth/logout/", {"refresh": refresh.data["refresh"]}, format="json"
        ).status_code
        == 204
    )
    assert (
        client.post(
            "/api/v1/auth/token/refresh/", {"refresh": refresh.data["refresh"]}, format="json"
        ).status_code
        == 401
    )


def test_login_blocks_after_repeated_failures(actor):
    password = secrets.token_urlsafe(24)
    actor.set_password(password)
    actor.save()
    client = APIClient()
    for _ in range(5):
        assert (
            client.post(
                "/api/v1/auth/token/",
                {"username": actor.username, "password": "incorrect"},
                format="json",
            ).status_code
            == 401
        )
    cache.clear()  # El bloqueo persiste en BD, no depende del throttle en memoria.
    blocked = client.post(
        "/api/v1/auth/token/", {"username": actor.username, "password": password}, format="json"
    )
    assert blocked.status_code == 429
    assert "access" not in blocked.data


@pytest.mark.parametrize("body", [[], {"username": []}, {"username": {}}])
def test_malformed_login_is_validation_error(body):
    response = APIClient().post("/api/v1/auth/token/", body, format="json")
    assert response.status_code == 400


def test_schema_requires_login(actor):
    client = APIClient()
    assert client.get("/api/v1/schema/").status_code == 401
    client.force_authenticate(actor)
    response = client.get("/api/v1/schema/", HTTP_ACCEPT="application/vnd.oai.openapi+json")
    assert response.status_code == 200
    assert "/api/v1/me/" in response.data["paths"]
    assert not any("billing" in path for path in response.data["paths"])


def test_logout_cannot_revoke_another_users_refresh(actor, outsider):
    from rest_framework_simplejwt.tokens import RefreshToken

    token = str(RefreshToken.for_user(outsider))
    client = APIClient()
    client.force_authenticate(actor)
    assert client.post("/api/v1/auth/logout/", {"refresh": token}, format="json").status_code == 401
    assert (
        client.post("/api/v1/auth/token/refresh/", {"refresh": token}, format="json").status_code
        == 200
    )


def test_login_rejects_excessive_username():
    response = APIClient().post(
        "/api/v1/auth/token/", {"username": "x" * 151, "password": "bad"}, format="json"
    )
    assert response.status_code == 400
