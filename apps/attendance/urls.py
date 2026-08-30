from django.urls import path

from .views import attendance_leave, attendance_take, teacher_calendar, teacher_history

app_name = "attendance"

urlpatterns = [
    path("", attendance_take, name="take"),
    path("leave/", attendance_leave, name="club_leave"),
    path("history/", teacher_history, name="history"),
    path("calendar/", teacher_calendar, name="calendar"),
]
