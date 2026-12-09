import type { Metadata } from "next";
import { CheckCircle2, FileCheck2, Lock, ShieldCheck, UserCheck } from "lucide-react";
import { CtaBanner } from "@/components/marketing/cta-banner";
import { IdeaToSetupFlow } from "@/components/marketing/idea-to-setup-flow";
import { InteractiveAgentArchitecture } from "@/components/marketing/interactive-agent-architecture";
import { TechnicalCredibilitySection } from "@/components/marketing/technical-credibility-section";
import { PageHero } from "@/components/templates/page-hero";
import { RelatedRoutesSection } from "@/components/templates/related-routes-section";
import { Badge } from "@/components/ui/badge";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { SectionHeader } from "@/components/ui/section-header";
import { buildPageMetadata } from "@/lib/seo";

export const metadata: Metadata = buildPageMetadata({
  title: "Meet Your AI-Powered Business Setup Team",
  description:
    "Explore how specialized AI agents coordinate Mainland vs. Free Zone licensing strategy, official UAE regulatory research, document preparation, banking readiness, and quality review under your control.",
  path: "/ai-agents",
  keywords: [
    "business setup guidance in Dubai",
    "Dubai licensing guidance",
    "company formation in Dubai",
  ],
});

const CONTROL_PILLARS = [
  {
    icon: UserCheck,
    title: "Checkpoint 1: Jurisdiction Lock",
    summary:
      "Execution pauses after pathway comparison so you inspect official citations and explicitly confirm your target jurisdiction before form preparation begins.",
  },
  {
    icon: FileCheck2,
    title: "Checkpoint 2: Pre-Export Sign-Off",
    summary:
      "Before registration or banking dossiers can be exported, you review the Compliance Auditor summary and confirm every detail is accurate.",
  },
  {
    icon: Lock,
    title: "Automated Submissions & Payments Blocked",
    summary:
      "The platform prepares clean filing packages and checklists while ensuring government portal uploads and official fee payments remain strictly under your control.",
  },
  {
    icon: ShieldCheck,
    title: "Outcomes & Evidence — Never Guesswork",
    summary:
      "Every milestone shows verifiable portal references, clear missing-field prompts, and structured actions rather than opaque text or fabricated data.",
  },
];

export default function AiAgentsPage() {
  return (
    <>
      <PageHero
        eyebrow="Multi-Agent AI Platform"
        title="Meet Your AI-Powered Business Setup Team."
        description="Specialized AI agents work together to research, recommend, prepare, and coordinate your Dubai business establishment journey."
        primaryCta={{ label: "Start Your Business Journey", href: "/start" }}
        secondaryCta={{ label: "See How It Works", href: "/how-it-works" }}
      />

      {/* Interactive Visual Architecture & Click-to-Inspect Agent Details */}
      <section className="border-b border-border py-16 sm:py-24">
        <div className="mx-auto max-w-7xl space-y-12 px-5 sm:px-6 lg:px-8">
          <SectionHeader
            eyebrow="Visual Architecture"
            title="One central orchestrator coordinating five dedicated specialists"
            description="Instead of one overloaded chat window, each specialist handles a clearly scoped domain and collaborates through structured workspace handoffs. Click any agent below to examine its responsibilities, inputs, and outputs."
          />

          <InteractiveAgentArchitecture />
        </div>
      </section>

      {/* Interactive Business Idea -> Setup Journey Flow */}
      <section className="border-b border-border bg-card py-16 sm:py-24">
        <div className="mx-auto max-w-7xl space-y-10 px-5 sm:px-6 lg:px-8">
          <SectionHeader
            eyebrow="Workflow in Action"
            title="How a founder's business idea moves across the agents"
            description="Follow each step from initial business concept through research, independent quality review, and Founder Approval — grounded in outcomes, evidence, and explicit checkpoints."
          />

          <IdeaToSetupFlow />
        </div>
      </section>

      {/* Human-in-the-Loop Governance Section */}
      <section className="border-b border-border py-16 sm:py-24">
        <div className="mx-auto max-w-7xl space-y-12 px-5 sm:px-6 lg:px-8">
          <div className="max-w-3xl space-y-4">
            <Badge variant="emerald">Human-in-the-Loop Governance</Badge>
            <h2 className="text-3xl font-bold tracking-tight text-foreground sm:text-4xl">
              AI Does the Work. You Stay in Control.
            </h2>
            <p className="text-base leading-relaxed text-muted-foreground sm:text-lg">
              Coordinated AI accelerates research, comparisons, and paperwork organization — but
              consequential business decisions and external filings always require explicit human
              approval.
            </p>
          </div>

          <div className="grid gap-6 md:grid-cols-2">
            {CONTROL_PILLARS.map((item) => {
              const Icon = item.icon;
              return (
                <Card key={item.title} className="bg-card">
                  <CardHeader>
                    <div className="mb-2 flex h-10 w-10 items-center justify-center rounded-xl border border-teal-700/20 bg-teal-100 text-teal-700">
                      <Icon className="h-5 w-5" aria-hidden="true" />
                    </div>
                    <CardTitle className="text-lg">{item.title}</CardTitle>
                    <CardDescription className="text-sm leading-relaxed text-slate-700">
                      {item.summary}
                    </CardDescription>
                  </CardHeader>
                </Card>
              );
            })}
          </div>

          <div className="rounded-2xl border border-gold-500/35 bg-gold-100 p-5 sm:p-6">
            <p className="flex items-start gap-2.5 text-sm leading-relaxed text-navy-900">
              <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-teal-700" aria-hidden="true" />
              <span>
                <strong className="font-semibold">
                  Clear Execution Without Hidden Complexity:
                </strong>{" "}
                Your workspace surfaces verified outcomes, supporting official links, missing
                document flags, and checkpoint prompts cleanly — without cluttering your decisions
                with raw technical diagnostics.
              </span>
            </p>
          </div>
        </div>
      </section>

      {/* Optional Secondary Technical Overview */}
      <section className="border-b border-border bg-secondary/40 py-12 sm:py-16">
        <div className="mx-auto max-w-7xl space-y-4 px-5 sm:px-6 lg:px-8">
          <TechnicalCredibilitySection />
        </div>
      </section>

      <RelatedRoutesSection
        items={[
          {
            title: "Explore Platform Capabilities",
            description:
              "Inspect the seven platform modules and seven interactive demo workspace screens.",
            href: "/platform",
            linkLabel: "View Platform",
          },
          {
            title: "Walk Through All 8 Journey Steps",
            description:
              "See how business profile setup, licensing comparison, documents, and compliance connect end to end.",
            href: "/how-it-works",
            linkLabel: "See How It Works",
          },
          {
            title: "Review Security & Privacy",
            description:
              "Understand workspace isolation, sensitive-identifier protection, and UAE hosting options.",
            href: "/security",
            linkLabel: "Security & Governance",
          },
        ]}
      />

      <CtaBanner />
    </>
  );
}
