import { ArrowRight, Layers, ShieldCheck, UserCheck } from "lucide-react";
import { AgentCoordinationPreview } from "@/components/marketing/agent-coordination-preview";
import { Badge } from "@/components/ui/badge";
import { buttonVariants } from "@/components/ui/button";
import { Reveal } from "@/components/ui/reveal";
import { TrackedLink } from "@/components/ui/tracked-link";
import { CORE_BRAND_MESSAGING } from "@/data/platform";

export function HeroSection() {
  return (
    <section className="relative overflow-hidden border-b border-border bg-architectural-grid">
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-x-0 top-0 h-72 bg-gradient-to-b from-gold-500/[0.08] via-navy-900/[0.02] to-transparent"
      />
      <div className="relative mx-auto grid max-w-7xl gap-12 px-5 py-16 sm:px-6 lg:grid-cols-12 lg:items-center lg:gap-10 lg:py-24 lg:px-8">
        <Reveal className="space-y-6 lg:col-span-6">
          <Badge variant="accent" className="font-mono text-[11px] uppercase">
            Dubai Business Establishment Platform
          </Badge>

          <h1 className="text-4xl font-extrabold tracking-tight text-foreground sm:text-5xl lg:text-[3.2rem] lg:leading-[1.08]">
            Your Smarter Path to{" "}
            <span className="text-gold-700">Starting a Business in Dubai.</span>
          </h1>

          <p className="max-w-xl text-base leading-relaxed text-muted-foreground sm:text-lg">
            {CORE_BRAND_MESSAGING.heroSubheadline}
          </p>

          <div className="flex flex-wrap items-center gap-3.5 pt-1">
            <TrackedLink
              href="/start"
              event="homepage_cta_click"
              eventProps={{ source: "home_hero_primary", label: "Start Your Business Journey" }}
              className={buttonVariants({ variant: "default", size: "lg" })}
            >
              Start Your Business Journey
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </TrackedLink>
            <TrackedLink
              href="/how-it-works"
              event="homepage_cta_click"
              eventProps={{ source: "home_hero_secondary", label: "See How It Works" }}
              className={buttonVariants({ variant: "outline", size: "lg" })}
            >
              See How It Works
            </TrackedLink>
          </div>

          <div className="grid gap-3 border-t border-border/80 pt-6 sm:grid-cols-3">
            <div className="space-y-1">
              <p className="flex items-center gap-1.5 text-xs font-semibold text-foreground">
                <Layers className="h-3.5 w-3.5 text-gold-700" aria-hidden="true" />
                Coordinated Guidance
              </p>
              <p className="text-xs text-muted-foreground">
                Tailored to your sector, market scope, and planned visa count.
              </p>
            </div>
            <div className="space-y-1">
              <p className="flex items-center gap-1.5 text-xs font-semibold text-foreground">
                <ShieldCheck className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
                Official Sources
              </p>
              <p className="text-xs text-muted-foreground">
                Checks anchored in UAE government and Free Zone portals.
              </p>
            </div>
            <div className="space-y-1">
              <p className="flex items-center gap-1.5 text-xs font-semibold text-foreground">
                <UserCheck className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
                Human-Approved
              </p>
              <p className="text-xs text-muted-foreground">
                Explicit checkpoints before locking pathways or exporting packs.
              </p>
            </div>
          </div>
        </Reveal>

        <Reveal delayMs={100} className="lg:col-span-6">
          <AgentCoordinationPreview />
        </Reveal>
      </div>
    </section>
  );
}
