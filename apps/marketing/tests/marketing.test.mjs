import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";

const marketingRoot = path.resolve(import.meta.dirname, "..");

const REQUIRED_FILES = [
  "src/app/layout.tsx",
  "src/app/page.tsx",
  "src/app/platform/page.tsx",
  "src/app/how-it-works/page.tsx",
  "src/app/ai-agents/page.tsx",
  "src/app/business-setup/page.tsx",
  "src/app/security/page.tsx",
  "src/app/about/page.tsx",
  "src/app/resources/page.tsx",
  "src/app/resources/[slug]/page.tsx",
  "src/app/start/page.tsx",
  "src/app/contact/page.tsx",
  "src/app/privacy/page.tsx",
  "src/app/terms/page.tsx",
  "src/app/disclaimer/page.tsx",
  "src/app/cookies/page.tsx",
  "src/app/not-found.tsx",
  "src/app/error.tsx",
  "src/app/opengraph-image.tsx",
  "src/app/robots.ts",
  "src/app/sitemap.ts",
  "src/components/seo/json-ld.tsx",
  "src/lib/seo.ts",
  "src/lib/content/articles.ts",
  "src/app/api/contact/route.ts",
  "src/app/api/leads/route.ts",
  "src/app/api/health/route.ts",
  "src/components/layout/site-header.tsx",
  "src/components/layout/site-footer.tsx",
  "src/components/templates/page-hero.tsx",
  "src/components/templates/related-routes-section.tsx",
  "src/components/templates/legal-document-layout.tsx",
  "src/components/analytics/article-engagement-tracker.tsx",
  "src/components/analytics/route-page-view-tracker.tsx",
  "src/components/marketing/agent-coordination-preview.tsx",
  "src/components/marketing/contact-enquiry-hub.tsx",
  "src/components/marketing/cookie-consent-banner.tsx",
  "src/components/marketing/cookie-preferences.tsx",
  "src/components/marketing/eight-step-timeline.tsx",
  "src/components/marketing/faq-accordion.tsx",
  "src/components/marketing/idea-to-setup-flow.tsx",
  "src/components/marketing/interactive-agent-architecture.tsx",
  "src/components/marketing/journey-dashboard-preview.tsx",
  "src/components/marketing/journey-planner.tsx",
  "src/components/marketing/lead-qualification-form.tsx",
  "src/components/marketing/pathway-explorer.tsx",
  "src/components/marketing/product-mockup-suite.tsx",
  "src/components/marketing/resources-hub.tsx",
  "src/components/marketing/technical-credibility-section.tsx",
  "src/components/ui/tracked-link.tsx",
  "src/lib/analytics.ts",
  "src/lib/consent.ts",
  "src/lib/integrations/crm-adapter.ts",
  "src/lib/integrations/email-adapter.ts",
  "src/lib/security/origin-check.ts",
  "INTEGRATION_INVENTORY.md",
  "src/lib/leads/handle-submission.ts",
  "src/lib/leads/lead-gateway.ts",
  "src/lib/leads/rate-limit.ts",
  "src/components/marketing/technical-credibility-section.tsx",
  "src/components/sections/hero-section.tsx",
  "src/components/sections/problem-section.tsx",
  "src/components/sections/solution-section.tsx",
  "src/components/sections/how-it-works-section.tsx",
  "src/components/sections/agents-section.tsx",
  "src/components/sections/capabilities-section.tsx",
  "src/components/sections/product-experience-section.tsx",
  "src/components/sections/trust-security-section.tsx",
  "src/components/sections/faq-section.tsx",
  "src/components/sections/final-cta-section.tsx",
  "src/components/ui/reveal.tsx",
  "src/data/platform.ts",
  "src/styles/tokens.css",
  "src/lib/lead-schema.ts",
  "README.md",
];

function readAllSrcFiles(dir) {
  const entries = fs.readdirSync(dir, { withFileTypes: true });
  const files = [];
  for (const entry of entries) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      files.push(...readAllSrcFiles(full));
    } else if (entry.name.endsWith(".ts") || entry.name.endsWith(".tsx")) {
      files.push({ path: full, content: fs.readFileSync(full, "utf8") });
    }
  }
  return files;
}

test("all IA pages, reusable templates, API handlers, and SEO routes exist", () => {
  for (const rel of REQUIRED_FILES) {
    assert.equal(
      fs.existsSync(path.join(marketingRoot, rel)),
      true,
      `Missing required file: ${rel}`
    );
  }
});

