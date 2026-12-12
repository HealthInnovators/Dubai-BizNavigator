"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useFieldArray, useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { ArrowLeft, ArrowRight, CheckCircle2, Plus, Save, Sparkles, Trash2 } from "lucide-react";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Progress } from "@/components/ui/progress";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { createWorkspace } from "@/services/authClient";
import {
  analyzeWorkspaceLicensing,
  fetchBusinessIntake,
  saveBusinessIntake,
} from "@/services/bizClient";
import type { BusinessIntakeProfile, SavedIntakeResponse } from "@/types/platform";

const shareholderSchema = z.object({
  holder_name: z.string().min(1, "Shareholder name is required"),
  holder_type: z.enum(["individual", "corporate"]),
  ownership_percentage: z.coerce.number().gt(0).max(100),
  nationality: z.string().min(1, "Nationality is required"),
});

const intakeFormSchema = z.object({
  workspace_label: z.string().min(2, "Workspace display name must be at least 2 characters"),
  proposed_company_name: z.string(),
  industry_sector: z.string(),
  business_description: z.string(),
  business_activity: z.string(),
  additional_activities_csv: z.string(),
  revenue_model: z.enum(["B2B", "B2C", "B2G", "B2B2C", "hybrid", ""]),
  saas_or_marketplace_model: z.enum([
    "saas",
    "marketplace",
    "services",
    "trading",
    "commodities",
    "fintech_platform",
    "ecommerce",
    "consultancy",
    "holding",
    "other",
    "",
  ]),
  target_customers_csv: z.string(),
  uae_local_market_required: z.boolean(),
  international_trading_required: z.boolean(),
  requires_gov_tenders: z.boolean(),
  requires_external_regulatory_approval: z.boolean(),
  physical_storefront_required: z.boolean(),
  expected_annual_revenue_aed: z.string(),
  available_capital_aed: z.string(),
  preferred_setup_budget_aed: z.string(),
  number_of_founders: z.string(),
  number_of_employees: z.string(),
  visa_requirements: z.coerce.number().min(0).max(500),
  office_requirements: z.enum([
    "virtual_instant",
    "flexi_desk",
    "coworking",
    "serviced_office",
    "physical_lease",
    "warehouse",
  ]),
  preferred_bank_tier: z.enum(["digital", "tier1_uae", "international"]),
  multi_currency_needed: z.boolean(),
  international_wires: z.boolean(),
  high_volume_fx: z.boolean(),
  corporate_cards_needed: z.boolean(),
  merchant_acquiring_needed: z.boolean(),
  shareholding_structure: z.array(shareholderSchema),
});

type IntakeFormValues = z.infer<typeof intakeFormSchema>;

const WIZARD_STEPS = [
  { key: "company", title: "1. Company & Sector", desc: "Identity and core sector" },
  { key: "activities", title: "2. Business Activities", desc: "Licensed activities and approvals" },
  { key: "revenue", title: "3. Revenue Model", desc: "Operating and billing structure" },
  { key: "markets", title: "4. Target Markets", desc: "UAE local vs global customers" },
  {
    key: "financials",
    title: "5. Financials & Capital",
    desc: "Revenue, capital and setup budget",
  },
  { key: "shareholding", title: "6. Founders & Equity", desc: "Cap table and ownership split" },
  { key: "team", title: "7. Team & Visas", desc: "Headcount and residency visas" },
  { key: "office_bank", title: "8. Office & Banking", desc: "Workspace tier and bank posture" },
  { key: "review", title: "9. Review & Analyze", desc: "Verify completeness and run AI" },
] as const;

function parseOptionalNumber(raw: string): number | null {
  const trimmed = raw.trim();
  if (!trimmed) return null;
  const parsed = Number(trimmed);
  return Number.isFinite(parsed) && parsed >= 0 ? parsed : null;
}

function splitCsv(raw: string): string[] {
  return raw
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
}

