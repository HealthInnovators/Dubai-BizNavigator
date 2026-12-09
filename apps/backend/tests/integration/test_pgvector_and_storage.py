"""Integration tests for pgvector regulatory store and S3-compatible object storage."""

from __future__ import annotations

import uuid
from datetime import date
from io import BytesIO

import boto3
import pytest
from botocore.config import Config as BotoConfig
from botocore.stub import Stubber

from app.core.config import Settings
from app.core.exceptions import ValidationError
from app.database.session import DatabaseManager
from app.integrations.storage import S3ObjectStorageService
from app.repositories.vector_store import RegulatoryVectorRepository


async def test_pgvector_regulatory_indexing_and_metadata(
    test_settings: Settings,
) -> None:
    """Verify official regulatory chunk persistence, metadata, and cosine ranking."""
    db = DatabaseManager(test_settings)
    try:
        det_vec = [1.0, 0.0, 0.0] + [0.0] * 1533
        dmcc_vec = [0.0, 1.0, 0.0] + [0.0] * 1533

        async with db.system_session() as sess:
            vrepo = RegulatoryVectorRepository(sess)
            c1 = await vrepo.index_chunk(
                source_authority="Dubai DET",
                jurisdiction="Mainland_DET",
                document_type="licensing_regulation",
                official_source_url="https://dubaidet.gov.ae/en/instant-licence",
                content="DET Instant Licence waives Year 1 Ejari lease requirement.",
                embedding=det_vec,
                publication_date=date(2026, 1, 15),
                effective_date=date(2026, 2, 1),
                version="2026.1",
            )
            await vrepo.index_chunk(
                source_authority="DMCC",
                jurisdiction="FreeZone",
                document_type="freezone_circular",
                official_source_url="https://www.dmcc.ae/free-zone",
                content="DMCC precious metals dealers require goAML registration.",
                embedding=dmcc_vec,
                publication_date=date(2026, 3, 1),
                effective_date=date(2026, 3, 15),
                version="2026.2",
            )

            results = await vrepo.semantic_search(
                query_embedding=det_vec,
                jurisdiction="Mainland_DET",
                limit=2,
            )
            assert len(results) >= 1
            top_chunk, score = results[0]
            assert top_chunk.id == c1.id or top_chunk.source_authority == "Dubai DET"
            assert score > 0.99
            assert top_chunk.official_source_url.startswith("https://dubaidet.gov.ae")
            assert top_chunk.effective_date == date(2026, 2, 1)
    finally:
        await db.dispose()


async def test_s3_object_storage_encryption_presigned_urls_and_tenant_guard(
    test_settings: Settings,
) -> None:
    """Verify AES-256 upload, signed URL expiration, download, and cross-tenant rejection."""
    s3_client = boto3.client(
        "s3",
        endpoint_url="http://localhost:9000",
        region_name="me-central-1",
        aws_access_key_id="minioadmin",
        aws_secret_access_key="minioadmin",
        config=BotoConfig(signature_version="s3v4"),
    )
    stubber = Stubber(s3_client)

    tenant_a = uuid.uuid4()
    tenant_b = uuid.uuid4()
    ws_id = uuid.uuid4()
    doc_id = uuid.uuid4()
    sample_pdf = b"%PDF-1.4\n%Dubai BizNavigator Corporate Business Plan"

    expected_key = S3ObjectStorageService.build_tenant_object_key(
        tenant_id=tenant_a,
        workspace_id=ws_id,
        document_type="business_plan",
        document_id=doc_id,
        file_name="business plan (v1).pdf",
    )
    assert expected_key.startswith(f"tenants/{tenant_a}/workspaces/{ws_id}/business_plan/")

    stubber.add_response(
        "put_object",
        {"ETag": '"abc123"'},
        expected_params={
            "Bucket": test_settings.S3_BUCKET_NAME,
            "Key": expected_key,
            "Body": sample_pdf,
            "ContentType": "application/pdf",
            "ServerSideEncryption": "AES256",
            "Metadata": {
                "tenant-id": str(tenant_a),
                "workspace-id": str(ws_id),
                "sha256": S3ObjectStorageService._build_boto_client
                and __import__("hashlib").sha256(sample_pdf).hexdigest(),
            },
        },
    )
    stubber.add_response(
        "get_object",
        {"Body": BytesIO(sample_pdf)},
        expected_params={"Bucket": test_settings.S3_BUCKET_NAME, "Key": expected_key},
    )

    storage = S3ObjectStorageService(test_settings, client=s3_client)

    with stubber:
        stored = await storage.upload_bytes(
            tenant_id=tenant_a,
            workspace_id=ws_id,
            document_type="business_plan",
            document_id=doc_id,
            file_name="business plan (v1).pdf",
            content_type="application/pdf",
            data=sample_pdf,
        )
        assert stored.encryption_alg == "AES256"
        assert stored.byte_size == len(sample_pdf)

        downloaded = await storage.download_bytes(tenant_id=tenant_a, object_key=stored.object_key)
        assert downloaded == sample_pdf

    # Presigned URL works locally without HTTP call and respects short expiry
    signed_url = await storage.generate_signed_download_url(
        tenant_id=tenant_a,
        object_key=stored.object_key,
        expires_in_seconds=120,
    )
    assert "X-Amz-Expires=120" in signed_url
    assert stored.object_key in signed_url

    # Tenant B must be blocked from accessing or signing Tenant A object keys
    with pytest.raises(ValidationError):
        await storage.download_bytes(tenant_id=tenant_b, object_key=stored.object_key)
    with pytest.raises(ValidationError):
        await storage.generate_signed_download_url(tenant_id=tenant_b, object_key=stored.object_key)
