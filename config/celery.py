import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

app = Celery("daddiction", include=["apps.notifications.tasks"])
app.config_from_object("django.conf:settings", namespace="CELERY")
# The worker imports this explicit module during boot; keeping the import lazy
# avoids loading Django models before the app registry is ready.
app.autodiscover_tasks()
