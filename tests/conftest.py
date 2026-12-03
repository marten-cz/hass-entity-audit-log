"""Shared fixtures."""

from __future__ import annotations

from typing import Any

import pytest
from homeassistant.auth.const import GROUP_ID_ADMIN, GROUP_ID_USER
from homeassistant.components.climate import (
    ClimateEntity,
    ClimateEntityFeature,
    HVACMode,
)
from homeassistant.const import UnitOfTemperature
from homeassistant.core import Context, HomeAssistant
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.entity_audit_log.const import DOMAIN


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Allow loading the integration under test."""
    yield


@pytest.fixture(autouse=True)
def isolated_config_dir(hass: HomeAssistant, tmp_path):
    """Give every test its own database."""
    hass.config.config_dir = str(tmp_path)


class FakeThermostat(ClimateEntity):
    """A thermostat whose device can be told to stop answering."""

    _attr_should_poll = False
    _attr_hvac_modes = [HVACMode.HEAT, HVACMode.OFF, HVACMode.AUTO]
    _attr_preset_modes = ["home", "away"]
    _attr_supported_features = (
        ClimateEntityFeature.TARGET_TEMPERATURE | ClimateEntityFeature.PRESET_MODE
    )
    _attr_temperature_unit = UnitOfTemperature.CELSIUS

    def __init__(self, name: str = "Living Room", target: float = 21) -> None:
        self._attr_name = name
        self._attr_unique_id = name
        self.entity_id = f"climate.{name.lower().replace(' ', '_')}"
        self._attr_target_temperature = target
        self._attr_current_temperature = 20.0
        self._attr_hvac_mode = HVACMode.HEAT
        self._attr_preset_mode = "home"
        self.responsive = True
        self.immediate = True

    async def async_set_temperature(self, **kwargs: Any) -> None:
        if self.responsive and self.immediate:
            self._attr_target_temperature = kwargs["temperature"]
            self.async_write_ha_state()

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        self._attr_hvac_mode = hvac_mode
        self.async_write_ha_state()

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        self._attr_preset_mode = preset_mode
        self.async_write_ha_state()

    def report(self, **values: Any) -> None:
        """Simulate an update pushed by the device."""
        for key, value in values.items():
            setattr(self, f"_attr_{key}", value)
        self.async_write_ha_state()


async def add_thermostats(hass: HomeAssistant, *entities: FakeThermostat) -> None:
    assert await async_setup_component(hass, "climate", {})
    await hass.data["entity_components"]["climate"].async_add_entities(entities)
    await hass.async_block_till_done()


class Audit:
    """Convenience wrapper around a loaded config entry."""

    def __init__(self, hass: HomeAssistant, entry: MockConfigEntry) -> None:
        self.hass = hass
        self.entry = entry

    @property
    def runtime(self):
        return self.entry.runtime_data

    async def records(self, **filters: Any) -> list[dict[str, Any]]:
        await self.hass.async_block_till_done()
        store = self.runtime.store
        await store.async_flush()
        result = await store.async_read(
            store.database.query, filters, page_size=100, descending=False
        )
        return result["records"]

    async def expire(self, seconds: float = 700) -> None:
        """Close every correlation window."""
        from homeassistant.util import dt as dt_util

        await self.hass.async_block_till_done()
        self.runtime.engine.tick(dt_util.utcnow().timestamp() + seconds)

    async def reload(self) -> None:
        assert await self.hass.config_entries.async_reload(self.entry.entry_id)
        await self.hass.async_block_till_done()


async def setup_audit(hass: HomeAssistant, **options: Any) -> Audit:
    assert await async_setup_component(hass, "homeassistant", {})
    entry = MockConfigEntry(domain=DOMAIN, data={}, options=options, unique_id=DOMAIN)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return Audit(hass, entry)


@pytest.fixture
async def audit(hass: HomeAssistant):
    """A loaded integration, unloaded after the test."""
    wrapper = await setup_audit(hass)
    yield wrapper
    await hass.config_entries.async_unload(wrapper.entry.entry_id)
    await hass.async_block_till_done()


@pytest.fixture
async def users(hass: HomeAssistant):
    """Martin (admin) and Petra (regular user)."""
    await hass.auth.async_create_user("Owner", group_ids=[GROUP_ID_ADMIN])
    martin = await hass.auth.async_create_user("Martin", group_ids=[GROUP_ID_ADMIN])
    petra = await hass.auth.async_create_user("Petra", group_ids=[GROUP_ID_USER])
    return martin, petra


def ctx(user) -> Context:
    return Context(user_id=user.id)


async def set_temperature(hass, value, context=None, entity="climate.living_room"):
    await hass.services.async_call(
        "climate",
        "set_temperature",
        {"entity_id": entity, "temperature": value},
        blocking=True,
        context=context,
    )
    await hass.async_block_till_done()


def change(record: dict[str, Any], prop: str) -> dict[str, Any]:
    return next(c for c in record["changes"] if c["property"] == prop)


def triple(record: dict[str, Any]) -> tuple[Any, Any, Any]:
    return (record["previous_value"], record["requested_value"], record["observed_value"])
