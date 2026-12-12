"""Database initialization script creating databases, extensions, and RLS runtime role."""

from __future__ import annotations

import os

import psycopg


def initialize_postgres(
    admin_url: str | None = None,
    target_dbs: tuple[str, ...] = ("dubai_biznavigator", "dubai_biznavigator_test"),
    app_role: str = "dbn_app",
    app_password: str = "dbn_app_dev_secret",
) -> None:
    """Create databases, non-superuser RLS-enforced role, and extensions."""
    base_url = admin_url or os.environ.get(
        "POSTGRES_ADMIN_URL", "postgresql://postgres:postgres@localhost:5432/postgres"
    )
    with psycopg.connect(base_url, autocommit=True) as conn:
        for db_name in target_dbs:
            exists = conn.execute(
                "SELECT 1 FROM pg_database WHERE datname = %s", (db_name,)
            ).fetchone()
            if not exists:
                conn.execute(f'CREATE DATABASE "{db_name}"')

        role_exists = conn.execute(
            "SELECT 1 FROM pg_roles WHERE rolname = %s", (app_role,)
        ).fetchone()
        if not role_exists:
            conn.execute(
                f"CREATE ROLE {app_role} WITH LOGIN PASSWORD '{app_password}' "
                "NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS"
            )

    for db_name in target_dbs:
        db_url = base_url.rsplit("/", 1)[0] + f"/{db_name}"
        with psycopg.connect(db_url, autocommit=True) as conn:
            conn.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"')
            conn.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")
            has_vector = conn.execute(
                "SELECT 1 FROM pg_available_extensions WHERE name = 'vector'"
            ).fetchone()
            if has_vector:
                conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
            conn.execute(f"GRANT CONNECT ON DATABASE \"{db_name}\" TO {app_role}")
            conn.execute(f"GRANT USAGE ON SCHEMA public TO {app_role}")
            conn.execute(
                f"ALTER DEFAULT PRIVILEGES IN SCHEMA public "
                f"GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO {app_role}"
            )
            conn.execute(
                f"ALTER DEFAULT PRIVILEGES IN SCHEMA public "
                f"GRANT USAGE, SELECT ON SEQUENCES TO {app_role}"
            )


if __name__ == "__main__":
    initialize_postgres()
    print("PostgreSQL databases, extensions, and dbn_app RLS role initialized cleanly.")
