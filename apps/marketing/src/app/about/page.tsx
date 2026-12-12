import type { Metadata } from "next";
import { Compass, Eye, ShieldCheck, Target } from "lucide-react";
import { CtaBanner } from "@/components/marketing/cta-banner";
import { PageHero } from "@/components/templates/page-hero";
import { RelatedRoutesSection } from "@/components/templates/related-routes-section";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { SectionHeader } from "@/components/ui/section-header";
import { ABOUT_CONTENT } from "@/data/platform";
import { buildPageMetadata } from "@/lib/seo";

export const metadata: Metadata = buildPageMetadata({
  title: "About Us",
  description:
    "Learn about Dubai BizNavigator's mission, vision, product philosophy, and why the platform was created to bring clarity and human control to Dubai business establishment.",
  path: "/about",
});

export default function AboutPage() {
  return (
    <>
      <PageHero
        eyebrow="About Dubai BizNavigator"
        title="Bringing clarity, preparation, and human control to Dubai market entry"
        description="Built to help international founders, investors, and operating businesses navigate UAE establishment decisions with transparent research and structured workflows."
        primaryCta={{ label: "Start Your Business Journey", href: "/start" }}
        secondaryCta={{ label: "Talk to Our Team", href: "/contact" }}
      />

      <section className="border-b border-border py-16 sm:py-24">
        <div className="mx-auto max-w-7xl space-y-12 px-5 sm:px-6 lg:px-8">
          <SectionHeader
            eyebrow="Purpose & Direction"
            title="Why Dubai BizNavigator exists, our mission & vision"
            description="Built for international founders, investors, and advisors navigating Dubai company establishment."
          />

          <Card className="border-slate-300/80 bg-card shadow-sm">
            <CardHeader>
              <div className="mb-2 flex h-10 w-10 items-center justify-center rounded-xl border border-gold-500/30 bg-gold-100 text-gold-700">
                <Compass className="h-5 w-5" aria-hidden="true" />
              </div>
              <CardTitle className="text-2xl">Why Dubai BizNavigator Exists</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-base leading-relaxed text-slate-700">
                {ABOUT_CONTENT.whyItExists}
              </p>
            </CardContent>
          </Card>

          <div className="grid gap-6 md:grid-cols-2">
            <Card>
              <CardHeader>
                <div className="mb-2 flex h-10 w-10 items-center justify-center rounded-xl border border-gold-500/30 bg-gold-100 text-gold-700">
                  <Target className="h-5 w-5" aria-hidden="true" />
                </div>
                <CardTitle className="text-xl">Our Mission</CardTitle>
                <CardDescription className="pt-2 text-sm leading-relaxed text-slate-700">
                  {ABOUT_CONTENT.mission}
                </CardDescription>
              </CardHeader>
            </Card>

            <Card>
              <CardHeader>
                <div className="mb-2 flex h-10 w-10 items-center justify-center rounded-xl border border-gold-500/30 bg-gold-100 text-gold-700">
                  <Eye className="h-5 w-5" aria-hidden="true" />
                </div>
                <CardTitle className="text-xl">Our Vision</CardTitle>
                <CardDescription className="pt-2 text-sm leading-relaxed text-slate-700">
                  {ABOUT_CONTENT.vision}
                </CardDescription>
              </CardHeader>
            </Card>
          </div>
        </div>
      </section>

      <section className="border-b border-border bg-card py-16 sm:py-24">
        <div className="mx-auto max-w-7xl space-y-12 px-5 sm:px-6 lg:px-8">
          <SectionHeader
            eyebrow="Product Philosophy"
            title="Principles shaping every workflow inside the platform"
            description="Every design decision prioritizes accuracy, founder accountability, and practical execution over surface-level automation."
          />

          <div className="grid gap-6 md:grid-cols-2">
            {ABOUT_CONTENT.philosophy.map((item) => (
              <Card key={item.title} className="bg-background/50">
                <CardHeader>
                  <div className="flex items-center gap-2.5">
                    <ShieldCheck className="h-5 w-5 text-gold-700" aria-hidden="true" />
                    <CardTitle className="text-lg">{item.title}</CardTitle>
                  </div>
                  <CardDescription className="pt-1 text-sm leading-relaxed text-slate-700">
                    {item.detail}
                  </CardDescription>
                </CardHeader>
              </Card>
            ))}
          </div>
        </div>
      </section>

      <RelatedRoutesSection
        items={[
          {
            title: "Explore Platform Capabilities",
            description:
              "See how setup intelligence, licensing modeling, document packs, and compliance calendars work together.",
            href: "/platform",
            linkLabel: "View Platform",
          },
          {
            title: "How Our Specialists Work",
            description:
              "Meet the six coordinated agent roles and human checkpoints powering your workspace.",
            href: "/ai-agents",
            linkLabel: "Explore AI Agents",
          },
          {
            title: "Talk to Our Team",
            description:
              "Reach out for enterprise expansion, partnership inquiries, or platform support.",
            href: "/contact",
            linkLabel: "Contact Us",
          },
        ]}
      />

      <CtaBanner />
    </>
  );
}
