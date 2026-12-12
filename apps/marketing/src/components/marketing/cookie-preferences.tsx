"use client";

import { useEffect, useState } from "react";
import { CheckCircle2, RotateCcw, ShieldCheck } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  CONSENT_EVENT_NAME,
  readCookieConsent,
  resetCookieConsent,
  writeCookieConsent,
  type CookieConsentChoice,
} from "@/lib/consent";

export function CookiePreferences() {
  const [choice, setChoice] = useState<CookieConsentChoice | null>(null);
  const [statusMessage, setStatusMessage] = useState<string>("");

  useEffect(() => {
    setChoice(readCookieConsent());

    const handleUpdate = () => {
      setChoice(readCookieConsent());
    };

    window.addEventListener(CONSENT_EVENT_NAME, handleUpdate);
    return () => window.removeEventListener(CONSENT_EVENT_NAME, handleUpdate);
  }, []);

  function handleSelect(nextChoice: CookieConsentChoice) {
    writeCookieConsent(nextChoice);
    setChoice(nextChoice);
    setStatusMessage(
      nextChoice === "all"
        ? "Preferences saved: Essential operational state + optional PII-free interaction telemetry enabled."
        : "Preferences saved: Essential operational state only (optional telemetry disabled)."
    );
  }

  function handleReset() {
    resetCookieConsent();
    setChoice(null);
    setStatusMessage(
      "Consent choice cleared. Default essential-only handling applies until you choose."
    );
  }

  return (
    <Card className="bg-background/60">
      <CardHeader>
        <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-gold-700">
          <ShieldCheck className="h-4 w-4" aria-hidden="true" />
          Consent Management
        </div>
        <CardTitle className="text-lg">
          Manage Your Website Storage &amp; Telemetry Preferences
        </CardTitle>
        <CardDescription>
          This marketing site deploys strictly necessary operational state only, plus optional
          first-party, PII-free interaction events that run only when you opt in below.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <div className="grid gap-3 sm:grid-cols-2">
          <div className="rounded-xl border border-border bg-card p-4">
            <div className="flex items-center justify-between gap-2">
              <p className="text-sm font-semibold text-foreground">Strictly Necessary State</p>
              <span className="rounded-full bg-teal-50 px-2.5 py-0.5 text-[11px] font-semibold text-teal-800">
                Always Active
              </span>
            </div>
            <p className="mt-1.5 text-xs leading-relaxed text-muted-foreground">
              Supports routing, form validation, spam protection checks, and storing your consent
              preference locally (`dbn_cookie_consent_v1`). No cross-site tracking occurs.
            </p>
          </div>

          <div className="rounded-xl border border-border bg-card p-4">
            <div className="flex items-center justify-between gap-2">
              <p className="text-sm font-semibold text-foreground">
                Optional Interaction Telemetry
              </p>
              <span className="rounded-full border border-border px-2.5 py-0.5 text-[11px] font-semibold text-muted-foreground">
                {choice === "all" ? "Enabled" : "Disabled"}
              </span>
            </div>
            <p className="mt-1.5 text-xs leading-relaxed text-muted-foreground">
              Records sanitized, non-PII button clicks and navigation milestones (never names,
              emails, phone numbers, or business notes). No third-party ad pixels are used.
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-3 pt-1">
          <Button
            type="button"
            variant={choice === "essential" || choice === null ? "default" : "outline"}
            size="sm"
            onClick={() => handleSelect("essential")}
          >
            Use Essential Only
          </Button>
          <Button
            type="button"
            variant={choice === "all" ? "default" : "outline"}
            size="sm"
            onClick={() => handleSelect("all")}
          >
            Accept Optional Telemetry
          </Button>
          {choice !== null && (
            <Button type="button" variant="ghost" size="sm" onClick={handleReset}>
              <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
              Reset Choice
            </Button>
          )}
        </div>

        {statusMessage && (
          <p
            role="status"
            aria-live="polite"
            className="flex items-center gap-2 text-xs font-medium text-teal-800"
          >
            <CheckCircle2 className="h-4 w-4 shrink-0" aria-hidden="true" />
            <span>{statusMessage}</span>
          </p>
        )}
      </CardContent>
    </Card>
  );
}
