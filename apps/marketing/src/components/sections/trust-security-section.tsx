import Link from "next/link";
import {
  ArrowRight,
  ExternalLink,
  Eye,
  FileCheck2,
  Lock,
  ShieldCheck,
  UserCheck,
} from "lucide-react";
import { buttonVariants } from "@/components/ui/button";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Reveal } from "@/components/ui/reveal";
import { SectionHeader } from "@/components/ui/section-header";
import { OFFICIAL_UAE_SOURCES, TRUST_AND_SECURITY_PRINCIPLES } from "@/data/platform";

const PRINCIPLE_ICONS = [FileCheck2, ShieldCheck, UserCheck, Lock, Eye];

export function TrustSecuritySection() {
  return (
    <section className="border-b border-border bg-card py-16 sm:py-24">
      <div className="mx-auto max-w-7xl space-y-12 px-5 sm:px-6 lg:px-8">
        <Reveal className="flex flex-col justify-between gap-6 md:flex-row md:items-end">
          <SectionHeader
            eyebrow="Trust & Security"
            title="Responsible AI built around transparency and human control"
            description="Company setup involves confidential corporate and personal records. Every workflow enforces source grounding, workspace isolation, and explicit founder sign-off."
          />
          <Link
            href="/security"
            className={buttonVariants({ variant: "outline", size: "default" })}
          >
            Review Security Architecture
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </Reveal>

        <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-5">
          {TRUST_AND_SECURITY_PRINCIPLES.map((principle, idx) => {
            const Icon = PRINCIPLE_ICONS[idx] ?? ShieldCheck;
            return (
              <Reveal key={principle.title} delayMs={idx * 50}>
                <Card className="h-full bg-background/60">
                  <CardHeader className="space-y-2.5">
                    <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-teal-700/20 bg-teal-100 text-teal-700">
                      <Icon className="h-4 w-4" aria-hidden="true" />
                    </div>
                    <CardTitle className="text-sm font-semibold leading-snug">
                      {principle.title}
                    </CardTitle>
                    <CardDescription className="text-xs leading-relaxed">
                      {principle.summary}
                    </CardDescription>
                  </CardHeader>
                </Card>
              </Reveal>
            );
          })}
        </div>

        <Reveal delayMs={100}>
          <div className="space-y-4 rounded-2xl border border-border bg-background/70 p-6">
            <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
              Official UAE Authorities Referenced in Workspace Checks
            </p>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {OFFICIAL_UAE_SOURCES.slice(0, 4).map((source) => (
                <a
                  key={source.url}
                  href={source.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="rounded-xl border border-border bg-card p-3.5 transition-colors hover:border-gold-500/60"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold text-foreground">{source.name}</span>
                    <ExternalLink
                      className="h-3.5 w-3.5 shrink-0 text-gold-700"
                      aria-hidden="true"
                    />
                  </div>
                  <p className="mt-1 text-[11px] text-muted-foreground">{source.authority}</p>
                </a>
              ))}
            </div>
          </div>
        </Reveal>
      </div>
    </section>
  );
}
