import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";

const frontendRoot = path.resolve(import.meta.dirname, "..");

const REQUIRED_APP_ROUTES = [
  "app/page.tsx",
  "app/features/page.tsx",
  "app/how-it-works/page.tsx",
  "app/pricing/page.tsx",
  "app/contact/page.tsx",
  "app/login/page.tsx",
  "app/register/page.tsx",
  "app/forgot-password/page.tsx",
  "app/reset-password/page.tsx",
  "app/verify-email/page.tsx",
  "app/dashboard/page.tsx",
  "app/workspaces/page.tsx",
  "app/workspaces/new/page.tsx",
  "app/workspaces/[id]/profile/page.tsx",
  "app/licensing/page.tsx",
  "app/regulatory/page.tsx",
  "app/registration/page.tsx",
  "app/banking/page.tsx",
  "app/compliance/page.tsx",
  "app/artifacts/page.tsx",
  "app/executions/page.tsx",
  "app/agent-workspace/page.tsx",
  "app/organization/page.tsx",
  "app/profile/page.tsx",
  "app/onboarding/page.tsx",
];

test("all required Phase 13 public and authenticated App Router routes exist", () => {
  for (const relPath of REQUIRED_APP_ROUTES) {
    const absPath = path.join(frontendRoot, relPath);
    assert.equal(fs.existsSync(absPath), true, `Missing route file: ${relPath}`);
  }
});

test("AI Agent Workspace displays 5 specialists, 5 execution states, HITL gates, and never exposes private chain-of-thought", () => {
  const src = fs.readFileSync(path.join(frontendRoot, "app/agent-workspace/page.tsx"), "utf8");
  for (const specialist of [
    "Licensing Strategist",
    "Regulatory Researcher",
    "Form Automation Agent",
    "Banking Readiness Agent",
    "Compliance Auditor",
  ]) {
    assert.equal(src.includes(specialist), true, `Missing specialist: ${specialist}`);
  }
  for (const statusLabel of ["Pending", "Running", "Completed", "Failed", "Waiting for approval"]) {
    assert.equal(src.includes(statusLabel), true, `Missing status state: ${statusLabel}`);
  }
  assert.equal(src.includes("Approve Checkpoint"), true);
  assert.equal(src.includes("Request Changes"), true);
  assert.equal(src.includes("Reject"), true);
  assert.equal(src.includes("chain_of_thought"), false);
  assert.equal(src.includes("system_prompt"), false);
});

test("Governance & compliance safeguards exist in Registration, Banking, and API Client", () => {
  const bankingSrc = fs.readFileSync(path.join(frontendRoot, "app/banking/page.tsx"), "utf8");
  assert.equal(bankingSrc.includes("score_methodology_disclaimer"), true);
  assert.equal(bankingSrc.includes("Transactions Blocked"), true);

  const regSrc = fs.readFileSync(path.join(frontendRoot, "app/registration/page.tsx"), "utf8");
  assert.equal(regSrc.includes("Automated Payment Blocked"), true);
  assert.equal(regSrc.includes("Download DOCX"), true);
  assert.equal(regSrc.includes("Download PDF"), true);
  assert.equal(regSrc.includes("Download Markdown"), true);

  const clientSrc = fs.readFileSync(path.join(frontendRoot, "services/bizClient.ts"), "utf8");
  for (const apiPrefix of [
    "/api/v1/licensing/",
    "/api/v1/regulatory/",
    "/api/v1/registration/",
    "/api/v1/banking/",
    "/api/v1/compliance/",
    "/api/v1/workflows/jobs",
  ]) {
    assert.equal(clientSrc.includes(apiPrefix), true, `Missing backend wiring for ${apiPrefix}`);
  }
});

test("apps/frontend/next.config.ts configures CSP and security headers", () => {
  const cfgSrc = fs.readFileSync(path.join(frontendRoot, "next.config.ts"), "utf8");
  for (const expectedHeader of [
    "poweredByHeader: false",
    "Content-Security-Policy",
    "X-Frame-Options",
    "X-Content-Type-Options",
    "Referrer-Policy",
    "Permissions-Policy",
    "Strict-Transport-Security",
    "frame-ancestors 'none'",
    "object-src 'none'",
  ]) {
    assert.equal(cfgSrc.includes(expectedHeader), true, `Missing security header setting: ${expectedHeader}`);
  }
});

test("Docker build gives the frontend the backend address, so the CSP allows API calls", () => {
  const repoRoot = path.join(frontendRoot, "..", "..");
  const dockerfile = fs.readFileSync(path.join(repoRoot, "infrastructure/docker/frontend.Dockerfile"), "utf8");
  const compose = fs.readFileSync(path.join(repoRoot, "docker-compose.yml"), "utf8");
  const argAt = dockerfile.indexOf("ARG NEXT_PUBLIC_API_BASE_URL");
  const envAt = dockerfile.indexOf("ENV NEXT_PUBLIC_API_BASE_URL");
  const buildAt = dockerfile.indexOf("RUN npm run build");
  assert.equal(argAt > -1 && envAt > argAt && buildAt > envAt, true, "ARG and ENV for NEXT_PUBLIC_API_BASE_URL must come before npm run build");
  assert.equal(/args:\s*\n\s*NEXT_PUBLIC_API_BASE_URL:/.test(compose), true, "docker-compose.yml must pass NEXT_PUBLIC_API_BASE_URL as a frontend build arg");
});
