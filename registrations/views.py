from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.db import IntegrityError
from django.db.models import Q
from .serializers import RegistrationSerializer
from .models import Registration
from .services import send_outgoing_webhook
from .throttles import RegistrationBurstRateThrottle

class RegistrationView(APIView):
    throttle_classes = [RegistrationBurstRateThrottle]

    def post(self, request, *args, **kwargs):
        # 1. Validation stricte
        serializer = RegistrationSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        email = serializer.validated_data['email']
        phone = serializer.validated_data['phone_whatsapp']

        # 2. Anti-doublons (même personne = même email OU même téléphone)
        if Registration.objects.filter(Q(email=email) | Q(phone_whatsapp=phone)).exists():
            return Response(
                {"error": "Vous êtes déjà inscrit(e) à cet événement."},
                status=status.HTTP_409_CONFLICT
            )

        # 3. Création de l'inscription
        try:
            registration = serializer.save()
        except IntegrityError:
            # Sécurité supplémentaire au niveau DB en cas de race condition
            return Response(
                {"error": "Une erreur est survenue, inscription en double détectée."},
                status=status.HTTP_409_CONFLICT
            )

        # 4. Webhook sortant
        # Note : En production asynchrone, on utiliserait un Celery task : send_outgoing_webhook.delay(registration.id)
        # Pour ce test, on exécute de manière synchrone
        send_outgoing_webhook(registration)

        return Response(
            {"message": "Inscription réussie."},
            status=status.HTTP_201_CREATED
        )
