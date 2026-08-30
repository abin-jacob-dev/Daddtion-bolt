from django.contrib.auth.views import LogoutView
from django.urls import path

from .views import DALoginView, home, student_dashboard, teacher_dashboard

app_name = "accounts"

urlpatterns = [
    path("", home, name="home"),
    path("login/", DALoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("teacher/", teacher_dashboard, name="teacher_dashboard"),
    path("student/", student_dashboard, name="student_dashboard"),
]
