from homeassistant.components.light import ATTR_BRIGHTNESS, ColorMode, LightEntity


class Lamp(LightEntity):
    _attr_should_poll = False
    _attr_color_mode = ColorMode.BRIGHTNESS
    _attr_supported_color_modes = {ColorMode.BRIGHTNESS}

    def __init__(self) -> None:
        self.entity_id = "light.kitchen"
        self._attr_unique_id = "kitchen"
        self._attr_name = "Kitchen Light"
        self._attr_is_on = False
        self._attr_brightness = 76

    async def async_turn_on(self, **kwargs) -> None:
        self._attr_is_on = True
        self._attr_brightness = kwargs.get(ATTR_BRIGHTNESS, self._attr_brightness)
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs) -> None:
        self._attr_is_on = False
        self.async_write_ha_state()


async def async_setup_platform(hass, config, async_add_entities, discovery_info=None) -> None:
    async_add_entities([Lamp()])
