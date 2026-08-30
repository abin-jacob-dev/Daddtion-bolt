from datetime import date

from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import User, UserRole
from apps.attendance.services import mark_club_leave, submit_attendance
from apps.students.models import StudentProfile

from .services import export_response, report_students


class ReportTests(TestCase):
    def setUp(self):
        self.teacher = User.objects.create_user(
            email="teacher@example.com", password="password-123", role=UserRole.TEACHER
        )
        self.student_user = User.objects.create_user(
            email="student@example.com", password="password-123", role=UserRole.STUDENT
        )
        self.student = StudentProfile.objects.create(
            user=self.student_user,
            full_name="Athul",
            date_of_joining=date(2026, 1, 1),
        )
        self.other = StudentProfile.objects.create(
            full_name="Rahul", date_of_joining=date(2026, 1, 1)
        )
        submit_attendance(
            attendance_date=date(2026, 8, 1),
            absent_student_ids=[self.student.pk],
            actor=self.teacher,
        )
        submit_attendance(
            attendance_date=date(2026, 8, 2),
            absent_student_ids=[],
            actor=self.teacher,
        )
        mark_club_leave(
            leave_date=date(2026, 8, 3), reason="Holiday", actor=self.teacher
        )

    def test_report_rows_reuse_attendance_rules(self):
        rows = report_students(start=date(2026, 8, 1), end=date(2026, 8, 3))
        athul = next(row for row in rows if row["name"] == "Athul")
        self.assertEqual(athul["working_days"], 2)
        self.assertEqual(athul["present_days"], 1)
        self.assertEqual(athul["absent_days"], 1)
        self.assertEqual(athul["percentage"], 50.0)

    def test_csv_xlsx_and_pdf_exports_have_expected_contract(self):
        rows = report_students(start=date(2026, 8, 1), end=date(2026, 8, 3))
        for export_format, content_type in (
            ("csv", "text/csv"),
            ("xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
            ("pdf", "application/pdf"),
        ):
            response = export_response(rows=rows, export_format=export_format)
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response["Content-Type"].startswith(content_type))
            self.assertIn("attachment; filename=", response["Content-Disposition"])
            self.assertTrue(response.content)

    def test_teacher_export_is_protected_and_range_is_applied(self):
        response = self.client.get(reverse("reports:export"), {"format": "csv"})
        self.assertEqual(response.status_code, 302)
        self.client.force_login(self.teacher)
        response = self.client.get(
            reverse("reports:export"),
            {"format": "csv", "from": "2026-08-01", "to": "2026-08-01"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"0.0", response.content)
        self.assertIn(b"100.0", response.content)

    def test_student_report_contains_only_own_row(self):
        self.client.force_login(self.student_user)
        response = self.client.get(reverse("student_reports:my_report"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Athul")
        self.assertNotContains(response, "Rahul")
