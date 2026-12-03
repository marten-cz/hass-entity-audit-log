"""Entity Audit Log: who changed what, when, and from which value to which."""

from __future__ import annotations

import logging
from dataclasses import dataclass

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_FINAL_WRITE
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryError, ConfigEntryNotReady
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType
from homeassistant.util import dt as dt_util

from .audit_engine import AuditEngine
from .const import DB_FILENAME, DOMAIN
from .event_listener import EventListener
from .export import ExportView
from .migrations import SchemaTooNewError
from .panel import async_register_panel, async_remove_panel
from .settings import Settings
from .store import AuditStore
from .user_resolver import UserDirectory
from .websocket_api import async_register_commands

_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


@dataclass
class Runtime:
    """Objects that live as long as the config entry."""

    settings: Settings
    users: UserDirectory
    store: AuditStore
    engine: AuditEngine
    listener: EventListener
    debug_forced: bool = False
    stopped: bool = False

    @callback
    def apply(self, settings: Settings) -> None:
        """Adopt changed settings without restarting."""
        cleanup_needed = (
            settings.retention_days != self.settings.retention_days
            or settings.max_db_size_mb != self.settings.max_db_size_mb
        )
        self.settings = settings
        self.engine.apply_settings(settings)
        self.store.queue_limit = settings.queue_limit
        self.store.retention_days = settings.retention_days
        self.store.max_size_mb = settings.max_db_size_mb
        if cleanup_needed:
            self.store.request_maintenance()
        self.apply_logging()

    @callback
    def apply_logging(self) -> None:
        """Honour the debug logging option without overriding user logger config."""
        logger = logging.getLogger(__package__)
        if self.settings.debug_logging:
            logger.setLevel(logging.DEBUG)
            self.debug_forced = True
        elif self.debug_forced:
            logger.setLevel(logging.NOTSET)
            self.debug_forced = False

    async def async_stop(self) -> None:
        """Stop listening and flush storage."""
        if self.stopped:
            return
        self.stopped = True
        self.listener.async_stop()
        self.users.async_stop()
        self.engine.shutdown(dt_util.utcnow().timestamp())
        await self.store.async_stop()


type AuditConfigEntry = ConfigEntry[Runtime]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the API once; commands check for a loaded entry themselves."""
    async_register_commands(hass)
    hass.http.register_view(ExportView())
    return True


async def async_setup_entry(hass: HomeAssistant, entry: AuditConfigEntry) -> bool:
    """Start auditing."""
    settings = Settings.from_options(entry.options)
    store = AuditStore(
        hass,
        hass.config.path(".storage", DB_FILENAME),
        queue_limit=settings.queue_limit,
        retention_days=settings.retention_days,
        max_size_mb=settings.max_db_size_mb,
    )
    try:
        await store.async_start()
    except SchemaTooNewError as err:
        raise ConfigEntryError(str(err)) from err
    except Exception as err:
        raise ConfigEntryNotReady(f"Cannot open the audit database: {err}") from err

    users = UserDirectory(hass)
    await users.async_start()
    engine = AuditEngine(hass, settings, users, store.put)
    listener = EventListener(hass, engine)
    runtime = Runtime(settings, users, store, engine, listener)
    entry.runtime_data = runtime
    runtime.apply_logging()
    listener.async_start()
    await async_register_panel(hass)

    async def _final_write(_: Event) -> None:
        unsubscribe.clear()
        await runtime.async_stop()

    unsubscribe = [hass.bus.async_listen_once(EVENT_HOMEASSISTANT_FINAL_WRITE, _final_write)]

    @callback
    def _remove_stop_listener() -> None:
        while unsubscribe:
            unsubscribe.pop()()

    entry.async_on_unload(_remove_stop_listener)
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    return True


async def _async_options_updated(hass: HomeAssistant, entry: AuditConfigEntry) -> None:
    entry.runtime_data.apply(Settings.from_options(entry.options))
    entry.runtime_data.store.async_broadcast({"event": "config"})


async def async_unload_entry(hass: HomeAssistant, entry: AuditConfigEntry) -> bool:
    """Stop auditing; the database stays."""
    await entry.runtime_data.async_stop()
    async_remove_panel(hass)
    return True


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Audit history is deliberately preserved when the integration is removed."""
    _LOGGER.info(
        "Entity Audit Log removed; history is kept in %s",
        hass.config.path(".storage", DB_FILENAME),
    )
