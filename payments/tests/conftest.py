import pytest
from rest_framework.test import APIClient
from payments.models import Order

@pytest.fixture
def api_client():
    return APIClient()

@pytest.fixture
def test_order(db):
    return Order.objects.create(
        reference='CMD-123',
        amount='15000.00',
        course_title='React Native Masterclass',
        customer_email='test@example.com'
    )
