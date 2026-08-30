#!/bin/sh
set -eu

if ! command -v docker >/dev/null 2>&1; then
    echo "Docker is unavailable; install Docker to run the restore smoke test." >&2
    exit 2
fi

if [ ! -f .env ]; then
    echo "Missing .env; copy .env.example to .env and set deployment values first." >&2
    exit 2
fi

docker compose config --quiet
DUMP_FILE=$(mktemp /tmp/daddiction-restore.XXXXXX.dump)
RESTORE_DB="daddiction_restore_$(date +%s)"

cleanup() {
    set +e
    docker compose exec -T -e RESTORE_DB="$RESTORE_DB" db \
        sh -c 'dropdb -U "$POSTGRES_USER" "$RESTORE_DB"' >/dev/null 2>&1
    docker compose down >/dev/null 2>&1
    rm -f "$DUMP_FILE"
}
trap cleanup EXIT

docker compose up -d --build web nginx

for attempt in $(seq 1 30); do
    if curl -fsS http://127.0.0.1/health/ >/dev/null; then
        break
    fi
    sleep 2
done

curl -fsS http://127.0.0.1/health/ >/dev/null
docker compose exec -T web python manage.py migrate --check --noinput
docker compose exec -T db sh -c \
    'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --format=custom' >"$DUMP_FILE"

docker compose exec -T -e RESTORE_DB="$RESTORE_DB" db \
    sh -c 'createdb -U "$POSTGRES_USER" "$RESTORE_DB"'
docker compose exec -T -e RESTORE_DB="$RESTORE_DB" db \
    sh -c 'pg_restore -U "$POSTGRES_USER" -d "$RESTORE_DB" --no-owner --exit-on-error' <"$DUMP_FILE"

migration_count=$(docker compose exec -T -e RESTORE_DB="$RESTORE_DB" db \
    sh -c 'psql -At -U "$POSTGRES_USER" -d "$RESTORE_DB" -c "SELECT count(*) FROM django_migrations"')
case "$migration_count" in
    ''|*[!0-9]*)
        echo "Restore smoke: invalid migration count: $migration_count" >&2
        exit 1
        ;;
    0)
        echo "Restore smoke: restored database has no migrations" >&2
        exit 1
        ;;
esac

echo "PostgreSQL restore smoke: passed ($migration_count migrations restored)"
