"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { UserPlus } from "lucide-react";
import { FoundationShell } from "@/components/layout/FoundationShell";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useAuth } from "@/hooks/useAuth";
import { registerAccount } from "@/services/authClient";

export default function RegisterPage() {
  const router = useRouter();
  const { refreshPrincipal } = useAuth();

  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [orgName, setOrgName] = useState("");
  const [orgSlug, setOrgSlug] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const resp = await registerAccount({
        full_name: fullName,
        email,
        password,
        ...(orgName.trim() ? { organization_name: orgName.trim() } : {}),
        ...(orgSlug.trim() ? { organization_slug: orgSlug.trim().toLowerCase() } : {}),
      });
      if (!resp.email_verified) {
        router.push(resp.verification_debug_token ? `/verify-email?token=${encodeURIComponent(resp.verification_debug_token)}` : "/verify-email");
        return;
      }
      await refreshPrincipal();
      if (resp.verification_debug_token) {
        router.push(`/verify-email?token=${encodeURIComponent(resp.verification_debug_token)}`);
      } else if (!orgName.trim()) {
        router.push("/onboarding");
      } else {
        router.push("/organization");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Registration failed");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <FoundationShell>
      <div className="mx-auto max-w-lg">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <UserPlus className="h-5 w-5 text-primary" />
              Create Your Account
            </CardTitle>
            <CardDescription>
              Start establishing your company in Dubai. Optionally name your organization now or
              configure it during onboarding.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4">
              {error && <Alert variant="destructive">{error}</Alert>}

              <div className="space-y-1.5">
                <Label htmlFor="fullName">Full Name</Label>
                <Input
                  id="fullName"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Layla Al Mansoori"
                />
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="email">Work Email</Label>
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
                <Label htmlFor="password">Password (min 10 characters)</Label>
                <Input
                  id="password"
                  type="password"
                  required
                  minLength={10}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Create a strong password"
                />
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div className="space-y-1.5">
                  <Label htmlFor="orgName">Organization Name (optional)</Label>
                  <Input
                    id="orgName"
                    value={orgName}
                    onChange={(e) => setOrgName(e.target.value)}
                    placeholder="Falcon Cloud Labs"
                  />
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="orgSlug">Organization Slug (optional)</Label>
                  <Input
                    id="orgSlug"
                    value={orgSlug}
                    onChange={(e) => setOrgSlug(e.target.value)}
                    placeholder="falcon-cloud-labs"
                  />
                </div>
              </div>

              <Button type="submit" className="w-full" disabled={submitting}>
                {submitting ? "Creating account..." : "Create account"}
              </Button>

              <p className="text-center text-xs text-muted-foreground">
                Already have an account?{" "}
                <Link href="/login" className="text-primary hover:underline">
                  Sign in
                </Link>
              </p>
            </form>
          </CardContent>
        </Card>
      </div>
    </FoundationShell>
  );
}
