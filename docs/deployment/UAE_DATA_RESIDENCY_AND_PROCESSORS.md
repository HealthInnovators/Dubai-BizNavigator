# UAE Data Residency & Third-Party Data Processor Assessment

- **Document ID:** `DBN-RES-001`
- **Target Cloud Region:** UAE Central (`me-central-1` — Dubai/Abu Dhabi)
- **Last Assessed:** 2026-12-09

> [!IMPORTANT]
> Hosting the FastAPI container in a UAE cloud region does **not** automatically make the entire Dubai BizNavigator platform UAE data-resident. Every persistence tier, memory store, observability collector, web-research provider, and foundation-model provider must be assessed independently.

---

## 1. End-to-End Component & Data Residency Matrix

| Service Component | Default Local / Staging Mode | Production UAE-Resident Architecture | External / Cross-Border Transfer Risk & Controls |
|---|---|---|---|
| **Compute & API / Workers** | Docker Compose / Staging Cluster | Kubernetes (EKS / AKS / Sovereign VPC in `me-central-1`) | Zero cross-border compute transfer; Pod Security `restricted` + `NetworkPolicy` default deny |
| **Primary Database & Checkpointer** | `pgvector/pgvector:pg16` (Docker / local PG17) | Managed PostgreSQL 16 + `pgvector` in `me-central-1` with Multi-AZ + KMS CMK (`aws:kms`) | Strictly UAE-resident; kernel-level `FORCE ROW LEVEL SECURITY` on 36+ tenant tables |
| **Long-Term Memory (Mem0)** | `MEM0_PROVIDER=pgvector_oss` | `MEM0_PROVIDER=pgvector_oss` backed by UAE Managed PostgreSQL (`me-central-1`) | **MUST NOT** set `MEM0_PROVIDER=platform` in strict UAE-resident mode (cloud Mem0 transfers data outside UAE); raw KYC/passports/IBANs are strictly excluded |
| **Object Storage & Backups** | MinIO (`localhost:9000`, AES-256) | S3 / Object Storage in `me-central-1` with Customer-Managed KMS keys & same-country backup vault | Strictly UAE-resident; short-lived pre-signed URLs (`<= 900s`), AES-256 / SSE-KMS enforced |
| **Observability (Langfuse)** | Langfuse Cloud or Self-Hosted Compose profile (`langfuse`) | **Self-Hosted Langfuse** inside private UAE VPC (`infrastructure/kubernetes/langfuse-selfhosted.yaml`) | Switching from SaaS `cloud.langfuse.com` (EU/US) to self-hosted VPC keeps all traces/evals inside UAE; pre-ingestion PII scrubber (`app/observability/redaction.py`) strips sensitive fields before export |
| **Guardrails (NeMo Guardrails)** | In-process `nemoguardrails v0.25.0` | In-process `nemoguardrails` sidecar/runtime inside UAE pods | No external third-party guardrail SaaS calls made with unredacted PII |
| **LLM Providers (Anthropic / OpenAI)** | API key injected via Vault / KMS | UAE-region Bedrock / Azure OpenAI UAE North (Dubai) OR Zero-Data-Retention Enterprise DPA endpoints | **CRITICAL PROCESSOR WARNING:** Direct Anthropic / OpenAI public APIs process prompts outside UAE. Production UAE-residency deployments should route `LLM_PROVIDER=openai_compatible` to regional UAE endpoints (e.g., Azure OpenAI UAE North) AND enforce NeMo PII redaction prior to prompt submission |
| **Regulatory Web Search (Tavily)** | Curated domain-restricted search | Domain-restricted search + local UAE portal `pgvector` cache | Queries contain only regulatory topic keywords (never company PII/KYC); only official `.gov.ae` / `.ae` authority URLs substantiate requirements |
| **Transactional Email (SendGrid / SMTP)** | `InMemoryLoggingEmailDelivery` | UAE/regional SMTP relay or signed DPA transactional provider | Only auth tokens/notification subjects are sent; never attach unencrypted KYC docs or raw financial tables |
| **Corporate Banking Adapters** | Sandbox Mock Adapters (`BANKING_SANDBOX_MODE=true`) | UAE Partner Bank APIs over OAuth2 + Mutual TLS (`mTLS`) | Partner bank traffic terminates directly in UAE financial institutions over mTLS; HMAC-SHA256 webhooks verified prior to processing |
