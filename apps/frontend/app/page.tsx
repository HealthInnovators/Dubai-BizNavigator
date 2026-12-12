"use client";

import Link from "next/link";
import {
  ArrowRight,
  Bot,
  Building2,
  CheckCircle2,
  FileCheck2,
  Landmark,
  Lock,
  Scale,
  ShieldCheck,
} from "lucide-react";
import { PublicShell } from "@/components/layout/PublicShell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

const OFFICIAL_PORTALS = [
  "Dubai DET (det.gov.ae)",
  "Invest in Dubai",
  "Dubai Internet City (DDA)",
  "DMCC Free Zone",
  "DIFC & DFSA",
  "UAE Federal Tax Authority",
  "UAE Ministry of Economy",
];

const AGENT_TREE_PREVIEW = [
  { name: "Licensing Strategist", role: "11-criterion Mainland DET vs Free Zone scoring" },
  {
    name: "Regulatory Researcher",
    role: "Official UAE portal search, pgvector KB & change alerts",
  },
  { name: "Form Automation", role: "PDF/DOCX KYC extraction, UBO 109/2023 & MOA dossiers" },
  { name: "Banking Readiness", role: "13-category KYB scoring, 17-section plan & financials" },
  { name: "Compliance Auditor", role: "Independent citation, schema & PII redaction critic" },
];

