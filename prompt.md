# Daddiction (DA) Attendance Management System

## Master implementation prompt and project plan

Build a production-ready Django web application called **Daddiction (DA) Attendance Management System** for one dance club, one student group, and one teacher/admin workflow.

This file is the project source of truth. Implement the application phase by phase. Do not skip a phase, silently change a business rule, or build unrelated features before the current phase passes its acceptance criteria.

---

## 1. Product goal

DA manages students and daily attendance for a dance club.

The primary workflow is deliberately simple:

1. The teacher opens attendance for a date.
2. All active students are initially considered present.
3. The teacher selects only absent students and optionally enters notes.
4. Submission creates one attendance session and one record per active student.
5. Unselected active students are saved as present.
6. A club-leave day creates a session with `CLUB_LEAVE` status and **no attendance records**.
7. A date can have only one session; later corrections update that session instead of creating another one.

The interface must be minimal, black and white first, responsive, touch-friendly, and usable in light or dark mode.

---

## 2. Fixed scope and decisions

### In scope

- One club and one student group; no batches or class scheduling.
- Custom email-based Django user model.
- Roles: `SUPER_ADMIN`, `TEACHER`, `STUDENT`.
- Teacher management of students, attendance, leave, analytics, leaderboard, and reports.
- Students can view only their own data plus the shared leaderboard.
- Email/password authentication and Google OAuth.
- PostgreSQL, Docker Compose, Gunicorn, Nginx, Chart.js, Tailwind-compatible templates.
- CSV, Excel, and PDF report exports.
- PWA shell, theme preference, and install metadata.
- Celery/Redis-ready notification architecture.

### Out of scope unless explicitly approved later

- Multiple clubs, batches, branches, class schedules, fees, payments, messaging, or a mobile-native app.
- Permanent deletion of student profiles through normal UI.
- Attendance records for club-leave days.
- Client-side-only authorization.

### Required policy decisions

- `StudentProfile.is_active` is the operational soft-delete flag. Historical data is retained.
- Inactive students are excluded from new attendance by default but remain available in historical reports.
- A student’s attendance denominator is the number of submitted working sessions that fall within that student’s membership period. Club-leave sessions are excluded.
- For current/future sessions, an active student has exactly one record when attendance is submitted.
- For historical sessions, record existence is authoritative. Missing records must not be silently interpreted as present.
- A session date is unique in the database and all create/update operations are transactional.
- Times are stored timezone-aware in UTC; displayed in the configured club timezone.
- The teacher role is restricted to the intended single operational teacher by permission/configuration, while `SUPER_ADMIN` can manage privileged accounts.
- Students cannot self-register into a privileged role. Any public registration must create only a student account or be disabled in production.

---

## 3. Required fields and data model

Use a custom user model from the first migration. Never start with Django’s default user and migrate later.

### `accounts.User`

- `id` — UUID primary key preferred.
- `email` — unique, normalized, required login identifier.
- `role` — choices: `SUPER_ADMIN`, `TEACHER`, `STUDENT`.
- `is_active` — authentication status.
- `is_staff` — required for admin access where appropriate.
- `is_superuser` — Django superuser flag.
- `last_login` — Django field.
- `created_at`, `updated_at` — timezone-aware timestamps.

Use a custom manager with `create_user` and `create_superuser`. Normalize email in manager/model validation. Do not expose role assignment through an unprotected student form.

### `students.StudentProfile`

- `id` — UUID primary key preferred.
- `user` — one-to-one relation to `accounts.User`, nullable only if the product deliberately supports teacher-managed profiles without login.
- `full_name` — required, indexed for search.
- `email` — use the linked user email as the canonical login email; if a separate contact email is required, name it `contact_email` and document the distinction.
- `phone_number` — optional.
- `profile_photo` — optional upload with safe validation and media storage.
- `date_of_joining` — required for new students; used for denominator boundaries.
- `date_of_birth` — optional.
- `notes` — optional staff-only profile notes.
- `is_active` — required soft-deactivation flag.
- `deactivated_at` — nullable.
- `deactivated_by` — nullable foreign key to user.
- `created_at`, `updated_at`.

Suggested constraints: one profile per user, sensible date validation, and indexes for `is_active`, `full_name`, and `date_of_joining`.

### `attendance.AttendanceSession`

