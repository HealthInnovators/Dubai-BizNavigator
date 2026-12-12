import type { Metadata } from "next";
import Link from "next/link";
import {
  Briefcase,
  Building2,
  ExternalLink,
  FileSpreadsheet,
  FileText,
  Landmark,
  Scale,
  Users,
} from "lucide-react";
import { CtaBanner } from "@/components/marketing/cta-banner";
import { PathwayExplorer } from "@/components/marketing/pathway-explorer";
import { PageHero } from "@/components/templates/page-hero";
import { RelatedRoutesSection } from "@/components/templates/related-routes-section";
import { Alert } from "@/components/ui/alert";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { SectionHeader } from "@/components/ui/section-header";
import { OFFICIAL_UAE_SOURCES } from "@/data/platform";
import { buildPageMetadata } from "@/lib/seo";

export const metadata: Metadata = buildPageMetadata({
  title: "Business Setup in Dubai | Mainland vs. Free Zone Guide",
  description:
    "Educational overview of company formation in Dubai covering Dubai Mainland versus Free Zone pathways, business activities, license requirements, documentation, banking readiness, and UAE compliance.",
  path: "/business-setup",
  keywords: [
    "Dubai Mainland versus Free Zone",
    "Dubai business license requirements",
    "company formation in Dubai",
    "setting up a company in the UAE",
  ],
});

const EDUCATIONAL_TOPICS = [
  {
    icon: Building2,
    title: "Mainland vs. Free Zone",
    summary:
      "Mainland structures (licensed via Dubai DET) allow direct onshore UAE trading and government contracting, while Free Zones cluster international SaaS, trade, e-commerce, and financial ventures with flexi-desk or dedicated space options.",
  },
  {
    icon: Briefcase,
    title: "Business Activities",
    summary:
      "Every Dubai company is licensed around approved commercial, professional, or industrial activities. Picking accurate primary and secondary activities prevents costly amendments or bank onboarding mismatches later.",
  },
  {
    icon: Scale,
    title: "Licensing Considerations",
    summary:
      "Some sectors require external regulator clearances beyond the registrar (such as financial services, healthcare, education, or virtual assets). Eligible Mainland commercial activities may qualify for an Instant Licence.",
  },
  {
    icon: Users,
    title: "Ownership & Establishment",
    summary:
      "100% foreign ownership is available across most Mainland and Free Zone commercial activities (subject to restricted strategic activities). Structures differ across sole establishments, LLCs, FZCOs, and foreign branches.",
  },
  {
    icon: FileText,
    title: "Documentation",
    summary:
      "Core setup requires verified passport records, ranked trade name candidates, initial approval applications, Memorandum of Association (MOA) inputs, Ultimate Beneficial Owner (UBO) declarations, and office lease/Ejari or flexi agreements.",
  },
  {
    icon: Landmark,
    title: "Banking Readiness",
    summary:
      "UAE corporate banks evaluate business plans, source-of-funds provenance, key customer/supplier geographies, and realistic Year 1 projections. Organized KYB files reduce avoidable follow-up delays.",
  },
];

const COMPLIANCE_DOMAINS = [
  {
    title: "UAE Corporate Tax",
    summary:
      "Evaluates standard 9% Corporate Tax rules above AED 375,000 taxable income, Small Business Relief eligibility, and strict Qualifying Free Zone Person (QFZP) conditions — never assuming Free Zone status automatically equals 0% tax.",
  },
  {
    title: "Value Added Tax (VAT)",
    summary:
      "Tracks the mandatory AED 375,000 and voluntary AED 187,500 taxable supplies registration thresholds and recurring FTA filing intervals.",
  },
  {
    title: "UBO & Corporate Registers",
    summary:
      "Organizes Ultimate Beneficial Ownership (UBO) declarations aligned with UAE Cabinet Resolution No. 109 of 2023 and Ministry of Economy register updates.",
  },
  {
    title: "AML / KYC & Substance Scope",
    summary:
      "Flags sector-specific Anti-Money Laundering duties and checks Economic Substance scope based on current official Cabinet guidance.",
  },
];

