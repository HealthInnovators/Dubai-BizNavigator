"""Offline authentication security boundaries; synthetic identities and mocked SQL only."""

import traceback
import uuid
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import jwt
import pytest

from app.core.config import Settings
from app.core.exceptions import AuthenticationError
from app.core.security import AuthContext, decode_access_token
from app.repositories.identity_repo import IdentityRepository

TENANT = uuid.UUID(int=101)
USER = uuid.UUID(int=102)


@asynccontextmanager
async def session(*args):
    yield MagicMock()


async def test_unverified_account_cannot_switch_by_matching_email(monkeypatch):
    from app.api.v1.endpoints import auth
    from app.schemas.auth import SwitchOrganizationRequest

    repo = MagicMock()
    repo.get_user_by_id = AsyncMock(
        return_value=SimpleNamespace(email="synthetic@example.invalid", email_verified=False)
    )
    repo.lookup_memberships_by_email = AsyncMock(return_value=[])
    monkeypatch.setattr(auth, "IdentityRepository", lambda db: repo)
    database = SimpleNamespace(
        tenant_session=session, system_session=MagicMock(side_effect=session)
    )
    container = SimpleNamespace(database=database)
    request = SimpleNamespace(headers={}, client=None)
    with pytest.raises(AuthenticationError):
        await auth.switch_organization(
            SwitchOrganizationRequest(organization_id=uuid.UUID(int=103)),
            request,
            AuthContext(USER, TENANT, "founder", "synthetic-jti"),
            container,
        )
    database.system_session.assert_not_called()


async def test_unverified_oidc_email_cannot_link_account(monkeypatch):
    from app.api.v1.endpoints import auth
    from app.schemas.auth import OIDCCallbackRequest

    repo = MagicMock()
    repo.lookup_oidc_identity = AsyncMock(return_value=None)
    repo.lookup_memberships_by_email = AsyncMock()
    monkeypatch.setattr(auth, "IdentityRepository", lambda db: repo)
    claims = SimpleNamespace(
        provider="synthetic",
        subject="subject-1",
        email_verified=False,
        email="synthetic@example.invalid",
    )
    container = SimpleNamespace(
        oidc_verifier=SimpleNamespace(verify_id_token=MagicMock(return_value=claims)),
        database=SimpleNamespace(system_session=session),
    )
    with pytest.raises(AuthenticationError):
        await auth.oidc_callback(
            "synthetic",
            OIDCCallbackRequest(id_token="synthetic-id-token-12345"),
            SimpleNamespace(headers={}, client=None),
            container,
        )
    repo.lookup_memberships_by_email.assert_not_awaited()
    repo.link_oidc_identity.assert_not_called()


@pytest.mark.parametrize("operation", ["verify", "reset", "refresh"])
async def test_single_use_selection_locks_row(operation):
    db = MagicMock()
    result = MagicMock()
    result.scalar_one_or_none.return_value = None
    db.execute = AsyncMock(return_value=result)
    repo = IdentityRepository(db)
    if operation == "refresh":
        assert (
            await repo.get_session_by_refresh_hash(
                tenant_id=TENANT, refresh_token_hash="synthetic-digest"
            )
            is None
        )
    else:
        with pytest.raises(AuthenticationError):
            if operation == "verify":
                await repo.consume_email_verification_token(
                    tenant_id=TENANT, token_hash="synthetic-digest"
                )
            else:
                await repo.consume_password_reset_token(
                    tenant_id=TENANT,
                    token_hash="synthetic-digest",
                    new_password_hash="synthetic-hash",
                )
    assert db.execute.call_args.args[0]._for_update_arg is not None


