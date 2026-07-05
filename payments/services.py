import hmac
import hashlib
from django.conf import settings

def verify_signature(payload_bytes: bytes, received_signature: str) -> bool:
    """
    Vérifie la signature HMAC-SHA256 du webhook.
    Le secret est partagé entre l'agrégateur et nous.
    """
    secret = settings.WEBHOOK_SECRET.encode('utf-8')
    computed_hmac = hmac.new(secret, payload_bytes, hashlib.sha256).hexdigest()
    return hmac.compare_digest(computed_hmac, received_signature)

def trigger_delivery(order) -> bool:
    """
    Simule une action de livraison (ex: appel HTTP sortant pour donner l'accès au cours).
    En conditions réelles, ceci pourrait être poussé dans Celery.
    """
    import logging
    logger = logging.getLogger(__name__)
    logger.info(f"Livraison déclenchée pour la commande {order.reference} (Client: {order.customer_email})")
    # Simulation d'un appel API réussi
    return True
