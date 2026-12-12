import type { Metadata } from "next";
import Link from "next/link";
import { ShieldCheck } from "lucide-react";
import { JourneyPlanner } from "@/components/marketing/journey-planner";
import { LeadQualificationForm } from "@/components/marketing/lead-qualification-form";
import { Badge } from "@/components/ui/badge";
import { buildPageMetadata } from "@/lib/seo";

export const metadata: Metadata = buildPageMetadata({
  title: "Start Your Business Journey",
  description:
    "Start planning your Dubai business setup with an interactive pathway preview or submit a guided qualification request for Mainland or Free Zone establishment.",
  path: "/start",
  keywords: [
    "starting a business in Dubai",
    "Dubai business setup guidance",
    "company formation in Dubai",
  ],
});

export default function StartJourneyPage() {
  return (
    <div className="bg-architectural-grid py-14 sm:py-20">
      <div className="mx-auto max-w-6xl space-y-12 px-5 sm:px-6 lg:px-8">
        <div className="max-w-3xl space-y-4">
          <Badge variant="accent" className="font-mono text-[11px] uppercase">
            Begin Your Dubai Setup
          </Badge>
          <h1 className="text-4xl font-extrabold tracking-tight text-foreground sm:text-5xl">
            Start Your Business Journey
          </h1>
          <p className="text-base leading-relaxed text-muted-foreground sm:text-lg">
            Start immediately by creating your account inside the Dubai BizNavigator application
            workspace, or request a guided setup walkthrough using the qualification form below.
          </p>
        </div>

        <JourneyPlanner />

        <div className="grid gap-8 lg:grid-cols-12 lg:items-start">
          <div className="min-w-0 space-y-4 lg:col-span-5">
            <h2 className="text-2xl font-bold tracking-tight text-foreground">
              Prefer a guided conversation first?
            </h2>
            <p className="text-sm leading-relaxed text-muted-foreground">
              If you are evaluating Mainland vs. Free Zone structures, planning an international
              branch, or preparing for corporate banking and want tailored onboarding guidance
              before setting up your workspace, submit a brief qualification request.
            </p>
            <div className="rounded-xl border border-border bg-card p-5 space-y-3 text-xs leading-relaxed text-slate-700">
              <p className="flex items-center gap-2 font-semibold text-foreground">
                <ShieldCheck className="h-4 w-4 text-gold-700" aria-hidden="true" />
                Scope &amp; Privacy Notice
              </p>
              <p>
                Dubai BizNavigator provides structured preparation and research tools. It does not
                act as a government authority, licensed UAE law firm, or registered tax agent, and
                does not ensure trade license or corporate bank account approval.
              </p>
              <Link
                href="/disclaimer"
                className="inline-block font-semibold text-gold-700 underline underline-offset-4"
              >
                Review full regulatory disclaimer
              </Link>
            </div>
          </div>

          <div className="min-w-0 lg:col-span-7">
            <LeadQualificationForm />
          </div>
        </div>
      </div>
    </div>
  );
}
