#!/bin/sh
set -eu

PYTHON=${PYTHON:-python3}
# Functional validation is always isolated to a local SQLite database. This
# prevents a production DB_ENGINE/POSTGRES_* environment from being used by tests.
DB_ENGINE=sqlite DEBUG=true "$PYTHON" manage.py check
DB_ENGINE=sqlite DEBUG=true "$PYTHON" manage.py makemigrations --check --dry-run
DB_ENGINE=sqlite DEBUG=true "$PYTHON" manage.py project_context --validate
DB_ENGINE=sqlite DEBUG=true "$PYTHON" manage.py test -v 1

"$PYTHON" - <<'PY'
import json
import re
from pathlib import Path

manifest = json.loads(Path("static/manifest.webmanifest").read_text())
assert manifest["icons"], "PWA manifest must define icons"
for icon in manifest["icons"]:
    assert Path(icon["src"].lstrip("/")).exists(), icon["src"]

for path in ("docker-compose.yml", "docker-compose.worker.yml"):
    import yaml
    yaml.safe_load(Path(path).read_text())

worker = Path("static/js/service-worker.js").read_text()
assert 'caches.match("/offline/")' in worker
assert "caches.put(event.request" not in worker
settings = Path("config/settings.py").read_text()
assert '"whitenoise.middleware.WhiteNoiseMiddleware"' in settings
assert '"whitenoise.storage.CompressedManifestStaticFilesStorage"' in settings

for script in ("scripts/validate.sh", "scripts/docker_smoke.sh", "scripts/verify_backup.sh", "scripts/docker_restore_smoke.sh"):
    assert Path(script).stat().st_mode & 0o111, script
backup_verifier = Path("scripts/verify_backup.sh").read_text()
assert "pg_restore --list" in backup_verifier
assert "tar -tzf" in backup_verifier
assert "--clean" not in backup_verifier

import os
import tempfile
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django
django.setup()

from django.core.management import call_command
from django.test import Client, override_settings
from django.urls import NoReverseMatch, get_resolver, reverse

with tempfile.TemporaryDirectory() as static_root:
    with override_settings(
        DEBUG=False,
        ALLOWED_HOSTS=["testserver"],
        SECURE_SSL_REDIRECT=False,
        STATIC_ROOT=Path(static_root),
    ):
        call_command("collectstatic", interactive=False, verbosity=0, clear=True)
        client = Client(HTTP_HOST="testserver")
        for asset in ("manifest.webmanifest", "css/app.css", "js/app.js", "js/service-worker.js"):
            response = client.get("/static/" + asset, secure=True)
            body = b"".join(response.streaming_content) if response.streaming else response.content
            assert response.status_code == 200, asset
            assert body, asset
from django.urls.resolvers import URLPattern, URLResolver

route_contract = Path("docs/ROUTES.md").read_text()
registered = {}

def collect_urlpatterns(patterns, namespace=""):
    for pattern in patterns:
        if isinstance(pattern, URLPattern) and pattern.name:
            full_name = "{}:{}".format(namespace, pattern.name).strip(":")
            registered[full_name] = pattern.callback
        elif isinstance(pattern, URLResolver):
            child_namespace = namespace
            if pattern.namespace:
                child_namespace = "{}:{}".format(namespace, pattern.namespace).strip(":")
            collect_urlpatterns(pattern.url_patterns, child_namespace)

collect_urlpatterns(get_resolver().url_patterns)
for method, path, name in re.findall(r"\| (GET|POST|GET/POST) \| `([^`]+)` \| `([^`]+)`", route_contract):
    assert name in registered, "Documented route is not registered: {}".format(name)
    assert callable(registered[name]), "Route callback is not callable: {}".format(name)
    kwargs = {"pk": 1} if "<int:pk>" in path else {}
    try:
        resolved_path = reverse(name, kwargs=kwargs)
    except NoReverseMatch as exc:
        raise AssertionError("Route contract cannot reverse {}: {}".format(name, exc)) from exc
    assert resolved_path.startswith("/"), resolved_path

template_url_names = set()
for template in Path("templates").rglob("*.html"):
    template_url_names.update(re.findall(r"\{%[-+]?\s*url\s+['\"]([^'\"]+)['\"]", template.read_text()))
for name in sorted(template_url_names):
    assert name in registered, "Template references unknown route: {}".format(name)

from config.celery import app
app.loader.import_task_module("apps.notifications.tasks")
expected_tasks = {
    "apps.notifications.tasks.send_absence_notification_task",
    "apps.notifications.tasks.send_monthly_reports_task",
    "apps.notifications.tasks.remind_teachers_if_missing_task",
}
assert expected_tasks <= set(app.tasks)
expected_schedules = {
    "remind-teachers-about-missing-attendance",
    "send-monthly-attendance-reports",
}
assert expected_schedules <= set(app.conf.beat_schedule)
print("static, deployment, and Celery contract checks passed")
PY

if [ "${VALIDATE_DEPLOY:-false}" = "true" ]; then
    : "${SECRET_KEY:?SECRET_KEY is required when VALIDATE_DEPLOY=true}"
    DEBUG=false "$PYTHON" manage.py check --deploy
fi
