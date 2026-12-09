"use client";

import { Suspense, useState, type FormEvent } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { MailCheck } from "lucide-react";
import { FoundationShell } from "@/components/layout/FoundationShell";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useAuth } from "@/hooks/useAuth";
import { resendVerificationEmail, verifyEmailToken } from "@/services/authClient";

function VerifyEmailForm() {
  const searchParams = useSearchParams();
  const { refreshPrincipal } = useAuth();

  const [token, setToken] = useState(searchParams.get("token") ?? "");
  const [resendEmail, setResendEmail] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function handleVerify(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setMessage(null);
    setBusy(true);
    try {
      const resp = await verifyEmailToken(token);
      await refreshPrincipal();
      setMessage(resp.message);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Email verification failed");
    } finally {
      setBusy(false);
    }
  }

  async function handleResend(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setMessage(null);
    setBusy(true);
    try {
      const resp = await resendVerificationEmail(resendEmail);
      setMessage(
        resp.debug_token ? `${resp.message} (Dev token: ${resp.debug_token})` : resp.message
      );
      if (resp.debug_token) setToken(resp.debug_token);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to resend verification email");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <MailCheck className="h-5 w-5 text-primary" />
          Verify Email Address
        </CardTitle>
        <CardDescription>
          Enter your single-use verification token to activate verified organization access.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-6">
        {error && <Alert variant="destructive">{error}</Alert>}
        {message && <Alert variant="success">{message}</Alert>}

        <form onSubmit={(e) => void handleVerify(e)} className="space-y-3">
          <div className="space-y-1.5">
            <Label htmlFor="token">Verification Token</Label>
            <Input
              id="token"
              required
              value={token}
              onChange={(e) => setToken(e.target.value)}
              placeholder="Paste token from verification email"
            />
          </div>
          <Button type="submit" className="w-full" disabled={busy}>
            Verify Email
          </Button>
        </form>

        <form
          onSubmit={(e) => void handleResend(e)}
          className="space-y-3 border-t border-border pt-4"
        >
          <div className="space-y-1.5">
            <Label htmlFor="resendEmail">Resend Verification Link</Label>
            <Input
              id="resendEmail"
              type="email"
              required
              value={resendEmail}
              onChange={(e) => setResendEmail(e.target.value)}
              placeholder="founder@venture.ae"
            />
          </div>
          <Button type="submit" variant="outline" className="w-full" disabled={busy}>
            Send New Token
          </Button>
        </form>

        <div className="flex justify-between text-xs text-muted-foreground">
          <Link href="/onboarding" className="text-primary hover:underline">
            Continue to Onboarding
          </Link>
          <Link href="/login" className="text-primary hover:underline">
            Back to Sign in
          </Link>
        </div>
      </CardContent>
    </Card>
  );
}

export default function VerifyEmailPage() {
  return (
    <FoundationShell>
      <div className="mx-auto max-w-md">
        <Suspense fallback={<div className="text-xs text-muted-foreground">Loading...</div>}>
          <VerifyEmailForm />
        </Suspense>
      </div>
    </FoundationShell>
  );
}
