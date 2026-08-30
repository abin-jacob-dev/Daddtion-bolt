from celery import shared_task
from django.conf import settings

from .services import (
    previous_month,
    remind_teachers_if_missing,
    send_absence_notification,
    send_monthly_report,
)


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def send_absence_notification_task(self, record_id):
    if not settings.NOTIFICATIONS_ENABLED:
        return False
    return bool(send_absence_notification(record_id))


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def send_monthly_reports_task(self, year=None, month=None):
    if not settings.NOTIFICATIONS_ENABLED:
        return 0
    if year is None or month is None:
        year, month = previous_month()
    from apps.students.models import StudentProfile

    sent = 0
    for student_id in StudentProfile.objects.filter(is_active=True).values_list("id", flat=True):
        if send_monthly_report(student_id, year, month):
            sent += 1
    return sent


@shared_task(bind=True, autoretry_for=(Exception,), retry_backoff=True, max_retries=3)
def remind_teachers_if_missing_task(self, attendance_date=None):
    if not settings.NOTIFICATIONS_ENABLED:
        return 0
    return remind_teachers_if_missing(attendance_date)
