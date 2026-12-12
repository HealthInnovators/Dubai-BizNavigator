"""Integration tests for JWT auth, email verification, refresh rotation, reset, sessions, and OIDC."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.core.config import Settings
from app.core.oidc import OIDCProviderConfig
from app.core.security import create_access_token
from app.main import create_app
from app.models.identity import AuditLog


async def test_email_verification_required_and_single_use_enforcement(
    test_settings: Settings,
) -> None:
    """Verify EMAIL_VERIFICATION_REQUIRED blocks login until single-use token verification."""
    strict_settings = test_settings.model_copy(
        update={
            "EMAIL_VERIFICATION_REQUIRED": True,
            "EXPOSE_AUTH_DEBUG_TOKENS": True,
        }
    )
    app = create_app(strict_settings)
    slug = f"verify-{uuid.uuid4().hex[:8]}"
    email = f"founder@{slug}.ae"
    password = "StrongPassword123!"

    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            reg = await client.post(
                "/api/v1/auth/register",
                json={
                    "organization_name": "Verify Test LLC",
                    "organization_slug": slug,
                    "email": email,
                    "password": password,
                    "full_name": "Nadia Founder",
                },
            )
            assert reg.status_code == 201
            reg_data = reg.json()
            assert reg_data["email_verified"] is False
            token_1 = reg_data["verification_debug_token"]
            assert token_1

            # Login before verifying email must fail with 401
            blocked_login = await client.post(
                "/api/v1/auth/login",
                json={"email": email, "password": password},
            )
            assert blocked_login.status_code == 401

            # Resend creates a fresh token (invalidating token_1)
            resend = await client.post(
                "/api/v1/auth/resend-verification",
                json={"email": email},
            )
            assert resend.status_code == 200
            token_2 = resend.json()["debug_token"]
            assert token_2 and token_2 != token_1

            # Old token_1 is invalidated
            stale = await client.post("/api/v1/auth/verify-email", json={"token": token_1})
            assert stale.status_code == 401

            # Redeem token_2 succeeds
            verified = await client.post("/api/v1/auth/verify-email", json={"token": token_2})
            assert verified.status_code == 200

            # Single-use token_2 cannot be replayed
            replay = await client.post("/api/v1/auth/verify-email", json={"token": token_2})
            assert replay.status_code == 401

            # Login succeeds after verification
            ok_login = await client.post(
                "/api/v1/auth/login",
                json={"email": email, "password": password},
            )
            assert ok_login.status_code == 200
            assert ok_login.json()["email_verified"] is True


async def test_expired_jwt_rejected_and_refresh_reuse_revokes_all_sessions(
    test_settings: Settings,
) -> None:
    """Verify expired access JWTs return 401 and refresh replay kills all user sessions."""
    app = create_app(test_settings)
    slug = f"refresh-{uuid.uuid4().hex[:8]}"
    email = f"admin@{slug}.ae"
    password = "StrongPassword123!"

    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            reg = await client.post(
                "/api/v1/auth/register",
                json={
                    "organization_name": "Refresh Security Corp",
                    "organization_slug": slug,
                    "email": email,
                    "password": password,
                    "full_name": "Omar Admin",
                },
            )
            assert reg.status_code == 201
            reg_body = reg.json()
            tenant_id = reg_body["tenant_id"]
            user_id = reg_body["user_id"]
            refresh_1 = reg_body["refresh_token"]

            # Expired access token must be rejected with 401
            expired_jwt = create_access_token(
                subject=user_id,
                tenant_id=tenant_id,
                role="organization_admin",
                jti=uuid.uuid4().hex,
                settings=test_settings,
                expires_delta=timedelta(seconds=-30),
            )
            expired_resp = await client.get(
                "/api/v1/auth/me",
                headers={"Authorization": f"Bearer {expired_jwt}"},
            )
            assert expired_resp.status_code == 401

            # Rotate refresh_1 -> access_2 / refresh_2
            rot = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_1})
            assert rot.status_code == 200
            rot_body = rot.json()
            access_2 = rot_body["access_token"]
            refresh_2 = rot_body["refresh_token"]
            assert refresh_2 != refresh_1

            # New access_2 works
            ok_me = await client.get(
                "/api/v1/auth/me",
                headers={"Authorization": f"Bearer {access_2}"},
            )
            assert ok_me.status_code == 200

            # Attacker replays already-consumed refresh_1 -> reuse detected!
            replay = await client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_1})
            assert replay.status_code == 401

            # Legitimate access_2 and refresh_2 must now BOTH be revoked
            revoked_me = await client.get(
                "/api/v1/auth/me",
                headers={"Authorization": f"Bearer {access_2}"},
            )
            assert revoked_me.status_code == 401

            revoked_ref = await client.post(
                "/api/v1/auth/refresh", json={"refresh_token": refresh_2}
            )
            assert revoked_ref.status_code == 401

        # Verify immutable audit log recorded reuse detection under tenant RLS
        async with app.state.container.database.tenant_session(uuid.UUID(tenant_id)) as sess:
            actions = (
                (await sess.execute(select(AuditLog.action).where(AuditLog.tenant_id == tenant_id)))
                .scalars()
                .all()
            )
            assert "refresh_token_reuse_detected" in actions


async def test_password_reset_and_session_revocation(test_settings: Settings) -> None:
    """Verify password reset kills old tokens and individual/global session revocation works."""
    debug_settings = test_settings.model_copy(update={"EXPOSE_AUTH_DEBUG_TOKENS": True})
    app = create_app(debug_settings)
    slug = f"reset-{uuid.uuid4().hex[:8]}"
    email = f"user@{slug}.ae"
    pw1 = "InitialPassword123!"
    pw2 = "RotatedPassword456!"

    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            reg = await client.post(
                "/api/v1/auth/register",
                json={
                    "organization_name": "Reset Corp",
                    "organization_slug": slug,
                    "email": email,
                    "password": pw1,
                    "full_name": "Tariq Reset",
                },
            )
            assert reg.status_code == 201
            token_a = reg.json()["access_token"]

            login_b = await client.post(
                "/api/v1/auth/login",
                json={"email": email, "password": pw1},
            )
            assert login_b.status_code == 200
            token_b = login_b.json()["access_token"]

            # List sessions from Session A and revoke Session B specifically
            sessions = (
                await client.get(
                    "/api/v1/auth/sessions",
                    headers={"Authorization": f"Bearer {token_a}"},
                )
            ).json()
            assert len(sessions) == 2
            other = next(s for s in sessions if not s["is_current"])
            del_resp = await client.delete(
                f"/api/v1/auth/sessions/{other['id']}",
                headers={"Authorization": f"Bearer {token_a}"},
            )
            assert del_resp.status_code == 204

            # Session B is rejected; Session A remains valid
            assert (
                await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token_b}"})
            ).status_code == 401
            assert (
                await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token_a}"})
            ).status_code == 200

            # Complete password reset -> revokes Session A as well
            req_reset = await client.post(
                "/api/v1/auth/password-reset/request", json={"email": email}
            )
            assert req_reset.status_code == 200
            reset_tok = req_reset.json()["debug_token"]
            assert reset_tok

            conf = await client.post(
                "/api/v1/auth/password-reset/confirm",
                json={"token": reset_tok, "new_password": pw2},
            )
            assert conf.status_code == 200

            # Old Session A is now revoked and old password fails
            assert (
                await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token_a}"})
            ).status_code == 401
            assert (
                await client.post("/api/v1/auth/login", json={"email": email, "password": pw1})
            ).status_code == 401

            # New password logs in cleanly
            ok_new = await client.post(
                "/api/v1/auth/login",
                json={"email": email, "password": pw2},
            )
            assert ok_new.status_code == 200
            token_c = ok_new.json()["access_token"]

            # Revoke-all terminates Session C immediately
            rev_all = await client.post(
                "/api/v1/auth/sessions/revoke-all",
                headers={"Authorization": f"Bearer {token_c}"},
            )
            assert rev_all.status_code == 200
            assert (
                await client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token_c}"})
            ).status_code == 401


async def test_oidc_signed_id_token_onboarding_and_relogin(test_settings: Settings) -> None:
    """Verify extensible OIDC provider RS256 ID token validation and idempotent tenant login."""
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_pem = (
        private_key.public_key()
        .public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )
        .decode("utf-8")
    )
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )

    app = create_app(test_settings)
    slug = f"sso-{uuid.uuid4().hex[:8]}"
    provider_name = f"corp-sso-{uuid.uuid4().hex[:6]}"
    issuer = "https://idp.example.ae"
    client_id = "dbn-web-client"
    email = f"sso.founder@{slug}.ae"
    sub = f"oidc-sub-{uuid.uuid4().hex}"

    async with app.router.lifespan_context(app):
        app.state.container.oidc_verifier.register_provider(
            OIDCProviderConfig(
                name=provider_name,
                display_name="Corporate UAE Pass / OIDC",
                issuer=issuer,
                client_id=client_id,
                public_key_pem=public_pem,
                algorithms=["RS256"],
            )
        )
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            providers_resp = await client.get("/api/v1/auth/oidc/providers")
            assert providers_resp.status_code == 200
            assert any(p["name"] == provider_name for p in providers_resp.json())

            now = datetime.now(UTC)
            id_token = jwt.encode(
                {
                    "iss": issuer,
                    "aud": client_id,
                    "sub": sub,
                    "email": email,
                    "email_verified": True,
                    "name": "Zayed SSO",
                    "iat": int(now.timestamp()),
                    "exp": int((now + timedelta(minutes=5)).timestamp()),
                },
                private_pem,
                algorithm="RS256",
            )

            first = await client.post(
                f"/api/v1/auth/oidc/{provider_name}/callback",
                json={
                    "id_token": id_token,
                    "organization_name": "SSO Oasis Tech",
                    "organization_slug": slug,
                },
            )
            assert first.status_code == 200
            first_data = first.json()
            assert first_data["email_verified"] is True

            # Second login maps back into the same tenant rather than creating a second org
            second = await client.post(
                f"/api/v1/auth/oidc/{provider_name}/callback",
                json={"id_token": id_token},
            )
            assert second.status_code == 200
            assert second.json()["tenant_id"] == first_data["tenant_id"]
            assert second.json()["user_id"] == first_data["user_id"]

            # Forged audience token must fail 401
            bad_token = jwt.encode(
                {
                    "iss": issuer,
                    "aud": "wrong-client",
                    "sub": sub,
                    "email": email,
                    "exp": int((now + timedelta(minutes=5)).timestamp()),
                },
                private_pem,
                algorithm="RS256",
            )
            rejected = await client.post(
                f"/api/v1/auth/oidc/{provider_name}/callback",
                json={"id_token": bad_token},
            )
            assert rejected.status_code == 401
