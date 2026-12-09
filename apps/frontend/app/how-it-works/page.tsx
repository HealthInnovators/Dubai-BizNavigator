import Link from "next/link";
import { PublicShell } from "@/components/layout/PublicShell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

const STAGES = [
  {
    step: "Stage 01",
    title: "9-Step Structured Business Intake",
    detail:
      "Capture business activities, target market scope (UAE onshore vs global), shareholding cap table, visa quotas, office preference, and available capital — with save-and-resume draft persistence.",
  },
  {
    step: "Stage 02",
    title: "Parallel Licensing & Official Portal Research",
    detail:
      "Licensing Strategist scores Mainland DET (Instant/Normal) and Free Zones (DIC, DMCC, DIFC, IFZA, CommerCity) while Regulatory Researcher verifies DET, FTA, and MoEC rules in parallel.",
  },
  {
    step: "Stage 03 — HITL Gate 1",
    title: "Founder Jurisdiction & Licence Selection",
    detail:
      "Workflow pauses durably via LangGraph checkpointing until the founder explicitly confirms or selects a jurisdiction option, locking the target authority with versioned audit logging.",
  },
  {
    step: "Stage 04",
    title: "Registration Dossier, Financials & Banking Readiness",
    detail:
      "Form Automation validates KYC/UBO (Res. 109/2023) & MOA payloads via authority adapters while Banking Readiness builds your 17-section business plan and deterministic 12-month financial projections.",
  },
  {
    step: "Stage 05 — HITL Gate 2",
    title: "Compliance Audit & Explicit Approval Before Dispatch",
    detail:
      "Read-only Compliance Auditor checks citations, PII redaction, and mathematical consistency. Consequential portal exports or sandbox bank dispatches always require final Gate 2 confirmation.",
  },
];

export default function HowItWorksPage() {
  return (
    <PublicShell>
      <div className="mx-auto max-w-5xl px-6 py-16 space-y-10">
        <div className="space-y-3">
          <Badge className="border-primary/40 bg-primary/15 text-primary">
            Workflow Governance
          </Badge>
          <h1 className="text-3xl font-bold tracking-tight sm:text-4xl">
            How Dubai BizNavigator Works
          </h1>
          <p className="text-muted-foreground">
            Durable multi-agent orchestration backed by PostgreSQL checkpoints, verified UAE
            regulatory portals, and mandatory human checkpoints.
          </p>
        </div>

        <div className="space-y-4">
          {STAGES.map((stage) => (
            <Card key={stage.step}>
              <CardHeader className="pb-2">
                <div className="flex items-center gap-3">
                  <Badge variant="outline" className="text-primary border-primary/40">
                    {stage.step}
                  </Badge>
                  <CardTitle className="text-lg">{stage.title}</CardTitle>
                </div>
              </CardHeader>
              <CardContent className="text-sm text-muted-foreground leading-relaxed">
                {stage.detail}
              </CardContent>
            </Card>
          ))}
        </div>

        <div className="flex gap-4">
          <Link href="/register">
            <Button size="lg">Start Setup Wizard</Button>
          </Link>
          <Link href="/features">
            <Button variant="outline" size="lg">
              View All Features
            </Button>
          </Link>
        </div>
      </div>
    </PublicShell>
  );
}
