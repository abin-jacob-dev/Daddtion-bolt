#!/bin/sh
set -eu

python manage.py migrate --noinput
if [ "${SEED_TEST_USERS:-false}" = "true" ]; then
    python manage.py seed_test_users --output /tmp/daddiction-test-users-credentials.txt
fi
python manage.py collectstatic --noinput
exec gunicorn config.wsgi:application --bind "0.0.0.0:${PORT:-8000}" --workers "${GUNICORN_WORKERS:-3}" --timeout "${GUNICORN_TIMEOUT:-60}"
