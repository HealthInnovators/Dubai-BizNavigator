#!/usr/bin/env bash
# Hourly PostgreSQL backup script targeting RPO <= 1 hour cleanly with KMS upload.
set -euo pipefail

TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
BACKUP_DIR="${BACKUP_DIR:-/var/backups/dbn}"
DB_URL="${MIGRATION_DATABASE_URL:-postgresql://postgres:postgres@localhost:5432/dubai_biznavigator}"
CLEAN_DB_URL="${DB_URL/postgresql+psycopg:/postgresql:}"
S3_BACKUP_BUCKET="${S3_BACKUP_BUCKET:-}"
S3_KMS_KEY_ID="${S3_KMS_KEY_ID:-}"
BACKUP_FILE="${BACKUP_DIR}/dbn_${TIMESTAMP}.dump"

mkdir -p "${BACKUP_DIR}"
echo "[$(date -u +%FT%TZ)] Starting encrypted-ready logical backup -> ${BACKUP_FILE}"
pg_dump --format=custom --no-owner --dbname="${CLEAN_DB_URL}" --file="${BACKUP_FILE}"
sha256sum "${BACKUP_FILE}" > "${BACKUP_FILE}.sha256"

if [[ -n "${S3_BACKUP_BUCKET}" ]]; then
  KMS_ARGS=()
  if [[ -n "${S3_KMS_KEY_ID}" ]]; then
    KMS_ARGS=(--sse aws:kms --sse-kms-key-id "${S3_KMS_KEY_ID}")
  else
    KMS_ARGS=(--sse AES256)
  fi
  aws s3 cp "${BACKUP_FILE}" "s3://${S3_BACKUP_BUCKET}/postgres/${TIMESTAMP}.dump" --region me-central-1 "${KMS_ARGS[@]}"
  aws s3 cp "${BACKUP_FILE}.sha256" "s3://${S3_BACKUP_BUCKET}/postgres/${TIMESTAMP}.dump.sha256" --region me-central-1 "${KMS_ARGS[@]}"
fi

echo "[$(date -u +%FT%TZ)] Backup completed successfully (RPO target <= 1 hour)."
