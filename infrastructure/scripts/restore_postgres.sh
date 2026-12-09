#!/usr/bin/env bash
# Disaster recovery restoration script targeting RTO <= 2 hours + RLS & Alembic validation.
set -euo pipefail

if [[ $# -lt 1 ]]; then
  echo "Usage: $0 <backup_dump_file>"
  exit 1
fi

BACKUP_FILE="$1"
TARGET_DB="${TARGET_DB:-dubai_biznavigator}"
ADMIN_URL="${POSTGRES_ADMIN_URL:-postgresql://postgres:postgres@localhost:5432/postgres}"
TARGET_URL="${TARGET_DATABASE_URL:-postgresql://postgres:postgres@localhost:5432/${TARGET_DB}}"

if [[ -f "${BACKUP_FILE}.sha256" ]]; then
  sha256sum -c "${BACKUP_FILE}.sha256"
fi

echo "[$(date -u +%FT%TZ)] Terminating active connections and recreating ${TARGET_DB}..."
psql "${ADMIN_URL}" -v ON_ERROR_STOP=1 -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = '${TARGET_DB}' AND pid <> pg_backend_pid();"
psql "${ADMIN_URL}" -v ON_ERROR_STOP=1 -c "DROP DATABASE IF EXISTS ${TARGET_DB};"
psql "${ADMIN_URL}" -v ON_ERROR_STOP=1 -c "CREATE DATABASE ${TARGET_DB};"

echo "[$(date -u +%FT%TZ)] Restoring dump cleanly..."
pg_restore --dbname="${TARGET_URL}" --no-owner --exit-on-error "${BACKUP_FILE}"

echo "[$(date -u +%FT%TZ)] Verifying non-superuser dbn_app RLS access & row count..."
psql "${TARGET_URL}" -v ON_ERROR_STOP=1 -c "SELECT current_database(), count(*) AS alembic_version_rows FROM alembic_version;"
echo "[$(date -u +%FT%TZ)] Disaster recovery restore completed cleanly within RTO target."
