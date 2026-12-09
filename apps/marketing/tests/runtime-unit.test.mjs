import assert from "node:assert/strict";
import test from "node:test";
import { ContactEnquirySchema, LeadQualificationSchema } from "../src/lib/lead-schema.ts";
import { checkSubmissionRateLimit, extractClientIp } from "../src/lib/leads/rate-limit.ts";
import {
  formatDisplayDate,
  getAllArticles,
  getArticleBySlug,
  getArticleSummaries,
  getRelatedArticles,
  parseArticleMarkdown,
} from "../src/lib/content/articles.ts";

test("LeadQualificationSchema validates complete payloads and rejects missing consent or malformed email", () => {
  const valid = LeadQualificationSchema.safeParse({
    fullName: "Nadia Al-Hashimi",
    email: "nadia@example.ae",
    interestCategory: "Exploring business setup in Dubai",
    businessIdea: "Launching a specialized B2B fintech compliance consultancy in Dubai.",
    consentAccepted: true,
  });
  assert.equal(valid.success, true);

  const missingConsent = LeadQualificationSchema.safeParse({
    fullName: "Nadia Al-Hashimi",
    email: "nadia@example.ae",
    interestCategory: "Exploring business setup in Dubai",
    businessIdea: "Launching a specialized B2B fintech compliance consultancy in Dubai.",
    consentAccepted: false,
  });
  assert.equal(missingConsent.success, false);

  const invalidEmail = LeadQualificationSchema.safeParse({
    fullName: "Nadia Al-Hashimi",
    email: "not-an-email",
    interestCategory: "Exploring business setup in Dubai",
    businessIdea: "Launching a specialized B2B fintech compliance consultancy in Dubai.",
    consentAccepted: true,
  });
  assert.equal(invalidEmail.success, false);
});

test("ContactEnquirySchema validates categories and requires sufficient message detail", () => {
  const valid = ContactEnquirySchema.safeParse({
    enquiryCategory: "Partnership enquiries",
    fullName: "Omar Khalid",
    email: "omar@partner.example",
    message: "Exploring referral integration for Dubai Free Zone founders.",
    consentAccepted: true,
  });
  assert.equal(valid.success, true);

  const shortMessage = ContactEnquirySchema.safeParse({
    enquiryCategory: "General enquiries",
    fullName: "Omar Khalid",
    email: "omar@partner.example",
    message: "Hi",
    consentAccepted: true,
  });
  assert.equal(shortMessage.success, false);
});

test("rate limiter permits bursts up to limit, enforces 429 cooldown, and resets after window", () => {
  const key = `test-rate-limit-${Date.now()}`;
  const start = 1_700_000_000_000;

  for (let i = 0; i < 8; i++) {
    const res = checkSubmissionRateLimit(key, start + i * 100);
    assert.equal(res.allowed, true, `Request ${i + 1} should pass`);
  }

  const blocked = checkSubmissionRateLimit(key, start + 1_000);
  assert.equal(blocked.allowed, false);
  assert.equal(blocked.remaining, 0);
  assert.equal(blocked.retryAfterSeconds > 0, true);

  const afterWindow = checkSubmissionRateLimit(key, start + 10 * 60 * 1000 + 2_000);
  assert.equal(afterWindow.allowed, true);
});

test("extractClientIp handles x-forwarded-for, x-real-ip, and local fallback cleanly", () => {
  const forwardedReq = new Request("http://localhost:3001/api/leads", {
    headers: { "x-forwarded-for": "203.0.113.42, 10.0.0.1" },
  });
  assert.equal(extractClientIp(forwardedReq), "203.0.113.42");

  const realIpReq = new Request("http://localhost:3001/api/leads", {
    headers: { "x-real-ip": "198.51.100.8" },
  });
  assert.equal(extractClientIp(realIpReq), "198.51.100.8");

  const fallbackReq = new Request("http://localhost:3001/api/leads");
  assert.equal(fallbackReq ? extractClientIp(fallbackReq) : "", "127.0.0.1");
});

test("Markdown resource CMS parses all 6 articles cleanly with deterministic ordering", () => {
  const articles = getAllArticles();
  assert.equal(articles.length, 6);
  assert.deepEqual(
    articles.map((a) => a.order),
    [1, 2, 3, 4, 5, 6]
  );

  const summaries = getArticleSummaries();
  assert.equal(summaries.length, 6);
  assert.equal("sections" in summaries[0], false);

  const target = getArticleBySlug("how-to-start-a-business-in-dubai-overview");
  assert.ok(target);
  assert.equal(target.sections.length > 0, true);
  assert.equal(formatDisplayDate(target.publishedAt), "Dec 9, 2026");

  const related = getRelatedArticles("how-to-start-a-business-in-dubai-overview", 3);
  assert.equal(related.length, 3);
  assert.equal(
    related.some((r) => r.slug === "how-to-start-a-business-in-dubai-overview"),
    false
  );

  assert.throws(() => parseArticleMarkdown("not frontmatter"), /Invalid frontmatter block/);
});
