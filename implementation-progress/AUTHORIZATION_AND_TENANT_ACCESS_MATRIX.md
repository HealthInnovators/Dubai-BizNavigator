# Actual authorization/tenant matrix

Generated from unchanged app/core/rbac.py SystemRole, PermissionCode and ROLE_PERMISSIONS. Y is a route capability, not access to all resources/tenants. Active DB session/membership/organization, RLS and resource predicates remain mandatory. JWT role claims are not authoritative.

| Permission | platform_admin | organization_admin | founder | corporate_expansion_manager | compliance_advisor | legal_reviewer | read_only_auditor |
|---|---|---|---|---|---|---|---|
| organization:read | Y | Y | Y | Y | Y | Y | Y |
| organization:update | Y | Y | - | - | - | - | - |
| member:invite | Y | Y | - | - | - | - | - |
| member:assign_role | Y | Y | - | - | - | - | - |
| workspace:create | Y | Y | Y | Y | - | - | - |
| workspace:read | Y | Y | Y | Y | Y | Y | Y |
| workspace:write | Y | Y | Y | Y | - | - | - |
| workspace:share | Y | Y | Y | Y | - | - | - |
| workflow:execute | Y | Y | Y | Y | Y | - | - |
| hitl:approve | Y | Y | Y | Y | - | - | - |
| compliance:review | Y | Y | - | - | Y | - | - |
| legal:review | Y | Y | - | - | - | Y | - |
| audit:read | Y | Y | - | - | Y | Y | Y |
| platform:manage | Y | - | - | - | - | - | - |

| Operation | Additional predicate |
|---|---|
| Organization/member administration | Current tenant; active membership; assignment/rank/serialized last-admin guards |
| Workspace creation | workspace:create and trusted tenant/user |
| Workspace read | Owner, approved org-wide read role or non-expired full share; artifact detail denied |
| Workspace write/share | Owner/admin or sufficient full edit/share grant |
| Artifact listing | Tenant/workspace and selective artifact filters; narrow artifact-only access retained |
| Workflow creation/cancellation | workflow:execute plus workspace edit and job/session identity |
| HITL decision | hitl:approve plus workspace edit/current gate/checkpoint/attestation/locked claim |
| Recovery/SSE/history | workspace:read plus tenant/job/workspace checks; artifact-only state denied |
| Workspace memory | Route capability, current membership, full workspace view/edit, user/governance and SQL filters |
| Personal memory/self-erasure | Own authenticated user/tenant namespace; intentional self-erasure privacy right |
| Generic integration | Trusted tenant/edit; auth-mail proxy and banking submission restricted |
| Global webhook logs | platform:manage; not a tenant data endpoint |

Org-wide read roles: organization_admin, platform_admin, read_only_auditor. Org-wide write roles: organization_admin, platform_admin. Both remain inside the authenticated tenant; no RLS bypass. Current admins intentionally govern tenant memory records under existing policy, never foreign tenants. Native SDK isolation is not proven by this matrix. No dedicated API-key identity model or completed OIDC browser code flow was identified.
