export const frontendEnv = {
  apiBaseUrl: (process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000").replace(/\/+$/, ""),
  defaultTenantId: process.env.NEXT_PUBLIC_DEFAULT_TENANT_ID ?? "default-tenant",
} as const;
