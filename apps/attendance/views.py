from datetime import date

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Q
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST

from apps.accounts.models import UserRole
from apps.accounts.permissions import role_required
from apps.students.models import StudentProfile

from .forms import AttendanceDateForm, ClubLeaveForm
from .models import AttendanceRecordStatus, AttendanceSession, AttendanceSessionStatus
from .services import mark_club_leave, submit_attendance


def _parse_date(value, fallback=None):
    if not value:
        return fallback or timezone.localdate()
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        return fallback or timezone.localdate()


def _session_students(attendance_date, session=None):
    students = StudentProfile.objects.filter(
        Q(is_active=True, date_of_joining__lte=attendance_date)
    )
    if session:
        students = students | StudentProfile.objects.filter(
            attendance_records__attendance_session=session
        )
    return students.select_related("user").distinct().order_by("full_name", "id")


@role_required(UserRole.TEACHER, UserRole.SUPER_ADMIN)
@require_http_methods(["GET", "POST"])
def attendance_take(request):
    selected_date = _parse_date(request.GET.get("date") or request.POST.get("attendance_date"))
    session = AttendanceSession.objects.filter(date=selected_date).first()
    records = {}
    if session:
        records = {
            record.student_id: record
            for record in session.records.select_related("student").all()
        }

    if request.method == "POST":
        absent_ids = request.POST.getlist("absent_student_ids")
        notes = {
            key.removeprefix("note_"): value
            for key, value in request.POST.items()
            if key.startswith("note_") and value.strip()
        }
        try:
            submit_attendance(
                attendance_date=selected_date,
                absent_student_ids=absent_ids,
                notes_by_student=notes,
                actor=request.user,
            )
        except ValidationError as exc:
            messages.error(request, exc.message)
        else:
            messages.success(request, "Attendance saved successfully.")
            return redirect(
                "{}?date={}".format(
                    reverse("attendance:take"),
                    selected_date.isoformat(),
                )
            )

    students = _session_students(selected_date, session)
    rows = [
        {
            "student": student,
            "record": records.get(student.pk),
            "status": (
                records[student.pk].status
                if student.pk in records
                else AttendanceRecordStatus.PRESENT
            ),
        }
        for student in students
    ]
    return render(
        request,
        "attendance/take.html",
        {
            "attendance_date": selected_date,
            "session": session,
            "rows": rows,
            "is_leave": session and session.status == AttendanceSessionStatus.CLUB_LEAVE,
            "date_form": AttendanceDateForm(initial={"attendance_date": selected_date}),
        },
    )


@role_required(UserRole.TEACHER, UserRole.SUPER_ADMIN)
@require_http_methods(["GET", "POST"])
def attendance_leave(request):
    selected_date = _parse_date(request.GET.get("date") or request.POST.get("leave_date"))
    form = ClubLeaveForm(
        request.POST or None,
        initial={"leave_date": selected_date},
    )
    if request.method == "POST" and form.is_valid():
        try:
            mark_club_leave(
                leave_date=form.cleaned_data["leave_date"],
                reason=form.cleaned_data["reason"],
                actor=request.user,
            )
        except ValidationError as exc:
            form.add_error(None, exc.message)
        else:
            messages.success(request, "Club leave saved. No attendance records were created.")
            return redirect(
                "{}?date={}".format(
                    reverse("attendance:take"),
                    form.cleaned_data["leave_date"].isoformat(),
                )
            )
    return render(request, "attendance/leave.html", {"form": form})