Represents exactly one calendar date.

- `id` — UUID primary key preferred.
- `date` — unique calendar date.
- `status` — `SUBMITTED` or `CLUB_LEAVE`.
- `submission_time` — nullable for leave if desired, otherwise set when marked.
- `leave_reason` — optional; meaningful only for `CLUB_LEAVE`.
- `created_by` — required foreign key to the submitting teacher/admin.
- `updated_by` — required/nullable foreign key to the last editor.
- `created_at`, `updated_at`.

Do not retain an `OPEN` state unless an actual draft workflow is implemented. If `OPEN` is added later, document its lifecycle and permissions.

Constraint: `UniqueConstraint(fields=["date"], name="unique_attendance_session_date")`.

### `attendance.AttendanceRecord`

- `id` — UUID primary key preferred.
- `student` — foreign key to `StudentProfile`.
- `attendance_session` — foreign key to `AttendanceSession`.
- `status` — `PRESENT` or `ABSENT`.
- `note` — optional attendance-specific note.
- `created_at`, `updated_at`.
- `updated_by` — nullable foreign key to the editor.

Constraint: unique `(student, attendance_session)`. Add indexes for session/date lookups and student/history lookups.

Never create records for a `CLUB_LEAVE` session. Enforce this in the service layer and, where practical, model validation/tests.

### Optional supporting models

Add only when needed by an implemented feature:

- `accounts.LoginAudit` or `AuditEvent` for security/audit history.
- `notifications.NotificationDelivery` for idempotent email delivery tracking.
- `reports.ReportExport` for asynchronous export history.
- `core.SiteSetting` for club timezone and feature flags.

Do not introduce a generic abstraction merely to avoid a few explicit fields.

---

## 4. Attendance business rules

### Submit attendance

Implement in a service, not directly in a view:

```text
submit_attendance(*, attendance_date, absent_student_ids, notes_by_student,
                  actor, expected_updated_at=None)
```

Algorithm:

1. Validate actor has teacher/admin permission.
2. Start `transaction.atomic()`.
3. Lock or safely retrieve the date session to prevent races.
4. Reject a conflicting existing `CLUB_LEAVE` session unless the explicit leave-to-attendance conversion policy is implemented.
5. Load active students for the date.
6. Validate all submitted IDs belong to the eligible active set.
7. Create or update the one `SUBMITTED` session.
8. Upsert exactly one record per eligible student:
   - selected ID => `ABSENT`;
   - all other eligible IDs => `PRESENT`.
9. Remove stale records only through an explicit, tested edit policy; never use an unsafe broad delete.
10. Save `updated_by` and timestamps.
11. Return the session and summary counts.
12. Queue notifications only after commit using an idempotent task/event mechanism.

### Edit attendance

- Load the existing session by date or ID.
- Allow only teacher/admin roles.
- Keep the same session primary key and date.
- Update statuses and notes transactionally.
- Update `updated_by` and `updated_at`.
- Do not create a duplicate session.
- Use optimistic concurrency (`expected_updated_at`) if the UI supports concurrent editing.

### Mark club leave

```text
mark_club_leave(*, leave_date, reason, actor)
```

- One unique session per date.
- Status is `CLUB_LEAVE`.
- No `AttendanceRecord` rows are created.
- Existing submitted attendance for that date must not be overwritten silently. Require an explicit, permission-protected conversion flow or reject the operation.
- Leave reason is optional.

### Percentages

```text
working_days = submitted sessions in the requested period,
               excluding CLUB_LEAVE,
               and intersecting the student's membership period
present_days = that student's PRESENT records
percentage = 0 if working_days == 0 else present_days / working_days * 100
```

Use Decimal-safe aggregation or carefully rounded integer calculations. Display a consistent precision, normally one decimal place. Never count club leave as present, absent, or working time.

---

## 5. Roles and authorization

Centralize authorization in decorators, mixins, permissions, and/or policy helpers. Every teacher endpoint must be protected server-side.

- `SUPER_ADMIN`: manage privileged users/configuration and all teacher capabilities.
- `TEACHER`: manage students, attendance, analytics, reports, and notifications.
- `STUDENT`: read-only access to own profile/attendance/analytics/reports and the leaderboard.

Required protections:

