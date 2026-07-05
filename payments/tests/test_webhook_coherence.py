import pytest
from django.urls import reverse
from rest_framework.test import APIClient
from payments.models import Order, PaymentEvent

@pytest.mark.django_db
def test_webhook_amount_coherence(api_client, test_order, monkeypatch):
    url = reverse('payment-webhook')
    
    # Mock verify_signature pour passer cette étape et tester la cohérence
    monkeypatch.setattr('payments.views.verify_signature', lambda p, s: True)
    
    payload = {
        'transaction_id': 'TXN-003',
        'order_id': str(test_order.id),
        'status': 'success',
        'amount': '10000.00', # Différent de 15000.00
        'signature': 'dummy_signature',
        'timestamp': '2023-10-27T10:00:00Z'
    }
    
    response = api_client.post(url, data=payload, format='json')
    assert response.status_code == 422
    assert response.data['error'] == 'Amount mismatch'
    
    # Vérifier que l'anomalie est bien enregistrée
    event = PaymentEvent.objects.get(transaction_id='TXN-003')
    assert event.processed is False
    assert "Montant incohérent" in event.anomaly
