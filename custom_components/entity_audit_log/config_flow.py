"""Configuration and options flows."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import DOMAIN, NAME
from .domains import CONTROLLABLE_ATTRIBUTES
from .settings import VALIDATORS, Settings

OPTION_STEPS: dict[str, tuple[str, ...]] = {
    "general": ("enabled", "live_updates", "default_view", "default_range"),
    "sources": (
        "audit_user",
        "audit_automation",
        "audit_script",
        "audit_api",
        "audit_device",
        "audit_unknown",
        "audit_system",
        "classify_device_changes",
    ),
    "filtering": (
        "noise_filtering",
        "record_read_only_calls",
        "restrict_to_included",
        "included_domains",
        "excluded_domains",
        "included_entities",
        "excluded_entities",
        "included_attributes",
        "excluded_attributes",
        "record_text_values",
    ),
    "storage": ("retention_days", "max_db_size_mb"),
    "advanced": (
        "correlation_window",
        "heuristic_correlation",
        "queue_limit",
        "rate_limit_per_minute",
        "duplicate_window",
        "max_payload_bytes",
        "debug_logging",
    ),
}


def _number(minimum: int, maximum: int) -> selector.NumberSelector:
    return selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=minimum, max=maximum, step=1, mode=selector.NumberSelectorMode.BOX
        )
    )


_NUMBERS = {
    "retention_days": (1, 3650),
    "max_db_size_mb": (10, 10240),
    "correlation_window": (5, 600),
    "queue_limit": (100, 100000),
    "rate_limit_per_minute": (5, 10000),
    "duplicate_window": (0, 60),
    "max_payload_bytes": (512, 65536),
}


def _selector(key: str, domains: list[str]) -> Any:
    if key in _NUMBERS:
        return _number(*_NUMBERS[key])
    if key in ("default_view", "default_range"):
        options = (
            ["table", "timeline"]
            if key == "default_view"
            else ["today", "yesterday", "7d", "30d", "all"]
        )
        return selector.SelectSelector(
            selector.SelectSelectorConfig(options=options, translation_key=key)
        )
    if key.endswith("_domains"):
        return selector.SelectSelector(
            selector.SelectSelectorConfig(options=domains, multiple=True, custom_value=True)
        )
    if key.endswith("_entities"):
        return selector.EntitySelector(selector.EntitySelectorConfig(multiple=True))
    if key.endswith("_attributes"):
        return selector.SelectSelector(
            selector.SelectSelectorConfig(options=[], multiple=True, custom_value=True)
        )
    return selector.BooleanSelector()


class AuditConfigFlow(ConfigFlow, domain=DOMAIN):
    """Set up the single instance."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Collect the initial choices."""
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        if user_input is not None:
            unattributed = user_input.pop("audit_unattributed")
            options = {
                **user_input,
                "retention_days": int(user_input["retention_days"]),
                "audit_unknown": unattributed,
                "audit_device": unattributed,
            }
            return self.async_create_entry(title=NAME, data={}, options=options)
        defaults = Settings()
        schema = vol.Schema(
            {
                vol.Required("audit_user", default=True): selector.BooleanSelector(),
                vol.Required("audit_automation", default=True): selector.BooleanSelector(),
                vol.Required("audit_script", default=True): selector.BooleanSelector(),
                vol.Required("audit_unattributed", default=True): selector.BooleanSelector(),
                vol.Required("retention_days", default=defaults.retention_days): _number(
                    *_NUMBERS["retention_days"]
                ),
                vol.Required("noise_filtering", default=True): selector.BooleanSelector(),
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> AuditOptionsFlow:
        """Return the options flow."""
        return AuditOptionsFlow()


class AuditOptionsFlow(OptionsFlow):
    """Edit the same options the panel edits."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Choose a section."""
        return self.async_show_menu(step_id="init", menu_options=list(OPTION_STEPS))

    async def _section(self, step: str, user_input: dict[str, Any] | None) -> ConfigFlowResult:
        keys = OPTION_STEPS[step]
        errors: dict[str, str] = {}
        if user_input is not None:
            changes: dict[str, Any] = {}
            for key in keys:
                default: Any = (
                    [] if key.endswith(("_domains", "_entities", "_attributes")) else None
                )
                value = user_input.get(key, default)
                try:
                    changes[key] = vol.Schema(VALIDATORS[key])(value)
                except vol.Invalid:
                    errors[key] = "invalid_value"
            if not errors:
                return self.async_create_entry(
                    title="", data={**self.config_entry.options, **changes}
                )
        current = Settings.from_options(self.config_entry.options).as_dict()
        domains = sorted(
            set(CONTROLLABLE_ATTRIBUTES) | {s.domain for s in self.hass.states.async_all()}
        )
        schema: dict[Any, Any] = {}
        for key in keys:
            if isinstance(current[key], list):
                marker: Any = vol.Optional(key, description={"suggested_value": current[key]})
            else:
                marker = vol.Required(key, default=current[key])
            schema[marker] = _selector(key, domains)
        return self.async_show_form(step_id=step, data_schema=vol.Schema(schema), errors=errors)

    async def async_step_general(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """General settings."""
        return await self._section("general", user_input)

    async def async_step_sources(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Event sources."""
        return await self._section("sources", user_input)

    async def async_step_filtering(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Entity filtering."""
        return await self._section("filtering", user_input)

    async def async_step_storage(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Storage."""
        return await self._section("storage", user_input)

    async def async_step_advanced(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Advanced settings."""
        return await self._section("advanced", user_input)
