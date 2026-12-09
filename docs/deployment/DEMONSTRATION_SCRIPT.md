# Dubai BizNavigator — Competition Demonstration Script

- **Target Scenario:** *NordicCloud MENA Technologies* — An international B2B cloud software startup expanding its regional headquarters to Dubai.
- **Labeling Disclosure:** All seeded startup metrics, regulatory snapshot overrides, banking sandbox references (`Wio Business`, `Mashreq NeoBiz`, `Emirates NBD`, `FAB`), and authority preparation exports are **clearly labeled sample demonstration data / sandbox adapters**. No unauthorized government portal submissions or financial transfers are performed.

---

## 1. Pre-Demo Environment Setup

1. Ensure PostgreSQL 17 (`dubai_biznavigator` migrated to `ef9424246c0e`) is running.
2. Seed the competition demo workspace cleanly:
   ```bash
   uv run --directory apps/backend python -m scripts.seed_competition_demo
   ```
   Copy the output `demo_credentials` (`email`, `password`) and `workspace_id`.
3. Launch the API and Frontend:
   - Backend API: `http://127.0.0.1:8000` (Swagger UI: `http://127.0.0.1:8000/docs`)
   - Frontend App: `http://localhost:3000`

---

## 2. Live 8-Minute Walkthrough Sequence

| Time | Page / Action | Narrative & Key Governance Proof Points |
|---|---|---|
| **0:00 – 0:45** | `/` & `/features` -> `/login` | Show enterprise SaaS UI, official authority coverage notice, and log in with demo credentials (or register live). |
| **0:45 – 1:45** | `/dashboard` & `/workspaces/[id]/profile` | Open *NordicCloud Regional HQ Dubai*, walk through the **9-Step Onboarding Wizard** showing save-and-resume progress, equity cap-table sum (`60% / 40%`), visa quota (`4`), and coworking preference. |
| **1:45 – 3:00** | `/licensing` | Show the **11-criterion explainable comparison matrix** contrasting **Dubai Internet City (DIC)** vs **DMCC**, **IFZA**, and **Dubai Mainland DET**. Highlight transparent fee attribution (official vs third-party vs estimate) and click **Approve Recommended (HITL Gate 1)**. |
| **3:00 – 4:45** | `/agent-workspace` | Run **Run Multi-Agent Setup** (or Sample Demo). Point out the live **Orchestrator -> 5 Subagents Hierarchy** (`Pending` -> `Running` -> `Waiting for approval`), sanitized SSE timeline (**zero exposed private chain-of-thought**), verified citations, and inline **HITL Approval Card**. |
| **4:45 – 6:00** | `/registration` | Show document upload & zero-inference KYC check (`missing_fields` flagged explicitly rather than guessed), inspect **Gate 2 Review**, and click **Download DOCX / PDF / Markdown** registration dossier while showing the locked **Automated Payment Blocked** badge. |
| **6:00 – 7:00** | `/banking` & `/compliance` | Override `Month 1 Revenue` (updating source tag to `user_provided`), point out the **non-probability score disclaimer**, download the **17-section PDF Business Plan**, then run the **6-Domain UAE Tax Assessment** (Corporate Tax `QFZP` verification + `AED 375,000` VAT check + calendar deadlines). |
| **7:00 – 8:00** | `/regulatory` & `/executions` | Show official UAE portal alerts (preserving already-approved payloads) and inspect tenant audit logs + persisted LangGraph workflow trace IDs. |