export default function BusinessSetupPage() {
  return (
    <>
      <PageHero
        eyebrow="Educational Guide • Dubai Business Setup"
        title="Navigate Dubai Mainland, Free Zones, banking & compliance in one view"
        description="Built for international founders, remote-first startups, investors, and expanding SMEs evaluating the right UAE corporate structure — grounded in official UAE portals."
        primaryCta={{ label: "Start Your Business Journey", href: "/start" }}
        secondaryCta={{ label: "Explore Setup Resources", href: "/resources" }}
      />

      <section className="border-b border-border py-16 sm:py-24">
        <div className="mx-auto max-w-7xl space-y-10 px-5 sm:px-6 lg:px-8">
          <SectionHeader
            eyebrow="Interactive Pathway Explorer"
            title="Compare Mainland and Free Zone fit across your operating profile"
            description="Test how customer location, business focus, visa headcount, and office needs align with Dubai setup structures."
          />
          <PathwayExplorer />
        </div>
      </section>

      <section className="border-b border-border bg-card py-16 sm:py-24">
        <div className="mx-auto max-w-7xl space-y-12 px-5 sm:px-6 lg:px-8">
          <SectionHeader
            eyebrow="Key Establishment Dimensions"
            title="Core considerations when planning your Dubai entity"
            description="Understand the interconnected pieces that shape company setup — from picking business activities to banking and statutory compliance."
          />

          <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
            {EDUCATIONAL_TOPICS.map((topic) => {
              const Icon = topic.icon;
              return (
                <Card key={topic.title} className="bg-background/50">
                  <CardHeader>
                    <div className="mb-2 flex h-10 w-10 items-center justify-center rounded-xl border border-gold-500/30 bg-gold-100 text-gold-700">
                      <Icon className="h-5 w-5" aria-hidden="true" />
                    </div>
                    <CardTitle className="text-lg">{topic.title}</CardTitle>
                    <CardDescription className="text-sm leading-relaxed text-slate-700">
                      {topic.summary}
                    </CardDescription>
                  </CardHeader>
                </Card>
              );
            })}
          </div>

          <Alert variant="default" className="text-xs leading-relaxed">
            <strong className="font-semibold">Educational Information Only:</strong> Summaries on
            this page provide structured orientation and do not replace formal UAE legal or tax
            advice. Inside a BizNavigator workspace, rules are cross-checked against official UAE
            authority sources prior to any user decision.{" "}
            <Link href="/disclaimer" className="font-semibold text-gold-700 underline">
              Read disclaimer
            </Link>
            .
          </Alert>
        </div>
      </section>

      <section className="border-b border-border py-16 sm:py-24">
        <div className="mx-auto max-w-7xl space-y-12 px-5 sm:px-6 lg:px-8">
          <SectionHeader
            eyebrow="Compliance Considerations"
            title="Ongoing UAE regulatory domains to plan early"
            description="Assessments reference primary UAE Federal Tax Authority and Ministry of Economy portals and should be reviewed alongside qualified UAE tax or legal advisors."
          />

          <div className="grid gap-5 md:grid-cols-2">
            {COMPLIANCE_DOMAINS.map((domain) => (
              <Card key={domain.title}>
                <CardHeader>
                  <div className="flex items-center gap-2">
                    <FileSpreadsheet className="h-4 w-4 text-gold-700" aria-hidden="true" />
                    <CardTitle className="text-lg">{domain.title}</CardTitle>
                  </div>
                  <CardDescription className="text-sm leading-relaxed">
                    {domain.summary}
                  </CardDescription>
                </CardHeader>
              </Card>
            ))}
          </div>

          <div className="rounded-2xl border border-border bg-card p-6 sm:p-8">
            <h3 className="text-base font-semibold text-foreground">
              Official UAE Reference Portals
            </h3>
            <p className="mt-1 text-sm text-muted-foreground">
              Verify primary licensing, tax, and commercial legislation directly with UAE
              authorities:
            </p>
            <div className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {OFFICIAL_UAE_SOURCES.map((source) => (
                <a
                  key={source.url}
                  href={source.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="rounded-xl border border-border bg-background p-3.5 transition-colors hover:border-gold-500/60"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold text-foreground">{source.name}</span>
                    <ExternalLink
                      className="h-3.5 w-3.5 shrink-0 text-gold-700"
                      aria-hidden="true"
                    />
                  </div>
                  <p className="mt-1 text-[11px] text-muted-foreground">{source.scope}</p>
                </a>
              ))}
            </div>
          </div>
        </div>
      </section>

      <RelatedRoutesSection
        items={[
          {
            title: "Walk Through the 8-Step Setup Journey",
            description:
              "See how your business profile moves through licensing analysis, approvals, documents, and banking readiness.",
            href: "/how-it-works",
            linkLabel: "Explore How It Works",
          },
          {
            title: "Explore Platform Capabilities",
            description: "Inspect the seven modules inside the Dubai BizNavigator application.",
            href: "/platform",
            linkLabel: "View Platform",
          },
          {
            title: "Read Focused Guides & FAQs",
            description:
              "Access practical guides on banking KYB prep, tax thresholds, and pre-intake checklists.",
            href: "/resources",
            linkLabel: "Visit Resources",
          },
        ]}
      />

      <CtaBanner />
    </>
  );
}
