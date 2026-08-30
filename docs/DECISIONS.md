# Architecture Decisions

## 2026-08-30 — Use a custom email-based user from the first migration

The application requires email/password login and role-based access, so `accounts.User` is the authentication source of truth. The custom model is configured before the first migration to avoid an expensive auth-model migration later.

## 2026-08-30 — Permit teacher-managed student profiles without a linked login

Email is optional in the student-management workflow, while login is available when a user is linked. `StudentProfile.user` is therefore nullable; linked accounts must use the student role. This keeps historical/profile management independent from account provisioning.

## 2026-08-30 — Keep deployment readiness observable and restorable

The production handoff uses a database-aware `/health/` endpoint, Compose healthchecks, stdout/stderr container logs, PostgreSQL logical dumps, and separate media-volume backups. Static assets remain reproducible through `collectstatic`; uploaded media is treated as backup data.

## 2026-08-30 — Verify backups read-only before restore drills

Backup verification uses `pg_restore --list` for PostgreSQL custom dumps and `tar -tzf` for media archives. These checks confirm readability without connecting to or modifying a database; destructive restore commands remain documented only for isolated, maintenance-window drills.
