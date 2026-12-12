"use client";

import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, BookOpen, ExternalLink, Globe, Search, ShieldCheck } from "lucide-react";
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
  listOfficialRegulatorySources,
  listRegulatoryAlerts,
  reviewRegulatoryAlert,
  runRegulatoryResearch,
  searchRegulatoryKnowledgeBase,
} from "@/services/bizClient";
import type { KnowledgeBaseChunkHit, StructuredRegulatoryFindings } from "@/types/platform";

export default function RegulatoryPage() {
  const queryClient = useQueryClient();
  const { workspaces, activeWorkspace, selectWorkspace, isLoading, error } = useActiveWorkspace();

  const [question, setQuestion] = useState(
    "What are foreign ownership and Mainland vs Free Zone licensing rules for a B2B SaaS company in Dubai?"
  );
  const [sector, setSector] = useState("B2B SaaS");
  const [uaeLocalTrade, setUaeLocalTrade] = useState(false);
  const [findings, setFindings] = useState<StructuredRegulatoryFindings | null>(null);
  const [kbQuery, setKbQuery] = useState("Corporate Tax small business relief threshold");
  const [kbHits, setKbHits] = useState<KnowledgeBaseChunkHit[]>([]);
  const [actionMsg, setActionMsg] = useState<string | null>(null);
  const [actionErr, setActionErr] = useState<string | null>(null);
  const [isResearching, setIsResearching] = useState(false);
  const [isSearchingKb, setIsSearchingKb] = useState(false);

  const sourcesQuery = useQuery({
    queryKey: ["regulatory-sources"],
    queryFn: listOfficialRegulatorySources,
  });

  const alertsQuery = useQuery({
    queryKey: ["regulatory-alerts", activeWorkspace?.id],
    queryFn: () => listRegulatoryAlerts(activeWorkspace?.id),
  });

  async function handleRunResearch(e: React.FormEvent) {
    e.preventDefault();
    setActionErr(null);
    setActionMsg(null);
    setIsResearching(true);
    try {
      const res = await runRegulatoryResearch({
        question,
        sector,
        jurisdictions: ["Dubai Mainland", "DIC", "DMCC", "DIFC"],
        uae_local_trade: uaeLocalTrade,
      });
      setFindings(res);
      setActionMsg("Official portal regulatory research & citation audit completed.");
    } catch (err) {
      setActionErr(err instanceof Error ? err.message : "Research workflow failed");
    } finally {
      setIsResearching(false);
    }
  }

  async function handleKbSearch(e: React.FormEvent) {
    e.preventDefault();
    setActionErr(null);
    setIsSearchingKb(true);
    try {
      const res = await searchRegulatoryKnowledgeBase({
        query: kbQuery,
        limit: 5,
      });
      setKbHits(res);
    } catch (err) {
      setActionErr(err instanceof Error ? err.message : "Knowledge base search failed");
    } finally {
      setIsSearchingKb(false);
    }
  }

  async function handleReviewAlert(
    alertId: string,
    decision: "reviewed" | "applied_after_review" | "dismissed"
  ) {
    setActionErr(null);
    try {
      await reviewRegulatoryAlert(alertId, {
        decision,
        notes: `Marked ${decision} in Regulatory Console`,
      });
      queryClient.invalidateQueries({ queryKey: ["regulatory-alerts", activeWorkspace?.id] });
      setActionMsg(
        `Alert updated to '${decision}' (approved historical payloads remain preserved).`
      );
    } catch (err) {
      setActionErr(err instanceof Error ? err.message : "Alert review failed");
    }
  }

  return (
    <DashboardShell
      title="Regulatory Research & Official Alerts"
      description="Query verified UAE government portals, inspect versioned pgvector citations, and review regulatory change alerts."
    >
      <div className="space-y-6">
        <WorkspaceSelectorBanner
          workspaces={workspaces}
          activeWorkspace={activeWorkspace}
          onSelect={selectWorkspace}
          isLoading={isLoading}
          error={error}
        />

        {actionErr ? <Alert variant="destructive">{actionErr}</Alert> : null}
        {actionMsg ? <Alert variant="success">{actionMsg}</Alert> : null}

        <div className="grid gap-6 lg:grid-cols-2">
          {/* Official Research Form */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-base">
                <Globe className="h-4 w-4 text-primary" />
                Run Verified Official Research
              </CardTitle>
              <CardDescription>
                Authoritative regulatory claims strictly require verified UAE official portals.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <form onSubmit={handleRunResearch} className="space-y-3">
                <div className="space-y-1">
                  <Label htmlFor="reg-q">Regulatory Question</Label>
                  <Input
                    id="reg-q"
                    value={question}
                    onChange={(e) => setQuestion(e.target.value)}
                  />
                </div>
                <div className="grid gap-3 sm:grid-cols-2">
                  <div className="space-y-1">
                    <Label htmlFor="reg-sec">Industry Sector</Label>
                    <Input
                      id="reg-sec"
                      value={sector}
                      onChange={(e) => setSector(e.target.value)}
                    />
                  </div>
                  <div className="space-y-1">
                    <Label htmlFor="reg-local">UAE Mainland Trade</Label>
                    <Select
                      id="reg-local"
                      value={uaeLocalTrade ? "yes" : "no"}
                      onChange={(e) => setUaeLocalTrade(e.target.value === "yes")}
                    >
                      <option value="no">International / Free Zone</option>
                      <option value="yes">Direct Mainland Trade</option>
                    </Select>
                  </div>
                </div>
                <Button type="submit" disabled={isResearching} className="w-full">
                  {isResearching ? "Auditing Official Portals..." : "Execute Research Query"}
                </Button>
              </form>

              {findings ? (
                <div className="space-y-3 rounded-lg border border-border bg-muted/20 p-3 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold">Compliance Auditor Verdict</span>
                    <Badge>{findings.auditor_verdict?.verdict ?? "VERIFIED"}</Badge>
                  </div>
                  <ul className="list-disc space-y-1 pl-4 text-muted-foreground">
                    {findings.authoritative_recommendations.map((rec, idx) => (
                      <li key={idx}>{rec}</li>
                    ))}
                  </ul>
                  <div className="space-y-1">
                    <div className="font-semibold">Verified Citations:</div>
                    {findings.verified_citations.map((cit, i) => {
                      const link = cit.url || cit.source_url;
                      return (
                        <div
                          key={i}
                          className="flex items-center justify-between border-t border-border pt-1"
                        >
                          <span>{cit.title || cit.authority || cit.source_name}</span>
                          {link ? (
                            <a
                              href={link}
                              target="_blank"
                              rel="noreferrer"
                              className="inline-flex items-center gap-1 text-primary hover:underline"
                            >
                              Source <ExternalLink className="h-3 w-3" />
                            </a>
                          ) : null}
                        </div>
                      );
                    })}
                  </div>
                </div>
              ) : null}
            </CardContent>
          </Card>

          {/* Knowledge Base Semantic Search */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-base">
                <BookOpen className="h-4 w-4 text-primary" />
                Knowledge Base (pgvector) Search
              </CardTitle>
              <CardDescription>
                Search versioned federal tax, UBO, DET, and Free Zone regulatory excerpts.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <form onSubmit={handleKbSearch} className="flex gap-2">
                <Input
                  value={kbQuery}
                  onChange={(e) => setKbQuery(e.target.value)}
                  placeholder="Search UAE laws & circulars..."
                />
                <Button
                  type="submit"
                  variant="outline"
                  disabled={isSearchingKb}
                  className="gap-1.5"
                >
                  <Search className="h-4 w-4" />
                  {isSearchingKb ? "..." : "Search"}
                </Button>
              </form>

              <div className="space-y-2.5 text-xs">
                {kbHits.length === 0 ? (
                  <p className="text-muted-foreground">
                    Submit a query to retrieve indexed regulatory document chunks with publication
                    dates.
                  </p>
                ) : (
                  kbHits.map((hit) => (
                    <div
                      key={hit.chunk_id}
                      className="rounded-md border border-border p-3 space-y-1"
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-semibold">{hit.document_title}</span>
                        <Badge variant="outline">
                          {hit.source_authority} · v{hit.version}
                        </Badge>
                      </div>
                      <p className="text-muted-foreground">{hit.content}</p>
                    </div>
                  ))
                )}
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Regulatory Alerts */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <AlertTriangle className="h-4 w-4 text-primary" />
              Regulatory Change Alerts (Workspace Scoped)
            </CardTitle>
            <CardDescription>
              Significant regulatory updates never silently overwrite already approved registration
              payloads.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3 text-xs">
            {(alertsQuery.data ?? []).length === 0 ? (
              <p className="text-muted-foreground">No pending regulatory alerts for your tenant.</p>
            ) : (
              (alertsQuery.data ?? []).map((alert) => (
                <div
                  key={alert.id}
                  className="flex flex-col gap-3 rounded-lg border border-border p-4 sm:flex-row sm:items-center sm:justify-between"
                >
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-semibold">{alert.authority}</span>
                      <Badge variant="outline">{alert.significance}</Badge>
                      <Badge variant="secondary">{alert.review_status}</Badge>
                    </div>
                    <p className="text-muted-foreground">{alert.change_summary}</p>
                    {alert.source_url ? (
                      <a
                        href={alert.source_url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 text-primary hover:underline"
                      >
                        Official Circular <ExternalLink className="h-3 w-3" />
                      </a>
                    ) : null}
                  </div>
                  <div className="flex shrink-0 gap-2">
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() => handleReviewAlert(alert.id, "reviewed")}
                    >
                      Mark Reviewed
                    </Button>
                    <Button
                      size="sm"
                      onClick={() => handleReviewAlert(alert.id, "applied_after_review")}
                    >
                      Apply After Review
                    </Button>
                  </div>
                </div>
              ))
            )}
          </CardContent>
        </Card>

        {/* Trusted Official Directory */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <ShieldCheck className="h-4 w-4 text-primary" />
              Trusted UAE Regulatory Source Registry
            </CardTitle>
          </CardHeader>
          <CardContent className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 text-xs">
            {(sourcesQuery.data ?? []).map((src) => (
              <div key={src.source_key} className="rounded-md border border-border p-3 space-y-1">
                <div className="flex items-center justify-between font-semibold">
                  <span>{src.authority}</span>
                  <Badge variant="outline">{src.jurisdiction}</Badge>
                </div>
                <p className="text-muted-foreground">{src.scope_note}</p>
                <a
                  href={src.base_url}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 text-primary hover:underline"
                >
                  {src.domain} <ExternalLink className="h-3 w-3" />
                </a>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>
    </DashboardShell>
  );
}
