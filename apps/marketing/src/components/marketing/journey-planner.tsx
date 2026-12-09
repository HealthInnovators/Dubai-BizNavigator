"use client";

import { useState } from "react";
import { ArrowRight, CheckCircle2, ExternalLink, FileText, ShieldCheck } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { buttonVariants } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { trackConversionEvent } from "@/lib/analytics";
import { getAppLoginUrl, getAppRegisterUrl } from "@/lib/config";
import { cn } from "@/lib/utils";

interface JourneyGoal {
  id: string;
  label: string;
  summary: string;
  workspaceSteps: string[];
  prepItems: string[];
}

const JOURNEY_GOALS: JourneyGoal[] = [
  {
    id: "new-entity",
    label: "Establish a New Dubai Company",
    summary:
      "Evaluate Dubai Mainland (DET) vs. Free Zones across 11 weighted criteria, verify activity rules, and prepare initial registration packs.",
    workspaceSteps: [
      "Complete 9-step business model & shareholding intake",
      "Review Mainland vs. Free Zone matrix & confirm Gate 1 selection",
      "Export Trade Name, Initial Approval, UBO & MOA preparation bundles",
    ],
    prepItems: [
      "Planned business activities and revenue geography (UAE onshore vs. international)",
      "Expected team size / UAE residency visa count for Year 1",
      "Shareholder & Ultimate Beneficial Owner (UBO) structure overview",
    ],
  },
  {
    id: "banking-plan",
    label: "Prepare Corporate Banking & Financial Readiness",
    summary:
      "Structure your KYB/KYC narrative, counterparty list, source-of-funds explanation, and a 17-section business plan with 12-month projections.",
    workspaceSteps: [
      "Upload or summarize corporate structure and operating model",
      "Run 8-dimension KYB completeness scoring & refine financial assumptions",
      "Export 17-section PDF business plan after Gate 2 compliance review",
    ],
    prepItems: [
      "Expected monthly transaction volumes & key customer/supplier regions",
      "Source of initial share capital and founder background summary",
      "Preliminary Year 1 revenue, payroll, and premises cost assumptions",
    ],
  },
  {
    id: "expansion-compliance",
    label: "Expand an Existing Business & Map UAE Compliance",
    summary:
      "Assess subsidiary vs. branch pathways alongside Corporate Tax (9% vs. verified QFZP), VAT thresholds (AED 375k), and post-setup obligations.",
    workspaceSteps: [
      "Model parent-entity expansion requirements & external regulatory approvals",
      "Run 6-domain UAE compliance audit grounded in FTA & MoEC rules",
      "Activate workspace compliance calendar and regulatory change alerts",
    ],
    prepItems: [
      "Parent jurisdiction and existing audited or management financials",
      "Projected UAE vs. cross-border revenue split",
      "Any regulated sector scopes (software, fintech, healthcare, education, logistics)",
    ],
  },
];

export function JourneyPlanner() {
  const [selectedGoalId, setSelectedGoalId] = useState<string>(JOURNEY_GOALS[0]!.id);
  const current = JOURNEY_GOALS.find((g) => g.id === selectedGoalId) ?? JOURNEY_GOALS[0]!;

  return (
    <Card className="border-slate-300/80 shadow-md">
      <CardContent className="space-y-6 p-6 sm:p-8">
        <div className="space-y-2">
          <Badge variant="accent">Step 1 — Choose Your Starting Focus</Badge>
          <h2 className="text-2xl font-bold tracking-tight text-foreground">
            Launch Your Guided Workspace
          </h2>
          <p className="text-sm text-muted-foreground">
            Select your primary objective to preview what you will prepare inside the Dubai
            BizNavigator platform, then create your dedicated workspace account.
          </p>
        </div>

        <div className="grid gap-3 md:grid-cols-3" role="radiogroup" aria-label="Starting focus">
          {JOURNEY_GOALS.map((goal) => {
            const active = goal.id === current.id;
            return (
              <button
                key={goal.id}
                type="button"
                role="radio"
                aria-checked={active}
                onClick={() => setSelectedGoalId(goal.id)}
                className={cn(
                  "rounded-xl border p-4 text-left",
                  active
                    ? "border-primary bg-primary text-primary-foreground shadow-sm"
                    : "border-border bg-background text-foreground hover:border-slate-300 hover:bg-secondary/60"
                )}
              >
                <p className="text-sm font-semibold">{goal.label}</p>
              </button>
            );
          })}
        </div>

        <div className="grid gap-6 rounded-xl border border-border bg-secondary/40 p-5 md:grid-cols-2">
          <div className="space-y-3">
            <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-navy-900">
              <ShieldCheck className="h-4 w-4 text-gold-700" aria-hidden="true" />
              Inside Your Workspace
            </p>
            <p className="text-sm text-muted-foreground">{current.summary}</p>
            <ul className="space-y-2 pt-1">
              {current.workspaceSteps.map((step) => (
                <li key={step} className="flex items-start gap-2 text-sm text-foreground">
                  <CheckCircle2
                    className="mt-0.5 h-4 w-4 shrink-0 text-teal-700"
                    aria-hidden="true"
                  />
                  <span>{step}</span>
                </li>
              ))}
            </ul>
          </div>

          <div className="space-y-3">
            <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-navy-900">
              <FileText className="h-4 w-4 text-gold-700" aria-hidden="true" />
              Helpful Information to Have Ready
            </p>
            <ul className="space-y-2.5 pt-1">
              {current.prepItems.map((item) => (
                <li
                  key={item}
                  className="rounded-lg border border-border bg-card px-3.5 py-2.5 text-xs leading-relaxed text-slate-700"
                >
                  {item}
                </li>
              ))}
            </ul>
          </div>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-4 border-t border-border pt-5">
          <div className="flex flex-wrap items-center gap-3">
            <a
              href={getAppRegisterUrl({ focus: current.id })}
              onClick={() =>
                trackConversionEvent("homepage_cta_click", {
                  source: "start_journey_planner",
                  target: "app_register",
                  focus: current.id,
                })
              }
              className={buttonVariants({ variant: "default", size: "lg" })}
            >
              Create Workspace Account
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </a>
            <a
              href={getAppLoginUrl()}
              className={buttonVariants({ variant: "outline", size: "lg" })}
            >
              Existing User Sign In
              <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
            </a>
          </div>

          <p className="text-xs text-muted-foreground">
            Direct portal filing &amp; fee payments remain under your explicit control.
          </p>
        </div>
      </CardContent>
    </Card>
  );
}
