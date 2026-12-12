import fs from "node:fs";
import path from "node:path";
import { z } from "zod";

export const ArticleCategorySchema = z.enum([
  "Business Setup Guide",
  "Dubai Business Insight",
  "Regulatory Explainer",
  "Educational Article",
]);

export type ArticleCategory = z.infer<typeof ArticleCategorySchema>;

export const OfficialLinkSchema = z.object({
  label: z.string().min(1),
  url: z.string().url(),
});

export const ArticleBlockSchema = z.discriminatedUnion("type", [
  z.object({
    type: z.literal("paragraph"),
    text: z.string().min(1),
  }),
  z.object({
    type: z.literal("list"),
    items: z.array(z.string().min(1)).min(1),
  }),
]);

export const ArticleSectionSchema = z.object({
  heading: z.string().min(1),
  blocks: z.array(ArticleBlockSchema).min(1),
});

export const ResourceArticleFrontmatterSchema = z.object({
  slug: z.string().regex(/^[a-z0-9-]+$/),
  order: z.number().int().positive(),
  title: z.string().min(1),
  category: ArticleCategorySchema,
  summary: z.string().min(1),
  description: z.string().min(1),
  keywords: z.array(z.string().min(1)).min(1),
  publishedAt: z.string().regex(/^\d{4}-\d{2}-\d{2}$/),
  lastReviewedAt: z.string().regex(/^\d{4}-\d{2}-\d{2}$/),
  readingTime: z.string().min(1),
  officialLinks: z.array(OfficialLinkSchema).min(1),
});

export const ResourceArticleSchema = ResourceArticleFrontmatterSchema.extend({
  sections: z.array(ArticleSectionSchema).min(1),
});

export type OfficialLink = z.infer<typeof OfficialLinkSchema>;
export type ArticleBlock = z.infer<typeof ArticleBlockSchema>;
export type ArticleSection = z.infer<typeof ArticleSectionSchema>;
export type ResourceArticle = z.infer<typeof ResourceArticleSchema>;
export type ResourceArticleSummary = Omit<ResourceArticle, "sections">;

const CONTENT_DIR = path.join(process.cwd(), "content", "resources");

function unquote(value: string): string {
  const trimmed = value.trim();
  if (
    (trimmed.startsWith('"') && trimmed.endsWith('"')) ||
    (trimmed.startsWith("'") && trimmed.endsWith("'"))
  ) {
    return trimmed.slice(1, -1);
  }
  return trimmed;
}

/**
 * Minimal deterministic parser for YAML-like Markdown frontmatter so the
 * marketing site avoids heavy build-time CMS dependencies while staying git-friendly.
 */
function parseFrontmatter(raw: string): Record<string, unknown> {
  const lines = raw.split(/\r?\n/);
  const data: Record<string, unknown> = {};
  let currentKey: string | null = null;

  for (const line of lines) {
    if (!line.trim() || line.trim().startsWith("#")) {
      continue;
    }

    if (line.startsWith("  - ") && currentKey) {
      const itemContent = line.slice(4).trim();
      const existing = Array.isArray(data[currentKey]) ? (data[currentKey] as unknown[]) : [];
      if (itemContent.includes(":")) {
        const sepIdx = itemContent.indexOf(":");
        const subKey = itemContent.slice(0, sepIdx).trim();
        const subVal = unquote(itemContent.slice(sepIdx + 1));
        existing.push({ [subKey]: subVal });
      } else {
        existing.push(unquote(itemContent));
      }
      data[currentKey] = existing;
      continue;
    }

    if (line.startsWith("    ") && currentKey && Array.isArray(data[currentKey])) {
      const list = data[currentKey] as Array<Record<string, string>>;
      const lastObj = list[list.length - 1];
      const trimmed = line.trim();
      const sepIdx = trimmed.indexOf(":");
      if (lastObj && sepIdx !== -1) {
        const subKey = trimmed.slice(0, sepIdx).trim();
        const subVal = unquote(trimmed.slice(sepIdx + 1));
        lastObj[subKey] = subVal;
      }
      continue;
    }

    const sepIdx = line.indexOf(":");
    if (sepIdx === -1) {
      continue;
    }

    const key = line.slice(0, sepIdx).trim();
    const rawVal = line.slice(sepIdx + 1).trim();
    currentKey = key;

    if (!rawVal) {
      data[key] = [];
    } else if (key === "order") {
      data[key] = Number(rawVal);
    } else {
      data[key] = unquote(rawVal);
    }
  }

  return data;
}

