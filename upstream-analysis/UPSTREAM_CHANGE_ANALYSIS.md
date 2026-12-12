# Upstream Change Analysis — Dubai BizNavigator

> **Analysis Date**: 2026-12-12  
> **Current Branch (`dev`)**: `2d59cb0` (based on `184a9c6`)  
> **Upstream Branch (`origin/main`)**: `18debaf`  
> **Common Ancestor**: `184a9c620d86e4728a06d1975aa96d6a49e4db68`

---

## 1. Repository State Verification

| Metric | Value | Source |
|---|---|---|
| Current working branch | `dev` at `2d59cb0` | `git branch -vv` |
| Local `main` | `184a9c6` (behind `origin/main` by 3 commits) | `git branch -vv` |
| Remote `origin/main` | `18debaf` | `git log --oneline -n 5 origin/main` |
| Common ancestor | `184a9c620d86e4728a06d1975aa96d6a49e4db68` | `git merge-base dev origin/main` |
| `dev` changes since `184a9c6` | 1 commit (`2d59cb0`): 11 files in `audit-reports/`, +880 lines | `git show --stat 2d59cb0` |
| `origin/main` changes since `184a9c6` | 3 commits (`36a51c6`, `c1f53af`, `18debaf`): 586 files changed, +86,592 / -21,784 | `git diff --shortstat 184a9c6..18debaf` |

### File Change Breakdown (`184a9c6..18debaf`)

- **Added (`A`)**: 459 files
- **Modified (`M`)**: 6 files
- **Deleted (`D`)**: 121 files (the entire original `backend/`, `frontend/`, `marketing-site/` structure was replaced by `apps/backend/`, `apps/frontend/`, `apps/marketing/`)

---

## 2. High-Level Summary of Upstream Transformation

Between `184a9c6` and `18debaf`, the repository underwent a **complete ground-up platform rewrite** from a prototype (`backend/`, `frontend/`, `marketing-site/`) into a full-stack modular monolith (`apps/backend/`, `apps/frontend/`, `apps/marketing/`):

1. **Monorepo Restructuring**: Legacy `backend/`, `frontend/`, and `marketing-site/` directories were removed and replaced with `apps/backend/`, `apps/frontend/`, `apps/marketing/`, `infrastructure/`, `scripts/`, and `docs/`.
2. **Backend Evolution**: Replaced the prototype FastAPI + in-memory `PostgresBusinessProfileRepository` + `MemorySaver` with a **Modular Monolith** using SQLAlchemy 2.0 (async), Alembic (9 migrations), PostgreSQL + `pgvector` + Row-Level Security (RLS), Redis, S3/MinIO, JWT + Argon2 + RBAC, LangGraph `AsyncPostgresSaver`, Mem0 memory, NeMo Guardrails, and Langfuse v5+.
3. **Frontend Evolution**: Replaced the vanilla JS + Vite + `@a2ui/web_core` prototype with a **Next.js 15 + React 19 + TypeScript + Tailwind CSS + TanStack Query** application (`apps/frontend/`), featuring full auth flows, organization/workspace management, and dedicated domain pages.
4. **Marketing Site Evolution**: Replaced the vanilla JS `marketing-site/` with a **Next.js 15 + React 19 + TypeScript** marketing site (`apps/marketing/`) with SEO, legal/trust pages, lead capture API routes, and QA tests.
5. **CI/CD & Infrastructure**: Upgraded `.github/workflows/ci.yml` from a 2-job check to an **8-stage pipeline** (lint, mypy strict, unit tests, integration/RLS tests, security/adversarial tests, 56-scenario Langfuse evals, Docker/Trivy scans, staging deploy).

---

## 3. Overlap with `dev` Branch

The `dev` branch (`2d59cb0`) only added 11 markdown files under `audit-reports/`. None of those files exist in `origin/main` (`18debaf`). There is **zero file-level overlap** between `dev` and `origin/main`.
