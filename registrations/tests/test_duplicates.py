import pytest
from django.urls import reverse
from rest_framework.test import APIClient
from registrations.models import Registration

@pytest.fixture
def api_client():
    return APIClient()

@pytest.fixture
def existing_registration(db):
    return Registration.objects.create(
        name="Fatou Diop",
        email="fatou@example.com",
        phone_whatsapp="+221770000001",
        city="Dakar"
    )

@pytest.mark.django_db
def test_duplicate_email(api_client, existing_registration, monkeypatch):
    monkeypatch.setattr('registrations.views.send_outgoing_webhook', lambda r: None)
    url = reverse('registration-create')
    payload = {
        "name": "Fatou Ndiaye",
        "email": "fatou@example.com", # Même email
        "phone_whatsapp": "+221770000002", # Différent téléphone
        "city": "Thies"
    }
    response = api_client.post(url, data=payload, format='json')
    assert response.status_code == 409
    assert response.data['error'] == "Vous êtes déjà inscrit(e) à cet événement."

@pytest.mark.django_db
def test_duplicate_phone(api_client, existing_registration, monkeypatch):
    monkeypatch.setattr('registrations.views.send_outgoing_webhook', lambda r: None)
    url = reverse('registration-create')
    payload = {
        "name": "Moussa Sow",
        "email": "moussa@example.com", # Différent email
        "phone_whatsapp": "+221770000001", # Même téléphone
        "city": "Dakar"
    }
    response = api_client.post(url, data=payload, format='json')
    assert response.status_code == 409
    assert response.data['error'] == "Vous êtes déjà inscrit(e) à cet événement."
