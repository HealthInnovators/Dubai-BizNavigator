import { isOptionalTelemetryAllowed } from "@/lib/consent";

/**
 * Privacy-safe conversion & product interaction tracking helper.
 * Strictly forbids forwarding PII fields (email, name, phone, notes, etc.) to analytics sinks.
 */

export type ConversionEventName =
  | "page_view"
  | "homepage_cta_click"
  | "how_it_works_cta_click"
  | "agent_page_interaction"
  | "resource_article_engagement"
  | "lead_form_start"
  | "lead_form_complete"
  | "contact_form_start"
  | "contact_form_submit";

const BLOCKED_PII_KEYS = new Set([
  "email",
  "fullName",
  "full_name",
  "name",
  "phone",
  "phoneNumber",
  "phone_number",
  "nationality",
  "notes",
  "message",
  "businessIdea",
  "business_idea",
  "password",
]);

export function sanitizeAnalyticsPayload(
  rawProps?: Record<string, string | number | boolean | undefined>
): Record<string, string | number | boolean> {
  const clean: Record<string, string | number | boolean> = {};
  if (!rawProps) return clean;

  for (const [key, value] of Object.entries(rawProps)) {
    if (value === undefined) continue;
    if (BLOCKED_PII_KEYS.has(key)) continue;
    // Also reject strings resembling an email address to prevent accidental leakage
    if (typeof value === "string" && /[^\s@]+@[^\s@]+\.[^\s@]+/.test(value)) {
      continue;
    }
    clean[key] = value;
  }
  return clean;
}

export interface RecordedConversionEvent {
  event: ConversionEventName;
  timestamp: string;
  properties: Record<string, string | number | boolean>;
}

declare global {
  interface Window {
    dataLayer?: Array<Record<string, unknown>>;
    __DBN_ANALYTICS_LOG__?: RecordedConversionEvent[];
  }
}

export function trackConversionEvent(
  event: ConversionEventName,
  rawProps?: Record<string, string | number | boolean | undefined>
): void {
  if (typeof window === "undefined") return;
  if (!isOptionalTelemetryAllowed()) return;

  const properties = sanitizeAnalyticsPayload(rawProps);
  const record: RecordedConversionEvent = {
    event,
    timestamp: new Date().toISOString(),
    properties,
  };

  if (Array.isArray(window.dataLayer)) {
    window.dataLayer.push({ event, ...properties });
  }

  if (!Array.isArray(window.__DBN_ANALYTICS_LOG__)) {
    window.__DBN_ANALYTICS_LOG__ = [];
  }
  window.__DBN_ANALYTICS_LOG__.push(record);
  if (window.__DBN_ANALYTICS_LOG__.length > 50) {
    window.__DBN_ANALYTICS_LOG__.shift();
  }

  window.dispatchEvent(new CustomEvent("dbn:conversion", { detail: record }));

  const analyticsEndpoint = process.env.NEXT_PUBLIC_ANALYTICS_ENDPOINT?.trim();
  if (analyticsEndpoint) {
    try {
      const payload = JSON.stringify(record);
      if (typeof navigator !== "undefined" && typeof navigator.sendBeacon === "function") {
        navigator.sendBeacon(analyticsEndpoint, new Blob([payload], { type: "application/json" }));
      } else {
        void fetch(analyticsEndpoint, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: payload,
          keepalive: true,
        });
      }
    } catch {
      // Never block user interaction on optional telemetry delivery errors.
    }
  }

  if (process.env.NEXT_PUBLIC_DEBUG_ANALYTICS === "true") {
    console.info("[DBN Analytics]", record);
  }
}