- Students receive `403` or a safe redirect for teacher URLs.
- Object-level checks ensure a student can query only their own `StudentProfile`.
- Never trust hidden form fields, URL IDs, or client-side role values.
- Apply CSRF protection to all state-changing browser forms.
- Use secure password validation, login throttling strategy, secure cookies, and production HTTPS settings.

---

## 6. App architecture

Use modular Django apps with thin views and service-layer business logic:

```text
config/                         # settings, root URLs, ASGI/WSGI
apps/
  accounts/                     # custom User, auth, OAuth callbacks, permissions
  students/                     # StudentProfile, forms, list/detail/deactivation
  attendance/                   # sessions, records, attendance services/forms
  analytics/                    # query services and chart payloads
  reports/                      # report services, CSV/XLSX/PDF exports
  notifications/                # email templates, tasks, delivery tracking
  core/                         # shared mixins, health checks, settings, utilities
templates/
static/
media/
docs/
  PROJECT_CONTEXT.md
  PHASE_STATUS.md
  DECISIONS.md
  ROUTES.md
  DATA_RULES.md
apps/*/CONTEXT.md
```

Every app should use only the files it needs, normally:

```text
models.py
admin.py
apps.py
forms.py
urls.py
views.py
services.py
selectors.py
permissions.py
validators.py
tasks.py                 # only where background work exists
tests/
  test_models.py
  test_services.py
  test_views.py
CONTEXT.md
```

Do not place complex ORM/reporting logic in templates or large views. Prefer:

- `services.py` for writes and multi-model transactions;
- `selectors.py` for reusable read queries;
- `forms.py` for input validation;
- `permissions.py` for authorization;
- `tasks.py` for asynchronous work;
- tests at the same app boundary as the behavior.

---

## 7. URL contract

Use named URLs and app namespaces. Exact route names are part of the contract; update `docs/ROUTES.md` whenever they change.

### Public/authentication

```text
/accounts/login/                         accounts:login
/accounts/logout/                        accounts:logout
/accounts/register/                      accounts:register
/accounts/google/                        allauth/provider entry point
/accounts/password-reset/                accounts:password_reset
```

### Teacher

```text
/teacher/                                accounts:teacher_dashboard
/teacher/students/                       students:list
/teacher/students/new/                   students:create
/teacher/students/<uuid:pk>/             students:detail
/teacher/students/<uuid:pk>/edit/        students:update
/teacher/students/<uuid:pk>/deactivate/  students:deactivate
/teacher/attendance/                     attendance:take
/teacher/attendance/<uuid:pk>/           attendance:detail_or_edit
/teacher/attendance/leave/               attendance:club_leave
/teacher/analytics/                      analytics:club
/teacher/analytics/students/<uuid:pk>/   analytics:student
/teacher/reports/                        reports:index
/teacher/reports/export/                 reports:export
/teacher/leaderboard/                    analytics:leaderboard
/teacher/settings/                       core:settings
```

### Student

```text
/student/                               accounts:student_dashboard
/student/profile/                        students:my_profile
/student/attendance/                     attendance:my_attendance
/student/calendar/                       attendance:my_calendar
/student/analytics/                      analytics:my_analytics
/student/reports/                       reports:my_reports
/student/leaderboard/                   analytics:leaderboard
```

Use redirects after login based on role. Keep leaderboard read-only and available to both roles.

---

## 8. Required screens and UI behavior

### Shared shell

- Responsive sidebar on desktop and compact navigation/bottom bar on mobile.
- DA branding, current user menu, logout, theme toggle.
- Light/dark mode using a persistent preference and accessible contrast.
- Flash messages, loading states, empty states, error states, and keyboard accessibility.
- Black/white/gray visual system; status colors are subtle and semantic only.

### Teacher screens

- Dashboard: total, active, present today, absent today, today percentage, recent sessions, monthly summary, quick actions.
- Student list: search, active/inactive filter, pagination, safe deactivation/reactivation.
- Student create/edit/detail: all profile fields, validation, photo handling, attendance summary.
- Attendance: date selector, active-student table, absent-only controls, per-student notes, search, summary, submit/edit state, leave action.
- History: date/month/status/range filters and session details.
- Analytics: daily percentage, monthly trend, present-vs-absent, most absent.
- Reports: individual, monthly, overall, and date-range export controls.

### Student screens

