import type { Metadata } from "next";
import Link from "next/link";
import {
  ArrowRight,
  BookCheck,
  CheckCircle2,
  Eye,
  Lock,
  Scale,
  Server,
  ShieldCheck,
  SlidersHorizontal,
  UserCheck,
} from "lucide-react";
import { CtaBanner } from "@/components/marketing/cta-banner";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { SectionHeader } from "@/components/ui/section-header";
import { buildPageMetadata } from "@/lib/seo";

export const metadata: Metadata = buildPageMetadata({
  title: "Trust, Security & Responsible AI Governance",
  description:
    "How Dubai BizNavigator protects international founders through responsible AI safeguards, mandatory human approval checkpoints, official UAE source research, isolated workspaces, recommendation transparency, and privacy controls.",
  path: "/security",
  keywords: [
    "Dubai BizNavigator security",
    "responsible AI business setup",
    "UAE PDPL privacy",
    "human-approved AI workflow",
  ],
});

const TRUST_SECTIONS = [
  {
    id: "responsible-ai",
    number: "01",
    icon: Scale,
    title: "Responsible AI",
    summary:
      "Guardrail boundaries keep AI assistance focused strictly on structured business establishment workflows — flagging missing facts cleanly instead of guessing or fabricating legal conclusions.",
    points: [
      "Input and output screening blocks fabricated regulatory claims and missing-document guesses",
      "Customer uploads and private corporate profiles never train public foundation models",
      "Clear boundaries distinguish software-assisted preparation from licensed legal or tax advice",
    ],
  },
  {
    id: "human-approval-oversight",
    number: "02",
    icon: UserCheck,
    title: "Human Approval & Oversight",
    summary:
      "Consequential decisions and external actions stay locked behind mandatory human checkpoints. You review, adjust, and sign off before workflows advance.",
    points: [
      "Checkpoint 1 requires your explicit confirmation before locking a Mainland or Free Zone pathway",
      "Checkpoint 2 requires founder sign-off prior to exporting registration or banking packs",
      "Automated government filings, portal submissions, and fee payments are disabled by design",
    ],
  },
  {
    id: "source-based-regulatory-research",
    number: "03",
    icon: BookCheck,
    title: "Source-Based Regulatory Research",
    summary:
      "Regulatory lookups prioritize primary UAE official directories rather than recycled generic summaries, attaching verifiable source links to pathway guidance.",
    points: [
      "Research references primary portals such as DET, Invest in Dubai, U.AE, DMCC, DIFC, FTA, and MoEC",
      "Independent read-only quality review verifies that cited regulatory notes carry supporting links",
      "Official authority portals remain the ultimate source of truth where rules evolve",
    ],
  },
  {
    id: "secure-information-handling",
    number: "04",
    icon: Lock,
    title: "Secure Information Handling",
    summary:
      "Organization workspace isolation, encrypted storage and transport practices, and sensitive-identifier masking protect founder and corporate dossiers.",
    points: [
      "Strict workspace separation isolates records, files, and deliverables per organization",
      "Sensitive identifiers such as passport numbers, Emirates IDs, and IBANs are masked in operational logs",
      "Encrypted transport in transit, role-based workspace access, and short-lived export download links",
    ],
  },
  {
    id: "transparency-of-recommendations",
    number: "05",
    icon: Eye,
    title: "Transparency of Recommendations",
    summary:
      "Every setup comparison, banking readiness assessment, and compliance note surfaces its criteria, assumptions, and limitations clearly.",
    points: [
      "Weighted pathway scoring explains trade-offs across market access, workspace rules, and activity scope",
      "Government authority charges are shown separately from operational and banking estimates",
      "Available workspace features and upcoming roadmap capabilities are clearly distinguished",
    ],
  },
  {
    id: "user-control-and-privacy",
    number: "06",
    icon: SlidersHorizontal,
    title: "User Control & Privacy",
    summary:
      "Entrepreneurs remain in command of their records — controlling what is shared, editing financial assumptions, and exercising privacy rights at any stage.",
    points: [
      "Save-and-resume profiles let you update assumptions, ownership details, or workspace data anytime",
      "Designed around data minimization and UAE Personal Data Protection Law (PDPL) principles",
      "Direct privacy, access, correction, or deletion requests handled via hi@bnav.site",
    ],
  },
];

