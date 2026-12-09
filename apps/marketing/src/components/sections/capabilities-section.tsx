import Link from "next/link";
import {
  ArrowRight,
  CalendarCheck2,
  CheckCircle2,
  Compass,
  FileCheck2,
  Landmark,
  Radar,
  Scale,
} from "lucide-react";
import { buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Reveal } from "@/components/ui/reveal";
import { SectionHeader } from "@/components/ui/section-header";
import { HOME_SIX_CAPABILITIES } from "@/data/platform";

const CAPABILITY_ICONS = [Compass, Scale, Radar, FileCheck2, Landmark, CalendarCheck2];

export function CapabilitiesSection() {
  return (
    <section className="border-b border-border bg-card py-16 sm:py-24">
      <div className="mx-auto max-w-7xl space-y-12 px-5 sm:px-6 lg:px-8">
        <Reveal className="flex flex-col justify-between gap-6 md:flex-row md:items-end">
          <SectionHeader
            eyebrow="Platform Capabilities"
            title="Verified capabilities across your business setup lifecycle"
            description="Every module pairs deterministic validation with structured research and preparation tools so nothing advances without clear evidence."
          />
          <Link
            href="/platform"
            className={buttonVariants({ variant: "outline", size: "default" })}
          >
            Explore All Capabilities
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </Reveal>

        <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
          {HOME_SIX_CAPABILITIES.map((cap, idx) => {
            const Icon = CAPABILITY_ICONS[idx] ?? Compass;
            return (
              <Reveal key={cap.id} delayMs={Math.min(idx * 50, 250)}>
                <Card className="flex h-full flex-col justify-between bg-background/50">
                  <CardHeader>
                    <div className="mb-2 flex h-10 w-10 items-center justify-center rounded-xl border border-gold-500/30 bg-gold-100 text-gold-700">
                      <Icon className="h-5 w-5" aria-hidden="true" />
                    </div>
                    <CardTitle className="text-lg capitalize">{cap.title}</CardTitle>
                    <CardDescription className="text-sm leading-relaxed">
                      {cap.description}
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="border-t border-border/70 pt-4">
                    <p className="flex items-start gap-2 text-xs text-slate-700">
                      <CheckCircle2
                        className="mt-0.5 h-3.5 w-3.5 shrink-0 text-teal-700"
                        aria-hidden="true"
                      />
                      <span>{cap.highlight}</span>
                    </p>
                  </CardContent>
                </Card>
              </Reveal>
            );
          })}
        </div>
      </div>
    </section>
  );
}
