# End-to-End AI Workflow Audit

## 1. Workflow Stage Traceability (`apps/backend/app/workflows/setup_graph.py`)

```
Business Intake → Regulatory Research → Licensing Recommendation → HITL Gate 1
→ Registration Preparation → Banking Readiness → Compliance Audit → HITL Gate 2
→ Artifact Delivery → Regulatory Monitoring
```

| Stage | Node / Module | Connection & Persistence |
|---|---|---|
| **1. Intake** | `StartupProfileInput` (`contracts.py`) | Validated via Pydantic; stored in `SetupWorkflowState`. |
| **2. Regulatory Research** | `execute_regulatory_researcher` | Uses `Tavily` / `pgvector` RAG (`regulatory_tools.py`). |
| **3. Licensing** | `execute_licensing_strategist` | Produces `LicensingRecommendation` + `/workspace/licensing_matrix.md`. |
| **4. HITL Gate 1** | `langgraph.types.interrupt` + `enforce_non_bypassable_hitl_gate` | Pauses graph; persisted via `AsyncPostgresSaver` when DB is reachable (`main.py` lines 33–40). |
| **5. Registration** | `execute_form_automation` | Produces `RegistrationPayload` + `/workspace/registration_payload.json`. |
| **6. Banking Readiness** | `execute_banking_readiness` | Produces `BankingReadinessPackage` + `/workspace/business_plan.md`. |
| **7. Compliance Audit** | `execute_compliance_auditor` | Validates citations, PII masking, and `/workspace/compliance_checklist.md`. |
| **8. HITL Gate 2** | `langgraph.types.interrupt` | Final sign-off before external dispatch. |
| **9. Artifact Delivery** | `vfs.py` + S3/MinIO + `/api/v1/workspaces` | Signed URLs / VFS snapshots. |
| **10. Monitoring** | `app/workers/` + `app/regulatory/` | Decoupled scheduled worker; requires runtime verification. |

## 2. Key Risk
`AgentExecutionEngine` (`workflows/engine.py` lines 72–73) keeps `_jobs` and `_tasks` in process-local memory, meaning job status polling across multiple backend replicas will fail without a shared store (e.g., Redis/PostgreSQL).
