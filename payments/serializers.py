from rest_framework import serializers

class PaymentWebhookSerializer(serializers.Serializer):
    transaction_id = serializers.CharField(max_length=255)
    order_id = serializers.UUIDField()
    status = serializers.ChoiceField(choices=['success', 'failed'])
    amount = serializers.DecimalField(max_digits=10, decimal_places=2)
    signature = serializers.CharField(max_length=255)
    timestamp = serializers.DateTimeField()
