"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { KeyRound } from "lucide-react";
import { FoundationShell } from "@/components/layout/FoundationShell";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useAuth } from "@/hooks/useAuth";
import { listOidcProviders, loginWithPassword } from "@/services/authClient";
import type { OIDCProviderInfo } from "@/types/auth";

export default function LoginPage() {
  const { refreshPrincipal } = useAuth();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [organizationId, setOrganizationId] = useState("");
  const [providers, setProviders] = useState<OIDCProviderInfo[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    setOrganizationId(new URLSearchParams(window.location.search).get("organization_id") ?? "");
    void listOidcProviders()
      .then(setProviders)
      .catch(() => setProviders([]));
  }, []);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await loginWithPassword({
        email,
        password,
        ...(organizationId.trim() ? { organization_id: organizationId.trim() } : {}),
      });
      await refreshPrincipal();
      window.location.assign("/organization");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <FoundationShell>
      <div className="mx-auto max-w-md">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <KeyRound className="h-5 w-5 text-primary" />
              Sign in to Dubai BizNavigator
            </CardTitle>
            <CardDescription>
              Access your organization workspaces, RBAC team controls, and AI setup agents.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4">
              {error && <Alert variant="destructive">{error}</Alert>}

              <div className="space-y-1.5">
                <Label htmlFor="email">Email Address</Label>
                <Input
                  id="email"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="founder@venture.ae"
                />
              </div>

              <div className="space-y-1.5">
                <div className="flex items-center justify-between">
                  <Label htmlFor="password">Password</Label>
                  <Link href="/forgot-password" className="text-xs text-primary hover:underline">
                    Forgot password?
                  </Link>
                </div>
                <Input
                  id="password"
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                />
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="orgId">Organization ID (optional)</Label>
                <Input
                  id="orgId"
                  value={organizationId}
                  onChange={(e) => setOrganizationId(e.target.value)}
                  placeholder="Optional UUID for specific tenant"
                />
              </div>

              <Button type="submit" className="w-full" disabled={submitting}>
                {submitting ? "Signing in..." : "Sign in"}
              </Button>

              {providers.length > 0 && (
                <div className="space-y-2 border-t border-border pt-4">
                  <p className="text-center text-xs text-muted-foreground">Single Sign-On (OIDC)</p>
                  <div className="grid gap-2">
                    {providers.map((provider) => (
                      <Button
                        key={provider.name}
                        type="button"
                        variant="outline"
                        onClick={() => {
                          if (provider.authorization_endpoint) {
                            window.location.href = provider.authorization_endpoint;
                          }
                        }}
                      >
                        Continue with {provider.display_name}
                      </Button>
                    ))}
                  </div>
                </div>
              )}

              <div className="flex justify-between text-xs text-muted-foreground pt-2">
                <Link href="/register" className="text-primary hover:underline">
                  Create account
                </Link>
                <Link href="/onboarding" className="text-primary hover:underline">
                  Have an invitation token?
                </Link>
              </div>
            </form>
          </CardContent>
        </Card>
      </div>
    </FoundationShell>
  );
}
