import csv
from datetime import date
from io import BytesIO, StringIO

from django.http import HttpResponse

from apps.analytics.services import student_summary
from apps.students.models import StudentProfile


REPORT_HEADERS = [
    ("name", "Student"),
    ("email", "Email"),
    ("status", "Status"),
    ("working_days", "Working days"),
    ("present_days", "Present days"),
    ("absent_days", "Absent days"),
    ("percentage", "Attendance %"),
]


def parse_report_date(value):
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        return None


def report_students(*, student=None, start=None, end=None, active_only=False):
    students = StudentProfile.objects.select_related("user").all()
    if student is not None:
        students = students.filter(pk=student.pk)
    if active_only:
        students = students.filter(is_active=True)
    rows = []
    for profile in students.order_by("full_name", "id"):
        rows.append(
            {
                "name": profile.full_name,
                "email": profile.contact_email or (profile.user.email if profile.user else ""),
                "status": "Active" if profile.is_active else "Inactive",
                **student_summary(profile, start, end),
            }
        )
    return rows


def report_filename(extension, start=None, end=None):
    suffix = "all-time"
    if start and end:
        suffix = "{}-to-{}".format(start.isoformat(), end.isoformat())
    return "da-attendance-{}.{}".format(suffix, extension)


def _attachment(response, filename):
    response["Content-Disposition"] = 'attachment; filename="{}"'.format(filename)
    return response


def csv_response(rows, filename):
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow([label for _, label in REPORT_HEADERS])
    for row in rows:
        writer.writerow([row[key] for key, _ in REPORT_HEADERS])
    return _attachment(
        HttpResponse(output.getvalue(), content_type="text/csv; charset=utf-8"),
        filename,
    )


def xlsx_response(rows, filename):
    from openpyxl import Workbook

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Attendance"
    sheet.append([label for _, label in REPORT_HEADERS])
    for row in rows:
        sheet.append([row[key] for key, _ in REPORT_HEADERS])
    sheet.freeze_panes = "A2"
    for column in sheet.columns:
        width = max(len(str(cell.value or "")) for cell in column) + 2
        sheet.column_dimensions[column[0].column_letter].width = min(width, 36)
    output = BytesIO()
    workbook.save(output)
    return _attachment(
        HttpResponse(
            output.getvalue(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ),
        filename,
    )


def pdf_response(rows, filename, title="DA Attendance Report"):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    output = BytesIO()
    document = SimpleDocTemplate(output, pagesize=A4, rightMargin=28, leftMargin=28)
    styles = getSampleStyleSheet()
    table_data = [[label for _, label in REPORT_HEADERS]]
    table_data.extend([[str(row[key]) for key, _ in REPORT_HEADERS] for row in rows])
    table = Table(table_data, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.black),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 7),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    document.build([Paragraph(title, styles["Title"]), Spacer(1, 12), table])
    return _attachment(HttpResponse(output.getvalue(), content_type="application/pdf"), filename)


def export_response(*, rows, export_format, start=None, end=None):
    export_format = export_format.lower()
    if export_format == "csv":
        return csv_response(rows, report_filename("csv", start, end))
    if export_format in {"xlsx", "excel"}:
        return xlsx_response(rows, report_filename("xlsx", start, end))
    if export_format == "pdf":
        return pdf_response(rows, report_filename("pdf", start, end))
    raise ValueError("Unsupported export format")
