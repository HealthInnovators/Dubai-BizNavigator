# Architecture Deviation Report

## 1. Documented vs Implemented Architecture

| Area | BRD / PRD / SRD Spec | Actual Implementation (`ba54cec`) | ADR Reference | Assessment |
|---|---|---|---|---|
| **Backend Style** | Clean Architecture / 5-layer topology | Modular Monolith (`apps/backend/app/`) | `ADR-007`, `ADR-008` | **Documented & Justified** |
| **Frontend Stack** | Next.js + Tailwind + EventSource | Next.js 15.3.3 + React 19 + TypeScript + `fetch` SSE | `ADR-001` | **Documented & Justified** (POST SSE vs EventSource GET) |
| **Memory** | Long-term memory (PRD §5) | `mem0ai` + `pgvector` + governance migration | `ADR-005` | **Documented & Justified** |
| **Guardrails** | Intent validation filter (SRD §7.3) | NVIDIA NeMo Guardrails + PII detector | `ADR-004` | **Documented & Justified** |
| **API Routes** | `/v1/sessions/*` (SRD §6.1) | `/api/v1/workflows`, `/api/v1/stream`, `/api/v1/workspaces` | `ADR-001` | **Requires SRD update** |
| **Package Manager** | `poetry` (SRD §9.1) | `uv` (`uv.lock`, `pyproject.toml`) | `ADR-008` | **Documented & Justified** |
