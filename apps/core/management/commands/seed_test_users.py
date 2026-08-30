from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User, UserRole
from apps.students.models import StudentProfile


TEST_USERS = (
    {
        "key": "SUPER_ADMIN",
        "email": "superadmin.test@daddiction.local",
        "password": "DA-Test-SuperAdmin-2026!",
        "role": UserRole.SUPER_ADMIN,
    },
    {
        "key": "TEACHER",
        "email": "teacher.test@daddiction.local",
        "password": "DA-Test-Teacher-2026!",
        "role": UserRole.TEACHER,
    },
    {
        "key": "STUDENT",
        "email": "student.test@daddiction.local",
        "password": "DA-Test-Student-2026!",
        "role": UserRole.STUDENT,
    },
)


class Command(BaseCommand):
    help = "Create or reset local test accounts for every application role."

    def add_arguments(self, parser):
        parser.add_argument(
            "--output",
            default="test_users_credentials.txt",
            help="Credential file path relative to BASE_DIR unless absolute.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        users = {}
        for definition in TEST_USERS:
            user, _ = User.objects.get_or_create(
                email=definition["email"],
                defaults={"role": definition["role"]},
            )
            user.role = definition["role"]
            user.is_active = True
            user.is_staff = definition["role"] == UserRole.SUPER_ADMIN
            user.is_superuser = definition["role"] == UserRole.SUPER_ADMIN
            user.set_password(definition["password"])
            user.save(
                update_fields=[
                    "role",
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "password",
                    "updated_at",
                ]
            )
            users[definition["key"]] = user

        student = users["STUDENT"]
        StudentProfile.objects.get_or_create(
            user=student,
            defaults={
                "full_name": "Test Student",
                "contact_email": student.email,
                "date_of_joining": timezone.localdate(),
            },
        )

        output = Path(options["output"])
        if not output.is_absolute():
            output = Path(settings.BASE_DIR) / output
        output.parent.mkdir(parents=True, exist_ok=True)
        lines = [
            "DA Attendance local test credentials",
            "WARNING: test-only credentials; never use these in production.",
            "",
        ]
        for definition in TEST_USERS:
            lines.extend(
                [
                    "[{}]".format(definition["key"]),
                    "email={}".format(definition["email"]),
                    "password={}".format(definition["password"]),
                    "role={}".format(definition["role"]),
                    "",
                ]
            )
        output.write_text("\n".join(lines), encoding="utf-8")
        output.chmod(0o600)

        self.stdout.write(self.style.SUCCESS("Created/updated 3 local test users."))
        self.stdout.write("Credentials written to {}".format(output))
