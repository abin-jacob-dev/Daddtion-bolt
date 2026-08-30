import tempfile
from datetime import date
from pathlib import Path
from unittest.mock import patch

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import User, UserRole


class CoreViewTests(TestCase):
    def test_health_endpoint(self):
        response = self.client.get(reverse("core:health"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_health_endpoint_reports_database_failure(self):
        with patch("apps.core.views.connection.ensure_connection", side_effect=RuntimeError("db down")):
            response = self.client.get(reverse("core:health"))
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {"status": "error", "database": "unavailable"})

    def test_authenticated_shell_has_accessibility_controls(self):
        teacher = User.objects.create_user(
            email="teacher@example.com", password="password-123", role=UserRole.TEACHER
        )
        self.client.force_login(teacher)
        response = self.client.get(reverse("accounts:teacher_dashboard"))
        self.assertContains(response, 'aria-label="Primary navigation"')
        self.assertContains(response, 'data-theme-toggle')
        self.assertContains(response, 'href="#main-content"')

    def test_offline_page(self):
        response = self.client.get(reverse("core:offline"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "You are offline")

    def test_pwa_manifest_has_install_icons(self):
        import json
        from pathlib import Path
        from django.conf import settings

        manifest = json.loads((Path(settings.BASE_DIR) / "static/manifest.webmanifest").read_text())
        self.assertEqual(len(manifest["icons"]), 2)
        for icon in manifest["icons"]:
            self.assertTrue((Path(settings.BASE_DIR) / icon["src"].lstrip("/")).exists())

    def test_service_worker_does_not_cache_private_html(self):
        from pathlib import Path
        from django.conf import settings

        worker = (Path(settings.BASE_DIR) / "static/js/service-worker.js").read_text()
        self.assertIn('event.request.mode === "navigate"', worker)
        self.assertIn('caches.match("/offline/")', worker)
        self.assertNotIn('caches.put(event.request', worker)

    def test_documented_role_routes_render_and_enforce_isolation(self):
        from apps.students.models import StudentProfile

        teacher = User.objects.create_user(
            email="route-teacher@example.com", password="password-123", role=UserRole.TEACHER
        )
        student = User.objects.create_user(
            email="route-student@example.com", password="password-123", role=UserRole.STUDENT
        )
        profile = StudentProfile.objects.create(
            user=student,
            full_name="Route Student",
            contact_email=student.email,
        )
        teacher_routes = [
            ("accounts:teacher_dashboard", {}),
            ("students:list", {}),
            ("students:create", {}),
            ("students:detail", {"pk": profile.pk}),
            ("students:update", {"pk": profile.pk}),
            ("attendance:take", {}),
            ("attendance:club_leave", {}),
            ("teacher_analytics:club", {}),
            ("teacher_analytics:daily_chart_data", {}),
            ("teacher_analytics:monthly_chart_data", {}),
            ("teacher_analytics:breakdown_data", {}),
            ("teacher_analytics:most_absent", {}),
            ("teacher_analytics:student", {"pk": profile.pk}),
            ("reports:index", {}),
            ("reports:export", {}),
        ]
        shared_routes = [
            ("analytics:leaderboard", {}),
        ]
        student_routes = [
            ("accounts:student_dashboard", {}),
            ("student_attendance:my_attendance", {}),
            ("student_attendance:calendar", {}),
            ("student_analytics:my_analytics", {}),
            ("student_reports:my_report", {}),
        ]

        self.client.force_login(teacher)
        for name, kwargs in teacher_routes + shared_routes:
            with self.subTest(role="teacher", route=name):
                self.assertEqual(self.client.get(reverse(name, kwargs=kwargs)).status_code, 200)
        for name, kwargs in student_routes:
            with self.subTest(role="teacher", route=name):
                self.assertEqual(self.client.get(reverse(name, kwargs=kwargs)).status_code, 403)

        self.client.force_login(student)
        for name, kwargs in student_routes + shared_routes:
            with self.subTest(role="student", route=name):
                self.assertEqual(self.client.get(reverse(name, kwargs=kwargs)).status_code, 200)
        for name, kwargs in teacher_routes:
            with self.subTest(role="student", route=name):
                self.assertEqual(self.client.get(reverse(name, kwargs=kwargs)).status_code, 403)

        superadmin = User.objects.create_superuser(
            email="route-admin@example.com", password="password-123"
        )
        self.client.force_login(superadmin)
        for name, kwargs in teacher_routes + shared_routes:
            with self.subTest(role="super_admin", route=name):
                self.assertEqual(self.client.get(reverse(name, kwargs=kwargs)).status_code, 200)
        for name, kwargs in student_routes:
            with self.subTest(role="super_admin", route=name):
                self.assertEqual(self.client.get(reverse(name, kwargs=kwargs)).status_code, 403)

    def test_seed_test_users_command_is_idempotent(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "credentials.txt"
            call_command("seed_test_users", output=str(output))
            call_command("seed_test_users", output=str(output))

        users = User.objects.filter(email__endswith="@daddiction.local")
        self.assertEqual(users.count(), 3)
        self.assertEqual(
            User.objects.get(email="superadmin.test@daddiction.local").role,
            UserRole.SUPER_ADMIN,
        )
        self.assertEqual(
            User.objects.get(email="teacher.test@daddiction.local").role,
            UserRole.TEACHER,
        )
        student = User.objects.get(email="student.test@daddiction.local")
        self.assertEqual(student.role, UserRole.STUDENT)
        self.assertTrue(hasattr(student, "student_profile"))

    def test_documented_write_routes_execute(self):
        from apps.attendance.models import AttendanceRecord, AttendanceRecordStatus, AttendanceSession, AttendanceSessionStatus
        from apps.students.models import StudentProfile

        teacher = User.objects.create_user(
            email="workflow-teacher@example.com", password="password-123", role=UserRole.TEACHER
        )
        self.client.force_login(teacher)
        self.assertEqual(
            self.client.post(
                reverse("students:create"),
                {
                    "full_name": "Workflow Student",
                    "email": "workflow-student@example.com",
                    "account_password": "Workflow-Password-123!",
                    "date_of_joining": "2020-01-01",
                    "is_active": "on",
                },
            ).status_code,
            302,
        )
        student = StudentProfile.objects.get(contact_email="workflow-student@example.com")
        self.assertEqual(student.user.role, UserRole.STUDENT)

        attendance_date = date(2026, 12, 15)
        response = self.client.post(
            reverse("attendance:take"),
            {
                "attendance_date": attendance_date.isoformat(),
                "absent_student_ids": [str(student.pk)],
                "note_{}".format(student.pk): "Workflow note",
            },
        )
        self.assertEqual(response.status_code, 302)
        session = AttendanceSession.objects.get(date=attendance_date)
        self.assertEqual(session.status, AttendanceSessionStatus.SUBMITTED)
        record = AttendanceRecord.objects.get(attendance_session=session, student=student)
        self.assertEqual(record.status, AttendanceRecordStatus.ABSENT)
        self.assertEqual(record.note, "Workflow note")

        leave_date = date(2026, 12, 16)
        response = self.client.post(
            reverse("attendance:club_leave"),
            {"leave_date": leave_date.isoformat(), "reason": "Workflow holiday"},
        )
        self.assertEqual(response.status_code, 302)
        leave = AttendanceSession.objects.get(date=leave_date)
        self.assertEqual(leave.status, AttendanceSessionStatus.CLUB_LEAVE)
        self.assertFalse(leave.records.exists())

        response = self.client.post(reverse("students:deactivate", args=[student.pk]))
        self.assertEqual(response.status_code, 302)
        student.refresh_from_db()
        self.assertFalse(student.is_active)
        self.assertFalse(student.user.is_active)

        response = self.client.post(reverse("students:reactivate", args=[student.pk]))
        self.assertEqual(response.status_code, 302)
        student.refresh_from_db()
        self.assertTrue(student.is_active)
        self.assertTrue(student.user.is_active)
