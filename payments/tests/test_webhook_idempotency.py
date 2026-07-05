import pytest
from django.urls import reverse
from payments.models import Order, PaymentEvent

@pytest.mark.django_db
def test_webhook_idempotency(api_client, test_order, monkeypatch):
    # Mock verify_signature pour valider toutes les requêtes (on teste l'idempotence ici)
    monkeypatch.setattr('payments.views.verify_signature', lambda p, s: True)
    # Mock de trigger_delivery pour éviter d'exécuter la logique externe
    monkeypatch.setattr('payments.views.trigger_delivery', lambda o: True)
    
    url = reverse('payment-webhook')
    payload = {
        'transaction_id': 'TXN-001',
        'order_id': str(test_order.id),
        'status': 'success',
        'amount': '15000.00',
        'signature': 'dummy',
        'timestamp': '2023-10-27T10:00:00Z'
    }
    
    # Premier appel : Doit réussir et marquer la commande comme payée
    response1 = api_client.post(url, data=payload, format='json')
    assert response1.status_code == 200
    assert PaymentEvent.objects.filter(transaction_id='TXN-001').count() == 1
    
    test_order.refresh_from_db()
    assert test_order.status == 'paid'
    
    # Deuxième appel : L'agrégateur rejoue le webhook
    response2 = api_client.post(url, data=payload, format='json')
    assert response2.status_code == 200
    assert response2.data['message'] == 'Webhook already processed'
    
    # L'idempotence fonctionne : un seul event, et l'état de la commande ne change plus
    assert PaymentEvent.objects.filter(transaction_id='TXN-001').count() == 1
