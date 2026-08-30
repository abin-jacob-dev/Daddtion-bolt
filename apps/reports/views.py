from django.contrib import messages
from django.shortcuts import render
from django.views.decorators.http import require_GET

from apps.accounts.models import UserRole
from apps.accounts.permissions import role_required

from .services import export_response, parse_report_date, report_students


@role_required(UserRole.TEACHER, UserRole.SUPER_ADMIN)
def report_index(request):
    start = parse_report_date(request.GET.get("from"))
    end = parse_report_date(request.GET.get("to"))
    if start and end and start > end:
        messages.error(request, "The start date must be before the end date.")
        start = end = None
    rows = report_students(start=start, end=end)
    return render(request, "reports/index.html", {
        "rows": rows,
        "start": start,
        "end": end,
        "export_formats": [("csv", "Export CSV"), ("xlsx", "Export Excel"), ("pdf", "Export PDF")],
    })


@role_required(UserRole.TEACHER, UserRole.SUPER_ADMIN)
@require_GET
def report_export(request):
    start = parse_report_date(request.GET.get("from"))
    end = parse_report_date(request.GET.get("to"))
    if start and end and start > end:
        return render(request, "reports/index.html", {
            "rows": [],
            "error": "Invalid date range.",
            "export_formats": [("csv", "Export CSV"), ("xlsx", "Export Excel"), ("pdf", "Export PDF")],
        }, status=400)
    rows = report_students(start=start, end=end)
    try:
        return export_response(
            rows=rows,
            export_format=request.GET.get("format", "csv"),
            start=start,
            end=end,
        )
    except ValueError:
        return render(request, "reports/index.html", {
            "rows": rows,
            "error": "Unsupported export format.",
            "export_formats": [("csv", "Export CSV"), ("xlsx", "Export Excel"), ("pdf", "Export PDF")],
        }, status=400)


@role_required(UserRole.STUDENT)
def my_report(request):
    student = request.user.student_profile
    return render(request, "reports/student.html", {"rows": report_students(student=student)})
