#!/bin/bash
# Dump the ARIA database to $BACKUP_DIR as aria_backup_<timestamp>.sql.gz.
# Connection comes from the standard PG* variables (PGHOST, PGUSER, PGPASSWORD,
# PGDATABASE) or from DATABASE_URL (the app's SQLAlchemy URL is accepted).
# Exits non-zero on failure and never leaves a partial or empty backup behind.
set -euo pipefail

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="${BACKUP_DIR:-/backups}"
RETENTION_DAYS="${RETENTION_DAYS:-7}"
FINAL="${BACKUP_DIR}/aria_backup_${TIMESTAMP}.sql.gz"
TMP="${FINAL}.partial"

mkdir -p "$BACKUP_DIR"
trap 'rm -f "$TMP"' EXIT

CONN=()
if [ -n "${DATABASE_URL:-}" ]; then
  CONN=("${DATABASE_URL/+asyncpg/}")   # pg_dump does not understand the +asyncpg driver suffix
fi

echo "Starting ARIA database backup at $TIMESTAMP..."
for attempt in 1 2 3 4 5; do
  if pg_isready -q -t 5 ${CONN[@]+"${CONN[@]}"}; then break; fi
  echo "Database not ready (attempt $attempt/5); waiting 10s..."
  sleep 10
done

pg_dump ${CONN[@]+"${CONN[@]}"} | gzip -c > "$TMP"
gzip -t "$TMP"
if [ "$(gzip -cd "$TMP" | head -c 64 | wc -c)" -eq 0 ]; then
  echo "Backup is empty; not keeping it." >&2
  exit 1
fi
mv "$TMP" "$FINAL"

echo "Cleaning up backups older than ${RETENTION_DAYS} days..."
find "$BACKUP_DIR" -name "aria_backup_*.sql.gz" -mtime "+${RETENTION_DAYS}" -delete
# Remove empty leftovers from older versions of this script.
find "$BACKUP_DIR" -name "aria_backup_*.sql" -size 0 -delete

echo "Backup complete: $(basename "$FINAL")"
ls -lh "$FINAL"