function parseMarkdownSections(body: string): ArticleSection[] {
  const lines = body.split(/\r?\n/);
  const sections: ArticleSection[] = [];
  let currentHeading: string | null = null;
  let currentBlocks: ArticleBlock[] = [];
  let paragraphLines: string[] = [];
  let listItems: string[] = [];

  const flushParagraph = () => {
    if (paragraphLines.length > 0) {
      currentBlocks.push({
        type: "paragraph",
        text: paragraphLines.join(" ").trim(),
      });
      paragraphLines = [];
    }
  };

  const flushList = () => {
    if (listItems.length > 0) {
      currentBlocks.push({
        type: "list",
        items: [...listItems],
      });
      listItems = [];
    }
  };

  const flushSection = () => {
    flushParagraph();
    flushList();
    if (currentHeading && currentBlocks.length > 0) {
      sections.push({
        heading: currentHeading,
        blocks: currentBlocks,
      });
    }
    currentBlocks = [];
  };

  for (const line of lines) {
    const trimmed = line.trim();
    if (trimmed.startsWith("## ")) {
      flushSection();
      currentHeading = trimmed.slice(3).trim();
      continue;
    }

    if (!currentHeading) {
      continue;
    }

    if (!trimmed) {
      flushParagraph();
      flushList();
      continue;
    }

    if (trimmed.startsWith("- ")) {
      flushParagraph();
      listItems.push(trimmed.slice(2).trim());
      continue;
    }

    flushList();
    paragraphLines.push(trimmed);
  }

  flushSection();
  return sections;
}

export function parseArticleMarkdown(rawFile: string, sourceName = "article.md"): ResourceArticle {
  const match = rawFile.match(/^---\r?\n([\s\S]*?)\r?\n---\r?\n([\s\S]*)$/);
  if (!match || match[1] === undefined || match[2] === undefined) {
    throw new Error(`Invalid frontmatter block in ${sourceName}`);
  }

  const frontmatter = parseFrontmatter(match[1]);
  const sections = parseMarkdownSections(match[2]);

  return ResourceArticleSchema.parse({
    ...frontmatter,
    sections,
  });
}

let cachedArticles: ResourceArticle[] | null = null;

export function getAllArticles(): ResourceArticle[] {
  if (cachedArticles && process.env.NODE_ENV === "production") {
    return cachedArticles;
  }

  if (!fs.existsSync(CONTENT_DIR)) {
    return [];
  }

  const files = fs
    .readdirSync(CONTENT_DIR)
    .filter((file) => file.endsWith(".md"))
    .sort();

  const articles = files
    .map((file) => {
      const fullPath = path.join(CONTENT_DIR, file);
      const raw = fs.readFileSync(fullPath, "utf8");
      return parseArticleMarkdown(raw, file);
    })
    .sort((a, b) => a.order - b.order);

  if (process.env.NODE_ENV === "production") {
    cachedArticles = articles;
  }

  return articles;
}

export function getArticleSummaries(): ResourceArticleSummary[] {
  return getAllArticles().map((article) => ({
    slug: article.slug,
    order: article.order,
    title: article.title,
    category: article.category,
    summary: article.summary,
    description: article.description,
    keywords: article.keywords,
    publishedAt: article.publishedAt,
    lastReviewedAt: article.lastReviewedAt,
    readingTime: article.readingTime,
    officialLinks: article.officialLinks,
  }));
}

export function getArticleBySlug(slug: string): ResourceArticle | undefined {
  return getAllArticles().find((article) => article.slug === slug);
}

export function getRelatedArticles(slug: string, limit = 3): ResourceArticleSummary[] {
  return getArticleSummaries()
    .filter((article) => article.slug !== slug)
    .slice(0, limit);
}

export function formatDisplayDate(isoDate: string): string {
  const parsed = new Date(`${isoDate}T00:00:00Z`);
  return new Intl.DateTimeFormat("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
    timeZone: "UTC",
  }).format(parsed);
}
