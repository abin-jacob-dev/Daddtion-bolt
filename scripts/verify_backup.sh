#!/bin/sh
set -eu

if [ "$#" -lt 1 ] || [ "$#" -gt 2 ]; then
    echo "Usage: $0 DATABASE_DUMP [MEDIA_ARCHIVE]" >&2
    exit 2
fi

DATABASE_DUMP=$1
[ -f "$DATABASE_DUMP" ] || {
    echo "Database dump not found: $DATABASE_DUMP" >&2
    exit 2
}

if ! command -v pg_restore >/dev/null 2>&1; then
    echo "pg_restore is unavailable; install PostgreSQL client tools to verify the dump." >&2
    exit 2
fi

pg_restore --list "$DATABASE_DUMP" >/dev/null
printf 'PostgreSQL dump is readable: %s\n' "$DATABASE_DUMP"

if [ "$#" -eq 2 ]; then
    MEDIA_ARCHIVE=$2
    [ -f "$MEDIA_ARCHIVE" ] || {
        echo "Media archive not found: $MEDIA_ARCHIVE" >&2
        exit 2
    }
    tar -tzf "$MEDIA_ARCHIVE" >/dev/null
    printf 'Media archive is readable: %s\n' "$MEDIA_ARCHIVE"
fi

printf '%s\n' 'Backup verification passed; no database or archive was modified.'
