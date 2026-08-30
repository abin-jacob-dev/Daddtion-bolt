from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.students.models import StudentProfile


class AttendanceSessionStatus(models.TextChoices):
    SUBMITTED = "SUBMITTED", "Submitted"
    CLUB_LEAVE = "CLUB_LEAVE", "Club leave"


class AttendanceRecordStatus(models.TextChoices):
    PRESENT = "PRESENT", "Present"
    ABSENT = "ABSENT", "Absent"


class AttendanceSession(models.Model):
    date = models.DateField(unique=True)
    status = models.CharField(max_length=20, choices=AttendanceSessionStatus.choices)
    submission_time = models.DateTimeField(default=timezone.now)
    leave_reason = models.CharField(max_length=255, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_attendance_sessions",
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="updated_attendance_sessions",
        blank=True,
        null=True,
    )
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date"]
        indexes = [models.Index(fields=["status", "date"])]

    def __str__(self):
        return "{} ({})".format(self.date, self.get_status_display())


class AttendanceRecord(models.Model):
    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.PROTECT,
        related_name="attendance_records",
    )
    attendance_session = models.ForeignKey(
        AttendanceSession,
        on_delete=models.CASCADE,
        related_name="records",
    )
    status = models.CharField(max_length=10, choices=AttendanceRecordStatus.choices)
    note = models.TextField(blank=True)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="updated_attendance_records",
        blank=True,
        null=True,
    )
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["student__full_name", "student_id"]
        constraints = [
            models.UniqueConstraint(
                fields=["student", "attendance_session"],
                name="unique_student_attendance_session",
            )
        ]
        indexes = [
            models.Index(fields=["student", "status"]),
            models.Index(fields=["attendance_session", "status"]),
        ]

    def __str__(self):
        return "{} - {} - {}".format(
            self.student,
            self.get_status_display(),
            self.attendance_session.date,
        )
