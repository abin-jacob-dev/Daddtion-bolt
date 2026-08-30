from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import UserRole

from .models import StudentProfile


class StudentService:
    @staticmethod
    @transaction.atomic
    def create(*, cleaned_data, actor):
        email = cleaned_data.pop("email", "")
        password = cleaned_data.pop("account_password", "")
        is_active = cleaned_data.get("is_active", True)
        user = None
        if email and password:
            user = get_user_model().objects.create_user(
                email=email,
                password=password,
                role=UserRole.STUDENT,
                is_active=is_active,
            )
        student = StudentProfile.objects.create(
            user=user,
            contact_email=email,
            **cleaned_data,
        )
        return student

    @staticmethod
    @transaction.atomic
    def update(*, student, cleaned_data, actor):
        email = cleaned_data.pop("email", "")
        password = cleaned_data.pop("account_password", "")
        if student.user:
            student.user.email = email or student.user.email
            student.user.is_active = cleaned_data.get("is_active", student.is_active)
            if password:
                student.user.set_password(password)
            student.user.save(update_fields=["email", "is_active", "password", "updated_at"] if password else ["email", "is_active", "updated_at"])
        elif email and password:
            student.user = get_user_model().objects.create_user(
                email=email,
                password=password,
                role=UserRole.STUDENT,
                is_active=cleaned_data.get("is_active", True),
            )
        student.contact_email = email
        for field, value in cleaned_data.items():
            setattr(student, field, value)
        student.save()
        return student

    @staticmethod
    @transaction.atomic
    def deactivate(*, student, actor):
        student.is_active = False
        student.deactivated_at = timezone.now()
        student.deactivated_by = actor
        student.save(update_fields=["is_active", "deactivated_at", "deactivated_by", "updated_at"])
        if student.user:
            student.user.is_active = False
            student.user.save(update_fields=["is_active", "updated_at"])
        return student

    @staticmethod
    @transaction.atomic
    def reactivate(*, student):
        student.is_active = True
        student.deactivated_at = None
        student.deactivated_by = None
        student.save(update_fields=["is_active", "deactivated_at", "deactivated_by", "updated_at"])
        if student.user:
            student.user.is_active = True
            student.user.save(update_fields=["is_active", "updated_at"])
        return student

    @staticmethod
    @transaction.atomic
    def hard_delete(*, student, actor):
        """Permanently remove an inactive student and all dependent history."""
        if student.is_active:
            raise ValueError("Only inactive students can be permanently deleted.")

        user = student.user
        # AttendanceRecord protects student rows during soft deletion. Hard
        # deletion is the explicit destructive path, so remove dependent
        # attendance and notification history first.
        student.attendance_records.all().delete()
        student.delete()
        if user:
            user.delete()