- Dashboard: own percentage, present/absent/working totals, recent history, chart links.
- Attendance/history: own records only, notes visible where permitted.
- Calendar: month/year filters with Present, Absent, Club Leave indicators.
- Analytics/monthly report: own charts and summaries.
- Leaderboard: active students by selected period, no editing.
- Profile: own safe profile information.

### Attendance table requirements

On mobile, use a horizontally scrollable table or a semantically equivalent responsive card/table layout. Each row must show profile/avatar, full name, current status, absent selector, and note. The initial state must make it obvious that unselected active students will become present.

---

## 9. Analytics, leaderboard, and calendar

Use server-generated, permission-checked JSON payloads for Chart.js. Do not expose unrestricted query endpoints.

Required charts:

- Daily club attendance percentage.
- Monthly club attendance trend.
- Club present-vs-absent percentage.
- Most absent students.
- Individual monthly percentage.
- Individual present-vs-absent.

Required leaderboard periods:

- This month.
- Last month.
- This year.
- All time.

Rank active students by percentage, with deterministic tie-breaking (`percentage DESC`, then name ascending). Define behavior for zero working days and document it in `DATA_RULES.md`.

Calendar must display `PRESENT`, `ABSENT`, and `CLUB_LEAVE`, with month/year filtering. Students must never receive another student’s attendance data in calendar or chart payloads.

---

## 10. Reports and exports

Build report services once and provide multiple renderers:

- CSV using Python’s standard CSV tooling.
- Excel using a pinned, maintained library such as `openpyxl`.
- PDF using a pinned, documented renderer suitable for the deployment environment.

Required reports:

- Individual student attendance.
- Monthly individual report.
- Monthly club report.
- Overall/date-range report.

Exports must:

- Reuse the same selectors/calculation rules as the UI.
- Enforce teacher authorization server-side.
- Escape/quote CSV values safely.
- Use safe filenames.
- Avoid loading unbounded data into memory where streaming/pagination is practical.
- Have tests for totals, leave exclusion, date ranges, and permissions.

---

## 11. Authentication and email

Use Django authentication with email as the login identifier. Use `django-allauth` or an equivalent maintained package for Google OAuth.

Never hardcode:

- `SECRET_KEY`.
- Database credentials.
- Google client ID/secret.
- Email credentials.
- Production host/security values.

Use environment variables documented in `.env.example`.

Notifications must be designed for idempotency:

- Absence notification after successful attendance commit.
- Teacher reminder when today’s attendance is missing.
- Monthly attendance report task.

Make email behavior configurable. Celery + Redis + Celery Beat may be enabled through Docker Compose profiles or separate services. The core attendance transaction must not fail merely because email delivery is temporarily unavailable.

---

## 12. Docker and production requirements

Provide:

```text
Dockerfile
 docker-compose.yml
 docker-compose.prod.yml       # if separate production overrides are useful
nginx.conf
.env.example
requirements.txt or pyproject.toml
entrypoint.sh                  # migrations/static/health behavior as appropriate
```

Services:

- `web`: Django under Gunicorn.
- `db`: PostgreSQL with persistent volume and health check.
- `nginx`: reverse proxy/static/media handling.
- Optional `redis`, `celery`, and `celery-beat`.

Production settings must cover:

- Allowed hosts and CSRF trusted origins.
- Secure proxy/HTTPS headers.
- Secure, HttpOnly, SameSite cookies.
- HSTS policy appropriate to deployment.
- Static/media separation.
- Database connection settings and health checks.
- Structured logging and error visibility without leaking secrets.

Do not claim production readiness until `check --deploy`, tests, migrations, and a container smoke test pass.

---

## 13. PWA and frontend requirements

Add only after core server behavior is stable:

- `manifest.webmanifest` with DA name, icons, theme colors, and start URL.
- Service worker with a conservative cache strategy that does not cache private API/data incorrectly.
- Responsive templates and touch-friendly controls.
- Offline page or graceful offline state where practical.
- Chart.js loaded with a documented version/pinning strategy.
- Tailwind CSS compiled/pinned through the project’s chosen build method; do not depend on an unpinned CDN in production.

---

## 14. Step-by-step implementation procedure

### Phase 0 — Planning and repository baseline

Deliver:

