from rest_framework.throttling import AnonRateThrottle

class RegistrationBurstRateThrottle(AnonRateThrottle):
    """
    Rate limiting spécifique pour l'endpoint d'inscription.
    Exemple : 10 requêtes par minute par IP pour éviter le spam.
    """
    scope = 'registration_burst'