def test_invalid_access_claims_do_not_echo_rejected_input():
    cfg = Settings(_env_file=None, ENVIRONMENT="testing")
    now = datetime.now(UTC)
    token = jwt.encode(
        {
            "sub": "SYNTHETIC_INPUT_MARKER",
            "tenant_id": str(TENANT),
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=1)).timestamp()),
        },
        cfg.JWT_SECRET_KEY.get_secret_value(),
        algorithm=cfg.JWT_ALGORITHM,
    )
    with pytest.raises(AuthenticationError) as caught:
        decode_access_token(token, cfg)
    assert "SYNTHETIC_INPUT_MARKER" not in "".join(traceback.format_exception(caught.value))
    assert caught.value.__suppress_context__


def test_oidc_verified_claim_must_be_json_boolean(monkeypatch):
    from app.core.oidc import ConfiguredOIDCVerifier, OIDCProviderConfig

    verifier = ConfiguredOIDCVerifier(Settings(_env_file=None, ENVIRONMENT="testing"))
    verifier.register_provider(
        OIDCProviderConfig(
            name="synthetic",
            display_name="Synthetic",
            issuer="https://issuer.invalid",
            client_id="synthetic",
            public_key_pem="synthetic-test-key",
        )
    )
    monkeypatch.setattr(
        jwt,
        "decode",
        lambda *a, **k: {
            "sub": "s1",
            "email": "synthetic@example.invalid",
            "email_verified": "false",
        },
    )
    assert (
        verifier.verify_id_token(provider_name="synthetic", id_token="synthetic").email_verified
        is False
    )


@pytest.mark.parametrize("mode", ["expired", "missing-exp", "wrong-algorithm"])
def test_access_token_rejection(mode):
    cfg = Settings(_env_file=None, ENVIRONMENT="testing")
    now = int(datetime.now(UTC).timestamp())
    claims = {
        "sub": str(USER),
        "tenant_id": str(TENANT),
        "jti": "synthetic-jti",
        "iat": now,
        "exp": now + 60,
    }
    if mode == "expired":
        claims["exp"] = now - 1
    if mode == "missing-exp":
        del claims["exp"]
    token = jwt.encode(
        claims,
        cfg.JWT_SECRET_KEY.get_secret_value(),
        algorithm="HS512" if mode == "wrong-algorithm" else cfg.JWT_ALGORITHM,
    )
    with pytest.raises(AuthenticationError):
        decode_access_token(token, cfg)


@pytest.mark.parametrize("email_verified", [False, True])
async def test_unverified_response_does_not_list_foreign_organizations(email_verified):
    from app.api.v1.endpoints.auth import _issue_session_and_tokens
    from app.repositories.identity_repo import MembershipLookup

    repo = MagicMock()
    repo.create_user_session = AsyncMock()
    memberships = [
        MembershipLookup(
            tenant_id=t,
            user_id=USER,
            org_name="Synthetic",
            org_slug="synthetic",
            role_name="founder",
            is_active=True,
        )
        for t in [TENANT, uuid.UUID(int=900)]
    ]
    response = await _issue_session_and_tokens(
        repo=repo,
        container=SimpleNamespace(settings=Settings(_env_file=None, ENVIRONMENT="testing")),
        tenant_id=TENANT,
        user_id=USER,
        role_name="founder",
        email_verified=email_verified,
        memberships=memberships,
        user_agent=None,
        ip_address=None,
    )
    assert [m.organization_id for m in response.organizations] == [TENANT]


@pytest.mark.parametrize("operation", ["verify", "reset"])
@pytest.mark.parametrize("state", ["used", "expired"])
async def test_redeemed_or_expired_tokens_do_not_update_user(operation, state):
    db = MagicMock()
    result = MagicMock()
    result.scalar_one_or_none.return_value = SimpleNamespace(
        used_at=datetime.now(UTC) if state == "used" else None,
        expires_at=datetime.now(UTC) + timedelta(minutes=-1 if state == "expired" else 1),
    )
    db.execute = AsyncMock(return_value=result)
    repo = IdentityRepository(db)
    with pytest.raises(AuthenticationError):
        if operation == "verify":
            await repo.consume_email_verification_token(tenant_id=TENANT, token_hash="synthetic")
        else:
            await repo.consume_password_reset_token(
                tenant_id=TENANT, token_hash="synthetic", new_password_hash="synthetic"
            )
    assert db.execute.await_count == 1
    db.flush.assert_not_called()


