import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache


@pytest.fixture(autouse=True)
def reset_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def actor(db):
    return get_user_model().objects.create(username="operador-rifas")


@pytest.fixture
def outsider(db):
    return get_user_model().objects.create(username="otro-usuario")
