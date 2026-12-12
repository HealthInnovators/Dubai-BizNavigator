# Architecture Decision Record 001: Frontend Stack Reconciliation (Next.js + TypeScript + shadcn/ui) & POST SSE Streaming

- **Status:** Proposed
- **Date:** 2026-12-08
- **Decision Makers:** Principal Software Architect, Senior AI Engineer, Full-Stack Lead
- **Related Documents:** Master Project Instructions (§2), SRD (§2, §3.2), existing `frontend/` (Vite + A2UI)

---

## 1. Context & Identified Contradiction / Outdated Example

Two discrepancies were identified during repository and document inspection:

1. **Frontend Technology Stack Contradiction:**
   - The **Master Project Instructions (§2)** and **SRD (§2, Architecture Layer 1)** mandate **Next.js, React, TypeScript, Tailwind CSS, and shadcn/ui**.
   - The existing repository currently contains `frontend/` built with **Vite + Vanilla JavaScript + `@a2ui/web_core` / `@a2ui/lit`** and a separate `marketing-site/` built with Vite + Vanilla JS.
2. **SSE Transport Protocol Contradiction in SRD:**
   - **SRD §2 (Layer 1)** references `"EventSource Client"`.
   - **SRD §3.2 & §6.1 (INT-02)** define the streaming endpoint as `POST /v1/sessions/{session_id}/messages` (and `POST /v1/sessions/{session_id}/stream`) accepting a JSON body (`UserInput`).
   - Browser-native `window.EventSource` only supports HTTP `GET` requests without custom `Authorization` headers or JSON request bodies, making `EventSource` incompatible with authenticated `POST` endpoints.

## 2. Impact

- Continuing with Vite + Vanilla JS violates the Master Project Instructions and SRD §2, creates maintenance friction without TypeScript type safety or shadcn/ui accessibility primitives, and leaves SSR/authentication routing underdeveloped.
- Using `window.EventSource` for `POST /v1/sessions/{id}/messages` fails at runtime because browsers cannot pass JWT `Authorization` headers or `POST` bodies through `EventSource`.

## 3. Decision

1. **Primary Application Frontend (`frontend-next/` or replacing `frontend/` in Phase 5):** Build the production Dubai BizNavigator web application using **Next.js (App Router), React, TypeScript, Tailwind CSS, and shadcn/ui**.
2. **Structured UI Payload Rendering:** Preserve declarative server-driven UI event semantics (`licensing_matrix`, `hitl_gate_1`, `hitl_gate_2`, `business_plan`, `compliance_checklist`, `regulatory_alert`) as strongly-typed discriminated TypeScript unions validated with Zod and rendered via **shadcn/ui** React components (never executing raw HTML/JS from LLMs; Markdown rendered safely with `react-markdown` + sanitization).
3. **SSE Transport Mechanism:** Implement SSE consumption via `fetch()` + `ReadableStream` (`getReader()` + `TextDecoder`) with JWT `Authorization: Bearer <token>` headers and `AbortController` cancellation/retry support.
4. **Legacy Vite Prototype Disposition:** Retain `frontend/` only as a transitional prototype until the Next.js application passes end-to-end parity tests, then deprecate or archive it.

## 4. Consequences

- **Positive:** Full TypeScript type safety across API/SSE contracts, native OAuth2/JWT header support over `POST` SSE streams, first-class shadcn/ui accessibility and enterprise aesthetics, and strict compliance with Master Project Instructions and SRD.
- **Negative / Trade-off:** Requires implementing the Next.js frontend in a dedicated phase rather than reusing the Vite Vanilla JS DOM code directly.
