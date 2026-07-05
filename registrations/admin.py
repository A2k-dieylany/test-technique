from django.contrib import admin
from .models import Registration

@admin.register(Registration)
class RegistrationAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'phone_whatsapp', 'city', 'webhook_sent', 'created_at')
    search_fields = ('name', 'email', 'phone_whatsapp')
    list_filter = ('webhook_sent', 'city')
