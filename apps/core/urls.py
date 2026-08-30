from django.urls import path

from .views import health, offline

app_name = "core"

urlpatterns = [
    path("health/", health, name="health"),
    path("offline/", offline, name="offline"),
]
