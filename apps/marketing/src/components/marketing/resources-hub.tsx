"use client";

import { useState } from "react";
import Link from "next/link";
import { ArrowRight, BookOpen, Calendar } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { trackConversionEvent } from "@/lib/analytics";
import type { ArticleCategory, ResourceArticleSummary } from "@/lib/content/articles";
import { cn } from "@/lib/utils";

const CATEGORIES: Array<"All" | ArticleCategory> = [
  "All",
  "Business Setup Guide",
  "Dubai Business Insight",
  "Regulatory Explainer",
  "Educational Article",
];

interface ResourcesHubProps {
  articles: ResourceArticleSummary[];
}

export function ResourcesHub({ articles }: ResourcesHubProps) {
  const [selectedCategory, setSelectedCategory] = useState<(typeof CATEGORIES)[number]>("All");

  const filtered =
    selectedCategory === "All"
      ? articles
      : articles.filter((item) => item.category === selectedCategory);

  return (
    <div className="space-y-8">
      <div
        className="flex flex-wrap gap-2"
        role="tablist"
        aria-label="Filter resources by category"
      >
        {CATEGORIES.map((category) => {
          const active = selectedCategory === category;
          return (
            <button
              key={category}
              type="button"
              role="tab"
              aria-selected={active}
              onClick={() => {
                setSelectedCategory(category);
                trackConversionEvent("resource_article_engagement", {
                  action: "filter_category",
                  category,
                });
              }}
              className={cn(
                "rounded-full border px-4 py-2 text-xs font-semibold",
                active
                  ? "border-primary bg-primary text-primary-foreground"
                  : "border-border bg-card text-muted-foreground hover:border-slate-300 hover:text-foreground"
              )}
            >
              {category}
            </button>
          );
        })}
      </div>

      {filtered.length === 0 ? (
        <div className="rounded-xl border border-dashed border-border bg-card p-8 text-center">
          <p className="text-sm font-medium text-foreground">
            No articles match this category right now.
          </p>
          <p className="mt-1 text-xs text-muted-foreground">
            Select &ldquo;All&rdquo; above to browse all Dubai business setup guides.
          </p>
        </div>
      ) : (
        <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
          {filtered.map((article) => (
            <Card key={article.slug} className="flex flex-col justify-between">
              <CardHeader>
                <div className="flex items-center justify-between gap-2">
                  <Badge variant="accent">{article.category}</Badge>
                  <span className="inline-flex items-center gap-1 text-xs text-muted-foreground">
                    <BookOpen className="h-3.5 w-3.5" aria-hidden="true" />
                    {article.readingTime}
                  </span>
                </div>
                <CardTitle className="pt-2 text-xl leading-snug">{article.title}</CardTitle>
                <CardDescription className="text-sm leading-relaxed">
                  {article.summary}
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-3 border-t border-border/70 pt-4">
                <div className="flex items-center gap-1.5 text-[11px] text-muted-foreground">
                  <Calendar className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                  <span>Reviewed {article.lastReviewedAt}</span>
                </div>
                <Link
                  href={`/resources/${article.slug}`}
                  className="inline-flex items-center gap-1.5 text-sm font-semibold text-gold-700 hover:text-navy-900"
                >
                  Read Guide
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </Link>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
