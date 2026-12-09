import type { MetadataRoute } from "next";
import { SITE_CONFIG } from "@/lib/config";
import { getAllArticles } from "@/lib/content/articles";

const STATIC_ROUTES = [
  "",
  "/platform",
  "/how-it-works",
  "/ai-agents",
  "/business-setup",
  "/security",
  "/about",
  "/resources",
  "/start",
  "/contact",
  "/privacy",
  "/terms",
  "/disclaimer",
  "/cookies",
];

export default function sitemap(): MetadataRoute.Sitemap {
  const base = SITE_CONFIG.siteUrl.replace(/\/$/, "");
  const fallbackDate = new Date("2026-12-09T00:00:00Z");

  const staticEntries: MetadataRoute.Sitemap = STATIC_ROUTES.map((route) => ({
    url: `${base}${route}`,
    lastModified: fallbackDate,
    changeFrequency: route === "" || route === "/resources" ? "weekly" : "monthly",
    priority: route === "" ? 1 : route === "/start" ? 0.9 : 0.75,
  }));

  const articleEntries: MetadataRoute.Sitemap = getAllArticles().map((article) => ({
    url: `${base}/resources/${article.slug}`,
    lastModified: new Date(`${article.lastReviewedAt}T00:00:00Z`),
    changeFrequency: "monthly",
    priority: 0.75,
  }));

  return [...staticEntries, ...articleEntries];
}
