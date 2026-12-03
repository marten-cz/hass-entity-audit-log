"""SQLite schema and forward-only migrations (tracked in PRAGMA user_version)."""

from __future__ import annotations

import sqlite3
from collections.abc import Sequence

Migration = tuple[int, tuple[str, ...]]

MIGRATIONS: Sequence[Migration] = (
    (
        1,
        (
            """
            CREATE TABLE records (
                id TEXT PRIMARY KEY,
                ts REAL NOT NULL,
                request_ts REAL,
                confirm_ts REAL,
                kind TEXT NOT NULL,
                entity_id TEXT,
                entity_registry_id TEXT,
                device_id TEXT,
                area_id TEXT,
                entity_name TEXT,
                domain TEXT,
                property TEXT,
                previous_value TEXT,
                requested_value TEXT,
                observed_value TEXT,
                unit TEXT,
                user_id TEXT,
                username TEXT,
                source_type TEXT NOT NULL,
                source_name TEXT,
                actor TEXT,
                automation_id TEXT,
                script_id TEXT,
                service_domain TEXT,
                service_name TEXT,
                service_data TEXT,
                context_id TEXT,
                parent_id TEXT,
                correlation_id TEXT,
                confidence TEXT NOT NULL,
                status TEXT NOT NULL,
                evidence TEXT,
                metadata TEXT,
                changes TEXT NOT NULL,
                search_text TEXT NOT NULL,
                schema_version INTEGER NOT NULL
            )
            """,
            """
            CREATE TABLE record_properties (
                record_id TEXT NOT NULL REFERENCES records(id) ON DELETE CASCADE,
                property TEXT NOT NULL,
                PRIMARY KEY (record_id, property)
            ) WITHOUT ROWID
            """,
            "CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)",
            "CREATE INDEX idx_records_ts ON records (ts, id)",
            "CREATE INDEX idx_records_entity ON records (entity_id, ts, id)",
            "CREATE INDEX idx_records_user ON records (user_id, ts, id, source_type, entity_id)",
            "CREATE INDEX idx_records_source ON records (source_type, ts, id)",
            "CREATE INDEX idx_records_domain ON records (domain, ts, id)",
            "CREATE INDEX idx_records_context ON records (context_id)",
            "CREATE INDEX idx_records_correlation ON records (correlation_id)",
            "CREATE INDEX idx_records_status ON records (status, ts, id)",
            "CREATE INDEX idx_records_automation ON records (automation_id, ts, id)",
            "CREATE INDEX idx_records_script ON records (script_id, ts, id)",
            "CREATE INDEX idx_records_device ON records (device_id, ts, id)",
            "CREATE INDEX idx_records_area ON records (area_id, ts, id)",
            "CREATE INDEX idx_properties ON record_properties (property, record_id)",
        ),
    ),
)

SCHEMA_VERSION = MIGRATIONS[-1][0]


class SchemaTooNewError(RuntimeError):
    """The database was written by a newer release."""


def migrate(conn: sqlite3.Connection, migrations: Sequence[Migration] = MIGRATIONS) -> int:
    """Apply outstanding migrations, each in its own transaction."""
    current: int = conn.execute("PRAGMA user_version").fetchone()[0]
    if current > migrations[-1][0]:
        raise SchemaTooNewError(
            f"database schema {current} is newer than supported {migrations[-1][0]}"
        )
    for version, statements in migrations:
        if version <= current:
            continue
        conn.execute("BEGIN IMMEDIATE")
        try:
            for statement in statements:
                conn.execute(statement)
            conn.execute(f"PRAGMA user_version = {int(version)}")
        except BaseException:
            conn.execute("ROLLBACK")
            raise
        conn.execute("COMMIT")
        current = version
    return current
