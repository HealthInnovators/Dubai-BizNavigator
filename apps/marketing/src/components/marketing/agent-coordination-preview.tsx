"use client";

import { useState } from "react";
import {
  CheckCircle2,
  Compass,
  FileCheck2,
  Landmark,
  Layers,
  Scale,
  ShieldCheck,
  UserCheck,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

interface SpecialistNode {
  id: string;
  shortLabel: string;
  agentName: string;
  activity: string;
  status: string;
  deliverable: string;
  officialSource: string;
  checkpointNote: string;
}

const SPECIALIST_NODES: SpecialistNode[] = [
  {
    id: "licensing",
    shortLabel: "Licensing",
    agentName: "Licensing Strategy Agent",
    activity: "Compares Dubai Mainland (DET) vs. Dubai Internet City & DMCC across 11 criteria",
    status: "Scored",
    deliverable: "Pathway Comparison Matrix",
    officialSource: "dubaidet.gov.ae • dic.ae",
    checkpointNote: "Checkpoint 1 pauses before locking jurisdiction choice.",
  },
  {
    id: "regulatory",
    shortLabel: "Regulatory",
    agentName: "Regulatory Research Agent",
    activity: "Verifies business activity codes, VAT threshold (AED 375k) & Corporate Tax rules",
    status: "Verified",
    deliverable: "Official Citation Brief",
    officialSource: "tax.gov.ae • moec.gov.ae",
    checkpointNote: "Change alerts require user review before updating plans.",
  },
  {
    id: "forms",
    shortLabel: "Documents",
    agentName: "Form Automation Agent",
    activity: "Compiles Trade Name, Initial Approval, UBO (109/2023) & MOA filing packs",
    status: "Flagged 1 Gap",
    deliverable: "Filing Pack (DOCX / PDF)",
    officialSource: "investindubai.gov.ae",
    checkpointNote: "Missing passport expiry flagged cleanly — never guessed.",
  },
  {
    id: "banking",
    shortLabel: "Banking",
    agentName: "Banking Readiness Agent",
    activity: "Builds 13-category KYB checklist, 17-section business plan & 12-month projections",
    status: "Ready",
    deliverable: "Bank-Ready Business Plan",
    officialSource: "u.ae • difc.ae",
    checkpointNote: "Partner bank submissions remain in preparation mode.",
  },
  {
    id: "auditor",
    shortLabel: "Audit Gate",
    agentName: "Compliance Auditor Agent",
    activity: "Verifies source URLs, completeness & sensitive-ID masking prior to sign-off",
    status: "Audit Passed",
    deliverable: "Pre-Export Audit Summary",
    officialSource: "Read-Only Verification",
    checkpointNote: "Checkpoint 2 requires final founder approval before export.",
  },
];

export function AgentCoordinationPreview() {
  const [selectedId, setSelectedId] = useState<string>("licensing");
  const active = SPECIALIST_NODES.find((n) => n.id === selectedId) ?? SPECIALIST_NODES[0]!;

  return (
    <div className="rounded-2xl border border-navy-700 bg-navy-900 p-5 text-surface-dark-foreground shadow-mockup sm:p-6">
      {/* Top Demo Workspace Bar */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-navy-700 pb-4">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg border border-navy-700 bg-navy-800 text-gold-500">
            <Compass className="h-4 w-4" aria-hidden="true" />
          </div>
          <div>
            <p className="text-xs font-semibold text-white">Meridian Cloud Advisory (Demo)</p>
            <p className="font-mono text-[10px] text-slate-400">
              Illustrative Demo Content &bull; Connected Journey
            </p>
          </div>
        </div>
        <Badge variant="darkEmerald" className="text-[11px]">
          <ShieldCheck className="h-3 w-3" aria-hidden="true" />
          Human-Gated Control
        </Badge>
      </div>

      {/* Central Orchestrator + Connected Specialist Schematic */}
      <div className="mt-5 space-y-3">
        <div className="mx-auto flex max-w-xs items-center justify-between gap-3 rounded-xl border border-gold-500/45 bg-navy-800 px-4 py-2.5 shadow-xs">
          <div className="flex items-center gap-2.5">
            <Layers className="h-4 w-4 text-gold-500" aria-hidden="true" />
            <div>
              <p className="text-xs font-semibold text-white">BizNavigator Orchestrator</p>
              <p className="font-mono text-[10px] text-slate-300">
                Coordinates specialists &amp; checkpoints
              </p>
            </div>
          </div>
          <span className="h-2 w-2 rounded-full bg-teal-400" aria-hidden="true" />
        </div>

        {/* SVG Geometric Connector Lines */}
        <div className="hidden sm:block" aria-hidden="true">
          <svg viewBox="0 0 500 28" className="h-6 w-full text-navy-700" preserveAspectRatio="none">
            <line x1="250" y1="0" x2="250" y2="14" stroke="currentColor" strokeWidth="1.5" />
            <line x1="50" y1="14" x2="450" y2="14" stroke="currentColor" strokeWidth="1.5" />
            <line x1="50" y1="14" x2="50" y2="28" stroke="currentColor" strokeWidth="1.5" />
            <line x1="150" y1="14" x2="150" y2="28" stroke="currentColor" strokeWidth="1.5" />
            <line x1="250" y1="14" x2="250" y2="28" stroke="currentColor" strokeWidth="1.5" />
            <line x1="350" y1="14" x2="350" y2="28" stroke="currentColor" strokeWidth="1.5" />
            <line x1="450" y1="14" x2="450" y2="28" stroke="currentColor" strokeWidth="1.5" />
          </svg>
        </div>

        {/* Five Specialist Selector Nodes */}
        <div
          className="grid grid-cols-2 gap-2 sm:grid-cols-5"
          role="tablist"
          aria-label="Inspect specialist nodes in coordinated setup workspace"
        >
          {SPECIALIST_NODES.map((node) => {
            const isSelected = node.id === active.id;
            return (
              <button
                key={node.id}
                type="button"
                role="tab"
                aria-selected={isSelected}
                onClick={() => setSelectedId(node.id)}
                className={cn(
                  "rounded-xl border px-2.5 py-2.5 text-left",
                  isSelected
                    ? "border-gold-500 bg-navy-800 text-white shadow-xs"
                    : "border-navy-700 bg-navy-950/60 text-slate-300 hover:border-slate-500 hover:text-white"
                )}
              >
                <p className="text-[11px] font-semibold leading-tight">{node.shortLabel}</p>
                <p className="mt-1 font-mono text-[10px] text-teal-400">{node.status}</p>
              </button>
            );
          })}
        </div>
      </div>

      {/* Connected Activity & Deliverable Detail Panel */}
      <div className="mt-4 space-y-3.5 rounded-xl border border-navy-700 bg-navy-950/75 p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <span className="inline-flex items-center gap-1.5 font-mono text-xs text-gold-500">
            <Scale className="h-3.5 w-3.5" aria-hidden="true" />
            {active.agentName}
          </span>
          <span className="inline-flex items-center gap-1 text-[11px] font-medium text-teal-400">
            <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
            {active.status}
          </span>
        </div>

        <p className="text-xs leading-relaxed text-slate-200">{active.activity}</p>

        <div className="grid gap-2.5 border-t border-navy-700 pt-3 sm:grid-cols-2">
          <div className="rounded-lg border border-navy-700 bg-navy-900/90 p-2.5">
            <p className="flex items-center gap-1.5 font-mono text-[10px] uppercase tracking-wider text-slate-400">
              <FileCheck2 className="h-3 w-3 text-gold-500" aria-hidden="true" />
              Workspace Output
            </p>
            <p className="mt-1 font-mono text-xs text-white">{active.deliverable}</p>
          </div>
          <div className="rounded-lg border border-navy-700 bg-navy-900/90 p-2.5">
            <p className="flex items-center gap-1.5 font-mono text-[10px] uppercase tracking-wider text-slate-400">
              <Landmark className="h-3 w-3 text-teal-400" aria-hidden="true" />
              Authoritative Source
            </p>
            <p className="mt-1 font-mono text-xs text-slate-200">{active.officialSource}</p>
          </div>
        </div>

        <div className="flex items-start gap-2 rounded-lg border border-gold-500/30 bg-gold-500/10 px-3 py-2 text-xs text-slate-100">
          <UserCheck className="mt-0.5 h-3.5 w-3.5 shrink-0 text-gold-500" aria-hidden="true" />
          <span>{active.checkpointNote}</span>
        </div>
      </div>

      <div className="mt-4 flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-400">
        <span>Illustrative Demo Workspace &bull; Zero automated payments</span>
        <span className="font-mono text-teal-400">Checkpoint 1 &amp; 2 Enforced</span>
      </div>
    </div>
  );
}
