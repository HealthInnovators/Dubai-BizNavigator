export const SITE_CONFIG = {
  name: "Dubai BizNavigator",
  tagline: "Coordinated AI Business Setup & Compliance Copilot",
  siteUrl: process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3001",
  appUrl: process.env.NEXT_PUBLIC_APP_URL || "http://localhost:3000",
  contactEmail: "hi@bnav.site",
} as const;

export function getAppRegisterUrl(params?: Record<string, string>): string {
  const base = `${SITE_CONFIG.appUrl.replace(/\/$/, "")}/register`;
  if (!params) return base;
  const search = new URLSearchParams(params).toString();
  return search ? `${base}?${search}` : base;
}

export function getAppLoginUrl(): string {
  return `${SITE_CONFIG.appUrl.replace(/\/$/, "")}/login`;
}
