"""Role-Based Access Control (RBAC) catalog, permission matrix, and escalation guards."""

from __future__ import annotations

from enum import StrEnum

from app.core.exceptions import AuthorizationError


class SystemRole(StrEnum):
    """Canonical RBAC roles enforced across organizations and API endpoints."""

    PLATFORM_ADMIN = "platform_admin"
    ORGANIZATION_ADMIN = "organization_admin"
    FOUNDER = "founder"
    CORPORATE_EXPANSION_MANAGER = "corporate_expansion_manager"
    COMPLIANCE_ADVISOR = "compliance_advisor"
    LEGAL_REVIEWER = "legal_reviewer"
    READ_ONLY_AUDITOR = "read_only_auditor"


class PermissionCode(StrEnum):
    """Granular authorization permissions bound deterministically to RBAC roles."""

    ORG_READ = "organization:read"
    ORG_UPDATE = "organization:update"
    MEMBER_INVITE = "member:invite"
    MEMBER_ROLE_ASSIGN = "member:assign_role"
    WORKSPACE_CREATE = "workspace:create"
    WORKSPACE_READ = "workspace:read"
    WORKSPACE_WRITE = "workspace:write"
    WORKSPACE_SHARE = "workspace:share"
    WORKFLOW_EXECUTE = "workflow:execute"
    HITL_APPROVE = "hitl:approve"
    COMPLIANCE_REVIEW = "compliance:review"
    LEGAL_REVIEW = "legal:review"
    AUDIT_READ = "audit:read"
    PLATFORM_MANAGE = "platform:manage"


ROLE_DESCRIPTIONS: dict[SystemRole, str] = {
    SystemRole.PLATFORM_ADMIN: "Platform-wide administrator with global governance access",
    SystemRole.ORGANIZATION_ADMIN: "Organization administrator managing settings, team, and workspaces",
    SystemRole.FOUNDER: "Startup founder owning setup workspaces, HITL approvals, and shares",
    SystemRole.CORPORATE_EXPANSION_MANAGER: (
        "Corporate expansion lead managing market-entry setup and approvals"
    ),
    SystemRole.COMPLIANCE_ADVISOR: "Compliance specialist reviewing AML, KYC, ESR, and tax rules",
    SystemRole.LEGAL_REVIEWER: "Legal counsel reviewing MOA, entity filings, and regulatory text",
    SystemRole.READ_ONLY_AUDITOR: "Read-only internal or external auditor inspecting records and logs",
}

PERMISSION_DESCRIPTIONS: dict[PermissionCode, str] = {
    PermissionCode.ORG_READ: "View organization profile and membership roster",
    PermissionCode.ORG_UPDATE: "Update organization configuration and settings",
    PermissionCode.MEMBER_INVITE: "Invite or revoke organization invitations",
    PermissionCode.MEMBER_ROLE_ASSIGN: "Assign member roles and remove organization members",
    PermissionCode.WORKSPACE_CREATE: "Create new startup expansion workspaces",
    PermissionCode.WORKSPACE_READ: "Read authorized or shared workspaces and artifacts",
    PermissionCode.WORKSPACE_WRITE: "Modify startup profiles and workspace inputs",
    PermissionCode.WORKSPACE_SHARE: "Share workspaces or individual artifacts with teammates",
    PermissionCode.WORKFLOW_EXECUTE: "Launch multi-agent setup and diagnostic workflows",
    PermissionCode.HITL_APPROVE: "Approve or reject Human-in-the-Loop setup decisions",
    PermissionCode.COMPLIANCE_REVIEW: "Review and assess UAE regulatory compliance posture",
    PermissionCode.LEGAL_REVIEW: "Review legal structures and corporate filing packages",
    PermissionCode.AUDIT_READ: "Inspect immutable security and compliance audit logs",
    PermissionCode.PLATFORM_MANAGE: "Perform platform-level administration and grant platform roles",
}

