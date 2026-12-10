#!/bin/bash
# Bastionary — Database Backup Script
# Usage: bash scripts/backup.sh [backup_dir]
# Run via cron: 0 2 * * * /opt/bastionary/scripts/backup.sh /backups/bastionary

set -e

BACKUP_DIR="${1:-/backups/bastionary}"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="$BACKUP_DIR/bastionary_$TIMESTAMP.sql.gz"

mkdir -p "$BACKUP_DIR"

echo "Backing up Bastionary database..."
docker-compose -f /opt/bastionary/docker-compose.yml exec -T db \
    pg_dump -U bastionary bastionary | gzip > "$BACKUP_FILE"

echo "Backup saved: $BACKUP_FILE ($(du -h "$BACKUP_FILE" | cut -f1))"

# Keep last 30 days of backups
find "$BACKUP_DIR" -name "bastionary_*.sql.gz" -mtime +30 -delete
echo "Cleaned up backups older than 30 days."