test("header navigation matches Prompt 03 IA specification", () => {
  const header = fs.readFileSync(
    path.join(marketingRoot, "src/components/layout/site-header.tsx"),
    "utf8"
  );

  for (const item of [
    "Platform",
    "How It Works",
    "AI Agents",
    "Resources",
    "About",
    "Sign In",
    "Start Your Business Journey",
  ]) {
    assert.equal(header.includes(item), true, `Header missing required nav item: ${item}`);
  }
});

test("footer and legal pages uphold non-affiliation, no-guarantee, cookies, and counsel-review notices", () => {
  const footer = fs.readFileSync(
    path.join(marketingRoot, "src/components/layout/site-footer.tsx"),
    "utf8"
  );
  const disclaimer = fs.readFileSync(
    path.join(marketingRoot, "src/app/disclaimer/page.tsx"),
    "utf8"
  );
  const cookies = fs.readFileSync(path.join(marketingRoot, "src/app/cookies/page.tsx"), "utf8");
  const config = fs.readFileSync(path.join(marketingRoot, "src/lib/config.ts"), "utf8");

  const normalizedFooter = footer.replace(/\s+/g, " ");
  assert.equal(normalizedFooter.includes("not a government authority"), true);
  assert.equal(footer.includes("SITE_CONFIG.contactEmail"), true);
  assert.equal(config.includes("hi@bnav.site"), true);
  assert.equal(footer.includes("/privacy"), true);
  assert.equal(footer.includes("/terms"), true);
  assert.equal(footer.includes("/disclaimer"), true);
  assert.equal(footer.includes("/cookies"), true);
  assert.equal(disclaimer.includes("No Government Affiliation"), true);
  assert.equal(disclaimer.includes("No Guarantee"), true);
  assert.equal(cookies.includes("Counsel Review Placeholder"), true);
});

test("consumer pages avoid fabricated guarantees, certifications, awards, or internal framework jargon", () => {
  const srcFiles = readAllSrcFiles(path.join(marketingRoot, "src"));
  const globalForbidden = [
    /guaranteed approval/i,
    /100% approval/i,
    /award[- ]winning/i,
    /SOC\s*2/i,
    /ISO\s*27001/i,
    /HIPAA/i,
    /revolutionary/i,
    /game[- ]changing/i,
    /future of everything/i,
    /chain_of_thought/i,
    /OPENAI_API_KEY/,
    /ANTHROPIC_API_KEY/,
  ];

  const jargonFreeFiles = srcFiles.filter(
    (f) => !f.path.endsWith("technical-credibility-section.tsx")
  );
  const jargonPatterns = [
    /LangGraph/i,
    /DeepAgents/i,
    /Mem0/i,
    /NeMo/i,
    /pgvector/i,
    /Langfuse/i,
    /Pydantic/i,
  ];

  for (const file of srcFiles) {
    for (const pattern of globalForbidden) {
      assert.equal(
        pattern.test(file.content),
        false,
        `Forbidden pattern ${pattern} matched in ${file.path}`
      );
    }
  }

  for (const file of jargonFreeFiles) {
    for (const pattern of jargonPatterns) {
      assert.equal(
        pattern.test(file.content),
        false,
        `Internal framework jargon ${pattern} matched in consumer file ${file.path}`
      );
    }
  }
});