- This `prompt.md` reviewed as the source of truth.
- `docs/PROJECT_CONTEXT.md` with current architecture and scope.
- `docs/PHASE_STATUS.md` with phase checklist.
- `docs/DECISIONS.md` with initial decisions.
- `docs/ROUTES.md` and `docs/DATA_RULES.md` skeletons.
- Repository inspection and initial README.

Gate:

- No implementation begins until model relationships, attendance semantics, permissions, and route ownership are documented.

### Phase 1 — Project setup and infrastructure

Implement:

- Django project/config split.
- Environment settings for development/test/production.
- PostgreSQL configuration.
- Custom user model declared before first migration.
- Dockerfile, Compose, Gunicorn, Nginx baseline.
- Base template/static/media structure.
- Health endpoint and basic logging.

Tests/gates:

- `python manage.py check`.
- Settings load without secrets committed.
- Database connection works.
- Container starts and health check passes.

### Phase 2 — Authentication and authorization

Implement:

- Email/password login/logout/password reset.
- Role-aware redirects.
- Google OAuth configuration and setup documentation.
- Role permissions and protected teacher/student routes.
- Admin creation path for super admin/teacher.

Tests/gates:

- Login success/failure.
- Role redirects.
- Student blocked from teacher routes.
- Student object isolation.
- CSRF and password validation behavior.

### Phase 3 — Student management

Implement:

- `StudentProfile` and migrations.
- Add/edit/detail/list forms and services.
- Photo validation/storage/default avatar.
- Search, active/inactive filters, pagination.
- Soft deactivation/reactivation.

Tests/gates:

- Required/optional field validation.
- Duplicate user/profile prevention.
- Deactivated students retain history and disappear from new attendance eligibility.
- Unauthorized users cannot mutate students.

### Phase 4 — Core attendance and club leave

Implement:

- `AttendanceSession` and `AttendanceRecord`.
- Transactional submit/edit services.
- Absent-only table interaction.
- Automatic present records.
- Unique date enforcement.
- Club leave with no records.
- Attendance notes.
- Safe concurrent duplicate handling.

Tests/gates:

- One session per date under repeated submission.
- Selected students absent; all other eligible students present.
- Edit preserves session/date and changes records.
- Leave excludes records and cannot silently overwrite submitted attendance.
- Inactive students excluded from new sessions.
- Percentage denominator excludes leave and respects membership period.

### Phase 5 — Dashboards and navigation

Implement:

- Shared responsive shell and theme toggle.
- Teacher dashboard and student dashboard.
- Recent attendance summaries.
- Empty/loading/error states.
- Mobile attendance table usability.

Tests/gates:

- Dashboard totals match service queries.
- Student dashboard exposes only own data.
- Navigation links resolve to documented names.

### Phase 6 — Analytics, calendar, and leaderboard

Implement:

- Selector/query services.
- Chart.js payloads and responsive charts.
- Calendar month/year views.
- Leaderboard period filters and deterministic ties.

Tests/gates:

- Charts match known fixture totals.
- Club leave is excluded from percentages.
- Student payloads are isolated.
- Zero-working-day behavior is documented and tested.

### Phase 7 — Reports and exports

Implement:

- Shared report calculation services.
- CSV, Excel, PDF renderers.
- Teacher report UI and student monthly report UI.
- Range/month/individual/club filters.

Tests/gates:

- All formats contain the same calculated values.
- Permissions and date filters work.
- Large-result behavior is bounded or documented.

### Phase 8 — Notifications and scheduled work

Implement:

- Notification templates/settings.
- Absence email after commit.
- Teacher reminder task.
- Monthly report task.
- Celery/Redis/Beat Compose services or documented optional profile.
- Idempotent delivery tracking.

Tests/gates:

- Core attendance succeeds when email fails.
- Tasks are retry-safe and do not duplicate messages.
- Environment configuration is documented.

### Phase 9 — PWA and UX hardening

Implement:

- Manifest, icons, service worker, offline fallback.
- Accessibility and keyboard pass.
- Responsive pass on mobile/tablet/desktop.
- Theme persistence and contrast verification.
- Rate limiting/security hardening where appropriate.

Tests/gates:

- Install metadata valid.
- Private data is not incorrectly cached.
- Important workflows remain usable without desktop-only controls.

### Phase 10 — Production validation and handoff

Implement/document:

