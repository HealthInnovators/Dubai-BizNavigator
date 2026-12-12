import type { Metadata } from "next";
import Link from "next/link";
import { ExternalLink } from "lucide-react";
import { LegalDocumentLayout } from "@/components/templates/legal-document-layout";
import { OFFICIAL_UAE_SOURCES } from "@/data/platform";
import { buildPageMetadata } from "@/lib/seo";

export const metadata: Metadata = buildPageMetadata({
  title: "Regulatory & Advisory Disclaimer",
  description:
    "Important disclosures covering business setup guidance boundaries, non-government affiliation, mandatory professional review, changing UAE rules, and zero licensing or banking guarantees.",
  path: "/disclaimer",
});

export default function DisclaimerPage() {
  return (
    <LegalDocumentLayout
      badgeLabel="Regulatory Notice"
      title="Regulatory &amp; Legal Advisory Disclaimer"
      lastUpdated="Draft Last Updated: December 2026"
      currentPath="/disclaimer"
      counselNotice="[Counsel Review Placeholder] Entity-specific regulatory disclosures, UAE licensing disclaimers, and jurisdiction-specific consumer notices must be reviewed and confirmed by qualified UAE legal counsel prior to general commercial rollout."
    >
      <section className="space-y-2.5">
        <h2 className="text-lg font-bold text-foreground">
          1. Business Setup Guidance &amp; Workflow Assistance Only (No Government Affiliation)
        </h2>
        <p>
          Dubai BizNavigator provides structured business setup orientation, official-source
          research assistance, and document-preparation workflows. It is an independent software
          platform — not a UAE government authority — and is not endorsed by, affiliated with, or
          acting on behalf of the Dubai Department of Economy &amp; Tourism (DET), Invest in Dubai,
          DMCC, DIFC, DFSA, Dubai Development Authority (DDA), IFZA, Dubai CommerCity, the UAE
          Federal Tax Authority (FTA), or the UAE Ministry of Economy (MoEC).
        </p>
      </section>

      <section className="space-y-2.5">
        <h2 className="text-lg font-bold text-foreground">
          2. AI-Generated Outputs Require Professional Review
        </h2>
        <p>
          Summaries, jurisdiction comparisons, draft Memorandums of Association (MOA) inputs,
          business plans, financial assumptions, and tax or compliance notes generated inside the
          platform are intended solely as organizational assistance. They do not constitute licensed
          legal advice, statutory audit opinions, financial advisory, or FTA-registered tax-agent
          representation. Always consult qualified UAE lawyers, accountants, or registered advisors
          before relying on outputs for binding legal or fiscal filings.
        </p>
      </section>

      <section className="space-y-2.5">
        <h2 className="text-lg font-bold text-foreground">3. Regulatory Requirements May Change</h2>
        <p>
          UAE federal decrees, Free Zone schedules, permitted activity lists, government fee
          structures, Qualifying Free Zone Person (QFZP) criteria, VAT rules, and corporate banking
          KYB policies evolve regularly. Information presented on this website or cited inside
          workspace drafts reflects point-in-time references and should always be verified against
          the relevant official authority portal before taking action.
        </p>
      </section>

      <section className="space-y-2.5">
        <h2 className="text-lg font-bold text-foreground">
          4. Final Decisions Remain With Authorities, Banks &amp; Third Parties
        </h2>
        <p>
          Licensing registrars, Free Zone authorities, external sectoral regulators, immigration
          authorities, licensed banks, and independent third parties retain exclusive authority over
          all application reviews, trade name reservations, permits, residency visas, and account
          approvals. Any readiness scorecard or checklist inside Dubai BizNavigator reflects your
          preparation inputs rather than a pre-clearance or regulatory determination.
        </p>
      </section>

      <section className="space-y-2.5">
        <h2 className="text-lg font-bold text-foreground">
          5. No Guarantee of Licensing or Banking Approvals
        </h2>
        <p>
          Dubai BizNavigator makes no guarantee or promise of company formation approval, specific
          license timelines, tax exemption status, residency visa issuance, or corporate bank
          account approval. Also review our{" "}
          <Link href="/terms" className="font-semibold text-gold-700 underline">
            Terms of Service
          </Link>{" "}
          and{" "}
          <Link href="/privacy" className="font-semibold text-gold-700 underline">
            Privacy Policy
          </Link>
          .
        </p>
      </section>

      <section className="space-y-2.5">
        <h2 className="text-lg font-bold text-foreground">6. Official UAE Reference Portals</h2>
        <p>
          Always confirm current requirements and official fee schedules directly with UAE
          authorities:
        </p>
        <ul className="grid gap-2.5 pt-2 sm:grid-cols-2">
          {OFFICIAL_UAE_SOURCES.map((src) => (
            <li key={src.url}>
              <a
                href={src.url}
                target="_blank"
                rel="noopener noreferrer"
                className="flex items-center justify-between rounded-lg border border-border bg-card px-3.5 py-2.5 text-xs font-medium text-foreground hover:border-gold-500/60"
              >
                <span>{src.name}</span>
                <ExternalLink className="h-3.5 w-3.5 shrink-0 text-gold-700" aria-hidden="true" />
              </a>
            </li>
          ))}
        </ul>
      </section>
    </LegalDocumentLayout>
  );
}
