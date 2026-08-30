from django import forms
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError

from .models import StudentProfile


class StudentProfileForm(forms.ModelForm):
    email = forms.EmailField(required=False, label="Login email")
    account_password = forms.CharField(
        required=False,
        min_length=8,
        label="Initial login password",
        widget=forms.PasswordInput(render_value=False),
        help_text="Optional. A login is provisioned only when both email and password are supplied.",
    )

    class Meta:
        model = StudentProfile
        fields = (
            "full_name",
            "email",
            "account_password",
            "phone_number",
            "profile_photo",
            "date_of_joining",
            "date_of_birth",
            "notes",
            "is_active",
        )
        widgets = {
            "date_of_joining": forms.DateInput(attrs={"type": "date"}),
            "date_of_birth": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields["email"].initial = self.instance.user.email if self.instance.user else self.instance.contact_email

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if email:
            user_model = get_user_model()
            existing = user_model.objects.filter(email__iexact=email)
            if self.instance.user_id:
                existing = existing.exclude(pk=self.instance.user_id)
            if existing.exists():
                raise ValidationError("A user with this email already exists.")
        return email

    def clean(self):
        cleaned = super().clean()
        email = cleaned.get("email")
        password = cleaned.get("account_password")
        if password and not email:
            self.add_error("email", "An email is required when setting a login password.")
        return cleaned
