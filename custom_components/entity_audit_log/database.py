"""Synchronous SQLite access layer. Every method runs in a worker thread."""

from __future__ import annotations

import json
import logging
import os
import sqlite3
import time
from collections.abc import Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from .const import STATUS_PENDING, STATUS_UNCONFIRMED
from .migrations import SCHEMA_VERSION, migrate

_LOGGER = logging.getLogger(__name__)

COLUMNS = (
    "id",
    "ts",
    "request_ts",
    "confirm_ts",
    "kind",
    "entity_id",
    "entity_registry_id",
    "device_id",
    "area_id",
    "entity_name",
    "domain",
    "property",
    "previous_value",
    "requested_value",
    "observed_value",
    "unit",
    "user_id",
    "username",
    "source_type",
    "source_name",
    "actor",
    "automation_id",
    "script_id",
    "service_domain",
    "service_name",
    "service_data",
    "context_id",
    "parent_id",
    "correlation_id",
    "confidence",
    "status",
    "evidence",
    "metadata",
    "changes",
    "search_text",
    "schema_version",
)
_JSON_COLUMNS = (
    "previous_value",
    "requested_value",
    "observed_value",
    "service_data",
    "evidence",
    "metadata",
    "changes",
)

# filter name -> column
_IN_FILTERS = {
    "user_ids": "user_id",
    "source_types": "source_type",
    "automation_ids": "automation_id",
    "script_ids": "script_id",
    "entity_ids": "entity_id",
    "domains": "domain",
    "device_ids": "device_id",
    "area_ids": "area_id",
    "statuses": "status",
    "confidences": "confidence",
    "kinds": "kind",
    "actors": "actor",
}
SORT_COLUMNS = {
    "time": "ts",
    "actor": "actor COLLATE NOCASE",
    "source": "source_type",
    "entity": "entity_name COLLATE NOCASE",
    "property": "property",
    "status": "status",
}
FILTER_KEYS = frozenset(_IN_FILTERS) | {
    "start",
    "end",
    "properties",
    "search",
    "context_id",
    "correlation_id",
}

_UPSERT = (
    f"INSERT INTO records ({', '.join(COLUMNS)}) "
    f"VALUES ({', '.join('?' * len(COLUMNS))}) "
    "ON CONFLICT(id) DO UPDATE SET "
    + ", ".join(f"{c} = excluded.{c}" for c in COLUMNS if c != "id")
)


class QueryTimeoutError(RuntimeError):
    """A query exceeded its time budget."""


def build_where(filters: Mapping[str, Any]) -> tuple[str, list[Any]]:
    """Build a parameterised WHERE clause. Only fixed column names are inlined."""
    clauses: list[str] = []
    params: list[Any] = []
    if (start := filters.get("start")) is not None:
        clauses.append("ts >= ?")
        params.append(float(start))
    if (end := filters.get("end")) is not None:
        clauses.append("ts < ?")
        params.append(float(end))
    for name, column in _IN_FILTERS.items():
        if values := filters.get(name):
            clauses.append(f"{column} IN ({', '.join('?' * len(values))})")
            params.extend(values)
    if properties := filters.get("properties"):
        clauses.append(
            "EXISTS (SELECT 1 FROM record_properties p WHERE p.record_id = records.id "
            f"AND p.property IN ({', '.join('?' * len(properties))}))"
        )
        params.extend(properties)
    for column in ("context_id", "correlation_id"):
        if value := filters.get(column):
            clauses.append(f"{column} = ?")
            params.append(value)
    if search := str(filters.get("search") or "").strip().casefold():
        for term in search.split()[:8]:
            escaped = term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            clauses.append("search_text LIKE ? ESCAPE '\\'")
            params.append(f"%{escaped}%")
    return (f" WHERE {' AND '.join(clauses)}" if clauses else ""), params


def decode_row(row: sqlite3.Row) -> dict[str, Any]:
    """Turn a row into a plain dictionary."""
    result = dict(row)
    result.pop("search_text", None)
    for column in _JSON_COLUMNS:
        if result.get(column) is not None:
            result[column] = json.loads(result[column])
    return result


