"""Streaming CSV and JSON exports of (already redacted) records."""

from __future__ import annotations

import asyncio
import csv
import io
import json
from collections.abc import Iterable, Mapping
from datetime import tzinfo
from typing import Any

import voluptuous as vol
from aiohttp import web
from homeassistant.components.http import KEY_HASS_USER, HomeAssistantView
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .query import FILTER_SCHEMA, enrich, resolve_range

EXPORT_URL = "/api/entity_audit_log/export"
CHUNK = 500
MAX_PARALLEL = 2

CSV_COLUMNS = (
    "record_id",
    "time_utc",
    "time_local",
    "requested_at_local",
    "confirmed_at_local",
    "entity_id",
    "entity_name",
    "domain",
    "area",
    "property",
    "previous_value",
    "requested_value",
    "observed_value",
    "unit",
    "username",
    "actor",
    "source_type",
    "source_name",
    "service",
    "status",
    "attribution_confidence",
    "context_id",
    "parent_context_id",
    "correlation_id",
)
_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r", "\n", "＝", "＋", "－", "＠")


def safe_cell(value: Any) -> Any:
    """Neutralise spreadsheet formulas without altering numbers."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return value
    if isinstance(value, (dict, list)):
        value = json.dumps(value, ensure_ascii=False)
    text = str(value)
    if not text.lstrip(" ").startswith(_FORMULA_PREFIXES) and not text.startswith(
        _FORMULA_PREFIXES
    ):
        return text
    try:
        float(text)
    except ValueError:
        return f"'{text}"
    return text


def _local(ts: float | None, zone: tzinfo) -> str | None:
    if ts is None:
        return None
    return dt_util.utc_from_timestamp(ts).astimezone(zone).isoformat(timespec="milliseconds")


def _utc(ts: float | None) -> str | None:
    if ts is None:
        return None
    return dt_util.utc_from_timestamp(ts).isoformat(timespec="milliseconds")


def readable(record: Mapping[str, Any], zone: tzinfo) -> dict[str, Any]:
    """Add human-readable timestamps to a stored record."""
    result = dict(record)
    result["time_utc"] = _utc(record["ts"])
    result["time_local"] = _local(record["ts"], zone)
    result["requested_at_local"] = _local(record.get("request_ts"), zone)
    result["confirmed_at_local"] = _local(record.get("confirm_ts"), zone)
    return result


def csv_rows(record: Mapping[str, Any], zone: tzinfo) -> Iterable[list[Any]]:
    """One CSV row per changed property."""
    item = readable(record, zone)
    service = None
    if record.get("service_domain"):
        service = f"{record['service_domain']}.{record['service_name']}"
    base = {
        **item,
        "record_id": record["id"],
        "area": record.get("area_name") or record.get("area_id"),
        "service": service,
        "attribution_confidence": record.get("confidence"),
        "parent_context_id": record.get("parent_id"),
    }
    for change in record.get("changes") or [{}]:
        row = {
            **base,
            "property": change.get("property"),
            "previous_value": change.get("previous"),
            "requested_value": change.get("requested"),
            "observed_value": change.get("observed"),
            "unit": change.get("unit"),
        }
        yield [safe_cell(row.get(column)) for column in CSV_COLUMNS]


def csv_text(rows: Iterable[list[Any]]) -> str:
    """Serialise rows."""
    buffer = io.StringIO()
    csv.writer(buffer).writerows(rows)
    return buffer.getvalue()


class ExportView(HomeAssistantView):
    """Authenticated, administrator-only export download."""

    url = EXPORT_URL
    name = "api:entity_audit_log:export"
    requires_auth = True

    def __init__(self) -> None:
        """Limit concurrent exports."""
        self._slots = asyncio.Semaphore(MAX_PARALLEL)

    async def get(self, request: web.Request) -> web.StreamResponse:
        """Stream the matching records."""
        user = request.get(KEY_HASS_USER)
        if user is None or not user.is_admin:
            return web.Response(status=403, text="Administrator access required")
        hass: HomeAssistant = request.app["hass"]
        entries = hass.config_entries.async_loaded_entries(DOMAIN)
        if not entries:
            return web.Response(status=503, text="Entity Audit Log is not loaded")
        fmt = request.query.get("format", "csv")
        try:
            raw = request.query.get("filters", "{}")
            if len(raw) > 20000 or fmt not in ("csv", "json"):
                raise ValueError("invalid request")
            filters = resolve_range(FILTER_SCHEMA(json.loads(raw)))
        except ValueError, vol.Invalid:
            return web.Response(status=400, text="Invalid export parameters")
        if self._slots.locked():
            return web.Response(status=429, text="Too many exports in progress")
        async with self._slots:
            return await self._stream(hass, request, entries[0], filters, fmt)

    async def _stream(
        self,
        hass: HomeAssistant,
        request: web.Request,
        entry: Any,
        filters: dict[str, Any],
        fmt: str,
    ) -> web.StreamResponse:
        store = entry.runtime_data.store
        zone = dt_util.get_default_time_zone()
        await store.async_flush()
        stamp = dt_util.now().strftime("%Y%m%d-%H%M%S")
        response = web.StreamResponse(
            headers={
                "Content-Type": (
                    "text/csv; charset=utf-8" if fmt == "csv" else "application/json; charset=utf-8"
                ),
                "Content-Disposition": f'attachment; filename="audit-log-{stamp}.{fmt}"',
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
            }
        )
        await response.prepare(request)
        if fmt == "csv":
            await response.write(("﻿" + csv_text([list(CSV_COLUMNS)])).encode())
        else:
            head = json.dumps({"exported_at": dt_util.utcnow().isoformat()})
            await response.write((head[:-1] + ', "records": [').encode())
        after: tuple[float, str] | None = None
        first = True
        while True:
            chunk = await store.async_read(store.database.iterate, filters, after, CHUNK)
            if not chunk:
                break
            after = (chunk[-1]["ts"], chunk[-1]["id"])
            records = [enrich(hass, r) for r in chunk]
            if fmt == "csv":
                text = csv_text(row for r in records for row in csv_rows(r, zone))
            else:
                text = ",".join(json.dumps(readable(r, zone), ensure_ascii=False) for r in records)
                text = text if first else "," + text
                first = False
            await response.write(text.encode())
            if len(chunk) < CHUNK:
                break
        if fmt == "json":
            await response.write(b"]}")
        await response.write_eof()
        return response
