from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny
from django.db import transaction, IntegrityError
from .models import Order, PaymentEvent
from .serializers import PaymentWebhookSerializer
from .services import verify_signature, trigger_delivery
import logging

logger = logging.getLogger(__name__)


class PaymentWebhookView(APIView):
    """
    Endpoint de réception des webhooks de paiement (agrégateur type Bictorys/PayDunya).
    
    Sécurité : Signature HMAC-SHA256 via header X-Webhook-Signature.
    Idempotence : Contrainte unique sur transaction_id + vérification dans atomic block.
    Cohérence : Comparaison stricte du montant reçu vs montant attendu.
    """
    # Pas d'authentification requise : c'est un webhook machine-to-machine
    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request, *args, **kwargs):
        # 1. Lire le body brut AVANT toute lecture de request.data (évite RawPostDataException)
        raw_body = request.body

        # 2. Vérification de la signature HMAC-SHA256
        # En production, la signature serait dans un header HTTP (ex: X-Webhook-Signature)
        # Pour ce test, on accepte aussi dans le payload pour simplifier les tests manuels
        signature = request.META.get('HTTP_X_WEBHOOK_SIGNATURE', '') or request.data.get('signature', '')
        if not verify_signature(raw_body, signature):
            logger.warning("Webhook rejeté : signature invalide")
            return Response({'error': 'Invalid signature'}, status=status.HTTP_403_FORBIDDEN)

        # 3. Validation du payload
        serializer = PaymentWebhookSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        transaction_id = data['transaction_id']
        order_id = data['order_id']
        payment_status = data['status']
        amount = data['amount']

        # 4. Traitement Atomique avec idempotence DANS le bloc transactionnel
        # Fix critique : Le check d'idempotence est maintenant DANS le atomic block
        # pour éliminer la race condition TOCTOU
        try:
            with transaction.atomic():
                # Vérification d'idempotence DANS la transaction pour éviter les race conditions
                if PaymentEvent.objects.filter(transaction_id=transaction_id).exists():
                    return Response({'message': 'Webhook already processed'}, status=status.HTTP_200_OK)

                # select_for_update locke la ligne Order (PostgreSQL) pour éviter les double paiements
                try:
                    order = Order.objects.select_for_update().get(id=order_id)
                except Order.DoesNotExist:
                    return Response({'error': 'Order not found'}, status=status.HTTP_404_NOT_FOUND)

                # 5. Cohérence du montant
                if order.amount != amount:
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
                    logger.warning(f"Anomalie détectée: montant incohérent pour {transaction_id}")
                    return Response({'error': 'Amount mismatch'}, status=status.HTTP_422_UNPROCESSABLE_ENTITY)

                # 6. Création de l'événement de paiement
                PaymentEvent.objects.create(
                    transaction_id=transaction_id,
                    order=order,
                    status=payment_status,
                    amount=amount,
                    signature=signature,
                    timestamp=data['timestamp'],
                    processed=True
                )

                # 7. Mise à jour du statut de la commande
                if payment_status == 'success' and order.status != 'paid':
                    order.status = 'paid'
                    order.save(update_fields=['status'])
                elif payment_status == 'failed' and order.status == 'pending':
                    order.status = 'failed'
                    order.save(update_fields=['status'])

        except IntegrityError:
            # Race condition ultime : deux webhooks identiques ont passé le exists() simultanément
            # La contrainte unique sur transaction_id les rattrape
            return Response({'message': 'Webhook already processed'}, status=status.HTTP_200_OK)

        # 8. Déclencher la livraison APRÈS le commit de la transaction
        # Fix critique : trigger_delivery est maintenant HORS du atomic block
        # pour éviter de bloquer la transaction pendant un appel HTTP externe
        if payment_status == 'success':
            trigger_delivery(order)

        return Response({'message': 'Webhook processed successfully'}, status=status.HTTP_200_OK)
