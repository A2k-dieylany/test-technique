import pytest
from django.urls import reverse
from rest_framework.test import APIClient

@pytest.fixture
def api_client():
    return APIClient()

@pytest.mark.django_db
def test_invalid_phone_format(api_client):
    url = reverse('registration-create')
    payload = {
        "name": "Ousmane Fall",
        "email": "ousmane@example.com",
        "phone_whatsapp": "0771234567", # Invalide, manque +221
        "city": "Dakar"
    }
    response = api_client.post(url, data=payload, format='json')
    assert response.status_code == 400
    assert "phone_whatsapp" in response.data
    
@pytest.mark.django_db
def test_valid_registration(api_client, monkeypatch):
    # Mock du webhook sortant
    monkeypatch.setattr('registrations.views.send_outgoing_webhook', lambda r: None)
    
    url = reverse('registration-create')
    payload = {
        "name": "Amina BA",
        "email": "amina@example.com",
        "phone_whatsapp": "+221771234567",
        "city": "Dakar"
    }
    response = api_client.post(url, data=payload, format='json')
    assert response.status_code == 201
    assert response.data['message'] == "Inscription réussie."
