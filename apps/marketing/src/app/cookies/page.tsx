import type { Metadata } from "next";
import Link from "next/link";
import { CookiePreferences } from "@/components/marketing/cookie-preferences";
import { LegalDocumentLayout } from "@/components/templates/legal-document-layout";
import { SITE_CONFIG } from "@/lib/config";
import { buildPageMetadata } from "@/lib/seo";

export const metadata: Metadata = buildPageMetadata({
  title: "Cookie Policy & Consent Preferences (Draft)",
  description:
    "Review the actual cookie and client-storage categories deployed on Dubai BizNavigator, zero third-party ad tracking practices, and manage your telemetry consent preferences.",
  path: "/cookies",
});

const STORAGE_CATEGORIES = [
  {
    category: "1. Strictly Necessary Operational State",
    storageKey: "Runtime session / dbn_cookie_consent_v1 (localStorage)",
    purpose:
      "Keeps navigation, accessible form validation, abuse/spam protection checks, and your saved privacy consent selection functioning accurately.",
    duration: "Session or until cleared in browser",
    thirdParty: "None (first-party only)",
  },
  {
    category: "2. Optional Privacy-Safe Interaction Telemetry",
    storageKey: "In-memory window.__DBN_ANALYTICS_LOG__ & optional dataLayer events",
    purpose:
      "Measures aggregated CTA clicks and funnel transitions only after explicit opt-in consent. Automatically strips emails, names, phone numbers, and free-text notes before dispatch.",
    duration: "In-memory page visit only unless optional container configured",
    thirdParty: "None active by default",
  },
];

export default function CookiePolicyPage() {
  return (
    <LegalDocumentLayout
      badgeLabel="Legal & Privacy"
      title="Cookie Policy &amp; Consent Management"
      lastUpdated="Draft Effective Date: December 2026"
      currentPath="/cookies"
      counselNotice="[Counsel Review Placeholder] Legal entity name ([LEGAL_ENTITY_NAME]), DPO contact details, and region-specific consent rules (such as UAE PDPL, UK/EU ePrivacy & GDPR applicability where international visitors access the site) must be reviewed and approved by qualified legal counsel prior to production launch."
    >
      <section className="space-y-2.5">
        <h2 className="text-lg font-bold text-foreground">
          1. Overview of Actually Deployed Technologies
        </h2>
        <p>
          This Cookie Policy describes the browser storage and telemetry technologies actually
          deployed by the Dubai BizNavigator marketing website today. We keep client-side storage
          minimal: this website does not load third-party advertising networks, social retargeting
          pixels, or cross-site behavioral tracking cookies.
        </p>
      </section>

      <section className="space-y-3">
        <h2 className="text-lg font-bold text-foreground">2. Cookie &amp; Storage Categories</h2>
        <div className="space-y-3">
          {STORAGE_CATEGORIES.map((item) => (
            <div key={item.category} className="rounded-xl border border-border bg-card p-4">
              <h3 className="text-sm font-bold text-foreground">{item.category}</h3>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-700">{item.purpose}</p>
              <dl className="mt-3 grid gap-2 border-t border-border/70 pt-2.5 text-[11px] sm:grid-cols-3">
                <div>
                  <dt className="font-semibold text-foreground">Technology / Key</dt>
                  <dd className="text-muted-foreground">{item.storageKey}</dd>
                </div>
                <div>
                  <dt className="font-semibold text-foreground">Retention</dt>
                  <dd className="text-muted-foreground">{item.duration}</dd>
                </div>
                <div>
                  <dt className="font-semibold text-foreground">Third Parties</dt>
                  <dd className="text-muted-foreground">{item.thirdParty}</dd>
                </div>
              </dl>
            </div>
          ))}
        </div>
      </section>

      <section className="space-y-3">
        <h2 className="text-lg font-bold text-foreground">3. Interactive Consent Controls</h2>
        <p>
          Use the control panel below anytime to choose between Strictly Necessary operational state
          only and opting into optional PII-free interaction telemetry. Until you explicitly accept
          optional telemetry, interaction telemetry dispatch remains paused.
        </p>
        <CookiePreferences />
      </section>

      <section className="space-y-2.5">
        <h2 className="text-lg font-bold text-foreground">
          4. Future Analytics Providers Placeholder &amp; Browser Settings
        </h2>
        <p>
          <span className="font-medium text-foreground">
            [Counsel Review Placeholder: If a first-party or external analytics tool or consent
            management vendor is activated in future deployments, add exact cookie names, retention
            windows, and processor links here before enabling them.]
          </span>
        </p>
        <p>
          You can also view, block, or clear local storage and cookies anytime through your browser
          privacy settings. For questions regarding cookies or privacy rights, contact{" "}
          <a
            href={`mailto:${SITE_CONFIG.contactEmail}`}
            className="font-semibold text-gold-700 underline"
          >
            {SITE_CONFIG.contactEmail}
          </a>{" "}
          or review our{" "}
          <Link href="/privacy" className="font-semibold text-gold-700 underline">
            Privacy Policy
          </Link>{" "}
          and{" "}
          <Link href="/security" className="font-semibold text-gold-700 underline">
            Trust &amp; Governance overview
          </Link>
          .
        </p>
      </section>
    </LegalDocumentLayout>
  );
}
