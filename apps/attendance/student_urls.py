from django.urls import path

from .student_views import my_attendance, my_calendar

app_name = "student_attendance"

urlpatterns = [
    path("", my_attendance, name="my_attendance"),
    path("calendar/", my_calendar, name="calendar"),
]
