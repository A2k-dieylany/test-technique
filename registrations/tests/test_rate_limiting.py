import pytest
from django.urls import reverse
from rest_framework.test import APIClient
from django.test.utils import override_settings


THROTTLED_DRF_SETTINGS = {
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '100/day',
        'user': '1000/day',
        'registration_burst': '10/minute',
    }
}


@pytest.mark.django_db
@override_settings(REST_FRAMEWORK=THROTTLED_DRF_SETTINGS)
def test_rate_limiting(monkeypatch):
    """
    Test du rate limiting : après 10 requêtes en 1 minute, la 11ème est bloquée (429).
    Ce test réactive le throttle (désactivé par conftest pour les autres tests).
    """
    # Client frais, hors du conftest, pour un cache throttle propre
    client = APIClient()
    monkeypatch.setattr('registrations.views.send_outgoing_webhook', lambda r: None)
    url = reverse('registration-create')

    # Envoyer 10 requêtes valides (9 chiffres après +221)
    for i in range(10):
        payload = {
            "name": f"User {i}",
            "email": f"ratelimit{i}@example.com",
            "phone_whatsapp": f"+22177{i:07d}",
            "city": "Dakar"
        }
        response = client.post(url, data=payload, format='json')
        assert response.status_code in [201, 409], f"Requête {i}: status inattendu {response.status_code}"

    # La 11ème requête doit être bloquée par le throttle
    payload_blocked = {
        "name": "Blocked User",
        "email": "blocked@example.com",
        "phone_whatsapp": "+221779999999",
        "city": "Dakar"
    }
    response_blocked = client.post(url, data=payload_blocked, format='json')
    assert response_blocked.status_code == 429
