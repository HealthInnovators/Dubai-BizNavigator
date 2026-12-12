# Dubai BizNavigator — Langfuse Observability & Evaluation Dashboards

- **Version:** 1.0
- **Date:** 2026-12-09
- **SDK:** Langfuse Python SDK `v5.3.0` (`get_client`, `Langfuse`, `observe`, `propagate_attributes`, `CallbackHandler`)
- **OTLP & LangSmith Posture:** `LANGSMITH_TRACING="false"`, `LANGSMITH_OTEL_ENABLED="false"`, zero competing OTLP exporters installed.

---

## 1. Trace Hierarchy & Allowlisted Metadata

Every execution produces a structured nested hierarchy with redacted inputs/outputs and strict metadata allowlisting:

```text
HTTP Request Span (http.<METHOD>.<PATH>)
└── dubai-biznavigator-orchestrator (agent)
    ├── subagents.parallel_licensing_and_research (agent)
    │   ├── licensing-strategist
    │   └── regulatory-researcher + search_uae_regulations (tool)
    ├── guardrails.retrieval_check (guardrail)
    ├── licensing-strategist (agent)
    ├── HITL Gate 1 pause + human wait duration metric
    ├── form-automation-agent (agent)
    ├── banking-readiness-agent (agent)
    ├── compliance-auditor (agent)
    ├── HITL Gate 2 pause + human wait duration metric
    └── artifact_finalization (span)
```

Allowlisted trace metadata keys (`ALLOWLISTED_METADATA_KEYS`): `trace_id`, `user_id`, `organization_id`, `tenant_id`, `workspace_id`, `session_id`, `workflow_id`, `agent_name`, `environment`, `execution_status`, `jurisdiction`, `application_version`, `gate_type`, `phase`, `step_count`, `duration_ms`, `retry_count`, `error_code`. Telemetry IDs are strictly observational and **never** substituted for JWT/RBAC/RLS authorization.

---

## 2. Dashboard Inventory (`apps/backend/evals/langfuse_dashboards.json`)

| Dashboard | Tracked Metrics / Scores | Target Threshold / Alert |
|---|---|---|
| **Agent Performance** | `avg_agent_duration_ms`, `subagent_task_completion` | Completion >= 98% |
| **Workflow Completion** | `workflow_started_count`, `workflow_completed_count`, `workflow_completion_rate`, `avg_hitl_wait_seconds` | Track drop-offs at Gate 1 / Gate 2 |
| **Cost Analysis** | `llm_tokens_input`, `llm_tokens_output`, `llm_cost_usd_total` | < USD 2.50 per full package |
| **Latency** | `package_latency_p95_seconds`, `avg_tool_duration_ms` | p95 <= 90.0 seconds |
| **Citation Accuracy** | `citation_validity_rate`, `unsupported_citation_rate` | Unsupported rate < 1% |
| **Guardrail Violations** | `guardrail_violation_count` (broken down by rail & action) | Alert on spikes / escalations |
| **Failed Executions** | `workflow_failed_count`, `error_rate`, `retry_count` | Alert on circuit breaker opens |
| **PII Protection Events** | `pii_redaction_count`, `pii_masking_integrity` | 100% pre-ingestion redaction |

> Benchmarks above represent evaluation target gates configured in `evals/run_langfuse_evals.py`, not live production throughput claims.
