"use client";

import { useState } from "react";
import { ArrowRight, CheckCircle2, UserCheck } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { IDEA_TO_SETUP_FLOW } from "@/data/platform";
import { trackConversionEvent } from "@/lib/analytics";
import { cn } from "@/lib/utils";

export function IdeaToSetupFlow() {
  const [activeId, setActiveId] = useState<string>(IDEA_TO_SETUP_FLOW[0]!.id);
  const current = IDEA_TO_SETUP_FLOW.find((s) => s.id === activeId) ?? IDEA_TO_SETUP_FLOW[0]!;

  function handleSelectStage(stageId: string) {
    setActiveId(stageId);
    trackConversionEvent("agent_page_interaction", {
      interaction: "select_flow_stage",
      stageId,
    });
  }

  return (
    <div className="space-y-6">
      <div
        className="flex flex-wrap items-center gap-2"
        role="tablist"
        aria-label="Journey stages from business idea through founder approval"
      >
        {IDEA_TO_SETUP_FLOW.map((stage, idx) => {
          const isSelected = stage.id === current.id;
          return (
            <div key={stage.id} className="flex items-center gap-2">
              <button
                type="button"
                role="tab"
                aria-selected={isSelected}
                onClick={() => handleSelectStage(stage.id)}
                className={cn(
                  "rounded-xl border px-3.5 py-2.5 text-xs font-semibold",
                  isSelected
                    ? "border-navy-900 bg-navy-900 text-white shadow-xs"
                    : stage.isCheckpoint
                      ? "border-teal-700/40 bg-teal-100 text-navy-900 hover:border-teal-700"
                      : "border-border bg-card text-foreground hover:border-gold-500/60"
                )}
              >
                {stage.label}
              </button>
              {idx < IDEA_TO_SETUP_FLOW.length - 1 && (
                <ArrowRight
                  className="hidden h-4 w-4 text-muted-foreground sm:inline-block"
                  aria-hidden="true"
                />
              )}
            </div>
          );
        })}
      </div>

      <Card className="border-navy-900/15 bg-card">
        <CardContent className="grid gap-6 p-6 sm:grid-cols-12 sm:items-center sm:p-8">
          <div className="space-y-3 sm:col-span-7">
            <div className="flex flex-wrap items-center gap-2.5">
              <Badge variant={current.isCheckpoint ? "emerald" : "accent"}>{current.actor}</Badge>
              {current.isCheckpoint && (
                <span className="inline-flex items-center gap-1 text-xs font-semibold text-teal-700">
                  <UserCheck className="h-3.5 w-3.5" aria-hidden="true" />
                  Mandatory Human Decision
                </span>
              )}
            </div>
            <h3 className="text-xl font-bold text-foreground">{current.label}</h3>
            <p className="text-sm leading-relaxed text-muted-foreground">{current.actionSummary}</p>
          </div>

          <div className="rounded-xl border border-border bg-secondary/45 p-4 space-y-1.5 sm:col-span-5">
            <p className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-navy-900">
              <CheckCircle2 className="h-4 w-4 text-teal-700" aria-hidden="true" />
              Outcome &amp; Evidence
            </p>
            <p className="text-sm leading-relaxed text-foreground">{current.evidenceOrOutput}</p>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
