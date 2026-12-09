"use client";

import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, ExternalLink, Scale, SlidersHorizontal, Sparkles } from "lucide-react";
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
  analyzeWorkspaceLicensing,
  fetchLatestRecommendation,
  submitLicensingDecision,
} from "@/services/bizClient";
import type { EvaluatedJurisdictionResult, ScoringWeights } from "@/types/platform";

const DEFAULT_WEIGHTS: ScoringWeights = {
  business_activity_compatibility: 0.16,
  target_market_alignment: 0.15,
  ownership_requirements: 0.08,
  visa_requirements: 0.09,
  office_requirements: 0.08,
  estimated_setup_costs: 0.11,
  tax_implications: 0.08,
  operational_flexibility: 0.07,
  mainland_trading_restrictions: 0.08,
  banking_readiness: 0.05,
  regulatory_complexity: 0.05,
};

export default function LicensingPage() {
  const queryClient = useQueryClient();
  const { workspaces, activeWorkspace, selectWorkspace, isLoading, error } = useActiveWorkspace();

  const [weights, setWeights] = useState<ScoringWeights>(DEFAULT_WEIGHTS);
  const [showWeights, setShowWeights] = useState(false);
  const [selectedOptionCode, setSelectedOptionCode] = useState<string>("");
  const [decisionNotes, setDecisionNotes] = useState("");
  const [actionStatus, setActionStatus] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [isDeciding, setIsDeciding] = useState(false);

  const recQuery = useQuery({
    queryKey: ["licensing-recommendation", activeWorkspace?.id],
    queryFn: () => fetchLatestRecommendation(activeWorkspace!.id),
    enabled: Boolean(activeWorkspace?.id),
    retry: false,
  });

  const recommendation = recQuery.data ?? null;
  const options = recommendation?.report.option_evaluations ?? [];
  const chosenOption: EvaluatedJurisdictionResult | undefined =
    options.find((o) => o.option_code === selectedOptionCode) ?? options[0];

  async function handleRunAnalysis() {
    if (!activeWorkspace) return;
    setActionError(null);
    setActionStatus(null);
    setIsAnalyzing(true);
    try {
      const updated = await analyzeWorkspaceLicensing(activeWorkspace.id, { weights });
      queryClient.setQueryData(["licensing-recommendation", activeWorkspace.id], updated);
      setActionStatus(
        `Generated recommendation v${updated.recommendation_version}: ${updated.recommended_authority} (${updated.confidence_score}% confidence).`
      );
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Licensing analysis failed");
    } finally {
      setIsAnalyzing(false);
    }
  }

  async function handleDecision(
    userDecision: "approved" | "selected_alternative" | "request_changes" | "rejected"
  ) {
    if (!recommendation || !chosenOption) return;
    setActionError(null);
    setActionStatus(null);
    setIsDeciding(true);
    try {
      const updated = await submitLicensingDecision(recommendation.recommendation_id, {
        selected_jurisdiction: chosenOption.authority_name,
        selected_licence_type: chosenOption.licence_type,
        user_decision: userDecision,
        decision_notes: decisionNotes || `Founder selected ${userDecision}`,
      });
      queryClient.setQueryData(["licensing-recommendation", activeWorkspace?.id], updated);
      setActionStatus(
        `Decision '${userDecision}' recorded for ${chosenOption.authority_name}. Proceed to Registration: ${
          updated.can_proceed_to_registration ? "Unlocked" : "Pending approval"
        }.`
      );
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Failed to save licensing decision");
    } finally {
      setIsDeciding(false);
    }
  }

  return (
    <DashboardShell
      title="Licensing & Jurisdiction Comparison"
      description="Explainable 11-criterion evaluation across Dubai Mainland DET (Normal & Instant) and leading Free Zones."
      actions={
        <div className="flex flex-wrap gap-2">
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => setShowWeights((s) => !s)}
            className="gap-1.5"
          >
            <SlidersHorizontal className="h-4 w-4" />
            Customize Weights
          </Button>
          <Button
            type="button"
            size="sm"
            onClick={handleRunAnalysis}
            disabled={!activeWorkspace || isAnalyzing}
            className="gap-1.5"
          >
            <Sparkles className="h-4 w-4" />
            {isAnalyzing ? "Analyzing..." : "Run Licensing Analysis"}
          </Button>
        </div>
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

        {actionError ? <Alert variant="destructive">{actionError}</Alert> : null}
        {actionStatus ? <Alert variant="success">{actionStatus}</Alert> : null}

        {showWeights ? (
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Custom 11-Criterion Scoring Weights</CardTitle>
              <CardDescription>
                Adjust priority weights (backend normalizes weights cleanly to sum to 1.0).
              </CardDescription>
            </CardHeader>
            <CardContent className="grid gap-3 sm:grid-cols-3 lg:grid-cols-4">
              {(Object.keys(weights) as Array<keyof ScoringWeights>).map((key) => (
                <div key={key} className="space-y-1">
                  <Label className="text-xs">{key.replace(/_/g, " ")}</Label>
                  <Input
                    type="number"
                    step="0.01"
                    min="0"
                    max="1"
                    value={weights[key]}
                    onChange={(e) =>
                      setWeights((prev) => ({
                        ...prev,
                        [key]: Number(e.target.value) || 0,
                      }))
                    }
                  />
                </div>
              ))}
            </CardContent>
          </Card>
        ) : null}

        {!recommendation ? (
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Scale className="h-5 w-5 text-primary" />
                No Recommendation Generated Yet
              </CardTitle>
              <CardDescription>
                Click &ldquo;Run Licensing Analysis&rdquo; above to score Dubai Mainland DET and
                Free Zones against your saved business profile.
              </CardDescription>
            </CardHeader>
          </Card>
        ) : (
          <div className="space-y-6">
            {/* Summary Recommendation Card */}
            <Card className="border-primary/40 bg-primary/5">
              <CardHeader>
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <Badge className="mb-2">
                      Version {recommendation.recommendation_version} · {recommendation.pathway}
                    </Badge>
                    <CardTitle className="text-xl">
                      Recommended: {recommendation.recommended_authority} (
                      {recommendation.licence_type})
                    </CardTitle>
                    <CardDescription className="mt-1">
                      {recommendation.report.recommendation_explanation}
                    </CardDescription>
                  </div>
                  <div className="text-right">
                    <div className="text-2xl font-bold text-primary">
                      {recommendation.confidence_score.toFixed(1)}%
                    </div>
                    <div className="text-xs text-muted-foreground">Weighted Fit Score</div>
                    <Badge
                      variant={recommendation.can_proceed_to_registration ? "default" : "outline"}
                      className="mt-2"
                    >
                      {recommendation.can_proceed_to_registration
                        ? "Approved for Registration"
                        : "Awaiting Founder Approval"}
                    </Badge>
                  </div>
                </div>
              </CardHeader>
              <CardContent className="grid gap-4 md:grid-cols-2 text-xs">
                <div className="space-y-1.5 rounded-md border border-border bg-card p-3">
                  <div className="font-semibold">Tax & Local Market Conditions</div>
                  <p className="text-muted-foreground">
                    {recommendation.report.tax_considerations}
                  </p>
                  <p className="text-muted-foreground">
                    {recommendation.report.trading_restrictions}
                  </p>
                </div>
                <div className="space-y-1.5 rounded-md border border-border bg-card p-3">
                  <div className="font-semibold">Trade-offs & Timeline</div>
                  <p className="text-muted-foreground">
                    Timeline: {recommendation.report.expected_processing_timeline} · Office:{" "}
                    {recommendation.report.office_requirements}
                  </p>
                  <ul className="list-disc pl-4 text-muted-foreground">
                    {recommendation.report.trade_offs_accepted.map((t, idx) => (
                      <li key={idx}>{t}</li>
                    ))}
                  </ul>
                </div>
              </CardContent>
            </Card>

            {/* Full Comparison Table */}
            <Card>
              <CardHeader>
                <CardTitle className="text-base">
                  Side-by-Side Jurisdiction Comparison Matrix
                </CardTitle>
                <CardDescription>
                  Official authority fees are clearly separated from estimated 3rd-party or internal
                  projections.
                </CardDescription>
              </CardHeader>
              <CardContent className="overflow-x-auto">
                <table className="w-full min-w-[780px] text-left text-xs">
                  <thead className="border-b border-border text-muted-foreground">
                    <tr>
                      <th className="py-2.5 pr-4 font-semibold">Authority & Track</th>
                      <th className="py-2.5 pr-4 font-semibold">Eligible</th>
                      <th className="py-2.5 pr-4 font-semibold">Score</th>
                      <th className="py-2.5 pr-4 font-semibold">Total Est. Cost (AED)</th>
                      <th className="py-2.5 pr-4 font-semibold">Official Fees (AED)</th>
                      <th className="py-2.5 pr-4 font-semibold">Visas</th>
                      <th className="py-2.5 pr-4 font-semibold">Office / Timeline</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border">
                    {options.map((opt) => (
                      <tr
                        key={opt.option_code}
                        onClick={() => setSelectedOptionCode(opt.option_code)}
                        className={`cursor-pointer transition hover:bg-muted/40 ${
                          chosenOption?.option_code === opt.option_code ? "bg-primary/10" : ""
                        }`}
                      >
                        <td className="py-3 pr-4">
                          <div className="font-semibold text-foreground">{opt.authority_name}</div>
                          <div className="text-muted-foreground">
                            {opt.entity_structure} · {opt.licence_type}
                          </div>
                        </td>
                        <td className="py-3 pr-4">
                          <Badge variant={opt.eligible ? "default" : "outline"}>
                            {opt.eligible ? "Yes" : "Restricted"}
                          </Badge>
                        </td>
                        <td className="py-3 pr-4 font-bold text-primary">
                          {opt.weighted_total_score.toFixed(1)}
                        </td>
                        <td className="py-3 pr-4 font-medium">
                          {opt.estimated_total_aed_min.toLocaleString()} –{" "}
                          {opt.estimated_total_aed_max.toLocaleString()}
                        </td>
                        <td className="py-3 pr-4 text-muted-foreground">
                          {opt.official_fees_aed_min.toLocaleString()} –{" "}
                          {opt.official_fees_aed_max.toLocaleString()}
                        </td>
                        <td className="py-3 pr-4">{opt.visa_capacity}</td>
                        <td className="py-3 pr-4 text-muted-foreground">
                          <div>{opt.office_requirement}</div>
                          <div className="text-[11px]">{opt.expected_processing_timeline}</div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </CardContent>
            </Card>

            {/* Criterion Drilldown & Explicit HITL Decision */}
            <div className="grid gap-6 lg:grid-cols-2">
              <Card>
                <CardHeader>
                  <CardTitle className="text-base">
                    Scoring Breakdown: {chosenOption?.authority_name}
                  </CardTitle>
                  <CardDescription>
                    Click any row in the comparison table to inspect its weighted criteria.
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-2.5 text-xs">
                  {(chosenOption?.criteria_breakdown ?? []).map((c) => (
                    <div key={c.criterion} className="rounded-md border border-border p-2.5">
                      <div className="flex items-center justify-between font-semibold">
                        <span>{c.criterion.replace(/_/g, " ")}</span>
                        <span>
                          {c.raw_score.toFixed(0)}/100 (wt {(c.weight * 100).toFixed(0)}%)
                        </span>
                      </div>
                      <p className="mt-1 text-muted-foreground">{c.formula_explanation}</p>
                    </div>
                  ))}
                  {chosenOption?.official_url ? (
                    <a
                      href={chosenOption.official_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 pt-2 text-primary hover:underline"
                    >
                      Verify on {chosenOption.authority_code} Official Portal{" "}
                      <ExternalLink className="h-3.5 w-3.5" />
                    </a>
                  ) : null}
                </CardContent>
              </Card>

              <Card className="border-amber-500/30">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-base">
                    <CheckCircle2 className="h-4 w-4 text-primary" />
                    Founder Selection & Approval (HITL Gate 1)
                  </CardTitle>
                  <CardDescription>
                    Select your preferred jurisdiction and explicitly authorize proceeding to
                    registration preparation.
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="space-y-1.5">
                    <Label htmlFor="select-jurisdiction">Chosen Authority Option</Label>
                    <Select
                      id="select-jurisdiction"
                      value={chosenOption?.option_code ?? ""}
                      onChange={(e) => setSelectedOptionCode(e.target.value)}
                    >
                      {options.map((opt) => (
                        <option key={opt.option_code} value={opt.option_code}>
                          {opt.authority_name} — {opt.licence_type} (Score:{" "}
                          {opt.weighted_total_score.toFixed(1)})
                        </option>
                      ))}
                    </Select>
                  </div>

                  <div className="space-y-1.5">
                    <Label htmlFor="decision-notes">Founder Decision Notes</Label>
                    <Input
                      id="decision-notes"
                      placeholder="Confirm alignment with target market & capital plan"
                      value={decisionNotes}
                      onChange={(e) => setDecisionNotes(e.target.value)}
                    />
                  </div>

                  <div className="flex flex-wrap gap-2">
                    <Button
                      type="button"
                      disabled={isDeciding}
                      onClick={() => handleDecision("approved")}
                    >
                      Approve Recommended
                    </Button>
                    <Button
                      type="button"
                      variant="outline"
                      disabled={isDeciding}
                      onClick={() => handleDecision("selected_alternative")}
                    >
                      Select Alternative
                    </Button>
                    <Button
                      type="button"
                      variant="outline"
                      disabled={isDeciding}
                      onClick={() => handleDecision("request_changes")}
                    >
                      Request Changes
                    </Button>
                  </div>

                  {recommendation.user_decision ? (
                    <Alert variant="success">
                      Recorded decision: <strong>{recommendation.user_decision}</strong> on{" "}
                      <strong>{recommendation.selected_jurisdiction}</strong>.
                    </Alert>
                  ) : null}
                </CardContent>
              </Card>
            </div>
          </div>
        )}
      </div>
    </DashboardShell>
  );
}
