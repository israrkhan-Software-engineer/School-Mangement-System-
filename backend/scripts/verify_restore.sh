#!/bin/sh
set -eu

if [ "$#" -ne 2 ]; then
  echo "Usage: verify_restore.sh <backup.dump> <target_database>"
  exit 1
fi

: "${POSTGRES_HOST:=localhost}"
: "${POSTGRES_PORT:=5432}"
: "${POSTGRES_USER:=sms}"

PGPASSWORD="${POSTGRES_PASSWORD:-}" pg_restore \
  --clean \
  --if-exists \
  --no-owner \
  --no-privileges \
  -h "$POSTGRES_HOST" \
  -p "$POSTGRES_PORT" \
  -U "$POSTGRES_USER" \
  -d "$2" \
  "$1"