function toApiProfile(values: IntakeFormValues, stepKey: string): BusinessIntakeProfile {
  return {
    proposed_company_name: values.proposed_company_name.trim(),
    industry_sector: values.industry_sector.trim(),
    business_description: values.business_description.trim(),
    business_activity: values.business_activity.trim(),
    additional_activities: splitCsv(values.additional_activities_csv),
    revenue_model: values.revenue_model,
    saas_or_marketplace_model: values.saas_or_marketplace_model,
    target_customers: splitCsv(values.target_customers_csv),
    uae_local_market_required: values.uae_local_market_required,
    international_trading_required: values.international_trading_required,
    requires_gov_tenders: values.requires_gov_tenders,
    requires_external_regulatory_approval: values.requires_external_regulatory_approval,
    physical_storefront_required: values.physical_storefront_required,
    expected_annual_revenue_aed: parseOptionalNumber(values.expected_annual_revenue_aed),
    available_capital_aed: parseOptionalNumber(values.available_capital_aed),
    preferred_setup_budget_aed: parseOptionalNumber(values.preferred_setup_budget_aed),
    number_of_founders: parseOptionalNumber(values.number_of_founders),
    number_of_employees: parseOptionalNumber(values.number_of_employees),
    visa_requirements: Number(values.visa_requirements) || 0,
    office_requirements: values.office_requirements,
    banking_requirements: {
      preferred_bank_tier: values.preferred_bank_tier,
      multi_currency_needed: values.multi_currency_needed,
      international_wires: values.international_wires,
      high_volume_fx: values.high_volume_fx,
      corporate_cards_needed: values.corporate_cards_needed,
      merchant_acquiring_needed: values.merchant_acquiring_needed,
    },
    shareholding_structure: values.shareholding_structure,
    last_saved_step: stepKey,
  };
}

interface BusinessIntakeWizardProps {
  workspaceId?: string;
  initialWorkspaceName?: string;
  onWorkspaceCreated?: (workspaceId: string) => void;
}

