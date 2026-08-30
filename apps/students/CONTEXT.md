# Students Context

## Responsibility

Student profiles, contact/login linkage, active/inactive lifecycle, photos, search, and teacher-managed CRUD.

## Dependencies

- `accounts`: user roles and account provisioning.

## Public contracts

- `StudentProfile.user` is optional so teachers can manage students without email/login.
- `StudentService.create/update/deactivate/reactivate/hard_delete` owns profile/account lifecycle writes.
- `students:*` routes are teacher/admin-only.

## Invariants

Deactivation is soft and preserves attendance history. Inactive students are excluded from new attendance eligibility. Hard deletion is a separate teacher/admin-only destructive action, available only after deactivation, and removes the profile, linked account, attendance records, and notification history. Full name is required. A login is provisioned only when both email and password are supplied.

## Implementation state

Forms, services, search/filter list, detail/edit, account provisioning, soft lifecycle, hard-delete confirmation/action, admin, and request tests are implemented.

## Validation

Student management tests cover account creation, soft deactivation/reactivation, permanent deletion safeguards/history cleanup, and role blocking.

## Next risks

Add image-size/content validation and bulk import only after the core workflow is stable.

## Change guardrails

Preserve existing student CRUD, lifecycle behavior, routes, migrations, tests, and this context file. Add management features incrementally; never remove working student behavior while changing another app.
