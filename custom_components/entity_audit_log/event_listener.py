"""Subscribe to the event bus and forward events to the engine.

Callbacks do only in-memory work. A failure in one event is logged (without the
payload, which may contain secrets) and counted, never propagated.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Any

from homeassistant.components.automation import EVENT_AUTOMATION_TRIGGERED
from homeassistant.components.script import EVENT_SCRIPT_STARTED
from homeassistant.const import EVENT_CALL_SERVICE, EVENT_STATE_CHANGED
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.event import async_track_time_interval

from .audit_engine import AuditEngine

_LOGGER = logging.getLogger(__name__)

TICK_INTERVAL = timedelta(seconds=1)


class EventListener:
    """Bus subscriptions."""

    def __init__(self, hass: HomeAssistant, engine: AuditEngine) -> None:
        """Remember the engine."""
        self.hass = hass
        self.engine = engine
        self._unsubs: list[Callable[[], None]] = []

    @callback
    def async_start(self) -> None:
        """Subscribe."""
        listen = self.hass.bus.async_listen
        self._unsubs = [
            listen(EVENT_CALL_SERVICE, self._service),
            listen(EVENT_STATE_CHANGED, self._state),
            listen(EVENT_AUTOMATION_TRIGGERED, self._automation),
            listen(EVENT_SCRIPT_STARTED, self._script),
            async_track_time_interval(self.hass, self._tick, TICK_INTERVAL),
        ]
        self.engine.prime()

    @callback
    def async_stop(self) -> None:
        """Unsubscribe."""
        while self._unsubs:
            self._unsubs.pop()()

    @callback
    def _guard(self, what: str, func: Callable[..., None], *args: Any) -> None:
        try:
            func(*args)
        except Exception as err:  # one bad event must not stop auditing
            self.engine.counters["errors"] += 1
            _LOGGER.error("Could not audit %s: %s", what, type(err).__name__)
            _LOGGER.debug("Traceback", exc_info=True)

    @callback
    def _service(self, event: Event[Any]) -> None:
        domain = str(event.data.get("domain", ""))
        service = str(event.data.get("service", ""))
        self._guard(
            f"call {domain}.{service}",
            self.engine.handle_service_call,
            domain,
            service,
            event.data.get("service_data") or {},
            event.context,
            event.time_fired_timestamp,
        )

    @callback
    def _state(self, event: Event[Any]) -> None:
        self._guard(
            f"state of {event.data['entity_id']}",
            self.engine.handle_state_changed,
            event.data["entity_id"],
            event.data.get("old_state"),
            event.data.get("new_state"),
            event.context,
            event.time_fired_timestamp,
        )

    @callback
    def _automation(self, event: Event[Any]) -> None:
        self._guard(
            "automation run",
            self.engine.handle_automation_triggered,
            event.data,
            event.context,
            event.time_fired_timestamp,
        )

    @callback
    def _script(self, event: Event[Any]) -> None:
        self._guard(
            "script run",
            self.engine.handle_script_started,
            event.data,
            event.context,
            event.time_fired_timestamp,
        )

    @callback
    def _tick(self, now: datetime) -> None:
        self._guard("timer", self.engine.tick, now.timestamp())
