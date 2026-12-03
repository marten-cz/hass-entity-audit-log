"""Diagnostics without any audit records or personal data."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from . import AuditConfigEntry, statistics

_LISTS = (
    "included_domains",
    "excluded_domains",
    "included_entities",
    "excluded_entities",
    "included_attributes",
    "excluded_attributes",
)


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: AuditConfigEntry
) -> dict[str, Any]:
    """Settings (entity lists reduced to counts), counters and storage health."""
    runtime = entry.runtime_data
    settings = runtime.settings.as_dict()
    for key in _LISTS:
        settings[key] = len(settings[key])
    storage = await runtime.store.async_read(statistics.storage_stats, runtime.store.database)
    health = runtime.store.health()
    # Error texts and paths can contain local file system details.
    health["last_error"] = bool(health["last_error"])
    health["recovered_from"] = bool(health["recovered_from"])
    return {
        "settings": settings,
        "storage": storage,
        "health": health,
        "counters": dict(runtime.engine.counters),
        "pending_commands": runtime.engine.pending_count,
        "cached_contexts": len(runtime.engine.sources),
    }
