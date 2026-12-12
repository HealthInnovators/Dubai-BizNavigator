# Dubai BizNavigator — Integration Specification

- **Version:** 1.0
- **Date:** 2026-12-08
- **Purpose:** External SDK contracts, security wrappers, retry policies, and truthfulness guarantees

---

## 1. Tavily UAE Regulatory Search (`TavilyRegulatorySearchAdapter`)
- **Port:** `RegulatorySearchPort` (`backend/app/domain/ports.py`)
- **Domain Allowlist (Strictly Enforced):**
  `dubaidet.gov.ae`, `investindubai.gov.ae`, `dmcc.ae`, `dubaichamberdigital.com`, `difc.ae`, `difc.com`, `adgm.com`, `tax.gov.ae`, `moec.gov.ae`, `centralbank.ae`, `vara.ae`, `dfsa.ae`, `ifza.com`
- **Caching & Resilience:** Results hashed and cached in Redis for 15 minutes; failed queries raise `ExternalIntegrationError` rather than fabricating citations.
- **Citation Guard:** Every extracted item must include non-empty `url` matching an allowlisted domain.

## 2. Corporate Banking Partner Gateway (`CorporateBankingAdapter`)
- **Port:** `BankingWorkflowPort`
- **Security Controls (SRD §6.2):**
  1. **OAuth2 + mTLS Transport:** Configurable SSL client certificate/key paths (`BANKING_MTLS_CERT_PATH`, `BANKING_MTLS_KEY_PATH`) alongside OAuth2 token acquisition (`httpx.AsyncClient(cert=...)`).
  2. **Idempotency:** Every outbound POST sends `Idempotency-Key: <uuid4>` derived deterministically per gate submission.
  3. **Exponential Backoff + Circuit Breaker:** Up to 5 retries (`1s * 2^attempt` in prod, configurable for tests); opens circuit for 60s after 5 consecutive 5xx/network failures.
  4. **Webhook Security (`POST /v1/webhooks/banking`):** Mandatory `HMAC-SHA256` signature check (`hmac.compare_digest`) + Redis `webhook:seen:{event_id}` replay prevention.
- **Sandbox Truthfulness Guarantee:** When `BANKING_SANDBOX_MODE=True`, all API responses explicitly return `"sandbox": true` and `"integration_mode": "sandbox"`, and the UI clearly displays *"Sandbox Banking Simulation — Live Partner API Credentials Not Configured"*.

## 3. Langfuse Observability (`LangfuseObservabilityAdapter` — SDK v3+)
- **Port:** `ObservabilityPort`
- **Conflict Prevention (SRD §4.1, ADR-002):**
  - `LANGSMITH_TRACING="false"` & `LANGSMITH_OTEL_ENABLED="false"` enforced in `Settings.model_post_init()`.
  - Neither `langsmith[otel]` nor `opentelemetry-exporter-otlp-proto-http` is installed.
- **SDK v3+ Usage Pattern:**
  - `get_client()` verified via `auth_check()` in FastAPI lifespan.
  - `@observe()` + `propagate_attributes(user_id=tenant_id, session_id=workspace_id, tags=..., metadata=redacted_metadata)`
  - `CallbackHandler` passed into LangGraph `config={"callbacks": [handler]}`.
  - Explicit `flush()` called in worker shutdown (`RegulatoryMonitorWorker`) and evaluation scripts (`run_langfuse_evals.py`).

## 4. NVIDIA NeMo Guardrails (`NemoGuardrailsAdapter`)
- **Port:** `GuardrailsPort` (**ADR-004**)
- **Config Location:** `backend/config/guardrails/` (`config.yml`, Colang rail definitions, prompt-injection & citation checks).
- **Replaceability:** Swappable via DI container (`Container.guardrails`).
- **Checks Executed:**
  1. Input prompt-injection / jailbreak detection + PII redaction.
  2. Subagent tool-call allowlist + HITL pre-condition enforcement.
  3. Output non-legal-representation disclaimer + citation grounding + zero PII leak check.

## 5. Mem0 Long-Term Memory (`Mem0MemoryAdapter`)
- **Port:** `MemoryPort` (**ADR-005**)
- **Backing Store:** PostgreSQL `pgvector` extension (`vector_store` config pointing to `DATABASE_URL`).
- **Tenant Isolation Contract:** Every `add()` and `search()` call injects composite `user_id=f"{tenant_id}:{user_id}"` and `filters={"tenant_id": tenant_id}`, preceded by deterministic PII masking so personal identity documents never enter embeddings.

## 6. S3-Compatible Object Storage (`S3ObjectStorageAdapter`)
- **Port:** `ObjectStoragePort` (**ADR-006**)
- **Local Dev / CI:** MinIO container in `docker-compose.yml`.
- **Production:** AWS S3 (`me-central-1` UAE) or UAE sovereign S3-compatible bucket with `AES256` / `aws:kms` server-side encryption and short-lived presigned URLs (`300s` TTL).

## 7. Scheduled Regulatory Update Monitor Worker
- **Application Service:** `RegulatoryUpdateMonitor` (`app/application/regulatory_monitor.py`)
- **Worker:** `RegulatoryMonitorWorker` (`app/infrastructure/workers/monitor_worker.py`)
- **Flow:** Queries whitelisted UAE portals -> computes SHA-256 content hashes -> compares against `regulatory_sources.last_content_hash` -> persists `RegulatoryAlert` & `RegulatoryAlertImpact` rows in PostgreSQL -> wraps run in `@observe` + `tags=["regulatory-monitor"]` -> calls `flush()`.
