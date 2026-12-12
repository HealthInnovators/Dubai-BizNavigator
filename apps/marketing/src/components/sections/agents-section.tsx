import Link from "next/link";
import { ArrowRight, Layers } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { buttonVariants } from "@/components/ui/button";
import { Reveal } from "@/components/ui/reveal";
import { SectionHeader } from "@/components/ui/section-header";
import { AI_AGENT_ARCHITECTURE } from "@/data/platform";

export function AgentsSection() {
  const orchestrator = AI_AGENT_ARCHITECTURE[0]!;
  const specialists = AI_AGENT_ARCHITECTURE.slice(1);

  return (
    <section className="border-b border-navy-700 bg-navy-900 py-16 text-surface-dark-foreground sm:py-24">
      <div className="mx-auto max-w-7xl space-y-12 px-5 sm:px-6 lg:px-8">
        <Reveal className="flex flex-col justify-between gap-6 md:flex-row md:items-end">
          <SectionHeader
            dark
            eyebrow="Meet Your AI Agents"
            title="A central orchestrator coordinating five dedicated specialists"
            description="Each specialist focuses on one discipline — licensing strategy, official research, forms, banking readiness, or quality audit — while the orchestrator keeps your journey synchronized."
          />
          <Link
            href="/ai-agents"
            className={buttonVariants({ variant: "darkOutline", size: "default" })}
          >
            Explore Agent Architecture
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </Reveal>

        {/* Central Orchestrator Coordination Hub */}
        <Reveal>
          <div className="mx-auto max-w-3xl rounded-2xl border border-gold-500/45 bg-navy-800 p-6 shadow-sm">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-gold-500/40 bg-navy-900 text-gold-500">
                  <Layers className="h-5 w-5" aria-hidden="true" />
                </div>
                <div>
                  <Badge variant="dark" className="font-mono text-[10px] uppercase">
                    Central Coordinator
                  </Badge>
                  <h3 className="mt-1 text-lg font-semibold text-white">{orchestrator.name}</h3>
                </div>
              </div>
              <span className="font-mono text-xs text-teal-400">Enforces Human Checkpoints</span>
            </div>
            <p className="mt-3 text-sm leading-relaxed text-slate-300">
              {orchestrator.whatItDoes} {orchestrator.howItCollaborates}
            </p>
          </div>
        </Reveal>

        {/* Connector Diagram Line */}
        <div className="hidden lg:block -my-6" aria-hidden="true">
          <svg
            viewBox="0 0 1000 36"
            className="h-8 w-full text-navy-700"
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

        {/* 5 Coordinated Specialist Agents */}
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-5">
          {specialists.map((agent, idx) => (
            <Reveal key={agent.id} delayMs={idx * 50}>
              <div className="flex h-full flex-col justify-between rounded-2xl border border-navy-700 bg-navy-950/60 p-5">
                <div className="space-y-2">
                  <span className="font-mono text-xs text-gold-500">
                    0{idx + 1} &bull; {agent.roleLabel}
                  </span>
                  <h3 className="text-base font-semibold text-white">{agent.name}</h3>
                  <p className="text-xs leading-relaxed text-surface-dark-muted">
                    {agent.whatItDoes}
                  </p>
                </div>
                <p className="mt-4 border-t border-navy-700 pt-3 text-[11px] leading-relaxed text-slate-300">
                  <strong className="text-teal-400">Safeguard:</strong> {agent.safeguard}
                </p>
              </div>
            </Reveal>
          ))}
        </div>
      </div>
    </section>
  );
}
