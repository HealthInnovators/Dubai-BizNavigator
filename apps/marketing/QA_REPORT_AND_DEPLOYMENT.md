# Dubai BizNavigator Marketing Website (`apps/marketing`) — End-to-End QA Report & Production Deployment Guide

## 1. Executive QA Summary

Comprehensive QA audit completed across `apps/marketing` covering functional interactions, multi-viewport responsiveness, PRD alignment, SEO/structured data, security & privacy controls, accessibility checks, and production build checks.

- **Status:** Ready for production staging/rollout **conditional on** completing legal counsel review placeholders on `/privacy`, `/terms`, `/disclaimer`, `/cookies` and configuring production environment variables (`NEXT_PUBLIC_SITE_URL`, `NEXT_PUBLIC_APP_URL`, `MARKETING_LEAD_WEBHOOK_URL` / secret).
- **Verified Stack:** Next.js `15.5.29` (App Router), React `19.x`, TypeScript `5.7.x`, Tailwind CSS `3.4.x`, React Hook Form + Zod, `30` compiled static/SSG/API routes (`First Load JS` shared baseline `103 kB`, max route JS `151 kB`).

### Scope Audited

- **Functional & API Flows:** All `20` page routes, navigation header & mobile menu (`Escape` dismissal), cookie consent banner & `/cookies` controls, FAQ accordion, interactive AI Agents tabs, 8-step How It Works timeline, Resources filter tabs + Markdown articles, Lead Qualification form (`POST /api/leads`), Contact Enquiry Hub (`POST /api/contact`), Legal document sidebar navigation, `/start` workspace registration & sign-in handoff (`NEXT_PUBLIC_APP_URL/register`, `/login`).
- **Responsive Breakpoints (Headless Microsoft Edge `158.0.4370.61` via Playwright):**
  - Desktop (`1440×900`)
  - Laptop (`1280×800`)
  - Tablet (`768×1024`)
  - Mobile (`390×844`)
  - Small Mobile (`320×568`)
- **Content & Accuracy Audit:** Cross-checked claims against the verified platform capabilities (`README.md`, `apps/backend`, `apps/frontend`). Zero fabricated testimonials, zero fabricated statistics/awards, zero fake government affiliations, zero unverified security certifications (`SOC 2` / `ISO 27001`), and zero forbidden internal stack jargon (`LangGraph`, `Mem0`, `Langfuse`, `NeMo`, `pgvector`, `Pydantic`) leaked onto general consumer copy (except secondary customer-safe overview card inside `TechnicalCredibilitySection` on `/ai-agents`).
- **SEO Audit:** Verified `<title>`, `<meta name="description">`, single `<h1>` per page, valid heading nesting, explicit `rel="canonical"` links, Open Graph + Twitter metadata + `/opengraph-image`, valid `Schema.org` JSON-LD (`Organization`, `WebSite`, `SoftwareApplication`, `CollectionPage`, `FAQPage`, `Article`, `BreadcrumbList`), dynamic `sitemap.xml` (`6` article URLs + `14` static routes), and `robots.txt`.
- **Security & Privacy Audit:** Verified CSP (`Content-Security-Policy` without `'unsafe-eval'` in production), `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`, `Permissions-Policy`, `Strict-Transport-Security`, `Cache-Control: no-store` on `/api/*`, same-origin CSRF guard (`403`), JSON content-type enforcement (`415`), Zod payload validation (`400`), honeypot filtering (`200 filtered`), per-IP rate limiting (`429`), consent-gated PII-free telemetry (`BLOCKED_PII_KEYS`), and zero server secrets prefixed with `NEXT_PUBLIC_`.

---

## 2. Identified Defects (QA Audit Findings)

1. **Missing Favicon / App Icon (`404` in Browser Console):** Navigating to routes triggered browser requests for `/favicon.ico` returning HTTP `404`.
2. **Skipped Heading Levels on `/about` & `/contact` (`WCAG 2.2 AA` Hierarchy):** `PageHero` rendered `<h1>`, immediately followed by `<CardTitle>` (`<h3>`) without an intervening `<h2>`.
3. **Small-Mobile (`320×568`) Horizontal Overflow on `/start`:** Long button label (`"Submit Qualification Request"`) paired with `whitespace-nowrap` in `button.tsx` and missing `min-w-0` on CSS Grid columns inside `src/app/start/page.tsx` pushed `scrollWidth` to `339px` (`> 320px`).
4. **Mobile Footer Touch-Target Spacing & Narrow Cookie Banner Layout:** Footer links rendered as unpadded `18px` inline `<a>` tags, and `CookieConsentBanner` anchored `right-4` without `left-4` on ultra-narrow viewports.

---

## 3. Fixes Implemented

