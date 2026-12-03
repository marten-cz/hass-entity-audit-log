"""Resolve Home Assistant user ids to names through the auth API."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from homeassistant.auth import EVENT_USER_ADDED, EVENT_USER_REMOVED, EVENT_USER_UPDATED
from homeassistant.core import Event, HomeAssistant, callback


class UserDirectory:
    """In-memory cache of user names.

    Names of removed users are retained, and records store the name as it was.
    """

    def __init__(self, hass: HomeAssistant) -> None:
        """Initialise the cache."""
        self.hass = hass
        self._users: dict[str, tuple[str | None, bool]] = {}
        self._unsubs: list[Callable[[], None]] = []

    async def async_start(self) -> None:
        """Load users and watch for changes."""
        for user in await self.hass.auth.async_get_users():
            self._users[user.id] = (user.name, user.system_generated)
        for event_type in (EVENT_USER_ADDED, EVENT_USER_UPDATED, EVENT_USER_REMOVED):
            self._unsubs.append(self.hass.bus.async_listen(event_type, self._async_changed))

    @callback
    def async_stop(self) -> None:
        """Stop watching."""
        while self._unsubs:
            self._unsubs.pop()()

    async def _async_changed(self, event: Event[Any]) -> None:
        if user_id := event.data.get("user_id"):
            await self.async_fetch(user_id)

    async def async_fetch(self, user_id: str) -> str | None:
        """Refresh one user from the auth store."""
        if user := await self.hass.auth.async_get_user(user_id):
            self._users[user.id] = (user.name, user.system_generated)
        return self.name(user_id)

    @callback
    def name(self, user_id: str) -> str | None:
        """Cached display name."""
        entry = self._users.get(user_id)
        return entry[0] if entry else None

    @callback
    def is_system(self, user_id: str) -> bool:
        """Whether the user is a Home Assistant system account."""
        entry = self._users.get(user_id)
        return bool(entry and entry[1])

    @callback
    def known(self, user_id: str) -> bool:
        """Whether the user is cached."""
        return user_id in self._users
