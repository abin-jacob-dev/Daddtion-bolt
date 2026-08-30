from calendar import monthrange
from datetime import date

from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_GET

from apps.accounts.models import UserRole
from apps.accounts.permissions import role_required
from apps.students.models import StudentProfile

from .services import (
    attendance_breakdown,
    daily_attendance,
    leaderboard,
    most_absent,
    monthly_student_attendance,
    monthly_trend,
    period_bounds,
    student_history,
    student_summary,
    teacher_today_summary,
)


PERIOD_CHOICES = [
    ("this_month", "This Month"),
    ("last_month", "Last Month"),
    ("this_year", "This Year"),
    ("all_time", "All Time"),
]


@role_required(UserRole.TEACHER, UserRole.SUPER_ADMIN)
def club_analytics(request):
    summary = teacher_today_summary()
    breakdown = attendance_breakdown()
    current = date.today()
    return render(request, "analytics/club.html", {
        "summary": summary,
        "breakdown": breakdown,
        "current_year": current.year,
        "current_month": current.month,
    })


@role_required(UserRole.TEACHER, UserRole.SUPER_ADMIN, UserRole.STUDENT)
def leaderboard_view(request):
    period = request.GET.get("period", "all_time")
    if period not in {"this_month", "last_month", "this_year", "all_time"}:
        period = "all_time"
    return render(request, "analytics/leaderboard.html", {
        "rows": leaderboard(period),
        "period": period,
        "period_choices": PERIOD_CHOICES,
    })


@role_required(UserRole.STUDENT)
def my_analytics(request):
    student = request.user.student_profile
    start, end = period_bounds("this_year")
    return render(request, "analytics/student.html", {
        "student": student,
        "summary": student_summary(student, start, end),
    })


@role_required(UserRole.TEACHER, UserRole.SUPER_ADMIN)
@require_GET
def daily_chart_data(request):
    return JsonResponse({"data": daily_attendance()})


@role_required(UserRole.TEACHER, UserRole.SUPER_ADMIN)
@require_GET
def monthly_chart_data(request):
    today = date.today()
    try:
        year = int(request.GET.get("year", today.year))
        month = int(request.GET.get("month", today.month))
        if month not in range(1, 13):
            raise ValueError
    except (TypeError, ValueError):
        return JsonResponse({"error": "Invalid month"}, status=400)
    return JsonResponse({"data": monthly_trend(year, month), "year": year, "month": month})


@role_required(UserRole.TEACHER, UserRole.SUPER_ADMIN)
@require_GET
def monthly_student_chart_data(request):
    today = date.today()
    try:
        year = int(request.GET.get("year", today.year))
        month = int(request.GET.get("month", today.month))
        if month not in range(1, 13):
            raise ValueError
    except (TypeError, ValueError):
        return JsonResponse({"error": "Invalid month"}, status=400)
    return JsonResponse({
        "data": monthly_student_attendance(year, month),
        "year": year,
        "month": month,
    })


@role_required(UserRole.TEACHER, UserRole.SUPER_ADMIN)
@require_GET
def breakdown_data(request):
    return JsonResponse(attendance_breakdown())


@role_required(UserRole.TEACHER, UserRole.SUPER_ADMIN)
def most_absent_view(request):
    period = request.GET.get("period", "all_time")
    if period not in {"this_month", "last_month", "this_year", "all_time"}:
        period = "all_time"
    return render(request, "analytics/most_absent.html", {
        "rows": most_absent(period),
        "period": period,
        "period_choices": PERIOD_CHOICES,
    })


@role_required(UserRole.TEACHER, UserRole.SUPER_ADMIN)
def student_analytics(request, pk):
    student = get_object_or_404(StudentProfile, pk=pk)
    return render(request, "analytics/student.html", {
        "student": student,
        "summary": student_summary(student),
        "history": student_history(student),
    })
