# Repository Change Protocol

This project is maintained incrementally. Existing files, apps, migrations, context records, routes, tests, and documented invariants are preserved when adding features.

## Required procedure

1. Read `docs/PROJECT_CONTEXT.md`, `docs/PHASE_STATUS.md`, `docs/DATA_RULES.md`, `docs/ROUTES.md`, `docs/DECISIONS.md`, `docs/CONTEXT_INDEX.md`, the target app `CONTEXT.md`, and direct dependency contexts.
2. Inspect the target files before editing.
3. Prefer additive changes and focused edits. Do not delete, reset, replace, or rename existing app/files/features unless the user explicitly requests it and the impact is documented.
4. Preserve each app's `CONTEXT.md`; update its dependencies, contracts, invariants, implementation state, validation, and next risks after a coherent slice.
5. Add or update focused tests with the feature. Preserve existing tests and migrations.
6. Run `python manage.py check`, migration consistency checks, focused tests, and the full suite when practical.
7. Run `python manage.py project_context --validate` before handoff.
8. Update `docs/PHASE_STATUS.md`, `docs/ROUTES.md`, and `docs/PROJECT_CONTEXT.md` only when their subjects changed.

## Non-destructive rule

No feature work may remove an app, context file, route contract, migration, test package, or existing behavior as a side effect. If a structural migration is unavoidable, keep a compatibility layer or migration note and validate every dependent app.

## Context format

Every app under `apps/` must have a `CONTEXT.md` containing: Responsibility, Dependencies, Public contracts, Invariants, Implementation state, Validation, and Next risks.
