from django.urls import path

from .views import attendance_leave, attendance_take

app_name = "attendance"

urlpatterns = [
    path("", attendance_take, name="take"),
    path("leave/", attendance_leave, name="club_leave"),
]
