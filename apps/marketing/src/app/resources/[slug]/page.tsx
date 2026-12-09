import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowLeft, ArrowRight, BookOpen, Calendar, ExternalLink } from "lucide-react";
import { ArticleEngagementTracker } from "@/components/analytics/article-engagement-tracker";
import { CtaBanner } from "@/components/marketing/cta-banner";
import { JsonLd } from "@/components/seo/json-ld";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { SITE_CONFIG } from "@/lib/config";
import {
  formatDisplayDate,
  getAllArticles,
  getArticleBySlug,
  getRelatedArticles,
} from "@/lib/content/articles";
import { buildPageMetadata, getAbsoluteUrl } from "@/lib/seo";

export function generateStaticParams() {
  return getAllArticles().map((article) => ({ slug: article.slug }));
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  const article = getArticleBySlug(slug);
  if (!article) {
    return { title: "Guide Not Found" };
  }

  return buildPageMetadata({
    title: article.title,
    description: article.description,
    path: `/resources/${article.slug}`,
    keywords: article.keywords,
    type: "article",
    publishedTime: article.publishedAt,
    modifiedTime: article.lastReviewedAt,
  });
}

export default async function ResourceDetailPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const article = getArticleBySlug(slug);
  if (!article) {
    notFound();
  }

  const relatedArticles = getRelatedArticles(article.slug, 3);
  const articleUrl = getAbsoluteUrl(`/resources/${article.slug}`);

  const articleJsonLd = {
    "@context": "https://schema.org",
    "@type": "Article",
    headline: article.title,
    description: article.description,
    datePublished: article.publishedAt,
    dateModified: article.lastReviewedAt,
    mainEntityOfPage: {
      "@type": "WebPage",
      "@id": articleUrl,
    },
    author: {
      "@type": "Organization",
      name: SITE_CONFIG.name,
      url: SITE_CONFIG.siteUrl,
    },
    publisher: {
      "@type": "Organization",
      name: SITE_CONFIG.name,
      url: SITE_CONFIG.siteUrl,
    },
    citation: article.officialLinks.map((link) => link.url),
  };

  const breadcrumbJsonLd = {
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    itemListElement: [
      {
        "@type": "ListItem",
        position: 1,
        name: "Home",
        item: getAbsoluteUrl("/"),
      },
      {
        "@type": "ListItem",
        position: 2,
        name: "Resources",
        item: getAbsoluteUrl("/resources"),
      },
      {
        "@type": "ListItem",
        position: 3,
        name: article.title,
        item: articleUrl,
      },
    ],
  };

  return (
    <>
      <JsonLd data={articleJsonLd} />
      <JsonLd data={breadcrumbJsonLd} />
      <ArticleEngagementTracker slug={article.slug} category={article.category} />

      <article className="mx-auto max-w-4xl space-y-8 px-5 py-14 sm:px-6 sm:py-20 lg:px-8">
        <nav aria-label="Breadcrumb" className="flex flex-wrap items-center gap-2 text-xs">
          <Link
            href="/resources"
            className="inline-flex items-center gap-1.5 font-semibold text-muted-foreground hover:text-foreground"
          >
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
            Back to Resources
          </Link>
          <span className="text-muted-foreground" aria-hidden="true">
            /
          </span>
          <span className="text-foreground">{article.category}</span>
        </nav>

        <header className="space-y-4 border-b border-border pb-6">
          <div className="flex flex-wrap items-center gap-3">
            <Badge variant="accent">{article.category}</Badge>
            <span className="inline-flex items-center gap-1 text-xs text-muted-foreground">
              <BookOpen className="h-3.5 w-3.5" aria-hidden="true" />
              {article.readingTime}
            </span>
          </div>
          <h1 className="text-3xl font-extrabold tracking-tight text-foreground sm:text-4xl">
            {article.title}
          </h1>
          <p className="text-base leading-relaxed text-muted-foreground">{article.summary}</p>
          <dl className="flex flex-wrap gap-x-6 gap-y-2 pt-1 text-xs text-muted-foreground">
            <div className="flex items-center gap-1.5">
              <Calendar className="h-3.5 w-3.5 text-gold-700" aria-hidden="true" />
              <dt className="font-semibold text-foreground">Published:</dt>
              <dd>
                <time dateTime={article.publishedAt}>{formatDisplayDate(article.publishedAt)}</time>
              </dd>
            </div>
            <div className="flex items-center gap-1.5">
              <Calendar className="h-3.5 w-3.5 text-teal-600" aria-hidden="true" />
              <dt className="font-semibold text-foreground">Last Reviewed:</dt>
              <dd>
                <time dateTime={article.lastReviewedAt}>
                  {formatDisplayDate(article.lastReviewedAt)}
                </time>
              </dd>
            </div>
          </dl>
        </header>

        <div className="space-y-8">
          {article.sections.map((section) => (
            <section key={section.heading} className="space-y-3">
              <h2 className="text-xl font-bold tracking-tight text-foreground">
                {section.heading}
              </h2>
              {section.blocks.map((block, index) =>
                block.type === "paragraph" ? (
                  <p
                    key={`${section.heading}-p-${index}`}
                    className="text-sm leading-relaxed text-slate-700 sm:text-base"
                  >
                    {block.text}
                  </p>
                ) : (
                  <ul
                    key={`${section.heading}-ul-${index}`}
                    className="list-disc space-y-2 pl-5 text-sm leading-relaxed text-slate-700 sm:text-base"
                  >
                    {block.items.map((item) => (
                      <li key={item}>{item}</li>
                    ))}
                  </ul>
                )
              )}
            </section>
          ))}
        </div>

        <Card className="bg-secondary/35">
          <CardContent className="space-y-3 p-6">
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-700">
              Official Reference Sources
            </p>
            <div className="flex flex-wrap gap-3">
              {article.officialLinks.map((link) => (
                <a
                  key={link.url}
                  href={link.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1.5 rounded-lg border border-border bg-card px-3.5 py-2 text-xs font-semibold text-foreground hover:border-gold-500/60"
                >
                  <span>{link.label}</span>
                  <ExternalLink className="h-3.5 w-3.5 text-gold-700" aria-hidden="true" />
                </a>
              ))}
            </div>
          </CardContent>
        </Card>

        <Alert variant="default" className="text-xs leading-relaxed">
          <strong className="font-semibold">
            General Information vs. Professional Advice Notice:
          </strong>{" "}
          This article provides general orientation on business setup in Dubai and does not
          constitute licensed UAE legal, tax, regulatory, or banking advice. Always verify current
          rules with the relevant authority and consult qualified UAE professionals before making
          binding corporate decisions.
        </Alert>

        <section className="space-y-4 border-t border-border pt-6">
          <h2 className="text-lg font-bold text-foreground">Continue Exploring Related Guides</h2>
          <div className="grid gap-4 sm:grid-cols-3">
            {relatedArticles.map((related) => (
              <Card key={related.slug} className="flex flex-col justify-between">
                <CardHeader className="space-y-1.5 p-4">
                  <Badge variant="outline" className="w-fit text-[10px]">
                    {related.category}
                  </Badge>
                  <CardTitle className="text-sm leading-snug">{related.title}</CardTitle>
                </CardHeader>
                <CardContent className="px-4 pb-4 pt-0">
                  <Link
                    href={`/resources/${related.slug}`}
                    className="inline-flex items-center gap-1 text-xs font-semibold text-gold-700 hover:text-navy-900"
                  >
                    Read article
                    <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                  </Link>
                </CardContent>
              </Card>
            ))}
          </div>
        </section>

        <div className="flex flex-wrap items-center justify-between gap-4 border-t border-border pt-6">
          <Link href="/business-setup" className={buttonVariants({ variant: "outline" })}>
            Explore Business Setup Options
          </Link>
          <Link href="/start" className={buttonVariants({ variant: "default" })}>
            Start Your Business Journey
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </div>
      </article>

      <CtaBanner />
    </>
  );
}
