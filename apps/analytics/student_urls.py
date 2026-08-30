from django.urls import path

from .views import my_analytics

app_name = "student_analytics"

urlpatterns = [
    path("", my_analytics, name="my_analytics"),
]
