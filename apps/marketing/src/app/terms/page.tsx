import type { Metadata } from "next";
import Link from "next/link";
import { LegalDocumentLayout } from "@/components/templates/legal-document-layout";
import { SITE_CONFIG } from "@/lib/config";
import { buildPageMetadata } from "@/lib/seo";

export const metadata: Metadata = buildPageMetadata({
  title: "Terms of Service (Draft)",
  description:
    "Review draft terms governing Dubai BizNavigator platform use, user responsibilities, AI recommendations, authority and banking independence, liability placeholders, IP, and termination.",
  path: "/terms",
});

export default function TermsPage() {
  return (
    <LegalDocumentLayout
      badgeLabel="Legal & Trust"
      title="Terms of Service"
      lastUpdated="Draft Effective Date: December 2026"
      currentPath="/terms"
      counselNotice="[Counsel Review Placeholder] Contracting legal entity details ([LEGAL_ENTITY_NAME]), commercial pricing/subscription schedules, liability caps, indemnity provisions, and UAE / DIFC governing-law clauses require review and formal approval by qualified UAE legal counsel prior to commercial launch."
    >
      <section className="space-y-2.5">
        <h2 className="text-lg font-bold text-foreground">1. Platform Description</h2>
        <p>
          Dubai BizNavigator is an AI-assisted software platform designed to help international
          entrepreneurs, founders, and businesses explore Dubai business setup pathways, research
          publicly available UAE regulatory requirements, organize registration and corporate
          banking preparation materials, and track compliance checklists. Using the platform does
          not create a law-firm, corporate-service-provider, registered tax-agent, fiduciary, or
          banking relationship.
        </p>
      </section>

      <section className="space-y-2.5">
        <h2 className="text-lg font-bold text-foreground">2. User Responsibilities</h2>
        <p>
          You are responsible for ensuring all business details, ownership structures,
          identification records, and financial assumptions you enter are truthful and complete,
          safeguarding your account credentials, respecting acceptable-use limits, and independently
          verifying every exported dossier prior to external filing or reliance. Any applicable UAE
          authority or Free Zone fees remain your sole obligation directly on official portals.
        </p>
      </section>

      <section className="space-y-2.5">
        <h2 className="text-lg font-bold text-foreground">3. AI-Generated Recommendations</h2>
        <p>
          Setup pathway comparisons, activity suggestions, document drafts, and compliance reminders
          are generated programmatically from user inputs and referenced sources as informational
          decision support. AI-assisted outputs may contain omissions or become outdated as rules
          change, must be reviewed at mandatory human approval checkpoints, and should be confirmed
          with qualified UAE legal, tax, or corporate advisors where appropriate.
        </p>
      </section>

      <section className="space-y-2.5">
        <h2 className="text-lg font-bold text-foreground">4. Third-Party Services</h2>
        <p>
          The platform links to external UAE government portals, Free Zone websites, financial
          institutions, and informational resources operated independently by third parties. Dubai
          BizNavigator does not control, endorse, or warrant third-party portal availability, fee
          schedules, or external service terms.
        </p>
      </section>

      <section className="space-y-2.5">
        <h2 className="text-lg font-bold text-foreground">5. External Authority Decisions</h2>
        <p>
          Trade name approvals, business activity permissions, license issuance, physical or
          flexi-desk tenancy approvals, tax registrations, and UAE residency visas are determined
          solely by competent authorities (such as DET, Free Zone registrars, the Federal Tax
          Authority, MoEC, and immigration authorities). Dubai BizNavigator does not submit
          government filings automatically and cannot influence regulatory decisions.
        </p>
      </section>

      <section className="space-y-2.5">
        <h2 className="text-lg font-bold text-foreground">6. Banking Outcomes</h2>
        <p>
          Organizing a business plan, KYC/KYB checklist, or financial projection packet inside Dubai
          BizNavigator helps you prepare materials for review, but corporate bank account opening,
          onboarding timelines, risk underwriting, and account maintenance decisions remain solely
          at the discretion of each licensed financial institution with zero assurances or
          guarantees.
        </p>
      </section>

      <section className="space-y-2.5">
        <h2 className="text-lg font-bold text-foreground">7. Limitation of Liability</h2>
        <p>
          To the maximum extent permitted by applicable law, software services and informational
          guides are provided on an &ldquo;as is&rdquo; and &ldquo;as available&rdquo; basis without
          warranties of regulatory or commercial outcome.{" "}
          <span className="font-medium text-foreground">
            [Counsel Review Placeholder: Specify statutory warranty exclusions,
            indirect/consequential damages exclusions, maximum aggregate liability cap, and
            mandatory consumer-protection carve-outs under UAE law.]
          </span>
        </p>
      </section>

      <section className="space-y-2.5">
        <h2 className="text-lg font-bold text-foreground">8. Intellectual Property</h2>
        <p>
          All platform software, interface architecture, workflows, brand marks, and website content
          belong to Dubai BizNavigator (or its licensors) and are protected by applicable
          intellectual property laws. You retain full ownership rights over the underlying corporate
          data, financial models, and documents you submit or upload into your workspace.
        </p>
      </section>

      <section className="space-y-2.5">
        <h2 className="text-lg font-bold text-foreground">9. Account Termination &amp; Contact</h2>
        <p>
          You may stop using the platform or request workspace closure anytime by contacting{" "}
          <a
            href={`mailto:${SITE_CONFIG.contactEmail}`}
            className="font-semibold text-gold-700 underline"
          >
            {SITE_CONFIG.contactEmail}
          </a>
          . We may suspend or terminate access in cases of unlawful activity, attempted unauthorized
          cross-workspace access, security abuse, or material breach of these terms.{" "}
          <span className="font-medium text-foreground">
            [Counsel Review Placeholder: Define termination notice periods, post-termination data
            export window, governing law, and dispute resolution forum (e.g., UAE / DIFC courts).]
          </span>{" "}
          Also review our{" "}
          <Link href="/disclaimer" className="font-semibold text-gold-700 underline">
            Regulatory Disclaimer
          </Link>
          .
        </p>
      </section>
    </LegalDocumentLayout>
  );
}