test("official UAE portals, 6 AI agents, 8 timeline steps, and conversion forms are properly configured", () => {
  const data = fs.readFileSync(path.join(marketingRoot, "src/data/platform.ts"), "utf8");
  const qualForm = fs.readFileSync(
    path.join(marketingRoot, "src/components/marketing/lead-qualification-form.tsx"),
    "utf8"
  );
  const contactForm = fs.readFileSync(
    path.join(marketingRoot, "src/components/marketing/contact-enquiry-hub.tsx"),
    "utf8"
  );
  const schema = fs.readFileSync(path.join(marketingRoot, "src/lib/lead-schema.ts"), "utf8");

  assert.equal(data.includes("Your Smarter Path to Starting a Business in Dubai."), true);
  assert.equal(data.includes("https://www.dubaidet.gov.ae"), true);
  assert.equal(data.includes("https://tax.gov.ae"), true);
  assert.equal(data.includes("BizNavigator Orchestrator"), true);
  assert.equal(data.includes("Licensing Strategy Agent"), true);
  assert.equal(data.includes("Regulatory Research Agent"), true);
  assert.equal(data.includes("Form Automation Agent"), true);
  assert.equal(data.includes("Banking Readiness Agent"), true);
  assert.equal(data.includes("Compliance Auditor Agent"), true);
  assert.equal(data.includes("Tell us about your business"), true);
  assert.equal(data.includes("Understand your requirements"), true);
  assert.equal(data.includes("Explore your business setup strategy"), true);
  assert.equal(data.includes("Research regulations"), true);
  assert.equal(data.includes("Prepare your documents"), true);
  assert.equal(data.includes("Prepare for banking"), true);
  assert.equal(data.includes("Review and approve"), true);
  assert.equal(data.includes("Track your journey"), true);

  for (const cat of [
    "Exploring business setup in Dubai",
    "Ready to establish a business",
    "Expanding an existing business",
    "Exploring Mainland versus Free Zone",
    "Looking for licensing guidance",
    "Interested in banking readiness",
    "Interested in ongoing compliance support",
  ]) {
    assert.equal(schema.includes(cat), true, `Missing lead qualification category: ${cat}`);
  }

  for (const contactCat of [
    "General enquiries",
    "Partnership enquiries",
    "Professional service enquiries",
  ]) {
    assert.equal(schema.includes(contactCat), true, `Missing contact category: ${contactCat}`);
  }

  assert.equal(qualForm.includes("zodResolver"), true);
  assert.equal(qualForm.includes("/api/leads"), true);
  assert.equal(qualForm.includes("consentAccepted"), true);
  assert.equal(qualForm.includes("aria-invalid"), true);

  assert.equal(contactForm.includes("zodResolver"), true);
  assert.equal(contactForm.includes("/api/contact"), true);
  assert.equal(contactForm.includes("consentAccepted"), true);
  assert.equal(contactForm.includes("aria-invalid"), true);
});

test("rate limiting, gateway abstraction, and PII-free analytics tracking are properly wired", () => {
  const analytics = fs.readFileSync(path.join(marketingRoot, "src/lib/analytics.ts"), "utf8");
  const handler = fs.readFileSync(
    path.join(marketingRoot, "src/lib/leads/handle-submission.ts"),
    "utf8"
  );
  const gateway = fs.readFileSync(
    path.join(marketingRoot, "src/lib/leads/lead-gateway.ts"),
    "utf8"
  );
  const heroSection = fs.readFileSync(
    path.join(marketingRoot, "src/components/sections/hero-section.tsx"),
    "utf8"
  );
  const hiwPage = fs.readFileSync(
    path.join(marketingRoot, "src/app/how-it-works/page.tsx"),
    "utf8"
  );

  assert.equal(analytics.includes("BLOCKED_PII_KEYS"), true);
  assert.equal(analytics.includes("homepage_cta_click"), true);
  assert.equal(analytics.includes("how_it_works_cta_click"), true);
  assert.equal(analytics.includes("agent_page_interaction"), true);
  assert.equal(analytics.includes("lead_form_start"), true);
  assert.equal(analytics.includes("lead_form_complete"), true);
  assert.equal(analytics.includes("contact_form_submit"), true);

  assert.equal(handler.includes("checkSubmissionRateLimit"), true);
  assert.equal(handler.includes("status: 429"), true);
  assert.equal(gateway.includes("LeadDeliveryPort"), true);
  assert.equal(gateway.includes("MARKETING_LEAD_WEBHOOK_URL"), true);
  assert.equal(heroSection.includes("homepage_cta_click"), true);
  assert.equal(hiwPage.includes("how_it_works_cta_click"), true);
});

test("How It Works page includes expandable 8-step timeline, demo comparisons, and Step 8 dashboard", () => {
  const hiw = fs.readFileSync(path.join(marketingRoot, "src/app/how-it-works/page.tsx"), "utf8");
  const timeline = fs.readFileSync(
    path.join(marketingRoot, "src/components/marketing/eight-step-timeline.tsx"),
    "utf8"
  );
  const dash = fs.readFileSync(
    path.join(marketingRoot, "src/components/marketing/journey-dashboard-preview.tsx"),
    "utf8"
  );

  assert.equal(hiw.includes("EightStepTimeline"), true);
  assert.equal(hiw.includes("JourneyDashboardPreview"), true);
  assert.equal(hiw.includes("FinalCtaSection"), true);
  assert.equal(timeline.includes("What the user does"), true);
  assert.equal(timeline.includes("What the platform does"), true);
  assert.equal(timeline.includes("Which AI agent is involved"), true);
  assert.equal(timeline.includes("What output the user receives"), true);

  for (const panel of [
    "Completed Tasks",
    "Pending Tasks",
    "Documents",
    "Recommendations",
    "Approval Requests",
    "Next Steps",
  ]) {
    assert.equal(dash.includes(panel), true, `Missing Step 8 dashboard panel: ${panel}`);
  }
});