async def test_auth_dependency_uses_current_database_role_and_strict_verification(monkeypatch):
    from fastapi.security import HTTPAuthorizationCredentials

    from app.api import deps
    from app.core.security import create_access_token

    cfg = Settings(_env_file=None, ENVIRONMENT="testing", EMAIL_VERIFICATION_REQUIRED=True)
    repo = MagicMock()
    repo.resolve_active_session_role = AsyncMock(return_value="read_only_auditor")
    monkeypatch.setattr(deps, "IdentityRepository", lambda s: repo)
    token = create_access_token(
        subject=str(USER),
        tenant_id=str(TENANT),
        role="platform_admin",
        jti="synthetic-jti",
        settings=cfg,
    )
    context = await deps.get_auth_context(
        HTTPAuthorizationCredentials(scheme="Bearer", credentials=token),
        SimpleNamespace(settings=cfg, database=SimpleNamespace(tenant_session=session)),
    )
    assert context.role == "read_only_auditor"
    assert repo.resolve_active_session_role.await_args.kwargs["require_email_verified"] is True


async def test_local_rate_limit_and_peer_isolation():
    from app.core.auth_rate_limit import AuthRateLimiter
    from app.core.exceptions import BizNavigatorError

    limiter = AuthRateLimiter(
        Settings(_env_file=None, ENVIRONMENT="testing", RATE_LIMIT_REQUESTS_PER_MINUTE=1)
    )
    await limiter.check("synthetic-peer-a")
    with pytest.raises(BizNavigatorError) as caught:
        await limiter.check("synthetic-peer-a")
    assert caught.value.status_code == 429
    await limiter.check("synthetic-peer-b")


async def test_deployment_rate_limit_failure_is_closed_and_sanitized():
    from app.core.auth_rate_limit import AuthRateLimiter
    from app.core.config import Environment
    from app.core.exceptions import ExternalServiceError

    limiter = AuthRateLimiter(
        Settings(_env_file=None, ENVIRONMENT="testing").model_copy(
            update={"ENVIRONMENT": Environment.PRODUCTION}
        )
    )
    limiter._redis = SimpleNamespace(
        eval=AsyncMock(side_effect=RuntimeError("SYNTHETIC_PRIVATE_REDIS"))
    )
    with pytest.raises(ExternalServiceError) as caught:
        await limiter.check("synthetic-peer")
    assert caught.value.status_code == 503 and not limiter._local
    assert "SYNTHETIC_PRIVATE_REDIS" not in "".join(traceback.format_exception(caught.value))


async def test_deployment_limiter_atomic_script_hashes_peer():
    from app.core.auth_rate_limit import AuthRateLimiter
    from app.core.config import Environment

    limiter = AuthRateLimiter(
        Settings(_env_file=None, ENVIRONMENT="testing").model_copy(
            update={"ENVIRONMENT": Environment.STAGING}
        )
    )
    limiter._redis = SimpleNamespace(eval=AsyncMock(return_value=1))
    await limiter.check("synthetic-private-peer")
    script, n, key = limiter._redis.eval.call_args.args
    assert "INCR" in script and "EXPIRE" in script and n == 1
    assert "synthetic-private-peer" not in key


async def test_request_validation_response_does_not_echo_password():
    from httpx import ASGITransport, AsyncClient

    from app.api.deps import enforce_auth_rate_limit, get_container
    from app.main import create_app

    app = create_app(Settings(_env_file=None, ENVIRONMENT="testing", LANGFUSE_ENABLED=False))

    async def no_limit():
        return None

    app.dependency_overrides[enforce_auth_rate_limit] = no_limit
    app.dependency_overrides[get_container] = lambda: SimpleNamespace(settings=app.state.settings)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.post(
            "/api/v1/auth/register",
            json={
                "email": "synthetic@example.invalid",
                "password": "SYNTHETIC_PRIVATE_PASSWORD",
                "full_name": "S",
                "role": "platform_admin",
            },
        )
    assert response.status_code == 422
    assert "SYNTHETIC_PRIVATE_PASSWORD" not in response.text
    assert "platform_admin" not in response.text


