# Core Context

## Responsibility

Shared operational utilities, health/offline routes, PWA shell, theme behavior, and context tooling.

## Dependencies

None. Core must remain low-level and must not import domain services.

## Public contracts

- `core:health` returns `{"status": "ok"}`.
- `core:offline` renders the offline fallback.
- `manage.py project_context <app>` prints shared plus dependency-aware context; `--validate` checks context completeness.

## Invariants

Health must not require authentication. The service worker may cache static shell assets and offline fallback, but must not cache authenticated/private HTML.

## Implementation state

Database-aware health/offline routes, PWA manifest/install icons/service worker, theme toggle, skip-link/focus accessibility shell, context index/loader command, idempotent `seed_test_users` command, opt-in deterministic test-account startup seeding, WhiteNoise production static serving, reproducible `scripts/validate.sh` gate, explicit `scripts/docker_smoke.sh` deployment probe, read-only `scripts/verify_backup.sh`, isolated `scripts/docker_restore_smoke.sh`, and CI validation/Docker smoke/restore jobs are implemented.

## Validation

Core tests cover database-ready/unavailable health responses, offline responses, install metadata, private-page caching rules, authenticated accessibility controls, idempotent test-user seeding, documented route rendering/role isolation for TEACHER/STUDENT/SUPER_ADMIN, real student/attendance/club-leave/lifecycle write workflows, and template route-reference validation. Public Chrome shell smoke passes; Compose/workflow YAML, manifest, Docker smoke, restore smoke, and read-only backup verifier checks pass. CI Docker smoke and isolated restore jobs are configured; local image/Compose execution remains pending when Docker is unavailable.

## Next risks

Run the CI Docker deployment/restore jobs in an environment with Docker; public Chrome smoke and authenticated shell accessibility regressions now pass.

## Change guardrails

Preserve existing health/offline routes, PWA assets, context tooling, tests, and this context file. Add operational features incrementally; never remove working infrastructure while changing another app.