test("visual design system tokens and all 7 illustrative demo dashboard mockups are present", () => {
  const tokens = fs.readFileSync(path.join(marketingRoot, "src/styles/tokens.css"), "utf8");
  const mockups = fs.readFileSync(
    path.join(marketingRoot, "src/components/marketing/product-mockup-suite.tsx"),
    "utf8"
  );
  const heroVisual = fs.readFileSync(
    path.join(marketingRoot, "src/components/marketing/agent-coordination-preview.tsx"),
    "utf8"
  );

  assert.equal(tokens.includes("--navy-900"), true);
  assert.equal(tokens.includes("--warm-white-50"), true);
  assert.equal(tokens.includes("--gold-700"), true);
  assert.equal(tokens.includes("--teal-700"), true);

  assert.equal(heroVisual.includes("BizNavigator Orchestrator"), true);
  assert.equal(heroVisual.includes("Illustrative Demo Content"), true);

  for (const viewLabel of [
    "Illustrative Demo Data Only",
    "Business Setup Dashboard (Demo)",
    "Entrepreneur &amp; Business Profile (Demo)",
    "Licensing Recommendation Comparison (Demo)",
    "Agent Execution Timeline (Demo)",
    "Regulatory Research Results (Demo)",
    "Document Preparation Progress (Demo)",
    "Ongoing UAE Compliance Checklist (Demo)",
  ]) {
    assert.equal(mockups.includes(viewLabel), true, `Missing demo mockup view: ${viewLabel}`);
  }
});

test("homepage composes all 10 reusable sections with required CTAs and headlines", () => {
  const home = fs.readFileSync(path.join(marketingRoot, "src/app/page.tsx"), "utf8");
  const hero = fs.readFileSync(
    path.join(marketingRoot, "src/components/sections/hero-section.tsx"),
    "utf8"
  );
  const finalCta = fs.readFileSync(
    path.join(marketingRoot, "src/components/sections/final-cta-section.tsx"),
    "utf8"
  );

  for (const section of [
    "<HeroSection />",
    "<ProblemSection />",
    "<SolutionSection />",
    "<HowItWorksSection />",
    "<AgentsSection />",
    "<CapabilitiesSection />",
    "<ProductExperienceSection />",
    "<TrustSecuritySection />",
    "<FaqSection />",
    "<FinalCtaSection />",
  ]) {
    assert.equal(home.includes(section), true, `Homepage missing section: ${section}`);
  }

  assert.equal(hero.includes("Starting a Business in Dubai."), true);
  assert.equal(hero.includes("Start Your Business Journey"), true);
  assert.equal(hero.includes("See How It Works"), true);
  assert.equal(finalCta.includes("Your Dubai Business Journey Starts Here."), true);
  assert.equal(finalCta.includes("Start Your Business Journey"), true);
});

test("AI Agents page includes required hero, HITL section, interactive flow, and optional technical stack", () => {
  const aiPage = fs.readFileSync(path.join(marketingRoot, "src/app/ai-agents/page.tsx"), "utf8");
  const tech = fs.readFileSync(
    path.join(marketingRoot, "src/components/marketing/technical-credibility-section.tsx"),
    "utf8"
  );

  assert.equal(aiPage.includes("Meet Your AI-Powered Business Setup Team."), true);
  assert.equal(aiPage.includes("AI Does the Work. You Stay in Control."), true);
  assert.equal(aiPage.includes("InteractiveAgentArchitecture"), true);
  assert.equal(aiPage.includes("IdeaToSetupFlow"), true);
  assert.equal(aiPage.includes("TechnicalCredibilitySection"), true);

  for (const techItem of ["LangGraph", "LangGraph Deep Agents", "Mem0", "Langfuse", "Guardrails"]) {
    assert.equal(tech.includes(techItem), true, `Missing technical overview item: ${techItem}`);
  }
});

