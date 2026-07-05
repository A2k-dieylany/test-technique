import pytest
from rest_framework.test import APIClient
from django.core.cache import cache


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture(autouse=True)
def disable_throttling(settings):
    """
    Désactive le throttling pour tous les tests de registrations par défaut.
    Le test de rate limiting gère son propre throttle via override_settings.
    """
    settings.REST_FRAMEWORK = {
        'DEFAULT_THROTTLE_CLASSES': [],
        'DEFAULT_THROTTLE_RATES': {
            'anon': None,
            'user': None,
            'registration_burst': None,
        }
    }


@pytest.fixture(autouse=True)
def clear_throttle_cache():
    """
    Vide le cache DRF entre chaque test pour réinitialiser les compteurs de throttle.
    """
    cache.clear()
    yield
    cache.clear()
