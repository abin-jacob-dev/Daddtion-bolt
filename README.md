# DA Attendance

Daddiction (DA) Attendance Management System is a Django application for one dance club and one student group. Teachers manage students and daily attendance; students have read-only access to their own attendance, analytics, reports, calendar, and the shared leaderboard.

## Implemented

- Custom email-based `accounts.User` with `SUPER_ADMIN`, `TEACHER`, and `STUDENT` roles.
- Email/password login and optional Google OAuth through pinned `django-allauth`.
- Teacher-protected student CRUD, account provisioning, search/filtering, reversible soft deactivation/reactivation, and confirmed hard deletion for inactive students.
- Transactional absent-only attendance: selected students become absent, all other eligible active students become present.
- One unique attendance session per date, editable in place.
- Club leave sessions with optional reason and no attendance records.
- Responsive black/white UI, attendance table, light/dark theme preference, PWA shell/offline fallback.
- Teacher/student dashboards, attendance history, month-grid calendar, Chart.js daily/monthly data, analytics, and leaderboard periods.
- CSV, XLSX, and PDF reports using shared attendance calculations.
- PostgreSQL, Docker Compose, Gunicorn, Nginx, and optional Celery/Redis worker profile.
- Database-aware `/health/` endpoint, Compose web healthcheck, and backup/restore operations runbook.

## Local setup

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open `http://127.0.0.1:8000/login/`. Create teacher/student users through the admin or teacher management flow. For local testing, create all three roles and write their credentials to the ignored `test_users_credentials.txt` file:

```bash
python manage.py seed_test_users
```

For the Back4App test deployment, set the Aiven PostgreSQL connection as a private `DATABASE_URL` environment variable and set `SEED_TEST_USERS=true`. On every startup, `entrypoint.sh` idempotently creates or resets only these three fixed test accounts:

```text
superadmin.test@daddiction.local / DA-Test-SuperAdmin-2026!
teacher.test@daddiction.local    / DA-Test-Teacher-2026!
student.test@daddiction.local    / DA-Test-Student-2026!
```

All other accounts, roles, students, and attendance records remain untouched. The generated credentials file is written to `/tmp`, never committed, and the Aiven connection string must be configured only in Back4App secrets/environment variables.

OAuth requires a Google OAuth web application and a callback URL matching the allauth Google provider; configure `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, and the Django Site/domain before using it.

## Docker

```bash
cp .env.example .env
# Set a real SECRET_KEY, database password, ALLOWED_HOSTS, and CSRF_TRUSTED_ORIGINS.
docker compose up --build
```

The default Compose stack runs `web`, PostgreSQL, and Nginx. Static files and media use named volumes. The `web` image includes WhiteNoise, so `/static/` also works when a platform such as Back4App routes directly to Gunicorn instead of the Compose Nginx service. The container `entrypoint.sh` runs migrations and `collectstatic` before Gunicorn starts; Gunicorn uses the platform `PORT` variable and defaults to `8000`; it never resets or reseeds users. For Back4App, set a persistent managed `DATABASE_URL` (PostgreSQL) so accounts, roles, sessions, students, and attendance survive container redeploys. The optional worker profile is designed for future notification tasks:

```bash
docker compose -f docker-compose.yml -f docker-compose.worker.yml --profile worker up --build
```

Do not expose the database publicly. Use HTTPS at the reverse proxy and production secrets outside version control.

## Validation

```bash
python manage.py check
python manage.py check --deploy
python manage.py makemigrations --check --dry-run
python manage.py test

# Reproducible CI/deploy gate; add VALIDATE_DEPLOY=true with production env values.
./scripts/validate.sh
```

GitHub Actions runs the application validation gate, production configuration check, Docker Compose worker smoke, and isolated PostgreSQL restore rehearsal on pushes and pull requests through `.github/workflows/validate.yml`.

Production-mode validation requires `DEBUG=false`, a long random `SECRET_KEY`, configured hosts, and HTTPS-aware CSRF origins.

## Operations and backup

See `docs/OPERATIONS.md` for PostgreSQL dumps, media-volume backup, restore procedure, deployment checks, and health behavior. Never commit `.env`, database dumps, uploaded media, or provider credentials.


Before a task, read `docs/PROJECT_CONTEXT.md`, `docs/PHASE_STATUS.md`, `docs/DATA_RULES.md`, `docs/ROUTES.md`, `docs/CONTEXT_INDEX.md`, `docs/CHANGE_PROTOCOL.md`, and only the target app's `CONTEXT.md` plus direct dependencies. After each coherent change, run focused tests, update the app context with contracts/tests/risks, then update phase status and shared docs only when their subjects changed. Keep context concise; it records decisions and interfaces, not copied implementation. Existing apps, files, migrations, routes, tests, and context records are preserved; use additive focused edits unless the user explicitly authorizes structural removal.

## Source of truth

`prompt.md` contains the complete product scope, data rules, implementation phases, acceptance gates, and context-preservation procedure. `docs/DATA_RULES.md` is authoritative for attendance calculations; `docs/ROUTES.md` is authoritative for route names and roles.

## Current limitations

- Absence notification delivery is implemented behind `NOTIFICATIONS_ENABLED`; monthly student reports and teacher missing-attendance reminders are implemented with Celery/Beat schedules.
- Monthly trends, present/absent breakdown, most-absent ranking, and true month-grid calendar are implemented and tested.
- Google OAuth requires provider credentials and Site configuration before it can be exercised end to end.
- Back4App deployments accept changing `.b4a.run` hostnames/origins by default; `PUBLIC_URL` and `CSRF_TRUSTED_ORIGINS` can add custom domains. Set a persistent PostgreSQL `DATABASE_URL` so accounts, roles, sessions, students, and attendance survive redeploys.