export function BusinessIntakeWizard({
  workspaceId,
  initialWorkspaceName = "",
  onWorkspaceCreated,
}: BusinessIntakeWizardProps) {
  const router = useRouter();
  const [activeWorkspaceId, setActiveWorkspaceId] = useState<string>(workspaceId ?? "");
  const [stepIndex, setStepIndex] = useState(0);
  const [savedMeta, setSavedMeta] = useState<SavedIntakeResponse | null>(null);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isSaving, setIsSaving] = useState(false);
  const [isAnalyzing, setIsAnalyzing] = useState(false);

  const form = useForm<IntakeFormValues>({
    resolver: zodResolver(intakeFormSchema),
    defaultValues: {
      workspace_label: initialWorkspaceName || "New Dubai Venture",
      proposed_company_name: "",
      industry_sector: "",
      business_description: "",
      business_activity: "",
      additional_activities_csv: "",
      revenue_model: "B2B",
      saas_or_marketplace_model: "saas",
      target_customers_csv: "UAE Enterprises, MENA SMEs",
      uae_local_market_required: false,
      international_trading_required: true,
      requires_gov_tenders: false,
      requires_external_regulatory_approval: false,
      physical_storefront_required: false,
      expected_annual_revenue_aed: "600000",
      available_capital_aed: "150000",
      preferred_setup_budget_aed: "35000",
      number_of_founders: "2",
      number_of_employees: "3",
      visa_requirements: 2,
      office_requirements: "flexi_desk",
      preferred_bank_tier: "digital",
      multi_currency_needed: true,
      international_wires: true,
      high_volume_fx: false,
      corporate_cards_needed: false,
      merchant_acquiring_needed: false,
      shareholding_structure: [
        {
          holder_name: "Founder 1",
          holder_type: "individual",
          ownership_percentage: 50,
          nationality: "International",
        },
        {
          holder_name: "Founder 2",
          holder_type: "individual",
          ownership_percentage: 50,
          nationality: "International",
        },
      ],
    },
  });

  const { fields, append, remove } = useFieldArray({
    control: form.control,
    name: "shareholding_structure",
  });

  useEffect(() => {
    if (!workspaceId) return;
    let active = true;
    fetchBusinessIntake(workspaceId)
      .then((res) => {
        if (!active) return;
        setSavedMeta(res);
        setActiveWorkspaceId(workspaceId);
        const p = res.profile;
        form.reset({
          workspace_label:
            initialWorkspaceName || p.proposed_company_name || "Dubai Venture Workspace",
          proposed_company_name: p.proposed_company_name,
          industry_sector: p.industry_sector,
          business_description: p.business_description,
          business_activity: p.business_activity,
          additional_activities_csv: p.additional_activities.join(", "),
          revenue_model: p.revenue_model,
          saas_or_marketplace_model: p.saas_or_marketplace_model,
          target_customers_csv: p.target_customers.join(", "),
          uae_local_market_required: p.uae_local_market_required,
          international_trading_required: p.international_trading_required,
          requires_gov_tenders: p.requires_gov_tenders,
          requires_external_regulatory_approval: p.requires_external_regulatory_approval,
          physical_storefront_required: p.physical_storefront_required,
          expected_annual_revenue_aed:
            p.expected_annual_revenue_aed !== null ? String(p.expected_annual_revenue_aed) : "",
          available_capital_aed:
            p.available_capital_aed !== null ? String(p.available_capital_aed) : "",
          preferred_setup_budget_aed:
            p.preferred_setup_budget_aed !== null ? String(p.preferred_setup_budget_aed) : "",
          number_of_founders: p.number_of_founders !== null ? String(p.number_of_founders) : "",
          number_of_employees: p.number_of_employees !== null ? String(p.number_of_employees) : "",
          visa_requirements: p.visa_requirements,
          office_requirements: p.office_requirements,
          preferred_bank_tier: p.banking_requirements.preferred_bank_tier,
          multi_currency_needed: p.banking_requirements.multi_currency_needed,
          international_wires: p.banking_requirements.international_wires,
          high_volume_fx: p.banking_requirements.high_volume_fx,
          corporate_cards_needed: p.banking_requirements.corporate_cards_needed,
          merchant_acquiring_needed: p.banking_requirements.merchant_acquiring_needed,
          shareholding_structure:
            p.shareholding_structure.length > 0
              ? p.shareholding_structure
              : [
                  {
                    holder_name: "Founder 1",
                    holder_type: "individual",
                    ownership_percentage: 100,
                    nationality: "International",
                  },
                ],
        });
        const resumeIdx = WIZARD_STEPS.findIndex((s) => s.key === res.last_saved_step);
        if (resumeIdx >= 0) {
          setStepIndex(resumeIdx);
        }
      })
      .catch((err) => {
        if (active) {
          setErrorMessage(err instanceof Error ? err.message : "Failed to load saved draft");
        }
      });
    return () => {
      active = false;
    };
  }, [workspaceId, initialWorkspaceName, form]);

  async function persistDraft(nextStepIndex = stepIndex): Promise<string | null> {
    setErrorMessage(null);
    setStatusMessage(null);
    setIsSaving(true);
    try {
      const values = form.getValues();
      let targetWsId = activeWorkspaceId;
      if (!targetWsId) {
        const ws = await createWorkspace({
          name: values.workspace_label || values.proposed_company_name || "New Dubai Venture",
          company_name: values.proposed_company_name || values.workspace_label,
          industry_sector: values.industry_sector || undefined,
        });
        targetWsId = ws.id;
        setActiveWorkspaceId(ws.id);
        if (typeof window !== "undefined") {
          window.localStorage.setItem("dbn_active_workspace_id", ws.id);
        }
        onWorkspaceCreated?.(ws.id);
      }

      const stepKey = WIZARD_STEPS[nextStepIndex]?.key ?? "review";
      const saved = await saveBusinessIntake(targetWsId, toApiProfile(values, stepKey));
      setSavedMeta(saved);
      setStatusMessage(
        `Draft saved (${saved.completion_percentage}% complete) — you can resume anytime.`
      );
      return targetWsId;
    } catch (err) {
      setErrorMessage(err instanceof Error ? err.message : "Failed to save business intake draft");
      return null;
    } finally {
      setIsSaving(false);
    }
  }

  async function handleNextStep() {
    const nextIdx = Math.min(stepIndex + 1, WIZARD_STEPS.length - 1);
    setStepIndex(nextIdx);
    await persistDraft(nextIdx);
  }

  async function handleRunLicensingAnalysis() {
    setErrorMessage(null);
    setIsAnalyzing(true);
    try {
      const targetWsId = await persistDraft(8);
      if (!targetWsId) return;
      const values = form.getValues();
      await analyzeWorkspaceLicensing(targetWsId, {
        intake_override: toApiProfile(values, "review"),
      });
      router.push("/licensing");
    } catch (err) {
      setErrorMessage(err instanceof Error ? err.message : "Licensing analysis failed");
    } finally {
      setIsAnalyzing(false);
    }
  }

  const equitySum = form
    .watch("shareholding_structure")
    .reduce((acc, s) => acc + (Number(s.ownership_percentage) || 0), 0);
  const currentStep = WIZARD_STEPS[stepIndex] ?? WIZARD_STEPS[0];
  const progressPct = savedMeta
    ? savedMeta.completion_percentage
    : Math.round(((stepIndex + 1) / WIZARD_STEPS.length) * 100);

  return (
    <div className="grid gap-6 lg:grid-cols-[260px_1fr]">
      <Card className="h-fit">
        <CardHeader className="pb-3">
          <div className="flex items-center justify-between">
            <CardTitle className="text-sm">Onboarding Progress</CardTitle>
            <Badge variant="outline">{progressPct}%</Badge>
          </div>
          <Progress value={progressPct} className="mt-2" />
        </CardHeader>
        <CardContent className="space-y-1.5">
          {WIZARD_STEPS.map((step, idx) => {
            const active = idx === stepIndex;
            const passed = idx < stepIndex;
            return (
              <button
                key={step.key}
                type="button"
                onClick={() => setStepIndex(idx)}
                className={`flex w-full items-start gap-2.5 rounded-md px-3 py-2 text-left text-xs transition ${
                  active
                    ? "bg-primary text-primary-foreground"
                    : "hover:bg-muted text-muted-foreground hover:text-foreground"
                }`}
              >
                <span className="mt-0.5 shrink-0 font-bold">
                  {passed ? <CheckCircle2 className="h-3.5 w-3.5" /> : `${idx + 1}.`}
                </span>
                <div>
                  <div className="font-semibold">{step.title.replace(/^\d+\.\s*/, "")}</div>
                  <div className="opacity-80">{step.desc}</div>
                </div>
              </button>
            );
          })}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <CardTitle>{currentStep.title}</CardTitle>
              <CardDescription>{currentStep.desc}</CardDescription>
            </div>
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => persistDraft(stepIndex)}
              disabled={isSaving}
              className="gap-1.5"
            >
              <Save className="h-4 w-4" />
              {isSaving ? "Saving..." : "Save Draft"}
            </Button>
          </div>
        </CardHeader>

        <CardContent className="space-y-5">
          {statusMessage ? <Alert variant="success">{statusMessage}</Alert> : null}
          {errorMessage ? <Alert variant="destructive">{errorMessage}</Alert> : null}

          {stepIndex === 0 && (
            <div className="space-y-4">
              {!workspaceId ? (
                <div className="space-y-1.5">
                  <Label htmlFor="workspace_label">Workspace Display Name</Label>
                  <Input id="workspace_label" {...form.register("workspace_label")} />
                </div>
              ) : null}
              <div className="grid gap-4 sm:grid-cols-2">
                <div className="space-y-1.5">
                  <Label htmlFor="proposed_company_name">Proposed Trade Name</Label>
                  <Input
                    id="proposed_company_name"
                    placeholder="e.g. Crescent Cloud Technologies"
                    {...form.register("proposed_company_name")}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="industry_sector">Industry Sector</Label>
                  <Input
                    id="industry_sector"
                    placeholder="e.g. Enterprise Software / FinTech / Logistics"
                    {...form.register("industry_sector")}
                  />
                </div>
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="business_description">Business Model Description</Label>
                <Textarea
                  id="business_description"
                  placeholder="Describe your product, customers, and delivery model in UAE and globally..."
                  {...form.register("business_description")}
                />
              </div>
            </div>
          )}

          {stepIndex === 1 && (
            <div className="space-y-4">
              <div className="space-y-1.5">
                <Label htmlFor="business_activity">Primary Business Activity</Label>
                <Input
                  id="business_activity"
                  placeholder="e.g. Software Development & B2B SaaS Licensing"
                  {...form.register("business_activity")}
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="additional_activities_csv">
                  Additional Activities (comma-separated)
                </Label>
                <Input
                  id="additional_activities_csv"
                  placeholder="e.g. IT Consultancy, Cloud Hosting"
                  {...form.register("additional_activities_csv")}
                />
              </div>
              <div className="grid gap-3 sm:grid-cols-2">
                <label className="flex items-center gap-2 rounded-md border border-border p-3 text-sm">
                  <input
                    type="checkbox"
                    {...form.register("requires_external_regulatory_approval")}
                  />
                  <span>Requires DFSA / VARA / Central Bank / DED External Approval</span>
                </label>
                <label className="flex items-center gap-2 rounded-md border border-border p-3 text-sm">
                  <input type="checkbox" {...form.register("physical_storefront_required")} />
                  <span>Requires Physical Retail Storefront in Dubai</span>
                </label>
              </div>
            </div>
          )}

          {stepIndex === 2 && (
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label htmlFor="revenue_model">Commercial Revenue Model</Label>
                <Select id="revenue_model" {...form.register("revenue_model")}>
                  <option value="B2B">B2B (Business-to-Business)</option>
                  <option value="B2C">B2C (Direct to Consumer)</option>
                  <option value="B2G">B2G (Government / Public Sector)</option>
                  <option value="B2B2C">B2B2C</option>
                  <option value="hybrid">Hybrid</option>
                </Select>
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="saas_or_marketplace_model">Operating Archetype</Label>
                <Select
                  id="saas_or_marketplace_model"
                  {...form.register("saas_or_marketplace_model")}
                >
                  <option value="saas">B2B SaaS / Cloud Software</option>
                  <option value="marketplace">Digital Marketplace / Platform</option>
                  <option value="services">Professional / Tech Services</option>
                  <option value="consultancy">Management / Advisory Consultancy</option>
                  <option value="ecommerce">E-Commerce</option>
                  <option value="trading">General / International Trading</option>
                  <option value="commodities">Commodities Trading</option>
                  <option value="fintech_platform">FinTech Platform</option>
                  <option value="holding">Holding Company</option>
                  <option value="other">Other</option>
                </Select>
              </div>
            </div>
          )}

          {stepIndex === 3 && (
            <div className="space-y-4">
              <div className="space-y-1.5">
                <Label htmlFor="target_customers_csv">Target Customers (comma-separated)</Label>
                <Input
                  id="target_customers_csv"
                  placeholder="e.g. GCC Enterprises, European SMEs, UAE Consumers"
                  {...form.register("target_customers_csv")}
                />
              </div>
              <div className="grid gap-3 sm:grid-cols-3">
                <label className="flex items-center gap-2 rounded-md border border-border p-3 text-sm">
                  <input type="checkbox" {...form.register("uae_local_market_required")} />
                  <span>Direct UAE Mainland Trading</span>
                </label>
                <label className="flex items-center gap-2 rounded-md border border-border p-3 text-sm">
                  <input type="checkbox" {...form.register("international_trading_required")} />
                  <span>International Export / Global Clients</span>
                </label>
                <label className="flex items-center gap-2 rounded-md border border-border p-3 text-sm">
                  <input type="checkbox" {...form.register("requires_gov_tenders")} />
                  <span>UAE Government Tenders</span>
                </label>
              </div>
            </div>
          )}

          {stepIndex === 4 && (
            <div className="grid gap-4 sm:grid-cols-3">
              <div className="space-y-1.5">
                <Label htmlFor="expected_annual_revenue_aed">Expected Year 1 Revenue (AED)</Label>
                <Input
                  id="expected_annual_revenue_aed"
                  type="number"
                  min={0}
                  {...form.register("expected_annual_revenue_aed")}
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="available_capital_aed">Available Capital (AED)</Label>
                <Input
                  id="available_capital_aed"
                  type="number"
                  min={0}
                  {...form.register("available_capital_aed")}
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="preferred_setup_budget_aed">Setup Budget Ceiling (AED)</Label>
                <Input
                  id="preferred_setup_budget_aed"
                  type="number"
                  min={0}
                  {...form.register("preferred_setup_budget_aed")}
                />
              </div>
            </div>
          )}

          {stepIndex === 5 && (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="space-y-1">
                  <Label htmlFor="number_of_founders">Total Founders Count</Label>
                  <Input
                    id="number_of_founders"
                    type="number"
                    min={1}
                    max={50}
                    className="w-36"
                    {...form.register("number_of_founders")}
                  />
                </div>
                <Badge variant={Math.abs(equitySum - 100) < 0.01 ? "default" : "outline"}>
                  Cap Table Sum: {equitySum}%
                </Badge>
              </div>

              <div className="space-y-3">
                {fields.map((field, idx) => (
                  <div
                    key={field.id}
                    className="grid gap-3 rounded-lg border border-border p-3 sm:grid-cols-4"
                  >
                    <Input
                      placeholder="Holder Name"
                      {...form.register(`shareholding_structure.${idx}.holder_name`)}
                    />
                    <Select {...form.register(`shareholding_structure.${idx}.holder_type`)}>
                      <option value="individual">Individual</option>
                      <option value="corporate">Corporate</option>
                    </Select>
                    <Input
                      type="number"
                      step="0.5"
                      placeholder="% Equity"
                      {...form.register(`shareholding_structure.${idx}.ownership_percentage`)}
                    />
                    <div className="flex gap-2">
                      <Input
                        placeholder="Nationality"
                        {...form.register(`shareholding_structure.${idx}.nationality`)}
                      />
                      {fields.length > 1 ? (
                        <Button
                          type="button"
                          variant="ghost"
                          size="sm"
                          onClick={() => remove(idx)}
                          aria-label="Remove shareholder"
                        >
                          <Trash2 className="h-4 w-4 text-red-400" />
                        </Button>
                      ) : null}
                    </div>
                  </div>
                ))}
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  className="gap-1.5"
                  onClick={() =>
                    append({
                      holder_name: "",
                      holder_type: "individual",
                      ownership_percentage: 0,
                      nationality: "International",
                    })
                  }
                >
                  <Plus className="h-4 w-4" />
                  Add Shareholder
                </Button>
              </div>
            </div>
          )}

          {stepIndex === 6 && (
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label htmlFor="number_of_employees">Planned Year 1 Employees</Label>
                <Input
                  id="number_of_employees"
                  type="number"
                  min={0}
                  {...form.register("number_of_employees")}
                />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="visa_requirements">UAE Residency Visas Needed</Label>
                <Input
                  id="visa_requirements"
                  type="number"
                  min={0}
                  max={500}
                  {...form.register("visa_requirements")}
                />
              </div>
            </div>
          )}

          {stepIndex === 7 && (
            <div className="space-y-4">
              <div className="grid gap-4 sm:grid-cols-2">
                <div className="space-y-1.5">
                  <Label htmlFor="office_requirements">Office Requirement</Label>
                  <Select id="office_requirements" {...form.register("office_requirements")}>
                    <option value="virtual_instant">Virtual / Instant Licence</option>
                    <option value="flexi_desk">Flexi-Desk / Smart Desk</option>
                    <option value="coworking">Coworking Dedicated Desk</option>
                    <option value="serviced_office">Serviced Office</option>
                    <option value="physical_lease">Physical Lease (Ejari)</option>
                    <option value="warehouse">Warehouse / Industrial</option>
                  </Select>
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="preferred_bank_tier">Banking Tier Preference</Label>
                  <Select id="preferred_bank_tier" {...form.register("preferred_bank_tier")}>
                    <option value="digital">Digital UAE Business Bank (e.g. Wio)</option>
                    <option value="tier1_uae">Tier-1 UAE Bank (ENBD / Mashreq / ADCB)</option>
                    <option value="international">International Banking Corridor</option>
                  </Select>
                </div>
              </div>
              <div className="grid gap-3 sm:grid-cols-3">
                <label className="flex items-center gap-2 rounded-md border border-border p-3 text-sm">
                  <input type="checkbox" {...form.register("multi_currency_needed")} />
                  <span>Multi-Currency (AED / USD / EUR)</span>
                </label>
                <label className="flex items-center gap-2 rounded-md border border-border p-3 text-sm">
                  <input type="checkbox" {...form.register("international_wires")} />
                  <span>SWIFT / International Wires</span>
                </label>
                <label className="flex items-center gap-2 rounded-md border border-border p-3 text-sm">
                  <input type="checkbox" {...form.register("merchant_acquiring_needed")} />
                  <span>Payment Gateway / Card Acquiring</span>
                </label>
              </div>
            </div>
          )}

          {stepIndex === 8 && (
            <div className="space-y-4">
              <div className="rounded-lg border border-border bg-muted/20 p-4 text-sm">
                <p className="font-semibold">
                  Profile Readiness: {savedMeta?.completion_percentage ?? progressPct}%
                </p>
                {savedMeta?.missing_fields?.length ? (
                  <p className="mt-1 text-xs text-amber-300">
                    Missing fields: {savedMeta.missing_fields.join(", ")}
                  </p>
                ) : (
                  <p className="mt-1 text-xs text-emerald-300">
                    All core business intake dimensions captured. Ready for jurisdiction scoring!
                  </p>
                )}
              </div>

              <Button
                type="button"
                size="lg"
                onClick={handleRunLicensingAnalysis}
                disabled={isAnalyzing || isSaving}
                className="w-full gap-2"
              >
                <Sparkles className="h-4 w-4" />
                {isAnalyzing
                  ? "Analyzing Dubai Mainland & Free Zones..."
                  : "Save & Generate Licensing Recommendations"}
              </Button>
            </div>
          )}

          <div className="flex items-center justify-between border-t border-border pt-4">
            <Button
              type="button"
              variant="outline"
              onClick={() => setStepIndex((i) => Math.max(0, i - 1))}
              disabled={stepIndex === 0}
              className="gap-1.5"
            >
              <ArrowLeft className="h-4 w-4" />
              Previous
            </Button>
            {stepIndex < WIZARD_STEPS.length - 1 ? (
              <Button
                type="button"
                onClick={handleNextStep}
                disabled={isSaving}
                className="gap-1.5"
              >
                {isSaving ? "Saving..." : "Save & Next"}
                <ArrowRight className="h-4 w-4" />
              </Button>
            ) : null}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
