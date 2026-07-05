from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.db import transaction
from django.shortcuts import get_object_or_404
from .models import Order, PaymentEvent
from .serializers import PaymentWebhookSerializer
from .services import verify_signature, trigger_delivery

class PaymentWebhookView(APIView):
    def post(self, request, *args, **kwargs):
        # 1. Vérification de la signature
        signature = request.data.get('signature', '')
        if not verify_signature(request.body, signature):
            return Response({'error': 'Invalid signature'}, status=status.HTTP_403_FORBIDDEN)

        # 2. Validation du payload
        serializer = PaymentWebhookSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        transaction_id = data['transaction_id']
        order_id = data['order_id']
        payment_status = data['status']
        amount = data['amount']

        # 3. Idempotence : Le webhook a-t-il déjà été traité ?
        if PaymentEvent.objects.filter(transaction_id=transaction_id).exists():
            # Déjà traité. On renvoie 200 pour dire à l'agrégateur d'arrêter de rejouer
            return Response({'message': 'Webhook already processed'}, status=status.HTTP_200_OK)

        # 4. Traitement Atomique
        try:
            with transaction.atomic():
                # select_for_update locke la ligne Order pour éviter les race conditions (double paiement simultané)
                order = get_object_or_404(Order.objects.select_for_update(), id=order_id)

                # 5. Cohérence du montant
                if order.amount != amount:
                    # On trace l'anomalie
                    PaymentEvent.objects.create(
                        transaction_id=transaction_id,
                        order=order,
                        status=payment_status,
                        amount=amount,
                        signature=signature,
                        timestamp=data['timestamp'],
                        processed=False,
                        anomaly=f"Montant incohérent: attendu {order.amount}, reçu {amount}"
                    )
                    return Response({'error': 'Amount mismatch'}, status=status.HTTP_422_UNPROCESSABLE_ENTITY)

                # 6. Traitement du paiement
                event = PaymentEvent.objects.create(
                    transaction_id=transaction_id,
                    order=order,
                    status=payment_status,
                    amount=amount,
                    signature=signature,
                    timestamp=data['timestamp'],
                    processed=True
                )

                if payment_status == 'success' and order.status != 'paid':
                    order.status = 'paid'
                    order.save()
                    # 7. Déclencher l'action de livraison
                    trigger_delivery(order)

        except Exception as e:
            # S'il y a une erreur inattendue pendant la transaction, on laisse remonter (500)
            # L'agrégateur rejouera
            raise e

        return Response({'message': 'Webhook processed successfully'}, status=status.HTTP_200_OK)
