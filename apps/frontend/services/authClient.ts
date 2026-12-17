import { frontendEnv } from "@/lib/env";
import {
  ArtifactSummarySchema,
  AuditLogSchema,
  AuthenticatedPrincipalSchema,
  AuthMessageSchema,
  InvitationSchema,
  OIDCProviderSchema,
  OrganizationMemberSchema,
  OrganizationSchema,
  TokenResponseSchema,
  UserSessionSchema,
  WorkspaceSchema,
  WorkspaceShareSchema,
  type ArtifactSummaryInfo,
  type AuditLogInfo,
  type AuthenticatedPrincipal,
  type AuthMessageResponse,
  type InvitationInfo,
  type OIDCProviderInfo,
  type OrganizationInfo,
  type OrganizationMemberInfo,
  type TokenResponse,
  type UserSessionInfo,
  type WorkspaceInfo,
  type WorkspaceShareInfo,
} from "@/types/auth";
import { z } from "zod";

const STORAGE_KEY = "dbn_auth_tokens";

export interface StoredTokens {
  accessToken: string;
  refreshToken: string | null;
}

export function getStoredTokens(): StoredTokens | null {
  if (typeof window === "undefined") return null;
  const raw = window.localStorage.getItem(STORAGE_KEY);
  if (!raw) return null;
  try {
    const parsed = JSON.parse(raw) as Partial<StoredTokens>;
    if (!parsed.accessToken) return null;
    return {
      accessToken: parsed.accessToken,
      refreshToken: parsed.refreshToken ?? null,
    };
  } catch {
    return null;
  }
}

export function saveStoredTokens(tokens: TokenResponse): void {
  if (typeof window === "undefined") return;
  const payload: StoredTokens = {
    accessToken: tokens.access_token,
    refreshToken: tokens.refresh_token ?? null,
  };
  window.localStorage.setItem(STORAGE_KEY, JSON.stringify(payload));
}

export function clearStoredTokens(): void {
  if (typeof window === "undefined") return;
  window.localStorage.removeItem(STORAGE_KEY);
}

async function parseErrorMessage(response: Response): Promise<string> {
  try {
    const data = (await response.json()) as {
      error?: { message?: string };
      detail?: string | Array<{ msg?: string }>;
    };
    if (data.error?.message) return data.error.message;
    if (typeof data.detail === "string") return data.detail;
    if (Array.isArray(data.detail) && data.detail.length > 0) {
      return data.detail.map((item) => item.msg ?? "Invalid request").join("; ");
    }
  } catch {
    // Fallback to HTTP status message below
  }
  return `Request failed with status ${response.status}`;
}

let refreshAttempt: { token: string; promise: Promise<TokenResponse | null> } | null = null;

