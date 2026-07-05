from rest_framework import serializers
import re
from .models import Registration


class RegistrationSerializer(serializers.ModelSerializer):
    """
    Serializer pour l'inscription. 
    
    NOTE: On désactive les UniqueValidators automatiques de DRF (email, phone_whatsapp)
    car la logique d'anti-doublon est gérée explicitement dans la vue avec des messages
    d'erreur métier personnalisés (409 Conflict) et un fallback IntegrityError.
    """
    class Meta:
        model = Registration
        fields = ['name', 'email', 'phone_whatsapp', 'city']
        # Désactiver les validateurs d'unicité automatiques de DRF
        # L'unicité est gérée par la vue (Q objects + IntegrityError fallback)
        extra_kwargs = {
            'email': {'validators': []},
            'phone_whatsapp': {'validators': []},
        }

    def validate_phone_whatsapp(self, value):
        """
        Validation stricte du format international Sénégal (+221XXXXXXXXX).
        9 chiffres après le préfixe +221.
        """
        if not re.match(r'^\+221[0-9]{9}$', value):
            raise serializers.ValidationError(
                "Le numéro de téléphone doit être au format +221XXXXXXXXX (ex: +221771234567)"
            )
        return value

    def validate_email(self, value):
        """
        Normalise l'email en minuscules pour éviter les doublons par casse.
        Ex: User@Example.com → user@example.com
        """
        return value.lower()
