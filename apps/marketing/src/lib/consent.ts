export type CookieConsentChoice = "essential" | "all";

export const CONSENT_STORAGE_KEY = "dbn_cookie_consent_v1";
export const CONSENT_EVENT_NAME = "dbn:consent-updated";

export function readCookieConsent(): CookieConsentChoice | null {
  if (typeof window === "undefined") {
    return null;
  }

  try {
    const stored = window.localStorage.getItem(CONSENT_STORAGE_KEY);
    if (stored === "essential" || stored === "all") {
      return stored;
    }
    return null;
  } catch {
    return null;
  }
}

export function writeCookieConsent(choice: CookieConsentChoice): void {
  if (typeof window === "undefined") {
    return;
  }

  try {
    window.localStorage.setItem(CONSENT_STORAGE_KEY, choice);
  } catch {
    // Ignore storage quota or private-mode restrictions safely.
  }

  window.dispatchEvent(new CustomEvent(CONSENT_EVENT_NAME, { detail: choice }));
}

export function resetCookieConsent(): void {
  if (typeof window === "undefined") {
    return;
  }

  try {
    window.localStorage.removeItem(CONSENT_STORAGE_KEY);
  } catch {
    // Ignore storage access errors cleanly.
  }

  window.dispatchEvent(new CustomEvent(CONSENT_EVENT_NAME, { detail: null }));
}

export function isOptionalTelemetryAllowed(): boolean {
  const choice = readCookieConsent();
  return choice === "all";
}
