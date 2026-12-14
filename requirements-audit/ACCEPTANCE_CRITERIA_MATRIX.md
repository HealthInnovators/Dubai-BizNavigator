# Acceptance Criteria Matrix

| Req ID | Measurable Acceptance Criterion | Verification Method |
|---|---|---|
| **BR-1 / FR-1** | Given a `StartupProfileInput`, system outputs a `LicensingRecommendation` with `>= 95%` jurisdiction accuracy and `>= 1` official UAE domain citation. | AI Evaluation (`evals/run_langfuse_evals.py`) + Unit Test |
| **BR-2 / FR-2** | `form-automation-agent` generates valid `RegistrationPayload` and pauses at `HITL Gate 1` / `HITL Gate 2`; external submission is blocked until `hitl_approved=True`. | LangGraph Checkpointer Integration Test (`test_registration_hitl_lifecycle.py`) |
| **BR-3 / FR-3** | Regulatory monitor detects simulated portal hash changes and persists `RegulatoryAlert` scoped to impacted workspaces. | Integration Test (`test_regulatory_kb_and_monitoring.py`) |
| **BR-4 / FR-4** | `banking-readiness-agent` produces `BankingReadinessPackage` with 12-month financial projections and KYC checklist. | Unit & Integration Test (`test_banking_lifecycle_api.py`) |
| **BR-5 / SRD §7.2** | Cross-tenant queries under `dbn_app` role return 0 rows; PII patterns (Emirates ID, Passport, IBAN) are redacted in Langfuse traces. | Security & RLS Integration Tests (`test_tenant_isolation_rls.py`, `test_security_comprehensive.py`) |
| **SRD §8** | Initial licensing response `<= 30s (p95)`, full package `<= 90s (p95)`, SSE first token `<= 2s`. | Performance Test (`test_performance_targets.py`) |
