"""Unit tests verifying initial Alembic migration skips tables added in later revisions."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from unittest.mock import MagicMock, patch

import sqlalchemy as sa


def _load_initial_migration():
    mig_path = (
        Path(__file__).resolve().parents[2]
        / "alembic"
        / "versions"
        / "f78691db4e0b_initial_schema_and_rls.py"
    )
    spec = importlib.util.spec_from_file_location("mig_initial", mig_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_initial_migration_skips_tables_not_yet_created() -> None:
    """Migration 1 must check inspector.has_table before enabling RLS on TENANT_SCOPED_TABLES."""
    mig = _load_initial_migration()
    later_tables = {
        "email_verification_tokens",
        "password_reset_tokens",
        "organization_invitations",
        "oauth_identities",
        "workspace_shares",
    }

    executed_sql: list[str] = []
    mock_bind = MagicMock()
    mock_bind.execute.return_value.scalar.return_value = 0

    mock_inspector = MagicMock()
    mock_inspector.has_table.side_effect = lambda tbl: tbl not in later_tables

    with (
        patch.object(mig.op, "get_bind", return_value=mock_bind),
        patch.object(mig.op, "create_table"),
        patch.object(mig.op, "create_index"),
        patch.object(mig.op, "f", side_effect=lambda name: name),
        patch.object(mig.op, "execute", side_effect=lambda sql: executed_sql.append(str(sql))),
        patch.object(sa, "inspect", return_value=mock_inspector),
    ):
        mig.upgrade()

    rls_stmts = [s for s in executed_sql if "ENABLE ROW LEVEL SECURITY" in s]
    assert any('"users"' in s for s in rls_stmts)
    for missing_tbl in later_tables:
        assert not any(f'"{missing_tbl}"' in s for s in rls_stmts), (
            f"Initial migration attempted RLS on non-existent table '{missing_tbl}'"
        )
