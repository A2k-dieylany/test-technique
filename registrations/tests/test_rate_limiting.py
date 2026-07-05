import pytest
from django.urls import reverse
from rest_framework.test import APIClient

@pytest.mark.django_db
def test_rate_limiting(api_client, monkeypatch):
    monkeypatch.setattr('registrations.views.send_outgoing_webhook', lambda r: None)
    url = reverse('registration-create')
    
    # Notre limite est de 10 requêtes par minute (voir settings.py)
    # Faisons 10 requêtes valides (ou invalides, le rate limit compte toutes les requêtes)
    for i in range(10):
        response = api_client.post(url, data={"name": f"User {i}", "email": f"user{i}@example.com", "phone_whatsapp": f"+22177000000{i}", "city": "Dakar"}, format='json')
        assert response.status_code in [201, 400] # 201 ou 400 selon si la DB rollback ou pas, l'important c'est que ça passe le throttle
        
    # La 11ème requête doit être bloquée
    response_blocked = api_client.post(url, data={"name": "Blocked", "email": "blocked@example.com", "phone_whatsapp": "+221779999999", "city": "Dakar"}, format='json')
    assert response_blocked.status_code == 429
    assert "Expected available in" in response_blocked.data['detail']
