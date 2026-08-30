# Operations Runbook

## Backup

Use PostgreSQL's logical dump against the running database. Keep dumps outside the repository and encrypt them before transfer or long-term storage.

```bash
mkdir -p backups

docker compose exec -T db pg_dump \
  -U "${POSTGRES_USER:-daddiction}" \
  -d "${POSTGRES_DB:-daddiction}" \
  --format=custom > "backups/daddiction-$(date +%Y%m%d-%H%M%S).dump"
```

The `media` volume contains uploaded profile photos and must be backed up separately. Static files are reproducible from the image and `collectstatic`.

```bash
docker run --rm \
  -v daddiction_media:/data:ro \
  -v "$PWD/backups":/backups \
  alpine tar czf /backups/media-$(date +%Y%m%d-%H%M%S).tar.gz -C /data .
```

Use a retention policy appropriate to the club. Verify backup readability without modifying a database:

```bash
./scripts/verify_backup.sh backups/daddiction-YYYYMMDD-HHMMSS.dump \
  backups/media-YYYYMMDD-HHMMSS.tar.gz
```

The verifier runs `pg_restore --list` and `tar -tzf` only; it never restores, drops, or modifies data. Perform periodic restore drills in a separate database or isolated environment.

## Restore rehearsal

CI runs `scripts/docker_restore_smoke.sh` after the worker smoke. It starts the PostgreSQL-backed stack, creates a uniquely named temporary database, restores a custom-format dump into it, verifies `django_migrations`, and removes the temporary database and containers on exit. Run it locally only with a disposable Compose environment.

## Restore

Stop writers before restoring. Restore into a separate database when possible, verify the result, then switch application traffic.

```bash
cat backups/daddiction-YYYYMMDD-HHMMSS.dump | docker compose exec -T db \
  pg_restore -U "${POSTGRES_USER:-daddiction}" \
  -d "${POSTGRES_DB:-daddiction}" \
  --clean --if-exists --no-owner

docker compose run --rm web python manage.py migrate --noinput
```

Restore media into the named media volume, verify `/media/` access, then restart `web` and `nginx`. Never run `--clean` against the only production database without a verified backup and a maintenance window.

## Deployment checks

1. Set `DEBUG=false`, a long random `SECRET_KEY`, production `ALLOWED_HOSTS`, HTTPS `CSRF_TRUSTED_ORIGINS` or `PUBLIC_URL`, a persistent `DATABASE_URL` (recommended for Back4App), database credentials, and email credentials.
2. On Back4App or another platform that routes directly to the web process, use the Docker image `entrypoint.sh` as the start process. Gunicorn binds to the platform `PORT` variable, defaulting to `8000` for local/Compose use; it runs migrations, optional test-account seeding, `collectstatic`, and Gunicorn. WhiteNoise serves `/static/` without requiring Nginx. Set `SEED_TEST_USERS=true` only for the test deployment; it resets only the three documented test accounts and leaves all other database records untouched.
3. Configure the Django Site and Google OAuth callback if OAuth is enabled.
4. Run `python manage.py check --deploy` with production settings.
5. Run `./scripts/validate.sh`; set `VALIDATE_DEPLOY=true` with production env values to include `check --deploy`.
6. Start Compose and wait for `/health/` to become healthy.
7. Run the full test gate in CI before deployment.
8. Confirm logs, backup freshness, and restore ownership/permissions.

The health endpoint verifies database reachability and returns HTTP 503 when the database is unavailable. Gunicorn logs to container stdout/stderr for the Compose runtime.

## Docker smoke

`./scripts/docker_smoke.sh` validates Compose, starts the base stack with the optional worker profile, waits for `/health/`, and tears the stack down. It exits with status 2 and an explicit message when Docker or `.env` is unavailable.
