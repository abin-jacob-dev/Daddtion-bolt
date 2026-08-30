# Context Index

This index is the durable map for incremental work. Load `docs/PROJECT_CONTEXT.md`, `docs/PHASE_STATUS.md`, `docs/DATA_RULES.md`, `docs/ROUTES.md`, `docs/DECISIONS.md`, `docs/CHANGE_PROTOCOL.md`, and the target app context plus direct dependencies listed below.

| App | Direct dependencies | Main contracts |
| --- | --- | --- |
| `accounts` | `core`, `students` | login, roles, OAuth, role guards |
| `students` | `accounts` | profile lifecycle, account provisioning |
| `attendance` | `accounts`, `students`, `notifications` | session/record invariants, transactional writes |
| `analytics` | `accounts`, `attendance`, `students` | summaries, percentages, leaderboard |
| `reports` | `accounts`, `analytics`, `students` | shared report rows, exports |
| `notifications` | `attendance`, `accounts` | idempotent delivery, Celery boundary |
| `core` | none | health, offline route, context tooling |

## Update protocol

1. Read shared context, `docs/DECISIONS.md`, `docs/CHANGE_PROTOCOL.md`, the target context, and listed direct dependency contexts.
2. Implement one coherent vertical slice without removing existing files, apps, routes, migrations, tests, or context records.
3. Run focused tests and `python manage.py project_context --validate`.
4. Update the target context's implementation, validation, and risks.
5. Update phase status only when phase-level behavior changed.

`python manage.py project_context <app>` prints the relevant context bundle. `python manage.py project_context --validate` checks that all apps have context files with the required sections. Follow `docs/CHANGE_PROTOCOL.md` for non-destructive, procedural changes.
