from rest_framework import serializers
import re
from .models import Registration

class RegistrationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Registration
        fields = ['name', 'email', 'phone_whatsapp', 'city']

    def validate_phone_whatsapp(self, value):
        """
        Validation stricte du format international Sénégal (+221XXXXXXXXX)
        """
        if not re.match(r'^\+221[0-9]{9}$', value):
            raise serializers.ValidationError("Le numéro de téléphone doit être au format +221XXXXXXXXX (ex: +221771234567)")
        return value
