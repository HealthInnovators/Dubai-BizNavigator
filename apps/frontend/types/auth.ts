import { z } from "zod";

export const RBAC_ROLES = [
  { value: "platform_admin", label: "Platform Administrator" },
  { value: "organization_admin", label: "Organization Administrator" },
  { value: "founder", label: "Founder" },
  { value: "corporate_expansion_manager", label: "Corporate Expansion Manager" },
  { value: "compliance_advisor", label: "Compliance Advisor" },
  { value: "legal_reviewer", label: "Legal Reviewer" },
  { value: "read_only_auditor", label: "Read-Only Auditor" },
] as const;

export const OrganizationMembershipSummarySchema = z.object({
  organization_id: z.string().uuid(),
  organization_name: z.string(),
  organization_slug: z.string(),
  role: z.string(),
  user_id: z.string().uuid(),
});
export type OrganizationMembershipSummary = z.infer<typeof OrganizationMembershipSummarySchema>;

export const TokenResponseSchema = z.object({
  access_token: z.string(),
  refresh_token: z.string().nullable().optional(),
  token_type: z.string(),
  expires_in: z.number(),
  tenant_id: z.string().uuid(),
  user_id: z.string().uuid(),
  role: z.string(),
  email_verified: z.boolean().default(false),
  organizations: z.array(OrganizationMembershipSummarySchema).default([]),
  verification_debug_token: z.string().nullable().optional(),
});
export type TokenResponse = z.infer<typeof TokenResponseSchema>;

export const AuthenticatedPrincipalSchema = z.object({
  user_id: z.string().uuid(),
  tenant_id: z.string().uuid(),
  role: z.string(),
  session_jti: z.string(),
  email: z.string(),
  full_name: z.string(),
  email_verified: z.boolean(),
  permissions: z.array(z.string()),
  organizations: z.array(OrganizationMembershipSummarySchema).default([]),
});
export type AuthenticatedPrincipal = z.infer<typeof AuthenticatedPrincipalSchema>;

export const AuthMessageSchema = z.object({
  status: z.string(),
  message: z.string(),
  debug_token: z.string().nullable().optional(),
});
export type AuthMessageResponse = z.infer<typeof AuthMessageSchema>;

export const UserSessionSchema = z.object({
  id: z.string().uuid(),
  jti: z.string(),
  created_at: z.string(),
  expires_at: z.string(),
  revoked_at: z.string().nullable().optional(),
  user_agent: z.string().nullable().optional(),
  ip_address: z.string().nullable().optional(),
  is_current: z.boolean(),
});
export type UserSessionInfo = z.infer<typeof UserSessionSchema>;

export const OIDCProviderSchema = z.object({
  name: z.string(),
  display_name: z.string(),
  issuer: z.string(),
  client_id: z.string(),
  authorization_endpoint: z.string().nullable().optional(),
});
export type OIDCProviderInfo = z.infer<typeof OIDCProviderSchema>;

export const OrganizationSchema = z.object({
  id: z.string().uuid(),
  name: z.string(),
  slug: z.string(),
  status: z.string(),
  data_region: z.string(),
  settings_json: z.record(z.unknown()),
  created_at: z.string(),
});
export type OrganizationInfo = z.infer<typeof OrganizationSchema>;

export const OrganizationMemberSchema = z.object({
  member_id: z.string().uuid(),
  user_id: z.string().uuid(),
  email: z.string(),
  full_name: z.string(),
  role: z.string(),
  is_active: z.boolean(),
  email_verified: z.boolean(),
  joined_at: z.string(),
});
export type OrganizationMemberInfo = z.infer<typeof OrganizationMemberSchema>;

export const InvitationSchema = z.object({
  id: z.string().uuid(),
  email: z.string(),
  role: z.string(),
  status: z.string(),
  expires_at: z.string(),
  created_at: z.string(),
  invite_debug_token: z.string().nullable().optional(),
});
export type InvitationInfo = z.infer<typeof InvitationSchema>;

export const WorkspaceSchema = z.object({
  id: z.string().uuid(),
  tenant_id: z.string().uuid(),
  owner_user_id: z.string().uuid(),
  name: z.string(),
  status: z.string(),
  current_gate_state: z.string(),
  created_at: z.string(),
  updated_at: z.string(),
});
export type WorkspaceInfo = z.infer<typeof WorkspaceSchema>;

export const WorkspaceShareSchema = z.object({
  id: z.string().uuid(),
  workspace_id: z.string().uuid(),
  artifact_id: z.string().uuid().nullable().optional(),
  shared_with_user_id: z.string().uuid(),
  recipient_email: z.string(),
  recipient_name: z.string(),
  granted_by_user_id: z.string().uuid(),
  access_level: z.enum(["view", "review", "edit"]),
  expires_at: z.string().nullable().optional(),
  created_at: z.string(),
});
export type WorkspaceShareInfo = z.infer<typeof WorkspaceShareSchema>;

export const ArtifactSummarySchema = z.object({
  id: z.string().uuid(),
  workspace_id: z.string().uuid(),
  artifact_type: z.string(),
  vfs_path: z.string(),
  sha256_checksum: z.string(),
  version: z.number(),
  created_at: z.string(),
});
export type ArtifactSummaryInfo = z.infer<typeof ArtifactSummarySchema>;

export const AuditLogSchema = z.object({
  id: z.string().uuid(),
  actor_user_id: z.string().uuid().nullable().optional(),
  workspace_id: z.string().uuid().nullable().optional(),
  action: z.string(),
  resource_type: z.string(),
  resource_id: z.string(),
  details_redacted: z.record(z.unknown()),
  ip_address: z.string().nullable().optional(),
  created_at: z.string(),
});
export type AuditLogInfo = z.infer<typeof AuditLogSchema>;
