import Link from "next/link";
import { ArrowRight, UserCheck } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Reveal } from "@/components/ui/reveal";
import { SectionHeader } from "@/components/ui/section-header";
import { HOME_FIVE_STEPS } from "@/data/platform";

export function HowItWorksSection() {
  return (
    <section className="border-b border-border bg-card py-16 sm:py-24">
      <div className="mx-auto max-w-7xl space-y-12 px-5 sm:px-6 lg:px-8">
        <Reveal className="flex flex-col justify-between gap-6 md:flex-row md:items-end">
          <SectionHeader
            eyebrow="How It Works"
            title="Five clear steps from business idea to ongoing tracking"
            description="Move steadily through structured intake, strategy analysis, human-approved choices, and progress tracking without losing context."
          />
          <Link
            href="/how-it-works"
            className={buttonVariants({ variant: "outline", size: "default" })}
          >
            View Detailed 8-Stage Timeline
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </Reveal>

        <div className="relative">
          <div
            aria-hidden="true"
            className="hidden lg:block absolute left-10 right-10 top-9 h-0.5 bg-border"
          />
          <div className="grid gap-5 md:grid-cols-2 lg:grid-cols-5">
            {HOME_FIVE_STEPS.map((item, idx) => (
              <Reveal key={item.step} delayMs={idx * 60}>
                <Card
                  className={
                    item.checkpoint
                      ? "relative h-full border-teal-700/40 bg-background shadow-sm"
                      : "relative h-full border-border bg-background/60"
                  }
                >
                  <CardHeader className="space-y-3 pb-3">
                    <div className="flex items-center justify-between gap-2">
                      <span className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-navy-900 font-mono text-xs font-bold text-white">
                        {item.step}
                      </span>
                      {item.checkpoint && (
                        <Badge variant="emerald" className="px-2 py-0 text-[10px]">
                          <UserCheck className="h-3 w-3" aria-hidden="true" />
                          Approval
                        </Badge>
                      )}
                    </div>
                    <CardTitle className="text-base leading-snug">{item.title}</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <p className="text-xs leading-relaxed text-muted-foreground">{item.summary}</p>
                  </CardContent>
                </Card>
              </Reveal>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
