from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from django.db import transaction
from django.utils.text import slugify

from apps.students.models import StudentProfile

from .models import UserRole


class DASocialAccountAdapter(DefaultSocialAccountAdapter):
    """Provision Google users as students with a linked profile."""

    @transaction.atomic
    def save_user(self, request, sociallogin, form=None):
        user = super().save_user(request, sociallogin, form)
        user.role = UserRole.STUDENT
        user.is_active = True
        user.save(update_fields=["role", "is_active", "updated_at"])

        if not hasattr(user, "student_profile"):
            data = sociallogin.account.extra_data or {}
            name = data.get("name") or " ".join(
                part for part in (data.get("given_name"), data.get("family_name")) if part
            )
            StudentProfile.objects.create(
                user=user,
                full_name=name.strip() or slugify(user.email).replace("-", " ").title(),
                contact_email=user.email,
            )
        return user