export default function SecurityPage() {
  return (
    <>
      <section className="border-b border-border bg-architectural-grid py-16 sm:py-20">
        <div className="mx-auto max-w-7xl px-5 sm:px-6 lg:px-8">
          <div className="max-w-3xl space-y-5">
            <Badge variant="accent" className="font-mono text-[11px] uppercase">
              Trust, Security &amp; Governance
            </Badge>
            <h1 className="text-4xl font-extrabold tracking-tight text-foreground sm:text-5xl">
              Built for founder trust, accountable AI &amp; privacy control
            </h1>
            <p className="text-base leading-relaxed text-muted-foreground sm:text-lg">
              Starting a company in Dubai means handling sensitive founder and corporate
              information. Every layer of Dubai BizNavigator combines responsible AI boundaries,
              official-source verification, human checkpoints, and transparent privacy practices.
            </p>
            <div className="flex flex-wrap gap-3 pt-2">
              <Link href="/start" className={buttonVariants({ variant: "default", size: "lg" })}>
                Start Your Business Journey
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
              <Link href="/privacy" className={buttonVariants({ variant: "outline", size: "lg" })}>
                Read Privacy Policy
              </Link>
              <Link
                href="/disclaimer"
                className={buttonVariants({ variant: "outline", size: "lg" })}
              >
                Regulatory Disclaimer
              </Link>
            </div>
          </div>
        </div>
      </section>

      <section className="border-b border-border py-16 sm:py-24">
        <div className="mx-auto max-w-7xl space-y-12 px-5 sm:px-6 lg:px-8">
          <SectionHeader
            eyebrow="Six Trust Pillars"
            title="How Dubai BizNavigator governs AI, data &amp; decisions"
            description="Six core safeguards operate across intake, research, document organization, banking readiness, and ongoing compliance tracking."
          />

          <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
            {TRUST_SECTIONS.map((pillar) => {
              const Icon = pillar.icon;
              return (
                <Card key={pillar.id} id={pillar.id} className="flex flex-col justify-between">
                  <CardHeader>
                    <div className="mb-2 flex items-center justify-between gap-2">
                      <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-gold-500/30 bg-gold-100 text-gold-700">
                        <Icon className="h-5 w-5" aria-hidden="true" />
                      </div>
                      <span className="font-mono text-xs font-semibold text-muted-foreground">
                        {pillar.number}
                      </span>
                    </div>
                    <CardTitle>{pillar.title}</CardTitle>
                    <CardDescription>{pillar.summary}</CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-2.5 border-t border-border/70 pt-4">
                    {pillar.points.map((pt) => (
                      <div key={pt} className="flex items-start gap-2.5 text-sm text-slate-700">
                        <CheckCircle2
                          className="mt-0.5 h-4 w-4 shrink-0 text-teal-700"
                          aria-hidden="true"
                        />
                        <span>{pt}</span>
                      </div>
                    ))}
                  </CardContent>
                </Card>
              );
            })}
          </div>
        </div>
      </section>

      <section className="border-b border-border bg-card py-16 sm:py-24">
        <div className="mx-auto max-w-5xl space-y-8 px-5 sm:px-6 lg:px-8">
          <SectionHeader
            eyebrow="Infrastructure & Legal Transparency"
            title="Regional data architecture &amp; honest governance boundaries"
            description="Designed to support UAE Personal Data Protection Law (Federal Decree-Law No. 45 of 2021) principles without overstated certifications."
          />

          <Card className="bg-background/50">
            <CardContent className="space-y-4 p-6 text-sm leading-relaxed text-slate-700 sm:p-8">
              <div className="flex items-start gap-3">
                <Server className="mt-1 h-5 w-5 shrink-0 text-gold-700" aria-hidden="true" />
                <div className="space-y-2">
                  <p className="font-semibold text-foreground">
                    Regional Compute, Data Minimization &amp; Query Hygiene
                  </p>
                  <p>
                    Application storage, databases, and observability infrastructure are structured
                    for deployment within UAE-compatible cloud regions. Public regulatory queries
                    transmit only neutral topic keywords rather than uploaded founder documents or
                    identity attributes.
                  </p>
                </div>
              </div>
              <div className="rounded-xl border border-border bg-card p-4 text-xs text-muted-foreground">
                <strong className="text-foreground">Architecture &amp; Audit Note:</strong>{" "}
                Automatic identifier masking runs prior to external model calls or operational
                tracing. Dubai BizNavigator publishes clear engineering practices rather than
                claiming unverified external security certifications.
              </div>
            </CardContent>
          </Card>

          <Alert variant="default" className="text-xs leading-relaxed">
            <div className="flex items-start gap-2.5">
              <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-gold-700" aria-hidden="true" />
              <div>
                <strong className="font-semibold">Legal &amp; Policy Documentation:</strong> Review
                our draft{" "}
                <Link href="/privacy" className="font-semibold text-gold-700 underline">
                  Privacy Policy
                </Link>
                ,{" "}
                <Link href="/terms" className="font-semibold text-gold-700 underline">
                  Terms of Service
                </Link>
                ,{" "}
                <Link href="/disclaimer" className="font-semibold text-gold-700 underline">
                  Regulatory Disclaimer
                </Link>
                , and{" "}
                <Link href="/cookies" className="font-semibold text-gold-700 underline">
                  Cookie Policy
                </Link>{" "}
                for full legal disclosures and counsel-review notices.
              </div>
            </div>
          </Alert>
        </div>
      </section>

      <CtaBanner
        title="Questions about data protection, governance, or responsible AI?"
        description="Contact our team at hi@bnav.site to discuss privacy controls, workspace isolation, or advisory collaboration."
      />
    </>
  );
}
