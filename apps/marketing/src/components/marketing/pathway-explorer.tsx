"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { ArrowRight, Building2, CheckCircle2, ExternalLink, Info, ShieldCheck } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { buttonVariants } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { PATHWAY_PROFILES, type PathwayProfile } from "@/data/platform";
import { cn } from "@/lib/utils";

type MarketScope = "international" | "uae_local";
type VisaBand = "0_2" | "3_6" | "7_plus";
type OfficeType = "flexi" | "physical";
type ActivityFocus = "tech_b2b" | "trading_commerce" | "fintech_holding";

function selectPathwayId(
  market: MarketScope,
  visas: VisaBand,
  office: OfficeType,
  activity: ActivityFocus
): PathwayProfile["id"] {
  if (market === "uae_local") {
    if (visas === "0_2" && office === "flexi" && activity !== "fintech_holding") {
      return "mainland-instant";
    }
    return "mainland-normal";
  }

  if (activity === "fintech_holding") {
    return "freezone-difc";
  }
  if (visas === "0_2" && office === "flexi" && activity === "trading_commerce") {
    return "freezone-ifza";
  }
  return "freezone-dmcc-dic";
}

export function PathwayExplorer() {
  const [market, setMarket] = useState<MarketScope>("international");
  const [visas, setVisas] = useState<VisaBand>("3_6");
  const [office, setOffice] = useState<OfficeType>("flexi");
  const [activity, setActivity] = useState<ActivityFocus>("tech_b2b");

  const recommended = useMemo(() => {
    const id = selectPathwayId(market, visas, office, activity);
    return PATHWAY_PROFILES.find((p) => p.id === id) ?? PATHWAY_PROFILES[0]!;
  }, [market, visas, office, activity]);

  return (
    <div className="grid gap-6 lg:grid-cols-12">
      <Card className="lg:col-span-5">
        <CardContent className="space-y-6 p-6">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
              Interactive Pathway Explorer
            </p>
            <h3 className="mt-1 text-xl font-bold text-foreground">
              Model Your Dubai Setup Profile
            </h3>
            <p className="mt-1 text-sm text-muted-foreground">
              Adjust your operating profile to compare how Dubai Mainland and Free Zone structures
              align with your needs.
            </p>
          </div>

          <fieldset className="space-y-2">
            <legend className="text-xs font-semibold uppercase tracking-wide text-slate-700">
              1. Primary Customer Location
            </legend>
            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                aria-pressed={market === "international"}
                onClick={() => setMarket("international")}
                className={cn(
                  "rounded-lg border px-3 py-2.5 text-left text-xs font-medium",
                  market === "international"
                    ? "border-primary bg-primary text-primary-foreground"
                    : "border-border bg-background text-foreground hover:bg-secondary"
                )}
              >
                International / Regional B2B
              </button>
              <button
                type="button"
                aria-pressed={market === "uae_local"}
                onClick={() => setMarket("uae_local")}
                className={cn(
                  "rounded-lg border px-3 py-2.5 text-left text-xs font-medium",
                  market === "uae_local"
                    ? "border-primary bg-primary text-primary-foreground"
                    : "border-border bg-background text-foreground hover:bg-secondary"
                )}
              >
                Direct UAE Local Market
              </button>
            </div>
          </fieldset>

          <fieldset className="space-y-2">
            <legend className="text-xs font-semibold uppercase tracking-wide text-slate-700">
              2. Core Business Focus
            </legend>
            <div className="grid grid-cols-3 gap-2">
              {[
                { id: "tech_b2b" as const, label: "Software & Advisory" },
                { id: "trading_commerce" as const, label: "Trade & E-Commerce" },
                { id: "fintech_holding" as const, label: "Fintech / Holding" },
              ].map((opt) => (
                <button
                  key={opt.id}
                  type="button"
                  aria-pressed={activity === opt.id}
                  onClick={() => setActivity(opt.id)}
                  className={cn(
                    "rounded-lg border px-2.5 py-2.5 text-left text-xs font-medium",
                    activity === opt.id
                      ? "border-primary bg-primary text-primary-foreground"
                      : "border-border bg-background text-foreground hover:bg-secondary"
                  )}
                >
                  {opt.label}
                </button>
              ))}
            </div>
          </fieldset>

          <fieldset className="space-y-2">
            <legend className="text-xs font-semibold uppercase tracking-wide text-slate-700">
              3. Planned UAE Visa Quota
            </legend>
            <div className="grid grid-cols-3 gap-2">
              {[
                { id: "0_2" as const, label: "0–2 Visas" },
                { id: "3_6" as const, label: "3–6 Visas" },
                { id: "7_plus" as const, label: "7+ Visas" },
              ].map((opt) => (
                <button
                  key={opt.id}
                  type="button"
                  aria-pressed={visas === opt.id}
                  onClick={() => setVisas(opt.id)}
                  className={cn(
                    "rounded-lg border px-3 py-2 text-center text-xs font-medium",
                    visas === opt.id
                      ? "border-primary bg-primary text-primary-foreground"
                      : "border-border bg-background text-foreground hover:bg-secondary"
                  )}
                >
                  {opt.label}
                </button>
              ))}
            </div>
          </fieldset>

          <fieldset className="space-y-2">
            <legend className="text-xs font-semibold uppercase tracking-wide text-slate-700">
              4. Workspace Preference
            </legend>
            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                aria-pressed={office === "flexi"}
                onClick={() => setOffice("flexi")}
                className={cn(
                  "rounded-lg border px-3 py-2.5 text-left text-xs font-medium",
                  office === "flexi"
                    ? "border-primary bg-primary text-primary-foreground"
                    : "border-border bg-background text-foreground hover:bg-secondary"
                )}
              >
                Flexi-Desk / Virtual Start
              </button>
              <button
                type="button"
                aria-pressed={office === "physical"}
                onClick={() => setOffice("physical")}
                className={cn(
                  "rounded-lg border px-3 py-2.5 text-left text-xs font-medium",
                  office === "physical"
                    ? "border-primary bg-primary text-primary-foreground"
                    : "border-border bg-background text-foreground hover:bg-secondary"
                )}
              >
                Physical Office / Ejari
              </button>
            </div>
          </fieldset>
        </CardContent>
      </Card>

      <Card className="border-slate-300/80 lg:col-span-7">
        <CardContent className="flex h-full flex-col justify-between space-y-6 p-6 sm:p-8">
          <div className="space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <Badge variant="accent">Illustrative Pathway Summary</Badge>
              <span className="font-mono text-xs text-muted-foreground">
                {recommended.jurisdictionType}
              </span>
            </div>

            <div>
              <h3 className="text-2xl font-bold tracking-tight text-foreground">
                {recommended.label}
              </h3>
              <p className="mt-1 flex items-center gap-1.5 text-sm font-medium text-muted-foreground">
                <Building2 className="h-4 w-4 text-gold-700" aria-hidden="true" />
                {recommended.authorityName}
              </p>
              <p className="mt-3 text-sm leading-relaxed text-slate-700">{recommended.bestFor}</p>
            </div>

            <div className="grid gap-3 rounded-xl border border-border bg-secondary/40 p-4 sm:grid-cols-3">
              <div>
                <p className="text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">
                  Ownership
                </p>
                <p className="mt-1 text-xs leading-relaxed text-foreground">
                  {recommended.ownershipRule}
                </p>
              </div>
              <div>
                <p className="text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">
                  UAE Market Scope
                </p>
                <p className="mt-1 text-xs leading-relaxed text-foreground">
                  {recommended.uaeMarketAccess}
                </p>
              </div>
              <div>
                <p className="text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">
                  Premises Rule
                </p>
                <p className="mt-1 text-xs leading-relaxed text-foreground">
                  {recommended.officeRequirement}
                </p>
              </div>
            </div>

            <div className="space-y-2.5">
              <p className="text-xs font-semibold uppercase tracking-wider text-slate-700">
                Key Regulatory &amp; Setup Considerations
              </p>
              <ul className="space-y-2">
                {recommended.considerations.map((note) => (
                  <li key={note} className="flex items-start gap-2.5 text-sm text-slate-700">
                    <CheckCircle2
                      className="mt-0.5 h-4 w-4 shrink-0 text-teal-700"
                      aria-hidden="true"
                    />
                    <span>{note}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>

          <div className="space-y-4 border-t border-border pt-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <a
                href={recommended.officialUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1.5 text-xs font-semibold text-gold-700 underline underline-offset-4 hover:text-navy-900"
              >
                <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
                Official Source: {recommended.officialUrlLabel}
                <ExternalLink className="h-3 w-3" aria-hidden="true" />
              </a>

              <Link href="/start" className={buttonVariants({ variant: "default", size: "sm" })}>
                Run Full 11-Criterion Analysis
                <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
              </Link>
            </div>

            <p className="flex items-start gap-2 text-xs text-muted-foreground">
              <Info className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              <span>
                This interactive preview offers directional orientation only. Inside a BizNavigator
                workspace, the Licensing Strategist and Regulatory Researcher verify exact activity
                codes, external approvals, and current authority fees prior to Gate 1 confirmation.
              </span>
            </p>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
