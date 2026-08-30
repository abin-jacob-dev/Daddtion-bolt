#!/bin/sh
set -eu

if ! command -v docker >/dev/null 2>&1; then
    echo "Docker is unavailable; install Docker to run the Compose smoke test." >&2
    exit 2
fi

if [ ! -f .env ]; then
    echo "Missing .env; copy .env.example to .env and set deployment values first." >&2
    exit 2
fi

docker compose config --quiet
docker compose -f docker-compose.yml -f docker-compose.worker.yml --profile worker up -d --build

cleanup() {
    docker compose -f docker-compose.yml -f docker-compose.worker.yml --profile worker down
}
trap cleanup EXIT

for attempt in $(seq 1 30); do
    if curl -fsS http://127.0.0.1/health/ >/tmp/daddiction-health.json; then
        cat /tmp/daddiction-health.json
        break
    fi
    sleep 2
done

if ! curl -fsS http://127.0.0.1/health/ >/tmp/daddiction-health.json; then
    echo "Docker Compose smoke: health endpoint did not become ready" >&2
    exit 1
fi

running_services=$(docker compose -f docker-compose.yml -f docker-compose.worker.yml --profile worker ps --services --status running)
for service in celery celery-beat; do
    printf '%s\n' "$running_services" | grep -Fx "$service" >/dev/null || {
        echo "Docker Compose smoke: $service is not running" >&2
        exit 1
    }
done

docker compose -f docker-compose.yml -f docker-compose.worker.yml --profile worker \
    exec -T celery celery -A config inspect ping --timeout=5

docker compose -f docker-compose.yml -f docker-compose.worker.yml --profile worker \
    exec -T celery python -c '
import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django
django.setup()
from config.celery import app
app.loader.import_task_module("apps.notifications.tasks")
expected = {
    "apps.notifications.tasks.send_absence_notification_task",
    "apps.notifications.tasks.send_monthly_reports_task",
    "apps.notifications.tasks.remind_teachers_if_missing_task",
}
assert expected <= set(app.tasks)
assert {"remind-teachers-about-missing-attendance", "send-monthly-attendance-reports"} <= set(app.conf.beat_schedule)
print("Celery worker task and Beat contracts passed")
'

echo "Docker Compose smoke: passed"
exit 0
