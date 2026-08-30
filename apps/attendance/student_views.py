from calendar import monthrange
from datetime import date

from django.shortcuts import render

from apps.accounts.models import UserRole
from apps.accounts.permissions import role_required
from apps.analytics.services import student_history, student_month_grid

from .models import AttendanceSession, AttendanceSessionStatus


def requested_month(request):
    today = date.today()
    try:
        year = int(request.GET.get("year", today.year))
        month = int(request.GET.get("month", today.month))
        if month not in range(1, 13):
            raise ValueError
    except (TypeError, ValueError):
        return today.year, today.month
    return year, month


@role_required(UserRole.STUDENT)
def my_attendance(request):
    student = request.user.student_profile
    return render(request, "attendance/my_attendance.html", {
        "student": student,
        "history": student_history(student),
    })


@role_required(UserRole.STUDENT)
def my_calendar(request):
    student = request.user.student_profile
    year, month = requested_month(request)
    grid = student_month_grid(student, year, month)
    previous = date(year, month, 1).replace(day=1)
    if month == 1:
        previous = previous.replace(year=year - 1, month=12)
    else:
        previous = previous.replace(month=month - 1)
    if month == 12:
        following = date(year + 1, 1, 1)
    else:
        following = date(year, month + 1, 1)
    return render(request, "attendance/calendar.html", {
        "student": student,
        "grid": grid,
        "previous": previous,
        "following": following,
    })
