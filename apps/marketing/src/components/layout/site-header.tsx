"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { ArrowRight, Compass, Menu, X } from "lucide-react";
import { buttonVariants } from "@/components/ui/button";
import { getAppLoginUrl } from "@/lib/config";
import { cn } from "@/lib/utils";

const PRIMARY_NAV_LINKS = [
  { href: "/platform", label: "Platform" },
  { href: "/how-it-works", label: "How It Works" },
  { href: "/ai-agents", label: "AI Agents" },
  { href: "/resources", label: "Resources" },
  { href: "/about", label: "About" },
];

const MOBILE_SECONDARY_LINKS = [
  { href: "/business-setup", label: "Business Setup in Dubai" },
  { href: "/security", label: "Security & Governance" },
  { href: "/contact", label: "Contact" },
];

export function SiteHeader() {
  const pathname = usePathname();
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => {
    if (!mobileOpen) return;
    const handleEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setMobileOpen(false);
      }
    };
    window.addEventListener("keydown", handleEscape);
    return () => window.removeEventListener("keydown", handleEscape);
  }, [mobileOpen]);

  return (
    <header className="sticky top-0 z-40 border-b border-border bg-background/95 backdrop-blur-md">
      <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-5 py-3.5 sm:px-6 lg:px-8">
        <Link
          href="/"
          className="group flex items-center gap-3 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring rounded-lg"
        >
          <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-navy-700 bg-navy-900 text-gold-500 shadow-xs">
            <Compass className="h-5 w-5" aria-hidden="true" />
          </div>
          <div className="flex flex-col">
            <span className="text-base font-bold tracking-tight text-foreground leading-tight">
              Dubai <span className="text-gold-700">BizNavigator</span>
            </span>
            <span className="text-[11px] font-medium text-muted-foreground leading-none mt-0.5">
              Business Establishment Platform
            </span>
          </div>
        </Link>

        <nav aria-label="Primary navigation" className="hidden items-center gap-6 lg:flex">
          {PRIMARY_NAV_LINKS.map((item) => {
            const active =
              pathname === item.href ||
              (item.href === "/resources" && pathname.startsWith("/resources/"));
            return (
              <Link
                key={item.href}
                href={item.href}
                aria-current={active ? "page" : undefined}
                className={cn(
                  "text-sm font-medium transition-colors",
                  active
                    ? "text-foreground underline decoration-gold-500 decoration-2 underline-offset-8"
                    : "text-muted-foreground hover:text-foreground"
                )}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="hidden items-center gap-3 lg:flex">
          <a
            href={getAppLoginUrl()}
            className={cn(
              buttonVariants({ variant: "ghost", size: "sm" }),
              "text-muted-foreground"
            )}
          >
            Sign In
          </a>
          <Link href="/start" className={buttonVariants({ variant: "default", size: "sm" })}>
            Start Your Business Journey
            <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
          </Link>
        </div>

        <button
          type="button"
          aria-label={mobileOpen ? "Close navigation menu" : "Open navigation menu"}
          aria-expanded={mobileOpen}
          onClick={() => setMobileOpen((prev) => !prev)}
          className="inline-flex h-10 w-10 items-center justify-center rounded-lg border border-border bg-card text-foreground hover:bg-secondary lg:hidden"
        >
          {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {mobileOpen && (
        <div className="border-t border-border bg-card px-5 py-5 lg:hidden">
          <nav aria-label="Mobile navigation" className="flex flex-col gap-2">
            {PRIMARY_NAV_LINKS.map((item) => {
              const active =
                pathname === item.href ||
                (item.href === "/resources" && pathname.startsWith("/resources/"));
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  aria-current={active ? "page" : undefined}
                  onClick={() => setMobileOpen(false)}
                  className={cn(
                    "rounded-lg px-3 py-2 text-sm font-medium",
                    active
                      ? "bg-secondary text-foreground"
                      : "text-muted-foreground hover:bg-secondary/70 hover:text-foreground"
                  )}
                >
                  {item.label}
                </Link>
              );
            })}

            <div className="my-1 border-t border-border pt-2 flex flex-col gap-1">
              {MOBILE_SECONDARY_LINKS.map((item) => (
                <Link
                  key={item.href}
                  href={item.href}
                  aria-current={pathname === item.href ? "page" : undefined}
                  onClick={() => setMobileOpen(false)}
                  className="rounded-lg px-3 py-1.5 text-xs font-medium text-muted-foreground hover:bg-secondary/70 hover:text-foreground"
                >
                  {item.label}
                </Link>
              ))}
            </div>

            <div className="mt-2 flex flex-col gap-2.5 border-t border-border pt-4">
              <a
                href={getAppLoginUrl()}
                onClick={() => setMobileOpen(false)}
                className={cn(buttonVariants({ variant: "outline", size: "default" }), "w-full")}
              >
                Sign In
              </a>
              <Link
                href="/start"
                onClick={() => setMobileOpen(false)}
                className={cn(buttonVariants({ variant: "default", size: "default" }), "w-full")}
              >
                Start Your Business Journey
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
            </div>
          </nav>
        </div>
      )}
    </header>
  );
}
