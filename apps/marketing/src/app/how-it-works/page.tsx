import type { Metadata } from "next";
import { CheckCircle2, Clock, ExternalLink, Lock, ShieldCheck } from "lucide-react";
import { EightStepTimeline } from "@/components/marketing/eight-step-timeline";
import { FaqAccordion } from "@/components/marketing/faq-accordion";
import { JourneyDashboardPreview } from "@/components/marketing/journey-dashboard-preview";
import { FinalCtaSection } from "@/components/sections/final-cta-section";
import { PageHero } from "@/components/templates/page-hero";
import { RelatedRoutesSection } from "@/components/templates/related-routes-section";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { SectionHeader } from "@/components/ui/section-header";
import { CURRENT_VS_ROADMAP } from "@/data/platform";
import { buildPageMetadata } from "@/lib/seo";

export const metadata: Metadata = buildPageMetadata({
  title: "How It Works | Dubai Company Registration Process",
  description:
    "Walk through the 8-step Dubai business setup journey — from sharing your business idea to licensing strategy, regulatory research, documentation, banking readiness, and human approval.",
  path: "/how-it-works",
  keywords: [
    "Dubai company registration process",
    "starting a business in Dubai",
    "setting up a company in the UAE",
  ],
});

export default function HowItWorksPage() {
  return (
    <>
      <PageHero
        eyebrow="Complete 8-Step Customer Journey"
        title="Understand what happens from your first idea to establishment readiness"
        description="See exactly what you provide, how coordinated AI specialists work behind the scenes, what outputs you receive at each step, and where your explicit approval controls every decision."
        primaryCta={{ label: "Start Your Business Journey", href: "/start" }}
        secondaryCta={{ label: "See How AI Agents Work", href: "/ai-agents" }}
        analyticsEvent="how_it_works_cta_click"
        analyticsSource="how_it_works_hero"
      />

      {/* Interactive Expandable 8-Step Timeline */}
      <section className="border-b border-border py-16 sm:py-24">
        <div className="mx-auto max-w-6xl space-y-10 px-5 sm:px-6 lg:px-8">
          <SectionHeader
            eyebrow="Interactive Timeline"
            title="Step-by-step from business idea to ongoing tracking"
            description="Expand any stage below to inspect what you do, what the platform does, which AI agent collaborates, and an illustrative example output."
          />
          <EightStepTimeline />
        </div>
      </section>

      {/* Step 3 Illustrative Comparison Example Spotlight */}
      <section className="border-b border-border bg-card py-16 sm:py-24">
        <div className="mx-auto max-w-7xl space-y-10 px-5 sm:px-6 lg:px-8">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <SectionHeader
              eyebrow="Step 3 Spotlight • Illustrative Example"
              title="How Mainland vs. Free Zone pathways are compared"
              description="An illustrative example for a fictional venture (Meridian Cloud Advisory Demo) showing how trade-offs and fee categories are separated cleanly before Checkpoint 1."
            />
            <Badge variant="accent" className="font-mono text-[11px] uppercase">
              Example Comparison Only
            </Badge>
          </div>

          <div className="grid gap-6 md:grid-cols-2">
            <Card className="border-teal-700/35 bg-background/60">
              <CardHeader>
                <div className="flex items-center justify-between gap-2">
                  <Badge variant="emerald">Illustrative Example Fit</Badge>
                  <span className="font-mono text-xs text-muted-foreground">Dubai Free Zone</span>
                </div>
                <CardTitle className="pt-2 text-xl">
                  Dubai Internet City (Free Zone Example)
                </CardTitle>
                <CardDescription>
                  Tailored example for an international B2B software consultancy starting with 4
                  visas and flexi-desk premises.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-3 text-sm text-slate-700">
                <p>&bull; 100% foreign ownership under Free Zone authority framework.</p>
                <p>
                  &bull; Flexible desk/office progression without upfront physical Ejari commitment.
                </p>
                <p>&bull; Direct onshore UAE trading requires a local distributor or DET permit.</p>
                <div className="rounded-xl border border-border bg-card p-3.5 text-xs space-y-1">
                  <p className="font-semibold text-foreground">
                    Separated Cost Attribution (Demo):
                  </p>
                  <p className="text-muted-foreground">
                    Official Authority Licence Fees vs. Visa &amp; Office Estimates listed
                    separately.
                  </p>
                </div>
                <a
                  href="https://dic.ae/"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1.5 text-xs font-semibold text-gold-700 underline underline-offset-4 hover:text-navy-900"
                >
                  Official Source: Dubai Internet City (dic.ae)
                  <ExternalLink className="h-3 w-3" aria-hidden="true" />
                </a>
              </CardContent>
            </Card>

            <Card className="border-border bg-background/60">
              <CardHeader>
                <div className="flex items-center justify-between gap-2">
                  <Badge variant="default">Alternative Track</Badge>
                  <span className="font-mono text-xs text-muted-foreground">Dubai Mainland</span>
                </div>
                <CardTitle className="pt-2 text-xl">
                  Dubai Mainland — DET Standard LLC (Example)
                </CardTitle>
                <CardDescription>
                  Better suited if serving onshore UAE consumers directly, bidding on UAE tenders,
                  or leasing commercial office space immediately.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-3 text-sm text-slate-700">
                <p>&bull; 100% foreign ownership permitted across most commercial activities.</p>
                <p>&bull; Unrestricted onshore UAE trading across emirates.</p>
                <p>&bull; Requires Ejari commercial premises (unless eligible Instant Licence).</p>
                <div className="rounded-xl border border-border bg-card p-3.5 text-xs space-y-1">
                  <p className="font-semibold text-foreground">
                    Separated Cost Attribution (Demo):
                  </p>
                  <p className="text-muted-foreground">
                    DET registration charges shown separately from Ejari lease and notary estimates.
                  </p>
                </div>
                <a
                  href="https://www.dubaidet.gov.ae/en/licences-and-permits/business-licensing"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1.5 text-xs font-semibold text-gold-700 underline underline-offset-4 hover:text-navy-900"
                >
                  Official Source: Dubai DET Business Licensing
                  <ExternalLink className="h-3 w-3" aria-hidden="true" />
                </a>
              </CardContent>
            </Card>
          </div>
        </div>
      </section>

      {/* Step 8 Business Establishment Dashboard */}
      <section className="border-b border-border py-16 sm:py-24">
        <div className="mx-auto max-w-7xl space-y-10 px-5 sm:px-6 lg:px-8">
          <SectionHeader
            eyebrow="Step 8 Spotlight • Dashboard View"
            title="Track tasks, documents, recommendations, and approvals in one dashboard"
            description="After setup begins, your workspace brings completed work, pending founder actions, generated dossiers, approval prompts, and compliance dates together."
          />

          <JourneyDashboardPreview />

          <Alert variant="default" className="text-xs leading-relaxed">
            <strong className="font-semibold">Clear Integration &amp; Execution Scope:</strong>{" "}
            Steps inside Dubai BizNavigator prepare structured dossiers and compliance plans for
            your review — they do not automatically file registrations or submit live bank
            applications. Third-party UAE authorities and corporate banks are not directly
            integrated for automated execution, and official fees are always paid by you directly on
            authority portals.
          </Alert>
        </div>
      </section>

      {/* Transparent Capabilities vs. Boundaries */}
      <section className="border-b border-border bg-card py-16 sm:py-24">
        <div className="mx-auto max-w-7xl space-y-10 px-5 sm:px-6 lg:px-8">
          <SectionHeader
            eyebrow="Transparency"
            title="What is automated inside the workspace vs. what stays human-led"
            description="Clear boundaries between preparation intelligence inside Dubai BizNavigator and external filings or regulated advisory actions."
          />

          <div className="grid gap-6 md:grid-cols-2">
            <Card className="border-teal-700/25">
              <CardHeader>
                <Badge variant="emerald" className="w-fit">
                  <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
                  Prepared Inside Your Workspace
                </Badge>
                <CardTitle className="pt-2">Guided preparation &amp; tracking</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                {CURRENT_VS_ROADMAP.availableNow.map((item) => (
                  <div key={item} className="flex items-start gap-2.5 text-sm text-slate-700">
                    <CheckCircle2
                      className="mt-0.5 h-4 w-4 shrink-0 text-teal-700"
                      aria-hidden="true"
                    />
                    <span>{item}</span>
                  </div>
                ))}
              </CardContent>
            </Card>

            <Card className="border-gold-500/35">
              <CardHeader>
                <Badge variant="accent" className="w-fit">
                  <Clock className="h-3.5 w-3.5" aria-hidden="true" />
                  External Authorities &amp; Advisory Boundaries
                </Badge>
                <CardTitle className="pt-2">Manual portal filings &amp; bank discretion</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                {CURRENT_VS_ROADMAP.roadmapAndBoundaries.map((item) => (
                  <div key={item} className="flex items-start gap-2.5 text-sm text-slate-700">
                    <Lock className="mt-0.5 h-4 w-4 shrink-0 text-gold-700" aria-hidden="true" />
                    <span>{item}</span>
                  </div>
                ))}
              </CardContent>
            </Card>
          </div>
        </div>
      </section>

      {/* FAQs */}
      <section className="border-b border-border py-16 sm:py-24">
        <div className="mx-auto max-w-4xl space-y-10 px-5 sm:px-6 lg:px-8">
          <SectionHeader
            eyebrow="FAQ"
            title="Questions about how the workflow operates"
            align="center"
          />
          <FaqAccordion />
        </div>
      </section>

      <RelatedRoutesSection
        items={[
          {
            title: "Meet Your AI Setup Team",
            description:
              "Inspect each specialist agent's responsibilities, inputs, outputs, and collaboration model.",
            href: "/ai-agents",
            linkLabel: "Explore AI Agents",
          },
          {
            title: "Explore Dubai Business Setup",
            description:
              "Review Mainland vs. Free Zone licensing, activities, ownership, documentation, and UAE compliance.",
            href: "/business-setup",
            linkLabel: "Explore Business Setup",
          },
          {
            title: "Browse Setup Guides & Explainers",
            description:
              "Read practical orientation articles on banking KYB prep, tax thresholds, and checklists.",
            href: "/resources",
            linkLabel: "Visit Resources",
          },
        ]}
      />

      <FinalCtaSection analyticsEvent="how_it_works_cta_click" source="how_it_works_final" />
    </>
  );
}
