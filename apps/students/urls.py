from django.urls import path

from .views import (
    student_create,
    student_deactivate,
    student_detail,
    student_list,
    student_reactivate,
    student_hard_delete,
    student_update,
)

app_name = "students"

urlpatterns = [
    path("", student_list, name="list"),
    path("new/", student_create, name="create"),
    path("<int:pk>/", student_detail, name="detail"),
    path("<int:pk>/edit/", student_update, name="update"),
    path("<int:pk>/deactivate/", student_deactivate, name="deactivate"),
    path("<int:pk>/reactivate/", student_reactivate, name="reactivate"),
    path("<int:pk>/delete/", student_hard_delete, name="hard_delete"),
]
