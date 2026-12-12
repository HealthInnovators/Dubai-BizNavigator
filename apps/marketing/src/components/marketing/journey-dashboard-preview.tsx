import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  Clock,
  Compass,
  FileText,
  LayoutDashboard,
  ShieldCheck,
  UserCheck,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";

export function JourneyDashboardPreview() {
  return (
    <div className="overflow-hidden rounded-2xl border border-navy-700 bg-navy-900 text-surface-dark-foreground shadow-mockup">
      {/* Persistent Demo Header */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-navy-700 bg-navy-950 px-5 py-3.5 sm:px-6">
        <div className="flex flex-wrap items-center gap-3">
          <div className="flex items-center gap-2">
            <LayoutDashboard className="h-4 w-4 text-gold-500" aria-hidden="true" />
            <span className="text-xs font-semibold text-white">
              Business Establishment Dashboard — Meridian Cloud Advisory (Demo)
            </span>
          </div>
          <Badge variant="dark" className="font-mono text-[10px] uppercase">
            Illustrative Demo Data
          </Badge>
        </div>
        <span className="font-mono text-[11px] text-teal-400">
          Preparation Mode &bull; No Auto-Submissions
        </span>
      </div>

      {/* Six Required Dashboard Panels */}
      <div className="grid gap-5 p-5 sm:p-8 lg:grid-cols-2">
        {/* 1. Completed tasks */}
        <div className="rounded-xl border border-navy-700 bg-navy-950/70 p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="flex items-center gap-2 text-sm font-semibold text-white">
              <CheckCircle2 className="h-4 w-4 text-teal-400" aria-hidden="true" />
              Completed Tasks
            </h3>
            <Badge variant="darkEmerald" className="text-[10px]">
              3 Done
            </Badge>
          </div>
          <ul className="space-y-2 text-xs text-slate-300">
            <li className="flex items-center justify-between rounded-lg border border-navy-700/80 bg-navy-900 px-3 py-2">
              <span>Business idea &amp; 9-step profile intake</span>
              <span className="font-mono text-teal-400">Saved</span>
            </li>
            <li className="flex items-center justify-between rounded-lg border border-navy-700/80 bg-navy-900 px-3 py-2">
              <span>Mainland vs. Free Zone strategy &amp; portal citations</span>
              <span className="font-mono text-teal-400">Verified</span>
            </li>
            <li className="flex items-center justify-between rounded-lg border border-navy-700/80 bg-navy-900 px-3 py-2">
              <span>Checkpoint 1: Target jurisdiction confirmed</span>
              <span className="font-mono text-teal-400">Approved</span>
            </li>
          </ul>
        </div>

        {/* 2. Pending tasks */}
        <div className="rounded-xl border border-navy-700 bg-navy-950/70 p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="flex items-center gap-2 text-sm font-semibold text-white">
              <Clock className="h-4 w-4 text-gold-500" aria-hidden="true" />
              Pending Tasks
            </h3>
            <Badge variant="dark" className="text-[10px]">
              2 Items
            </Badge>
          </div>
          <ul className="space-y-2 text-xs text-slate-300">
            <li className="flex items-center justify-between gap-2 rounded-lg border border-navy-700/80 bg-navy-900 px-3 py-2">
              <span>Enter co-founder passport expiry date</span>
              <span className="inline-flex items-center gap-1 font-mono text-gold-500">
                <AlertCircle className="h-3.5 w-3.5" aria-hidden="true" />
                Missing Info
              </span>
            </li>
            <li className="flex items-center justify-between gap-2 rounded-lg border border-navy-700/80 bg-navy-900 px-3 py-2">
              <span>Attach sample customer contract for KYB pack</span>
              <span className="font-mono text-slate-400">Recommended</span>
            </li>
          </ul>
        </div>

        {/* 3. Documents */}
        <div className="rounded-xl border border-navy-700 bg-navy-950/70 p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="flex items-center gap-2 text-sm font-semibold text-white">
              <FileText className="h-4 w-4 text-gold-500" aria-hidden="true" />
              Documents
            </h3>
            <span className="font-mono text-[11px] text-slate-400">Workspace Files</span>
          </div>
          <ul className="space-y-2 text-xs text-slate-300">
            <li className="flex items-center justify-between rounded-lg border border-navy-700/80 bg-navy-900 px-3 py-2">
              <span>Registration Dossier (Trade Name, Initial Approval, UBO, MOA)</span>
              <span className="font-mono text-gold-500">Draft</span>
            </li>
            <li className="flex items-center justify-between rounded-lg border border-navy-700/80 bg-navy-900 px-3 py-2">
              <span>17-Section Corporate Banking Business Plan (PDF)</span>
              <span className="font-mono text-teal-400">Ready</span>
            </li>
            <li className="flex items-center justify-between rounded-lg border border-navy-700/80 bg-navy-900 px-3 py-2">
              <span>12-Month Financial Projection &amp; Compliance Calendar</span>
              <span className="font-mono text-teal-400">Ready</span>
            </li>
          </ul>
        </div>

        {/* 4. Recommendations */}
        <div className="rounded-xl border border-navy-700 bg-navy-950/70 p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="flex items-center gap-2 text-sm font-semibold text-white">
              <Compass className="h-4 w-4 text-teal-400" aria-hidden="true" />
              Recommendations
            </h3>
            <span className="font-mono text-[11px] text-teal-400">11 Criteria</span>
          </div>
          <div className="space-y-2 text-xs text-slate-300">
            <div className="rounded-lg border border-teal-400/35 bg-navy-900 px-3.5 py-2.5">
              <p className="font-semibold text-white">Confirmed: Dubai Internet City (Free Zone)</p>
              <p className="mt-1 text-slate-300">
                Fits international B2B software consultancy with Year 1 flexi-desk option; official
                fees separated from operational estimates.
              </p>
            </div>
            <div className="rounded-lg border border-navy-700/80 bg-navy-900 px-3.5 py-2">
              <p className="text-slate-300">
                Alternative noted: Dubai Mainland (DET Standard LLC) if direct UAE retail opens.
              </p>
            </div>
          </div>
        </div>

        {/* 5. Approval requests */}
        <div className="rounded-xl border border-gold-500/40 bg-navy-950/80 p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="flex items-center gap-2 text-sm font-semibold text-white">
              <UserCheck className="h-4 w-4 text-gold-500" aria-hidden="true" />
              Approval Requests
            </h3>
            <Badge variant="dark" className="text-[10px]">
              1 Action Pending
            </Badge>
          </div>
          <div className="rounded-lg border border-navy-700 bg-navy-900 p-3.5 space-y-2 text-xs">
            <p className="font-semibold text-white">
              Checkpoint 2: Authorize Registration &amp; Banking Pack Export
            </p>
            <p className="text-slate-300">
              Compliance Auditor verified official citations and identifier masking. Approve to
              unlock export — official portal upload and fee payment remain yours.
            </p>
          </div>
        </div>

        {/* 6. Next steps */}
        <div className="rounded-xl border border-navy-700 bg-navy-950/70 p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="flex items-center gap-2 text-sm font-semibold text-white">
              <ArrowRight className="h-4 w-4 text-teal-400" aria-hidden="true" />
              Next Steps
            </h3>
            <span className="font-mono text-[11px] text-slate-400">User-Directed</span>
          </div>
          <ol className="space-y-2 text-xs text-slate-300 list-decimal list-inside">
            <li>Approve Checkpoint 2 to export your prepared filing &amp; KYB bundles.</li>
            <li>Review final legal/tax wording with qualified UAE counsel if needed.</li>
            <li>
              Submit directly on the official authority portal and pay official fees directly.
            </li>
            <li>Track Corporate Tax, VAT, UBO &amp; renewal alerts in your workspace calendar.</li>
          </ol>
        </div>
      </div>

      {/* Explicit Boundary Footer */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-navy-700 bg-navy-950 px-5 py-3 text-[11px] text-slate-300 sm:px-6">
        <span className="inline-flex items-center gap-1.5">
          <ShieldCheck className="h-3.5 w-3.5 text-teal-400" aria-hidden="true" />
          Illustrative demo view — external government portals and corporate banks are not
          automatically filed to or directly connected.
        </span>
      </div>
    </div>
  );
}
