# Notifications Context

## Responsibility

Idempotent absence email delivery and future monthly/reminder notifications. Notification work must never make attendance writes fail.

## Dependencies

- `attendance`: absent record source and post-commit enqueue point.
- `accounts`: sender/settings and future role-aware recipients.

## Public contracts

- `NotificationDelivery` records recipient, kind, idempotency key, attempts, status, and failure details.
- `send_absence_notification(record_id)` sends once and reuses a `SENT` delivery on retries, including legacy rows created before `idempotency_key` existed.
- `send_absence_notification_task` is Celery-compatible with bounded exponential retries.
- `config.celery` explicitly loads `apps.notifications.tasks` during worker boot; Beat schedules are configured for reminders and monthly reports.
- Attendance schedules tasks only with `transaction.on_commit` and `NOTIFICATIONS_ENABLED=true`.

## Invariants

Delivery is idempotent by record/recipient/kind. SMTP or broker failure is recorded/logged and never invalidates a committed attendance write.

## Implementation state

Absence delivery, failure recording, idempotency, legacy-delivery compatibility, monthly student summaries, missing-attendance teacher reminders, explicit Celery task registration, Beat schedules, migration, admin, and service/worker tests are implemented. Rich HTML/PDF email templates and retention remain.

## Validation

Notification tests cover repeated-send idempotency, legacy-row reuse, persisted failure status, monthly summary delivery, missing-attendance reminder idempotency, disabled-task no-ops, and worker task registration/Beat schedules.

## Next risks

Add delivery retention and richer templates only after Redis/Celery container smoke and restore rehearsal pass in CI.

## Change guardrails

Preserve existing absence delivery, failure recording, idempotency, tasks, migrations, tests, and this context file. Add scheduled workflows incrementally; never remove working notifications while changing another app.
