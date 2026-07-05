import hmac
import hashlib
import logging
from django.conf import settings

logger = logging.getLogger(__name__)


def verify_signature(payload_bytes: bytes, received_signature: str) -> bool:
    """
    Vérifie la signature HMAC-SHA256 du webhook.
    Le secret est partagé entre l'agrégateur et nous.
    Utilise hmac.compare_digest pour éviter les timing attacks.
    """
    secret = settings.WEBHOOK_SECRET.encode('utf-8')
    computed_hmac = hmac.new(secret, payload_bytes, hashlib.sha256).hexdigest()
    return hmac.compare_digest(computed_hmac, received_signature)


def trigger_delivery(order) -> bool:
    """
    Simule une action de livraison (ex: appel HTTP sortant pour donner l'accès au cours).
    En conditions réelles, ceci serait poussé dans Celery pour ne pas bloquer.
    
    IMPORTANT: Cette fonction est appelée APRÈS le commit de la transaction atomique
    pour éviter de bloquer le row lock pendant un appel réseau.
    """
    logger.info("Livraison déclenchée pour la commande %s (Client: %s)", order.reference, order.customer_email)
    # Simulation d'un appel API réussi
    return True
