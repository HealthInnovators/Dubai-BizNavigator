# Dubai BizNavigator — User Journey & Multi-Agent Interaction Diagrams

- **Version:** 1.0 (Phase 17 Reference)
- **Date:** 2026-12-09
- **Companion Architecture Docs:**
  - [System Architecture](./SYSTEM_ARCHITECTURE.md)
  - [Agent Design](./AGENT_DESIGN.md)
  - [Database ER Diagram](./DATABASE_DESIGN.md)
  - [API Specification](../api/API_SPECIFICATION.md)

---

## 1. End-to-End Founder User Journey Diagram

```mermaid
journey
    title Dubai BizNavigator — Founder End-to-End Journey
    section Account & Workspace Onboarding
      Register founder & create UAE org: 5: Founder
      Create isolated business workspace: 5: Founder
      Complete 9-step save-and-resume intake: 5: Founder
      Upload KYC / passport docs (zero-inference): 4: Founder, Form Agent
    section Licensing & Regulatory Grounding
      Trigger multi-agent analysis: 5: Founder, Orchestrator
      Compare Mainland DET vs Free Zones (11 criteria): 5: Licensing Strategist
      Review verified UAE portal citations: 5: Regulatory Researcher
      Approve HITL Gate 1 (Lock Jurisdiction): 5: Founder
    section Dossier Prep, Banking & Compliance Audit
      Generate DET/DMCC/DIFC/DIC registration dossier: 5: Form Agent
      Assess KYB readiness & edit 12m financials: 5: Banking Agent
      Generate 17-section business plan PDF: 5: Banking Agent
      Run 6-domain UAE tax/VAT/UBO/ESR compliance audit: 5: Compliance Auditor
    section Sign-Off, Export & Ongoing Monitoring
      Approve HITL Gate 2 (Authorize Export Only): 5: Founder
      Download DOCX / PDF / Markdown artifacts: 5: Founder
      Activate & review official portal alerts: 5: Regulatory Monitor
```

---

## 2. Multi-Agent Interaction & Guardrail Sequence Diagram

```mermaid
sequenceDiagram
    autonumber
    actor Founder
    participant UI as Next.js Agent Workspace
    participant API as FastAPI + NeMo Guardrails
    participant Orch as Root Orchestrator (LangGraph)
    participant LS as Licensing Strategist
    participant RR as Regulatory Researcher
    participant FA as Form Automation Agent
    participant BA as Banking Readiness Agent
    participant CA as Compliance Auditor (Read-Only)
    participant DB as PostgreSQL + RLS + Mem0 + VFS

    Founder->>UI: Submit setup objective & intake
    UI->>API: POST /api/v1/workflows/jobs
    API->>API: Input Guardrails (Injection / PII scrub)
    API->>Orch: Dispatch dubai_company_setup + Trace ID
    Orch->>DB: Retrieve Mem0 tenant context & create VFS root
    Orch->>LS: Delegate scored jurisdiction evaluation
    Orch->>RR: Delegate official UAE portal research + pgvector
    LS-->>Orch: LicensingRecommendation + /workspace/licensing_matrix.md
    RR-->>Orch: RegulatoryResearchResult + verified citations
    Orch-->>UI: SSE Event -> Pause at HITL Gate 1 (interrupt)
    Founder->>UI: Review matrix & Approve HITL Gate 1
    UI->>API: POST /sessions/{id}/approve (Gate 1)
    par Parallel Authorized Preparation
        Orch->>FA: Draft registration dossier (HITL Gate 2=false)
        Orch->>BA: Compute 12m financials + 17-section plan
    end
    Orch->>CA: Audit citations, schemas, cost bands & PII redaction
    CA-->>Orch: ComplianceAuditResult (APPROVED / CHANGES_REQUIRED)
    Orch-->>UI: SSE Event -> Pause at HITL Gate 2 (interrupt)
    Founder->>UI: Confirm payload & Approve HITL Gate 2
    UI->>API: POST /sessions/{id}/approve (Gate 2)
    Orch->>DB: Persist final VFS artifacts + Mem0 updates + flush Langfuse
    Orch-->>UI: SSE Event -> COMPLETED (download DOCX/PDF/MD)
```
