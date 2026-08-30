from datetime import date

from unittest.mock import patch

from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase, override_settings

from apps.accounts.models import User, UserRole
from apps.students.models import StudentProfile

from ..models import AttendanceRecord, AttendanceRecordStatus, AttendanceSessionStatus
from ..services import mark_club_leave, submit_attendance


class AttendanceServiceTests(TestCase):
    def setUp(self):
        self.teacher = User.objects.create_user(
            email="teacher@example.com",
            password="test-password",
            role=UserRole.TEACHER,
        )
        self.student_one = StudentProfile.objects.create(
            full_name="Athul", date_of_joining=date(2026, 1, 1)
        )
        self.student_two = StudentProfile.objects.create(
            full_name="Rahul", date_of_joining=date(2026, 1, 1)
        )
        self.inactive = StudentProfile.objects.create(
            full_name="Inactive", date_of_joining=date(2026, 1, 1), is_active=False
        )

    def test_absent_only_submission_makes_every_other_active_student_present(self):
        session = submit_attendance(
            attendance_date=date(2026, 8, 30),
            absent_student_ids=[self.student_two.pk],
            notes_by_student={self.student_two.pk: "Sick"},
            actor=self.teacher,
        )

        records = {
            record.student_id: record
            for record in AttendanceRecord.objects.filter(attendance_session=session)
        }
        self.assertEqual(len(records), 2)
        self.assertEqual(records[self.student_one.pk].status, AttendanceRecordStatus.PRESENT)
        self.assertEqual(records[self.student_two.pk].status, AttendanceRecordStatus.ABSENT)
        self.assertEqual(records[self.student_two.pk].note, "Sick")
        self.assertNotIn(self.inactive.pk, records)

    def test_edit_updates_existing_session_without_duplicate(self):
        session = submit_attendance(
            attendance_date=date(2026, 8, 30),
            absent_student_ids=[self.student_two.pk],
            actor=self.teacher,
        )
        edited = submit_attendance(
            attendance_date=date(2026, 8, 30),
            absent_student_ids=[],
            actor=self.teacher,
        )

        self.assertEqual(session.pk, edited.pk)
        self.assertEqual(edited.records.count(), 2)
        self.assertEqual(
            edited.records.get(student=self.student_two).status,
            AttendanceRecordStatus.PRESENT,
        )

    def test_club_leave_has_no_records_and_is_excluded_from_submission(self):
        session = mark_club_leave(
            leave_date=date(2026, 8, 31), reason="Holiday", actor=self.teacher
        )
        self.assertEqual(session.status, AttendanceSessionStatus.CLUB_LEAVE)
        self.assertEqual(session.records.count(), 0)
        with self.assertRaises(ValidationError):
            submit_attendance(
                attendance_date=date(2026, 8, 31), actor=self.teacher
            )

    def test_students_cannot_manage_attendance(self):
        student_user = User.objects.create_user(
            email="student@example.com",
            password="test-password",
            role=UserRole.STUDENT,
        )
        with self.assertRaises(PermissionDenied):
            submit_attendance(attendance_date=date(2026, 8, 30), actor=student_user)

    @override_settings(NOTIFICATIONS_ENABLED=True)
    def test_notification_enqueue_failure_does_not_break_attendance(self):
        with patch(
            "apps.notifications.tasks.send_absence_notification_task.delay",
            side_effect=RuntimeError("broker unavailable"),
        ):
            with self.captureOnCommitCallbacks(execute=True):
                session = submit_attendance(
                    attendance_date=date(2026, 9, 1),
                    absent_student_ids=[self.student_two.pk],
                    actor=self.teacher,
                )

        self.assertEqual(session.status, "SUBMITTED")
        self.assertEqual(session.records.filter(status=AttendanceRecordStatus.ABSENT).count(), 1)
