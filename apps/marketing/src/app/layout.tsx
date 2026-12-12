import type { Metadata } from "next";
import type { ReactNode } from "react";
import { JetBrains_Mono, Plus_Jakarta_Sans } from "next/font/google";
import { SiteFooter } from "@/components/layout/site-footer";
import { SiteHeader } from "@/components/layout/site-header";
import { CookieConsentBanner } from "@/components/marketing/cookie-consent-banner";
import { RoutePageViewTracker } from "@/components/analytics/route-page-view-tracker";
import { JsonLd } from "@/components/seo/json-ld";
import { SITE_CONFIG } from "@/lib/config";
import { getAbsoluteUrl } from "@/lib/seo";
import "./globals.css";

const plusJakarta = Plus_Jakarta_Sans({
  subsets: ["latin"],
  variable: "--font-sans",
  display: "swap",
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-mono",
  display: "swap",
});

export const metadata: Metadata = {
  metadataBase: new URL(SITE_CONFIG.siteUrl),
  title: {
    default: "Dubai BizNavigator | From Business Idea to Dubai Establishment",
    template: "%s | Dubai BizNavigator",
  },
  description:
    "One intelligent platform guiding your Dubai business setup — compare Mainland and Free Zone pathways, organize registration and banking dossiers, and stay ahead of UAE compliance.",
  keywords: [
    "Dubai business setup",
    "UAE company formation",
    "Dubai Mainland DET",
    "Dubai Free Zone licensing",
    "DMCC DIFC Dubai Internet City",
    "UAE corporate banking readiness",
    "UAE corporate tax and VAT compliance",
  ],
  openGraph: {
    type: "website",
    locale: "en_US",
    siteName: "Dubai BizNavigator",
    title: "Dubai BizNavigator | From Business Idea to Dubai Establishment",
    description:
      "One intelligent platform guiding your Dubai business setup — compare Mainland and Free Zone pathways, organize registration and banking dossiers, and stay ahead of UAE compliance.",
    images: [
      {
        url: getAbsoluteUrl("/opengraph-image"),
        width: 1200,
        height: 630,
        alt: `${SITE_CONFIG.name} — ${SITE_CONFIG.tagline}`,
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: "Dubai BizNavigator | From Business Idea to Dubai Establishment",
    description:
      "One intelligent platform guiding your Dubai business setup with verified UAE rules, structured dossiers, and human approval checkpoints.",
    images: [getAbsoluteUrl("/opengraph-image")],
  },
  robots: {
    index: true,
    follow: true,
  },
};

export default function RootLayout({ children }: { children: ReactNode }) {
  const organizationJsonLd = {
    "@context": "https://schema.org",
    "@type": "Organization",
    name: SITE_CONFIG.name,
    url: SITE_CONFIG.siteUrl,
    email: SITE_CONFIG.contactEmail,
    description:
      "Agentic AI-powered business establishment and guidance platform helping entrepreneurs navigate company formation in Dubai.",
  };

  const websiteJsonLd = {
    "@context": "https://schema.org",
    "@type": "WebSite",
    name: SITE_CONFIG.name,
    url: SITE_CONFIG.siteUrl,
  };

  return (
    <html lang="en" className={`${plusJakarta.variable} ${jetbrainsMono.variable}`}>
      <body className="min-h-screen flex flex-col bg-background font-sans text-foreground antialiased">
        <JsonLd data={organizationJsonLd} />
        <JsonLd data={websiteJsonLd} />
        <a
          href="#main-content"
          className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-lg focus:bg-primary focus:px-4 focus:py-2 focus:text-sm focus:font-semibold focus:text-primary-foreground"
        >
          Skip to main content
        </a>
        <SiteHeader />
        <main id="main-content" className="flex-1">
          {children}
        </main>
        <SiteFooter />
        <CookieConsentBanner />
        <RoutePageViewTracker />
      </body>
    </html>
  );
}
