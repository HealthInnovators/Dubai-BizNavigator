"""Tenant-scoped DeepAgents Virtual Filesystem (VFS) backend and permission policies."""

from __future__ import annotations

import hashlib
import posixpath
from datetime import UTC, datetime
from typing import Any

from deepagents.backends.protocol import (
    DeleteResult,
    EditResult,
    FileInfo,
    GlobResult,
    GrepResult,
    LsResult,
    ReadResult,
    WriteResult,
)
from deepagents.backends.state import StateBackend
from deepagents.middleware.filesystem import FilesystemPermission

from app.agents.contracts import VFSArtifactPath


def make_agent_filesystem_permissions(*, read_only: bool) -> list[FilesystemPermission]:
    """Build DeepAgents FilesystemPermission policies enforcing `/workspace/**` isolation."""
    if read_only:
        return [
            FilesystemPermission(operations=["read"], paths=["/workspace/**"], mode="allow"),
            FilesystemPermission(operations=["write"], paths=["/**"], mode="deny"),
        ]
    return [
        FilesystemPermission(
            operations=["read", "write"],
            paths=["/workspace/**"],
            mode="allow",
        )
    ]


class TenantScopedWorkspaceBackend(StateBackend):
    """DeepAgents StateBackend enforcing strict `/workspace/` boundary & tenant thread isolation."""

    def __init__(self, *, tenant_id: str | None = None, workflow_id: str | None = None) -> None:
        super().__init__()
        self._bound_tenant_id = tenant_id
        self._bound_workflow_id = workflow_id

    def _verify_thread_scope(self) -> str | None:
        """Ensure active LangGraph thread belongs to the bound tenant (cross-tenant guard)."""
        if self._bound_tenant_id is None:
            return None
        try:
            config = self._get_config()
            thread_id = str(config.get("configurable", {}).get("thread_id", ""))
        except RuntimeError as exc:
            return str(exc)

        expected_prefix = f"{self._bound_tenant_id}:"
        if thread_id and not thread_id.startswith(expected_prefix):
            return (
                f"Tenant VFS isolation violation: thread '{thread_id}' does not match "
                f"bound tenant '{self._bound_tenant_id}'."
            )
        return None

    @staticmethod
    def normalize_workspace_path(file_path: str) -> tuple[str | None, str | None]:
        """Normalize path and enforce strict `/workspace` confinement without path traversal."""
        if not file_path or not file_path.startswith("/"):
            return None, f"Invalid virtual path '{file_path}': path must start with '/'."
        normalized = posixpath.normpath(file_path)
        if normalized != "/workspace" and not normalized.startswith("/workspace/"):
            return (
                None,
                f"Access denied outside tenant '/workspace/': attempted '{file_path}'.",
            )
        return normalized, None

    def ls(self, path: str) -> LsResult:
        """List VFS workspace files inside bound tenant thread."""
        scope_err = self._verify_thread_scope()
        if scope_err:
            return LsResult(error=scope_err)
        norm, path_err = self.normalize_workspace_path(path)
        if path_err or norm is None:
            return LsResult(error=path_err)
        return super().ls(norm)

    def read(self, file_path: str, offset: int = 0, limit: int = 2000) -> ReadResult:
        """Read a `/workspace/*` artifact safely under tenant isolation."""
        scope_err = self._verify_thread_scope()
        if scope_err:
            return ReadResult(error=scope_err)
        norm, path_err = self.normalize_workspace_path(file_path)
        if path_err or norm is None:
            return ReadResult(error=path_err)
        return super().read(norm, offset=offset, limit=limit)

    def write(self, file_path: str, content: str) -> WriteResult:
        """Create a file strictly under `/workspace/*` inside tenant state."""
        scope_err = self._verify_thread_scope()
        if scope_err:
            return WriteResult(error=scope_err)
        norm, path_err = self.normalize_workspace_path(file_path)
        if path_err or norm is None:
            return WriteResult(error=path_err)
        return super().write(norm, content)

    def edit(
        self,
        file_path: str,
        old_string: str,
        new_string: str,
        replace_all: bool = False,
    ) -> EditResult:
        """Edit an existing file strictly under `/workspace/*`."""
        scope_err = self._verify_thread_scope()
        if scope_err:
            return EditResult(error=scope_err)
        norm, path_err = self.normalize_workspace_path(file_path)
        if path_err or norm is None:
            return EditResult(error=path_err)
        return super().edit(norm, old_string, new_string, replace_all=replace_all)

    def delete(self, file_path: str) -> DeleteResult:
        """Prevent deletion of protected root `/workspace` while allowing file cleanup inside."""
        scope_err = self._verify_thread_scope()
        if scope_err:
            return DeleteResult(error=scope_err)
        norm, path_err = self.normalize_workspace_path(file_path)
        if path_err or norm is None or norm == "/workspace":
            return DeleteResult(error=path_err or "Cannot delete root /workspace directory.")
        files = self._read_files()
        if norm not in files:
            return DeleteResult(error=f"File '{norm}' not found.")
        return DeleteResult(path=norm)

    def glob(self, pattern: str, path: str | None = "/") -> GlobResult:
        """Glob files confined under `/workspace/`."""
        scope_err = self._verify_thread_scope()
        if scope_err:
            return GlobResult(error=scope_err)
        target = "/workspace" if (path is None or path == "/") else path
        norm, path_err = self.normalize_workspace_path(target)
        if path_err or norm is None:
            return GlobResult(error=path_err)
        res = super().glob(pattern, path=norm)
        if res.matches:
            filtered: list[FileInfo] = [
                m for m in res.matches if str(m.get("path", "")).startswith("/workspace/")
            ]
            return GlobResult(matches=filtered)
        return res

    def grep(
        self,
        pattern: str,
        path: str | None = None,
        glob: str | None = None,
        *,
        max_count: int | None = None,
    ) -> GrepResult:
        """Search text strictly within `/workspace/`."""
        scope_err = self._verify_thread_scope()
        if scope_err:
            return GrepResult(error=scope_err)
        target = path or "/workspace"
        norm, path_err = self.normalize_workspace_path(target)
        if path_err or norm is None:
            return GrepResult(error=path_err)
        return super().grep(pattern, path=norm, glob=glob, max_count=max_count)