- Final production settings.
- Deployment README.
- Backup/restore guidance.
- Static/media and database migration procedure.
- Operational health checks and logs.
- Seed/admin setup instructions.

Gates:

- Full test suite.
- Lint/format/type checks where configured.
- `manage.py check --deploy` with production settings.
- Docker build and Compose smoke test.
- No secrets in tracked files.
- README accurately reproduces local setup and deployment.

---

## 15. Low-token context preservation protocol

The project must remain understandable as it grows without rereading the entire repository.

### Canonical context files

Maintain these files:

- `docs/PROJECT_CONTEXT.md` — short current architecture, installed apps, active phase, important invariants, and known gaps.
- `docs/PHASE_STATUS.md` — checklist with phase status, last validation, and next task.
- `docs/DECISIONS.md` — append-only ADR-style decisions; one paragraph per decision.
- `docs/ROUTES.md` — route name, path, role, method, and purpose.
- `docs/DATA_RULES.md` — attendance and reporting semantics.
- `apps/<app>/CONTEXT.md` — only that app’s responsibility, models, public service/selector APIs, dependencies, permissions, tests, and current status.

### Required update sequence after every meaningful change

1. Implement one coherent change in one app or one cross-app slice.
2. Run the smallest relevant tests first.
3. Run broader validation required by the phase.
4. Update that app’s `CONTEXT.md` with:
   - current status;
   - files changed and why;
   - public interfaces added/changed;
   - model/constraint changes;
   - permission implications;
   - tests run and result;
   - unresolved risks/next action.
5. Update `docs/PROJECT_CONTEXT.md` only if architecture, dependencies, invariants, or phase status changed.
6. Update `docs/ROUTES.md`, `docs/DATA_RULES.md`, or `docs/DECISIONS.md` only when their subject changes.
7. Update `docs/PHASE_STATUS.md` with the validation result and the next smallest task.

Never write a transcript or duplicate full code into context files. Context files contain decisions and interfaces, not implementation copies.

### Context size budget

- `PROJECT_CONTEXT.md`: target under 120 lines.
- Each app `CONTEXT.md`: target under 100 lines.
- `PHASE_STATUS.md`: target under 120 lines.
- `DECISIONS.md`: concise append-only entries; archive obsolete detail instead of repeating it.

When a file exceeds its budget, summarize old completed work into a short “Completed history” section and keep only current contracts and risks.

### Minimal context-loading procedure for future work

Before editing:

1. Read `docs/PROJECT_CONTEXT.md`.
2. Read `docs/PHASE_STATUS.md`.
3. Read only the target app’s `CONTEXT.md` files and directly dependent app contexts.
4. Read the exact implementation files needed for the current task.
5. Do not reread all apps, migrations, or templates unless the task crosses their boundaries.

After editing, follow the update sequence above. This is mandatory for every phase and every app.

---

## 16. Quality and security checklist

Before declaring a phase complete, verify:

- Business logic is in services/selectors, not duplicated in views.
- Every state-changing request is CSRF-protected.
- Every privileged operation has server-side role/object authorization.
- User-supplied files, dates, IDs, and report filters are validated.
- ORM queries avoid accidental N+1 behavior on dashboard/list pages.
- Database constraints back up application validation.
- Transactions protect attendance writes.
- Tests cover both allowed and forbidden behavior.
- No secrets or personal data are logged unnecessarily.
- Timezone handling is explicit.
- Migrations are committed with model changes.
- Documentation/context is updated after validation.

---

## 17. Expected repository deliverables

The completed repository should contain:

- Modular Django apps: `accounts`, `students`, `attendance`, `analytics`, `reports`, plus `notifications`/`core` where justified.
- Migrations, models, forms, services, selectors, permissions, URLs, views, templates, static assets, and tests.
- Chart.js analytics and calendar/leaderboard UI.
- CSV, Excel, and PDF exports.
- Email/Celery-ready notification system.
- PWA assets and responsive light/dark UI.
- Docker, PostgreSQL, Gunicorn, Nginx, and environment examples.
- README with installation, development, OAuth, testing, Docker, production, backup, and troubleshooting instructions.
- Context files maintained according to Section 15.

The application is complete only when the core attendance workflow, role isolation, leave semantics, historical data retention, reports, responsive UI, and production validation all pass their documented gates.