export async function refreshAccessToken(): Promise<TokenResponse | null> {
  const stored = getStoredTokens();
  if (!stored?.refreshToken) return null;
  const token = stored.refreshToken;
  if (refreshAttempt?.token === token) return refreshAttempt.promise;
  const promise = (async () => {
    const response = await fetch(`${frontendEnv.apiBaseUrl}/api/v1/auth/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: token }),
    });
    if (getStoredTokens()?.refreshToken !== token) return null;
    if (!response.ok) {
      clearStoredTokens();
      return null;
    }
    const parsed = TokenResponseSchema.parse(await response.json());
    if (getStoredTokens()?.refreshToken !== token) return null;
    saveStoredTokens(parsed);
    return parsed;
  })();
  refreshAttempt = { token, promise };
  try { return await promise; }
  finally { if (refreshAttempt?.promise === promise) refreshAttempt = null; }
}

export async function authenticatedFetch(
  path: string,
  init: RequestInit = {},
  retryOnUnauthorized = true
): Promise<Response> {
  const stored = getStoredTokens();
  const headers = new Headers(init.headers);
  if (!headers.has("Content-Type") && init.body && !(init.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  if (stored?.accessToken) {
    headers.set("Authorization", `Bearer ${stored.accessToken}`);
  }

  const response = await fetch(`${frontendEnv.apiBaseUrl}${path}`, {
    ...init,
    headers,
    cache: "no-store",
  });

  if (response.status === 401 && retryOnUnauthorized && stored?.refreshToken) {
    const refreshed = await refreshAccessToken();
    if (refreshed) {
      const retryHeaders = new Headers(init.headers);
      if (!retryHeaders.has("Content-Type") && init.body && !(init.body instanceof FormData)) {
        retryHeaders.set("Content-Type", "application/json");
      }
      retryHeaders.set("Authorization", `Bearer ${refreshed.access_token}`);
      return fetch(`${frontendEnv.apiBaseUrl}${path}`, {
        ...init,
        headers: retryHeaders,
        cache: "no-store",
      });
    }
  }
  return response;
}

async function requestJson<T>(
  path: string,
  schema: z.ZodType<T, z.ZodTypeDef, unknown>,
  init: RequestInit = {},
  authenticated = false
): Promise<T> {
  const response = authenticated
    ? await authenticatedFetch(path, init)
    : await fetch(`${frontendEnv.apiBaseUrl}${path}`, {
        ...init,
        headers: {
          ...(init.body ? { "Content-Type": "application/json" } : {}),
          ...init.headers,
        },
        cache: "no-store",
      });
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response));
  }
  return schema.parse(await response.json());
}

async function requestVoid(path: string, init: RequestInit): Promise<void> {
  const response = await authenticatedFetch(path, init);
  if (!response.ok) {
    throw new Error(await parseErrorMessage(response));
  }
}

export async function registerAccount(input: {
  email: string;
  password: string;
  full_name: string;
  organization_name?: string;
  organization_slug?: string;
}): Promise<TokenResponse> {
  const data = await requestJson(
    "/api/v1/auth/register",
    TokenResponseSchema,
    {
      method: "POST",
      body: JSON.stringify(input),
    },
    false
  );
  saveStoredTokens(data);
  return data;
}

export async function loginWithPassword(input: {
  email: string;
  password: string;
  organization_id?: string;
}): Promise<TokenResponse> {
  const data = await requestJson(
    "/api/v1/auth/login",
    TokenResponseSchema,
    {
      method: "POST",
      body: JSON.stringify(input),
    },
    false
  );
  saveStoredTokens(data);
  return data;
}

export async function verifyEmailToken(token: string): Promise<AuthMessageResponse> {
  return requestJson("/api/v1/auth/verify-email", AuthMessageSchema, {
    method: "POST",
    body: JSON.stringify({ token }),
  });
}

export async function resendVerificationEmail(
  email: string,
  organization_id?: string
): Promise<AuthMessageResponse> {
  return requestJson("/api/v1/auth/resend-verification", AuthMessageSchema, {
    method: "POST",
    body: JSON.stringify({ email, organization_id }),
  });
}

export async function requestPasswordReset(
  email: string,
  organization_id?: string
): Promise<AuthMessageResponse> {
  return requestJson("/api/v1/auth/password-reset/request", AuthMessageSchema, {
    method: "POST",
    body: JSON.stringify({ email, organization_id }),
  });
}

export async function confirmPasswordReset(
  token: string,
  new_password: string
): Promise<AuthMessageResponse> {
  return requestJson("/api/v1/auth/password-reset/confirm", AuthMessageSchema, {
    method: "POST",
    body: JSON.stringify({ token, new_password }),
  });
}

export async function logoutSession(): Promise<void> {
  try {
    await authenticatedFetch("/api/v1/auth/logout", { method: "POST" }, false);
  } finally {
    clearStoredTokens();
  }
}

export async function fetchCurrentPrincipal(): Promise<AuthenticatedPrincipal> {
  return requestJson("/api/v1/auth/me", AuthenticatedPrincipalSchema, { method: "GET" }, true);
}

export async function updateCurrentProfile(full_name: string): Promise<AuthenticatedPrincipal> {
  return requestJson(
    "/api/v1/auth/me",
    AuthenticatedPrincipalSchema,
    { method: "PATCH", body: JSON.stringify({ full_name }) },
    true
  );
}

export async function switchOrganization(organization_id: string, password?: string): Promise<TokenResponse> {
  const data = await requestJson(
    "/api/v1/auth/switch-organization",
    TokenResponseSchema,
    { method: "POST", body: JSON.stringify({ organization_id, ...(password ? { password } : {}) }) },
    true
  );
  saveStoredTokens(data);
  return data;
}

export async function listUserSessions(): Promise<UserSessionInfo[]> {
  return requestJson("/api/v1/auth/sessions", z.array(UserSessionSchema), { method: "GET" }, true);
}

export async function revokeUserSession(sessionId: string): Promise<void> {
  await requestVoid(`/api/v1/auth/sessions/${encodeURIComponent(sessionId)}`, {
    method: "DELETE",
  });
}

export async function revokeAllUserSessions(): Promise<AuthMessageResponse> {
  const resp = await requestJson(
    "/api/v1/auth/sessions/revoke-all",
    AuthMessageSchema,
    { method: "POST" },
    true
  );
  clearStoredTokens();
  return resp;
}

export async function listOidcProviders(): Promise<OIDCProviderInfo[]> {
  return requestJson("/api/v1/auth/oidc/providers", z.array(OIDCProviderSchema), {
    method: "GET",
  });
}

export async function createOrganization(input: {
  name: string;
  slug: string;
  data_region?: string;
}): Promise<TokenResponse> {
  const data = await requestJson(
    "/api/v1/organizations",
    TokenResponseSchema,
    { method: "POST", body: JSON.stringify(input) },
    true
  );
  saveStoredTokens(data);
  return data;
}

export async function fetchCurrentOrganization(): Promise<OrganizationInfo> {
  return requestJson("/api/v1/organizations/current", OrganizationSchema, { method: "GET" }, true);
}

export async function updateCurrentOrganization(input: {
  name?: string;
  data_region?: string;
  settings_json?: Record<string, unknown>;
}): Promise<OrganizationInfo> {
  return requestJson(
    "/api/v1/organizations/current",
    OrganizationSchema,
    { method: "PATCH", body: JSON.stringify(input) },
    true
  );
}

export async function listOrganizationMembers(): Promise<OrganizationMemberInfo[]> {
  return requestJson(
    "/api/v1/organizations/members",
    z.array(OrganizationMemberSchema),
    { method: "GET" },
    true
  );
}

export async function assignMemberRole(
  memberId: string,
  role: string
): Promise<OrganizationMemberInfo> {
  return requestJson(
    `/api/v1/organizations/members/${encodeURIComponent(memberId)}/role`,
    OrganizationMemberSchema,
    { method: "PATCH", body: JSON.stringify({ role }) },
    true
  );
}

export async function removeOrganizationMember(memberId: string): Promise<void> {
  await requestVoid(`/api/v1/organizations/members/${encodeURIComponent(memberId)}`, {
    method: "DELETE",
  });
}

export async function inviteOrganizationMember(input: {
  email: string;
  role: string;
}): Promise<InvitationInfo> {
  return requestJson(
    "/api/v1/organizations/invitations",
    InvitationSchema,
    { method: "POST", body: JSON.stringify(input) },
    true
  );
}

export async function listOrganizationInvitations(): Promise<InvitationInfo[]> {
  return requestJson(
    "/api/v1/organizations/invitations",
    z.array(InvitationSchema),
    { method: "GET" },
    true
  );
}

export async function revokeOrganizationInvitation(invitationId: string): Promise<void> {
  await requestVoid(`/api/v1/organizations/invitations/${encodeURIComponent(invitationId)}`, {
    method: "DELETE",
  });
}

export async function acceptOrganizationInvitation(input: {
  token: string;
  full_name: string;
  password: string;
}): Promise<TokenResponse> {
  const data = await requestJson(
    "/api/v1/organizations/invitations/accept",
    TokenResponseSchema,
    { method: "POST", body: JSON.stringify(input) },
    false
  );
  saveStoredTokens(data);
  return data;
}

export async function listWorkspaces(): Promise<WorkspaceInfo[]> {
  return requestJson("/api/v1/workspaces", z.array(WorkspaceSchema), { method: "GET" }, true);
}

export async function createWorkspace(input: {
  name: string;
  company_name?: string;
  industry_sector?: string;
}): Promise<WorkspaceInfo> {
  return requestJson(
    "/api/v1/workspaces",
    WorkspaceSchema,
    { method: "POST", body: JSON.stringify(input) },
    true
  );
}

export async function listWorkspaceArtifacts(workspaceId: string): Promise<ArtifactSummaryInfo[]> {
  return requestJson(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/artifacts`,
    z.array(ArtifactSummarySchema),
    { method: "GET" },
    true
  );
}

export async function listWorkspaceShares(workspaceId: string): Promise<WorkspaceShareInfo[]> {
  return requestJson(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/shares`,
    z.array(WorkspaceShareSchema),
    { method: "GET" },
    true
  );
}

export async function shareWorkspace(
  workspaceId: string,
  input: {
    shared_with_user_id: string;
    artifact_id?: string | null;
    access_level: "view" | "review" | "edit";
  }
): Promise<WorkspaceShareInfo> {
  return requestJson(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/shares`,
    WorkspaceShareSchema,
    { method: "POST", body: JSON.stringify(input) },
    true
  );
}

export async function revokeWorkspaceShare(workspaceId: string, shareId: string): Promise<void> {
  await requestVoid(
    `/api/v1/workspaces/${encodeURIComponent(workspaceId)}/shares/${encodeURIComponent(shareId)}`,
    { method: "DELETE" }
  );
}

export async function fetchAuditLogs(limit = 30): Promise<AuditLogInfo[]> {
  return requestJson(
    `/api/v1/organizations/audit-logs?limit=${limit}`,
    z.array(AuditLogSchema),
    { method: "GET" },
    true
  );
}
