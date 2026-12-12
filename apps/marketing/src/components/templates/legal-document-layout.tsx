import type { ReactNode } from "react";
import Link from "next/link";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";

interface LegalDocumentLayoutProps {
  badgeLabel: string;
  title: string;
  lastUpdated: string;
  currentPath: "/privacy" | "/terms" | "/disclaimer" | "/cookies";
  counselNotice?: string;
  children: ReactNode;
}

const LEGAL_NAV = [
  { href: "/privacy" as const, label: "Privacy Policy" },
  { href: "/terms" as const, label: "Terms of Service" },
  { href: "/disclaimer" as const, label: "Regulatory Disclaimer" },
  { href: "/cookies" as const, label: "Cookie Policy" },
];

export function LegalDocumentLayout({
  badgeLabel,
  title,
  lastUpdated,
  currentPath,
  counselNotice,
  children,
}: LegalDocumentLayoutProps) {
  return (
    <div className="mx-auto max-w-5xl px-5 py-14 sm:px-6 sm:py-16 lg:px-8">
      <div className="grid gap-10 lg:grid-cols-12">
        <aside className="lg:col-span-3">
          <div className="sticky top-24 space-y-2 rounded-2xl border border-border bg-card p-4">
            <p className="px-2 text-xs font-semibold uppercase tracking-wider text-muted-foreground">
              Legal Documents
            </p>
            <nav aria-label="Legal documents navigation" className="flex flex-col gap-1">
              {LEGAL_NAV.map((item) => {
                const active = item.href === currentPath;
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    className={cn(
                      "rounded-lg px-3 py-2 text-xs font-medium transition-colors",
                      active
                        ? "bg-primary text-primary-foreground"
                        : "text-muted-foreground hover:bg-secondary hover:text-foreground"
                    )}
                  >
                    {item.label}
                  </Link>
                );
              })}
            </nav>
          </div>
        </aside>

        <article className="space-y-8 lg:col-span-9">
          <div className="space-y-3 border-b border-border pb-6">
            <div className="flex flex-wrap items-center gap-2.5">
              <Badge variant="accent">{badgeLabel}</Badge>
              <Badge variant="outline">Draft — Pending Legal Counsel Review</Badge>
            </div>
            <h1 className="text-3xl font-extrabold tracking-tight text-foreground sm:text-4xl">
              {title}
            </h1>
            <p className="text-sm text-muted-foreground">{lastUpdated}</p>
          </div>

          {counselNotice && (
            <Alert variant="warning" className="text-xs leading-relaxed">
              <strong className="font-semibold">
                Draft Document &amp; Legal Counsel Review Notice:
              </strong>{" "}
              {counselNotice} Nothing on this page constitutes legally approved advice.
            </Alert>
          )}

          <div className="space-y-7 text-sm leading-relaxed text-slate-700">{children}</div>
        </article>
      </div>
    </div>
  );
}
