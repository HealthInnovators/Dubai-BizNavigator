"use client";

import { useState, type ReactNode } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  Activity,
  Bot,
  Briefcase,
  Building2,
  ClipboardCheck,
  Compass,
  FileArchive,
  FileSpreadsheet,
  FolderPlus,
  Landmark,
  LayoutDashboard,
  LogOut,
  Menu,
  Scale,
  ShieldAlert,
  ShieldCheck,
  UserCircle2,
  X,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useAuth } from "@/hooks/useAuth";

const NAV_GROUPS = [
  {
    label: "Command Center",
    items: [
      { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
      { href: "/agent-workspace", label: "AI Agent Workspace", icon: Bot },
      { href: "/workspaces", label: "Business Workspaces", icon: Briefcase },
      { href: "/workspaces/new", label: "9-Step Onboarding Wizard", icon: FolderPlus },
    ],
  },
  {
    label: "Advisory Engines",
    items: [
      { href: "/licensing", label: "Licensing & Comparison", icon: Compass },
      { href: "/regulatory", label: "Regulatory Research", icon: Scale },
      { href: "/registration", label: "Registration Prep", icon: ClipboardCheck },
      { href: "/banking", label: "Banking & Business Plan", icon: Landmark },
      { href: "/compliance", label: "Tax & Compliance", icon: FileSpreadsheet },
    ],
  },
  {
    label: "Governance & Files",
    items: [
      { href: "/artifacts", label: "Documents & Artifacts", icon: FileArchive },
      { href: "/executions", label: "Execution History", icon: Activity },
      { href: "/organization", label: "Organization & Team", icon: Building2 },
      { href: "/profile", label: "User Profile & Sessions", icon: UserCircle2 },
    ],
  },
];

export function DashboardShell({
  title,
  description,
  actions,
  children,
}: {
  title?: string;
  description?: string;
  actions?: ReactNode;
  children: ReactNode;
}) {
  const { principal, isLoading, logout, switchOrg } = useAuth();
  const pathname = usePathname();
  const router = useRouter();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  async function handleSignOut() {
    await logout();
    router.push("/login");
  }

  return (
    <div className="min-h-screen flex bg-background text-foreground">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:flex lg:w-64 lg:flex-col border-r border-border bg-card/70">
        <div className="border-b border-border px-5 py-4">
          <Link href="/" className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg border border-primary/40 bg-primary/15 text-primary">
              <ShieldCheck className="h-4 w-4" />
            </div>
            <div>
              <p className="text-sm font-bold tracking-tight">
                <span className="text-primary">Dubai</span> BizNavigator
              </p>
              <p className="text-[11px] text-muted-foreground">Enterprise Cockpit</p>
            </div>
          </Link>
        </div>

        <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-5">
          {NAV_GROUPS.map((group) => (
            <div key={group.label} className="space-y-1">
              <p className="px-3 text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
                {group.label}
              </p>
              {group.items.map((item) => {
                const Icon = item.icon;
                const active =
                  pathname === item.href ||
                  (item.href !== "/dashboard" &&
                    item.href !== "/workspaces" &&
                    pathname.startsWith(item.href));
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    className={`flex items-center gap-2.5 rounded-md px-3 py-2 text-xs font-medium transition-colors ${
                      active
                        ? "bg-primary/15 text-primary border border-primary/30"
                        : "text-muted-foreground hover:bg-muted/60 hover:text-foreground"
                    }`}
                  >
                    <Icon className="h-4 w-4 shrink-0" />
                    <span>{item.label}</span>
                  </Link>
                );
              })}
            </div>
          ))}
        </nav>

        <div className="border-t border-border p-3 text-[11px] text-muted-foreground">
          <p className="font-medium text-foreground">Multi-Tenant RLS Active</p>
          <p className="mt-0.5">
            All workflows require explicit HITL sign-off prior to external action.
          </p>
        </div>
      </aside>

      {/* Mobile Drawer */}
      {sidebarOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-black/60"
            onClick={() => setSidebarOpen(false)}
            aria-hidden="true"
          />
          <aside className="relative z-10 flex w-72 flex-col border-r border-border bg-card">
            <div className="flex items-center justify-between border-b border-border px-5 py-4">
              <span className="text-sm font-bold">
                <span className="text-primary">Dubai</span> BizNavigator
              </span>
              <button
                type="button"
                aria-label="Close Sidebar"
                onClick={() => setSidebarOpen(false)}
                className="text-muted-foreground hover:text-foreground"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <nav className="flex-1 overflow-y-auto px-3 py-4 space-y-5">
              {NAV_GROUPS.map((group) => (
                <div key={group.label} className="space-y-1">
                  <p className="px-3 text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
                    {group.label}
                  </p>
                  {group.items.map((item) => {
                    const Icon = item.icon;
                    const active = pathname === item.href;
                    return (
                      <Link
                        key={item.href}
                        href={item.href}
                        onClick={() => setSidebarOpen(false)}
                        className={`flex items-center gap-2.5 rounded-md px-3 py-2 text-xs font-medium ${
                          active
                            ? "bg-primary/15 text-primary"
                            : "text-muted-foreground hover:bg-muted/60 hover:text-foreground"
                        }`}
                      >
                        <Icon className="h-4 w-4 shrink-0" />
                        <span>{item.label}</span>
                      </Link>
                    );
                  })}
                </div>
              ))}
            </nav>
          </aside>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex flex-1 flex-col min-w-0">
        <header className="sticky top-0 z-30 border-b border-border bg-card/85 backdrop-blur">
          <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
            <div className="flex items-center gap-3">
              <button
                type="button"
                aria-label="Open Navigation"
                className="lg:hidden rounded-md border border-border p-1.5 text-muted-foreground hover:text-foreground"
                onClick={() => setSidebarOpen(true)}
              >
                <Menu className="h-5 w-5" />
              </button>
              <Link
                href="/"
                className="text-xs font-medium text-muted-foreground hover:text-foreground lg:hidden"
              >
                Dubai BizNavigator
              </Link>
              <Badge
                variant="outline"
                className="hidden sm:inline-flex border-primary/30 text-primary"
              >
                UAE Corporate Formation &amp; Regulatory Engine
              </Badge>
            </div>

            <div className="flex items-center gap-3">
              {principal ? (
                <>
                  {principal.organizations.length > 1 ? (
                    <select
                      aria-label="Active Organization"
                      className="h-8 rounded-md border border-border bg-background px-2 text-xs text-foreground"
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
                    <Badge variant="secondary" className="gap-1.5 text-xs">
                      <Building2 className="h-3 w-3 text-primary" />
                      <span>{principal.organizations[0]?.organization_name ?? "Organization"}</span>
                      <span className="text-muted-foreground">&bull; {principal.role}</span>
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

          <div className="border-t border-border/70 bg-muted/30 px-4 py-1.5 sm:px-6">
            <div className="flex items-center gap-2 text-[11px] text-muted-foreground">
              <ShieldAlert className="h-3.5 w-3.5 shrink-0 text-primary" />
              <span>
                Advisory Copilot Notice: Recommendations cite verified official UAE portals;
                government portal filings and bank submissions require explicit human approval.
              </span>
            </div>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">
          {isLoading ? (
            <div className="space-y-4 py-8">
              <div className="h-8 w-64 animate-pulse rounded bg-muted" />
              <div className="grid gap-4 md:grid-cols-3">
                <div className="h-32 animate-pulse rounded-lg bg-card border border-border" />
                <div className="h-32 animate-pulse rounded-lg bg-card border border-border" />
                <div className="h-32 animate-pulse rounded-lg bg-card border border-border" />
              </div>
            </div>
          ) : !principal ? (
            <Card className="mx-auto max-w-lg mt-8">
              <CardHeader>
                <CardTitle>Authentication Required</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4 text-sm text-muted-foreground">
                <p>
                  Sign in with your organization credentials to access your encrypted Dubai setup
                  workspaces, licensing recommendations, and compliance calendar.
                </p>
                <div className="flex gap-3">
                  <Link href="/login">
                    <Button>Sign in</Button>
                  </Link>
                  <Link href="/register">
                    <Button variant="outline">Register Organization</Button>
                  </Link>
                </div>
              </CardContent>
            </Card>
          ) : (
            <div>
              {title ? (
                <div className="mb-6 flex flex-col gap-3 border-b border-border/70 pb-5 sm:flex-row sm:items-center sm:justify-between">
                  <div>
                    <h1 className="text-2xl font-bold tracking-tight">{title}</h1>
                    {description ? (
                      <p className="mt-1 text-sm text-muted-foreground">{description}</p>
                    ) : null}
                  </div>
                  {actions ? <div className="shrink-0">{actions}</div> : null}
                </div>
              ) : null}
              {children}
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
