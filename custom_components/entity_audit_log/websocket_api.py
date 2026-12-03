"""Administrator-only WebSocket API (namespace ``entity_audit_log/``)."""

from __future__ import annotations

import json
import logging
from collections.abc import Awaitable, Callable
from datetime import timedelta
from functools import wraps
from typing import Any
from urllib.parse import urlencode

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.components.http.auth import async_sign_path
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.util import dt as dt_util

from . import statistics
from .const import DOMAIN, PAGE_SIZES, VERSION
from .database import SORT_COLUMNS, QueryTimeoutError
from .export import EXPORT_URL
from .query import FILTER_SCHEMA, enrich, resolve_range
from .settings import Settings, validate_update

_LOGGER = logging.getLogger(__name__)

_RECORD_ID = vol.All(str, vol.Length(min=1, max=64))
_MAX_SUBSCRIPTIONS = 20
_Handler = Callable[
    [HomeAssistant, websocket_api.ActiveConnection, dict[str, Any], Any],
    Awaitable[Any],
]


def _command(name: str, schema: dict[Any, Any] | None = None) -> Callable[[_Handler], Any]:
    """Wrap a handler with admin check, schema, runtime lookup and errors."""

    def decorate(handler: _Handler) -> Any:
        @wraps(handler)
        async def run(
            hass: HomeAssistant,
            connection: websocket_api.ActiveConnection,
            msg: dict[str, Any],
        ) -> None:
            entries = hass.config_entries.async_loaded_entries(DOMAIN)
            if not entries:
                connection.send_error(msg["id"], "not_loaded", "Integration not loaded")
                return
            try:
                result = await handler(hass, connection, msg, entries[0])
            except QueryTimeoutError:
                connection.send_error(msg["id"], "timeout", "The query took too long")
            except vol.Invalid as err:
                connection.send_error(msg["id"], "invalid_format", str(err))
            except Exception as err:
                _LOGGER.error("API command %s failed: %s", name, type(err).__name__)
                _LOGGER.debug("Traceback", exc_info=True)
                connection.send_error(msg["id"], "unknown_error", "Request failed")
            else:
                connection.send_result(msg["id"], result)

        full = {vol.Required("type"): f"{DOMAIN}/{name}", **(schema or {})}
        return websocket_api.websocket_command(full)(
            websocket_api.require_admin(websocket_api.async_response(run))
        )

    return decorate


@_command(
    "records/query",
    {
        vol.Optional("filters", default=dict): FILTER_SCHEMA,
        vol.Optional("page", default=1): vol.All(int, vol.Range(min=1, max=1_000_000)),
        vol.Optional("page_size", default=50): vol.In(PAGE_SIZES),
        vol.Optional("sort", default="time"): vol.In(tuple(SORT_COLUMNS)),
        vol.Optional("descending", default=True): bool,
    },
)
async def ws_query(hass: HomeAssistant, connection: Any, msg: dict[str, Any], entry: Any) -> Any:
    """Query a page of records."""
    store = entry.runtime_data.store
    result = await store.async_read(
        store.database.query,
        resolve_range(msg["filters"]),
        page=msg["page"],
        page_size=msg["page_size"],
        sort=msg["sort"],
        descending=msg["descending"],
    )
    result["records"] = [enrich(hass, r) for r in result["records"]]
    return result


@_command("records/get", {vol.Required("record_id"): _RECORD_ID})
async def ws_get(hass: HomeAssistant, connection: Any, msg: dict[str, Any], entry: Any) -> Any:
    """Fetch one record."""
    store = entry.runtime_data.store
    record = await store.async_read(store.database.get, msg["record_id"])
    return {"record": enrich(hass, record) if record else None}


@_command("records/related", {vol.Required("record_id"): _RECORD_ID})
async def ws_related(hass: HomeAssistant, connection: Any, msg: dict[str, Any], entry: Any) -> Any:
    """Fetch records correlated with one record."""
    store = entry.runtime_data.store
    records = await store.async_read(store.database.related, msg["record_id"])
    return {"records": [enrich(hass, r) for r in records]}


_STATS = {vol.Optional("filters", default=dict): FILTER_SCHEMA}


@_command("stats/overview", _STATS)
async def ws_overview(hass: HomeAssistant, connection: Any, msg: dict[str, Any], entry: Any) -> Any:
    """Overview dashboard data."""
    store = entry.runtime_data.store
    result = await store.async_read(
        statistics.overview,
        resolve_range(msg["filters"]),
        dt_util.get_default_time_zone(),
    )
    result["recent"] = [enrich(hass, r) for r in result["recent"]]
    return result


@_command("stats/entities", _STATS)
async def ws_entities(hass: HomeAssistant, connection: Any, msg: dict[str, Any], entry: Any) -> Any:
    """Per-entity statistics."""
    store = entry.runtime_data.store
    rows = await store.async_read(statistics.entity_stats, resolve_range(msg["filters"]))
    return {"entities": [enrich(hass, r) for r in rows]}


