"use client";

import { useEffect } from "react";
import { trackConversionEvent } from "@/lib/analytics";
import { CONSENT_EVENT_NAME, isOptionalTelemetryAllowed } from "@/lib/consent";

interface ArticleEngagementTrackerProps {
  slug: string;
  category: string;
}

export function ArticleEngagementTracker({ slug, category }: ArticleEngagementTrackerProps) {
  useEffect(() => {
    const emitArticleView = () => {
      if (!isOptionalTelemetryAllowed()) {
        return;
      }
      trackConversionEvent("resource_article_engagement", {
        action: "article_view",
        slug,
        category,
      });
    };

    emitArticleView();
    window.addEventListener(CONSENT_EVENT_NAME, emitArticleView);
    return () => window.removeEventListener(CONSENT_EVENT_NAME, emitArticleView);
  }, [slug, category]);

  return null;
}
