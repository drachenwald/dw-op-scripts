#!/bin/bash
# Dumps the OP database to $OP_BACKUP_DIR.
# Connection settings come from the environment; the password is read from a
# file mounted at runtime (compose secret), never stored in this repo or image.
set -euo pipefail

: "${OP_DB_HOST:?OP_DB_HOST not set}"
: "${OP_DB_USER:?OP_DB_USER not set}"
: "${OP_DB_NAME:?OP_DB_NAME not set}"
OP_DB_PASSWORD_FILE="${OP_DB_PASSWORD_FILE:-/run/secrets/op_db_password}"
OP_BACKUP_DIR="${OP_BACKUP_DIR:-/backups/op}"
OP_BACKUP_KEEP_DAYS="${OP_BACKUP_KEEP_DAYS:-60}"

mkdir -p "$OP_BACKUP_DIR"
db_backup=$(date +"%Y-%m-%d_%H-%M-%S")
out="$OP_BACKUP_DIR/op_$db_backup.sql.gz"

trap 'rm -f "$out.tmp"' EXIT

# MYSQL_PWD keeps the password off the command line / process list.
MYSQL_PWD="$(cat "$OP_DB_PASSWORD_FILE")" \
  mysqldump -h "$OP_DB_HOST" -u "$OP_DB_USER" --no-tablespaces --single-transaction "$OP_DB_NAME" \
  | gzip > "$out.tmp"
mv "$out.tmp" "$out"
echo "wrote $out"

find "$OP_BACKUP_DIR" -name 'op_*.sql.gz' -mtime "+$OP_BACKUP_KEEP_DAYS" -delete
