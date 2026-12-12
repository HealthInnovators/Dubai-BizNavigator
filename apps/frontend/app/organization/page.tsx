"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { Building2, Share2, ShieldAlert, Trash2, UserPlus, Users } from "lucide-react";
import { FoundationShell } from "@/components/layout/FoundationShell";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { useAuth } from "@/hooks/useAuth";
import {
  assignMemberRole,
  createWorkspace,
  fetchAuditLogs,
  fetchCurrentOrganization,
  inviteOrganizationMember,
  listOrganizationInvitations,
  listOrganizationMembers,
  listWorkspaces,
  listWorkspaceShares,
  removeOrganizationMember,
  revokeOrganizationInvitation,
  revokeWorkspaceShare,
  shareWorkspace,
  updateCurrentOrganization,
} from "@/services/authClient";
import {
  RBAC_ROLES,
  type AuditLogInfo,
  type InvitationInfo,
  type OrganizationInfo,
  type OrganizationMemberInfo,
  type WorkspaceInfo,
  type WorkspaceShareInfo,
} from "@/types/auth";

export default function OrganizationPage() {
  const { principal, isLoading } = useAuth();

  const [org, setOrg] = useState<OrganizationInfo | null>(null);
  const [orgName, setOrgName] = useState("");
  const [dataRegion, setDataRegion] = useState("me-central-1");

  const [members, setMembers] = useState<OrganizationMemberInfo[]>([]);
  const [invitations, setInvitations] = useState<InvitationInfo[]>([]);
  const [workspaces, setWorkspaces] = useState<WorkspaceInfo[]>([]);
  const [selectedWsId, setSelectedWsId] = useState<string>("");
  const [shares, setShares] = useState<WorkspaceShareInfo[]>([]);
  const [auditLogs, setAuditLogs] = useState<AuditLogInfo[]>([]);

  const [inviteEmail, setInviteEmail] = useState("");
  const [inviteRole, setInviteRole] = useState("founder");
  const [newWsName, setNewWsName] = useState("");
  const [shareUserId, setShareUserId] = useState("");
  const [shareLevel, setShareLevel] = useState<"view" | "review" | "edit">("view");

  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const canManageOrg = principal?.permissions.includes("organization:update") ?? false;
  const canInvite = principal?.permissions.includes("member:invite") ?? false;
  const canAssignRoles = principal?.permissions.includes("member:assign_role") ?? false;
  const canCreateWs = principal?.permissions.includes("workspace:create") ?? false;
  const canShareWs = principal?.permissions.includes("workspace:share") ?? false;
  const canReadAudit = principal?.permissions.includes("audit:read") ?? false;

  const loadWorkspaceShares = useCallback(async (wsId: string) => {
    if (!wsId) {
      setShares([]);
      return;
    }
    try {
      const list = await listWorkspaceShares(wsId);
      setShares(list);
    } catch {
      setShares([]);
    }
  }, []);

  const refreshData = useCallback(async () => {
    if (!principal) return;
    try {
      const [orgData, memberList, wsList] = await Promise.all([
        fetchCurrentOrganization(),
        listOrganizationMembers(),
        listWorkspaces(),
      ]);
      setOrg(orgData);
      setOrgName(orgData.name);
      setDataRegion(orgData.data_region);
      setMembers(memberList);
      setWorkspaces(wsList);

      const firstMember = memberList.find((m) => m.user_id !== principal.user_id);
      if (firstMember) {
        setShareUserId((prev) => prev || firstMember.user_id);
      }
      const firstWs = wsList[0];
      if (firstWs) {
        const activeId = selectedWsId || firstWs.id;
        setSelectedWsId(activeId);
        void loadWorkspaceShares(activeId);
      }

      if (canInvite) {
        setInvitations(await listOrganizationInvitations());
      } else {
        setInvitations([]);
      }
      if (canReadAudit) {
        setAuditLogs(await fetchAuditLogs(20));
      } else {
        setAuditLogs([]);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load organization workspace");
    }
  }, [principal, canInvite, canReadAudit, selectedWsId, loadWorkspaceShares]);

  useEffect(() => {
    void refreshData();
  }, [refreshData]);

  async function handleSaveOrg(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setMessage(null);
    try {
      const updated = await updateCurrentOrganization({
        name: orgName,
        data_region: dataRegion,
      });
      setOrg(updated);
      setMessage("Organization settings updated.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update organization");
    }
  }

  async function handleInvite(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setMessage(null);
    try {
      const inv = await inviteOrganizationMember({ email: inviteEmail, role: inviteRole });
      setInviteEmail("");
      setMessage(
        inv.invite_debug_token
          ? `Invitation created. Dev token: ${inv.invite_debug_token}`
          : `Invitation sent to ${inv.email}.`
      );
      await refreshData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to send invitation");
    }
  }

  async function handleRoleChange(memberId: string, role: string) {
    setError(null);
    setMessage(null);
    try {
      await assignMemberRole(memberId, role);
      setMessage("Team member role updated.");
      await refreshData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Role update rejected");
    }
  }

  async function handleRemoveMember(memberId: string) {
    setError(null);
    try {
      await removeOrganizationMember(memberId);
      setMessage("Member removed and sessions revoked.");
      await refreshData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Cannot remove member");
    }
  }

  async function handleCreateWorkspace(e: FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      const ws = await createWorkspace({ name: newWsName });
      setNewWsName("");
      setSelectedWsId(ws.id);
      setMessage(`Workspace '${ws.name}' created.`);
      await refreshData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create workspace");
    }
  }

  async function handleShareWorkspace(e: FormEvent) {
    e.preventDefault();
    if (!selectedWsId || !shareUserId) return;
    setError(null);
    try {
      await shareWorkspace(selectedWsId, {
        shared_with_user_id: shareUserId,
        access_level: shareLevel,
      });
      setMessage("Workspace sharing grant updated.");
      await loadWorkspaceShares(selectedWsId);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to share workspace");
    }
  }

  return (
    <FoundationShell>
      {isLoading ? (
        <p className="text-sm text-muted-foreground">Loading organization security console...</p>
      ) : !principal ? (
        <Card>
          <CardHeader>
            <CardTitle>Sign in Required</CardTitle>
            <CardDescription>
              Sign in or accept a team invitation to manage organizations and team access.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Link href="/login">
              <Button>Go to Sign in</Button>
            </Link>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-6">
          {error && <Alert variant="destructive">{error}</Alert>}
          {message && <Alert variant="success">{message}</Alert>}

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Building2 className="h-5 w-5 text-primary" />
                Organization Settings
              </CardTitle>
              <CardDescription>
                Tenant Slug: <span className="font-mono">{org?.slug ?? "..."}</span> &bull; Your
                Role: <Badge variant="secondary">{principal.role}</Badge>
              </CardDescription>
            </CardHeader>
            <CardContent>
              <form
                onSubmit={(e) => void handleSaveOrg(e)}
                className="grid gap-4 md:grid-cols-3 items-end"
              >
                <div className="space-y-1.5">
                  <Label htmlFor="orgName">Organization Name</Label>
                  <Input
                    id="orgName"
                    disabled={!canManageOrg}
                    value={orgName}
                    onChange={(e) => setOrgName(e.target.value)}
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="dataRegion">Data Residency Region</Label>
                  <Select
                    id="dataRegion"
                    disabled={!canManageOrg}
                    value={dataRegion}
                    onChange={(e) => setDataRegion(e.target.value)}
                  >
                    <option value="me-central-1">AWS me-central-1 (UAE)</option>
                    <option value="eu-central-1">AWS eu-central-1 (EU GDPR)</option>
                  </Select>
                </div>
                <Button type="submit" disabled={!canManageOrg}>
                  {canManageOrg ? "Save Organization Settings" : "Read-Only View"}
                </Button>
              </form>
            </CardContent>
          </Card>

          <div className="grid gap-6 lg:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Users className="h-5 w-5 text-primary" />
                  Team Members &amp; RBAC Roles ({members.length})
                </CardTitle>
                <CardDescription>
                  Assign permissions across all 7 platform and organization governance roles.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                {members.map((member) => (
                  <div
                    key={member.member_id}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-border p-3 text-xs"
                  >
                    <div>
                      <p className="font-semibold">{member.full_name}</p>
                      <p className="text-muted-foreground">{member.email}</p>
                    </div>
                    <div className="flex items-center gap-2">
                      <Select
                        aria-label={`Role for ${member.email}`}
                        className="h-8 w-44 text-xs"
                        disabled={!canAssignRoles}
                        value={member.role}
                        onChange={(e) => void handleRoleChange(member.member_id, e.target.value)}
                      >
                        {RBAC_ROLES.map((r) => (
                          <option key={r.value} value={r.value}>
                            {r.label}
                          </option>
                        ))}
                      </Select>
                      {canAssignRoles && member.user_id !== principal.user_id && (
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => void handleRemoveMember(member.member_id)}
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </Button>
                      )}
                    </div>
                  </div>
                ))}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <UserPlus className="h-5 w-5 text-primary" />
                  Team Invitations
                </CardTitle>
                <CardDescription>
                  Invite founders, advisors, legal counsel, or auditors with scoped RBAC roles.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                {canInvite ? (
                  <form
                    onSubmit={(e) => void handleInvite(e)}
                    className="grid gap-3 sm:grid-cols-3"
                  >
                    <Input
                      type="email"
                      required
                      placeholder="teammate@venture.ae"
                      value={inviteEmail}
                      onChange={(e) => setInviteEmail(e.target.value)}
                    />
                    <Select value={inviteRole} onChange={(e) => setInviteRole(e.target.value)}>
                      {RBAC_ROLES.filter((r) => r.value !== "platform_admin").map((r) => (
                        <option key={r.value} value={r.value}>
                          {r.label}
                        </option>
                      ))}
                    </Select>
                    <Button type="submit">Invite Member</Button>
                  </form>
                ) : (
                  <p className="text-xs text-muted-foreground">
                    Only organization administrators may issue team invitations.
                  </p>
                )}

                <div className="space-y-2">
                  {invitations.map((inv) => (
                    <div
                      key={inv.id}
                      className="flex items-center justify-between rounded-md border border-border px-3 py-2 text-xs"
                    >
                      <div>
                        <span className="font-medium">{inv.email}</span> &bull;{" "}
                        <Badge variant="outline">{inv.role}</Badge>{" "}
                        <Badge variant="secondary">{inv.status}</Badge>
                      </div>
                      {canInvite && inv.status === "pending" && (
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() =>
                            void revokeOrganizationInvitation(inv.id).then(() => refreshData())
                          }
                        >
                          Revoke
                        </Button>
                      )}
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Share2 className="h-5 w-5 text-primary" />
                Workspaces &amp; Selective Sharing Controls
              </CardTitle>
              <CardDescription>
                Create tenant-isolated workspaces and grant view, review, or edit access to selected
                teammates.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              {canCreateWs && (
                <form
                  onSubmit={(e) => void handleCreateWorkspace(e)}
                  className="flex flex-wrap gap-3"
                >
                  <Input
                    className="max-w-sm"
                    required
                    value={newWsName}
                    onChange={(e) => setNewWsName(e.target.value)}
                    placeholder="New business workspace title..."
                  />
                  <Button type="submit">Create Workspace</Button>
                </form>
              )}

              <div className="grid gap-4 md:grid-cols-2">
                <div className="space-y-2">
                  <Label>Authorized Workspaces ({workspaces.length})</Label>
                  {workspaces.map((ws) => (
                    <button
                      type="button"
                      key={ws.id}
                      onClick={() => {
                        setSelectedWsId(ws.id);
                        void loadWorkspaceShares(ws.id);
                      }}
                      className={`w-full rounded-md border p-3 text-left text-xs transition-colors ${
                        selectedWsId === ws.id
                          ? "border-primary bg-primary/10"
                          : "border-border hover:bg-muted/40"
                      }`}
                    >
                      <div className="flex items-center justify-between font-semibold">
                        <span>{ws.name}</span>
                        <Badge variant="secondary">{ws.status}</Badge>
                      </div>
                      <p className="mt-1 font-mono text-[11px] text-muted-foreground">{ws.id}</p>
                    </button>
                  ))}
                </div>

                <div className="space-y-3">
                  <Label>Workspace Sharing Grants</Label>
                  {canShareWs && selectedWsId && members.length > 1 && (
                    <form
                      onSubmit={(e) => void handleShareWorkspace(e)}
                      className="grid gap-2 sm:grid-cols-3"
                    >
                      <Select value={shareUserId} onChange={(e) => setShareUserId(e.target.value)}>
                        {members
                          .filter((m) => m.user_id !== principal.user_id)
                          .map((m) => (
                            <option key={m.user_id} value={m.user_id}>
                              {m.full_name} ({m.role})
                            </option>
                          ))}
                      </Select>
                      <Select
                        value={shareLevel}
                        onChange={(e) =>
                          setShareLevel(e.target.value as "view" | "review" | "edit")
                        }
                      >
                        <option value="view">View</option>
                        <option value="review">Review</option>
                        <option value="edit">Edit</option>
                      </Select>
                      <Button type="submit" size="sm">
                        Grant Share
                      </Button>
                    </form>
                  )}

                  {shares.length === 0 ? (
                    <p className="text-xs text-muted-foreground">
                      No sharing grants configured on the selected workspace.
                    </p>
                  ) : (
                    shares.map((share) => (
                      <div
                        key={share.id}
                        className="flex items-center justify-between rounded-md border border-border px-3 py-2 text-xs"
                      >
                        <div>
                          <span className="font-semibold">{share.recipient_name}</span> &bull;{" "}
                          <Badge variant="outline">{share.access_level}</Badge>
                        </div>
                        {canShareWs && (
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() =>
                              void revokeWorkspaceShare(share.workspace_id, share.id).then(() =>
                                loadWorkspaceShares(share.workspace_id)
                              )
                            }
                          >
                            Revoke
                          </Button>
                        )}
                      </div>
                    ))
                  )}
                </div>
              </div>
            </CardContent>
          </Card>

          {canReadAudit && (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <ShieldAlert className="h-5 w-5 text-primary" />
                  Organization Audit Log ({auditLogs.length})
                </CardTitle>
                <CardDescription>
                  Immutable PII-redacted record of authentication, RBAC, and sharing events.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-1.5">
                {auditLogs.map((log) => (
                  <div
                    key={log.id}
                    className="flex flex-wrap items-center justify-between gap-2 rounded border border-border/70 px-3 py-1.5 text-xs font-mono"
                  >
                    <span>{log.action}</span>
                    <span className="text-muted-foreground">
                      {log.resource_type}:{log.resource_id.slice(0, 14)}
                    </span>
                  </div>
                ))}
              </CardContent>
            </Card>
          )}
        </div>
      )}
    </FoundationShell>
  );
}
