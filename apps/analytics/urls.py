from django.urls import path

from .views import leaderboard_view

app_name = "analytics"

urlpatterns = [
    path("", leaderboard_view, name="leaderboard"),
]
