import pytest
from django.urls import reverse
from rest_framework.test import APIClient
import json

@pytest.mark.django_db
def test_invalid_signature(api_client):
    url = reverse('payment-webhook')
    payload = {
        'transaction_id': 'TXN-002',
        'order_id': '00000000-0000-0000-0000-000000000000',
        'status': 'success',
        'amount': '15000.00',
        'signature': 'invalid_signature_hash',
        'timestamp': '2023-10-27T10:00:00Z'
    }
    
    response = api_client.post(url, data=payload, format='json')
    assert response.status_code == 403
    assert response.data['error'] == 'Invalid signature'
