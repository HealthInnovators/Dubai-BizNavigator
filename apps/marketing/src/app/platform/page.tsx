import type { Metadata } from "next";
import {
  CheckCircle2,
  Clock,
  Compass,
  FileCheck2,
  Landmark,
  Layers,
  Lock,
  Scale,
  ShieldCheck,
} from "lucide-react";
import { CtaBanner } from "@/components/marketing/cta-banner";
import { ProductMockupSuite } from "@/components/marketing/product-mockup-suite";
import { PageHero } from "@/components/templates/page-hero";
import { RelatedRoutesSection } from "@/components/templates/related-routes-section";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { SectionHeader } from "@/components/ui/section-header";
import { CURRENT_VS_ROADMAP, PLATFORM_CAPABILITIES } from "@/data/platform";
import { buildPageMetadata } from "@/lib/seo";

export const metadata: Metadata = buildPageMetadata({
  title: "Platform Capabilities for Dubai Business Setup",
  description:
    "Explore the core capabilities inside Dubai BizNavigator: setup intelligence, licensing strategy, regulatory research, document preparation, banking readiness, compliance monitoring, and journey tracking.",
  path: "/platform",
  keywords: [
    "Dubai business setup guidance",
    "Dubai company registration workflow",
    "Dubai business license planning",
    "UAE corporate banking readiness",
  ],
});

const MODULE_ICONS = [Layers, Compass, Scale, FileCheck2, Landmark, ShieldCheck, CheckCircle2];

export default function PlatformPage() {
  return (
    <>
      <PageHero
        eyebrow="Platform Architecture & Capabilities"
        title="One structured platform from setup strategy to compliance tracking"
        description="Every module inside Dubai BizNavigator connects your venture profile, official UAE rules, document preparation, banking readiness, and post-launch reminders in a single workspace."
        primaryCta={{ label: "Start Your Business Journey", href: "/start" }}
        secondaryCta={{ label: "Explore How It Works", href: "/how-it-works" }}
      />

      <section className="border-b border-border bg-card py-16 sm:py-24">
        <div className="mx-auto max-w-7xl space-y-10 px-5 sm:px-6 lg:px-8">
          <SectionHeader
            eyebrow="Interactive Workspace Showcase"
            title="Inspect every platform surface in action"
            description="Switch across all seven workspace screens below — populated with clearly labeled illustrative demo data."
          />
          <ProductMockupSuite />
        </div>
      </section>

      <section className="border-b border-border py-16 sm:py-24">
        <div className="mx-auto max-w-7xl space-y-12 px-5 sm:px-6 lg:px-8">
          <SectionHeader
            eyebrow="Core Platform Modules"
            title="Seven connected capabilities built for founders and expansion teams"
            description="Only capabilities implemented and verified in the current platform release are presented below."
          />

          <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
            {PLATFORM_CAPABILITIES.map((mod, idx) => {
              const Icon = MODULE_ICONS[idx] ?? Compass;
              return (
                <Card key={mod.id} className="flex flex-col justify-between bg-card">
                  <CardHeader>
                    <div className="mb-2 flex h-10 w-10 items-center justify-center rounded-xl border border-gold-500/30 bg-gold-100 text-gold-700">
                      <Icon className="h-5 w-5" aria-hidden="true" />
                    </div>
                    <p className="font-mono text-[11px] uppercase tracking-wider text-gold-700">
                      {mod.category}
                    </p>
                    <CardTitle className="text-lg">{mod.title}</CardTitle>
                    <CardDescription>{mod.summary}</CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-2 border-t border-border/70 pt-4">
                    {mod.details.map((detail) => (
                      <div key={detail} className="flex items-start gap-2 text-xs text-slate-700">
                        <CheckCircle2
                          className="mt-0.5 h-3.5 w-3.5 shrink-0 text-teal-700"
                          aria-hidden="true"
                        />
                        <span>{detail}</span>
                      </div>
                    ))}
                  </CardContent>
                </Card>
              );
            })}
          </div>
        </div>
      </section>

      <section className="border-b border-border bg-card py-16 sm:py-24">
        <div className="mx-auto max-w-7xl space-y-10 px-5 sm:px-6 lg:px-8">
          <SectionHeader
            eyebrow="Current Scope & Boundaries"
            title="What is live inside your workspace today vs. future partner roadmap"
            description="We clearly separate preparation workflows available today from actions that remain manual, sandboxed, or governed by qualified external advisors."
          />

          <div className="grid gap-6 md:grid-cols-2">
            <Card className="border-teal-700/25">
              <CardHeader>
                <Badge variant="emerald" className="w-fit">
                  <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
                  Supported Today
                </Badge>
                <CardTitle className="pt-2">Core workspace capabilities</CardTitle>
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
                  Roadmap &amp; Deliberate Boundaries
                </Badge>
                <CardTitle className="pt-2">External portals &amp; advisory scope</CardTitle>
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

      <RelatedRoutesSection
        items={[
          {
            title: "See How Agents Collaborate",
            description:
              "Understand the orchestrator and five specialists driving research, paperwork, banking readiness, and quality review.",
            href: "/ai-agents",
            linkLabel: "Explore AI Agents",
          },
          {
            title: "Walk Through the 8-Step Journey",
            description:
              "Follow how founders move from an initial business idea to bank-ready documentation and compliance tracking.",
            href: "/how-it-works",
            linkLabel: "Explore How It Works",
          },
          {
            title: "Review Security & Data Protection",
            description:
              "Examine how workspaces isolate company documents, mask sensitive IDs, and enforce human checkpoints.",
            href: "/security",
            linkLabel: "Security & Governance",
          },
        ]}
      />

      <CtaBanner />
    </>
  );
}
