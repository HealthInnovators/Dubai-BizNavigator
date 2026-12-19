import type { NextConfig } from "next";

const isDev = process.env.NODE_ENV !== "production";

function parseOrigin(urlValue: string | undefined, allowedProtocols: string[]): string {
  const trimmed = urlValue?.trim();
  if (!trimmed) return "";
  try {
    const parsed = new URL(trimmed);
    if (!allowedProtocols.includes(parsed.protocol)) return "";
    return parsed.origin;
  } catch {
    return "";
  }
}

function buildContentSecurityPolicy(): string {
  const scriptSrc = isDev ? "'self' 'unsafe-inline' 'unsafe-eval'" : "'self' 'unsafe-inline'";
  const connectSources = new Set<string>(["'self'"]);
  const apiOrigin = parseOrigin(process.env.NEXT_PUBLIC_API_BASE_URL, ["http:", "https:"]);
  if (apiOrigin) {
    connectSources.add(apiOrigin);
  } else if (isDev) {
    connectSources.add("http://localhost:8000");
    connectSources.add("http://127.0.0.1:8000");
  }
  const analyticsOrigin = parseOrigin(process.env.NEXT_PUBLIC_ANALYTICS_ENDPOINT, ["https:"]);
  if (analyticsOrigin) {
    connectSources.add(analyticsOrigin);
  }

  return [
    "default-src 'self'",
    `script-src ${scriptSrc}`,
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' data: https:",
    "font-src 'self' data:",
    `connect-src ${Array.from(connectSources).join(" ")}`,
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
  ].join("; ");
}

const nextConfig: NextConfig = {
  output: "standalone",
  reactStrictMode: true,
  poweredByHeader: false,
  async headers() {
    const csp = buildContentSecurityPolicy();
    return [
      {
        source: "/(.*)",
        headers: [
          { key: "Content-Security-Policy", value: csp },
          { key: "X-Frame-Options", value: "DENY" },
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          {
            key: "Permissions-Policy",
            value: "camera=(), microphone=(), geolocation=(), browsing-topics=()",
          },
          {
            key: "Strict-Transport-Security",
            value: "max-age=31536000; includeSubDomains",
          },
        ],
      },
      {
        source: "/api/(.*)",
        headers: [{ key: "Cache-Control", value: "no-store, max-age=0" }],
      },
    ];
  },
};

export default nextConfig;
