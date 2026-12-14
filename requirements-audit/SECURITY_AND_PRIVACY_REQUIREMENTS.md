# Security and Privacy Requirements Audit

| Control | Requirement (BRD/PRD/SRD) | Source-Code Evidence (`ba54cec`) | Status |
|---|---|---|---|
| **Authentication** | OAuth2 / JWT (SRD §2) | `pyjwt[crypto]` + `pwdlib[argon2]` in `app/api/v1/endpoints/auth.py` | ✅ Implemented (runtime unverified) |
| **Authorization / RBAC** | Role-based access | `app/core/rbac.py`, `f7640d310a1c` migration | ✅ Implemented (runtime unverified) |
| **PostgreSQL RLS** | Tenant-scoped RLS (SRD §7.2) | `f78691db4e0b_initial_schema_and_rls.py`, `dbn_app` role | ✅ Implemented (requires live Postgres to enforce) |
| **LangGraph Checkpoints** | Isolated per tenant/thread | `SetupWorkflowState` (`tenant_id`, `workflow_id`) + `AsyncPostgresSaver` | ✅ Implemented |
| **VFS Isolation** | `/tenants/{tenant_id}/{session_id}/` | `app/agents/vfs.py` | ✅ Implemented |
| **PII Masking** | Redact Emirates ID, Passport, IBAN | `app/guardrails/pii_detector.py`, `mask_telemetry_payload` in `main.py` | ✅ Implemented |
| **Langfuse Isolation** | Zero OTLP, `user_id`/`session_id` tags | `LANGSMITH_TRACING=false`, `langfuse>=5.2.0` | ✅ Implemented |
| **Mem0 Isolation** | Tenant-isolated memory | `app/memory/mem0_service.py`, `d279b3583087` | ✅ Implemented |
| **NeMo Guardrails** | Prompt injection & HITL bypass defense | `app/guardrails/nemo_adapter.py` (`_PROMPT_INJECTION_PATTERNS`) | ✅ Implemented |
| **Banking & Webhooks** | mTLS + OAuth2 + HMAC-SHA256 | `app/banking/adapters.py` (HMAC present; **mTLS unverified**) | ⚠️ Partial |
| **CORS & Secrets** | Strict origins, no default secrets | `main.py` uses `allow_methods=["*"]`; `config.py` has dev secret defaults | ❌ **Source-level defect** |
