from datetime import date

from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import User, UserRole
from apps.attendance.models import AttendanceRecordStatus, AttendanceSessionStatus
from apps.attendance.services import mark_club_leave, submit_attendance
from apps.students.models import StudentProfile

from .services import (
    attendance_breakdown,
    daily_attendance,
    leaderboard,
    most_absent,
    monthly_trend,
    monthly_student_attendance,
    student_month_grid,
    student_summary,
)


class AnalyticsServiceTests(TestCase):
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

    def test_student_summary_excludes_club_leave(self):
        self.assertEqual(
            student_summary(self.student, date(2026, 8, 1), date(2026, 8, 3)),
            {"working_days": 2, "present_days": 1, "absent_days": 1, "percentage": 50.0},
        )

    def test_leaderboard_orders_by_percentage_then_name(self):
        rows = leaderboard("all_time")
        self.assertEqual(rows[0]["student"], self.other)
        self.assertEqual(rows[0]["percentage"], 100.0)

    def test_student_analytics_isolated_from_teacher_and_other_student(self):
        self.client.force_login(self.student_user)
        response = self.client.get(reverse("student_analytics:my_analytics"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Athul")
        self.assertNotContains(response, "Rahul")
        self.assertEqual(
            self.client.get(reverse("teacher_analytics:club")).status_code,
            403,
        )
        self.assertEqual(
            self.client.get(reverse("teacher_analytics:student", args=[self.other.pk])).status_code,
            403,
        )

    def test_attendance_breakdown_excludes_club_leave(self):
        self.assertEqual(
            attendance_breakdown(date(2026, 8, 1), date(2026, 8, 3)),
            {
                "present": 3,
                "absent": 1,
                "total": 4,
                "present_percentage": 75.0,
                "absent_percentage": 25.0,
            },
        )

    def test_monthly_trend_contains_only_submitted_sessions(self):
        self.assertEqual(
            monthly_trend(2026, 8),
            [
                {"date": "2026-08-01", "percentage": 50.0},
                {"date": "2026-08-02", "percentage": 100.0},
            ],
        )

    def test_monthly_student_attendance_returns_days_and_percentages(self):
        rows = monthly_student_attendance(2026, 8)
        self.assertEqual(
            rows,
            [
                {
                    "name": "Athul",
                    "present_days": 1,
                    "absent_days": 1,
                    "working_days": 2,
                    "percentage": 50.0,
                },
                {
                    "name": "Rahul",
                    "present_days": 2,
                    "absent_days": 0,
                    "working_days": 2,
                    "percentage": 100.0,
                },
            ],
        )

        rows = most_absent("all_time")
        self.assertEqual(rows[0]["student"], self.student)
        self.assertEqual(rows[0]["absent_days"], 1)

    def test_teacher_chart_endpoints_return_analytics_data(self):
        self.client.force_login(self.teacher)
        monthly = self.client.get(
            reverse("teacher_analytics:monthly_chart_data"),
            {"year": 2026, "month": 8},
        )
        monthly_students = self.client.get(
            reverse("teacher_analytics:monthly_student_chart_data"),
            {"year": 2026, "month": 8},
        )
        breakdown = self.client.get(reverse("teacher_analytics:breakdown_data"))
        self.assertEqual(monthly.status_code, 200)
        self.assertEqual(monthly_students.status_code, 200)
        self.assertEqual(len(monthly.json()["data"]), 2)
        self.assertEqual(monthly_students.json()["data"][0]["percentage"], 50.0)
        self.assertEqual(breakdown.json()["absent"], 1)

    def test_student_calendar_is_month_grid_and_isolated(self):
        self.client.force_login(self.student_user)
        response = self.client.get(
            reverse("student_attendance:calendar"),
            {"year": 2026, "month": 8},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "August 2026")
        self.assertContains(response, "Club leave")
        self.assertNotContains(response, "Rahul")
