from django.db import models
from django.utils import timezone

from apps.attendance.models import AttendanceRecord


class NotificationKind(models.TextChoices):
    ABSENCE = "ABSENCE", "Absence notification"
    MONTHLY_REPORT = "MONTHLY_REPORT", "Monthly report"
    TEACHER_REMINDER = "TEACHER_REMINDER", "Teacher reminder"


class DeliveryStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    SENT = "SENT", "Sent"
    FAILED = "FAILED", "Failed"


class NotificationDelivery(models.Model):
    attendance_record = models.ForeignKey(
        AttendanceRecord,
        on_delete=models.CASCADE,
        related_name="notification_deliveries",
        blank=True,
        null=True,
    )
    recipient_email = models.EmailField()
    kind = models.CharField(max_length=30, choices=NotificationKind.choices)
    idempotency_key = models.CharField(max_length=255, unique=True, null=True, blank=True)
    status = models.CharField(max_length=10, choices=DeliveryStatus.choices, default=DeliveryStatus.PENDING)
    attempts = models.PositiveIntegerField(default=0)
    last_error = models.TextField(blank=True)
    sent_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["attendance_record", "recipient_email", "kind"],
                name="unique_notification_delivery",
            )
        ]
        indexes = [models.Index(fields=["status", "kind"])]

    def __str__(self):
        return "{}: {} ({})".format(self.kind, self.recipient_email, self.status)
