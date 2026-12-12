import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { buttonVariants } from "@/components/ui/button";
import { cn } from "@/lib/utils";

interface CtaBannerProps {
  title?: string;
  description?: string;
}

export function CtaBanner({
  title = "Ready to map your path into Dubai?",
  description = "Launch a guided workspace to compare setup options, organize registration and corporate banking materials, and stay ahead of ongoing UAE compliance — with human approval at every key step.",
}: CtaBannerProps) {
  return (
    <section className="py-16 sm:py-24">
      <div className="mx-auto max-w-7xl px-5 sm:px-6 lg:px-8">
        <div className="relative overflow-hidden rounded-3xl border border-navy-700 bg-navy-900 bg-navy-grid px-6 py-12 text-surface-dark-foreground shadow-mockup sm:px-12 sm:py-16">
          <div className="mx-auto max-w-3xl text-center space-y-6">
            <h2 className="text-3xl font-bold tracking-tight text-white sm:text-4xl">{title}</h2>
            <p className="text-base leading-relaxed text-surface-dark-muted sm:text-lg">
              {description}
            </p>
            <div className="flex flex-wrap items-center justify-center gap-3.5 pt-2">
              <Link
                href="/start"
                className={buttonVariants({ variant: "darkPrimary", size: "lg" })}
              >
                Start Your Business Journey
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
              <Link
                href="/how-it-works"
                className={cn(buttonVariants({ variant: "darkOutline", size: "lg" }))}
              >
                Explore How It Works
              </Link>
              <Link
                href="/contact"
                className={cn(
                  buttonVariants({ variant: "ghost", size: "lg" }),
                  "text-slate-300 hover:bg-white/10 hover:text-white"
                )}
              >
                Talk to Our Team
              </Link>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