test("SEO metadata, canonical URLs, JSON-LD structured data, and 6 Markdown articles are wired cleanly", () => {
  const articlesDir = path.join(marketingRoot, "content/resources");
  const mdFiles = fs.readdirSync(articlesDir).filter((f) => f.endsWith(".md"));
  assert.equal(mdFiles.length, 6, `Expected 6 resource articles, found ${mdFiles.length}`);

  const expectedSlugs = [
    "how-to-start-a-business-in-dubai-overview",
    "mainland-vs-free-zone-understanding-the-differences",
    "understanding-business-activities-and-licensing",
    "documents-commonly-required-for-business-setup",
    "preparing-for-a-uae-business-bank-account",
    "understanding-business-compliance-in-the-uae",
  ];

  for (const slug of expectedSlugs) {
    const filePath = path.join(articlesDir, `${slug}.md`);
    assert.equal(fs.existsSync(filePath), true, `Missing resource Markdown file: ${slug}.md`);
    const content = fs.readFileSync(filePath, "utf8");
    assert.equal(content.includes("publishedAt:"), true, `${slug} missing publishedAt`);
    assert.equal(content.includes("lastReviewedAt:"), true, `${slug} missing lastReviewedAt`);
    assert.equal(content.includes("officialLinks:"), true, `${slug} missing officialLinks`);
    assert.equal(
      content.includes("https://"),
      true,
      `${slug} missing official https:// source URL`
    );
  }

  const pageRoutes = [
    "src/app/page.tsx",
    "src/app/platform/page.tsx",
    "src/app/how-it-works/page.tsx",
    "src/app/ai-agents/page.tsx",
    "src/app/business-setup/page.tsx",
    "src/app/about/page.tsx",
    "src/app/security/page.tsx",
    "src/app/resources/page.tsx",
    "src/app/resources/[slug]/page.tsx",
    "src/app/start/page.tsx",
    "src/app/contact/page.tsx",
    "src/app/privacy/page.tsx",
    "src/app/terms/page.tsx",
    "src/app/disclaimer/page.tsx",
    "src/app/cookies/page.tsx",
  ];

  for (const routeFile of pageRoutes) {
    const source = fs.readFileSync(path.join(marketingRoot, routeFile), "utf8");
    assert.equal(
      source.includes("buildPageMetadata("),
      true,
      `Route missing buildPageMetadata() canonical/OG helper: ${routeFile}`
    );
  }

  const sitemapSrc = fs.readFileSync(path.join(marketingRoot, "src/app/sitemap.ts"), "utf8");
  const robotsSrc = fs.readFileSync(path.join(marketingRoot, "src/app/robots.ts"), "utf8");
  const layoutSrc = fs.readFileSync(path.join(marketingRoot, "src/app/layout.tsx"), "utf8");
  const homeSrc = fs.readFileSync(path.join(marketingRoot, "src/app/page.tsx"), "utf8");
  const articlePageSrc = fs.readFileSync(
    path.join(marketingRoot, "src/app/resources/[slug]/page.tsx"),
    "utf8"
  );

  assert.equal(sitemapSrc.includes("getAllArticles()"), true);
  assert.equal(robotsSrc.includes("sitemap.xml"), true);
  assert.equal(layoutSrc.includes("Organization"), true);
  assert.equal(homeSrc.includes("FAQPage"), true);
  assert.equal(articlePageSrc.includes("BreadcrumbList"), true);
  assert.equal(articlePageSrc.includes("lastReviewedAt"), true);
});

