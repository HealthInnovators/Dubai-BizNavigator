import { randomUUID } from "node:crypto";
import { NextResponse } from "next/server";
import type { ZodType } from "zod";
import { getCrmAdapter } from "@/lib/integrations/crm-adapter";
import { getEmailNotificationAdapter } from "@/lib/integrations/email-adapter";
import { getLeadGateway } from "@/lib/leads/lead-gateway";
import { checkSubmissionRateLimit, extractClientIp } from "@/lib/leads/rate-limit";
import { verifySameOriginRequest } from "@/lib/security/origin-check";

interface ValidatableWithHoneypot {
  website?: string;
}

export async function handlePublicSubmission<T extends ValidatableWithHoneypot>(
  request: Request,
  schema: ZodType<T>,
  submissionType: "lead_qualification" | "contact_enquiry"
) {
  if (!verifySameOriginRequest(request)) {
    return NextResponse.json(
      { ok: false, error: "Cross-origin form submissions are not permitted." },
      { status: 403 }
    );
  }

  const contentType = request.headers.get("content-type") || "";
  if (!contentType.toLowerCase().includes("application/json")) {
    return NextResponse.json(
      { ok: false, error: "Content-Type must be application/json." },
      { status: 415 }
    );
  }

  const clientIp = extractClientIp(request);
  const rateCheck = checkSubmissionRateLimit(`${submissionType}:${clientIp}`);

  if (!rateCheck.allowed) {
    return NextResponse.json(
      {
        ok: false,
        error: "Too many submissions received. Please wait a few minutes or email hi@bnav.site.",
      },
      {
        status: 429,
        headers: {
          "Retry-After": String(rateCheck.retryAfterSeconds),
        },
      }
    );
  }

  let rawBody: unknown;
  try {
    rawBody = await request.json();
  } catch {
    return NextResponse.json({ ok: false, error: "Invalid JSON request body." }, { status: 400 });
  }

  const parsed = schema.safeParse(rawBody);
  if (!parsed.success) {
    const firstIssue = parsed.error.issues[0];
    return NextResponse.json(
      {
        ok: false,
        error: firstIssue?.message || "Please verify all required fields.",
      },
      { status: 400 }
    );
  }

  const referenceId = `REQ-${randomUUID().slice(0, 8).toUpperCase()}`;

  // Silently acknowledge bot spam caught via honeypot without persisting
  if (parsed.data.website && parsed.data.website.trim().length > 0) {
    return NextResponse.json({ ok: true, referenceId, deliveryMode: "filtered" }, { status: 200 });
  }

  const { website: _ignoredHoneypot, ...cleanPayload } = parsed.data;
  void _ignoredHoneypot;

  const submittedAt = new Date().toISOString();
  const gateway = getLeadGateway(request.headers.get("host"));
  const result = await gateway.deliver({
    referenceId,
    submissionType,
    submittedAt,
    source: "dubai-biznavigator-marketing",
    payload: cleanPayload,
  });

  if (!result.delivered) {
    return NextResponse.json(
      {
        ok: false,
        error:
          result.error ||
          "Unable to store or forward your submission right now. Please email hi@bnav.site.",
      },
      { status: 502 }
    );
  }

  const payloadRecord = cleanPayload as Record<string, unknown>;
  const topicLabel =
    typeof payloadRecord.interestCategory === "string"
      ? payloadRecord.interestCategory
      : typeof payloadRecord.enquiryType === "string"
        ? payloadRecord.enquiryType
        : submissionType;

  // Non-blocking optional adapters (only active when server-side webhook envs are set)
  await Promise.allSettled([
    getCrmAdapter().sync({
      referenceId: result.referenceId,
      submissionType,
      submittedAt,
      businessCategory: topicLabel,
      companyStage:
        typeof payloadRecord.hasExistingBusiness === "string"
          ? payloadRecord.hasExistingBusiness
          : undefined,
      countryOfResidence:
        typeof payloadRecord.countryOfResidence === "string"
          ? payloadRecord.countryOfResidence
          : undefined,
      preferredContactMethod:
        typeof payloadRecord.preferredContactMethod === "string"
          ? payloadRecord.preferredContactMethod
          : undefined,
    }),
    getEmailNotificationAdapter().notifyTeam({
      referenceId: result.referenceId,
      submissionType,
      submittedAt,
      topicLabel,
    }),
  ]);

  return NextResponse.json(
    {
      ok: true,
      referenceId: result.referenceId,
      deliveryMode: result.mode,
    },
    { status: 201 }
  );
}
