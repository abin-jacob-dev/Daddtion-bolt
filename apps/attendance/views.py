from calendar import monthcalendar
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


@role_required(UserRole.TEACHER, UserRole.SUPER_ADMIN)
@require_http_methods(["GET", "POST"])
def teacher_history(request):
    if request.method == "POST":
        session_id = request.POST.get("session_id")
        try:
            session = AttendanceSession.objects.get(pk=session_id)
            if session.status == AttendanceSessionStatus.CLUB_LEAVE:
                raise ValidationError("Club leave sessions do not have attendance records to edit.")

            notes = {
                key.removeprefix("note_"): value
                for key, value in request.POST.items()
                if key.startswith("note_") and value.strip()
            }
            submit_attendance(
                attendance_date=session.date,
                absent_student_ids=request.POST.getlist("absent_student_ids"),
                notes_by_student=notes,
                actor=request.user,
            )
        except (AttendanceSession.DoesNotExist, ValidationError) as exc:
            message = (
                "Attendance session was not found."
                if isinstance(exc, AttendanceSession.DoesNotExist)
                else exc.message
            )
            messages.error(request, message)
        else:
            messages.success(request, "Attendance updated successfully.")
            return redirect("attendance:history")

    sessions = AttendanceSession.objects.prefetch_related(
        "records__student"
    ).all()
    status = request.GET.get("status", "all")
    query = request.GET.get("q", "").strip()
    if status in {AttendanceSessionStatus.SUBMITTED, AttendanceSessionStatus.CLUB_LEAVE}:
        sessions = sessions.filter(status=status)
    if query:
        sessions = sessions.filter(leave_reason__icontains=query)
    return render(request, "attendance/history.html", {
        "sessions": sessions,
        "status": status,
        "query": query,
    })


@role_required(UserRole.TEACHER, UserRole.SUPER_ADMIN)
def teacher_calendar(request):
    today = timezone.localdate()
    try:
        year = int(request.GET.get("year", today.year))
        month = int(request.GET.get("month", today.month))
        if month not in range(1, 13):
            raise ValueError
    except (TypeError, ValueError):
        year, month = today.year, today.month

    sessions = {
        session.date: session
        for session in AttendanceSession.objects.filter(date__year=year, date__month=month)
    }
    weeks = []
    for week in monthcalendar(year, month):
        cells = []
        for day_number in week:
            if not day_number:
                cells.append(None)
                continue
            current = date(year, month, day_number)
            session = sessions.get(current)
            cells.append({
                "date": current,
                "day": day_number,
                "session": session,
                "status": session.get_status_display() if session else "",
            })
        weeks.append(cells)

    previous = date(year, month, 1)
    if month == 1:
        previous = previous.replace(year=year - 1, month=12)
    else:
        previous = previous.replace(month=month - 1)
    following = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    return render(request, "attendance/teacher_calendar.html", {
        "weeks": weeks,
        "month_name": date(year, month, 1).strftime("%B"),
        "year": year,
        "previous": previous,
        "following": following,
    })
