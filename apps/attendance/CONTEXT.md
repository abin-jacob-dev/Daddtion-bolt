# Attendance Context

## Responsibility

Daily attendance sessions, per-student records, absent-only submission/editing, club leave, and student history/calendar reads.

## Dependencies

- `accounts`: teacher/admin role checks and audit users.
- `students`: eligibility and profile identity.
- `notifications`: optional post-commit absence task enqueue.

## Public contracts

- `submit_attendance(attendance_date, absent_student_ids, notes_by_student, actor)` writes one date transactionally.
- `mark_club_leave(leave_date, reason, actor)` writes a leave session with no records.
- `AttendanceSession.date` and `(AttendanceRecord.student, attendance_session)` are database-unique.

## Invariants

Club leave never has records. New submissions include active students who joined by the date; selected IDs are absent and all other eligible IDs present. Existing sessions edit in place. Inactive students remain historical but are excluded from new eligibility. Notification enqueue failure is logged and cannot roll back attendance.

## Implementation state

Service layer, teacher UI, student history/calendar, admin, migrations, and service/request tests are implemented.

## Validation

Attendance tests cover role blocking, notes, absent-only semantics, edit-in-place, leave, and notification-safe boundaries.

## Next risks

Add date-range filters and optimistic concurrency only if concurrent teacher editing becomes a real requirement.

## Change guardrails

Preserve existing attendance services, absent-only semantics, club leave, routes, migrations, tests, and this context file. Add attendance behavior incrementally; never remove working attendance behavior while changing another app.
