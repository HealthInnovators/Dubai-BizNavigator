import { AlertTriangle, Compass, FileWarning, Landmark, Layers, Scale, Unlink } from "lucide-react";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Reveal } from "@/components/ui/reveal";
import { SectionHeader } from "@/components/ui/section-header";
import { CUSTOMER_PAIN_POINTS } from "@/data/platform";

const PAIN_ICONS = [Compass, Scale, Layers, FileWarning, Landmark, Unlink, AlertTriangle];

export function ProblemSection() {
  return (
    <section className="border-b border-border bg-card py-16 sm:py-24">
      <div className="mx-auto max-w-7xl space-y-12 px-5 sm:px-6 lg:px-8">
        <Reveal>
          <SectionHeader
            eyebrow="The Problem"
            title="Why starting a company in Dubai feels unnecessarily complex"
            description="Entrepreneurs have strong ambition, yet early company setup frequently slows down across scattered rules, disconnected advisors, and unclear prerequisites."
          />
        </Reveal>

        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {CUSTOMER_PAIN_POINTS.map((pain, idx) => {
            const Icon = PAIN_ICONS[idx] ?? AlertTriangle;
            return (
              <Reveal key={pain.title} delayMs={Math.min(idx * 50, 250)}>
                <Card className="h-full border-border bg-background/60">
                  <CardHeader className="space-y-2.5">
                    <div className="flex items-center justify-between">
                      <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-gold-500/30 bg-gold-100 text-gold-700">
                        <Icon className="h-4 w-4" aria-hidden="true" />
                      </div>
                      <span className="font-mono text-xs text-muted-foreground">0{idx + 1}</span>
                    </div>
                    <CardTitle className="text-base">{pain.title}</CardTitle>
                    <CardDescription className="text-xs leading-relaxed">
                      {pain.detail}
                    </CardDescription>
                  </CardHeader>
                </Card>
              </Reveal>
            );
          })}
        </div>
      </div>
    </section>
  );
}
