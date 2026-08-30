from datetime import date
from unittest.mock import patch

from django.core import mail
from django.test import TestCase, override_settings

from apps.accounts.models import User, UserRole
from apps.attendance.models import AttendanceRecord, AttendanceRecordStatus
from apps.attendance.services import submit_attendance
from apps.students.models import StudentProfile

from ..models import DeliveryStatus, NotificationDelivery, NotificationKind
from ..services import (
    remind_teachers_if_missing,
    send_absence_notification,
    send_monthly_report,
)
from ..tasks import remind_teachers_if_missing_task, send_monthly_reports_task


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class NotificationServiceTests(TestCase):
    def setUp(self):
        self.teacher = User.objects.create_user(
            email="teacher@example.com", password="password-123", role=UserRole.TEACHER
        )
        self.student_user = User.objects.create_user(
            email="student@example.com", password="password-123", role=UserRole.STUDENT
        )
        self.student = StudentProfile.objects.create(
            user=self.student_user, full_name="Athul", date_of_joining=date(2026, 1, 1)
        )

    def test_absence_delivery_is_idempotent(self):
        session = submit_attendance(
            attendance_date=date(2026, 8, 30),
            absent_student_ids=[self.student.pk],
            actor=self.teacher,
        )
        record = AttendanceRecord.objects.get(
            attendance_session=session, student=self.student, status=AttendanceRecordStatus.ABSENT
        )

        first = send_absence_notification(record.pk)
        second = send_absence_notification(record.pk)

        self.assertEqual(first.pk, second.pk)
        self.assertEqual(NotificationDelivery.objects.count(), 1)
        self.assertEqual(second.status, DeliveryStatus.SENT)
        self.assertEqual(len(mail.outbox), 1)

    def test_absence_retry_reuses_legacy_delivery_without_key(self):
        session = submit_attendance(
            attendance_date=date(2026, 8, 29),
            absent_student_ids=[self.student.pk],
            actor=self.teacher,
        )
        record = AttendanceRecord.objects.get(
            attendance_session=session, student=self.student, status=AttendanceRecordStatus.ABSENT
        )
        legacy = NotificationDelivery.objects.create(
            attendance_record=record,
            recipient_email="student@example.com",
            kind=NotificationKind.ABSENCE,
            status=DeliveryStatus.SENT,
            attempts=1,
        )

        delivery = send_absence_notification(record.pk)

        legacy.refresh_from_db()
        self.assertEqual(delivery.pk, legacy.pk)
        self.assertEqual(legacy.idempotency_key, "absence:{}:student@example.com".format(record.pk))
        self.assertEqual(NotificationDelivery.objects.count(), 1)
        self.assertEqual(len(mail.outbox), 0)

    def test_failed_delivery_is_recorded(self):
        session = submit_attendance(
            attendance_date=date(2026, 8, 30),
            absent_student_ids=[self.student.pk],
            actor=self.teacher,
        )
        record = AttendanceRecord.objects.get(attendance_session=session, student=self.student)
        with patch("apps.notifications.services.send_mail", side_effect=RuntimeError("SMTP down")):
            with self.assertRaises(RuntimeError):
                send_absence_notification(record.pk)
        delivery = NotificationDelivery.objects.get()
        self.assertEqual(delivery.status, DeliveryStatus.FAILED)
        self.assertEqual(delivery.attempts, 1)

    def test_monthly_report_is_idempotent_and_uses_summary(self):
        session = submit_attendance(
            attendance_date=date(2026, 8, 1),
            absent_student_ids=[],
            actor=self.teacher,
        )
        first = send_monthly_report(self.student.pk, 2026, 8)
        second = send_monthly_report(self.student.pk, 2026, 8)
        self.assertEqual(first.pk, second.pk)
        self.assertEqual(first.kind, NotificationKind.MONTHLY_REPORT)
        self.assertEqual(first.status, DeliveryStatus.SENT)
        self.assertEqual(first.attempts, 1)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("1 present, 0 absent", mail.outbox[0].body)

    def test_missing_attendance_reminder_is_idempotent_and_skips_submitted_date(self):
        sent = remind_teachers_if_missing("2026-08-30")
        self.assertEqual(sent, 1)
        self.assertEqual(NotificationDelivery.objects.filter(kind=NotificationKind.TEACHER_REMINDER).count(), 1)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(remind_teachers_if_missing(date(2026, 8, 30)), 0)
        self.assertEqual(len(mail.outbox), 1)

        submit_attendance(
            attendance_date=date(2026, 8, 31),
            absent_student_ids=[],
            actor=self.teacher,
        )
        self.assertEqual(remind_teachers_if_missing(date(2026, 8, 31)), 0)

    def test_celery_registers_all_notification_tasks(self):
        from config.celery import app

        app.loader.import_task_module("apps.notifications.tasks")
        self.assertIn(
            "apps.notifications.tasks.send_absence_notification_task",
            app.tasks,
        )
        self.assertIn(
            "apps.notifications.tasks.send_monthly_reports_task",
            app.tasks,
        )
        self.assertIn(
            "apps.notifications.tasks.remind_teachers_if_missing_task",
            app.tasks,
        )

    @override_settings(NOTIFICATIONS_ENABLED=False)
    def test_scheduled_tasks_are_noops_when_disabled(self):
        self.assertEqual(send_monthly_reports_task(), 0)
        self.assertEqual(remind_teachers_if_missing_task("2026-08-30"), 0)
        self.assertFalse(NotificationDelivery.objects.exists())
