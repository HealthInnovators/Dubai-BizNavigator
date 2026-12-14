# CI/CD Safety Report

## 1. Workflow Triggers & Push Impact for `dev`

| Workflow File | Triggers | Will Pushing `dev` Trigger It? |
|---|---|---|
| `.github/workflows/ci.yml` | `push: branches: [main, master]`, `pull_request: branches: [main, master]` | ❌ **No** (unless a PR targeting `main` or `master` is opened) |
| `.github/workflows/deploy-production.yml` | `workflow_dispatch` (manual trigger only) | ❌ **No** |

## 2. Risk Assessment

- **Pushing `dev` directly**: Safe. Neither `ci.yml` nor `deploy-production.yml` triggers on a push to `dev`.
- **Opening a PR from `dev` → `main`**: Will trigger `ci.yml` Stages 1–7 (lint, mypy, unit tests, PostgreSQL RLS integration tests, security/adversarial tests, 56-case `--dry-run` evals, Docker builds + Trivy scan). Stage 8 (`deploy-to-staging`) only runs on `push` to `main`.
- **External Integrations / Paid APIs**: `ci.yml` runs `evals/run_langfuse_evals.py --dry-run` with `ENVIRONMENT: testing`, avoiding live paid LLM calls.
- **Container Publication**: `ci.yml` sets `push: false` / `load: true` on Docker builds; no images are pushed to a registry.
