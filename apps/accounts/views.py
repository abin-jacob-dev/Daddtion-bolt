from django.contrib.auth import login
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect, render

from apps.analytics.services import student_summary, teacher_today_summary

from .forms import EmailAuthenticationForm
from .models import UserRole
from .permissions import dashboard_redirect, role_required


class DALoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = EmailAuthenticationForm
    redirect_authenticated_user = True

    def get_success_url(self):
        return "/"


def home(request):
    if not request.user.is_authenticated:
        return redirect("accounts:login")
    return dashboard_redirect(request.user)


@role_required(UserRole.TEACHER, UserRole.SUPER_ADMIN)
def teacher_dashboard(request):
    return render(request, "accounts/teacher_dashboard.html", {"summary": teacher_today_summary()})


@role_required(UserRole.STUDENT)
def student_dashboard(request):
    student = request.user.student_profile
    return render(request, "accounts/student_dashboard.html", {"summary": student_summary(student)})
