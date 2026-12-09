import type { Metadata } from "next";
import Link from "next/link";
import { LegalDocumentLayout } from "@/components/templates/legal-document-layout";
import { SITE_CONFIG } from "@/lib/config";
import { buildPageMetadata } from "@/lib/seo";

export const metadata: Metadata = buildPageMetadata({
  title: "Privacy Policy (Draft)",
  description:
    "Review how Dubai BizNavigator handles information collection, usage, third-party services, retention, security practices, user rights under UAE PDPL, and privacy inquiries.",
  path: "/privacy",
});

export default function PrivacyPage() {
  return (
    <LegalDocumentLayout
      badgeLabel="Legal & Privacy"
      title="Privacy Policy"
      lastUpdated="Draft Effective Date: December 2026"
      currentPath="/privacy"
      counselNotice="[Counsel Review Placeholder] Legal entity name ([LEGAL_ENTITY_NAME]), registered UAE address ([REGISTERED_OFFICE_ADDRESS]), corporate registration number ([LICENSE_NUMBER]), appointed Data Protection Officer details, lawful bases, retention schedules, and international transfer mechanisms must be reviewed and finalized by qualified UAE legal counsel prior to general commercial availability."
    >
      <section className="space-y-2.5">
        <h2 className="text-lg font-bold text-foreground">1. Information Collected</h2>
        <p>
          Depending on how you interact with Dubai BizNavigator, we may process the following
          categories of information:
        </p>
        <ul className="list-disc space-y-1.5 pl-5">
          <li>
            <strong>Website Inquiries &amp; Onboarding Requests:</strong> Full name, work email,
            country of residence, optional nationality, phone number with country code, business
            type, industry, current business stage, preferred contact method, and brief business
            notes submitted voluntarily via our forms.
          </li>
          <li>
            <strong>Authenticated Workspace Information (Application):</strong> Organization profile
            inputs, planned business activities, ownership structure inputs, workspace tasks, and
            documents you choose to upload inside the setup application. Please do not submit
            passport numbers, Emirates IDs, or banking credentials in public marketing website
            forms.
          </li>
          <li>
            <strong>Technical &amp; Operational Records:</strong> Essential server request logs for
            spam/rate-limit protection and optional PII-free interaction telemetry strictly if
            enabled via your{" "}
            <Link href="/cookies" className="font-semibold text-gold-700 underline">
              Cookie &amp; Storage Preferences
            </Link>
            .
          </li>
        </ul>
      </section>

      <section className="space-y-2.5">
        <h2 className="text-lg font-bold text-foreground">2. Why Information Is Collected</h2>
        <p>
          Information is collected only where necessary to operate and improve the service: to
          respond to setup or partnership inquiries, generate tailored Dubai Mainland and Free Zone
          comparisons, organize registration and banking preparation packs inside your workspace,
          prevent form abuse, and maintain audit accountability around human approval checkpoints.
        </p>
      </section>

      <section className="space-y-2.5">
        <h2 className="text-lg font-bold text-foreground">3. How Information Is Used</h2>
        <p>
          Your inputs are used strictly to structure your business profile, coordinate specialized
          research and document preparation workflows inside an isolated organization workspace, and
          communicate with you upon request. Automatic identifier masking screens sensitive personal
          identifiers (such as passport numbers, Emirates IDs, and IBANs) from operational traces,
          and customer files are excluded from training public AI models.
        </p>
      </section>

      <section className="space-y-2.5">
        <h2 className="text-lg font-bold text-foreground">4. Information Sharing</h2>
        <p>
          Dubai BizNavigator does not sell personal information. Information is shared only: (a)
          when you explicitly export packages or direct your own disclosures to authorities, banks,
          or advisors; (b) with vetted infrastructure processors bound by confidentiality
          instructions; or (c) when strictly required to comply with applicable law or protect
          against fraud.
        </p>
      </section>

      <section className="space-y-2.5">
        <h2 className="text-lg font-bold text-foreground">5. Third-Party Services</h2>
        <p>
          Operating the platform relies on third-party infrastructure such as cloud hosting, email
          or CRM webhook delivery endpoints, official regulatory search queries (sending neutral
          topic keywords without identity records), and enterprise AI model providers.{" "}
          <span className="font-medium text-foreground">
            [Counsel Review Placeholder: Attach finalized sub-processor schedule, hosting region
            disclosures, and cross-border transfer safeguards aligned with UAE Federal Decree-Law
            No. 45 of 2021 (PDPL) and applicable international regimes.]
          </span>
        </p>
      </section>

      <section className="space-y-2.5">
        <h2 className="text-lg font-bold text-foreground">6. Data Retention</h2>
        <p>
          <span className="font-medium text-foreground">
            [Counsel Review Placeholder: Define specific retention timelines for marketing
            inquiries, active workspace records, audit logs, and deleted-account backup expiry.]
          </span>{" "}
          In general, inquiry and workspace information is kept only for as long as needed to
          fulfill requested preparation workflows, maintain security logs, or satisfy applicable
          legal obligations, and may be deleted earlier upon verified user request where legally
          permitted.
        </p>
      </section>

      <section className="space-y-2.5">
        <h2 className="text-lg font-bold text-foreground">7. Security Practices</h2>
        <p>
          We employ organization-level workspace isolation, role-based access controls, encrypted
          transport and storage controls, automatic sensitive-identifier masking, and rate-limited
          public intake forms. While we engineer safeguards responsibly, no internet transmission or
          electronic storage environment can guarantee absolute security, and we do not claim
          unverified third-party security certifications. Learn more on our{" "}
          <Link href="/security" className="font-semibold text-gold-700 underline">
            Trust, Security &amp; Governance page
          </Link>
          .
        </p>
      </section>

      <section className="space-y-2.5">
        <h2 className="text-lg font-bold text-foreground">8. User Rights</h2>
        <p>
          Subject to applicable law — including the UAE Personal Data Protection Law (Federal
          Decree-Law No. 45 of 2021) and, where applicable based on visitor jurisdiction, European
          or UK data protection frameworks — you may request access to, correction of, restriction
          of, portability of, or erasure of your personal information, or withdraw consent where
          processing relies on consent.{" "}
          <span className="font-medium text-foreground">
            [Counsel Review Placeholder: Specify identity-verification steps, response SLAs, and
            competent supervisory authority details.]
          </span>
        </p>
      </section>

      <section className="space-y-2.5">
        <h2 className="text-lg font-bold text-foreground">9. Contact Information</h2>
        <p>
          For privacy questions or data rights requests, email{" "}
          <a
            href={`mailto:${SITE_CONFIG.contactEmail}`}
            className="font-semibold text-gold-700 underline"
          >
            {SITE_CONFIG.contactEmail}
          </a>
          .{" "}
          <span className="font-medium text-foreground">
            [Counsel Review Placeholder: Insert legal entity name, registered UAE postal address,
            and Data Protection Officer contact channel.]
          </span>
        </p>
      </section>
    </LegalDocumentLayout>
  );
}
