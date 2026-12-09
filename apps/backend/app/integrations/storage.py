"""S3-compatible object storage service supporting AES-256 encryption and short-lived signed URLs."""

from __future__ import annotations

import asyncio
import hashlib
import re
import uuid
from dataclasses import dataclass
from typing import Any

import boto3
from botocore.config import Config as BotoConfig

from app.core.config import Settings
from app.core.exceptions import ExternalServiceError, ValidationError

_SAFE_FILENAME_RE = re.compile(r"[^a-zA-Z0-9._-]+")

ALLOWED_DOCUMENT_TYPES: frozenset[str] = frozenset(
    {
        "identity_document",
        "business_registration",
        "generated_pdf",
        "business_plan",
        "compliance_report",
    }
)


@dataclass(frozen=True)
class StoredObjectMetadata:
    """Result returned after persisting an object to S3-compatible storage."""

    bucket: str
    object_key: str
    sha256_checksum: str
    byte_size: int
    content_type: str
    encryption_alg: str


class S3ObjectStorageService:
    """Tenant-isolated S3 / MinIO storage adapter enforcing AES-256 and signed URL expiry."""

    def __init__(self, settings: Settings, client: Any | None = None) -> None:
        self._settings = settings
        self._bucket = settings.S3_BUCKET_NAME
        self._sse_alg = settings.S3_SSE_ALGORITHM
        self._default_expiry = settings.S3_SIGNED_URL_EXPIRES_SECONDS
        self._client: Any = client if client is not None else self._build_boto_client(settings)

    @staticmethod
    def _build_boto_client(settings: Settings) -> Any:
        return boto3.client(
            "s3",
            endpoint_url=settings.S3_ENDPOINT_URL,
            region_name=settings.S3_REGION,
            aws_access_key_id=settings.S3_ACCESS_KEY_ID or None,
            aws_secret_access_key=settings.S3_SECRET_ACCESS_KEY.get_secret_value() or None,
            use_ssl=settings.S3_USE_SSL,
            config=BotoConfig(signature_version="s3v4"),
        )

    @staticmethod
    def build_tenant_object_key(
        *,
        tenant_id: uuid.UUID,
        workspace_id: uuid.UUID,
        document_type: str,
        document_id: uuid.UUID,
        file_name: str,
    ) -> str:
        """Construct canonical tenant-segmented S3 key preventing path traversal."""
        if document_type not in ALLOWED_DOCUMENT_TYPES:
            raise ValidationError(
                f"Unsupported document_type '{document_type}'. "
                f"Must be one of: {sorted(ALLOWED_DOCUMENT_TYPES)}"
            )
        safe_name = (
            _SAFE_FILENAME_RE.sub("_", file_name.strip()).replace("..", "_") or "document.bin"
        )
        return f"tenants/{tenant_id}/workspaces/{workspace_id}/{document_type}/{document_id}/{safe_name}"

    async def ensure_bucket_exists(self) -> None:
        """Create configured S3 bucket if missing (useful for MinIO local/CI bootstrap)."""

        def _ensure() -> None:
            try:
                self._client.head_bucket(Bucket=self._bucket)
            except Exception:
                create_kwargs: dict[str, Any] = {"Bucket": self._bucket}
                if self._settings.S3_REGION and self._settings.S3_REGION != "us-east-1":
                    create_kwargs["CreateBucketConfiguration"] = {
                        "LocationConstraint": self._settings.S3_REGION
                    }
                self._client.create_bucket(**create_kwargs)

        try:
            await asyncio.to_thread(_ensure)
        except Exception as exc:
            raise ExternalServiceError(
                f"Failed ensuring S3 bucket '{self._bucket}': {exc}"
            ) from exc

    async def upload_bytes(
        self,
        *,
        tenant_id: uuid.UUID,
        workspace_id: uuid.UUID,
        document_type: str,
        document_id: uuid.UUID,
        file_name: str,
        content_type: str,
        data: bytes,
    ) -> StoredObjectMetadata:
        """Encrypt and upload binary artifact to tenant-scoped S3 object path."""
        key = self.build_tenant_object_key(
            tenant_id=tenant_id,
            workspace_id=workspace_id,
            document_type=document_type,
            document_id=document_id,
            file_name=file_name,
        )
        checksum = hashlib.sha256(data).hexdigest()

        def _put() -> None:
            put_kwargs: dict[str, Any] = {
                "Bucket": self._bucket,
                "Key": key,
                "Body": data,
                "ContentType": content_type,
                "Metadata": {
                    "tenant-id": str(tenant_id),
                    "workspace-id": str(workspace_id),
                    "sha256": checksum,
                },
            }
            if self._sse_alg:
                put_kwargs["ServerSideEncryption"] = self._sse_alg
            self._client.put_object(**put_kwargs)

        try:
            await asyncio.to_thread(_put)
        except Exception as exc:
            raise ExternalServiceError(f"S3 upload failed for key '{key}': {exc}") from exc

        return StoredObjectMetadata(
            bucket=self._bucket,
            object_key=key,
            sha256_checksum=checksum,
            byte_size=len(data),
            content_type=content_type,
            encryption_alg=self._sse_alg or "AES256",
        )

    async def download_bytes(self, *, tenant_id: uuid.UUID, object_key: str) -> bytes:
        """Download object strictly verifying key belongs to `tenant_id` prefix."""
        expected_prefix = f"tenants/{tenant_id}/"
        if not object_key.startswith(expected_prefix):
            raise ValidationError("Cross-tenant object storage key access denied.")

        def _get() -> bytes:
            resp = self._client.get_object(Bucket=self._bucket, Key=object_key)
            body: bytes = resp["Body"].read()
            return body

        try:
            return await asyncio.to_thread(_get)
        except Exception as exc:
            raise ExternalServiceError(f"S3 download failed for key '{object_key}': {exc}") from exc

    async def generate_signed_download_url(
        self,
        *,
        tenant_id: uuid.UUID,
        object_key: str,
        expires_in_seconds: int | None = None,
    ) -> str:
        """Generate a short-lived presigned GET URL strictly scoped to `tenant_id`."""
        expected_prefix = f"tenants/{tenant_id}/"
        if not object_key.startswith(expected_prefix):
            raise ValidationError("Cross-tenant signed URL generation denied.")

        ttl = min(900, max(15, expires_in_seconds or self._default_expiry))

        def _sign() -> str:
            url: str = self._client.generate_presigned_url(
                "get_object",
                Params={"Bucket": self._bucket, "Key": object_key},
                ExpiresIn=ttl,
            )
            return url

        try:
            return await asyncio.to_thread(_sign)
        except Exception as exc:
            raise ExternalServiceError(f"Failed generating signed URL: {exc}") from exc

    async def delete_object(self, *, tenant_id: uuid.UUID, object_key: str) -> None:
        """Delete tenant-owned object for GDPR/PDPL retention enforcement."""
        expected_prefix = f"tenants/{tenant_id}/"
        if not object_key.startswith(expected_prefix):
            raise ValidationError("Cross-tenant object deletion denied.")

        def _delete() -> None:
            self._client.delete_object(Bucket=self._bucket, Key=object_key)

        try:
            await asyncio.to_thread(_delete)
        except Exception as exc:
            raise ExternalServiceError(f"Failed deleting object '{object_key}': {exc}") from exc