@pytest.mark.parametrize(
    "target_state",
    ["valid", "revoked", "changed_email", "unverified", "missing_password", "wrong_password"],
)
async def test_verified_organization_switch_revalidates_target(monkeypatch, target_state):
    from app.api.v1.endpoints import auth
    from app.repositories.identity_repo import MembershipLookup
    from app.schemas.auth import SwitchOrganizationRequest

    target = uuid.UUID(int=103)
    monkeypatch.setattr(
        auth, "verify_password", lambda value, encoded: target_state != "wrong_password"
    )
    repo = MagicMock()
    repo.get_user_by_id = AsyncMock(
        return_value=SimpleNamespace(email="synthetic@example.invalid", email_verified=True)
    )
    repo.lookup_memberships_by_email = AsyncMock(
        return_value=[
            MembershipLookup(
                tenant_id=target,
                user_id=USER,
                org_name="Synthetic",
                org_slug="synthetic",
                role_name="founder",
                is_active=True,
            )
        ]
    )
    user = SimpleNamespace(
        id=USER,
        password_hash="SYNTHETIC_HASH",
        email="changed@example.invalid"
        if target_state == "changed_email"
        else "synthetic@example.invalid",
        email_verified=target_state != "unverified",
    )
    repo.get_user_with_role = AsyncMock(
        return_value=None if target_state == "revoked" else (user, "read_only_auditor")
    )
    repo.record_audit_log = AsyncMock()
    issued = AsyncMock(return_value=object())
    monkeypatch.setattr(auth, "_issue_session_and_tokens", issued)
    monkeypatch.setattr(auth, "IdentityRepository", lambda db: repo)
    tenants = []

    @asynccontextmanager
    async def tenant(t):
        tenants.append(t)
        yield MagicMock()

    container = SimpleNamespace(
        database=SimpleNamespace(tenant_session=tenant, system_session=session)
    )
    args = (
        SwitchOrganizationRequest(
            organization_id=target,
            password=None if target_state == "missing_password" else "SYNTHETIC_TARGET_PASSWORD",
        ),
        SimpleNamespace(headers={}, client=None),
        AuthContext(USER, TENANT, "platform_admin", "synthetic-jti"),
        container,
    )
    if target_state == "valid":
        await auth.switch_organization(*args)
        assert issued.await_args.kwargs["tenant_id"] == target
        assert issued.await_args.kwargs["role_name"] == "read_only_auditor"
        assert tenants == [TENANT, target]
    else:
        with pytest.raises(AuthenticationError):
            await auth.switch_organization(*args)
        issued.assert_not_awaited()


@pytest.mark.parametrize("verified", [None, False, "false", 0])
def test_oidc_email_claim_types_are_not_truthy(monkeypatch, verified):
    from app.core.oidc import ConfiguredOIDCVerifier, OIDCProviderConfig

    verifier = ConfiguredOIDCVerifier(Settings(_env_file=None, ENVIRONMENT="testing"))
    verifier.register_provider(
        OIDCProviderConfig(
            name="synthetic",
            display_name="Synthetic",
            issuer="https://issuer.invalid",
            client_id="synthetic",
            public_key_pem="synthetic-key",
        )
    )
    monkeypatch.setattr(
        jwt,
        "decode",
        lambda *a, **k: {
            "sub": "s1",
            "email": "synthetic@example.invalid",
            "email_verified": verified,
        },
    )
    assert (
        verifier.verify_id_token(provider_name="synthetic", id_token="synthetic").email_verified
        is False
    )


