import { SITE_CONFIG } from "@/lib/config";

/**
 * Stateless CSRF defense for JSON form submission endpoints:
 * rejects explicit cross-origin POST requests while allowing same-origin browser posts
 * and configured local/production host origins.
 */
export function verifySameOriginRequest(request: Request): boolean {
  const originHeader = request.headers.get("origin");
  if (!originHeader) {
    return true;
  }

  let parsedOrigin: URL;
  try {
    parsedOrigin = new URL(originHeader);
  } catch {
    return false;
  }

  const allowedHosts = new Set<string>();
  const requestHost = request.headers.get("host")?.trim().toLowerCase();
  if (requestHost) {
    allowedHosts.add(requestHost);
  }

  try {
    const configuredSite = new URL(SITE_CONFIG.siteUrl);
    allowedHosts.add(configuredSite.host.toLowerCase());
  } catch {
    // Ignore malformed optional NEXT_PUBLIC_SITE_URL safely.
  }

  return allowedHosts.has(parsedOrigin.host.toLowerCase());
}
