"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { ShieldCheck } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  CONSENT_EVENT_NAME,
  readCookieConsent,
  writeCookieConsent,
  type CookieConsentChoice,
} from "@/lib/consent";

export function CookieConsentBanner() {
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    setVisible(readCookieConsent() === null);

    const handleUpdate = () => {
      setVisible(readCookieConsent() === null);
    };

    window.addEventListener(CONSENT_EVENT_NAME, handleUpdate);
    return () => window.removeEventListener(CONSENT_EVENT_NAME, handleUpdate);
  }, []);

  if (!visible) {
    return null;
  }

  function choose(choice: CookieConsentChoice) {
    writeCookieConsent(choice);
    setVisible(false);
  }

  return (
    <aside
      aria-label="Cookie and storage consent"
      className="fixed bottom-4 left-4 right-4 z-40 rounded-2xl border border-border bg-card p-4 shadow-lg sm:bottom-5 sm:left-auto sm:right-5 sm:max-w-sm"
    >
      <div className="flex items-start gap-2.5">
        <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-gold-700" aria-hidden="true" />
        <div className="space-y-2.5">
          <p className="text-xs font-semibold text-foreground">Privacy &amp; Cookie Preferences</p>
          <p className="text-xs leading-relaxed text-muted-foreground">
            This site uses strictly necessary operational storage and zero third-party advertising
            cookies. Choose whether to enable optional PII-free interaction telemetry. Read our{" "}
            <Link href="/cookies" className="font-semibold text-gold-700 underline">
              Cookie Policy
            </Link>
            .
          </p>
          <div className="flex flex-wrap gap-2">
            <Button type="button" variant="outline" size="sm" onClick={() => choose("essential")}>
              Essential Only
            </Button>
            <Button type="button" variant="default" size="sm" onClick={() => choose("all")}>
              Accept Optional
            </Button>
          </div>
        </div>
      </div>
    </aside>
  );
}
