"use client";

import { useState } from "react";
import {
  AlertCircle,
  CalendarClock,
  CheckCircle2,
  ClipboardList,
  ExternalLink,
  FileCheck2,
  FolderKanban,
  LayoutDashboard,
  Scale,
  ShieldCheck,
  UserCheck,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

type MockupViewId =
  "dashboard" | "profile" | "licensing" | "timeline" | "regulatory" | "documents" | "compliance";

interface MockupTab {
  id: MockupViewId;
  label: string;
}

const MOCKUP_TABS: MockupTab[] = [
  { id: "dashboard", label: "Setup Dashboard" },
  { id: "profile", label: "Business Profile" },
  { id: "licensing", label: "Licensing Comparison" },
  { id: "timeline", label: "Execution Timeline" },
  { id: "regulatory", label: "Regulatory Research" },
  { id: "documents", label: "Document Prep" },
  { id: "compliance", label: "Compliance Checklist" },
];

export function ProductMockupSuite() {
  const [activeView, setActiveView] = useState<MockupViewId>("dashboard");

  return (
    <div className="overflow-hidden rounded-2xl border border-navy-700 bg-navy-900 text-surface-dark-foreground shadow-mockup">
      {/* Persistent Demo Workspace Header */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-navy-700 bg-navy-950 px-5 py-3.5 sm:px-6">
        <div className="flex flex-wrap items-center gap-3">
          <div className="flex items-center gap-2">
            <LayoutDashboard className="h-4 w-4 text-gold-500" aria-hidden="true" />
            <span className="text-xs font-semibold text-white">
              Workspace: Meridian Cloud Advisory (Demo)
            </span>
          </div>
          <Badge variant="dark" className="font-mono text-[10px] uppercase">
            Illustrative Demo Data Only
          </Badge>
        </div>
        <span className="font-mono text-[11px] text-teal-400">
          Checkpoint 1 Confirmed &bull; Preparation Mode
        </span>
      </div>

      {/* Interactive View Switcher */}
      <div
        className="flex flex-wrap gap-1.5 border-b border-navy-700 bg-navy-900/95 px-4 py-3 sm:px-6"
        role="tablist"
        aria-label="Product dashboard preview views"
      >
        {MOCKUP_TABS.map((tab) => {
          const isActive = tab.id === activeView;
          return (
            <button
              key={tab.id}
              type="button"
              role="tab"
              aria-selected={isActive}
              onClick={() => setActiveView(tab.id)}
              className={cn(
                "rounded-lg px-3 py-1.5 text-xs font-medium",
                isActive
                  ? "bg-gold-500 text-navy-950 font-semibold"
                  : "bg-navy-800/70 text-slate-300 hover:bg-navy-800 hover:text-white"
              )}
            >
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* View Content Area */}
      <div className="p-5 sm:p-8">
        {activeView === "dashboard" && (
          <div className="space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h3 className="text-lg font-semibold text-white">
                  Business Setup Dashboard (Demo)
                </h3>
                <p className="text-xs text-slate-300">
                  Overview of pathway progress, pending founder confirmations, and prepared exports.
                </p>
              </div>
              <Badge variant="darkEmerald">Stage 06 of 08 Active</Badge>
            </div>

            <div className="grid gap-4 sm:grid-cols-3">
              <div className="rounded-xl border border-navy-700 bg-navy-950/70 p-4">
                <p className="font-mono text-[11px] uppercase text-slate-400">
                  Confirmed Jurisdiction
                </p>
                <p className="mt-1.5 text-sm font-semibold text-white">
                  Dubai Internet City (Free Zone)
                </p>
                <p className="mt-1 text-xs text-teal-400">Locked at Checkpoint 1</p>
              </div>
              <div className="rounded-xl border border-navy-700 bg-navy-950/70 p-4">
                <p className="font-mono text-[11px] uppercase text-slate-400">Document Readiness</p>
                <p className="mt-1.5 text-sm font-semibold text-white">
                  4 / 5 Filing Sections Drafted
                </p>
                <p className="mt-1 text-xs text-gold-500">1 missing passport expiry flagged</p>
              </div>
              <div className="rounded-xl border border-navy-700 bg-navy-950/70 p-4">
                <p className="font-mono text-[11px] uppercase text-slate-400">Banking Prep</p>
                <p className="mt-1.5 text-sm font-semibold text-white">
                  17-Section Business Plan Ready
                </p>
                <p className="mt-1 text-xs text-slate-300">Awaiting Checkpoint 2 Sign-Off</p>
              </div>
            </div>

            <div className="rounded-xl border border-navy-700 bg-navy-950/60 p-4 space-y-3">
              <p className="text-xs font-semibold uppercase tracking-wider text-slate-300">
                Next Founder Actions
              </p>
              <div className="grid gap-2.5 sm:grid-cols-2">
                <div className="flex items-center justify-between rounded-lg border border-navy-700 bg-navy-900 px-3.5 py-2.5 text-xs">
                  <span className="text-slate-200">Supply Co-Founder Passport Expiry Date</span>
                  <span className="font-mono text-gold-500">Action Needed</span>
                </div>
                <div className="flex items-center justify-between rounded-lg border border-navy-700 bg-navy-900 px-3.5 py-2.5 text-xs">
                  <span className="text-slate-200">Review Checkpoint 2 Dossier Export</span>
                  <span className="font-mono text-teal-400">Ready for Review</span>
                </div>
              </div>
            </div>
          </div>
        )}

        {activeView === "profile" && (
          <div className="space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h3 className="text-lg font-semibold text-white">
                  Entrepreneur &amp; Business Profile (Demo)
                </h3>
                <p className="text-xs text-slate-300">
                  Saved intake context shared across licensing, document prep, banking, and tax
                  specialists.
                </p>
              </div>
              <Badge variant="darkEmerald">9-Step Intake Saved</Badge>
            </div>

            <div className="grid gap-3.5 sm:grid-cols-2 lg:grid-cols-3">
              {[
                { label: "Planned Entity Name", value: "Meridian Cloud Advisory FZCO (Demo)" },
                { label: "Primary Business Activity", value: "B2B Cloud Software & Advisory" },
                { label: "Customer Geography", value: "International B2B + GCC Clients" },
                { label: "Planned Year 1 Visas", value: "4 UAE Residency Visas" },
                { label: "Workspace Preference", value: "Flexi-Desk Start -> Dedicated Suite" },
                { label: "Shareholding Structure", value: "2 Individual Founders (60% / 40%)" },
              ].map((field) => (
                <div
                  key={field.label}
                  className="rounded-xl border border-navy-700 bg-navy-950/75 p-4"
                >
                  <p className="font-mono text-[10px] uppercase tracking-wider text-slate-400">
                    {field.label}
                  </p>
                  <p className="mt-1.5 text-sm font-medium text-white">{field.value}</p>
                </div>
              ))}
            </div>
          </div>
        )}

        {activeView === "licensing" && (
          <div className="space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h3 className="text-lg font-semibold text-white">
                  Licensing Recommendation Comparison (Demo)
                </h3>
                <p className="text-xs text-slate-300">
                  Illustrative side-by-side matrix separating authority fees from operational
                  estimates.
                </p>
              </div>
              <Badge variant="dark">11 Weighted Criteria</Badge>
            </div>

            <div className="grid gap-4 md:grid-cols-2">
              <div className="rounded-xl border border-teal-400/50 bg-navy-950/80 p-5 space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-sm font-bold text-white">
                    Option A: Dubai Internet City (Free Zone)
                  </span>
                  <Badge variant="darkEmerald">Confirmed Fit</Badge>
                </div>
                <p className="text-xs text-slate-300">
                  Strong alignment for B2B software advisory serving regional/global clients with
                  flexi-desk startup premises.
                </p>
                <div className="space-y-1.5 border-t border-navy-700 pt-3 text-xs">
                  <div className="flex justify-between">
                    <span className="text-slate-400">Official Authority Fees (Est. Demo)</span>
                    <span className="font-mono text-white">AED 18,500 – 24,000</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">Flexi-Desk &amp; Visa Est.</span>
                    <span className="font-mono text-slate-200">AED 16,000 – 22,000</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">Onshore UAE Retail</span>
                    <span className="font-mono text-gold-500">
                      Requires Distributor / DET Permit
                    </span>
                  </div>
                </div>
              </div>

              <div className="rounded-xl border border-navy-700 bg-navy-950/60 p-5 space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-sm font-bold text-white">
                    Option B: Dubai Mainland (DET LLC)
                  </span>
                  <Badge variant="outline" className="border-navy-700 text-slate-300">
                    Alternative Track
                  </Badge>
                </div>
                <p className="text-xs text-slate-300">
                  Best if signing direct UAE government tenders or operating physical onshore client
                  offices from day one.
                </p>
                <div className="space-y-1.5 border-t border-navy-700 pt-3 text-xs">
                  <div className="flex justify-between">
                    <span className="text-slate-400">Official Authority Fees (Est. Demo)</span>
                    <span className="font-mono text-white">AED 14,000 – 19,500</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">Physical Ejari Lease Est.</span>
                    <span className="font-mono text-slate-200">AED 25,000 – 45,000+</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">Onshore UAE Access</span>
                    <span className="font-mono text-teal-400">Direct UAE Trading Permitted</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {activeView === "timeline" && (
          <div className="space-y-5">
            <div>
              <h3 className="text-lg font-semibold text-white">Agent Execution Timeline (Demo)</h3>
              <p className="text-xs text-slate-300">
                Coordinated handoffs across specialist roles with explicit founder pauses.
              </p>
            </div>
            <div className="space-y-2.5">
              {[
                {
                  step: "01",
                  actor: "BizNavigator Orchestrator",
                  note: "Loaded saved 9-step venture intake profile",
                  state: "Completed",
                },
                {
                  step: "02",
                  actor: "Licensing Strategy + Regulatory Research",
                  note: "Scored Free Zone vs. Mainland options with official UAE portal links",
                  state: "Completed",
                },
                {
                  step: "03",
                  actor: "Human Approval Checkpoint 1",
                  note: "Founder confirmed Dubai Internet City pathway",
                  state: "Approved",
                },
                {
                  step: "04",
                  actor: "Form Automation + Banking Readiness",
                  note: "Compiled registration pack, 17-section plan & 12-month financials",
                  state: "Draft Ready",
                },
                {
                  step: "05",
                  actor: "Compliance Auditor + Human Checkpoint 2",
                  note: "Verified source links; awaiting final founder sign-off prior to export",
                  state: "Pending Sign-Off",
                },
              ].map((row) => (
                <div
                  key={row.step}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-navy-700 bg-navy-950/70 px-4 py-3 text-xs"
                >
                  <div className="flex items-center gap-3">
                    <span className="font-mono font-bold text-gold-500">{row.step}</span>
                    <div>
                      <p className="font-semibold text-white">{row.actor}</p>
                      <p className="text-slate-300">{row.note}</p>
                    </div>
                  </div>
                  <Badge variant={row.state === "Pending Sign-Off" ? "dark" : "darkEmerald"}>
                    {row.state}
                  </Badge>
                </div>
              ))}
            </div>
          </div>
        )}

        {activeView === "regulatory" && (
          <div className="space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h3 className="text-lg font-semibold text-white">
                  Regulatory Research Results (Demo)
                </h3>
                <p className="text-xs text-slate-300">
                  Every statutory statement links directly to domain-verified UAE authority portals.
                </p>
              </div>
              <Badge variant="darkEmerald">
                <Scale className="h-3 w-3" aria-hidden="true" />
                Source Verified
              </Badge>
            </div>
            <div className="space-y-3">
              {[
                {
                  domain: "tax.gov.ae",
                  topic: "UAE Corporate Tax & Qualifying Free Zone Conditions",
                  finding:
                    "Standard 9% rate applies above AED 375,000 taxable profit. Free Zone 0% QFZP treatment requires qualifying income and substance compliance.",
                },
                {
                  domain: "tax.gov.ae",
                  topic: "Value Added Tax (VAT) Thresholds",
                  finding:
                    "Mandatory registration at AED 375,000 taxable supplies/imports over 12 months; voluntary registration at AED 187,500.",
                },
                {
                  domain: "moec.gov.ae",
                  topic: "Ultimate Beneficial Ownership (Cabinet Res. 109/2023)",
                  finding:
                    "Maintain UBO, partner, and nominee registers and notify registrar on structural updates.",
                },
              ].map((cite) => (
                <div
                  key={cite.topic}
                  className="rounded-xl border border-navy-700 bg-navy-950/75 p-4 space-y-1.5"
                >
                  <div className="flex items-center justify-between gap-2">
                    <p className="text-sm font-semibold text-white">{cite.topic}</p>
                    <span className="inline-flex items-center gap-1 font-mono text-[11px] text-teal-400">
                      {cite.domain}
                      <ExternalLink className="h-3 w-3" aria-hidden="true" />
                    </span>
                  </div>
                  <p className="text-xs leading-relaxed text-slate-300">{cite.finding}</p>
                </div>
              ))}
            </div>
          </div>
        )}

        {activeView === "documents" && (
          <div className="space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h3 className="text-lg font-semibold text-white">
                  Document Preparation Progress (Demo)
                </h3>
                <p className="text-xs text-slate-300">
                  Structured packs compiled from uploads — missing KYC fields are flagged
                  transparently.
                </p>
              </div>
              <Badge variant="dark">Zero Guessing Policy</Badge>
            </div>

            <div className="space-y-2.5">
              {[
                {
                  doc: "Trade Name Reservation Candidates (3 Options)",
                  status: "Ready for Review",
                  ok: true,
                },
                {
                  doc: "Initial Approval Application Payload (DIC)",
                  status: "Ready for Review",
                  ok: true,
                },
                {
                  doc: "UBO & Shareholding Declaration (Cabinet Res. 109/2023)",
                  status: "Missing Co-Founder Passport Expiry",
                  ok: false,
                },
                {
                  doc: "MOA Preparation Sheet & Signing Checklist",
                  status: "Draft Compiled",
                  ok: true,
                },
                {
                  doc: "17-Section Corporate Banking Business Plan (PDF)",
                  status: "Audit Checked",
                  ok: true,
                },
              ].map((item) => (
                <div
                  key={item.doc}
                  className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-navy-700 bg-navy-950/70 px-4 py-3 text-xs"
                >
                  <span className="flex items-center gap-2.5 font-medium text-white">
                    <FolderKanban className="h-4 w-4 text-gold-500" aria-hidden="true" />
                    {item.doc}
                  </span>
                  <span
                    className={cn(
                      "inline-flex items-center gap-1.5 font-mono text-[11px]",
                      item.ok ? "text-teal-400" : "text-gold-500"
                    )}
                  >
                    {item.ok ? (
                      <FileCheck2 className="h-3.5 w-3.5" aria-hidden="true" />
                    ) : (
                      <AlertCircle className="h-3.5 w-3.5" aria-hidden="true" />
                    )}
                    {item.status}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}

        {activeView === "compliance" && (
          <div className="space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h3 className="text-lg font-semibold text-white">
                  Ongoing UAE Compliance Checklist (Demo)
                </h3>
                <p className="text-xs text-slate-300">
                  Calendar milestones generated for post-incorporation governance and tax awareness.
                </p>
              </div>
              <Badge variant="darkEmerald">
                <CalendarClock className="h-3 w-3" aria-hidden="true" />
                Reminders Active
              </Badge>
            </div>

            <div className="grid gap-3 sm:grid-cols-2">
              {[
                {
                  task: "FTA Corporate Tax Registration",
                  cadence: "Post-incorporation statutory window",
                  status: "Scheduled Alert",
                },
                {
                  task: "VAT Taxable Supplies Threshold Monitor",
                  cadence: "Track rolling 12-month revenue vs. AED 375k",
                  status: "Active Monitor",
                },
                {
                  task: "UBO Register & Authority Update Check",
                  cadence: "Maintain on formation + any cap-table change",
                  status: "Prepared",
                },
                {
                  task: "Trade Licence & Flexi-Desk Annual Renewal",
                  cadence: "30-day & 14-day workspace reminder",
                  status: "Calendar Set",
                },
              ].map((item) => (
                <div
                  key={item.task}
                  className="rounded-xl border border-navy-700 bg-navy-950/75 p-4 space-y-2"
                >
                  <div className="flex items-start justify-between gap-2">
                    <span className="flex items-center gap-2 text-xs font-semibold text-white">
                      <ClipboardList className="h-4 w-4 text-teal-400" aria-hidden="true" />
                      {item.task}
                    </span>
                    <CheckCircle2 className="h-4 w-4 shrink-0 text-teal-400" aria-hidden="true" />
                  </div>
                  <p className="text-[11px] text-slate-300">{item.cadence}</p>
                  <p className="font-mono text-[10px] uppercase text-gold-500">{item.status}</p>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Bottom Safety Footer inside Mockup */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-navy-700 bg-navy-950/90 px-5 py-3 text-[11px] text-slate-400 sm:px-6">
        <span className="inline-flex items-center gap-1.5">
          <UserCheck className="h-3.5 w-3.5 text-teal-400" aria-hidden="true" />
          Illustrative demo workflow — actual outputs reflect your verified business data.
        </span>
        <span className="inline-flex items-center gap-1.5 font-mono text-slate-300">
          <ShieldCheck className="h-3.5 w-3.5 text-gold-500" aria-hidden="true" />
          Automated portal payments blocked
        </span>
      </div>
    </div>
  );
}
