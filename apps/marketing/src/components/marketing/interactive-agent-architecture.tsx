"use client";

import { useState } from "react";
import {
  CheckCircle2,
  ClipboardList,
  Database,
  FileOutput,
  GitMerge,
  Layers,
  Lock,
  Sparkles,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { AI_AGENT_ARCHITECTURE } from "@/data/platform";
import { trackConversionEvent } from "@/lib/analytics";
import { cn } from "@/lib/utils";

export function InteractiveAgentArchitecture() {
  const orchestrator = AI_AGENT_ARCHITECTURE[0]!;
  const specialists = AI_AGENT_ARCHITECTURE.slice(1);
  const [selectedId, setSelectedId] = useState<string>("licensing-strategist");

  function handleSelectAgent(agentId: string) {
    setSelectedId(agentId);
    trackConversionEvent("agent_page_interaction", {
      interaction: "inspect_agent",
      agentId,
    });
  }

  const active =
    AI_AGENT_ARCHITECTURE.find((agent) => agent.id === selectedId) ?? AI_AGENT_ARCHITECTURE[1]!;

  return (
    <div className="space-y-8">
      {/* Interactive Architecture Map */}
      <div className="rounded-3xl border border-navy-700 bg-navy-900 p-6 text-surface-dark-foreground shadow-mockup sm:p-8">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-navy-700 pb-4">
          <p className="text-xs font-semibold uppercase tracking-wider text-gold-500">
            Click Any Agent to Inspect Responsibilities &amp; Handoffs
          </p>
          <Badge variant="darkEmerald" className="font-mono text-[10px]">
            Interactive System Map
          </Badge>
        </div>

        {/* Center Orchestrator Node */}
        <div className="mt-6 flex justify-center">
          <button
            type="button"
            aria-pressed={selectedId === orchestrator.id}
            onClick={() => handleSelectAgent(orchestrator.id)}
            className={cn(
              "w-full max-w-md rounded-2xl border p-4 text-left",
              selectedId === orchestrator.id
                ? "border-gold-500 bg-navy-800 shadow-sm ring-2 ring-gold-500/40"
                : "border-gold-500/40 bg-navy-800/75 hover:border-gold-500"
            )}
          >
            <div className="flex items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-gold-500/40 bg-navy-900 text-gold-500">
                  <Layers className="h-4 w-4" aria-hidden="true" />
                </div>
                <div>
                  <p className="font-mono text-[10px] uppercase tracking-wider text-gold-500">
                    Central Coordinator
                  </p>
                  <p className="text-sm font-bold text-white">{orchestrator.name}</p>
                </div>
              </div>
              <Badge variant="darkEmerald" className="text-[10px]">
                Inspect
              </Badge>
            </div>
          </button>
        </div>

        {/* Geometric SVG Connector Lines */}
        <div className="hidden lg:block" aria-hidden="true">
          <svg
            viewBox="0 0 1000 36"
            className="h-9 w-full text-navy-700"
            preserveAspectRatio="none"
          >
            <line x1="500" y1="0" x2="500" y2="18" stroke="currentColor" strokeWidth="1.5" />
            <line x1="100" y1="18" x2="900" y2="18" stroke="currentColor" strokeWidth="1.5" />
            <line x1="100" y1="18" x2="100" y2="36" stroke="currentColor" strokeWidth="1.5" />
            <line x1="300" y1="18" x2="300" y2="36" stroke="currentColor" strokeWidth="1.5" />
            <line x1="500" y1="18" x2="500" y2="36" stroke="currentColor" strokeWidth="1.5" />
            <line x1="700" y1="18" x2="700" y2="36" stroke="currentColor" strokeWidth="1.5" />
            <line x1="900" y1="18" x2="900" y2="36" stroke="currentColor" strokeWidth="1.5" />
          </svg>
        </div>

        {/* 5 Connected Specialist Nodes */}
        <div
          className="mt-4 grid gap-3 sm:grid-cols-2 lg:mt-0 lg:grid-cols-5"
          role="tablist"
          aria-label="Select AI agent to inspect"
        >
          {specialists.map((agent, idx) => {
            const isActive = selectedId === agent.id;
            return (
              <button
                key={agent.id}
                type="button"
                role="tab"
                aria-selected={isActive}
                onClick={() => handleSelectAgent(agent.id)}
                className={cn(
                  "flex flex-col justify-between rounded-xl border p-4 text-left",
                  isActive
                    ? "border-gold-500 bg-navy-800 text-white ring-2 ring-gold-500/35"
                    : "border-navy-700 bg-navy-950/70 text-slate-300 hover:border-slate-500 hover:text-white"
                )}
              >
                <div className="space-y-1.5">
                  <span className="font-mono text-[11px] text-teal-400">0{idx + 1}</span>
                  <p className="text-sm font-semibold leading-snug text-white">{agent.name}</p>
                  <p className="text-[11px] text-slate-400">{agent.roleLabel}</p>
                </div>
                <span className="mt-3 font-mono text-[10px] uppercase tracking-wider text-gold-500">
                  {isActive ? "Selected" : "Inspect Role →"}
                </span>
              </button>
            );
          })}
        </div>
      </div>

      {/* Selected Agent Inspector Panel */}
      <Card className="border-navy-900/20 shadow-md">
        <CardContent className="space-y-6 p-6 sm:p-8">
          <div className="flex flex-wrap items-start justify-between gap-4 border-b border-border pb-5">
            <div className="space-y-2">
              <Badge variant="accent" className="font-mono text-[11px]">
                {active.roleLabel}
              </Badge>
              <h3 className="text-2xl font-bold tracking-tight text-foreground">{active.name}</h3>
              <p className="max-w-3xl text-sm leading-relaxed text-muted-foreground">
                {active.whatItDoes}
              </p>
            </div>
            <div className="rounded-xl border border-teal-700/25 bg-teal-100 px-3.5 py-2 text-xs font-medium text-navy-900">
              <span className="inline-flex items-center gap-1.5 font-semibold text-teal-700">
                <Lock className="h-3.5 w-3.5" aria-hidden="true" />
                Boundary:
              </span>{" "}
              {active.safeguard}
            </div>
          </div>

          <div className="grid gap-6 md:grid-cols-2">
            {/* Responsibilities */}
            <div className="space-y-2.5 rounded-xl border border-border bg-background/60 p-5">
              <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-navy-900">
                <ClipboardList className="h-4 w-4 text-gold-700" aria-hidden="true" />
                Responsibilities
              </p>
              <ul className="space-y-2">
                {active.responsibilities.map((item) => (
                  <li key={item} className="flex items-start gap-2 text-sm text-slate-700">
                    <CheckCircle2
                      className="mt-0.5 h-4 w-4 shrink-0 text-teal-700"
                      aria-hidden="true"
                    />
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </div>

            {/* Example Tasks */}
            <div className="space-y-2.5 rounded-xl border border-border bg-background/60 p-5">
              <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-navy-900">
                <Sparkles className="h-4 w-4 text-gold-700" aria-hidden="true" />
                Example Tasks
              </p>
              <ul className="space-y-2">
                {active.exampleTasks.map((task) => (
                  <li key={task} className="flex items-start gap-2 text-sm text-slate-700">
                    <CheckCircle2
                      className="mt-0.5 h-4 w-4 shrink-0 text-gold-700"
                      aria-hidden="true"
                    />
                    <span>{task}</span>
                  </li>
                ))}
              </ul>
            </div>

            {/* Inputs It Needs */}
            <div className="space-y-2.5 rounded-xl border border-border bg-secondary/40 p-5">
              <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-navy-900">
                <Database className="h-4 w-4 text-teal-700" aria-hidden="true" />
                Inputs It Needs
              </p>
              <ul className="space-y-2">
                {active.informationUsed.map((input) => (
                  <li key={input} className="text-sm leading-relaxed text-slate-700">
                    &bull; {input}
                  </li>
                ))}
              </ul>
            </div>

            {/* Outputs It Produces */}
            <div className="space-y-2.5 rounded-xl border border-border bg-secondary/40 p-5">
              <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-navy-900">
                <FileOutput className="h-4 w-4 text-teal-700" aria-hidden="true" />
                Outputs It Produces
              </p>
              <ul className="space-y-2">
                {active.outputsProduced.map((output) => (
                  <li key={output} className="text-sm leading-relaxed text-slate-700">
                    &bull; {output}
                  </li>
                ))}
              </ul>
            </div>
          </div>

          <div className="rounded-xl border border-gold-500/35 bg-gold-100 p-4">
            <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-navy-900">
              <GitMerge className="h-4 w-4 text-gold-700" aria-hidden="true" />
              How It Collaborates With Other Agents
            </p>
            <p className="mt-1.5 text-sm leading-relaxed text-navy-800">
              {active.howItCollaborates}
            </p>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