test("Prompt 10 trust page, privacy policy, terms, disclaimer, and cookie consent controls are complete", () => {
  const securitySrc = fs.readFileSync(
    path.join(marketingRoot, "src/app/security/page.tsx"),
    "utf8"
  );
  const privacySrc = fs.readFileSync(path.join(marketingRoot, "src/app/privacy/page.tsx"), "utf8");
  const termsSrc = fs.readFileSync(path.join(marketingRoot, "src/app/terms/page.tsx"), "utf8");
  const disclaimerSrc = fs.readFileSync(
    path.join(marketingRoot, "src/app/disclaimer/page.tsx"),
    "utf8"
  );
  const cookiesSrc = fs.readFileSync(path.join(marketingRoot, "src/app/cookies/page.tsx"), "utf8");
  const layoutSrc = fs.readFileSync(
    path.join(marketingRoot, "src/components/templates/legal-document-layout.tsx"),
    "utf8"
  );
  const analyticsSrc = fs.readFileSync(path.join(marketingRoot, "src/lib/analytics.ts"), "utf8");

  for (const trustSection of [
    "Responsible AI",
    "Human Approval & Oversight",
    "Source-Based Regulatory Research",
    "Secure Information Handling",
    "Transparency of Recommendations",
    "User Control & Privacy",
  ]) {
    assert.equal(
      securitySrc.includes(trustSection),
      true,
      `Trust page missing required section: ${trustSection}`
    );
  }

  for (const privacySection of [
    "1. Information Collected",
    "2. Why Information Is Collected",
    "3. How Information Is Used",
    "4. Information Sharing",
    "5. Third-Party Services",
    "6. Data Retention",
    "7. Security Practices",
    "8. User Rights",
    "9. Contact Information",
  ]) {
    assert.equal(
      privacySrc.includes(privacySection),
      true,
      `Privacy Policy missing section: ${privacySection}`
    );
  }

  for (const termsSection of [
    "1. Platform Description",
    "2. User Responsibilities",
    "3. AI-Generated Recommendations",
    "4. Third-Party Services",
    "5. External Authority Decisions",
    "6. Banking Outcomes",
    "7. Limitation of Liability",
    "8. Intellectual Property",
    "9. Account Termination",
  ]) {
    assert.equal(
      termsSrc.includes(termsSection),
      true,
      `Terms of Service missing section: ${termsSection}`
    );
  }

  assert.equal(disclaimerSrc.includes("Professional Review"), true);
  assert.equal(disclaimerSrc.includes("Regulatory Requirements May Change"), true);
  assert.equal(disclaimerSrc.includes("No Guarantee of Licensing or Banking Approvals"), true);

  assert.equal(cookiesSrc.includes("CookiePreferences"), true);
  assert.equal(cookiesSrc.includes("Cookie &amp; Storage Categories"), true);
  assert.equal(analyticsSrc.includes("isOptionalTelemetryAllowed"), true);
  assert.equal(layoutSrc.includes("Draft — Pending Legal Counsel Review"), true);
});

test("Prompt 11 integrations, adapters, CSRF, CSP security headers, and full analytics coverage are wired", () => {
  const analyticsSrc = fs.readFileSync(path.join(marketingRoot, "src/lib/analytics.ts"), "utf8");
  const handlerSrc = fs.readFileSync(
    path.join(marketingRoot, "src/lib/leads/handle-submission.ts"),
    "utf8"
  );
  const nextConfigSrc = fs.readFileSync(path.join(marketingRoot, "next.config.ts"), "utf8");
  const globalsSrc = fs.readFileSync(path.join(marketingRoot, "src/app/globals.css"), "utf8");
  const layoutSrc = fs.readFileSync(path.join(marketingRoot, "src/app/layout.tsx"), "utf8");
  const articleSrc = fs.readFileSync(
    path.join(marketingRoot, "src/app/resources/[slug]/page.tsx"),
    "utf8"
  );
  const inventorySrc = fs.readFileSync(
    path.join(marketingRoot, "INTEGRATION_INVENTORY.md"),
    "utf8"
  );

  for (const eventName of [
    "page_view",
    "homepage_cta_click",
    "how_it_works_cta_click",
    "agent_page_interaction",
    "resource_article_engagement",
    "lead_form_start",
    "lead_form_complete",
    "contact_form_submit",
  ]) {
    assert.equal(analyticsSrc.includes(eventName), true, `Analytics missing event: ${eventName}`);
  }

  assert.equal(handlerSrc.includes("verifySameOriginRequest"), true);
  assert.equal(handlerSrc.includes("getCrmAdapter"), true);
  assert.equal(handlerSrc.includes("getEmailNotificationAdapter"), true);
  assert.equal(nextConfigSrc.includes("Content-Security-Policy"), true);
  assert.equal(nextConfigSrc.includes("X-Frame-Options"), true);
  assert.equal(nextConfigSrc.includes("Strict-Transport-Security"), true);
  assert.equal(nextConfigSrc.includes("no-store"), true);
  assert.equal(globalsSrc.includes(":focus-visible"), true);
  assert.equal(layoutSrc.includes("RoutePageViewTracker"), true);
  assert.equal(articleSrc.includes("ArticleEngagementTracker"), true);

  for (const statusLabel of [
    "Live",
    "Mocked / Dev-Local",
    "Pending Configuration",
    "Not Implemented",
  ]) {
    assert.equal(
      inventorySrc.includes(statusLabel),
      true,
      `Integration inventory missing status label: ${statusLabel}`
    );
  }
});
