from django.db import models
import uuid

class Registration(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=150)
    email = models.EmailField(unique=True)
    phone_whatsapp = models.CharField(max_length=20, unique=True)
    city = models.CharField(max_length=100)
    
    webhook_sent = models.BooleanField(default=False)
    webhook_attempts = models.IntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.email})"
