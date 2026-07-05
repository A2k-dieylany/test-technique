import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import logging

logger = logging.getLogger(__name__)

def send_outgoing_webhook(registration):
    """
    Envoie un webhook vers un système tiers (ex: CRM, automatisation n8n/Make).
    Implémente un mécanisme de retry simple.
    """
    url = "https://webhook.site/test-mocked-url" # URL mockée
    payload = {
        "id": str(registration.id),
        "name": registration.name,
        "email": registration.email,
        "phone_whatsapp": registration.phone_whatsapp,
        "city": registration.city
    }

    session = requests.Session()
    # Configuration des retries: 3 tentatives, backoff factor = 0.5 (0.5s, 1s, 2s)
    retry = Retry(total=3, backoff_factor=0.5, status_forcelist=[500, 502, 503, 504])
    adapter = HTTPAdapter(max_retries=retry)
    session.mount('http://', adapter)
    session.mount('https://', adapter)

    try:
        registration.webhook_attempts += 1
        response = session.post(url, json=payload, timeout=5)
        response.raise_for_status()
        
        registration.webhook_sent = True
        logger.info(f"Webhook envoyé avec succès pour {registration.email}")
    except requests.exceptions.RequestException as e:
        logger.error(f"Échec de l'envoi du webhook pour {registration.email}: {e}")
        registration.webhook_sent = False
    
    registration.save()
