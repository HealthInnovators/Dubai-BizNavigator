import fs from "node:fs/promises";
import path from "node:path";

/**
 * Clean integration contract for marketing lead qualification & contact submissions.
 *
 * Because `apps/backend` currently provides authenticated workspace endpoints
 * (`/api/v1/auth/register`, `/workspaces`, etc.) without a public CRM lead endpoint,
 * `LeadDeliveryPort` routes submissions cleanly to either:
 *  1. `WebhookLeadGateway` (when `MARKETING_LEAD_WEBHOOK_URL` is configured server-side)
 *  2. `DevFileLeadGateway` (development-only local durable NDJSON persistence at `.data/leads.ndjson`)
 */
export interface StoredSubmissionEnvelope {
  referenceId: string;
  submissionType: "lead_qualification" | "contact_enquiry";
  submittedAt: string;
  source: "dubai-biznavigator-marketing";
  payload: Record<string, unknown>;
}

export interface LeadDeliveryOutcome {
  delivered: boolean;
  mode: "webhook" | "development-file-store";
  referenceId: string;
  error?: string;
}

export interface LeadDeliveryPort {
  deliver(submission: StoredSubmissionEnvelope): Promise<LeadDeliveryOutcome>;
}

class WebhookLeadGateway implements LeadDeliveryPort {
  constructor(
    private readonly webhookUrl: string,
    private readonly bearerSecret?: string
  ) {}

  async deliver(submission: StoredSubmissionEnvelope): Promise<LeadDeliveryOutcome> {
    const headers: Record<string, string> = {
      "Content-Type": "application/json",
    };
    if (this.bearerSecret) {
      headers.Authorization = `Bearer ${this.bearerSecret}`;
    }

    const response = await fetch(this.webhookUrl, {
      method: "POST",
      headers,
      body: JSON.stringify(submission),
      signal: AbortSignal.timeout(8000),
    });

    if (!response.ok) {
      return {
        delivered: false,
        mode: "webhook",
        referenceId: submission.referenceId,
        error: "Lead delivery upstream rejected the submission.",
      };
    }

    return {
      delivered: true,
      mode: "webhook",
      referenceId: submission.referenceId,
    };
  }
}

class DevFileLeadGateway implements LeadDeliveryPort {
  constructor(private readonly filePath: string) {}

  async deliver(submission: StoredSubmissionEnvelope): Promise<LeadDeliveryOutcome> {
    const dir = path.dirname(this.filePath);
    await fs.mkdir(dir, { recursive: true });
    await fs.appendFile(this.filePath, `${JSON.stringify(submission)}\n`, {
      encoding: "utf8",
      mode: 0o600,
    });
    return {
      delivered: true,
      mode: "development-file-store",
      referenceId: submission.referenceId,
    };
  }
}

class UnconfiguredLeadGateway implements LeadDeliveryPort {
  async deliver(submission: StoredSubmissionEnvelope): Promise<LeadDeliveryOutcome> {
    return {
      delivered: false,
      mode: "webhook",
      referenceId: submission.referenceId,
      error:
        "Lead delivery endpoint is not configured for production. Set MARKETING_LEAD_WEBHOOK_URL or contact hi@bnav.site.",
    };
  }
}

export function getLeadGateway(requestHost?: string | null): LeadDeliveryPort {
  const webhookUrl = process.env.MARKETING_LEAD_WEBHOOK_URL?.trim();
  const webhookSecret = process.env.MARKETING_LEAD_WEBHOOK_SECRET?.trim();

  if (webhookUrl) {
    return new WebhookLeadGateway(webhookUrl, webhookSecret || undefined);
  }

  const normalizedHost = requestHost?.toLowerCase().trim() ?? "";
  const isLocalHost =
    normalizedHost === "localhost" ||
    normalizedHost.startsWith("localhost:") ||
    normalizedHost === "127.0.0.1" ||
    normalizedHost.startsWith("127.0.0.1:");

  const allowDevFileStore =
    process.env.NODE_ENV !== "production" ||
    process.env.MARKETING_ALLOW_LOCAL_FILE_STORE === "true" ||
    isLocalHost;

  if (allowDevFileStore) {
    const targetPath =
      process.env.MARKETING_LEAD_STORE_PATH?.trim() ||
      path.join(process.cwd(), ".data", "leads.ndjson");
    return new DevFileLeadGateway(targetPath);
  }

  return new UnconfiguredLeadGateway();
}
