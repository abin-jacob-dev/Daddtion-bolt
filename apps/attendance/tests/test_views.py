from datetime import date

from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import User, UserRole
from apps.students.models import StudentProfile

from ..models import AttendanceRecord, AttendanceRecordStatus, AttendanceSessionStatus


class AttendanceViewTests(TestCase):
    def setUp(self):
        self.teacher = User.objects.create_user(
            email="teacher@example.com", password="password-123", role=UserRole.TEACHER
        )
        self.student_one = StudentProfile.objects.create(
            full_name="Athul", date_of_joining=date(2026, 1, 1)
        )
        self.student_two = StudentProfile.objects.create(
            full_name="Rahul", date_of_joining=date(2026, 1, 1)
        )
        self.client.force_login(self.teacher)

    def test_attendance_page_defaults_to_all_present_and_submits_absent_only(self):
        response = self.client.get(reverse("attendance:take"), {"date": "2026-08-30"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Unchecked rows will be marked Present")
        self.assertContains(response, "Athul")
        self.assertContains(response, "Rahul")

        response = self.client.post(
            reverse("attendance:take"),
            {
                "attendance_date": "2026-08-30",
                "absent_student_ids": [str(self.student_two.pk)],
                f"note_{self.student_two.pk}": "Sick",
            },
        )
        self.assertRedirects(
            response,
            "{}?date=2026-08-30".format(reverse("attendance:take")),
        )
        self.assertEqual(
            AttendanceRecord.objects.get(student=self.student_one).status,
            AttendanceRecordStatus.PRESENT,
        )
        absent = AttendanceRecord.objects.get(student=self.student_two)
        self.assertEqual(absent.status, AttendanceRecordStatus.ABSENT)
        self.assertEqual(absent.note, "Sick")

    def test_attendance_edit_keeps_one_session(self):
        self.client.post(
            reverse("attendance:take"),
            {"attendance_date": "2026-08-30", "absent_student_ids": [str(self.student_two.pk)]},
        )
        self.client.post(
            reverse("attendance:take"),
            {"attendance_date": "2026-08-30"},
        )
        self.assertEqual(AttendanceRecord.objects.count(), 2)
        self.assertEqual(
            AttendanceRecord.objects.get(student=self.student_two).status,
            AttendanceRecordStatus.PRESENT,
        )

    def test_leave_route_creates_session_without_records(self):
        response = self.client.post(
            reverse("attendance:club_leave"),
            {"leave_date": "2026-08-31", "reason": "Holiday"},
        )
        self.assertRedirects(
            response,
            "{}?date=2026-08-31".format(reverse("attendance:take")),
        )
        from ..models import AttendanceSession

        session = AttendanceSession.objects.get(date=date(2026, 8, 31))
        self.assertEqual(session.status, AttendanceSessionStatus.CLUB_LEAVE)
        self.assertFalse(AttendanceRecord.objects.exists())

    def test_student_cannot_open_attendance_page(self):
        student_user = User.objects.create_user(
            email="student@example.com", password="password-123", role=UserRole.STUDENT
        )
        self.client.force_login(student_user)
        response = self.client.get(reverse("attendance:take"))
        self.assertEqual(response.status_code, 403)
