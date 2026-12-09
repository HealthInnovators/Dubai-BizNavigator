import type { ReactNode } from "react";
import { ArrowRight } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { buttonVariants } from "@/components/ui/button";
import { TrackedLink } from "@/components/ui/tracked-link";
import type { ConversionEventName } from "@/lib/analytics";

interface HeroAction {
  label: string;
  href: string;
  variant?: "default" | "outline";
}

interface PageHeroProps {
  eyebrow: string;
  title: string;
  description: string;
  primaryCta?: HeroAction;
  secondaryCta?: HeroAction;
  analyticsEvent?: ConversionEventName;
  analyticsSource?: string;
  aside?: ReactNode;
}

export function PageHero({
  eyebrow,
  title,
  description,
  primaryCta,
  secondaryCta,
  analyticsEvent = "homepage_cta_click",
  analyticsSource = "page_hero",
  aside,
}: PageHeroProps) {
  return (
    <section className="border-b border-border bg-architectural-grid py-14 sm:py-20">
      <div className="mx-auto max-w-7xl px-5 sm:px-6 lg:px-8">
        <div className={aside ? "grid gap-10 lg:grid-cols-12 lg:items-center" : ""}>
          <div className={aside ? "space-y-5 lg:col-span-7" : "max-w-3xl space-y-5"}>
            <Badge variant="accent" className="font-mono text-[11px] uppercase">
              {eyebrow}
            </Badge>
            <h1 className="text-4xl font-extrabold tracking-tight text-foreground sm:text-5xl">
              {title}
            </h1>
            <p className="text-base leading-relaxed text-muted-foreground sm:text-lg">
              {description}
            </p>
            {(primaryCta || secondaryCta) && (
              <div className="flex flex-wrap gap-3 pt-2">
                {primaryCta && (
                  <TrackedLink
                    href={primaryCta.href}
                    event={analyticsEvent}
                    eventProps={{ source: `${analyticsSource}_primary`, label: primaryCta.label }}
                    className={buttonVariants({
                      variant: primaryCta.variant ?? "default",
                      size: "lg",
                    })}
                  >
                    {primaryCta.label}
                    <ArrowRight className="h-4 w-4" aria-hidden="true" />
                  </TrackedLink>
                )}
                {secondaryCta && (
                  <TrackedLink
                    href={secondaryCta.href}
                    event={analyticsEvent}
                    eventProps={{
                      source: `${analyticsSource}_secondary`,
                      label: secondaryCta.label,
                    }}
                    className={buttonVariants({
                      variant: secondaryCta.variant ?? "outline",
                      size: "lg",
                    })}
                  >
                    {secondaryCta.label}
                  </TrackedLink>
                )}
              </div>
            )}
          </div>
          {aside && <div className="lg:col-span-5">{aside}</div>}
        </div>
      </div>
    </section>
  );
}
