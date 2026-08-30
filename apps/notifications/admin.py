from django.contrib import admin

from .models import NotificationDelivery


@admin.register(NotificationDelivery)
class NotificationDeliveryAdmin(admin.ModelAdmin):
    list_display = ("kind", "recipient_email", "status", "attempts", "sent_at")
    list_filter = ("kind", "status")
    search_fields = ("recipient_email", "last_error")
    readonly_fields = ("created_at", "updated_at", "sent_at")
