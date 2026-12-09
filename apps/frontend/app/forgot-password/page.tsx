"use client";

import { useState, type FormEvent } from "react";
import Link from "next/link";
import { ShieldQuestion } from "lucide-react";
import { FoundationShell } from "@/components/layout/FoundationShell";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { requestPasswordReset } from "@/services/authClient";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [debugToken, setDebugToken] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setStatusMsg(null);
    setSubmitting(true);
    try {
      const resp = await requestPasswordReset(email);
      setStatusMsg(resp.message);
      setDebugToken(resp.debug_token ?? null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to request password reset");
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
              <ShieldQuestion className="h-5 w-5 text-primary" />
              Password Recovery
            </CardTitle>
            <CardDescription>
              Request a single-use recovery token to reset your password and revoke prior sessions.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {error && <Alert variant="destructive">{error}</Alert>}
            {statusMsg && <Alert variant="success">{statusMsg}</Alert>}

            {debugToken && (
              <Alert>
                Dev reset token: <span className="font-mono break-all">{debugToken}</span>{" "}
                <Link
                  href={`/reset-password?token=${encodeURIComponent(debugToken)}`}
                  className="ml-2 text-primary underline"
                >
                  Open reset form
                </Link>
              </Alert>
            )}

            <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4">
              <div className="space-y-1.5">
                <Label htmlFor="email">Registered Email</Label>
                <Input
                  id="email"
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="founder@venture.ae"
                />
              </div>
              <Button type="submit" className="w-full" disabled={submitting}>
                {submitting ? "Sending link..." : "Send Recovery Instructions"}
              </Button>
            </form>

            <div className="flex justify-between text-xs text-muted-foreground">
              <Link href="/reset-password" className="text-primary hover:underline">
                Already have a reset token?
              </Link>
              <Link href="/login" className="text-primary hover:underline">
                Back to Sign in
              </Link>
            </div>
          </CardContent>
        </Card>
      </div>
    </FoundationShell>
  );
}
