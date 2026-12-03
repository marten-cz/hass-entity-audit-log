from homeassistant.components.climate import ClimateEntity, ClimateEntityFeature, HVACMode
from homeassistant.const import UnitOfTemperature

from . import DOMAIN


class Thermostat(ClimateEntity):
    _attr_should_poll = False
    _attr_hvac_modes = [HVACMode.HEAT, HVACMode.AUTO, HVACMode.OFF]
    _attr_supported_features = ClimateEntityFeature.TARGET_TEMPERATURE
    _attr_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_target_temperature_step = 1

    def __init__(self, key: str, name: str, target: float) -> None:
        self.entity_id = f"climate.{key}"
        self._attr_unique_id = key
        self._attr_name = name
        self._attr_target_temperature = target
        self._attr_current_temperature = 20.4
        self._attr_hvac_mode = HVACMode.HEAT
        self.responsive = True

    async def async_added_to_hass(self) -> None:
        self.hass.data[DOMAIN][self.entity_id] = self

    async def async_set_temperature(self, **kwargs) -> None:
        if self.responsive:
            self._attr_target_temperature = kwargs["temperature"]
            self.async_write_ha_state()

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        self._attr_hvac_mode = hvac_mode
        self.async_write_ha_state()


async def async_setup_platform(hass, config, async_add_entities, discovery_info=None) -> None:
    async_add_entities(
        [
            Thermostat("living_room", "Living Room Thermostat", 21),
            Thermostat("bedroom", "Bedroom Thermostat", 22),
        ]
    )
