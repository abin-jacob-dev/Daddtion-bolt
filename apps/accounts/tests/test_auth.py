from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import User, UserRole


class AuthenticationFlowTests(TestCase):
    def setUp(self):
        self.teacher = User.objects.create_user(
            email="teacher@example.com", password="password-123", role=UserRole.TEACHER
        )
        self.student = User.objects.create_user(
            email="student@example.com", password="password-123", role=UserRole.STUDENT
        )

    def test_teacher_login_redirects_to_teacher_dashboard(self):
        response = self.client.post(reverse("accounts:login"), {"username": "teacher@example.com", "password": "password-123"})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("accounts:home"))
        follow = self.client.get(reverse("accounts:home"))
        self.assertRedirects(follow, reverse("accounts:teacher_dashboard"))

    def test_student_cannot_open_teacher_dashboard(self):
        self.client.force_login(self.student)
        response = self.client.get(reverse("accounts:teacher_dashboard"))
        self.assertEqual(response.status_code, 403)

    def test_anonymous_user_is_sent_to_login(self):
        response = self.client.get(reverse("accounts:teacher_dashboard"))
        self.assertRedirects(
            response,
            "{}?next={}".format(
                reverse("accounts:login"),
                reverse("accounts:teacher_dashboard"),
            ),
        )