async def test_existing_oidc_subject_is_preserved_without_email_linking(monkeypatch):
    from app.api.v1.endpoints import auth
    from app.schemas.auth import OIDCCallbackRequest

    repo = MagicMock()
    repo.lookup_oidc_identity = AsyncMock(
        return_value=SimpleNamespace(tenant_id=TENANT, user_id=USER)
    )
    repo.lookup_memberships_by_email = AsyncMock()
    user = SimpleNamespace(id=USER, email="old@example.invalid", email_verified=True)
    repo.get_user_with_role = AsyncMock(return_value=(user, "founder"))
    repo.link_oidc_identity = AsyncMock()
    repo.mark_email_verified_for_tenant = AsyncMock()
    repo.record_audit_log = AsyncMock()
    monkeypatch.setattr(auth, "IdentityRepository", lambda db: repo)
    issued = AsyncMock(return_value=object())
    monkeypatch.setattr(auth, "_issue_session_and_tokens", issued)
    claims = SimpleNamespace(
        provider="synthetic",
        subject="bound-subject",
        email="new@example.invalid",
        email_verified=False,
        raw_claims={},
    )
    container = SimpleNamespace(
        database=SimpleNamespace(system_session=session, tenant_session=session),
        oidc_verifier=SimpleNamespace(verify_id_token=MagicMock(return_value=claims)),
    )
    await auth.oidc_callback(
        "synthetic",
        OIDCCallbackRequest(id_token="synthetic-id-token-12345"),
        SimpleNamespace(headers={}, client=None),
        container,
    )
    repo.lookup_memberships_by_email.assert_not_awaited()
    repo.mark_email_verified_for_tenant.assert_not_awaited()
    assert issued.await_args.kwargs["user_id"] == USER


@pytest.mark.parametrize("operation", ["verify", "reset"])
async def test_successful_single_use_consumption_and_replay(operation):
    token = SimpleNamespace(
        user_id=USER,
        email="synthetic@example.invalid",
        used_at=None,
        expires_at=datetime.now(UTC) + timedelta(minutes=1),
    )
    user = SimpleNamespace(
        id=USER,
        email=token.email,
        is_active=True,
        email_verified=False,
        email_verified_at=None,
        password_hash="SYNTHETIC_OLD",
    )
    db = MagicMock()
    db.flush = AsyncMock()

    async def execute(stmt):
        result = MagicMock()
        text = str(stmt)
        result.scalar_one_or_none.return_value = token if "_tokens" in text else user
        result.scalars.return_value.all.return_value = []
        return result

    db.execute = AsyncMock(side_effect=execute)
    repo = IdentityRepository(db)

    async def consume():
        if operation == "verify":
            return await repo.consume_email_verification_token(
                tenant_id=TENANT, token_hash="synthetic"
            )
        return await repo.consume_password_reset_token(
            tenant_id=TENANT, token_hash="synthetic", new_password_hash="SYNTHETIC_NEW"
        )

    await consume()
    assert token.used_at and user.email_verified
    if operation == "reset":
        assert user.password_hash == "SYNTHETIC_NEW"
    with pytest.raises(AuthenticationError):
        await consume()


@pytest.mark.parametrize("fault", ["wrong_email", "disabled", "flush_failure"])
async def test_reset_binding_and_write_failure_propagate(fault):
    token = SimpleNamespace(
        user_id=USER,
        email="synthetic@example.invalid",
        used_at=None,
        expires_at=datetime.now(UTC) + timedelta(minutes=1),
    )
    user = SimpleNamespace(
        id=USER,
        email="other@example.invalid" if fault == "wrong_email" else token.email,
        is_active=fault != "disabled",
        email_verified=False,
        email_verified_at=None,
        password_hash="SYNTHETIC_OLD",
    )
    db = MagicMock()
    db.flush = AsyncMock(
        side_effect=RuntimeError("SYNTHETIC_WRITE_FAILURE") if fault == "flush_failure" else None
    )

    async def execute(stmt):
        result = MagicMock()
        result.scalar_one_or_none.return_value = (
            token if "password_reset_tokens" in str(stmt) else user
        )
        result.scalars.return_value.all.return_value = []
        return result

    db.execute = AsyncMock(side_effect=execute)
    with pytest.raises(RuntimeError if fault == "flush_failure" else AuthenticationError):
        await IdentityRepository(db).consume_password_reset_token(
            tenant_id=TENANT, token_hash="synthetic", new_password_hash="SYNTHETIC_NEW"
        )
    if fault != "flush_failure":
        assert token.used_at is None and user.password_hash == "SYNTHETIC_OLD"


