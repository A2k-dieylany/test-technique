from django.contrib import admin
from .models import Order, PaymentEvent

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('reference', 'amount', 'status', 'customer_email', 'created_at')
    search_fields = ('reference', 'customer_email')
    list_filter = ('status',)

@admin.register(PaymentEvent)
class PaymentEventAdmin(admin.ModelAdmin):
    list_display = ('transaction_id', 'order', 'status', 'amount', 'processed', 'created_at')
    search_fields = ('transaction_id', 'order__reference')
    list_filter = ('status', 'processed')
