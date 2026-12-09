import Link from "next/link";
import { Compass, Mail } from "lucide-react";
import { CORE_BRAND_MESSAGING } from "@/data/platform";
import { getAppLoginUrl, SITE_CONFIG } from "@/lib/config";

export function SiteFooter() {
  const year = new Date().getFullYear();

  return (
    <footer className="border-t border-surface-dark-border bg-surface-dark-deep text-surface-dark-foreground">
      <div className="mx-auto max-w-7xl px-5 py-14 sm:px-6 lg:px-8">
        <div className="grid gap-10 lg:grid-cols-12">
          <div className="space-y-4 lg:col-span-4">
            <Link href="/" className="inline-flex items-center gap-3">
              <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-navy-700 bg-navy-800 text-gold-500">
                <Compass className="h-5 w-5" aria-hidden="true" />
              </div>
              <div>
                <p className="text-base font-bold tracking-tight text-white">
                  Dubai <span className="text-gold-500">BizNavigator</span>
                </p>
                <p className="text-xs text-surface-dark-muted">
                  Business Establishment &amp; Execution Platform
                </p>
              </div>
            </Link>
            <p className="max-w-sm text-sm leading-relaxed text-surface-dark-muted">
              {CORE_BRAND_MESSAGING.oneLineDescription}
            </p>
            <a
              href={`mailto:${SITE_CONFIG.contactEmail}`}
              className="inline-flex items-center gap-2 py-1.5 text-sm font-medium text-gold-500 hover:text-white transition-colors"
            >
              <Mail className="h-4 w-4" aria-hidden="true" />
              {SITE_CONFIG.contactEmail}
            </a>
          </div>

          <div className="grid grid-cols-2 gap-8 sm:grid-cols-3 lg:col-span-8">
            <div className="space-y-2.5">
              <h2 className="text-xs font-semibold uppercase tracking-wider text-white">
                Platform &amp; Journey
              </h2>
              <ul className="space-y-1 text-sm text-surface-dark-muted">
                <li>
                  <Link
                    href="/platform"
                    className="inline-block py-1 hover:text-white transition-colors"
                  >
                    Platform Capabilities
                  </Link>
                </li>
                <li>
                  <Link
                    href="/how-it-works"
                    className="inline-block py-1 hover:text-white transition-colors"
                  >
                    How It Works
                  </Link>
                </li>
                <li>
                  <Link
                    href="/ai-agents"
                    className="inline-block py-1 hover:text-white transition-colors"
                  >
                    AI Agents
                  </Link>
                </li>
                <li>
                  <Link
                    href="/business-setup"
                    className="inline-block py-1 hover:text-white transition-colors"
                  >
                    Business Setup in Dubai
                  </Link>
                </li>
                <li>
                  <Link
                    href="/start"
                    className="inline-block py-1 hover:text-white transition-colors"
                  >
                    Start Your Business Journey
                  </Link>
                </li>
              </ul>
            </div>

            <div className="space-y-2.5">
              <h2 className="text-xs font-semibold uppercase tracking-wider text-white">
                Company &amp; Resources
              </h2>
              <ul className="space-y-1 text-sm text-surface-dark-muted">
                <li>
                  <Link
                    href="/resources"
                    className="inline-block py-1 hover:text-white transition-colors"
                  >
                    Resources &amp; Guides
                  </Link>
                </li>
                <li>
                  <Link
                    href="/about"
                    className="inline-block py-1 hover:text-white transition-colors"
                  >
                    About Us
                  </Link>
                </li>
                <li>
                  <Link
                    href="/security"
                    className="inline-block py-1 hover:text-white transition-colors"
                  >
                    Security &amp; Governance
                  </Link>
                </li>
                <li>
                  <Link
                    href="/contact"
                    className="inline-block py-1 hover:text-white transition-colors"
                  >
                    Contact &amp; Support
                  </Link>
                </li>
                <li>
                  <a
                    href={getAppLoginUrl()}
                    className="inline-block py-1 hover:text-white transition-colors"
                  >
                    Sign In
                  </a>
                </li>
              </ul>
            </div>

            <div className="space-y-2.5">
              <h2 className="text-xs font-semibold uppercase tracking-wider text-white">Legal</h2>
              <ul className="space-y-1 text-sm text-surface-dark-muted">
                <li>
                  <Link
                    href="/privacy"
                    className="inline-block py-1 hover:text-white transition-colors"
                  >
                    Privacy Policy
                  </Link>
                </li>
                <li>
                  <Link
                    href="/terms"
                    className="inline-block py-1 hover:text-white transition-colors"
                  >
                    Terms of Service
                  </Link>
                </li>
                <li>
                  <Link
                    href="/disclaimer"
                    className="inline-block py-1 hover:text-white transition-colors"
                  >
                    Regulatory Disclaimer
                  </Link>
                </li>
                <li>
                  <Link
                    href="/cookies"
                    className="inline-block py-1 hover:text-white transition-colors"
                  >
                    Cookie Policy
                  </Link>
                </li>
              </ul>
            </div>
          </div>
        </div>

        <div className="mt-12 rounded-xl border border-navy-700 bg-navy-900/70 p-4 sm:p-5">
          <p className="text-xs leading-relaxed text-surface-dark-muted">
            <strong className="font-semibold text-white">
              Advisory &amp; Non-Affiliation Notice:
            </strong>{" "}
            Dubai BizNavigator is an independent software platform designed to assist founders and
            businesses in preparing setup, banking readiness, and compliance materials. It is not a
            government authority, is not affiliated with Dubai Department of Economy &amp; Tourism
            (DET), any UAE Free Zone, or any financial institution, and does not provide licensed
            UAE legal, audit, or tax-agent advice. License approvals, visa allocations, and bank
            account openings are determined exclusively by the respective authorities and banks. No
            filings or payments are executed without your explicit authorization.{" "}
            <Link href="/disclaimer" className="text-gold-500 underline hover:text-white">
              Read full regulatory disclaimer
            </Link>
            .
          </p>
        </div>

        <div className="mt-8 flex flex-col items-start justify-between gap-4 border-t border-navy-700 pt-6 text-xs text-surface-dark-muted sm:flex-row sm:items-center">
          <p>
            &copy; <span suppressHydrationWarning>{year}</span> Dubai BizNavigator. All rights
            reserved.
          </p>
          <p className="font-mono text-[11px] text-teal-400">
            Official portal verification &bull; Human-approved execution
          </p>
        </div>
      </div>
    </footer>
  );
}