class Database:
    """Owner of the SQLite file."""

    def __init__(self, path: str | os.PathLike[str]) -> None:
        """Remember the location; nothing is opened yet."""
        self.path = Path(path)
        self.recovered_from: str | None = None

    # ------------------------------------------------------------- lifecycle

    def connect(self, *, readonly: bool = False) -> sqlite3.Connection:
        """Open a connection in autocommit mode with the standard pragmas."""
        conn = sqlite3.connect(self.path, timeout=10, isolation_level=None, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA busy_timeout = 10000")
        if readonly:
            conn.execute("PRAGMA query_only = ON")
        return conn

    def open(self) -> sqlite3.Connection:
        """Create or open the database, recovering from corruption."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        try:
            return self._open()
        except sqlite3.DatabaseError as err:
            if isinstance(err, sqlite3.OperationalError):
                raise  # locked, disk full, permissions: the file is not at fault
            self.quarantine()
            return self._open()

    def _open(self) -> sqlite3.Connection:
        new = not self.path.exists() or self.path.stat().st_size == 0
        conn = self.connect()
        try:
            if new:
                conn.execute("PRAGMA auto_vacuum = INCREMENTAL")
            result = conn.execute("PRAGMA quick_check(1)").fetchone()[0]
            if result != "ok":
                raise sqlite3.DatabaseError(f"integrity check failed: {result}")
            conn.execute("PRAGMA journal_mode = WAL")
            conn.execute("PRAGMA synchronous = NORMAL")
            migrate(conn)
        except BaseException:
            conn.close()
            raise
        os.chmod(self.path, 0o600)
        return conn

    def quarantine(self) -> str:
        """Move a damaged database aside; it is never deleted."""
        target = f"{self.path}.corrupt-{int(time.time())}"
        for suffix in ("", "-wal", "-shm"):
            source = Path(f"{self.path}{suffix}")
            if source.exists():
                source.rename(f"{target}{suffix}")
        self.recovered_from = target
        _LOGGER.error("Audit database was damaged and has been moved to %s", target)
        return target

    # ---------------------------------------------------------------- writes

    def write(self, conn: sqlite3.Connection, rows: Sequence[Mapping[str, Any]]) -> None:
        """Upsert serialised records in one transaction."""
        with self.transaction(conn):
            conn.executemany(_UPSERT, [tuple(r[c] for c in COLUMNS) for r in rows])
            conn.executemany(
                "DELETE FROM record_properties WHERE record_id = ?",
                [(r["id"],) for r in rows],
            )
            conn.executemany(
                "INSERT OR IGNORE INTO record_properties VALUES (?, ?)",
                [(r["id"], p) for r in rows for p in r["_properties"]],
            )

    @staticmethod
    @contextmanager
    def transaction(conn: sqlite3.Connection) -> Iterator[None]:
        """Commit on success, roll back on any error."""
        conn.execute("BEGIN IMMEDIATE")
        try:
            yield
        except BaseException:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
        conn.execute("COMMIT")

    def close_interrupted(self, conn: sqlite3.Connection) -> int:
        """Commands still pending from a previous run can no longer be confirmed."""
        with self.transaction(conn):
            cursor = conn.execute(
                "UPDATE records SET status = ?, metadata = "
                "json_set(COALESCE(metadata, '{}'), '$.interrupted', json('true')) "
                "WHERE status = ?",
                (STATUS_UNCONFIRMED, STATUS_PENDING),
            )
        return cursor.rowcount

    @staticmethod
    def get_meta(conn: sqlite3.Connection, key: str, default: Any = None) -> Any:
        """Read a stored value."""
        row = conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
        return json.loads(row[0]) if row else default

    @staticmethod
    def set_meta(conn: sqlite3.Connection, key: str, value: Any) -> None:
        """Persist a value."""
        conn.execute(
            "INSERT INTO meta VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, json.dumps(value)),
        )

    # ----------------------------------------------------------- maintenance

    def size(self) -> int:
        """Bytes used on disk including the write-ahead log."""
        return sum(
            p.stat().st_size
            for suffix in ("", "-wal", "-shm")
            if (p := Path(f"{self.path}{suffix}")).exists()
        )

    def purge_before(self, conn: sqlite3.Connection, cutoff: float) -> int:
        """Apply time-based retention in bounded chunks."""
        total = 0
        while True:
            with self.transaction(conn):
                count = conn.execute(
                    "DELETE FROM records WHERE id IN "
                    "(SELECT id FROM records WHERE ts < ? ORDER BY ts LIMIT 5000)",
                    (cutoff,),
                ).rowcount
            total += count
            if count < 5000:
                break
        if total:
            self.compact(conn)
        self.set_meta(conn, "last_cleanup", {"at": time.time(), "deleted": total})
        return total

    def used_bytes(self, conn: sqlite3.Connection) -> int:
        """Bytes occupied by live pages."""
        pages = conn.execute("PRAGMA page_count").fetchone()[0]
        free = conn.execute("PRAGMA freelist_count").fetchone()[0]
        page_size: int = conn.execute("PRAGMA page_size").fetchone()[0]
        return int((pages - free) * page_size)

    def enforce_size(self, conn: sqlite3.Connection, max_bytes: int) -> int:
        """Delete the oldest records until the database fits within the limit."""
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        if self.size() <= max_bytes:
            return 0
        total = 0
        target = int(max_bytes * 0.9)
        while self.used_bytes(conn) > target:
            count = conn.execute("SELECT COUNT(*) FROM records").fetchone()[0]
            if not count:
                break
            with self.transaction(conn):
                total += conn.execute(
                    "DELETE FROM records WHERE id IN (SELECT id FROM records ORDER BY ts LIMIT ?)",
                    (max(1, min(5000, count // 20)),),
                ).rowcount
        self.compact(conn)
        if total:
            self.set_meta(conn, "last_size_cleanup", {"at": time.time(), "deleted": total})
            _LOGGER.warning(
                "Audit database reached its size limit; deleted %d oldest records",
                total,
            )
        return total

    @staticmethod
    def compact(conn: sqlite3.Connection) -> None:
        """Return free pages to the file system."""
        # incremental_vacuum frees one page per step, so the cursor must be drained.
        conn.execute("PRAGMA incremental_vacuum").fetchall()
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchall()

    def integrity_check(self, conn: sqlite3.Connection) -> str:
        """Run a full integrity check."""
        rows = conn.execute("PRAGMA integrity_check(20)").fetchall()
        result = "; ".join(str(r[0]) for r in rows)
        self.set_meta(conn, "last_integrity", {"at": time.time(), "result": result})
        return result

    def clear(self, conn: sqlite3.Connection) -> int:
        """Delete all audit records."""
        with self.transaction(conn):
            count = conn.execute("DELETE FROM records").rowcount
        self.compact(conn)
        return count

    # --------------------------------------------------------------- queries

    @staticmethod
    def query(
        conn: sqlite3.Connection,
        filters: Mapping[str, Any],
        *,
        page: int = 1,
        page_size: int = 50,
        sort: str = "time",
        descending: bool = True,
    ) -> dict[str, Any]:
        """One page of records plus the total count."""
        where, params = build_where(filters)
        direction = "DESC" if descending else "ASC"
        order = f"{SORT_COLUMNS[sort]} {direction}"
        if sort != "time":
            order += ", ts DESC"
        order += f", id {direction}"
        total = conn.execute(f"SELECT COUNT(*) FROM records{where}", params).fetchone()[0]
        rows = conn.execute(
            f"SELECT * FROM records{where} ORDER BY {order} LIMIT ? OFFSET ?",
            [*params, page_size, (page - 1) * page_size],
        ).fetchall()
        return {"total": total, "records": [decode_row(r) for r in rows]}

    @staticmethod
    def get(conn: sqlite3.Connection, record_id: str) -> dict[str, Any] | None:
        """A single record."""
        row = conn.execute("SELECT * FROM records WHERE id = ?", (record_id,)).fetchone()
        return decode_row(row) if row else None

    @staticmethod
    def related(conn: sqlite3.Connection, record_id: str, limit: int = 100) -> list[dict[str, Any]]:
        """Records sharing the correlation id or context chain, or competing."""
        record = Database.get(conn, record_id)
        if record is None:
            return []
        competing: Iterable[str] = (record.get("metadata") or {}).get("competing_records", [])
        ids = list(competing)[:20]
        rows = conn.execute(
            "SELECT * FROM records WHERE id != ? AND ("
            "correlation_id = ? OR context_id = ? OR context_id = ?"
            f"{' OR id IN (' + ', '.join('?' * len(ids)) + ')' if ids else ''}"
            ") ORDER BY ts LIMIT ?",
            [
                record_id,
                record["correlation_id"],
                record["context_id"],
                record["parent_id"],
                *ids,
                limit,
            ],
        ).fetchall()
        return [decode_row(r) for r in rows]

    @staticmethod
    def iterate(
        conn: sqlite3.Connection,
        filters: Mapping[str, Any],
        after: tuple[float, str] | None,
        limit: int,
    ) -> list[dict[str, Any]]:
        """Keyset-paginated chunk, newest first (used by exports)."""
        where, params = build_where(filters)
        if after:
            where += (" AND " if where else " WHERE ") + "(ts, id) < (?, ?)"
            params.extend(after)
        rows = conn.execute(
            f"SELECT * FROM records{where} ORDER BY ts DESC, id DESC LIMIT ?",
            [*params, limit],
        ).fetchall()
        return [decode_row(r) for r in rows]


def schema_version() -> int:
    """Version written into new records."""
    return SCHEMA_VERSION
