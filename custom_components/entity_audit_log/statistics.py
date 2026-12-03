"""Read-only aggregations for the overview, entity, user and storage views."""

from __future__ import annotations

import sqlite3
from collections import Counter
from collections.abc import Mapping
from datetime import datetime, timedelta, tzinfo
from typing import Any

from .database import Database, build_where, decode_row

_ACTION = "kind != 'system'"


def _where(filters: Mapping[str, Any], extra: str = "") -> tuple[str, list[Any]]:
    where, params = build_where(filters)
    for clause in filter(None, (_ACTION, extra)):
        where += (" AND " if where else " WHERE ") + clause
    return where, params


def overview(conn: sqlite3.Connection, filters: Mapping[str, Any], zone: tzinfo) -> dict[str, Any]:
    """Totals, top entities, activity over time and recent records."""
    where, params = _where(filters)
    row = conn.execute(
        "SELECT COUNT(*) AS total,"
        " SUM(source_type = 'user') AS user_actions,"
        " SUM(source_type = 'automation') AS automation_actions,"
        " SUM(source_type = 'script') AS script_actions,"
        " COUNT(DISTINCT CASE WHEN source_type = 'user' THEN user_id END) AS users,"
        " SUM(status = 'unconfirmed' AND entity_id IS NOT NULL) AS unconfirmed,"
        " SUM(source_type = 'unknown') AS unknown_origin,"
        " SUM(status = 'pending') AS pending,"
        " MIN(ts) AS first, MAX(ts) AS last"
        f" FROM records{where}",
        params,
    ).fetchone()
    totals = {k: v or 0 for k, v in dict(row).items() if k not in ("first", "last")}

    entity_where, entity_params = _where(filters, "entity_id IS NOT NULL")
    top = [
        dict(r)
        for r in conn.execute(
            "SELECT entity_id, entity_name, domain, COUNT(*) AS count, MAX(ts) AS last"
            f" FROM records{entity_where} GROUP BY entity_id"
            " ORDER BY count DESC, last DESC LIMIT 8",
            entity_params,
        )
    ]
    recent = [
        decode_row(r)
        for r in conn.execute(f"SELECT * FROM records{where} ORDER BY ts DESC LIMIT 10", params)
    ]
    return {
        "totals": totals,
        "top_entities": top,
        "timeline": _timeline(conn, filters, zone, row["first"], row["last"]),
        "recent": recent,
    }


def _timeline(
    conn: sqlite3.Connection,
    filters: Mapping[str, Any],
    zone: tzinfo,
    first: float | None,
    last: float | None,
) -> dict[str, Any]:
    start = filters.get("start") or first
    end = filters.get("end") or last
    if start is None or end is None:
        return {"unit": "hour", "buckets": []}
    hourly = end - start <= 2 * 86400
    where, params = _where(filters)
    # Aggregate in quarter hours (every real UTC offset is a multiple), then fold
    # into local hours or days so daylight saving changes are respected.
    counts: Counter[float] = Counter()
    for slot, count in conn.execute(
        f"SELECT CAST(ts / 900 AS INTEGER), COUNT(*) FROM records{where} GROUP BY 1",
        params,
    ):
        local = datetime.fromtimestamp(slot * 900, zone).replace(minute=0, second=0, microsecond=0)
        if not hourly:
            local = local.replace(hour=0)
        counts[local.timestamp()] += count
    cursor = datetime.fromtimestamp(start, zone).replace(minute=0, second=0, microsecond=0)
    if not hourly:
        cursor = cursor.replace(hour=0)
    buckets: list[dict[str, Any]] = []
    while cursor.timestamp() <= end and len(buckets) < 400:
        if cursor.timestamp() < end:
            buckets.append({"ts": cursor.timestamp(), "count": counts.get(cursor.timestamp(), 0)})
        if hourly:
            cursor = datetime.fromtimestamp(cursor.timestamp() + 3600, zone)
        else:
            cursor = (cursor + timedelta(days=1)).replace(hour=0)
    return {"unit": "hour" if hourly else "day", "buckets": buckets}


