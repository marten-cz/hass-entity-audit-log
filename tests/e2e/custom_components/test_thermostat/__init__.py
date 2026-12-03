"""Simulated devices for the end-to-end test. Never ship this."""

import voluptuous as vol
from homeassistant.core import Context, HomeAssistant, ServiceCall
from homeassistant.helpers.discovery import async_load_platform

DOMAIN = "test_thermostat"


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    devices: dict = {}
    hass.data[DOMAIN] = devices

    async def device_report(call: ServiceCall) -> None:
        """A change made at the device: no originating context."""
        entity = devices["climate.living_room"]
        entity.async_set_context(Context())
        entity._attr_target_temperature = call.data["temperature"]
        entity.async_write_ha_state()

    async def set_responsive(call: ServiceCall) -> None:
        devices["climate.living_room"].responsive = call.data["responsive"]

    hass.services.async_register(
        DOMAIN, "device_report", device_report, vol.Schema({"temperature": vol.Coerce(float)})
    )
    hass.services.async_register(
        DOMAIN, "set_responsive", set_responsive, vol.Schema({"responsive": bool})
    )
    for platform in ("climate", "light"):
        hass.async_create_task(async_load_platform(hass, platform, DOMAIN, {}, config))
    return True
