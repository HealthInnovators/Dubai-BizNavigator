# Dubai BizNavigator — Marketing Website (`apps/marketing`)

Consumer-facing Next.js (App Router) marketing website for **Dubai BizNavigator**, built with TypeScript, Tailwind CSS, reusable UI primitives, Lucide icons, and React Hook Form + Zod.

## Pages & Routes

- `/` — Modular 10-section homepage (Hero, Problem, Solution, How It Works, AI Agents, Platform Capabilities, Product Experience, Trust & Security, FAQs, Final CTA)
- `/platform` — Seven PRD-backed capabilities and interactive 7-tab workspace preview
- `/how-it-works` — Interactive 8-step timeline, Step 3 Mainland vs. Free Zone example, and Step 8 Business Establishment Dashboard
- `/ai-agents` — Interactive orchestrator + 5 specialist agent architecture, founder journey flow, Human-in-the-Loop governance, and optional technical overview
- `/business-setup` — Educational guide to Mainland vs. Free Zone setup, activities, licensing, ownership, documentation, banking readiness, and compliance
- `/about` — Mission, vision, product philosophy, and why Dubai BizNavigator exists
- `/resources` & `/resources/[slug]` — Setup guides, insights, regulatory explainers, official portal directory, and FAQs
- `/security` — Defense-in-depth safeguards, identifier protection, and UAE data-residency architecture
- `/start` — Primary conversion hub linking directly to the core application registration/onboarding (`NEXT_PUBLIC_APP_URL/register`) alongside the validated Lead Qualification Form
- `/contact` — Dedicated contact portal for General, Partnership, and Professional Service enquiries (`hi@bnav.site`)
- `/privacy`, `/terms`, `/disclaimer`, `/cookies` — Legal & regulatory disclosures with counsel-review placeholders

## Lead Capture, Contact Endpoints & Backend Integration

Because `apps/backend` exposes authenticated tenant/workspace APIs (`/api/v1/auth/register`, `/workspaces`, etc.) rather than a public CRM lead endpoint, `apps/marketing` separates self-serve onboarding from lead/contact capture:

- **Self-Serve Onboarding (`/start` -> `NEXT_PUBLIC_APP_URL/register`):** Links founders directly into the existing Next.js + FastAPI registration & onboarding workflow.
- **Lead Qualification (`POST /api/leads`) & Contact Enquiries (`POST /api/contact`):**
  - **Server-Side Validation:** Strict Zod validation (`LeadQualificationSchema` and `ContactEnquirySchema`) requiring explicit Privacy Policy & Disclaimer consent.
  - **Spam & Abuse Controls:** Sliding-window per-IP rate limiting (`HTTP 429` + `Retry-After`) and honeypot filtering (`website`).
  - **Integration Contract (`src/lib/leads/lead-gateway.ts` — `LeadDeliveryPort`):**
    - When `MARKETING_LEAD_WEBHOOK_URL` is configured (with optional server-only `MARKETING_LEAD_WEBHOOK_SECRET`), `WebhookLeadGateway` forwards structured JSON submissions upstream.
    - When running locally/in development without a webhook, `DevFileLeadGateway` persists submissions cleanly to `.data/leads.ndjson` (never silently discarding leads).
    - In non-local production environments without `MARKETING_LEAD_WEBHOOK_URL`, submissions fail transparently with HTTP `502` rather than dropping data silently.

## Extensible Resource Content Management (`content/resources`)

Because no external CMS was provisioned in the repository, articles live as validated Markdown files with YAML frontmatter inside `content/resources/*.md` and are loaded at build/request time by `src/lib/content/articles.ts` (`ResourceArticleSchema`):

- Adding or updating an article requires only editing a `.md` file in `content/resources/` (no React page changes needed).
- Every article enforces `slug`, `order`, `title`, `category`, `summary`, SEO `description`, `keywords`, `publishedAt`, `lastReviewedAt`, `readingTime`, `officialLinks`, and structured `## Section` Markdown content.
- `src/app/sitemap.ts`, `src/app/resources/page.tsx`, and `src/app/resources/[slug]/page.tsx` dynamically read from this content directory.
- **Recommended Lightweight CMS Upgrade:** If non-technical editors later need a visual browser UI without changing this Next.js architecture, connect **Keystatic** (Git-backed Markdown/YAML CMS with zero hosted database dependency) directly to `content/resources/`.

## Security, Performance & Integration Inventory

- **Security Headers & CSP (`next.config.ts`):** Sends `Content-Security-Policy` (without `unsafe-eval` in production), `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`, `Strict-Transport-Security`, and `Cache-Control: no-store` on `/api/*`.
- **Stateless CSRF & Request Hygiene (`src/lib/security/origin-check.ts`):** Rejects cross-origin JSON POSTs (`403`) and non-JSON payloads (`415`) on public endpoints alongside per-IP rate limiting (`429`) and honeypot filtering.
- **Adapter Ports:** Optional CRM forwarding (`src/lib/integrations/crm-adapter.ts`) and team email alert forwarding (`src/lib/integrations/email-adapter.ts`) activate via server-only env vars without blocking primary submissions.
- **Full Integration Status:** See [INTEGRATION_INVENTORY.md](./INTEGRATION_INVENTORY.md) for which integrations are live, mocked locally, pending configuration, or intentionally not implemented.
- **QA Report & Production Checklist:** See [QA_REPORT_AND_DEPLOYMENT.md](./QA_REPORT_AND_DEPLOYMENT.md) for functional/responsive audit findings, fixes applied, remaining limitations, env reference, and deployment runbooks.

## Privacy-Safe Conversion Tracking

`src/lib/analytics.ts`, `<RoutePageViewTracker />`, and `<ArticleEngagementTracker />` record PII-free `dbn:conversion` / `dataLayer` events (`page_view`, `homepage_cta_click`, `how_it_works_cta_click`, `agent_page_interaction`, `resource_article_engagement`, `lead_form_start`, `lead_form_complete`, `contact_form_start`, `contact_form_submit`) **only after explicit consent opt-in** (`src/lib/consent.ts`), stripping all names, emails, phone numbers, nationalities, and free-text notes prior to dispatch.

## Local Development & Verification

```bash
cd apps/marketing
npm install
cp .env.example .env.local
npm run dev
```

Run checks:

```bash
npm run format:check
npm run typecheck
npm run lint
npm test
npm run build
```

## Production Deployment

Deploy `apps/marketing` with `NEXT_PUBLIC_SITE_URL` (`https://bnav.site`), `NEXT_PUBLIC_APP_URL` (`https://app.bnav.site`), and server-only `MARKETING_LEAD_WEBHOOK_URL` / `MARKETING_LEAD_WEBHOOK_SECRET`. Set `NEXT_OUTPUT_STANDALONE=true` during build for containerized standalone deployments.