def build_vfs_file_entry(content: str, *, created_at: str | None = None) -> dict[str, Any]:
    """Construct a DeepAgents StateBackend-compatible FileData payload dictionary."""
    now_iso = datetime.now(UTC).isoformat()
    return {
        "content": content,
        "encoding": "utf-8",
        "created_at": created_at or now_iso,
        "modified_at": now_iso,
    }


def extract_plain_vfs_snapshot(files_state: dict[str, Any]) -> dict[str, str]:
    """Extract readable `/workspace/*` strings from LangGraph `files` channel."""
    snapshot: dict[str, str] = {}
    for path, data in files_state.items():
        if not path.startswith("/workspace/"):
            continue
        if isinstance(data, dict) and "content" in data:
            content = data["content"]
            snapshot[path] = "\n".join(content) if isinstance(content, list) else str(content)
        elif isinstance(data, str):
            snapshot[path] = data
    return snapshot


def compute_artifact_manifest(files_state: dict[str, Any]) -> list[dict[str, str]]:
    """Build SHA-256 integrity manifest across all generated `/workspace/*` artifacts."""
    plain = extract_plain_vfs_snapshot(files_state)
    manifest: list[dict[str, str]] = []
    for path in VFSArtifactPath:
        content = plain.get(path.value)
        if content is not None:
            manifest.append(
                {
                    "vfs_path": path.value,
                    "sha256_checksum": hashlib.sha256(content.encode("utf-8")).hexdigest(),
                    "bytes": str(len(content.encode("utf-8"))),
                }
            )
    return manifest