ROLE_PERMISSIONS: dict[SystemRole, frozenset[PermissionCode]] = {
    SystemRole.PLATFORM_ADMIN: frozenset(PermissionCode),
    SystemRole.ORGANIZATION_ADMIN: frozenset(
        p for p in PermissionCode if p != PermissionCode.PLATFORM_MANAGE
    ),
    SystemRole.FOUNDER: frozenset(
        {
            PermissionCode.ORG_READ,
            PermissionCode.WORKSPACE_CREATE,
            PermissionCode.WORKSPACE_READ,
            PermissionCode.WORKSPACE_WRITE,
            PermissionCode.WORKSPACE_SHARE,
            PermissionCode.WORKFLOW_EXECUTE,
            PermissionCode.HITL_APPROVE,
        }
    ),
    SystemRole.CORPORATE_EXPANSION_MANAGER: frozenset(
        {
            PermissionCode.ORG_READ,
            PermissionCode.WORKSPACE_CREATE,
            PermissionCode.WORKSPACE_READ,
            PermissionCode.WORKSPACE_WRITE,
            PermissionCode.WORKSPACE_SHARE,
            PermissionCode.WORKFLOW_EXECUTE,
            PermissionCode.HITL_APPROVE,
        }
    ),
    SystemRole.COMPLIANCE_ADVISOR: frozenset(
        {
            PermissionCode.ORG_READ,
            PermissionCode.WORKSPACE_READ,
            PermissionCode.WORKFLOW_EXECUTE,
            PermissionCode.COMPLIANCE_REVIEW,
            PermissionCode.AUDIT_READ,
        }
    ),
    SystemRole.LEGAL_REVIEWER: frozenset(
        {
            PermissionCode.ORG_READ,
            PermissionCode.WORKSPACE_READ,
            PermissionCode.LEGAL_REVIEW,
            PermissionCode.AUDIT_READ,
        }
    ),
    SystemRole.READ_ONLY_AUDITOR: frozenset(
        {
            PermissionCode.ORG_READ,
            PermissionCode.WORKSPACE_READ,
            PermissionCode.AUDIT_READ,
        }
    ),
}

ROLE_RANK: dict[SystemRole, int] = {
    SystemRole.PLATFORM_ADMIN: 100,
    SystemRole.ORGANIZATION_ADMIN: 80,
    SystemRole.FOUNDER: 60,
    SystemRole.CORPORATE_EXPANSION_MANAGER: 60,
    SystemRole.COMPLIANCE_ADVISOR: 40,
    SystemRole.LEGAL_REVIEWER: 40,
    SystemRole.READ_ONLY_AUDITOR: 20,
}

# Roles allowed to inspect EVERY workspace inside an organization without explicit share
ORG_WIDE_WORKSPACE_READ_ROLES: frozenset[str] = frozenset(
    {
        SystemRole.PLATFORM_ADMIN,
        SystemRole.ORGANIZATION_ADMIN,
        SystemRole.READ_ONLY_AUDITOR,
    }
)

# Roles allowed to modify ANY workspace inside an organization
ORG_WIDE_WORKSPACE_WRITE_ROLES: frozenset[str] = frozenset(
    {
        SystemRole.PLATFORM_ADMIN,
        SystemRole.ORGANIZATION_ADMIN,
    }
)


def parse_system_role(role_name: str) -> SystemRole:
    """Validate and coerce a role string into a known SystemRole."""
    try:
        return SystemRole(role_name.strip())
    except ValueError as exc:
        raise AuthorizationError(f"Unknown RBAC role '{role_name}'.") from exc


def get_permissions_for_role(role_name: str) -> frozenset[PermissionCode]:
    """Return granted permission codes for a role name."""
    role = parse_system_role(role_name)
    return ROLE_PERMISSIONS[role]


def has_permission(role_name: str, permission: PermissionCode) -> bool:
    """Return True if `role_name` grants `permission`."""
    try:
        return permission in get_permissions_for_role(role_name)
    except AuthorizationError:
        return False


def assert_can_assign_role(actor_role: str, target_role: str) -> SystemRole:
    """Enforce RBAC anti-privilege-escalation guard for invitations and role updates."""
    actor = parse_system_role(actor_role)
    target = parse_system_role(target_role)

    if PermissionCode.MEMBER_ROLE_ASSIGN not in ROLE_PERMISSIONS[actor] and (
        PermissionCode.MEMBER_INVITE not in ROLE_PERMISSIONS[actor]
    ):
        raise AuthorizationError("Current role is not permitted to assign or invite roles.")

    if target == SystemRole.PLATFORM_ADMIN and actor != SystemRole.PLATFORM_ADMIN:
        raise AuthorizationError(
            "Privilege escalation denied: only platform administrators may assign platform_admin."
        )

    if ROLE_RANK[target] > ROLE_RANK[actor]:
        raise AuthorizationError(
            f"Privilege escalation denied: '{actor.value}' cannot assign '{target.value}'."
        )
    return target
