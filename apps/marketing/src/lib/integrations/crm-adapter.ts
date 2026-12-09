export interface CrmSyncRecord {
  referenceId: string;
  submissionType: "lead_qualification" | "contact_enquiry";
  submittedAt: string;
  businessCategory: string;
  companyStage?: string;
  countryOfResidence?: string;
  preferredContactMethod?: string;
}

export interface CrmSyncResult {
  synced: boolean;
  status: "webhook" | "unconfigured" | "failed";
  error?: string;
}

export interface CrmSyncPort {
  sync(record: CrmSyncRecord): Promise<CrmSyncResult>;
}

class WebhookCrmAdapter implements CrmSyncPort {
  constructor(
    private readonly endpointUrl: string,
    private readonly apiKey?: string
  ) {}

  async sync(record: CrmSyncRecord): Promise<CrmSyncResult> {
    const headers: Record<string, string> = {
      "Content-Type": "application/json",
    };
    if (this.apiKey) {
      headers.Authorization = `Bearer ${this.apiKey}`;
    }

    try {
      const response = await fetch(this.endpointUrl, {
        method: "POST",
        headers,
        body: JSON.stringify(record),
        signal: AbortSignal.timeout(5000),
      });

      if (!response.ok) {
        return {
          synced: false,
          status: "failed",
          error: `CRM adapter received HTTP ${response.status}`,
        };
      }

      return { synced: true, status: "webhook" };
    } catch {
      return { synced: false, status: "failed", error: "CRM webhook request timed out or failed" };
    }
  }
}

class NullCrmAdapter implements CrmSyncPort {
  async sync(): Promise<CrmSyncResult> {
    return { synced: false, status: "unconfigured" };
  }
}

export function getCrmAdapter(): CrmSyncPort {
  const endpointUrl = process.env.MARKETING_CRM_WEBHOOK_URL?.trim();
  const apiKey = process.env.MARKETING_CRM_API_KEY?.trim();

  if (endpointUrl) {
    return new WebhookCrmAdapter(endpointUrl, apiKey || undefined);
  }

  return new NullCrmAdapter();
}
