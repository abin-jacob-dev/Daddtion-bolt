# DA Project Context

## Current state

Phases 0-10 are substantially implemented and validated. The repository has a working Django application with custom authentication, role protection, student management, transactional attendance/club leave, dashboards, analytics/leaderboard, reports, opt-in scheduled notifications, PWA/accessibility hardening, and production handoff automation. Production scaffolding, OAuth configuration, and optional Celery/Redis services are present.

## Architecture

- Project: `config`; apps: `accounts`, `students`, `attendance`, `analytics`, `reports`, `core`.
- Custom user: `accounts.User`, email login, roles `SUPER_ADMIN`, `TEACHER`, `STUDENT`.
- Attendance: unique `AttendanceSession.date`; records only on submitted working sessions; service layer owns writes.
- Analytics/report selectors reuse `apps.analytics.services.student_summary` so club leave is excluded consistently.
- Notifications: idempotent absence, monthly report, and teacher reminder deliveries use post-commit/Celery boundaries; `config.celery` explicitly loads notification tasks and Beat schedules.
- Local default is SQLite; `DATABASE_URL` takes precedence for persistent PostgreSQL deployments, and `DB_ENGINE=postgresql` remains supported for Compose.
- Back4App deployments accept changing `.b4a.run` hostnames/origins; `PUBLIC_URL` and `CSRF_TRUSTED_ORIGINS` can add custom domains.
- `django-allauth` Google provider is configured but requires credentials and Site setup.

## Invariants

- One session per date and one record per student/session.
- Club leave has no records and does not affect working-day denominators.
- New attendance includes active students who joined by the session date; selected absent IDs are absent and all other eligible students are present.
- Historical records survive student deactivation.
- Student routes/payloads are object-isolated; teacher writes are server-side role-protected.
- Student lifecycle writes are transactional; soft deletion preserves historical attendance, while explicit hard deletion is restricted to inactive students and removes the profile, linked account, attendance records, and notification history.

## Validation baseline

- `python manage.py check` passes.
- Production-mode `DEBUG=false ... python manage.py check --deploy` passes with configured test values.
- OAuth/Sites migrations are applied locally.
- Full current suite: 48 tests passing.
- The validation gate reverses every route documented in `docs/ROUTES.md`, checks exact namespaced route callbacks against Django's URL resolver, and verifies callable views.
- Compose YAML and PWA manifest have been syntax-validated; CI includes Docker Compose worker smoke, isolated PostgreSQL restore rehearsal, and read-only backup verification contracts, while local Docker availability depends on the host.

## Change guardrails

All implementation is procedural and additive. Preserve every existing app, file, migration, route, test, invariant, and app `CONTEXT.md` when adding features. Do not replace or remove working behavior as a side effect of another feature; use focused edits, compatibility layers, and migrations where change is unavoidable.

## Next slices

Run the CI Docker Compose smoke job and an isolated restore drill when Docker is available. Keep delivery retention and richer notification templates additive to the current idempotent workflows.