@pytest.mark.parametrize("fault", ["issuer", "audience", "expired", "valid"])
def test_oidc_signature_issuer_audience_and_expiry_offline(fault):
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric import rsa

    from app.core.oidc import ConfiguredOIDCVerifier, OIDCProviderConfig

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public = (
        key.public_key()
        .public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
        .decode()
    )
    verifier = ConfiguredOIDCVerifier(Settings(_env_file=None, ENVIRONMENT="testing"))
    verifier.register_provider(
        OIDCProviderConfig(
            name="synthetic",
            display_name="Synthetic",
            issuer="https://issuer.invalid",
            client_id="synthetic-audience",
            public_key_pem=public,
        )
    )
    claims = {
        "iss": "https://other.invalid" if fault == "issuer" else "https://issuer.invalid",
        "aud": "other-audience" if fault == "audience" else "synthetic-audience",
        "sub": "synthetic-subject",
        "email": "synthetic@example.invalid",
        "email_verified": True,
        "exp": int(datetime.now(UTC).timestamp()) + (-5 if fault == "expired" else 60),
    }
    token = jwt.encode(claims, key, algorithm="RS256")
    if fault == "valid":
        assert (
            verifier.verify_id_token(provider_name="synthetic", id_token=token).subject
            == "synthetic-subject"
        )
    else:
        with pytest.raises(AuthenticationError):
            verifier.verify_id_token(provider_name="synthetic", id_token=token)


@pytest.mark.parametrize(
    "email", ["invalid", "bad\r\nBcc:synthetic@example.invalid", "Name <synthetic@example.invalid>"]
)
def test_registration_rejects_malformed_email_before_account_creation(email):
    from pydantic import ValidationError

    from app.schemas.auth import RegisterOrganizationRequest

    with pytest.raises(ValidationError):
        RegisterOrganizationRequest(
            email=email, password="SYNTHETIC_PASSWORD_ONLY", full_name="Synthetic User"
        )


def test_email_normalization_preserves_existing_lowercase_policy():
    from app.schemas.auth import PasswordResetRequest

    assert (
        PasswordResetRequest(email=" Synthetic@Example.Invalid ").email
        == "synthetic@example.invalid"
    )


@pytest.mark.parametrize("exists", [False, True])
async def test_password_reset_request_is_generic_when_delivery_unavailable(monkeypatch, exists):
    from app.api.v1.endpoints import auth
    from app.integrations.email import UnavailableEmailDelivery
    from app.repositories.identity_repo import MembershipLookup
    from app.schemas.auth import PasswordResetRequest

    repo = MagicMock()
    repo.lookup_memberships_by_email = AsyncMock(
        return_value=[
            MembershipLookup(
                tenant_id=TENANT,
                user_id=USER,
                org_name="Synthetic",
                org_slug="synthetic",
                role_name="founder",
                is_active=True,
            )
        ]
        if exists
        else []
    )
    repo.create_password_reset_token = AsyncMock(return_value="SYNTHETIC_RESET_ONLY")
    repo.record_audit_log = AsyncMock()
    monkeypatch.setattr(auth, "IdentityRepository", lambda db: repo)
    cfg = Settings(_env_file=None, ENVIRONMENT="testing", EXPOSE_AUTH_DEBUG_TOKENS=False)
    result = await auth.request_password_reset(
        PasswordResetRequest(email="synthetic@example.invalid"),
        SimpleNamespace(
            database=SimpleNamespace(system_session=session, tenant_session=session),
            settings=cfg,
            email_delivery=UnavailableEmailDelivery(),
        ),
    )
    assert (
        result.message
        == "If an eligible account exists, the recovery request will be processed. Email delivery is not guaranteed."
    )
    assert result.debug_token is None


