from calendar import monthrange
from datetime import date, timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone

from apps.accounts.models import User, UserRole
from apps.attendance.models import AttendanceRecord, AttendanceSession
from apps.analytics.services import student_summary
from apps.students.models import StudentProfile

from .models import DeliveryStatus, NotificationDelivery, NotificationKind


def _as_date(value):
    if value is None:
        return timezone.localdate()
    if isinstance(value, date):
        return value
    return date.fromisoformat(value)


def _delivery(*, key, email, kind, attendance_record=None):
    delivery = NotificationDelivery.objects.filter(idempotency_key=key).first()
    if delivery:
        return delivery

    # Preserve deliveries created before idempotency_key was introduced. The
    # legacy constraint is still authoritative for absence records, so reuse
    # that row and attach the deterministic key instead of inserting a clone.
    if attendance_record is not None:
        delivery = NotificationDelivery.objects.filter(
            attendance_record=attendance_record,
            recipient_email=email,
            kind=kind,
        ).first()
        if delivery:
            if not delivery.idempotency_key:
                delivery.idempotency_key = key
                delivery.save(update_fields=["idempotency_key", "updated_at"])
            return delivery

    delivery, _ = NotificationDelivery.objects.get_or_create(
        idempotency_key=key,
        defaults={
            "attendance_record": attendance_record,
            "recipient_email": email,
            "kind": kind,
        },
    )
    return delivery


def _send_delivery(delivery, subject, message):
    if delivery.status == DeliveryStatus.SENT:
        return delivery

    delivery.attempts += 1
    try:
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[delivery.recipient_email],
            fail_silently=False,
        )
    except Exception as exc:
        delivery.status = DeliveryStatus.FAILED
        delivery.last_error = str(exc)[:2000]
        delivery.save(update_fields=["attempts", "status", "last_error", "updated_at"])
        raise

    delivery.status = DeliveryStatus.SENT
    delivery.sent_at = timezone.now()
    delivery.last_error = ""
    delivery.save(update_fields=["attempts", "status", "sent_at", "last_error", "updated_at"])
    return delivery


def send_absence_notification(record_id):
    record = AttendanceRecord.objects.select_related(
        "student__user", "attendance_session"
    ).get(pk=record_id)
    email = record.student.contact_email or (
        record.student.user.email if record.student.user else ""
    )
    if not email:
        return None

    key = "absence:{}:{}".format(record.pk, email.lower())
    delivery = _delivery(
        key=key,
        email=email,
        kind=NotificationKind.ABSENCE,
        attendance_record=record,
    )
    return _send_delivery(
        delivery,
        "DA Attendance Notification",
        "You were marked absent for the Daddiction dance club session on {}.".format(
            record.attendance_session.date
        ),
    )


def previous_month(reference=None):
    reference = reference or timezone.localdate()
    first = reference.replace(day=1)
    previous = first - timedelta(days=1)
    return previous.year, previous.month


def send_monthly_report(student_id, year, month):
    student = StudentProfile.objects.select_related("user").get(pk=student_id)
    email = student.contact_email or (student.user.email if student.user else "")
    if not email:
        return None

    start = date(year, month, 1)
    end = date(year, month, monthrange(year, month)[1])
    summary = student_summary(student, start, end)
    key = "monthly-report:{}:{:04d}-{:02d}:{}".format(student.pk, year, month, email.lower())
    delivery = _delivery(key=key, email=email, kind=NotificationKind.MONTHLY_REPORT)
    message = (
        "Your DA attendance report for {}/{}: {} present, {} absent, "
        "{} working days, attendance {}%."
    ).format(month, year, summary["present_days"], summary["absent_days"], summary["working_days"], summary["percentage"])
    return _send_delivery(delivery, "DA Monthly Attendance Report", message)


def send_teacher_reminder(email, attendance_date):
    attendance_date = _as_date(attendance_date)
    key = "teacher-reminder:{}:{}".format(attendance_date.isoformat(), email.lower())
    delivery = _delivery(key=key, email=email, kind=NotificationKind.TEACHER_REMINDER)
    return _send_delivery(
        delivery,
        "DA Attendance Reminder",
        "Attendance has not been submitted for {}. Please review the club register.".format(
            attendance_date
        ),
    )


def remind_teachers_if_missing(attendance_date=None):
    attendance_date = _as_date(attendance_date)
    if AttendanceSession.objects.filter(date=attendance_date).exists():
        return 0
    sent = 0
    teachers = User.objects.filter(
        role__in=[UserRole.TEACHER, UserRole.SUPER_ADMIN],
        is_active=True,
    ).exclude(email="")
    for teacher in teachers:
        key = "teacher-reminder:{}:{}".format(attendance_date.isoformat(), teacher.email.lower())
        existing = NotificationDelivery.objects.filter(idempotency_key=key).first()
        previous_status = existing.status if existing else None
        delivery = send_teacher_reminder(teacher.email, attendance_date)
        if delivery and delivery.status == DeliveryStatus.SENT and previous_status != DeliveryStatus.SENT:
            sent += 1
    return sent
