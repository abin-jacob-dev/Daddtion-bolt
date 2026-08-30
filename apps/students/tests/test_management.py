from datetime import date

from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import User, UserRole
from apps.students.models import StudentProfile


class StudentManagementTests(TestCase):
    def setUp(self):
        self.teacher = User.objects.create_user(
            email="teacher@example.com", password="password-123", role=UserRole.TEACHER
        )
        self.client.force_login(self.teacher)

    def test_teacher_can_create_student_with_login(self):
        response = self.client.post(
            reverse("students:create"),
            {
                "full_name": "Athul",
                "email": "athul@example.com",
                "account_password": "student-pass-123",
                "date_of_joining": "2026-01-01",
                "is_active": "on",
            },
        )
        self.assertRedirects(response, reverse("students:list"))
        student = StudentProfile.objects.get(full_name="Athul")
        self.assertEqual(student.user.role, UserRole.STUDENT)
        self.assertTrue(student.user.check_password("student-pass-123"))

    def test_deactivation_is_soft_and_disables_login(self):
        student_user = User.objects.create_user(
            email="athul@example.com", password="password-123", role=UserRole.STUDENT
        )
        student = StudentProfile.objects.create(
            user=student_user, full_name="Athul", date_of_joining=date(2026, 1, 1)
        )
        response = self.client.post(reverse("students:deactivate", args=[student.pk]))
        self.assertRedirects(response, reverse("students:list"))
        student.refresh_from_db()
        student_user.refresh_from_db()
        self.assertFalse(student.is_active)
        self.assertFalse(student_user.is_active)
        self.assertTrue(StudentProfile.objects.filter(pk=student.pk).exists())

    def test_hard_delete_requires_soft_delete_and_removes_history(self):
        from apps.attendance.models import AttendanceRecord, AttendanceRecordStatus, AttendanceSession

        student_user = User.objects.create_user(
            email="delete-me@example.com", password="password-123", role=UserRole.STUDENT
        )
        student = StudentProfile.objects.create(
            user=student_user, full_name="Delete Me", date_of_joining=date(2026, 1, 1)
        )
        session = AttendanceSession.objects.create(
            date=date(2026, 1, 2),
            status="SUBMITTED",
            created_by=self.teacher,
        )
        record = AttendanceRecord.objects.create(
            student=student,
            attendance_session=session,
            status=AttendanceRecordStatus.PRESENT,
            updated_by=self.teacher,
        )

        response = self.client.post(reverse("students:hard_delete", args=[student.pk]))
        self.assertRedirects(response, reverse("students:list"))
        self.assertTrue(StudentProfile.objects.filter(pk=student.pk).exists())
        self.assertTrue(AttendanceRecord.objects.filter(pk=record.pk).exists())

        self.client.post(reverse("students:deactivate", args=[student.pk]))
        response = self.client.post(reverse("students:hard_delete", args=[student.pk]))
        self.assertRedirects(response, reverse("students:list"))
        self.assertFalse(StudentProfile.objects.filter(pk=student.pk).exists())
        self.assertFalse(User.objects.filter(pk=student_user.pk).exists())
        self.assertFalse(AttendanceRecord.objects.filter(pk=record.pk).exists())

    def test_student_role_cannot_hard_delete(self):
        student_user = User.objects.create_user(
            email="student-delete@example.com", password="password-123", role=UserRole.STUDENT
        )
        student = StudentProfile.objects.create(
            user=student_user, full_name="Protected Student", date_of_joining=date(2026, 1, 1)
        )
        self.client.force_login(student_user)
        response = self.client.post(reverse("students:hard_delete", args=[student.pk]))
        self.assertEqual(response.status_code, 403)
        self.assertTrue(StudentProfile.objects.filter(pk=student.pk).exists())

    def test_student_cannot_access_management(self):
        student = User.objects.create_user(
            email="student@example.com", password="password-123", role=UserRole.STUDENT
        )
        self.client.force_login(student)
        response = self.client.get(reverse("students:list"))
        self.assertEqual(response.status_code, 403)
