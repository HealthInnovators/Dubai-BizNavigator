"""Regression tests for Fix 11: streaming upload limits, content-type allowlist, PDF/DOCX caps."""

from __future__ import annotations

import io
import uuid
import zipfile
from contextlib import asynccontextmanager
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import ASGITransport, AsyncClient
from pypdf import PdfWriter

from app.core.config import Environment, Settings
from app.core.exceptions import ValidationError
from app.core.rbac import SystemRole
from app.core.security import create_access_token
from app.main import create_app
from app.registration import document_processor


def _mock_db() -> MagicMock:
    db = MagicMock()
    session_obj = MagicMock()

    @asynccontextmanager
    async def _ctx(*_args: object, **_kwargs: object) -> Any:
        yield session_obj

    db.tenant_session = _ctx
    db.system_session = _ctx
    db.ping = AsyncMock(return_value=False)
    db.dispose = AsyncMock()
    return db


def _auth_header(settings: Settings) -> dict[str, str]:
    tok = create_access_token(
        subject=str(uuid.uuid4()),
        tenant_id=str(uuid.uuid4()),
        role=SystemRole.FOUNDER.value,
        jti=uuid.uuid4().hex,
        settings=settings,
    )
    return {"Authorization": f"Bearer {tok}"}


async def test_upload_rejects_disallowed_content_type_and_oversized_stream(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Endpoint enforces content-type allowlist and stops reading once streaming size limit is exceeded."""
    settings = Settings(ENVIRONMENT=Environment.TESTING, LANGFUSE_ENABLED=False, LOG_JSON=False)
    app = create_app(settings)
    mock_repo = MagicMock()
    mock_repo.resolve_active_session_role = AsyncMock(return_value=SystemRole.FOUNDER.value)

    async with app.router.lifespan_context(app):
        app.state.container.database = _mock_db()
        headers = _auth_header(settings)
        ws_id = uuid.uuid4()

        with (
            patch("app.api.deps.IdentityRepository", return_value=mock_repo),
            patch(
                "app.api.v1.endpoints.registration.RegistrationAutomationService.upload_and_extract_document",
                new=AsyncMock(),
            ) as mock_svc,
        ):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                bad_type = await client.post(
                    f"/api/v1/registration/workspaces/{ws_id}/documents",
                    headers=headers,
                    files={"file": ("evil.html", b"<script>alert(1)</script>", "text/html")},
                )
                assert bad_type.status_code == 415
                assert mock_svc.await_count == 0

                # Lower cap temporarily in endpoint module to keep test memory tiny
                monkeypatch.setattr("app.api.v1.endpoints.registration.MAX_UPLOAD_BYTES", 1024)
                monkeypatch.setattr(
                    "app.api.v1.endpoints.registration._UPLOAD_CHUNK_BYTES", 256
                )
                too_large = await client.post(
                    f"/api/v1/registration/workspaces/{ws_id}/documents",
                    headers=headers,
                    files={"file": ("huge.txt", b"A" * 2048, "text/plain")},
                )
                assert too_large.status_code == 413
                assert mock_svc.await_count == 0


def test_pdf_page_cap_rejects_excessive_pages() -> None:
    """_extract_pdf_text / extract_document_text_and_fields rejects PDFs over the page cap."""
    writer = PdfWriter()
    for _ in range(51):
        writer.add_blank_page(width=200, height=200)
    buf = io.BytesIO()
    writer.write(buf)

    with pytest.raises(ValidationError, match="page"):
        document_processor.extract_document_text_and_fields(
            file_name="many_pages.pdf",
            content_type="application/pdf",
            data=buf.getvalue(),
        )


def test_docx_uncompressed_size_cap_blocks_zip_bomb() -> None:
    """_extract_docx_text / extract_document_text_and_fields rejects DOCX zip bombs before parsing."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("word/document.xml", b"X" * (26 * 1024 * 1024))

    with pytest.raises(ValidationError, match="uncompressed"):
        document_processor.extract_document_text_and_fields(
            file_name="bomb.docx",
            content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            data=buf.getvalue(),
        )
