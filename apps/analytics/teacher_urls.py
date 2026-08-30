from django.urls import path

from .views import (
    breakdown_data,
    club_analytics,
    daily_chart_data,
    monthly_chart_data,
    monthly_student_chart_data,
    most_absent_view,
    student_analytics,
)

app_name = "teacher_analytics"

urlpatterns = [
    path("", club_analytics, name="club"),
    path("daily.json", daily_chart_data, name="daily_chart_data"),
    path("monthly.json", monthly_chart_data, name="monthly_chart_data"),
    path("monthly-students.json", monthly_student_chart_data, name="monthly_student_chart_data"),
    path("breakdown.json", breakdown_data, name="breakdown_data"),
    path("most-absent/", most_absent_view, name="most_absent"),
    path("students/<int:pk>/", student_analytics, name="student"),
]
