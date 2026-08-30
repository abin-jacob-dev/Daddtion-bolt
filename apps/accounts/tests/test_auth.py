from django.test import TestCase, override_settings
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

    def test_login_accepts_back4app_https_origin(self):
        from django.test import Client, override_settings

        client = Client(enforce_csrf_checks=True)
        with override_settings(
            DEBUG=False,
            ALLOWED_HOSTS=["daddiction-84txb1tk.b4a.run"],
            CSRF_TRUSTED_ORIGINS=["https://daddiction-84txb1tk.b4a.run"],
            SECURE_SSL_REDIRECT=False,
        ):
            login_page = client.get(
                reverse("accounts:login"),
                secure=True,
                HTTP_HOST="daddiction-84txb1tk.b4a.run",
                HTTP_ORIGIN="https://daddiction-84txb1tk.b4a.run",
            )
            csrf_token = login_page.cookies["csrftoken"].value
            response = client.post(
                reverse("accounts:login"),
                {
                    "username": "teacher@example.com",
                    "password": "password-123",
                    "csrfmiddlewaretoken": csrf_token,
                },
                secure=True,
                HTTP_HOST="daddiction-84txb1tk.b4a.run",
                HTTP_ORIGIN="https://daddiction-84txb1tk.b4a.run",
                HTTP_REFERER="https://daddiction-84txb1tk.b4a.run/login/",
            )
        self.assertEqual(login_page.status_code, 200)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("accounts:home"))

    def test_changing_back4app_origin_and_public_url_are_trusted(self):
        from django.conf import settings

        self.assertIn("https://*.b4a.run", settings.CSRF_TRUSTED_ORIGINS)

    def test_entrypoint_seeds_fixed_test_accounts_only_when_enabled(self):
        from pathlib import Path

        entrypoint = (Path(__file__).resolve().parents[3] / "entrypoint.sh").read_text()
        self.assertIn("python manage.py migrate --noinput", entrypoint)
        self.assertIn('if [ "${SEED_TEST_USERS:-false}" = "true" ]', entrypoint)
        self.assertIn('0.0.0.0:${PORT:-8000}', entrypoint)
        self.assertIn("python manage.py seed_test_users", entrypoint)
        self.assertIn("/tmp/daddiction-test-users-credentials.txt", entrypoint)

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
