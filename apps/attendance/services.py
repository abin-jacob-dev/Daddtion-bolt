from collections.abc import Iterable
import logging

from django.conf import settings
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from apps.students.models import StudentProfile

logger = logging.getLogger(__name__)


from .models import (
    AttendanceRecord,
    AttendanceRecordStatus,
    AttendanceSession,
    AttendanceSessionStatus,
)


def _require_teacher(actor):
    if not actor or not actor.is_authenticated or not actor.is_teacher:
        raise PermissionDenied("Only a teacher or super admin can manage attendance.")


def _normalise_ids(student_ids: Iterable) -> set[int]:
    try:
        return {int(student_id) for student_id in student_ids}
    except (TypeError, ValueError) as exc:
        raise ValidationError("Student IDs must be valid integers.") from exc


def submit_attendance(*, attendance_date, absent_student_ids=(), notes_by_student=None, actor):
    """Create or edit one submitted attendance session transactionally."""
    _require_teacher(actor)
    absent_ids = _normalise_ids(absent_student_ids)
    notes = {int(key): value for key, value in (notes_by_student or {}).items()}

    with transaction.atomic():
        session, created = AttendanceSession.objects.get_or_create(
            date=attendance_date,
            defaults={
                "status": AttendanceSessionStatus.SUBMITTED,
                "created_by": actor,
                "updated_by": actor,
            },
        )
        session = AttendanceSession.objects.select_for_update().get(pk=session.pk)
        if not created and session.status == AttendanceSessionStatus.CLUB_LEAVE:
            raise ValidationError("This date is marked as club leave and cannot be submitted as attendance.")

        active_students = StudentProfile.objects.filter(
            is_active=True,
            date_of_joining__lte=attendance_date,
        )
        active_ids = set(active_students.values_list("id", flat=True))
        historical_ids = set(
            session.records.values_list("student_id", flat=True)
        ) if not created else set()
        eligible_ids = active_ids | historical_ids

        invalid_ids = absent_ids - eligible_ids
        invalid_note_ids = set(notes) - eligible_ids
        if invalid_ids or invalid_note_ids:
            raise ValidationError("Attendance contains a student who is not eligible for this date.")

        session.status = AttendanceSessionStatus.SUBMITTED
        session.leave_reason = ""
        session.submission_time = timezone.now()
        session.updated_by = actor
        session.save(update_fields=["status", "leave_reason", "submission_time", "updated_by", "updated_at"])

        for student_id in sorted(eligible_ids):
            AttendanceRecord.objects.update_or_create(
                student_id=student_id,
                attendance_session=session,
                defaults={
                    "status": (
                        AttendanceRecordStatus.ABSENT
                        if student_id in absent_ids
                        else AttendanceRecordStatus.PRESENT
                    ),
                    "note": notes.get(student_id, ""),
                    "updated_by": actor,
                },
            )

        if settings.NOTIFICATIONS_ENABLED:
            from apps.notifications.tasks import send_absence_notification_task

            absent_record_ids = list(
                AttendanceRecord.objects.filter(
                    attendance_session=session,
                    status=AttendanceRecordStatus.ABSENT,
                ).values_list("id", flat=True)
            )
            def enqueue_notifications(record_ids=absent_record_ids):
                try:
                    for record_id in record_ids:
                        send_absence_notification_task.delay(record_id)
                except Exception:
                    logger.exception("Could not enqueue absence notifications")

            transaction.on_commit(enqueue_notifications)

    return session


def mark_club_leave(*, leave_date, reason="", actor):
    """Create or update a club-leave session without attendance records."""
    _require_teacher(actor)

    with transaction.atomic():
        session, created = AttendanceSession.objects.get_or_create(
            date=leave_date,
            defaults={
                "status": AttendanceSessionStatus.CLUB_LEAVE,
                "leave_reason": reason,
                "created_by": actor,
                "updated_by": actor,
            },
        )
        session = AttendanceSession.objects.select_for_update().get(pk=session.pk)
        if not created and session.status == AttendanceSessionStatus.SUBMITTED:
            raise ValidationError("Submitted attendance exists for this date.")

        session.status = AttendanceSessionStatus.CLUB_LEAVE
        session.leave_reason = reason
        session.updated_by = actor
        session.submission_time = timezone.now()
        session.save(update_fields=["status", "leave_reason", "updated_by", "submission_time", "updated_at"])
        session.records.all().delete()

    return session