@_command("stats/users", _STATS)
async def ws_users(hass: HomeAssistant, connection: Any, msg: dict[str, Any], entry: Any) -> Any:
    """Per-user statistics."""
    store = entry.runtime_data.store
    rows = await store.async_read(statistics.user_stats, resolve_range(msg["filters"]))
    return {"users": rows}


@_command("stats/storage")
async def ws_storage(hass: HomeAssistant, connection: Any, msg: dict[str, Any], entry: Any) -> Any:
    """Storage statistics and health counters."""
    runtime = entry.runtime_data
    store = runtime.store
    result = await store.async_read(statistics.storage_stats, store.database)
    result.update(
        health=store.health(),
        counters=dict(runtime.engine.counters),
        pending=runtime.engine.pending_count,
    )
    return result


@_command("filters/get")
async def ws_filters(hass: HomeAssistant, connection: Any, msg: dict[str, Any], entry: Any) -> Any:
    """Values available for filtering."""
    store = entry.runtime_data.store
    result = await store.async_read(statistics.filter_options)
    areas = ar.async_get(hass)
    devices = dr.async_get(hass)
    result["areas"] = [
        {"id": i, "name": a.name if (a := areas.async_get_area(i)) else i} for i in result["areas"]
    ]
    result["devices"] = [
        {
            "id": i,
            "name": (d.name_by_user or d.name or i) if (d := devices.async_get(i)) else i,
        }
        for i in result["devices"]
    ]
    return result


def _config(entry: Any) -> dict[str, Any]:
    return {"settings": entry.runtime_data.settings.as_dict(), "version": VERSION}


@_command("config/get")
async def ws_config_get(
    hass: HomeAssistant, connection: Any, msg: dict[str, Any], entry: Any
) -> Any:
    """Current settings."""
    return _config(entry)


@_command("config/update", {vol.Required("changes"): dict})
async def ws_config_update(
    hass: HomeAssistant, connection: Any, msg: dict[str, Any], entry: Any
) -> Any:
    """Change settings; they are stored in the config entry options."""
    changes = validate_update(msg["changes"])
    options = {**entry.options, **changes}
    hass.config_entries.async_update_entry(entry, options=options)
    entry.runtime_data.apply(Settings.from_options(options))
    return _config(entry)


@_command(
    "export",
    {
        vol.Required("format"): vol.In(("csv", "json")),
        vol.Optional("filters", default=dict): FILTER_SCHEMA,
    },
)
async def ws_export(hass: HomeAssistant, connection: Any, msg: dict[str, Any], entry: Any) -> Any:
    """Return a short-lived signed download link for the current user."""
    query = urlencode({"format": msg["format"], "filters": json.dumps(msg["filters"])})
    return {"url": async_sign_path(hass, f"{EXPORT_URL}?{query}", timedelta(seconds=60))}


@_command("maintenance/cleanup")
async def ws_cleanup(hass: HomeAssistant, connection: Any, msg: dict[str, Any], entry: Any) -> Any:
    """Run retention cleanup."""
    return await entry.runtime_data.store.async_cleanup()


@_command("maintenance/integrity")
async def ws_integrity(
    hass: HomeAssistant, connection: Any, msg: dict[str, Any], entry: Any
) -> Any:
    """Run an integrity check."""
    return {"result": await entry.runtime_data.store.async_integrity_check()}


@_command("maintenance/clear", {vol.Required("confirm"): "DELETE"})
async def ws_clear(hass: HomeAssistant, connection: Any, msg: dict[str, Any], entry: Any) -> Any:
    """Delete all audit history."""
    count = await entry.runtime_data.store.async_clear()
    _LOGGER.warning("Audit history (%d records) cleared by user id %s", count, connection.user.id)
    runtime = entry.runtime_data
    runtime.engine.record_history_cleared(connection.user.id, count)
    await runtime.store.async_flush()
    return {"deleted": count}


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/subscribe"})
@websocket_api.require_admin
@callback
def ws_subscribe(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Push notifications about committed records."""
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    if not entries:
        connection.send_error(msg["id"], "not_loaded", "Integration not loaded")
        return
    store = entries[0].runtime_data.store
    if store.subscriber_count >= _MAX_SUBSCRIPTIONS:
        connection.send_error(msg["id"], "limit", "Too many subscriptions")
        return

    @callback
    def forward(message: dict[str, Any]) -> None:
        if message["event"] == "records" and not entries[0].runtime_data.settings.live_updates:
            return
        # A user may lose administrator rights while connected.
        if connection.user.is_admin:
            connection.send_message(websocket_api.event_message(msg["id"], message))

    connection.subscriptions[msg["id"]] = store.async_subscribe(forward)
    connection.send_result(msg["id"])


@callback
def async_register_commands(hass: HomeAssistant) -> None:
    """Register every command."""
    for command in (
        ws_query,
        ws_get,
        ws_related,
        ws_overview,
        ws_entities,
        ws_users,
        ws_storage,
        ws_filters,
        ws_config_get,
        ws_config_update,
        ws_export,
        ws_cleanup,
        ws_integrity,
        ws_clear,
        ws_subscribe,
    ):
        websocket_api.async_register_command(hass, command)
