"use client";

import { useState } from "react";
import { ChevronDown, Cpu } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import { trackConversionEvent } from "@/lib/analytics";
import { cn } from "@/lib/utils";

const TECHNICAL_FOUNDATIONS = [
  {
    name: "LangGraph",
    role: "Stateful orchestration",
    summary:
      "Manages durable multi-step workflows, checkpoint persistence, and reliable pause-and-resume interrupts at human approval gates.",
  },
  {
    name: "LangGraph Deep Agents",
    role: "Coordinated agent execution",
    summary:
      "Runs structured subagent delegation with scoped file permissions and clear input/output contracts across specialized roles.",
  },
  {
    name: "Mem0",
    role: "Long-term memory",
    summary:
      "Retains organization-scoped business preferences and prior setup context across sessions while excluding raw identity documents.",
  },
  {
    name: "Langfuse",
    role: "Observability and evaluation",
    summary:
      "Tracks latency, workflow execution health, and quality evaluation gates after masking sensitive personal identifiers.",
  },
  {
    name: "Guardrails",
    role: "Responsible agent behavior",
    summary:
      "Screens inputs, limits regulatory retrieval to official UAE domains, validates structured outputs, and enforces mandatory human approvals.",
  },
];

export function TechnicalCredibilitySection() {
  const [expanded, setExpanded] = useState(false);

  return (
    <Card className="border-border bg-card">
      <CardContent className="p-6">
        <button
          type="button"
          aria-expanded={expanded}
          aria-controls="technical-overview-panel"
          onClick={() => {
            const next = !expanded;
            setExpanded(next);
            trackConversionEvent("agent_page_interaction", {
              interaction: "toggle_technical_overview",
              expanded: next,
            });
          }}
          className="flex w-full items-center justify-between gap-4 text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring rounded-lg"
        >
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-border bg-secondary text-navy-900">
              <Cpu className="h-4 w-4" aria-hidden="true" />
            </div>
            <div>
              <p className="text-sm font-semibold text-foreground">
                Optional Technical Overview (For Engineering &amp; Governance Evaluators)
              </p>
              <p className="text-xs text-muted-foreground">
                Inspect the underlying orchestration, memory, observability, and guardrail stack.
              </p>
            </div>
          </div>
          <ChevronDown
            className={cn(
              "h-5 w-5 shrink-0 text-muted-foreground transition-transform duration-200",
              expanded && "rotate-180 text-gold-700"
            )}
            aria-hidden="true"
          />
        </button>

        <div
          id="technical-overview-panel"
          hidden={!expanded}
          className="mt-6 grid gap-4 border-t border-border pt-6 sm:grid-cols-2 lg:grid-cols-5"
        >
          {TECHNICAL_FOUNDATIONS.map((item) => (
            <div
              key={item.name}
              className="rounded-xl border border-border bg-background/60 p-4 space-y-1.5"
            >
              <p className="font-mono text-xs font-bold text-navy-900">{item.name}</p>
              <p className="text-[11px] font-semibold text-gold-700">{item.role}</p>
              <p className="text-xs leading-relaxed text-muted-foreground">{item.summary}</p>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
}
