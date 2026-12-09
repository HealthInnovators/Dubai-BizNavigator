"use client";

import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Bell, CalendarClock, ExternalLink, History, ShieldCheck } from "lucide-react";
import { DashboardShell } from "@/components/layout/DashboardShell";
import { WorkspaceSelectorBanner } from "@/components/workspace/WorkspaceSelectorBanner";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { useActiveWorkspace } from "@/hooks/useActiveWorkspace";
import {
  dispatchComplianceNotifications,
  evaluateComplianceRegulatoryChange,
  fetchComplianceCalendar,
  listComplianceAssessments,
  runComplianceAssessment,
} from "@/services/bizClient";
import type { WorkspaceComplianceAssessmentResponse } from "@/types/platform";

export default function CompliancePage() {
  const queryClient = useQueryClient();
  const { workspaces, activeWorkspace, selectWorkspace, isLoading, error } = useActiveWorkspace();

  const [jurisdiction, setJurisdiction] = useState("DIC");
  const [annualRevenue, setAnnualRevenue] = useState("600000");
  const [taxableIncome, setTaxableIncome] = useState("250000");
  const [qfzpSubstance, setQfzpSubstance] = useState("no");
  const [auditedStmts, setAuditedStmts] = useState("no");
  const [latestResult, setLatestResult] = useState<WorkspaceComplianceAssessmentResponse | null>(
    null
  );

  const [changeTitle, setChangeTitle] = useState(
    "FTA Clarifies QFZP Audited Financial Statements Filing Timeline"
  );
  const [changeUrl, setChangeUrl] = useState("https://tax.gov.ae/en/taxes/corporate.tax");
  const [changeSummary, setChangeSummary] = useState(
    "Updated guidance clarifies conditions for Qualifying Free Zone Persons claiming 0% corporate tax."
  );

  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [isBusy, setIsBusy] = useState(false);

  const historyQuery = useQuery({
    queryKey: ["compliance-assessments", activeWorkspace?.id],
    queryFn: () => listComplianceAssessments(activeWorkspace!.id),
    enabled: Boolean(activeWorkspace?.id),
  });

  const calendarQuery = useQuery({
    queryKey: ["compliance-calendar", activeWorkspace?.id],
    queryFn: () => fetchComplianceCalendar(activeWorkspace!.id),
    enabled: Boolean(activeWorkspace?.id),
  });

  async function handleRunAssessment(e: React.FormEvent) {
    e.preventDefault();
    if (!activeWorkspace) return;
    setErrorMsg(null);
    setStatusMsg(null);
    setIsBusy(true);
    try {
      const res = await runComplianceAssessment(activeWorkspace.id, {
        profile: {
          legal_structure: jurisdiction === "DET" ? "Mainland LLC" : "FreeZone FZ-LLC",
          jurisdiction,
          business_activities: ["B2B Software / SaaS"],
          expected_annual_revenue_aed: Number(annualRevenue) || 0,
          estimated_taxable_income_aed: Number(taxableIncome) || 0,
          has_qualifying_freezone_substance: qfzpSubstance === "yes",
          has_audited_financial_statements: auditedStmts === "yes",
          employee_count: 3,
        },
        regenerate_calendar: true,
      });
      setLatestResult(res);
      queryClient.invalidateQueries({ queryKey: ["compliance-assessments", activeWorkspace.id] });
      queryClient.invalidateQueries({ queryKey: ["compliance-calendar", activeWorkspace.id] });
      setStatusMsg(
        `Completed compliance assessment v${res.assessment_version} across 6 UAE domains and generated workspace calendar deadlines.`
      );
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Compliance assessment failed");
    } finally {
      setIsBusy(false);
    }
  }

  async function handleDispatchNotifications() {
    if (!activeWorkspace) return;
    setErrorMsg(null);
    setIsBusy(true);
    try {
      const res = await dispatchComplianceNotifications(activeWorkspace.id);
      setStatusMsg(
        `Checked ${res.deadlines_checked} deadlines: sent ${res.emails_sent} email notifications & created ${res.in_app_alerts_created} in-app alerts.`
      );
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Notification dispatch failed");
    } finally {
      setIsBusy(false);
    }
  }

  async function handleEvaluateChange(e: React.FormEvent) {
    e.preventDefault();
    setErrorMsg(null);
    setIsBusy(true);
    try {
      await evaluateComplianceRegulatoryChange({
        authority: "FTA",
        title: changeTitle,
        change_summary: changeSummary,
        source_url: changeUrl,
      });
      setStatusMsg(
        "Regulatory update evaluated cleanly against tenant workspaces (history preserved)."
      );
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Regulatory change evaluation failed");
    } finally {
      setIsBusy(false);
    }
  }

  return (
    <DashboardShell
      title="UAE Tax & Regulatory Compliance"
      description="Corporate Tax (0%/9%/QFZP/SBR), VAT thresholds (AED 375,000 / 187,500), UBO, AML/KYC, ESR, and statutory calendars."
      actions={
        <Button
          type="button"
          variant="outline"
          size="sm"
          onClick={handleDispatchNotifications}
          disabled={!activeWorkspace || isBusy}
          className="gap-1.5"
        >
          <Bell className="h-4 w-4" />
          Dispatch Deadline Reminders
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
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-base">
                <ShieldCheck className="h-4 w-4 text-primary" />
                Run 6-Domain Compliance Assessment
              </CardTitle>
              <CardDescription>
                Evaluates FTA thresholds without blindly assuming 0% Free Zone Corporate Tax.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleRunAssessment} className="space-y-4">
                <div className="grid gap-3 sm:grid-cols-2">
                  <div className="space-y-1">
                    <Label htmlFor="comp-jur">Jurisdiction</Label>
                    <Select
                      id="comp-jur"
                      value={jurisdiction}
                      onChange={(e) => setJurisdiction(e.target.value)}
                    >
                      <option value="DIC">Free Zone (DIC)</option>
                      <option value="DMCC">Free Zone (DMCC)</option>
                      <option value="DIFC">DIFC</option>
                      <option value="DET">Dubai Mainland (DET)</option>
                    </Select>
                  </div>
                  <div className="space-y-1">
                    <Label htmlFor="comp-rev">Annual Revenue (AED)</Label>
                    <Input
                      id="comp-rev"
                      type="number"
                      value={annualRevenue}
                      onChange={(e) => setAnnualRevenue(e.target.value)}
                    />
                  </div>
                  <div className="space-y-1">
                    <Label htmlFor="comp-tax">Est. Taxable Income (AED)</Label>
                    <Input
                      id="comp-tax"
                      type="number"
                      value={taxableIncome}
                      onChange={(e) => setTaxableIncome(e.target.value)}
                    />
                  </div>
                  <div className="space-y-1">
                    <Label htmlFor="comp-qfzp">FZ Adequate Substance</Label>
                    <Select
                      id="comp-qfzp"
                      value={qfzpSubstance}
                      onChange={(e) => setQfzpSubstance(e.target.value)}
                    >
                      <option value="no">No / Not Yet Confirmed</option>
                      <option value="yes">Yes (Core Income Activities in FZ)</option>
                    </Select>
                  </div>
                </div>
                <div className="space-y-1">
                  <Label htmlFor="comp-audit">Audited Financial Statements Prepared</Label>
                  <Select
                    id="comp-audit"
                    value={auditedStmts}
                    onChange={(e) => setAuditedStmts(e.target.value)}
                  >
                    <option value="no">No</option>
                    <option value="yes">Yes</option>
                  </Select>
                </div>
                <Button type="submit" disabled={!activeWorkspace || isBusy} className="w-full">
                  {isBusy ? "Assessing UAE Obligations..." : "Run Verified Compliance Assessment"}
                </Button>
              </form>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">Evaluate Regulatory Change Impact</CardTitle>
              <CardDescription>
                Analyze new UAE notices while preserving historical assessment versions cleanly.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleEvaluateChange} className="space-y-3">
                <div className="space-y-1">
                  <Label htmlFor="chg-title">Regulatory Update Title</Label>
                  <Input
                    id="chg-title"
                    value={changeTitle}
                    onChange={(e) => setChangeTitle(e.target.value)}
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="chg-url">Official Source URL</Label>
                  <Input
                    id="chg-url"
                    value={changeUrl}
                    onChange={(e) => setChangeUrl(e.target.value)}
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="chg-sum">Summary</Label>
                  <Input
                    id="chg-sum"
                    value={changeSummary}
                    onChange={(e) => setChangeSummary(e.target.value)}
                  />
                </div>
                <Button type="submit" variant="outline" disabled={isBusy} className="w-full">
                  Evaluate Across Tenant Workspaces
                </Button>
              </form>
            </CardContent>
          </Card>
        </div>

        {/* Assessment Results Matrix */}
        {latestResult ? (
          <div className="grid gap-6 md:grid-cols-2">
            <Card>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <CardTitle className="text-base">UAE VAT Assessment</CardTitle>
                  <Badge>{latestResult.report.vat.status}</Badge>
                </div>
              </CardHeader>
              <CardContent className="space-y-2 text-xs">
                <p className="text-muted-foreground">{latestResult.report.vat.explanation}</p>
                <div className="grid grid-cols-2 gap-2 pt-2">
                  <div>
                    Mandatory: AED{" "}
                    {latestResult.report.vat.mandatory_threshold_aed.toLocaleString()}
                  </div>
                  <div>
                    Voluntary: AED{" "}
                    {latestResult.report.vat.voluntary_threshold_aed.toLocaleString()}
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <CardTitle className="text-base">UAE Corporate Tax</CardTitle>
                  <Badge>
                    {(latestResult.report.corporate_tax.applicable_tax_rate * 100).toFixed(0)}% Rate
                  </Badge>
                </div>
              </CardHeader>
              <CardContent className="space-y-2 text-xs">
                <p className="text-muted-foreground">
                  {latestResult.report.corporate_tax.explanation}
                </p>
                <div className="flex flex-wrap gap-2 pt-1">
                  <Badge variant="outline">
                    QFZP Eligible: {latestResult.report.corporate_tax.qfzp_eligible ? "Yes" : "No"}
                  </Badge>
                  <Badge variant="outline">
                    Small Business Relief:{" "}
                    {latestResult.report.corporate_tax.small_business_relief_eligible
                      ? "Eligible"
                      : "N/A"}
                  </Badge>
                </div>
              </CardContent>
            </Card>
          </div>
        ) : null}

        {/* Workspace Statutory Calendar */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <CalendarClock className="h-4 w-4 text-primary" />
              Statutory Compliance Calendar
            </CardTitle>
          </CardHeader>
          <CardContent className="overflow-x-auto">
            {(calendarQuery.data ?? []).length === 0 ? (
              <p className="text-xs text-muted-foreground">
                Run a compliance assessment above to generate statutory filing deadlines.
              </p>
            ) : (
              <table className="w-full min-w-[680px] text-left text-xs">
                <thead className="border-b border-border text-muted-foreground">
                  <tr>
                    <th className="py-2 pr-4 font-semibold">Deadline</th>
                    <th className="py-2 pr-4 font-semibold">Authority</th>
                    <th className="py-2 pr-4 font-semibold">Due Date</th>
                    <th className="py-2 pr-4 font-semibold">Owner</th>
                    <th className="py-2 pr-4 font-semibold">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {(calendarQuery.data ?? []).map((item) => (
                    <tr key={item.deadline_id}>
                      <td className="py-2.5 pr-4">
                        <div className="font-semibold">{item.title}</div>
                        <div className="text-muted-foreground">{item.requirement_text}</div>
                      </td>
                      <td className="py-2.5 pr-4">{item.applicable_authority}</td>
                      <td className="py-2.5 pr-4">{item.due_date}</td>
                      <td className="py-2.5 pr-4 text-muted-foreground">
                        {item.responsible_party}
                      </td>
                      <td className="py-2.5 pr-4">
                        <Badge variant="outline">{item.status}</Badge>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </CardContent>
        </Card>

        {/* Preserved Assessment History */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <History className="h-4 w-4 text-primary" />
              Preserved Compliance Assessment History
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2 text-xs">
            {(historyQuery.data ?? []).length === 0 ? (
              <p className="text-muted-foreground">
                No historical assessments saved for this workspace.
              </p>
            ) : (
              (historyQuery.data ?? []).slice(0, 8).map((item) => (
                <div
                  key={item.assessment_id}
                  className="flex items-center justify-between rounded-md border border-border px-3 py-2"
                >
                  <div>
                    <span className="font-semibold uppercase">{item.domain_category}</span> ·{" "}
                    <span className="text-muted-foreground">v{item.assessment_version}</span> ·{" "}
                    <span>{item.notes}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge variant="outline">{item.status}</Badge>
                    {item.citation_urls[0] ? (
                      <a
                        href={item.citation_urls[0]}
                        target="_blank"
                        rel="noreferrer"
                        className="text-primary hover:underline"
                      >
                        <ExternalLink className="h-3.5 w-3.5" />
                      </a>
                    ) : null}
                  </div>
                </div>
              ))
            )}
          </CardContent>
        </Card>
      </div>
    </DashboardShell>
  );
}
