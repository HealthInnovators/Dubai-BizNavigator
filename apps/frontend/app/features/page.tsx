import Link from "next/link";
import {
  CheckCircle2,
  Compass,
  FileSpreadsheet,
  Landmark,
  Lock,
  Scale,
  ShieldCheck,
} from "lucide-react";
import { PublicShell } from "@/components/layout/PublicShell";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

const FEATURE_BLOCKS = [
  {
    icon: Compass,
    title: "Business Model Analyzer & Weighted Licensing Matrix",
    description:
      "Evaluates 18 business intake dimensions across Dubai Mainland (DET Normal & Instant) and specialist Free Zones with transparent weighted calculations and clear fee source attribution.",
    points: [
      "11 weighted criteria exposing formulas, assumptions & evidence",
      "Separates official authority fees, third-party quotes & internal estimates",
      "Mandatory Gate 1 founder selection prior to form preparation",
    ],
  },
  {
    icon: Scale,
    title: "UAE Regulatory Research Engine & Monitoring",
    description:
      "Tavily domain-restricted search + versioned pgvector knowledge base verifying Federal Tax Authority, Ministry of Economy, and Zone notices without relying on unverified third-party claims.",
    points: [
      "10-step research workflow audited by compliance-auditor",
      "Preserves historical versions of changed UAE regulations",
      "Emits workspace alerts without modifying approved legal payloads",
    ],
  },
  {
    icon: ShieldCheck,
    title: "Registration Form Automation & Document Processing",
    description:
      "Extracts founder & corporate metadata from uploaded PDFs, DOCX files, and scanned images with AES-256 tenant-scoped S3 storage and zero-inference protection.",
    points: [
      "DETAdapter, DMCCAdapter, DIFCAdapter, DubaiInternetCityAdapter",
      "Generates Trade Name, Initial Approval, UBO (109/2023) & MOA forms",
      "Downloadable DOCX, PDF & Markdown checklists with hard payment block",
    ],
  },
  {
    icon: Landmark,
    title: "Corporate Banking Readiness & 17-Section Business Plan",
    description:
      "Prepares UAE digital and Tier-1 corporate banking KYB packages paired with deterministic 12-month financial statements and multi-page PDF business plans.",
    points: [
      "13 partner requirement categories & 8-dimension completeness score",
      "Editable assumptions separating user figures vs AI estimates",
      "Sandbox-only submission gating (never executes unapproved transfers)",
    ],
  },
  {
    icon: FileSpreadsheet,
    title: "UAE Corporate Tax, VAT, UBO, AML & Compliance Calendar",
    description:
      "Assesses FTA VAT thresholds (AED 375k / 187.5k), non-automatic QFZP Corporate Tax rules, goAML/DNFBP duties, and current ESR rules with email & in-app deadline reminders.",
    points: [
      "Verifies official FTA/MoEC posture before issuing advice",
      "Tracks filing deadlines, responsible parties & reminder schedules",
      "Preserves immutable historical compliance assessment versions",
    ],
  },
  {
    icon: Lock,
    title: "Multi-Tenant Security, RBAC & Guardrails",
    description:
      "Engineered from the ground up with PostgreSQL Force Row-Level Security, 7 RBAC roles, NeMo Guardrails injection/PII defenses, Mem0 memory controls, and Langfuse observability.",
    points: [
      "Tenant-isolated LangGraph Durable Checkpointing",
      "Automated PII redaction across traces, logs, and artifacts",
      "Zero exposure of private chain-of-thought reasoning traces",
    ],
  },
];

export default function FeaturesPage() {
  return (
    <PublicShell>
      <div className="mx-auto max-w-7xl px-6 py-16 space-y-12">
        <div className="max-w-3xl space-y-3">
          <h1 className="text-3xl font-bold tracking-tight sm:text-4xl">Platform Features</h1>
          <p className="text-muted-foreground">
            Every workflow module connects structured deterministic validation with specialist AI
            execution, audited citations, and explicit human control.
          </p>
        </div>

        <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
          {FEATURE_BLOCKS.map((feat) => {
            const Icon = feat.icon;
            return (
              <Card key={feat.title} className="flex flex-col">
                <CardHeader>
                  <Icon className="h-6 w-6 text-primary mb-2" />
                  <CardTitle className="text-lg">{feat.title}</CardTitle>
                  <CardDescription className="text-xs leading-relaxed">
                    {feat.description}
                  </CardDescription>
                </CardHeader>
                <CardContent className="mt-auto space-y-2 text-xs text-muted-foreground">
                  {feat.points.map((pt) => (
                    <div key={pt} className="flex items-start gap-2">
                      <CheckCircle2 className="h-3.5 w-3.5 shrink-0 text-primary mt-0.5" />
                      <span>{pt}</span>
                    </div>
                  ))}
                </CardContent>
              </Card>
            );
          })}
        </div>

        <div className="rounded-xl border border-primary/30 bg-card p-8 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="text-xl font-semibold">Ready to evaluate your UAE structure?</h2>
            <p className="text-sm text-muted-foreground">
              Start the 9-step Business Onboarding Wizard and save progress anytime.
            </p>
          </div>
          <Link href="/register">
            <Button size="lg">Create Workspace</Button>
          </Link>
        </div>
      </div>
    </PublicShell>
  );
}
