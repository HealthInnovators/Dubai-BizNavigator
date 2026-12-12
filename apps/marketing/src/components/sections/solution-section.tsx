import Link from "next/link";
import { ArrowRight, CheckCircle2, Compass, FileCheck2, FolderKanban, Scale } from "lucide-react";
import { buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Reveal } from "@/components/ui/reveal";
import { SectionHeader } from "@/components/ui/section-header";
import { SOLUTION_PILLARS } from "@/data/platform";

const PILLAR_ICONS = [Scale, Compass, FileCheck2, FolderKanban];

export function SolutionSection() {
  return (
    <section className="border-b border-border py-16 sm:py-24">
      <div className="mx-auto max-w-7xl space-y-12 px-5 sm:px-6 lg:px-8">
        <Reveal className="flex flex-col justify-between gap-6 md:flex-row md:items-end">
          <SectionHeader
            eyebrow="The Solution"
            title="One coordinated AI platform guiding every stage from idea to readiness"
            description="Dubai BizNavigator unites official regulatory research, structured setup recommendations, guided document preparation, and workflow tracking inside a single organized workspace."
          />
          <Link
            href="/platform"
            className={buttonVariants({ variant: "outline", size: "default" })}
          >
            Explore the Platform
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </Reveal>

        <div className="grid gap-6 md:grid-cols-2">
          {SOLUTION_PILLARS.map((pillar, idx) => {
            const Icon = PILLAR_ICONS[idx] ?? Compass;
            return (
              <Reveal key={pillar.title} delayMs={idx * 60}>
                <Card className="flex h-full flex-col justify-between border-navy-900/15 bg-card shadow-sm">
                  <CardHeader>
                    <div className="mb-2 flex h-10 w-10 items-center justify-center rounded-xl border border-teal-700/20 bg-teal-100 text-teal-700">
                      <Icon className="h-5 w-5" aria-hidden="true" />
                    </div>
                    <CardTitle className="text-xl">{pillar.title}</CardTitle>
                    <CardDescription className="text-sm leading-relaxed text-slate-700">
                      {pillar.summary}
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="border-t border-border/70 pt-4">
                    <p className="flex items-start gap-2 text-xs font-medium text-foreground">
                      <CheckCircle2
                        className="mt-0.5 h-4 w-4 shrink-0 text-teal-700"
                        aria-hidden="true"
                      />
                      <span>{pillar.outcome}</span>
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
