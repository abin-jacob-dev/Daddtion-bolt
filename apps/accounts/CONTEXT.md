# Accounts Context

## Responsibility

Custom email-based user model, local authentication, Google OAuth, role redirects, and access-control helpers.

## Dependencies

- `core`: shared health/context conventions.
- `students`: Google first-login profile provisioning.

## Public contracts

- `User.email` is the unique login identifier; roles are `SUPER_ADMIN`, `TEACHER`, `STUDENT`.
- `role_required(*roles)` redirects anonymous users to login and returns 403 for unauthorized roles.
- `dashboard_redirect(user)` routes teachers/admins to teacher dashboard and students to student dashboard.
- `DASocialAccountAdapter` creates a student profile for a first-time Google user.
- `seed_test_users` creates resettable local `SUPER_ADMIN`, `TEACHER`, and `STUDENT` accounts and writes credentials only to an explicitly provided output file.
- `SEED_TEST_USERS=true` enables deterministic startup provisioning for only those three fixed test accounts; normal startup leaves all accounts untouched.

## Invariants

Student-facing provisioning cannot create privileged roles. Privileged access is checked server-side.

## Implementation state

Email/password login, logout, role dashboards, allauth Google URLs/settings, custom adapter, admin registration, idempotent local test-user seeding, dynamic `.b4a.run` host/CSRF origin support, `PUBLIC_URL`/`CSRF_TRUSTED_ORIGINS` overrides, persistent `DATABASE_URL` configuration, and auth tests are implemented.

## Validation

Auth route tests pass, including an enforced-CSRF HTTPS login from a Back4App origin and dynamic-origin coverage; the local test-user command provisions all three roles with working passwords and a linked student profile; persistent PostgreSQL URL configuration and Django allauth/system checks pass. OAuth end-to-end still requires provider credentials and Site configuration.

## Next risks

Add mocked OAuth callback smoke tests and verify Google account linking behavior before production enablement.

## Change guardrails

Preserve existing authentication routes, role checks, migrations, tests, and this context file. Add OAuth or account features incrementally; never remove working auth behavior while changing another app.
