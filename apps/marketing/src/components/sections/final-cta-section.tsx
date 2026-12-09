import { ArrowRight } from "lucide-react";
import { buttonVariants } from "@/components/ui/button";
import { Reveal } from "@/components/ui/reveal";
import { TrackedLink } from "@/components/ui/tracked-link";
import { type ConversionEventName } from "@/lib/analytics";
import { cn } from "@/lib/utils";

interface FinalCtaSectionProps {
  analyticsEvent?: ConversionEventName;
  source?: string;
}

export function FinalCtaSection({
  analyticsEvent = "homepage_cta_click",
  source = "final_cta",
}: FinalCtaSectionProps) {
  return (
    <section className="py-16 sm:py-24">
      <div className="mx-auto max-w-7xl px-5 sm:px-6 lg:px-8">
        <Reveal>
          <div className="relative overflow-hidden rounded-3xl border border-navy-700 bg-navy-900 bg-navy-grid px-6 py-12 text-surface-dark-foreground shadow-mockup sm:px-12 sm:py-16">
            <div className="mx-auto max-w-3xl space-y-6 text-center">
              <h2 className="text-3xl font-bold tracking-tight text-white sm:text-4xl">
                Your Dubai Business Journey Starts Here.
              </h2>
              <p className="text-base leading-relaxed text-surface-dark-muted sm:text-lg">
                Start a guided workspace to compare Mainland and Free Zone setup options, organize
                documentation and banking readiness, and stay informed on UAE compliance with human
                sign-off at every key decision.
              </p>
              <div className="flex flex-wrap items-center justify-center gap-3.5 pt-2">
                <TrackedLink
                  href="/start"
                  event={analyticsEvent}
                  eventProps={{ source: `${source}_primary`, label: "Start Your Business Journey" }}
                  className={buttonVariants({ variant: "darkPrimary", size: "lg" })}
                >
                  Start Your Business Journey
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </TrackedLink>
                <TrackedLink
                  href="/how-it-works"
                  event={analyticsEvent}
                  eventProps={{ source: `${source}_secondary`, label: "See How It Works" }}
                  className={cn(buttonVariants({ variant: "darkOutline", size: "lg" }))}
                >
                  See How It Works
                </TrackedLink>
                <TrackedLink
                  href="/contact"
                  event={analyticsEvent}
                  eventProps={{ source: `${source}_tertiary`, label: "Talk to Our Team" }}
                  className={cn(
                    buttonVariants({ variant: "ghost", size: "lg" }),
                    "text-slate-300 hover:bg-white/10 hover:text-white"
                  )}
                >
                  Talk to Our Team
                </TrackedLink>
              </div>
            </div>
          </div>
        </Reveal>
      </div>
    </section>
  );
}
