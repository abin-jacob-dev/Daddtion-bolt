from django.urls import path

from .views import my_report, report_export, report_index

app_name = "reports"

urlpatterns = [
    path("", report_index, name="index"),
    path("export/", report_export, name="export"),
]

student_urlpatterns = [
    path("", my_report, name="my_report"),
]