- Created [src/app/icon.tsx](file:///d:/Kalyan/DBN/apps/marketing/src/app/icon.tsx) (`32×32` PNG generated via `next/og`) to eliminate missing-favicon `404` console errors across every route.
- Added visible `<SectionHeader>` `<h2>` headings above cards in [src/app/about/page.tsx](file:///d:/Kalyan/DBN/apps/marketing/src/app/about/page.tsx) and [src/app/contact/page.tsx](file:///d:/Kalyan/DBN/apps/marketing/src/app/contact/page.tsx), and updated column headings to `<h2>` in [src/components/layout/site-footer.tsx](file:///d:/Kalyan/DBN/apps/marketing/src/components/layout/site-footer.tsx).
- Replaced `whitespace-nowrap` with `whitespace-normal sm:whitespace-nowrap text-center` in [src/components/ui/button.tsx](file:///d:/Kalyan/DBN/apps/marketing/src/components/ui/button.tsx) and added `min-w-0` on grid containers in [src/app/start/page.tsx](file:///d:/Kalyan/DBN/apps/marketing/src/app/start/page.tsx), resolving all horizontal overflow at `320px`.
- Added vertical padding (`py-1` / `py-1.5`) on footer links in [src/components/layout/site-footer.tsx](file:///d:/Kalyan/DBN/apps/marketing/src/components/layout/site-footer.tsx) and responsive `left-4 right-4 sm:left-auto` positioning on [src/components/marketing/cookie-consent-banner.tsx](file:///d:/Kalyan/DBN/apps/marketing/src/components/marketing/cookie-consent-banner.tsx).
- Expanded automated tests across [tests/marketing.test.mjs](file:///d:/Kalyan/DBN/apps/marketing/tests/marketing.test.mjs) (`13` structural/compliance/SEO/integration tests) and added [tests/runtime-unit.test.mjs](file:///d:/Kalyan/DBN/apps/marketing/tests/runtime-unit.test.mjs) (runtime schema, rate-limiter, IP extraction, and Markdown CMS unit tests).

---

## 4. Remaining Limitations

1. **Upstream Dependency Advisories (`npm audit --omit=dev`):** Reported `3` advisories (`1` moderate, `2` high) tied to Next.js `15.5.x` transitive `postcss <=8.5.22` (resolved in Next.js `16.x` breaking upgrade) and `zod ^3.24.2` (`<4.6.6`, breaking upgrade to Zod `4.x`). Both remain pinned cleanly until a dedicated major-version upgrade window.
2. **Webhook Adapters Pending Production Endpoints:** `MARKETING_LEAD_WEBHOOK_URL`, `MARKETING_CRM_WEBHOOK_URL`, `MARKETING_EMAIL_WEBHOOK_URL`, and `NEXT_PUBLIC_ANALYTICS_ENDPOINT` use explicit adapter ports awaiting production target URLs/credentials. Without `MARKETING_LEAD_WEBHOOK_URL`, production lead submissions intentionally return HTTP `502` rather than discarding data silently (unless running against `localhost` or with `MARKETING_ALLOW_LOCAL_FILE_STORE=true`).
3. **Single-Instance In-Memory Rate Limiter:** `src/lib/leads/rate-limit.ts` uses per-process memory (`Map`) to stay zero-dependency; horizontal multi-replica or serverless edge deployments should back rate limiting with shared Redis/WAF rules if high volume is expected.
4. **Legal Documents Pending Qualified Counsel Sign-Off:** `/privacy`, `/terms`, `/disclaimer`, and `/cookies` are clearly marked `Draft — Pending Legal Counsel Review` with `[Counsel Review Placeholder]` notices until entity registration, UAE/DIFC jurisdiction, retention windows, and sub-processor schedules are finalized by counsel.

---

## 5. Production Deployment Checklist

- [ ] Replace `[Counsel Review Placeholder]` blocks on `/privacy`, `/terms`, `/disclaimer`, `/cookies` with counsel-approved legal entity name, registered office address, retention periods, and sub-processor disclosures.
- [ ] Set `NEXT_PUBLIC_SITE_URL` to your canonical public domain (e.g. `https://bnav.site`) and `NEXT_PUBLIC_APP_URL` to your hosted workspace web application (e.g. `https://app.bnav.site`).
- [ ] Provision server-side `MARKETING_LEAD_WEBHOOK_URL` and `MARKETING_LEAD_WEBHOOK_SECRET` so `POST /api/leads` and `POST /api/contact` deliver live leads securely in production.
- [ ] (Optional) Configure `MARKETING_CRM_WEBHOOK_URL` / `MARKETING_CRM_API_KEY` and `MARKETING_EMAIL_WEBHOOK_URL` / `MARKETING_EMAIL_WEBHOOK_SECRET`.
- [ ] (Optional) Configure `NEXT_PUBLIC_ANALYTICS_ENDPOINT` if forwarding opted-in PII-free conversion telemetry to an external collector; ensure target origin starts with `https://` so CSP `connect-src` includes it automatically at build time.
- [ ] Confirm TLS (`HTTPS`) termination is enabled in front of Node (`Strict-Transport-Security` header is emitted).
- [ ] Verify `/sitemap.xml`, `/robots.txt`, `/opengraph-image`, `/icon`, and `/api/health` return `200 OK` on staging after deploy.

---

## 6. Environment Variable Documentation

| Variable                           | Scope                    | Required       | Description                                                                                                                                                                            |
| :--------------------------------- | :----------------------- | :------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `NEXT_PUBLIC_SITE_URL`             | Public / Build & Runtime | **Yes (Prod)** | Canonical base URL used for `metadataBase`, `rel="canonical"`, Open Graph images, `robots.txt`, and `sitemap.xml` (default: `http://localhost:3001`).                                  |
| `NEXT_PUBLIC_APP_URL`              | Public                   | **Yes (Prod)** | Base URL of the core authenticated workspace web app (`apps/frontend`) for `Sign In` (`/login`) and `Create Workspace Account` (`/register`) links (default: `http://localhost:3000`). |
| `NEXT_PUBLIC_ANALYTICS_ENDPOINT`   | Public                   | Optional       | HTTPS endpoint receiving opted-in, PII-free telemetry via `sendBeacon` / `fetch` (`keepalive`). Leave empty to keep telemetry browser-local (`dataLayer` / custom events).             |
| `NEXT_PUBLIC_DEBUG_ANALYTICS`      | Public                   | Optional       | Set `"true"` only in local development to log sanitized conversion events to the browser console (`false` in production).                                                              |
| `MARKETING_LEAD_WEBHOOK_URL`       | **Server-Only**          | **Yes (Prod)** | Upstream HTTPS endpoint receiving validated payloads from `POST /api/leads` and `POST /api/contact`.                                                                                   |
| `MARKETING_LEAD_WEBHOOK_SECRET`    | **Server-Only**          | Recommended    | Bearer token sent in `Authorization: Bearer ...` header to `MARKETING_LEAD_WEBHOOK_URL`. Never prefix with `NEXT_PUBLIC_`.                                                             |
| `MARKETING_CRM_WEBHOOK_URL`        | **Server-Only**          | Optional       | Secondary webhook URL for syncing non-PII triage metadata (`CrmSyncPort`).                                                                                                             |
| `MARKETING_CRM_API_KEY`            | **Server-Only**          | Optional       | Bearer token for `MARKETING_CRM_WEBHOOK_URL`.                                                                                                                                          |
| `MARKETING_EMAIL_WEBHOOK_URL`      | **Server-Only**          | Optional       | Secondary webhook URL for team submission alert notifications (`EmailNotificationPort`).                                                                                               |
| `MARKETING_EMAIL_WEBHOOK_SECRET`   | **Server-Only**          | Optional       | Bearer token for `MARKETING_EMAIL_WEBHOOK_URL`.                                                                                                                                        |
| `MARKETING_ALLOW_LOCAL_FILE_STORE` | **Server-Only**          | Dev/Test only  | Set `"true"` only if intentionally writing submissions to disk on local staging without a webhook (leave unset in production).                                                         |
| `MARKETING_LEAD_STORE_PATH`        | **Server-Only**          | Dev/Test only  | Override path for local NDJSON submission file storage (default `.data/leads.ndjson`).                                                                                                 |
| `NEXT_OUTPUT_STANDALONE`           | Build-time               | Docker/Node    | Set `"true"` before `npm run build` to emit a self-contained `.next/standalone` bundle.                                                                                                |

---

## 7. Deployment Instructions

### Option A: Managed Next.js Hosting (e.g. Vercel / Cloud App Platform)

1. Point root directory to `apps/marketing`.
2. Configure environment variables (`NEXT_PUBLIC_SITE_URL`, `NEXT_PUBLIC_APP_URL`, `MARKETING_LEAD_WEBHOOK_URL`, `MARKETING_LEAD_WEBHOOK_SECRET`, optional CRM/Email/Analytics vars).
3. Run verification & build commands:
   ```bash
   npm ci
   npm run format:check
   npm run typecheck
   npm run lint
   npm test
   npm run build
   ```
4. Serve using `npm run start` (`next start --port 3001` or `$PORT`).

### Option B: Containerized / Self-Hosted Node 22+ Standalone

1. Set build-time env and compile:
   ```bash
   cd apps/marketing
   npm ci
   NEXT_OUTPUT_STANDALONE=true NEXT_PUBLIC_SITE_URL=https://bnav.site NEXT_PUBLIC_APP_URL=https://app.bnav.site npm run build
   ```
2. Copy `.next/standalone`, `.next/static`, and `content/` into the runtime image, supply server-only runtime env vars (`MARKETING_LEAD_WEBHOOK_URL`, etc.), and run:
   ```bash
   HOSTNAME=0.0.0.0 PORT=3001 node apps/marketing/server.js
   ```
3. Configure your reverse proxy (Nginx / ALB / Cloudflare) to terminate TLS, enforce upstream WAF rate limits, and health-check `GET /api/health`.
