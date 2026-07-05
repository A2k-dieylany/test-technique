import pytest
from django.urls import reverse
from payments.models import Order, PaymentEvent


@pytest.mark.django_db
def test_webhook_idempotency(api_client, test_order, monkeypatch):
    """
    Test critique : L'agrégateur rejoue le même webhook deux fois.
    Résultat attendu : un seul PaymentEvent créé, commande payée une seule fois.
    """
    monkeypatch.setattr('payments.views.verify_signature', lambda p, s: True)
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
    assert response1.data['message'] == 'Webhook processed successfully'
    assert PaymentEvent.objects.filter(transaction_id='TXN-001').count() == 1

    test_order.refresh_from_db()
    assert test_order.status == 'paid'

    # Deuxième appel : L'agrégateur rejoue le webhook
    response2 = api_client.post(url, data=payload, format='json')
    assert response2.status_code == 200
    assert response2.data['message'] == 'Webhook already processed'

    # L'idempotence fonctionne : un seul event, commande toujours paid
    assert PaymentEvent.objects.filter(transaction_id='TXN-001').count() == 1


@pytest.mark.django_db
def test_webhook_failed_status(api_client, test_order, monkeypatch):
    """
    Test : Un paiement échoué doit marquer la commande en 'failed'.
    """
    monkeypatch.setattr('payments.views.verify_signature', lambda p, s: True)

    url = reverse('payment-webhook')
    payload = {
        'transaction_id': 'TXN-FAIL-001',
        'order_id': str(test_order.id),
        'status': 'failed',
        'amount': '15000.00',
        'signature': 'dummy',
        'timestamp': '2023-10-27T10:00:00Z'
    }

    response = api_client.post(url, data=payload, format='json')
    assert response.status_code == 200

    test_order.refresh_from_db()
    assert test_order.status == 'failed'


@pytest.mark.django_db
def test_webhook_order_not_found(api_client, monkeypatch):
    """
    Test : Un webhook avec un order_id inexistant doit retourner 404 JSON.
    """
    monkeypatch.setattr('payments.views.verify_signature', lambda p, s: True)

    url = reverse('payment-webhook')
    payload = {
        'transaction_id': 'TXN-GHOST',
        'order_id': '00000000-0000-0000-0000-000000000099',
        'status': 'success',
        'amount': '15000.00',
        'signature': 'dummy',
        'timestamp': '2023-10-27T10:00:00Z'
    }

    response = api_client.post(url, data=payload, format='json')
    assert response.status_code == 404
    assert response.data['error'] == 'Order not found'
