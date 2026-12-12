"use client";

import type { ReactNode } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Building2, LogOut, ShieldAlert, UserCircle2 } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/hooks/useAuth";

interface FoundationShellProps {
  children: ReactNode;
}

export function FoundationShell({ children }: FoundationShellProps) {
  const { principal, logout, switchOrg } = useAuth();
  const pathname = usePathname();
  const router = useRouter();

  async function handleSignOut() {
    await logout();
    router.push("/login");
  }

  return (
    <div className="min-h-screen flex flex-col bg-background text-foreground">
      <header className="border-b border-border bg-card/80 backdrop-blur">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-6 py-4">
          <div className="flex items-center gap-6">
            <Link href="/" className="block">
              <h1 className="text-xl font-bold tracking-tight">
                <span className="text-primary">Dubai</span> BizNavigator
              </h1>
              <p className="text-xs text-muted-foreground">
                AI Business Setup &amp; Compliance Platform
              </p>
            </Link>

            <nav className="hidden md:flex items-center gap-4 text-xs font-medium">
              <Link
                href={principal ? "/dashboard" : "/"}
                className={
                  pathname === "/dashboard"
                    ? "text-primary"
                    : "text-muted-foreground hover:text-foreground"
                }
              >
                Dashboard
              </Link>
              {principal && (
                <>
                  <Link
                    href="/agent-workspace"
                    className={
                      pathname === "/agent-workspace"
                        ? "text-primary"
                        : "text-muted-foreground hover:text-foreground"
                    }
                  >
                    AI Workspace
                  </Link>
                  <Link
                    href="/onboarding"
                    className={
                      pathname === "/onboarding"
                        ? "text-primary"
                        : "text-muted-foreground hover:text-foreground"
                    }
                  >
                    Onboarding
                  </Link>
                  <Link
                    href="/organization"
                    className={
                      pathname === "/organization"
                        ? "text-primary"
                        : "text-muted-foreground hover:text-foreground"
                    }
                  >
                    Organization &amp; Team
                  </Link>
                  <Link
                    href="/profile"
                    className={
                      pathname === "/profile"
                        ? "text-primary"
                        : "text-muted-foreground hover:text-foreground"
                    }
                  >
                    Profile &amp; Sessions
                  </Link>
                </>
              )}
            </nav>
          </div>

          <div className="flex items-center gap-3">
            {principal ? (
              <>
                {principal.organizations.length > 1 ? (
                  <select
                    aria-label="Active Organization"
                    className="h-9 rounded-md border border-border bg-background px-2 text-xs text-foreground"
                    value={principal.tenant_id}
                    onChange={(e) => void switchOrg(e.target.value)}
                  >
                    {principal.organizations.map((org) => (
                      <option key={org.organization_id} value={org.organization_id}>
                        {org.organization_name} ({org.role})
                      </option>
                    ))}
                  </select>
                ) : (
                  <Badge variant="secondary" className="gap-1">
                    <Building2 className="h-3 w-3" />
                    {principal.organizations[0]?.organization_name ?? "Tenant"} &bull;{" "}
                    {principal.role}
                  </Badge>
                )}
                <Link
                  href="/profile"
                  className="hidden sm:inline-flex items-center gap-1.5 text-xs text-muted-foreground hover:text-foreground"
                >
                  <UserCircle2 className="h-4 w-4 text-primary" />
                  <span>{principal.full_name || principal.email}</span>
                </Link>
                <Button variant="outline" size="sm" onClick={() => void handleSignOut()}>
                  <LogOut className="mr-1.5 h-3.5 w-3.5" />
                  Sign out
                </Button>
              </>
            ) : (
              <div className="flex items-center gap-2">
                <Link href="/login">
                  <Button variant="outline" size="sm">
                    Sign in
                  </Button>
                </Link>
                <Link href="/register">
                  <Button size="sm">Create account</Button>
                </Link>
              </div>
            )}
          </div>
        </div>
      </header>

      <div className="border-b border-border bg-muted/40">
        <div className="mx-auto flex max-w-6xl items-center gap-2 px-6 py-2 text-xs text-muted-foreground">
          <ShieldAlert className="h-4 w-4 shrink-0 text-primary" />
          <span>
            Advisory Copilot Notice: Dubai BizNavigator is an intelligent business setup and
            compliance preparation copilot. It is not a licensed UAE law firm or FTA tax agent.
          </span>
        </div>
      </div>

      <main className="mx-auto w-full max-w-6xl flex-1 px-6 py-8">{children}</main>
    </div>
  );
}