export default function LandingPage() {
  return (
    <PublicShell>
      {/* Hero Section */}
      <section className="border-b border-border bg-gradient-to-b from-card/70 to-background">
        <div className="mx-auto grid max-w-7xl gap-12 px-6 py-16 lg:grid-cols-12 lg:items-center lg:py-24">
          <div className="space-y-6 lg:col-span-7">
            <Badge className="border-primary/40 bg-primary/15 text-primary hover:bg-primary/20">
              Enterprise Multi-Agent UAE Corporate Setup Platform
            </Badge>
            <h1 className="text-4xl font-bold tracking-tight sm:text-5xl leading-[1.12]">
              Establish and operate your Dubai company with{" "}
              <span className="text-primary">source-verified precision</span>.
            </h1>
            <p className="max-w-2xl text-base text-muted-foreground sm:text-lg leading-relaxed">
              Compare Dubai Mainland DET (Instant &amp; Normal) against Dubai Internet City, DMCC,
              DIFC, IFZA, and Dubai CommerCity using transparent weighted scoring, automated
              registration dossiers, corporate banking readiness packages, and UAE tax compliance
              calendars — gated cleanly by Human-in-the-Loop approvals.
            </p>
            <div className="flex flex-wrap items-center gap-4 pt-2">
              <Link href="/register">
                <Button size="lg" className="gap-2">
                  Launch Business Setup <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
              <Link href="/how-it-works">
                <Button variant="outline" size="lg">
                  Explore Architecture
                </Button>
              </Link>
              <Link href="/login">
                <Button variant="ghost" size="lg">
                  Sign in to Workspace
                </Button>
              </Link>
            </div>
            <div className="flex flex-wrap items-center gap-x-6 gap-y-2 pt-3 text-xs text-muted-foreground">
              <span className="inline-flex items-center gap-1.5">
                <Lock className="h-3.5 w-3.5 text-primary" /> PostgreSQL Row-Level Isolation
              </span>
              <span className="inline-flex items-center gap-1.5">
                <ShieldCheck className="h-3.5 w-3.5 text-primary" /> Dual HITL Approval Gates
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-3.5 w-3.5 text-primary" /> Zero Unverified Legal
                Citations
              </span>
            </div>
          </div>

          <div className="lg:col-span-5">
            <Card className="border-primary/25 shadow-2xl shadow-primary/5">
              <CardHeader className="border-b border-border/70 pb-4">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Bot className="h-4 w-4 text-primary" />
                    <CardTitle className="text-sm">dubai-biznavigator-orchestrator</CardTitle>
                  </div>
                  <Badge
                    variant="outline"
                    className="text-[11px] text-emerald-400 border-emerald-500/40"
                  >
                    SSE Active Graph
                  </Badge>
                </div>
                <CardDescription className="text-xs">
                  Hierarchical Multi-Agent Coordination with Mandatory Human Sign-Off
                </CardDescription>
              </CardHeader>
              <CardContent className="pt-4 space-y-3">
                {AGENT_TREE_PREVIEW.map((agent) => (
                  <div
                    key={agent.name}
                    className="flex items-start justify-between gap-3 rounded-md border border-border/80 bg-background/70 px-3.5 py-2.5"
                  >
                    <div>
                      <p className="text-xs font-semibold text-foreground">{agent.name}</p>
                      <p className="text-[11px] text-muted-foreground">{agent.role}</p>
                    </div>
                    <Badge variant="secondary" className="shrink-0 text-[10px]">
                      Verified
                    </Badge>
                  </div>
                ))}
              </CardContent>
            </Card>
          </div>
        </div>
      </section>

      {/* Trusted Official Portal Strip */}
      <section className="border-b border-border bg-card/40 py-6">
        <div className="mx-auto max-w-7xl px-6">
          <p className="mb-3 text-center text-xs font-medium uppercase tracking-wider text-muted-foreground">
            Grounded Strictly In Official UAE Authority Portals
          </p>
          <div className="flex flex-wrap items-center justify-center gap-3">
            {OFFICIAL_PORTALS.map((portal) => (
              <Badge key={portal} variant="outline" className="px-3 py-1 text-xs">
                {portal}
              </Badge>
            ))}
          </div>
        </div>
      </section>

      {/* Core Capabilities Grid */}
      <section className="mx-auto max-w-7xl px-6 py-16 space-y-10">
        <div className="max-w-2xl space-y-2">
          <h2 className="text-2xl font-bold tracking-tight sm:text-3xl">
            Four Integrated Advisory &amp; Execution Engines
          </h2>
          <p className="text-sm text-muted-foreground">
            Built for international founders, CFOs, and expansion advisors — combining structured
            mathematical scoring with durable workflow governance.
          </p>
        </div>

        <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-4">
          <Card>
            <CardHeader>
              <Building2 className="h-6 w-6 text-primary mb-2" />
              <CardTitle className="text-base">Licensing Strategist</CardTitle>
              <CardDescription className="text-xs">
                11-criterion explainable scoring across DET Mainland (Normal &amp; Instant) and Free
                Zones (DIC, DMCC, DIFC, IFZA, CommerCity).
              </CardDescription>
            </CardHeader>
          </Card>

          <Card>
            <CardHeader>
              <Scale className="h-6 w-6 text-primary mb-2" />
              <CardTitle className="text-base">Regulatory &amp; Tax Engine</CardTitle>
              <CardDescription className="text-xs">
                Official portal search, pgvector history versioning, Corporate Tax QFZP audits, VAT
                AED 375k/187.5k thresholds, and compliance calendars.
              </CardDescription>
            </CardHeader>
          </Card>

          <Card>
            <CardHeader>
              <FileCheck2 className="h-6 w-6 text-primary mb-2" />
              <CardTitle className="text-base">Registration Automation</CardTitle>
              <CardDescription className="text-xs">
                Encrypted PDF/DOCX/OCR KYC intake with zero identity inference, DET/DMCC/DIFC/DIC
                adapters, and downloadable DOCX/PDF dossiers.
              </CardDescription>
            </CardHeader>
          </Card>

          <Card>
            <CardHeader>
              <Landmark className="h-6 w-6 text-primary mb-2" />
              <CardTitle className="text-base">Banking Readiness</CardTitle>
              <CardDescription className="text-xs">
                13-category KYB readiness checklists, editable deterministic 12-month financial
                models, and 17-section PDF business plans.
              </CardDescription>
            </CardHeader>
          </Card>
        </div>
      </section>
    </PublicShell>
  );
}
