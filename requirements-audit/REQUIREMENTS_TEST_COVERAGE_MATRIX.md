# Requirements Test Coverage Matrix

> **Note**: Test files were inventoried by inspection; **no tests were executed**.

| Requirement | Existing Test Files (`apps/backend/tests/`) | Test Classification | Missing / Unverified |
|---|---|---|---|
| **BR-1 / FR-1 (Licensing)** | `unit/test_licensing_strategist_50_scenarios.py`, `integration/test_licensing_lifecycle_api.py` | Unit + DB Integration | Live LLM + Tavily accuracy benchmark |
| **BR-2 / FR-2 (Registration & HITL)** | `unit/test_registration_automation.py`, `integration/test_registration_hitl_lifecycle.py` | Unit + Integration | Live government portal API (out-of-scope V1) |
| **BR-3 / FR-3 (Compliance & Monitor)** | `unit/test_compliance_tax_engine.py`, `integration/test_compliance_lifecycle_api.py`, `integration/test_regulatory_kb_and_monitoring.py` | Unit + Integration | Scheduled worker daemon soak test |
| **BR-4 / FR-4 (Banking)** | `unit/test_corporate_banking_engine.py`, `integration/test_banking_lifecycle_api.py` | Unit + Mock Integration | Live mTLS banking partner integration |
| **BR-5 / Security & RLS** | `integration/test_security_comprehensive.py`, `integration/test_guardrails_adversarial.py`, `integration/test_tenant_isolation_rls.py` | Security + DB RLS | Live penetration / DAST scan |
| **BR-6 / Observability & Evals** | `unit/test_observability.py`, `integration/test_observability_and_evals.py`, `integration/test_langfuse_evaluation_50_plus.py` | AI Evaluation + Unit | Live Langfuse VPC trace verification |
| **Frontend / Marketing** | `apps/frontend/tests/frontend.test.mjs`, `apps/marketing/tests/*.test.mjs` | Node Unit/QA | End-to-end Browser (Playwright/Cypress) tests |
| **Performance SLAs** | `integration/test_performance_targets.py` | Performance | Load testing under concurrent users |
