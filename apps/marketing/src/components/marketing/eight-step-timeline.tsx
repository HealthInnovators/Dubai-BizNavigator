"use client";

import { useState } from "react";
import { Bot, CheckCircle2, ChevronDown, Cpu, FileOutput, User, UserCheck } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { EIGHT_STEP_JOURNEY } from "@/data/platform";
import { cn } from "@/lib/utils";

export function EightStepTimeline() {
  const [expandedSteps, setExpandedSteps] = useState<string[]>(["01"]);

  function toggleStep(stepId: string) {
    setExpandedSteps((prev) =>
      prev.includes(stepId) ? prev.filter((id) => id !== stepId) : [...prev, stepId]
    );
  }

  function expandAll() {
    setExpandedSteps(EIGHT_STEP_JOURNEY.map((s) => s.step));
  }

  function collapseAll() {
    setExpandedSteps([]);
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="text-xs font-medium text-muted-foreground">
          Click any step in the timeline to inspect user actions, platform coordination, agent
          roles, and illustrative outputs.
        </p>
        <div className="flex items-center gap-2">
          <Button type="button" variant="outline" size="sm" onClick={expandAll}>
            Expand All Steps
          </Button>
          <Button type="button" variant="ghost" size="sm" onClick={collapseAll}>
            Collapse All
          </Button>
        </div>
      </div>

      <div className="relative space-y-4">
        <div
          aria-hidden="true"
          className="hidden sm:block absolute bottom-8 left-[23px] top-8 w-0.5 bg-border"
        />

        {EIGHT_STEP_JOURNEY.map((item) => {
          const isExpanded = expandedSteps.includes(item.step);
          const panelId = `timeline-step-panel-${item.step}`;
          const triggerId = `timeline-step-trigger-${item.step}`;

          return (
            <div key={item.step} className="relative sm:pl-14">
              {/* Timeline Number Node */}
              <div
                aria-hidden="true"
                className={cn(
                  "hidden sm:flex absolute left-0 top-5 h-12 w-12 items-center justify-center rounded-xl border font-mono text-xs font-bold shadow-xs",
                  isExpanded
                    ? "border-navy-900 bg-navy-900 text-gold-500"
                    : item.isCheckpoint
                      ? "border-teal-700/40 bg-teal-100 text-teal-700"
                      : "border-border bg-card text-navy-900"
                )}
              >
                {item.step}
              </div>

              <Card
                className={cn(
                  "transition-colors",
                  isExpanded ? "border-navy-900/30 shadow-md" : "border-border"
                )}
              >
                <button
                  id={triggerId}
                  type="button"
                  aria-expanded={isExpanded}
                  aria-controls={panelId}
                  onClick={() => toggleStep(item.step)}
                  className="flex w-full items-start justify-between gap-4 p-5 text-left sm:p-6 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring rounded-2xl"
                >
                  <div className="space-y-1.5">
                    <div className="flex flex-wrap items-center gap-2.5">
                      <span className="font-mono text-xs font-bold text-gold-700 sm:hidden">
                        STEP {item.step}
                      </span>
                      <span className="font-mono text-xs font-semibold text-gold-700">
                        {item.aiAgentInvolved}
                      </span>
                      {item.isCheckpoint && (
                        <Badge variant="emerald" className="px-2 py-0 text-[10px]">
                          <UserCheck className="h-3 w-3" aria-hidden="true" />
                          Human Approval Gate
                        </Badge>
                      )}
                    </div>
                    <h3 className="text-lg font-bold text-foreground sm:text-xl">
                      Step {Number(item.step)} — {item.title}
                    </h3>
                    <p className="text-sm leading-relaxed text-muted-foreground">{item.summary}</p>
                  </div>

                  <ChevronDown
                    className={cn(
                      "mt-1 h-5 w-5 shrink-0 text-muted-foreground transition-transform duration-200",
                      isExpanded && "rotate-180 text-gold-700"
                    )}
                    aria-hidden="true"
                  />
                </button>

                <div id={panelId} role="region" aria-labelledby={triggerId} hidden={!isExpanded}>
                  <CardContent className="space-y-5 border-t border-border pt-6">
                    <div className="grid gap-4 md:grid-cols-2">
                      <div className="rounded-xl border border-border bg-background/60 p-4 space-y-1.5">
                        <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-navy-900">
                          <User className="h-3.5 w-3.5 text-gold-700" aria-hidden="true" />
                          What the user does
                        </p>
                        <p className="text-sm leading-relaxed text-slate-700">
                          {item.whatUserDoes}
                        </p>
                      </div>

                      <div className="rounded-xl border border-border bg-background/60 p-4 space-y-1.5">
                        <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-navy-900">
                          <Cpu className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
                          What the platform does
                        </p>
                        <p className="text-sm leading-relaxed text-slate-700">
                          {item.whatPlatformDoes}
                        </p>
                      </div>

                      <div className="rounded-xl border border-border bg-secondary/45 p-4 space-y-1.5">
                        <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-navy-900">
                          <Bot className="h-3.5 w-3.5 text-gold-700" aria-hidden="true" />
                          Which AI agent is involved
                        </p>
                        <p className="text-sm font-medium text-foreground">
                          {item.aiAgentInvolved}
                        </p>
                      </div>

                      <div className="rounded-xl border border-border bg-secondary/45 p-4 space-y-1.5">
                        <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-navy-900">
                          <FileOutput className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
                          What output the user receives
                        </p>
                        <p className="text-sm leading-relaxed text-slate-700">
                          {item.outputUserReceives}
                        </p>
                      </div>
                    </div>

                    {/* Illustrative Demo Example Strip */}
                    <div className="rounded-xl border border-navy-700 bg-navy-900 p-4 text-surface-dark-foreground">
                      <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-navy-700">
                        <span className="font-mono text-[11px] font-semibold text-gold-500">
                          {item.demoLabel}
                        </span>
                        <Badge variant="darkEmerald" className="text-[10px]">
                          Demo Illustration
                        </Badge>
                      </div>
                      <ul className="mt-3 grid gap-2 sm:grid-cols-2">
                        {item.demoHighlights.map((highlight) => (
                          <li
                            key={highlight}
                            className="flex items-start gap-2 text-xs leading-relaxed text-slate-200"
                          >
                            <CheckCircle2
                              className="mt-0.5 h-3.5 w-3.5 shrink-0 text-teal-400"
                              aria-hidden="true"
                            />
                            <span>{highlight}</span>
                          </li>
                        ))}
                      </ul>
                    </div>

                    <div className="rounded-lg border border-gold-500/35 bg-gold-100 px-4 py-2.5 text-xs text-navy-900">
                      <strong className="font-semibold">Human Control:</strong> {item.humanControl}
                    </div>
                  </CardContent>
                </div>
              </Card>
            </div>
          );
        })}
      </div>
    </div>
  );
}
