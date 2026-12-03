"""Entity metadata and service target resolution.

Home Assistant's registries are in-memory and always current, so they are read
directly instead of being cached a second time.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from homeassistant.core import HomeAssistant, State, callback
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.target import (
    TargetSelection,
    async_extract_referenced_entity_ids,
)

from .models import EntityInfo

_SCRIPT_GENERIC = frozenset({"turn_on", "turn_off", "toggle", "reload"})
_TEMPERATURE_PROPS = frozenset({"temperature", "target_temp_high", "target_temp_low"})
_FIXED_UNITS = {
    "humidity": "%",
    "current_position": "%",
    "current_tilt_position": "%",
    "percentage": "%",
    "color_temp_kelvin": "K",
}
_TARGET_KEYS = ("entity_id", "device_id", "area_id", "floor_id", "label_id")


class EntityResolver:
    """Look up entities."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Keep a reference to Home Assistant."""
        self.hass = hass

    @callback
    def info(self, entity_id: str, state: State | None) -> EntityInfo:
        """Snapshot metadata for an entity."""
        domain, _, object_id = entity_id.partition(".")
        entry = er.async_get(self.hass).async_get(entity_id)
        name = state.name if state else None
        result = EntityInfo(entity_id, domain, name or object_id.replace("_", " "))
        if entry is None:
            return result
        result.registry_id = entry.id
        result.device_id = entry.device_id
        result.entity_category = str(entry.entity_category) if entry.entity_category else None
        result.platform = entry.platform
        result.area_id = entry.area_id
        if result.area_id is None and entry.device_id:
            device = dr.async_get(self.hass).async_get(entry.device_id)
            result.area_id = device.area_id if device else None
        if name is None:
            result.name = entry.name or entry.original_name or result.name
        return result

    @callback
    def area_name(self, area_id: str) -> str | None:
        """Name of an area."""
        area = ar.async_get(self.hass).async_get_area(area_id)
        return area.name if area else None

    @callback
    def unit(self, entity_id: str, prop: str, state: State | None) -> str | None:
        """Unit of a property."""
        domain = entity_id.partition(".")[0]
        if domain in ("climate", "water_heater") and prop in _TEMPERATURE_PROPS:
            return str(self.hass.config.units.temperature_unit)
        if prop == "state":
            return state.attributes.get("unit_of_measurement") if state else None
        if domain == "light" and prop == "brightness":
            return None
        return _FIXED_UNITS.get(prop)

    @callback
    def targets(self, domain: str, service: str, data: Mapping[str, Any]) -> tuple[list[str], bool]:
        """Entities addressed by a service call, and whether a target was given."""
        if domain == "script" and service not in _SCRIPT_GENERIC:
            return [f"script.{service}"], True
        selection = {key: data[key] for key in _TARGET_KEYS if data.get(key)}
        if not selection:
            return [], False
        entity_ids = selection.get("entity_id")
        if isinstance(entity_ids, str):
            entity_ids = [e.strip().lower() for e in entity_ids.split(",") if e.strip()]
            selection["entity_id"] = entity_ids
        if entity_ids == ["all"]:
            wanted = None if domain == "homeassistant" else domain
            return sorted(self.hass.states.async_entity_ids(wanted)), True
        try:
            selected = async_extract_referenced_entity_ids(self.hass, TargetSelection(selection))
        except TypeError, ValueError, KeyError:
            return [], True
        result = set(selected.referenced)
        result.discard("none")
        registry = er.async_get(self.hass)
        for entity_id in selected.indirectly_referenced:
            if domain != "homeassistant" and entity_id.partition(".")[0] != domain:
                entry = registry.async_get(entity_id)
                if entry is None or entry.platform != domain:
                    continue
            # Home Assistant skips unavailable entities when expanding targets.
            state = self.hass.states.get(entity_id)
            if state is None or state.state == "unavailable":
                continue
            result.add(entity_id)
        return sorted(result), True
