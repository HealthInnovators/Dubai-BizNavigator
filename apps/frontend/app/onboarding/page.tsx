"use client";

import { Suspense, useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Building2, FolderPlus, MailOpen } from "lucide-react";
import { FoundationShell } from "@/components/layout/FoundationShell";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { useAuth } from "@/hooks/useAuth";
import {
  acceptOrganizationInvitation,
  createOrganization,
  createWorkspace,
} from "@/services/authClient";

function OnboardingContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { principal, refreshPrincipal } = useAuth();

  const [orgName, setOrgName] = useState("");
  const [orgSlug, setOrgSlug] = useState("");
  const [dataRegion, setDataRegion] = useState("me-central-1");

  const [wsName, setWsName] = useState("");
  const [companyName, setCompanyName] = useState("");
  const [industrySector, setIndustrySector] = useState("B2B SaaS");

  const [inviteToken, setInviteToken] = useState(searchParams.get("invite") ?? "");
  const [inviteFullName, setInviteFullName] = useState("");
  const [invitePassword, setInvitePassword] = useState("");

  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function handleCreateOrganization(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    setBusy(true);
    try {
      await createOrganization({
        name: orgName,
        slug: orgSlug.toLowerCase(),
        data_region: dataRegion,
      });
      await refreshPrincipal();
      setSuccess("Organization provisioned and activated.");
      router.push("/organization");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create organization");
    } finally {
      setBusy(false);
    }
  }

  async function handleCreateWorkspace(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    setBusy(true);
    try {
      await createWorkspace({
        name: wsName,
        ...(companyName.trim() ? { company_name: companyName.trim() } : {}),
        ...(industrySector.trim() ? { industry_sector: industrySector.trim() } : {}),
      });
      setSuccess("Startup setup workspace created.");
      router.push("/organization");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create workspace");
    } finally {
      setBusy(false);
    }
  }

  async function handleAcceptInvitation(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    setBusy(true);
    try {
      await acceptOrganizationInvitation({
        token: inviteToken,
        full_name: inviteFullName,
        password: invitePassword,
      });
      await refreshPrincipal();
      setSuccess("Invitation accepted. Signed into team organization.");
      router.push("/organization");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to accept invitation");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      {error && <Alert variant="destructive">{error}</Alert>}
      {success && <Alert variant="success">{success}</Alert>}

      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Building2 className="h-5 w-5 text-primary" />
              Create New Organization
            </CardTitle>
            <CardDescription>
              Establish a multi-tenant UAE expansion organization and switch into it immediately.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {!principal ? (
              <p className="text-xs text-muted-foreground">
                Please{" "}
                <Link href="/login" className="text-primary underline">
                  sign in
                </Link>{" "}
                or{" "}
                <Link href="/register" className="text-primary underline">
                  register
                </Link>{" "}
                before creating a new organization.
              </p>
            ) : (
              <form onSubmit={(e) => void handleCreateOrganization(e)} className="space-y-4">
                <div className="space-y-1.5">
                  <Label htmlFor="orgName">Organization Name</Label>
                  <Input
                    id="orgName"
                    required
                    value={orgName}
                    onChange={(e) => setOrgName(e.target.value)}
                    placeholder="Emirates FinTech Ventures"
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="orgSlug">Organization Slug</Label>
                  <Input
                    id="orgSlug"
                    required
                    pattern="^[a-z0-9-]+$"
                    value={orgSlug}
                    onChange={(e) => setOrgSlug(e.target.value)}
                    placeholder="emirates-fintech"
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="dataRegion">Primary Data Residency Region</Label>
                  <Select
                    id="dataRegion"
                    value={dataRegion}
                    onChange={(e) => setDataRegion(e.target.value)}
                  >
                    <option value="me-central-1">AWS me-central-1 (UAE)</option>
                    <option value="eu-central-1">AWS eu-central-1 (EU GDPR)</option>
                  </Select>
                </div>
                <Button type="submit" className="w-full" disabled={busy}>
                  Provision Organization
                </Button>
              </form>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <FolderPlus className="h-5 w-5 text-primary" />
              Initialize Business Workspace
            </CardTitle>
            <CardDescription>
              Create a dedicated Dubai Mainland or Free Zone incorporation workspace inside your
              active organization.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {!principal ? (
              <p className="text-xs text-muted-foreground">Sign in to initialize workspaces.</p>
            ) : (
              <form onSubmit={(e) => void handleCreateWorkspace(e)} className="space-y-4">
                <div className="space-y-1.5">
                  <Label htmlFor="wsName">Workspace Title</Label>
                  <Input
                    id="wsName"
                    required
                    value={wsName}
                    onChange={(e) => setWsName(e.target.value)}
                    placeholder="Dubai Free Zone Expansion 2026"
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="companyName">Proposed Entity Name</Label>
                  <Input
                    id="companyName"
                    value={companyName}
                    onChange={(e) => setCompanyName(e.target.value)}
                    placeholder="Desert Cloud AI FZ-LLC"
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="industrySector">Industry Sector</Label>
                  <Input
                    id="industrySector"
                    value={industrySector}
                    onChange={(e) => setIndustrySector(e.target.value)}
                  />
                </div>
                <Button type="submit" className="w-full" disabled={busy}>
                  Create Business Workspace
                </Button>
              </form>
            )}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <MailOpen className="h-5 w-5 text-primary" />
            Accept Team Invitation Token
          </CardTitle>
          <CardDescription>
            Joining an existing Dubai BizNavigator organization? Redeem your invite token below.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form
            onSubmit={(e) => void handleAcceptInvitation(e)}
            className="grid gap-4 md:grid-cols-4 items-end"
          >
            <div className="space-y-1.5">
              <Label htmlFor="inviteToken">Invitation Token</Label>
              <Input
                id="inviteToken"
                required
                value={inviteToken}
                onChange={(e) => setInviteToken(e.target.value)}
                placeholder="Paste invitation token"
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="inviteFullName">Full Name</Label>
              <Input
                id="inviteFullName"
                required
                value={inviteFullName}
                onChange={(e) => setInviteFullName(e.target.value)}
                placeholder="Tariq Al Hashemi"
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="invitePassword">Account Password</Label>
              <Input
                id="invitePassword"
                type="password"
                required
                minLength={10}
                value={invitePassword}
                onChange={(e) => setInvitePassword(e.target.value)}
                placeholder="Min 10 chars"
              />
            </div>
            <Button type="submit" disabled={busy}>
              Accept &amp; Join Team
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}

export default function OnboardingPage() {
  return (
    <FoundationShell>
      <Suspense fallback={<div className="text-xs text-muted-foreground">Loading...</div>}>
        <OnboardingContent />
      </Suspense>
    </FoundationShell>
  );
}