def entity_stats(
    conn: sqlite3.Connection, filters: Mapping[str, Any], limit: int = 500
) -> list[dict[str, Any]]:
    """Per-entity counts with the latest change."""
    # Marker records have no entity, so this stays answerable from the index.
    where, params = build_where(filters)
    where += (" AND " if where else " WHERE ") + "entity_id IS NOT NULL"
    groups = conn.execute(
        "SELECT entity_id, COUNT(*) AS count, MAX(ts) AS last_ts"
        f" FROM records{where} GROUP BY entity_id ORDER BY last_ts DESC LIMIT ?",
        [*params, limit],
    ).fetchall()
    result = []
    for group in groups:
        row = conn.execute(
            f"SELECT * FROM records{where} AND entity_id = ? ORDER BY ts DESC, id DESC LIMIT 1",
            [*params, group["entity_id"]],
        ).fetchone()
        result.append({**decode_row(row), "count": group["count"], "last_ts": group["last_ts"]})
    return result


def user_stats(
    conn: sqlite3.Connection, filters: Mapping[str, Any], limit: int = 100
) -> list[dict[str, Any]]:
    """Per-user counts and favourite entities."""
    where, params = build_where(filters)
    where += (" AND " if where else " WHERE ") + "user_id IS NOT NULL AND source_type != 'system'"
    users = [
        dict(r)
        for r in conn.execute(
            "SELECT user_id, COUNT(*) AS count, MAX(ts) AS last_ts"
            f" FROM records{where} GROUP BY user_id ORDER BY last_ts DESC LIMIT ?",
            [*params, limit],
        )
    ]
    for user in users:
        user["username"] = _latest(conn, "username", "user_id", user["user_id"])
        top = conn.execute(
            "SELECT entity_id, COUNT(*) AS count"
            f" FROM records{where} AND user_id = ? AND entity_id IS NOT NULL"
            " GROUP BY entity_id ORDER BY count DESC LIMIT 4",
            [*params, user["user_id"]],
        ).fetchall()
        user["top_entities"] = [
            {**dict(r), "entity_name": _latest(conn, "entity_name", "entity_id", r["entity_id"])}
            for r in top
        ]
    return users


def _latest(conn: sqlite3.Connection, column: str, key: str, value: str) -> Any:
    """A column of the newest record with a key (names are constants of this module)."""
    row = conn.execute(
        f"SELECT {column} FROM records WHERE {key} = ? AND {column} IS NOT NULL"
        " ORDER BY ts DESC LIMIT 1",
        (value,),
    ).fetchone()
    return row[0] if row else None


def _distinct(
    conn: sqlite3.Connection, column: str, table: str = "records", limit: int = 2000
) -> list[str]:
    """Distinct values by skipping through an index: cost grows with values, not rows."""
    return [
        r[0]
        for r in conn.execute(
            f"WITH RECURSIVE v(x) AS (SELECT MIN({column}) FROM {table}"
            f" UNION ALL SELECT (SELECT MIN({column}) FROM {table} WHERE {column} > x)"
            " FROM v WHERE x IS NOT NULL)"
            " SELECT x FROM v WHERE x IS NOT NULL LIMIT ?",
            (limit,),
        )
    ]


def filter_options(conn: sqlite3.Connection) -> dict[str, Any]:
    """Distinct values available for filtering (bounded)."""

    def named(column: str, name_column: str, key: str) -> list[dict[str, Any]]:
        return [
            {"id": value, "name": _latest(conn, name_column, key, value) or value}
            for value in _distinct(conn, column)
        ]

    return {
        "users": named("user_id", "username", "user_id"),
        "entities": named("entity_id", "entity_name", "entity_id"),
        "automations": named("automation_id", "entity_name", "entity_id"),
        "scripts": named("script_id", "entity_name", "entity_id"),
        "domains": _distinct(conn, "domain"),
        "devices": _distinct(conn, "device_id"),
        "areas": _distinct(conn, "area_id"),
        "properties": _distinct(conn, "property", "record_properties"),
    }


def storage_stats(conn: sqlite3.Connection, database: Database) -> dict[str, Any]:
    """Size, record count and maintenance history."""
    row = conn.execute(
        "SELECT (SELECT COUNT(*) FROM records) AS records,"
        " (SELECT MIN(ts) FROM records) AS oldest,"
        " (SELECT MAX(ts) FROM records) AS latest"
    ).fetchone()
    return {
        **dict(row),
        "size_bytes": database.size(),
        "last_cleanup": database.get_meta(conn, "last_cleanup"),
        "last_size_cleanup": database.get_meta(conn, "last_size_cleanup"),
        "last_integrity": database.get_meta(conn, "last_integrity"),
        "schema_version": conn.execute("PRAGMA user_version").fetchone()[0],
    }
