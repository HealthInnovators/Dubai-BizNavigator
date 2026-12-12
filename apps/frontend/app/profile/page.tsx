"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { Shield, Trash2, User } from "lucide-react";
import { FoundationShell } from "@/components/layout/FoundationShell";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useAuth } from "@/hooks/useAuth";
import {
  listUserSessions,
  revokeAllUserSessions,
  revokeUserSession,
  updateCurrentProfile,
} from "@/services/authClient";
import type { UserSessionInfo } from "@/types/auth";

export default function ProfilePage() {
  const { principal, isLoading, refreshPrincipal } = useAuth();
  const [fullName, setFullName] = useState("");
  const [sessions, setSessions] = useState<UserSessionInfo[]>([]);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const loadSessions = useCallback(async () => {
    try {
      const list = await listUserSessions();
      setSessions(list);
    } catch {
      setSessions([]);
    }
  }, []);

  useEffect(() => {
    if (principal) {
      setFullName(principal.full_name);
      void loadSessions();
    }
  }, [principal, loadSessions]);

  async function handleSaveProfile(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setMessage(null);
    setBusy(true);
    try {
      await updateCurrentProfile(fullName);
      await refreshPrincipal();
      setMessage("Profile updated successfully.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update profile");
    } finally {
      setBusy(false);
    }
  }

  async function handleRevokeSession(sessionId: string) {
    setError(null);
    try {
      await revokeUserSession(sessionId);
      await refreshPrincipal();
      await loadSessions();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to revoke session");
    }
  }

  async function handleRevokeAll() {
    setError(null);
    try {
      const resp = await revokeAllUserSessions();
      await refreshPrincipal();
      setMessage(resp.message);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to revoke sessions");
    }
  }

  return (
    <FoundationShell>
      {isLoading ? (
        <p className="text-sm text-muted-foreground">Loading user security profile...</p>
      ) : !principal ? (
        <Card>
          <CardHeader>
            <CardTitle>Authentication Required</CardTitle>
            <CardDescription>
              Sign in to inspect your profile, granted RBAC permissions, and active sessions.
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

          <div className="grid gap-6 md:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <User className="h-5 w-5 text-primary" />
                  Identity &amp; Profile
                </CardTitle>
                <CardDescription>
                  Manage display details and inspect verification status in your active tenant.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <form onSubmit={(e) => void handleSaveProfile(e)} className="space-y-4">
                  <div className="space-y-1.5">
                    <Label htmlFor="email">Email Address</Label>
                    <Input id="email" value={principal.email} disabled />
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="fullName">Full Name</Label>
                    <Input
                      id="fullName"
                      required
                      value={fullName}
                      onChange={(e) => setFullName(e.target.value)}
                    />
                  </div>
                  <div className="flex flex-wrap items-center gap-2 text-xs">
                    <Badge variant={principal.email_verified ? "default" : "secondary"}>
                      {principal.email_verified ? "Email Verified" : "Email Unverified"}
                    </Badge>
                    <Badge variant="outline">Role: {principal.role}</Badge>
                    {!principal.email_verified && (
                      <Link href="/verify-email" className="text-primary underline">
                        Verify now
                      </Link>
                    )}
                  </div>
                  <Button type="submit" disabled={busy}>
                    Save Profile
                  </Button>
                </form>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Shield className="h-5 w-5 text-primary" />
                  Granted RBAC Permissions
                </CardTitle>
                <CardDescription>
                  Effective permissions resolved from your active organization role.
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="flex flex-wrap gap-2">
                  {principal.permissions.map((perm) => (
                    <Badge key={perm} variant="secondary" className="font-mono text-[11px]">
                      {perm}
                    </Badge>
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between">
              <div>
                <CardTitle>Active &amp; Recent Sessions</CardTitle>
                <CardDescription>
                  Revoke individual device sessions or terminate all sessions immediately.
                </CardDescription>
              </div>
              <Button variant="outline" size="sm" onClick={() => void handleRevokeAll()}>
                Revoke All Sessions
              </Button>
            </CardHeader>
            <CardContent className="space-y-2">
              {sessions.length === 0 ? (
                <p className="text-xs text-muted-foreground">No session history recorded.</p>
              ) : (
                sessions.map((sess) => (
                  <div
                    key={sess.id}
                    className="flex flex-wrap items-center justify-between gap-3 rounded-md border border-border px-3 py-2 text-xs"
                  >
                    <div className="space-y-0.5">
                      <div className="flex items-center gap-2">
                        <span className="font-mono">{sess.jti.slice(0, 12)}...</span>
                        {sess.is_current && <Badge>Current Session</Badge>}
                        {sess.revoked_at ? (
                          <Badge variant="outline">Revoked</Badge>
                        ) : (
                          <Badge variant="secondary">Active</Badge>
                        )}
                      </div>
                      <p className="text-muted-foreground">
                        {sess.user_agent ?? "API Client"} &bull; IP: {sess.ip_address ?? "N/A"}
                      </p>
                    </div>
                    {!sess.revoked_at && (
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => void handleRevokeSession(sess.id)}
                      >
                        <Trash2 className="mr-1 h-3.5 w-3.5" />
                        Revoke
                      </Button>
                    )}
                  </div>
                ))
              )}
            </CardContent>
          </Card>
        </div>
      )}
    </FoundationShell>
  );
}