async def test_verified_oidc_email_does_not_silently_attach_existing_account(monkeypatch):
    from app.api.v1.endpoints import auth
    from app.repositories.identity_repo import MembershipLookup
    from app.schemas.auth import OIDCCallbackRequest

    repo = MagicMock()
    repo.lookup_oidc_identity = AsyncMock(return_value=None)
    repo.lookup_memberships_by_email = AsyncMock(
        return_value=[
            MembershipLookup(
                tenant_id=TENANT,
                user_id=USER,
                org_name="Synthetic",
                org_slug="synthetic",
                role_name="founder",
                is_active=True,
            )
        ]
    )
    monkeypatch.setattr(auth, "IdentityRepository", lambda db: repo)
    claims = SimpleNamespace(
        provider="synthetic",
        subject="new-subject",
        email="synthetic@example.invalid",
        email_verified=True,
    )
    container = SimpleNamespace(
        database=SimpleNamespace(system_session=session),
        oidc_verifier=SimpleNamespace(verify_id_token=MagicMock(return_value=claims)),
    )
    with pytest.raises(AuthenticationError):
        await auth.oidc_callback(
            "synthetic",
            OIDCCallbackRequest(id_token="synthetic-id-token-12345"),
            SimpleNamespace(headers={}, client=None),
            container,
        )
    repo.link_oidc_identity.assert_not_called()


@pytest.mark.parametrize("operation", ["verify", "reset"])
async def test_account_token_cannot_mutate_same_email_in_other_organizations(
    monkeypatch, operation
):
    from app.api.v1.endpoints import auth
    from app.schemas.auth import PasswordResetConfirmRequest, VerifyEmailRequest

    repo = MagicMock()
    repo.lookup_email_token = AsyncMock(return_value=SimpleNamespace(tenant_id=TENANT))
    repo.lookup_reset_token = AsyncMock(return_value=SimpleNamespace(tenant_id=TENANT))
    user = SimpleNamespace(id=USER, email="synthetic@example.invalid")
    repo.consume_email_verification_token = AsyncMock(return_value=user)
    repo.consume_password_reset_token = AsyncMock(return_value=(user, 1))
    repo.record_audit_log = AsyncMock()
    monkeypatch.setattr(auth, "IdentityRepository", lambda db: repo)
    monkeypatch.setattr(auth, "hash_password", lambda value: "SYNTHETIC_HASH")
    lookup = MagicMock(side_effect=session)
    container = SimpleNamespace(
        database=SimpleNamespace(system_session=lookup, tenant_session=session)
    )
    if operation == "verify":
        await auth.verify_email(VerifyEmailRequest(token="SYNTHETIC_BOUND_TOKEN"), container)
    else:
        await auth.confirm_password_reset(
            PasswordResetConfirmRequest(
                token="SYNTHETIC_BOUND_TOKEN", new_password="SYNTHETIC_NEW_PASSWORD"
            ),
            container,
        )
    assert lookup.call_count == 1
    repo.lookup_memberships_by_email.assert_not_called()
    repo.sync_password_and_revoke_for_tenant.assert_not_called()
    repo.mark_email_verified_for_tenant.assert_not_called()


def test_internationalized_identity_email_is_not_silently_rewritten():
    from app.schemas.auth import PasswordResetRequest

    value = "Synth\u00e9tic@Ex\u00e4mple.Invalid"
    assert PasswordResetRequest(email=value).email == value.lower()
