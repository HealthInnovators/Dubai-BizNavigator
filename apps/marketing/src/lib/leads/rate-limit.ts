/**
 * In-memory sliding-window IP rate limiter for lead and contact endpoints.
 * Protects public API routes from automated bursts without relying on external Redis state.
 */

interface RateLimitEntry {
  timestamps: number[];
}

const WINDOW_MS = 10 * 60 * 1000; // 10 minutes
const MAX_REQUESTS_PER_WINDOW = 8;

const store = new Map<string, RateLimitEntry>();

export interface RateLimitResult {
  allowed: boolean;
  remaining: number;
  retryAfterSeconds: number;
}

export function extractClientIp(request: Request): string {
  const forwarded = request.headers.get("x-forwarded-for");
  if (forwarded) {
    const first = forwarded.split(",")[0]?.trim();
    if (first) return first;
  }
  const realIp = request.headers.get("x-real-ip")?.trim();
  if (realIp) return realIp;
  return "127.0.0.1";
}

export function checkSubmissionRateLimit(clientKey: string, now = Date.now()): RateLimitResult {
  const cutoff = now - WINDOW_MS;
  const existing = store.get(clientKey);
  const recent = (existing?.timestamps ?? []).filter((ts) => ts > cutoff);

  if (recent.length >= MAX_REQUESTS_PER_WINDOW) {
    const oldest = recent[0] ?? now;
    const retryAfterSeconds = Math.max(1, Math.ceil((oldest + WINDOW_MS - now) / 1000));
    store.set(clientKey, { timestamps: recent });
    return {
      allowed: false,
      remaining: 0,
      retryAfterSeconds,
    };
  }

  recent.push(now);
  store.set(clientKey, { timestamps: recent });

  // Bound map size under heavy synthetic traffic
  if (store.size > 5000) {
    for (const [key, entry] of store.entries()) {
      if (entry.timestamps.every((ts) => ts <= cutoff)) {
        store.delete(key);
      }
    }
  }

  return {
    allowed: true,
    remaining: Math.max(0, MAX_REQUESTS_PER_WINDOW - recent.length),
    retryAfterSeconds: 0,
  };
}
