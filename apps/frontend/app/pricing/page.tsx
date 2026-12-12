import Link from "next/link";
import { CheckCircle2 } from "lucide-react";
import { PublicShell } from "@/components/layout/PublicShell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

const TIERS = [
  {
    name: "Founder Starter",
    price: "$149 / mo",
    badge: "Reference SaaS Plan",
    description: "For solo founders evaluating Mainland vs Free Zone setup pathways.",
    features: [
      "1 Business Setup Workspace",
      "11-Criterion Licensing Recommendation Matrix",
      "9-Step Save/Resume Onboarding Wizard",
      "Official UAE Portal Citations & Checklists",
    ],
  },
  {
    name: "Growth Venture",
    price: "$399 / mo",
    badge: "Most Popular Reference",
    description: "Full formation, corporate banking readiness, and ongoing UAE tax compliance.",
    features: [
      "Up to 5 Team Workspaces + Role Sharing",
      "PDF/DOCX/OCR KYC Extraction & Authority Adapters",
      "17-Section Business Plan PDF + 12-Month Financial Model",
      "Corporate Tax, VAT & UBO Compliance Calendar Alerts",
    ],
  },
  {
    name: "Enterprise & Advisory",
    price: "Custom",
    badge: "Multi-Org Governance",
    description:
      "Dedicated multi-tenant isolation for corporate service providers & expansion teams.",
    features: [
      "Multi-Organization RBAC + OIDC SSO Support",
      "Custom Weight Calibration & Authority Feeds",
      "Immutable Audit Logs & Langfuse Evaluation Gates",
      "Dedicated VPC Deployment Support (me-central-1)",
    ],
  },
];

export default function PricingPage() {
  return (
    <PublicShell>
      <div className="mx-auto max-w-7xl px-6 py-16 space-y-10">
        <div className="max-w-3xl space-y-3">
          <Badge variant="outline" className="border-primary/40 text-primary">
            Transparent Platform Pricing
          </Badge>
          <h1 className="text-3xl font-bold tracking-tight sm:text-4xl">Simple Advisory Plans</h1>
          <p className="text-sm text-muted-foreground">
            Reference SaaS subscription tiers below cover platform orchestration. Official Dubai
            government licensing fees, Ejari deposits, and notary charges are always paid directly
            by founders on official authority portals.
          </p>
        </div>

        <div className="grid gap-6 md:grid-cols-3">
          {TIERS.map((tier) => (
            <Card key={tier.name} className="flex flex-col">
              <CardHeader>
                <div className="flex items-center justify-between gap-2">
                  <CardTitle className="text-xl">{tier.name}</CardTitle>
                  <Badge variant="secondary" className="text-[10px]">
                    {tier.badge}
                  </Badge>
                </div>
                <p className="text-3xl font-bold text-primary pt-2">{tier.price}</p>
                <CardDescription className="text-xs">{tier.description}</CardDescription>
              </CardHeader>
              <CardContent className="flex flex-1 flex-col justify-between gap-6">
                <ul className="space-y-2.5 text-xs text-muted-foreground">
                  {tier.features.map((f) => (
                    <li key={f} className="flex items-start gap-2">
                      <CheckCircle2 className="h-4 w-4 shrink-0 text-primary" />
                      <span>{f}</span>
                    </li>
                  ))}
                </ul>
                <Link href="/register">
                  <Button className="w-full">Get Started</Button>
                </Link>
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    </PublicShell>
  );
}
