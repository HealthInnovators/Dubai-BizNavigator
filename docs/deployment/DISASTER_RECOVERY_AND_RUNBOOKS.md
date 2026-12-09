# Disaster Recovery, Operations & Deployment Runbooks

- **Recovery Objectives:** **RPO <= 1 hour** | **RTO <= 2 hours**
- **Automation Scripts:** `infrastructure/scripts/backup_postgres.sh`, `infrastructure/scripts/restore_postgres.sh`, `apps/backend/scripts/verify_backup_restore.py`

---

## 1. Local Development Deployment

1. Copy `.env.example` to `.env` and review secrets.
2. Start full local development stack (PostgreSQL + pgvector, Redis, MinIO, FastAPI API, Agent Worker, Monitor Worker, Next.js Frontend):
   ```bash
   docker compose up -d --build
   ```
3. Optional self-hosted Langfuse local stack:
   ```bash
   docker compose --profile langfuse up -d
   ```
4. Verify API & UI health:
   - API Health: `GET http://localhost:8000/api/v1/health`
   - API Readiness: `GET http://localhost:8000/api/v1/ready`
   - Frontend: `http://localhost:3000`

---

## 2. Staging Deployment (Docker / Helm)

Staging deployments are automatically blocked by `.github/workflows/ci.yml` unless Lint, Mypy/TypeScript, Unit Tests, Integration Tests, Security Tests, 56-case Evaluations, Container Vulnerability Scanning, and Image Builds all pass.

```bash
helm upgrade --install dbn-staging infrastructure/helm/dubai-biznavigator \
  -n dubai-biznavigator-staging --create-namespace \
  -f infrastructure/helm/dubai-biznavigator/values-staging.yaml
```

---

## 3. Production & UAE-Hosted Deployment (`me-central-1`)

1. Provision cluster, Managed PostgreSQL 16 (`pgvector`), KMS CMK, S3 (`me-central-1`), and Vault/ExternalSecrets in **UAE Central**.
2. Apply Kubernetes base manifests or Helm production values:
   ```bash
   helm upgrade --install dbn-prod infrastructure/helm/dubai-biznavigator \
     -n dubai-biznavigator --create-namespace \
     -f infrastructure/helm/dubai-biznavigator/values-uae-prod.yaml
   ```
3. Confirm Self-Hosted Langfuse (`dbn-langfuse`), `NetworkPolicy` default-deny, `HorizontalPodAutoscaler`, and **TLS 1.3** Ingress are active.

---

## 4. Database Migration Runbook

- Always verify migrations using dedicated admin credentials (`MIGRATION_DATABASE_URL`), never the restricted runtime `dbn_app` RLS user:
  ```bash
  uv run --directory apps/backend alembic upgrade head
  ```
- Test rollback cleanly before production rollout (`alembic downgrade -1` then `alembic upgrade head`).

---

## 5. Backup & Disaster Recovery Runbook (`RPO <= 1h` / `RTO <= 2h`)

- **Scheduled Backups (`RPO <= 1h`):** `infrastructure/scripts/backup_postgres.sh` executes hourly `pg_dump --format=custom`, generates SHA-256 checksums, and uploads encrypted via `aws:kms` to S3 in `me-central-1`. Managed WAL Point-in-Time Recovery runs continuously (5-minute WAL shipping).
- **Emergency Restoration (`RTO <= 2h`):**
  1. Freeze worker & API deployments (`kubectl scale deployment dbn-backend dbn-agent-worker --replicas=0 -n dubai-biznavigator`).
  2. Restore target dump: `./infrastructure/scripts/restore_postgres.sh /var/backups/dbn/<dump>.dump`.
  3. Confirm RLS policies & non-superuser `dbn_app` isolation using `apps/backend/scripts/verify_backup_restore.py`.
  4. Restore replicas and confirm `GET /api/v1/ready` returns `200`.

---

## 6. Secret Management & Key Rotation

- **Zero Secrets in Git:** Managed exclusively via Vault / KMS + Kubernetes `ExternalSecrets` (`infrastructure/kubernetes/external-secrets.yaml`).
- **Rotation Cadence:**
  - `JWT_SECRET_KEY`: Rotate quarterly; invalidate compromised refresh families cleanly via `UserSession` revocation.
  - `BANKING_WEBHOOK_SECRET` & OAuth2 secrets: Dual-secret stagger rotation via `{ENV}_BANKING_WEBHOOK_SECRET`.
  - KMS CMKs: Annual automatic key rotation enabled in `me-central-1`.

---

## 7. Incident Response Playbook

1. **Prompt Injection / Guardrail Spike (`DBNGuardrailViolationSpike` alert):** Inspect `audit_logs` (PII-redacted), verify tenant session origin, suspend abusive tenant API access if needed.
2. **Invalid Webhook Signature Surge:** Inspect `integration_webhook_events` (`signature_valid=false`), rotate partner webhook secret in SecretsManager, confirm callbacks never processed unverified events.
3. **Database Connection Exhaustion / High Error Rate:** Inspect Grafana PostgreSQL panel, scale API/worker HPA or pgBouncer pool cleanly, engage on-call SRE escalation.
