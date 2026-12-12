"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { CheckCircle2, Download, Info, Landmark, Lock, TrendingUp } from "lucide-react";
import { DashboardShell } from "@/components/layout/DashboardShell";
import { WorkspaceSelectorBanner } from "@/components/workspace/WorkspaceSelectorBanner";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Progress } from "@/components/ui/progress";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { useActiveWorkspace } from "@/hooks/useActiveWorkspace";
import {
  approveBankingPackage,
  assessBankingReadiness,
  downloadBankingBusinessPlanPdf,
  listBankingPartners,
  submitBankingPackage,
  updateProjectionAssumptions,
} from "@/services/bizClient";
import type { BankingPackageResponse, FinancialModelResult } from "@/types/platform";

export default function BankingPage() {
  const { workspaces, activeWorkspace, selectWorkspace, isLoading, error } = useActiveWorkspace();

  const [partnerCode, setPartnerCode] = useState("wio_business");
  const [sourceOfFundsNotes, setSourceOfFundsNotes] = useState(
    "Founder audited personal savings and prior seed equity investment."
  );
  const [founderKycReady, setFounderKycReady] = useState(true);
  const [incorporationReady, setIncorporationReady] = useState(true);
  const [uboReady, setUboReady] = useState(true);
  const [sourceOfFundsReady, setSourceOfFundsReady] = useState(true);

  const [capitalInput, setCapitalInput] = useState("150000");
  const [month1RevInput, setMonth1RevInput] = useState("25000");
  const [growthRateInput, setGrowthRateInput] = useState("0.10");
  const [payrollInput, setPayrollInput] = useState("12000");

  const [pkg, setPkg] = useState<BankingPackageResponse | null>(null);
  const [finModel, setFinModel] = useState<FinancialModelResult | null>(null);
  const [confirmSubmit, setConfirmSubmit] = useState(false);
  const [sandboxRef, setSandboxRef] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [isBusy, setIsBusy] = useState(false);

  const partnersQuery = useQuery({
    queryKey: ["banking-partners"],
    queryFn: () => listBankingPartners(),
  });

  async function handleRunReadiness() {
    if (!activeWorkspace) return;
    setErrorMsg(null);
    setStatusMsg(null);
    setSandboxRef(null);
    setIsBusy(true);
    try {
      const res = await assessBankingReadiness(activeWorkspace.id, {
        readiness_profile: {
          partner_code: partnerCode,
          jurisdiction_pathway: "FreeZone",
          target_authority: "DIC",
          licence_category: "Technology",
          business_sector: "B2B SaaS",
          founder_kyc_verified: founderKycReady,
          incorporation_docs_ready: incorporationReady,
          moa_and_share_register_ready: incorporationReady,
          ubo_declaration_verified: uboReady,
          proof_of_address_available: true,
          source_of_funds_documented: sourceOfFundsReady,
          financial_projections_complete: true,
          compliance_checklist_ready: true,
          capital_aed: Number(capitalInput) || 150000,
        },
        assumptions: {
          initial_capital_aed: Number(capitalInput) || 150000,
          month_1_revenue_aed: Number(month1RevInput) || 25000,
          monthly_revenue_growth_rate: Number(growthRateInput) || 0.1,
          monthly_payroll_aed: Number(payrollInput) || 12000,
          assumption_sources: {
            initial_capital_aed: "user_provided",
            month_1_revenue_aed: "user_provided",
            monthly_revenue_growth_rate: "user_provided",
            monthly_payroll_aed: "user_provided",
          },
        },
        source_of_funds_notes: sourceOfFundsNotes,
      });
      setPkg(res);
      setFinModel(res.financial_model);
      setStatusMsg(
        `Prepared banking package for ${res.readiness_report.partner_display_name} & generated 17-section business plan.`
      );
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Banking readiness assessment failed");
    } finally {
      setIsBusy(false);
    }
  }

  async function handleRecalculateAssumptions() {
    if (!pkg) return;
    setErrorMsg(null);
    setIsBusy(true);
    try {
      const updated = await updateProjectionAssumptions(pkg.projection_id, {
        initial_capital_aed: Number(capitalInput) || 150000,
        month_1_revenue_aed: Number(month1RevInput) || 25000,
        monthly_revenue_growth_rate: Number(growthRateInput) || 0.1,
        monthly_payroll_aed: Number(payrollInput) || 12000,
      });
      setFinModel(updated.model);
      setStatusMsg("12-month financial projections recalculated cleanly (marked user_provided).");
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to update financial assumptions");
    } finally {
      setIsBusy(false);
    }
  }

  async function handleApproveAndSubmit() {
    if (!pkg) return;
    if (!confirmSubmit) {
      setErrorMsg(
        "Please tick the explicit confirmation box before submitting to the banking sandbox."
      );
      return;
    }
    setErrorMsg(null);
    setIsBusy(true);
    try {
      const approved = await approveBankingPackage(pkg.package_id, {
        authorized_by_user: true,
        approved_partner_integration: true,
        notes: "Founder reviewed KYB readiness & 17-section business plan",
      });
      setPkg(approved);
      const submitted = await submitBankingPackage(pkg.package_id, {
        initiate_transaction: false,
        notes: "Submit banking readiness package to partner sandbox",
      });
      setSandboxRef(submitted.sandbox_reference_id);
      setStatusMsg(submitted.message);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Banking submission failed");
    } finally {
      setIsBusy(false);
    }
  }

  const activePartner = (partnersQuery.data ?? []).find(
    (p) => p.capabilities.partner_code === partnerCode
  );

  return (
    <DashboardShell
      title="Corporate Banking Readiness & Financial Plan"
      description="Partner KYB checklists, editable 12-month financial projections, 17-section PDF business plan, and HITL-gated sandbox submission."
      actions={
        <Button
          type="button"
          onClick={handleRunReadiness}
          disabled={!activeWorkspace || isBusy}
          className="gap-1.5"
        >
          <Landmark className="h-4 w-4" />
          {isBusy ? "Evaluating..." : "Assess Banking Readiness"}
        </Button>
      }
    >
      <div className="space-y-6">
        <WorkspaceSelectorBanner
          workspaces={workspaces}
          activeWorkspace={activeWorkspace}
          onSelect={selectWorkspace}
          isLoading={isLoading}
          error={error}
        />

        {errorMsg ? <Alert variant="destructive">{errorMsg}</Alert> : null}
        {statusMsg ? <Alert variant="success">{statusMsg}</Alert> : null}

        <div className="grid gap-6 lg:grid-cols-2">
          {/* Partner & KYB Controls */}
          <Card>
            <CardHeader>
              <CardTitle className="text-base">1. Banking Partner & KYB Evidence</CardTitle>
              <CardDescription>
                Select a UAE partner adapter (sandbox/mock integration) and confirm current KYB
                readiness.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-1.5">
                <Label htmlFor="bank-partner">Banking Partner Adapter</Label>
                <Select
                  id="bank-partner"
                  value={partnerCode}
                  onChange={(e) => setPartnerCode(e.target.value)}
                >
                  {(partnersQuery.data ?? []).map((p) => (
                    <option key={p.capabilities.partner_code} value={p.capabilities.partner_code}>
                      {p.capabilities.display_name} ({p.capabilities.integration_mode})
                    </option>
                  ))}
                  {!partnersQuery.data?.length ? (
                    <option value="wio_business">Wio Business (Sandbox Adapter)</option>
                  ) : null}
                </Select>
              </div>

              {activePartner ? (
                <div className="rounded-md border border-border bg-muted/20 p-3 text-xs text-muted-foreground">
                  <div className="font-semibold text-foreground">
                    {activePartner.capabilities.display_name}
                  </div>
                  <p className="mt-1">{activePartner.capabilities.notes}</p>
                  <p className="mt-1">
                    Typical onboarding: {activePartner.capabilities.typical_onboarding_days} ·
                    Requirements loaded: {activePartner.requirements.length}
                  </p>
                </div>
              ) : null}

              <div className="grid gap-2 sm:grid-cols-2 text-xs">
                <label className="flex items-center gap-2 rounded-md border border-border p-2.5">
                  <input
                    type="checkbox"
                    checked={founderKycReady}
                    onChange={(e) => setFounderKycReady(e.target.checked)}
                  />
                  <span>Founder Passports Verified</span>
                </label>
                <label className="flex items-center gap-2 rounded-md border border-border p-2.5">
                  <input
                    type="checkbox"
                    checked={incorporationReady}
                    onChange={(e) => setIncorporationReady(e.target.checked)}
                  />
                  <span>Trade Licence / MOA Draft Ready</span>
                </label>
                <label className="flex items-center gap-2 rounded-md border border-border p-2.5">
                  <input
                    type="checkbox"
                    checked={uboReady}
                    onChange={(e) => setUboReady(e.target.checked)}
                  />
                  <span>UBO Declaration Verified</span>
                </label>
                <label className="flex items-center gap-2 rounded-md border border-border p-2.5">
                  <input
                    type="checkbox"
                    checked={sourceOfFundsReady}
                    onChange={(e) => setSourceOfFundsReady(e.target.checked)}
                  />
                  <span>Source of Funds Documented</span>
                </label>
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="sof-notes">Source of Funds Narrative</Label>
                <Textarea
                  id="sof-notes"
                  rows={2}
                  value={sourceOfFundsNotes}
                  onChange={(e) => setSourceOfFundsNotes(e.target.value)}
                />
              </div>
            </CardContent>
          </Card>

          {/* Editable Financial Assumptions */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-base">
                <TrendingUp className="h-4 w-4 text-primary" />
                2. Editable 12-Month Financial Assumptions
              </CardTitle>
              <CardDescription>
                Deterministic math — edits automatically tag figures as `user_provided`.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid gap-3 sm:grid-cols-2">
                <div className="space-y-1">
                  <Label htmlFor="fin-cap">Initial Capital (AED)</Label>
                  <Input
                    id="fin-cap"
                    type="number"
                    value={capitalInput}
                    onChange={(e) => setCapitalInput(e.target.value)}
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="fin-rev">Month 1 Revenue (AED)</Label>
                  <Input
                    id="fin-rev"
                    type="number"
                    value={month1RevInput}
                    onChange={(e) => setMonth1RevInput(e.target.value)}
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="fin-growth">Monthly Growth (e.g. 0.10 = 10%)</Label>
                  <Input
                    id="fin-growth"
                    type="number"
                    step="0.01"
                    value={growthRateInput}
                    onChange={(e) => setGrowthRateInput(e.target.value)}
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="fin-pay">Monthly Payroll (AED)</Label>
                  <Input
                    id="fin-pay"
                    type="number"
                    value={payrollInput}
                    onChange={(e) => setPayrollInput(e.target.value)}
                  />
                </div>
              </div>

              {pkg ? (
                <Button
                  type="button"
                  variant="outline"
                  onClick={handleRecalculateAssumptions}
                  disabled={isBusy}
                  className="w-full"
                >
                  Recalculate 12-Month Model with Edited Assumptions
                </Button>
              ) : null}

              {finModel ? (
                <div className="grid grid-cols-2 gap-3 rounded-lg border border-border bg-muted/20 p-3 text-xs">
                  <div>
                    <div className="text-muted-foreground">Year 1 Revenue</div>
                    <div className="text-base font-bold">
                      AED {(finModel.annual_revenue_aed ?? 0).toLocaleString()}
                    </div>
                  </div>
                  <div>
                    <div className="text-muted-foreground">Year 1 Net Profit / Loss</div>
                    <div className="text-base font-bold">
                      AED {(finModel.annual_net_profit_loss_aed ?? 0).toLocaleString()}
                    </div>
                  </div>
                  <div>
                    <div className="text-muted-foreground">Ending Cash Balance</div>
                    <div className="font-semibold">
                      AED {(finModel.ending_cash_balance_aed ?? 0).toLocaleString()}
                    </div>
                  </div>
                  <div>
                    <div className="text-muted-foreground">Model Consistency</div>
                    <div className="font-semibold">
                      {finModel.mathematically_consistent ? "Verified Consistent" : "Review Notes"}
                    </div>
                  </div>
                </div>
              ) : null}
            </CardContent>
          </Card>
        </div>

        {/* Readiness Results, Disclaimer & 17-Section Business Plan */}
        {pkg ? (
          <div className="space-y-6">
            <Card>
              <CardHeader>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <CardTitle className="text-base">
                      KYB/KYC Readiness Completeness:{" "}
                      {pkg.readiness_report.readiness_score.toFixed(1)}%
                    </CardTitle>
                    <CardDescription>
                      Partner: {pkg.readiness_report.partner_display_name}
                    </CardDescription>
                  </div>
                  <div className="flex gap-2">
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      className="gap-1.5"
                      onClick={() => downloadBankingBusinessPlanPdf(activeWorkspace!.id)}
                    >
                      <Download className="h-4 w-4" />
                      Download 17-Section Business Plan (PDF)
                    </Button>
                  </div>
                </div>
                <Progress value={pkg.readiness_report.readiness_score} className="mt-3" />
              </CardHeader>
              <CardContent className="space-y-4">
                <Alert>
                  <div className="flex items-start gap-2">
                    <Info className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
                    <span>{pkg.readiness_report.score_methodology_disclaimer}</span>
                  </div>
                </Alert>

                <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4 text-xs">
                  {pkg.readiness_report.dimensions.map((dim) => (
                    <div key={dim.dimension} className="rounded-md border border-border p-3">
                      <div className="flex justify-between font-semibold">
                        <span>{dim.dimension.replace(/_/g, " ")}</span>
                        <span className="text-primary">{dim.raw_score.toFixed(0)}%</span>
                      </div>
                      <div className="mt-1 text-muted-foreground">
                        Weight: {(dim.weight * 100).toFixed(0)}%
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>

            {/* 17-Section Preview & Sandbox HITL Gate */}
            <div className="grid gap-6 lg:grid-cols-2">
              <Card>
                <CardHeader>
                  <CardTitle className="text-base">{pkg.business_plan.title}</CardTitle>
                  <CardDescription>
                    {Object.keys(pkg.business_plan.sections ?? {}).length} structured sections ready
                    for partner review.
                  </CardDescription>
                </CardHeader>
                <CardContent className="max-h-72 space-y-2 overflow-y-auto text-xs">
                  {Object.entries(pkg.business_plan.sections ?? {}).map(
                    ([secTitle, secContent]) => (
                      <div key={secTitle} className="rounded-md border border-border p-2.5">
                        <div className="font-semibold text-primary">{secTitle}</div>
                        <p className="mt-1 whitespace-pre-wrap text-muted-foreground">
                          {secContent}
                        </p>
                      </div>
                    )
                  )}
                </CardContent>
              </Card>

              <Card className="border-amber-500/40">
                <CardHeader>
                  <div className="flex items-center justify-between">
                    <CardTitle className="text-base">
                      Authorize Sandbox Application Package
                    </CardTitle>
                    <Badge variant="secondary" className="gap-1">
                      <Lock className="h-3 w-3" />
                      Transactions Blocked
                    </Badge>
                  </div>
                  <CardDescription>
                    Explicit founder sign-off is required before dispatching any banking KYB
                    dossier. Financial transactions remain strictly disabled.
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <label className="flex items-start gap-2 rounded-md border border-border p-3 text-xs">
                    <input
                      type="checkbox"
                      checked={confirmSubmit}
                      onChange={(e) => setConfirmSubmit(e.target.checked)}
                    />
                    <span>
                      I confirm I have verified the KYB checklist, source-of-funds narrative, and
                      17-section business plan for submission to the partner sandbox.
                    </span>
                  </label>
                  <Button
                    type="button"
                    onClick={handleApproveAndSubmit}
                    disabled={isBusy}
                    className="w-full"
                  >
                    Approve & Submit to Banking Partner Sandbox
                  </Button>
                  {sandboxRef ? (
                    <Alert variant="success">
                      <span className="inline-flex items-center gap-1.5">
                        <CheckCircle2 className="h-4 w-4" />
                        Sandbox Reference ID: <strong>{sandboxRef}</strong>
                      </span>
                    </Alert>
                  ) : null}
                </CardContent>
              </Card>
            </div>
          </div>
        ) : null}
      </div>
    </DashboardShell>
  );
}
