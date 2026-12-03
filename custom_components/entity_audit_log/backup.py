"""Keep the database consistent while Home Assistant creates a backup."""

from __future__ import annotations

from homeassistant.core import HomeAssistant

from .const import DOMAIN


async def async_pre_backup(hass: HomeAssistant) -> None:
    """Checkpoint the write-ahead log and hold writes (they queue in memory)."""
    for entry in hass.config_entries.async_loaded_entries(DOMAIN):
        await entry.runtime_data.store.async_pause()


async def async_post_backup(hass: HomeAssistant) -> None:
    """Resume writing."""
    for entry in hass.config_entries.async_loaded_entries(DOMAIN):
        await entry.runtime_data.store.async_resume()
