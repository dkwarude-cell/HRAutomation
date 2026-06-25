#!/bin/bash
set -e

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="${BACKUP_DIR:-/backups}"

mkdir -p "$BACKUP_DIR"

echo "Starting ARIA database backup at $TIMESTAMP..."
pg_dump "$DATABASE_URL" > "${BACKUP_DIR}/aria_backup_${TIMESTAMP}.sql"

echo "Compressing backup..."
gzip "${BACKUP_DIR}/aria_backup_${TIMESTAMP}.sql"

echo "Cleaning up backups older than 7 days..."
find "$BACKUP_DIR" -name "aria_backup_*.sql.gz" -mtime +7 -delete

echo "Backup complete: aria_backup_${TIMESTAMP}.sql.gz"
ls -lh "${BACKUP_DIR}/aria_backup_${TIMESTAMP}.sql.gz"
