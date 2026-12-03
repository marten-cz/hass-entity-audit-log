"""Turn raw states into comparable, typed property values."""

from __future__ import annotations

from enum import Enum
from typing import Any

from homeassistant.core import State

from .filters import Filters

_NUMERIC_DOMAINS = frozenset({"number", "input_number", "sensor", "counter"})


def plain(value: Any) -> Any:
    """Reduce a value to JSON-compatible types."""
    if isinstance(value, Enum):
        return plain(value.value)
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, dict):
        return {str(k): plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set, frozenset)):
        return [plain(v) for v in value]
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return str(value)


def property_value(state: State | None, prop: str) -> Any:
    """Typed value of a property ('state' or an attribute name)."""
    if state is None:
        return None
    if prop != "state":
        return plain(state.attributes.get(prop))
    if state.domain in _NUMERIC_DOMAINS:
        try:
            number = float(state.state)
        except ValueError:
            return state.state
        if number != number or number in (float("inf"), float("-inf")):
            return state.state
        return int(number) if number.is_integer() and "." not in state.state else number
    return state.state


def diff_states(old: State, new: State, filters: Filters) -> dict[str, tuple[Any, Any]]:
    """Tracked properties that differ between two states."""
    result: dict[str, tuple[Any, Any]] = {}
    entity_id = new.entity_id
    if old.state != new.state:
        result["state"] = (property_value(old, "state"), property_value(new, "state"))
    if new.state == "unavailable":
        return result
    going_off = "state" in result and new.state == "off"
    for name in old.attributes.keys() | new.attributes.keys():
        before, after = old.attributes.get(name), new.attributes.get(name)
        if before == after or not filters.attribute_allowed(entity_id, name):
            continue
        if going_off and after is None:
            continue  # attributes vanishing because the entity switched off
        if (
            new.domain == "light"
            and name == "rgb_color"
            and new.attributes.get("color_mode") in ("color_temp", "brightness", "onoff")
        ):
            continue  # derived from the colour temperature
        before, after = plain(before), plain(after)
        if before != after:
            result[name] = (before, after)
    return dict(sorted(result.items(), key=lambda item: item[0] != "state"))
