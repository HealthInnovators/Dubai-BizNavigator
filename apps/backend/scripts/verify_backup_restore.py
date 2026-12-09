"""Executable Disaster Recovery verification testing PostgreSQL backup & clean restore RTO."""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

import psycopg
from psycopg import sql


def verify_backup_and_restore_drill(
    *,
    admin_dsn: str = "postgresql://postgres:postgres@localhost:5432/postgres",
    source_db: str = "dubai_biznavigator_test",
    drill_db: str = "dubai_biznavigator_dr_drill",
) -> dict[str, Any]:
    """Dump `source_db` with `pg_dump`, restore into `drill_db`, verify Alembic & RLS, then drop."""
    pg_dump_bin = shutil.which("pg_dump")
    pg_restore_bin = shutil.which("pg_restore")
    if not pg_dump_bin or not pg_restore_bin:
        return {
            "executed": False,
            "reason": "pg_dump / pg_restore binaries not present on PATH",
        }

    started = time.perf_counter()
    source_dsn = f"postgresql://postgres:postgres@localhost:5432/{source_db}"
    drill_dsn = f"postgresql://postgres:postgres@localhost:5432/{drill_db}"

    with tempfile.TemporaryDirectory(prefix="dbn_dr_drill_") as tmp_dir:
        dump_path = Path(tmp_dir) / f"{source_db}.dump"

        # 1. Dump source database cleanly
        subprocess.run(  # noqa: S603
            [
                pg_dump_bin,
                "--format=custom",
                "--no-owner",
                f"--dbname={source_dsn}",
                f"--file={dump_path}",
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        dump_bytes = dump_path.stat().st_size

        # 2. Recreate isolated drill database and restore dump
        with psycopg.connect(admin_dsn, autocommit=True) as conn:
            conn.execute(sql.SQL("DROP DATABASE IF EXISTS {};").format(sql.Identifier(drill_db)))
            conn.execute(sql.SQL("CREATE DATABASE {};").format(sql.Identifier(drill_db)))

        try:
            subprocess.run(  # noqa: S603
                [
                    pg_restore_bin,
                    f"--dbname={drill_dsn}",
                    "--no-owner",
                    str(dump_path),
                ],
                check=True,
                capture_output=True,
                text=True,
            )

            # 3. Verify Alembic revision & RLS tables restored cleanly
            with psycopg.connect(drill_dsn) as conn:
                rev_row = conn.execute("SELECT version_num FROM alembic_version LIMIT 1").fetchone()
                table_count_row = conn.execute(
                    "SELECT count(*) FROM pg_tables WHERE schemaname = 'public'"
                ).fetchone()
                rls_enabled_row = conn.execute(
                    "SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
                    "WHERE n.nspname = 'public' AND c.relrowsecurity = true"
                ).fetchone()

            elapsed = round(time.perf_counter() - started, 3)
            return {
                "executed": True,
                "source_db": source_db,
                "drill_db": drill_db,
                "dump_bytes": dump_bytes,
                "restored_alembic_version": rev_row[0] if rev_row else None,
                "restored_public_tables": int(table_count_row[0]) if table_count_row else 0,
                "restored_rls_protected_tables": int(rls_enabled_row[0]) if rls_enabled_row else 0,
                "rto_drill_seconds": elapsed,
                "rto_target_met_lte_7200s": elapsed <= 7200.0,
            }
        finally:
            with psycopg.connect(admin_dsn, autocommit=True) as conn:
                conn.execute(
                    "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                    "WHERE datname = %s AND pid <> pg_backend_pid();",
                    (drill_db,),
                )
                conn.execute(
                    sql.SQL("DROP DATABASE IF EXISTS {};").format(sql.Identifier(drill_db))
                )


if __name__ == "__main__":
    print(json.dumps(verify_backup_and_restore_drill(), indent=2))
