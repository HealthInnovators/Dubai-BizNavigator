import type { Metadata } from "next";
import { ExternalLink } from "lucide-react";
import { CtaBanner } from "@/components/marketing/cta-banner";
import { FaqAccordion } from "@/components/marketing/faq-accordion";
import { ResourcesHub } from "@/components/marketing/resources-hub";
import { JsonLd } from "@/components/seo/json-ld";
import { PageHero } from "@/components/templates/page-hero";
import { SectionHeader } from "@/components/ui/section-header";
import { FAQ_ITEMS, OFFICIAL_UAE_SOURCES } from "@/data/platform";
import { getArticleSummaries } from "@/lib/content/articles";
import { buildPageMetadata, getAbsoluteUrl } from "@/lib/seo";

export const metadata: Metadata = buildPageMetadata({
  title: "Dubai Business Setup Resources, Guides & FAQs",
  description:
    "Explore practical Dubai business setup guides covering company formation in Dubai, Mainland versus Free Zone licensing, documentation checklists, UAE business banking, and compliance.",
  path: "/resources",
  keywords: [
    "Dubai business setup guides",
    "starting a business in Dubai",
    "Dubai Mainland versus Free Zone",
    "Dubai business license requirements",
    "UAE business bank account guide",
  ],
});

export default function ResourcesPage() {
  const articles = getArticleSummaries();

  const resourcesJsonLd = {
    "@context": "https://schema.org",
    "@type": "CollectionPage",
    name: "Dubai BizNavigator Resources & Business Setup Guides",
    url: getAbsoluteUrl("/resources"),
    description:
      "Authoritative orientation guides across Dubai Mainland and Free Zone company formation, activity licensing, corporate banking preparation, and UAE compliance.",
    mainEntity: {
      "@type": "ItemList",
      itemListElement: articles.map((article, index) => ({
        "@type": "ListItem",
        position: index + 1,
        url: getAbsoluteUrl(`/resources/${article.slug}`),
        name: article.title,
      })),
    },
  };

  const faqJsonLd = {
    "@context": "https://schema.org",
    "@type": "FAQPage",
    mainEntity: FAQ_ITEMS.map((item) => ({
      "@type": "Question",
      name: item.question,
      acceptedAnswer: {
        "@type": "Answer",
        text: item.answer,
      },
    })),
  };

  return (
    <>
      <JsonLd data={resourcesJsonLd} />
      <JsonLd data={faqJsonLd} />

      <PageHero
        eyebrow="Knowledge & Resources"
        title="Guides, regulatory explainers & Dubai business insights"
        description="Practical orientation across Mainland and Free Zone pathways, banking readiness, UAE tax thresholds, and pre-setup planning — anchored in official UAE authorities."
        primaryCta={{ label: "Start Your Business Journey", href: "/start" }}
        secondaryCta={{ label: "Explore Business Setup", href: "/business-setup" }}
      />

      <section className="border-b border-border py-16 sm:py-24">
        <div className="mx-auto max-w-7xl space-y-10 px-5 sm:px-6 lg:px-8">
          <SectionHeader
            eyebrow="Guides & Explainers"
            title="Browse setup guides, insights, and regulatory primers"
            description="Filter by resource type below. Every guide includes publication dates, review dates, and direct links to official UAE portals."
          />

          <ResourcesHub articles={articles} />
        </div>
      </section>

      <section className="border-b border-border bg-card py-16 sm:py-24">
        <div className="mx-auto max-w-7xl space-y-10 px-5 sm:px-6 lg:px-8">
          <SectionHeader
            eyebrow="Official Portals"
            title="Primary UAE government & Free Zone directories"
            description="Verify current licensing activities, official fee schedules, and statutory requirements directly with UAE authorities."
          />

          <div className="grid gap-3.5 sm:grid-cols-2 lg:grid-cols-4">
            {OFFICIAL_UAE_SOURCES.map((source) => (
              <a
                key={source.url}
                href={source.url}
                target="_blank"
                rel="noopener noreferrer"
                className="rounded-xl border border-border bg-background p-4 transition-colors hover:border-gold-500/60"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-foreground">{source.name}</span>
                  <ExternalLink className="h-3.5 w-3.5 shrink-0 text-gold-700" aria-hidden="true" />
                </div>
                <p className="mt-1.5 text-[11px] leading-relaxed text-muted-foreground">
                  {source.scope}
                </p>
              </a>
            ))}
          </div>
        </div>
      </section>

      <section id="faq" className="border-b border-border py-16 sm:py-24">
        <div className="mx-auto max-w-4xl space-y-10 px-5 sm:px-6 lg:px-8">
          <SectionHeader
            eyebrow="Frequently Asked Questions"
            title="Clear answers before you begin"
            description="Review common questions on how Dubai BizNavigator operates, data privacy, and legal boundaries."
            align="center"
          />
          <FaqAccordion />
        </div>
      </section>

      <CtaBanner />
    </>
  );
}
