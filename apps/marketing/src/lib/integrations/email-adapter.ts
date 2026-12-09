export interface LeadNotificationMessage {
  referenceId: string;
  submissionType: "lead_qualification" | "contact_enquiry";
  submittedAt: string;
  topicLabel: string;
}

export interface EmailNotificationResult {
  sent: boolean;
  status: "webhook" | "unconfigured" | "failed";
  error?: string;
}

export interface EmailNotificationPort {
  notifyTeam(message: LeadNotificationMessage): Promise<EmailNotificationResult>;
}

class WebhookEmailNotificationAdapter implements EmailNotificationPort {
  constructor(
    private readonly endpointUrl: string,
    private readonly bearerSecret?: string
  ) {}

  async notifyTeam(message: LeadNotificationMessage): Promise<EmailNotificationResult> {
    const headers: Record<string, string> = {
      "Content-Type": "application/json",
    };
    if (this.bearerSecret) {
      headers.Authorization = `Bearer ${this.bearerSecret}`;
    }

    try {
      const response = await fetch(this.endpointUrl, {
        method: "POST",
        headers,
        body: JSON.stringify(message),
        signal: AbortSignal.timeout(5000),
      });

      if (!response.ok) {
        return {
          sent: false,
          status: "failed",
          error: `Email notification endpoint returned HTTP ${response.status}`,
        };
      }

      return { sent: true, status: "webhook" };
    } catch {
      return {
        sent: false,
        status: "failed",
        error: "Email notification request timed out or failed",
      };
    }
  }
}

class UnconfiguredEmailNotificationAdapter implements EmailNotificationPort {
  async notifyTeam(): Promise<EmailNotificationResult> {
    return { sent: false, status: "unconfigured" };
  }
}

export function getEmailNotificationAdapter(): EmailNotificationPort {
  const endpointUrl = process.env.MARKETING_EMAIL_WEBHOOK_URL?.trim();
  const bearerSecret = process.env.MARKETING_EMAIL_WEBHOOK_SECRET?.trim();

  if (endpointUrl) {
    return new WebhookEmailNotificationAdapter(endpointUrl, bearerSecret || undefined);
  }

  return new UnconfiguredEmailNotificationAdapter();
}
