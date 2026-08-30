from django.urls import path

from .views import my_report

app_name = "student_reports"

urlpatterns = [
    path("", my_report, name="my_report"),
]
