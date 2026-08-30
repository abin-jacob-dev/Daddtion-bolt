from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("allauth.urls")),
    path("", include("apps.accounts.urls")),
    path("", include("apps.core.urls")),
    path("teacher/attendance/", include("apps.attendance.urls")),
    path("leaderboard/", include("apps.analytics.urls")),
    path("teacher/analytics/", include("apps.analytics.teacher_urls")),
    path("teacher/reports/", include(("apps.reports.urls", "reports"), namespace="reports")),
    path("teacher/students/", include("apps.students.urls")),
    path("student/reports/", include("apps.reports.student_urls")),
    path("student/attendance/", include("apps.attendance.student_urls")),
    path("student/analytics/", include("apps.analytics.student_urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
