"use client";

import { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, FolderKanban, Share2, Trash2 } from "lucide-react";
import { DashboardShell } from "@/components/layout/DashboardShell";
import { WorkspaceSelectorBanner } from "@/components/workspace/WorkspaceSelectorBanner";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { useActiveWorkspace } from "@/hooks/useActiveWorkspace";
import {
  listWorkspaceArtifacts,
  listWorkspaceShares,
  revokeWorkspaceShare,
  shareWorkspace,
} from "@/services/authClient";
import { downloadBankingBusinessPlanPdf } from "@/services/bizClient";

export default function ArtifactsPage() {
  const queryClient = useQueryClient();
  const { workspaces, activeWorkspace, selectWorkspace, isLoading, error } = useActiveWorkspace();

  const [shareUserId, setShareUserId] = useState("");
  const [accessLevel, setAccessLevel] = useState<"view" | "review" | "edit">("review");
  const [msg, setMsg] = useState<string | null>(null);
  const [errMsg, setErrMsg] = useState<string | null>(null);

  const artifactsQuery = useQuery({
    queryKey: ["workspace-artifacts", activeWorkspace?.id],
    queryFn: () => listWorkspaceArtifacts(activeWorkspace!.id),
    enabled: Boolean(activeWorkspace?.id),
  });

  const sharesQuery = useQuery({
    queryKey: ["workspace-shares", activeWorkspace?.id],
    queryFn: () => listWorkspaceShares(activeWorkspace!.id),
    enabled: Boolean(activeWorkspace?.id),
  });

  async function handleShare(e: React.FormEvent) {
    e.preventDefault();
    if (!activeWorkspace || !shareUserId.trim()) return;
    setErrMsg(null);
    setMsg(null);
    try {
      await shareWorkspace(activeWorkspace.id, {
        shared_with_user_id: shareUserId.trim(),
        access_level: accessLevel,
      });
      setShareUserId("");
      setMsg("Workspace access shared cleanly.");
      queryClient.invalidateQueries({ queryKey: ["workspace-shares", activeWorkspace.id] });
    } catch (err) {
      setErrMsg(err instanceof Error ? err.message : "Failed to grant workspace share");
    }
  }

  async function handleRevoke(shareId: string) {
    if (!activeWorkspace) return;
    setErrMsg(null);
    try {
      await revokeWorkspaceShare(activeWorkspace.id, shareId);
      setMsg("Workspace share revoked.");
      queryClient.invalidateQueries({ queryKey: ["workspace-shares", activeWorkspace.id] });
    } catch (err) {
      setErrMsg(err instanceof Error ? err.message : "Failed to revoke share");
    }
  }

  return (
    <DashboardShell
      title="Documents & Artifacts"
      description="Inspect generated workspace deliverables, download PDF packages, and manage advisor access grants."
      actions={
        activeWorkspace ? (
          <Button
            type="button"
            variant="outline"
            size="sm"
            className="gap-1.5"
            onClick={() => downloadBankingBusinessPlanPdf(activeWorkspace.id)}
          >
            <Download className="h-4 w-4" />
            Export Business Plan PDF
          </Button>
        ) : null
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

        {errMsg ? <Alert variant="destructive">{errMsg}</Alert> : null}
        {msg ? <Alert variant="success">{msg}</Alert> : null}

        <div className="grid gap-6 lg:grid-cols-2">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-base">
                <FolderKanban className="h-4 w-4 text-primary" />
                Persisted Workspace Artifacts
              </CardTitle>
              <CardDescription>
                Structured reports, matrices, dossiers, and financial artifacts stored in this
                workspace.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3 text-xs">
              {(artifactsQuery.data ?? []).length === 0 ? (
                <p className="text-muted-foreground">
                  No artifacts persisted yet. Run Licensing, Registration, Banking, or AI Agent
                  Workspace flows first.
                </p>
              ) : (
                (artifactsQuery.data ?? []).map((art) => (
                  <div
                    key={art.id}
                    className="flex items-center justify-between rounded-md border border-border p-3"
                  >
                    <div>
                      <div className="font-semibold">{art.vfs_path}</div>
                      <div className="text-muted-foreground">
                        {art.artifact_type} · SHA {art.sha256_checksum.slice(0, 12)} ·{" "}
                        {new Date(art.created_at).toLocaleDateString()}
                      </div>
                    </div>
                    <Badge variant="outline">v{art.version}</Badge>
                  </div>
                ))
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-base">
                <Share2 className="h-4 w-4 text-primary" />
                Workspace Collaborators & Advisor Shares
              </CardTitle>
              <CardDescription>
                Grant or revoke scoped read, review, or edit access for organization members.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <form onSubmit={handleShare} className="flex flex-col gap-2 sm:flex-row">
                <Input
                  placeholder="Member User UUID"
                  value={shareUserId}
                  onChange={(e) => setShareUserId(e.target.value)}
                />
                <Select
                  className="sm:w-36"
                  value={accessLevel}
                  onChange={(e) => setAccessLevel(e.target.value as "view" | "review" | "edit")}
                >
                  <option value="view">View</option>
                  <option value="review">Review</option>
                  <option value="edit">Edit</option>
                </Select>
                <Button type="submit" disabled={!activeWorkspace}>
                  Grant
                </Button>
              </form>

              <div className="space-y-2 text-xs">
                {(sharesQuery.data ?? []).length === 0 ? (
                  <p className="text-muted-foreground">No active collaborator shares.</p>
                ) : (
                  (sharesQuery.data ?? []).map((sh) => (
                    <div
                      key={sh.id}
                      className="flex items-center justify-between rounded-md border border-border px-3 py-2"
                    >
                      <div>
                        <span className="font-mono">{sh.shared_with_user_id}</span>
                        <Badge variant="outline" className="ml-2">
                          {sh.access_level}
                        </Badge>
                      </div>
                      <Button
                        type="button"
                        variant="ghost"
                        size="sm"
                        onClick={() => handleRevoke(sh.id)}
                      >
                        <Trash2 className="h-3.5 w-3.5 text-red-400" />
                      </Button>
                    </div>
                  ))
                )}
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </DashboardShell>
  );
}
