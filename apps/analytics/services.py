from calendar import monthcalendar, monthrange
from datetime import date, timedelta

from django.db.models import Count, Q
from django.utils import timezone

from apps.attendance.models import (
    AttendanceRecord,
    AttendanceRecordStatus,
    AttendanceSession,
    AttendanceSessionStatus,
)
from apps.students.models import StudentProfile


def month_bounds(year, month):
    start = date(year, month, 1)
    return start, date(year, month, monthrange(year, month)[1])


def period_bounds(period, reference=None):
    reference = reference or timezone.localdate()
    if period == "this_month":
        return month_bounds(reference.year, reference.month)
    if period == "last_month":
        previous = reference.replace(day=1) - timedelta(days=1)
        return month_bounds(previous.year, previous.month)
    if period == "this_year":
        return date(reference.year, 1, 1), date(reference.year, 12, 31)
    if period == "all_time":
        return None, None
    raise ValueError("Unknown analytics period")


def submitted_sessions(start=None, end=None):
    sessions = AttendanceSession.objects.filter(status=AttendanceSessionStatus.SUBMITTED)
    if start:
        sessions = sessions.filter(date__gte=start)
    if end:
        sessions = sessions.filter(date__lte=end)
    return sessions


def student_summary(student, start=None, end=None):
    sessions = submitted_sessions(start, end).filter(date__gte=student.date_of_joining)
    working_days = sessions.count()
    present_days = AttendanceSession.objects.filter(
        pk__in=sessions.values("pk"),
        records__student=student,
        records__status=AttendanceRecordStatus.PRESENT,
    ).distinct().count()
    absent_days = AttendanceSession.objects.filter(
        pk__in=sessions.values("pk"),
        records__student=student,
        records__status=AttendanceRecordStatus.ABSENT,
    ).distinct().count()
    percentage = round((present_days / working_days) * 100, 1) if working_days else 0
    return {
        "working_days": working_days,
        "present_days": present_days,
        "absent_days": absent_days,
        "percentage": percentage,
    }


def teacher_today_summary(reference=None):
    reference = reference or timezone.localdate()
    active_students = StudentProfile.objects.filter(
        is_active=True, date_of_joining__lte=reference
    )
    session = AttendanceSession.objects.filter(
        date=reference, status=AttendanceSessionStatus.SUBMITTED
    ).first()
    present = absent = 0
    if session:
        counts = session.records.aggregate(
            present=Count("id", filter=Q(status=AttendanceRecordStatus.PRESENT)),
            absent=Count("id", filter=Q(status=AttendanceRecordStatus.ABSENT)),
        )
        present = counts["present"] or 0
        absent = counts["absent"] or 0
    total = active_students.count()
    return {
        "total_students": StudentProfile.objects.count(),
        "active_students": total,
        "present_today": present,
        "absent_today": absent,
        "attendance_today": round((present / total) * 100, 1) if total else 0,
        "session": session,
    }


def daily_attendance(start=None, end=None):
    sessions = submitted_sessions(start, end).prefetch_related("records")
    data = []
    for session in sessions.order_by("date"):
        total = session.records.count()
        present = session.records.filter(status=AttendanceRecordStatus.PRESENT).count()
        data.append({
            "date": session.date.isoformat(),
            "percentage": round((present / total) * 100, 1) if total else 0,
        })
    return data


def attendance_breakdown(start=None, end=None):
    counts = submitted_sessions(start, end).aggregate(
        present=Count(
            "records",
            filter=Q(records__status=AttendanceRecordStatus.PRESENT),
        ),
        absent=Count(
            "records",
            filter=Q(records__status=AttendanceRecordStatus.ABSENT),
        ),
    )
    present = counts["present"] or 0
    absent = counts["absent"] or 0
    total = present + absent
    return {
        "present": present,
        "absent": absent,
        "total": total,
        "present_percentage": round((present / total) * 100, 1) if total else 0,
        "absent_percentage": round((absent / total) * 100, 1) if total else 0,
    }


def monthly_trend(year, month):
    start, end = month_bounds(year, month)
    return daily_attendance(start, end)


def monthly_student_attendance(year, month):
    """Return each student's attendance totals and percentage for a month."""
    start, end = month_bounds(year, month)
    sessions = submitted_sessions(start, end)
    students = StudentProfile.objects.filter(
        date_of_joining__lte=end,
    ).order_by("full_name", "id")
    rows = []
    for student in students:
        student_sessions = sessions.filter(date__gte=student.date_of_joining)
        working_days = student_sessions.count()
        present_days = AttendanceRecord.objects.filter(
            attendance_session__in=student_sessions,
            student=student,
            status=AttendanceRecordStatus.PRESENT,
        ).count()
        absent_days = AttendanceRecord.objects.filter(
            attendance_session__in=student_sessions,
            student=student,
            status=AttendanceRecordStatus.ABSENT,
        ).count()
        percentage = round((present_days / working_days) * 100, 1) if working_days else 0
        rows.append({
            "name": student.full_name,
            "present_days": present_days,
            "absent_days": absent_days,
            "working_days": working_days,
            "percentage": percentage,
        })
    return rows


def student_history(student, start=None, end=None):
    sessions = submitted_sessions(start, end).filter(date__gte=student.date_of_joining)
    records = {
        record.attendance_session_id: record
        for record in student.attendance_records.filter(
            attendance_session__in=sessions
        ).select_related("attendance_session")
    }
    history = []
    for session in sessions.order_by("-date"):
        record = records.get(session.pk)
        history.append({
            "date": session.date,
            "status": record.status if record else None,
            "note": record.note if record else "",
        })
    return history


def student_month_grid(student, year, month):
    start, end = month_bounds(year, month)
    sessions = AttendanceSession.objects.filter(
        date__range=(start, end),
    ).prefetch_related("records")
    status_by_date = {}
    for session in sessions:
        if session.status == AttendanceSessionStatus.CLUB_LEAVE:
            status_by_date[session.date] = "CLUB_LEAVE"
            continue
        record = session.records.filter(student=student).first()
        status_by_date[session.date] = record.status if record else "UNRECORDED"

    weeks = []
    for week in monthcalendar(year, month):
        days = []
        for day_number in week:
            if not day_number:
                days.append(None)
                continue
            current = date(year, month, day_number)
            if current < student.date_of_joining:
                status = "NOT_MEMBER"
            else:
                status = status_by_date.get(current, "NO_SESSION")
            days.append({"date": current, "day": day_number, "status": status})
        weeks.append(days)
    return {
        "year": year,
        "month": month,
        "month_name": start.strftime("%B"),
        "weeks": weeks,
    }


def leaderboard(period="all_time", reference=None):
    start, end = period_bounds(period, reference)
    students = StudentProfile.objects.filter(is_active=True)
    rows = []
    for student in students.order_by("full_name", "id"):
        summary = student_summary(student, start, end)
        rows.append({"student": student, **summary})
    return sorted(rows, key=lambda row: (-row["percentage"], row["student"].full_name.lower()))


def most_absent(period="all_time", reference=None):
    start, end = period_bounds(period, reference)
    rows = leaderboard(period, reference)
    return sorted(
        rows,
        key=lambda row: (-row["absent_days"], -row["working_days"], row["student"].full_name.lower()),
    )
