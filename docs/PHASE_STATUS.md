# Phase Status

| Phase | Status | Evidence / next gate |
| --- | --- | --- |
| 0. Planning/context | Complete | `prompt.md` and context protocol maintained |
| 1. Project/infrastructure | Complete | Django check, migrations, Docker/Nginx/Gunicorn files |
| 2. Authentication/authorization | Implemented | Email auth, roles, route tests, optional Google allauth |
| 3. Student management | Implemented | CRUD, account provisioning, reversible soft lifecycle, confirmed inactive-student hard deletion, tests |
| 4. Attendance/club leave | Implemented | Transaction services, one-per-date, absent-only UI, tests |
| 5. Dashboards/navigation | Implemented | Teacher/student dashboards and responsive shell |
| 6. Analytics/calendar/leaderboard | Implemented | Daily/monthly trends, breakdown, most-absent ranking, true student month grid, leaderboard |
| 7. Reports/exports | Implemented | Shared selectors and CSV/XLSX/PDF tests |
| 8. Notifications/scheduled work | Implemented | Idempotent absence, monthly report, teacher reminder delivery, Celery/Beat boundary, retry/no-op tests, CI-ready worker profile |
| 9. PWA/UX hardening | Validated | Manifest, install icons, service worker privacy, offline route, theme, skip link/focus styling, public Chrome smoke, authenticated shell regression |
| 10. Production handoff | CI-ready/partially locally validated | Production checks, database-aware health, Compose/worker probes, backup/restore runbook, reproducible validation, Docker smoke, and read-only backup verification scripts, CI Docker smoke job; local image/restore rehearsal remains blocked by unavailable Docker |

## Last validation

- `python manage.py check`: pass.
- Production settings `check --deploy`: pass with test values.
- `makemigrations --check --dry-run`: no changes.
- Full current Django suite: 48 tests pass.
- Every documented application route reverses successfully; exact namespaced callable-view checks, role-isolation route coverage, real student/attendance/club-leave/lifecycle POST workflows, soft-delete/reactivation coverage, confirmed inactive-student hard-delete/history cleanup, Back4App HTTPS login CSRF coverage, dynamic Back4App host/origin coverage, and persistent `DATABASE_URL` configuration checks pass.
- OAuth/Sites migrations applied.
- Compose/workflow YAML, manifest, Docker smoke script, read-only backup verifier, Celery task/Beat contracts, and isolated restore script parse and validate successfully; GitHub Actions runs Docker smoke plus restore rehearsal, while local Docker image/restore execution remains pending because Docker is unavailable.

## Next smallest task

Run the GitHub Actions Docker smoke and isolated restore jobs in an environment with Docker without removing current workflows; local validation, deployment configuration, smoke readiness, and read-only backup verification are complete.
