"""Static knowledge about Home Assistant domains and services (pure data)."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .models import ANY_PROPERTY

# Domains whose state changes are recorded even without an observed command.
CONTROLLABLE_ATTRIBUTES: dict[str, tuple[str, ...]] = {
    "alarm_control_panel": (),
    "automation": (),
    "button": (),
    "climate": (
        "temperature",
        "target_temp_high",
        "target_temp_low",
        "humidity",
        "preset_mode",
        "fan_mode",
        "swing_mode",
        "swing_horizontal_mode",
    ),
    "cover": ("current_position", "current_tilt_position"),
    "date": (),
    "datetime": (),
    "fan": ("percentage", "direction", "preset_mode", "oscillating"),
    "humidifier": ("humidity", "mode"),
    "input_boolean": (),
    "input_button": (),
    "input_datetime": (),
    "input_number": (),
    "input_select": (),
    "input_text": (),
    "lawn_mower": (),
    "light": ("brightness", "color_temp_kelvin", "rgb_color", "effect"),
    "lock": (),
    "media_player": ("volume_level", "is_volume_muted", "source", "sound_mode"),
    "number": (),
    "remote": (),
    "scene": (),
    "script": (),
    "select": (),
    "siren": (),
    "switch": (),
    "text": (),
    "time": (),
    "vacuum": ("fan_speed",),
    "valve": ("current_position",),
    "water_heater": ("temperature", "operation_mode", "away_mode"),
}

# Telemetry and bookkeeping attributes ignored while noise filtering is on.
NOISY_ATTRIBUTES: frozenset[str] = frozenset(
    {
        "current_temperature",
        "current_humidity",
        "hvac_action",
        "action",
        "battery",
        "battery_level",
        "battery_icon",
        "signal_strength",
        "rssi",
        "lqi",
        "linkquality",
        "last_seen",
        "last_updated",
        "last_changed",
        "last_reset",
        "last_triggered",
        "current",
        "voltage",
        "power",
        "current_power_w",
        "energy",
        "today_energy_kwh",
        "total_energy_kwh",
        "power_consumption",
        "energy_consumption",
        "ip_address",
        "mac_address",
        "rx_bytes",
        "tx_bytes",
        "uptime",
        "media_position",
        "media_position_updated_at",
        "media_duration",
    }
)

# Attributes that describe the entity rather than its value; never audited.
STRUCTURAL_ATTRIBUTES: frozenset[str] = frozenset(
    {
        "friendly_name",
        "icon",
        "entity_picture",
        "entity_picture_local",
        "supported_features",
        "supported_color_modes",
        "color_mode",
        "device_class",
        "state_class",
        "unit_of_measurement",
        "attribution",
        "assumed_state",
        "restored",
        "editable",
        "id",
        "options",
        "min",
        "max",
        "step",
        "mode_list",
        "min_temp",
        "max_temp",
        "target_temp_step",
        "min_humidity",
        "max_humidity",
        "hvac_modes",
        "preset_modes",
        "fan_modes",
        "swing_modes",
        "swing_horizontal_modes",
        "operation_list",
        "available_modes",
        "effect_list",
        "source_list",
        "sound_mode_list",
        "fan_speed_list",
        "percentage_step",
        "min_color_temp_kelvin",
        "max_color_temp_kelvin",
        "min_mireds",
        "max_mireds",
        "access_token",
        "token",
        "event_types",
        "has_date",
        "has_time",
        "pattern",
        "code_format",
        "code_arm_required",
    }
)

# Intermediate states: for unrequested changes we wait for the settled value.
TRANSITIONAL_STATES: dict[str, frozenset[str]] = {
    "cover": frozenset({"opening", "closing"}),
    "valve": frozenset({"opening", "closing"}),
    "lock": frozenset({"locking", "unlocking", "opening"}),
    "alarm_control_panel": frozenset({"arming", "disarming", "pending"}),
    "media_player": frozenset({"buffering"}),
}

UNAVAILABLE_STATES: frozenset[str] = frozenset({"unavailable", "unknown"})

# Domains where "unknown" -> value is a genuine event (state is a timestamp).
TIMESTAMP_STATE_DOMAINS: frozenset[str] = frozenset({"button", "input_button", "scene"})

# Domains whose raw state is execution bookkeeping, not a user-visible value.
NO_OBSERVED_STATE_DOMAINS: frozenset[str] = frozenset({"script"})

# Services that do not control anything and are never audited.
IGNORED_SERVICES: frozenset[str] = frozenset(
    {
        "homeassistant.update_entity",
        "homeassistant.save_persistent_states",
        "recorder.get_statistics",
        "logbook.log",
        "system_log.write",
        "system_log.clear",
        "logger.set_level",
        "logger.set_default_level",
        "weather.get_forecasts",
        "calendar.get_events",
        "todo.get_items",
    }
)
IGNORED_SERVICE_DOMAINS: frozenset[str] = frozenset(
    {"system_log", "logbook", "profiler", "debugpy"}
)


def is_read_only_name(service: str) -> bool:
    """Whether a service name says it only reads, such as "list" or "get_items".

    Needed for services that deliver data through an event, which Home Assistant
    cannot tell apart from commands.
    """
    return service.partition("_")[0] in ("get", "list")


# Tolerances for comparing a requested value with a reported one.
TOLERANCES: dict[str, float] = {
    "brightness": 2.0,
    "color_temp_kelvin": 60.0,
    "rgb_color": 6.0,
    "volume_level": 0.015,
    "percentage": 1.0,
}
DEFAULT_TOLERANCE = 0.05


class NotState:
    """Expectation: the property must differ from a given value."""

    __slots__ = ("value",)

    def __init__(self, value: str) -> None:
        """Remember the excluded value."""
        self.value = value


def _on_off(domain: str, service: str, current: str | None) -> dict[str, Any] | None:
    if service == "toggle":
        if current == "off":
            service = "turn_on"
        elif current is not None and current not in UNAVAILABLE_STATES:
            service = "turn_off"
        else:
            return {ANY_PROPERTY: None}
    if service == "turn_off":
        return {"state": "off"}
    if service == "turn_on":
        if domain in ("climate", "media_player", "water_heater"):
            return {"state": NotState("off")}
        return {"state": "on"}
    return None


_FIXED_STATE: dict[str, str] = {
    "cover.open_cover": "open",
    "cover.close_cover": "closed",
    "valve.open_valve": "open",
    "valve.close_valve": "closed",
    "lock.lock": "locked",
    "lock.unlock": "unlocked",
    "lock.open": "open",
    "media_player.media_play": "playing",
    "media_player.media_pause": "paused",
    "vacuum.start": "cleaning",
    "vacuum.pause": "paused",
    "vacuum.return_to_base": "docked",
    "lawn_mower.start_mowing": "mowing",
    "lawn_mower.pause": "paused",
    "lawn_mower.dock": "docked",
    "alarm_control_panel.alarm_arm_away": "armed_away",
    "alarm_control_panel.alarm_arm_home": "armed_home",
    "alarm_control_panel.alarm_arm_night": "armed_night",
    "alarm_control_panel.alarm_arm_vacation": "armed_vacation",
    "alarm_control_panel.alarm_arm_custom_bypass": "armed_custom_bypass",
    "alarm_control_panel.alarm_disarm": "disarmed",
    "alarm_control_panel.alarm_trigger": "triggered",
}

# service -> ((service parameter, state property), ...)
_PARAMETERS: dict[str, tuple[tuple[str, str], ...]] = {
    "climate.set_temperature": (
        ("temperature", "temperature"),
        ("target_temp_high", "target_temp_high"),
        ("target_temp_low", "target_temp_low"),
        ("hvac_mode", "state"),
    ),
    "climate.set_hvac_mode": (("hvac_mode", "state"),),
    "climate.set_preset_mode": (("preset_mode", "preset_mode"),),
    "climate.set_fan_mode": (("fan_mode", "fan_mode"),),
    "climate.set_swing_mode": (("swing_mode", "swing_mode"),),
    "climate.set_swing_horizontal_mode": (("swing_horizontal_mode", "swing_horizontal_mode"),),
    "climate.set_humidity": (("humidity", "humidity"),),
    "water_heater.set_temperature": (
        ("temperature", "temperature"),
        ("operation_mode", "state"),
    ),
    "water_heater.set_operation_mode": (("operation_mode", "state"),),
    "water_heater.set_away_mode": (("away_mode", "away_mode"),),
    "humidifier.set_humidity": (("humidity", "humidity"),),
    "humidifier.set_mode": (("mode", "mode"),),
    "cover.set_cover_position": (("position", "current_position"),),
    "cover.set_cover_tilt_position": (("tilt_position", "current_tilt_position"),),
    "valve.set_valve_position": (("position", "current_position"),),
    "fan.set_percentage": (("percentage", "percentage"),),
    "fan.set_direction": (("direction", "direction"),),
    "fan.set_preset_mode": (("preset_mode", "preset_mode"),),
    "fan.oscillate": (("oscillating", "oscillating"),),
    "number.set_value": (("value", "state"),),
    "input_number.set_value": (("value", "state"),),
    "select.select_option": (("option", "state"),),
    "input_select.select_option": (("option", "state"),),
    "text.set_value": (("value", "state"),),
    "input_text.set_value": (("value", "state"),),
    "date.set_value": (("date", "state"),),
    "time.set_value": (("time", "state"),),
    "media_player.volume_set": (("volume_level", "volume_level"),),
    "media_player.volume_mute": (("is_volume_muted", "is_volume_muted"),),
    "media_player.select_source": (("source", "source"),),
    "media_player.select_sound_mode": (("sound_mode", "sound_mode"),),
    "vacuum.set_fan_speed": (("fan_speed", "fan_speed"),),
}


def expected_changes(
    domain: str,
    service: str,
    data: Mapping[str, Any],
    entity_domain: str,
    current_state: str | None,
) -> dict[str, Any]:
    """Return {property: requested value} that would confirm a service call.

    ``{"*": None}`` means any change confirms it. An empty dict means the
    service has no observable effect and can never be confirmed.
    """
    if domain == "homeassistant":
        domain = entity_domain
    key = f"{domain}.{service}"

    if key in ("remote.send_command", "remote.learn_command", "remote.delete_command"):
        return {}
    if entity_domain == "script" or key in ("automation.trigger", "automation.reload"):
        # Confirmed by script_started / automation_triggered instead.
        if service == "turn_off" and entity_domain == "script":
            return {"state": "off"}
        return {"execution": True}

    if key == "light.turn_on" or (key == "light.toggle" and current_state == "off"):
        return _light_on(data)

    if key in _FIXED_STATE:
        return {"state": _FIXED_STATE[key]}

    if key in _PARAMETERS:
        expected = {prop: data[param] for param, prop in _PARAMETERS[key] if param in data}
        return expected or {ANY_PROPERTY: None}

    if key == "input_datetime.set_datetime":
        for param in ("datetime", "date", "time"):
            if param in data:
                return {"state": data[param]}
        return {ANY_PROPERTY: None}

    switchable = domain not in ("scene", "button", "vacuum")
    if switchable and service in ("turn_on", "turn_off", "toggle"):
        on_off = _on_off(domain, service, current_state)
        if on_off is not None:
            return on_off

    return {ANY_PROPERTY: None}


def _light_on(data: Mapping[str, Any]) -> dict[str, Any]:
    expected: dict[str, Any] = {"state": "on"}
    brightness: float | None = None
    if _number(data.get("brightness")) is not None:
        brightness = _number(data.get("brightness"))
    elif (pct := _number(data.get("brightness_pct"))) is not None:
        brightness = round(pct * 255 / 100)
    if brightness is not None:
        if brightness <= 0:
            return {"state": "off"}
        expected["brightness"] = int(brightness)
    for param in ("color_temp_kelvin", "rgb_color", "effect"):
        if param in data:
            expected[param] = data[param]
    if any(k in data for k in ("brightness_step", "brightness_step_pct")):
        expected = {ANY_PROPERTY: None}
    return expected


def _number(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        return float(value)
    except TypeError, ValueError:
        return None


def values_match(prop: str, requested: Any, observed: Any) -> bool:
    """Whether an observed value satisfies a requested one."""
    if isinstance(requested, NotState):
        return observed is not None and observed not in (
            requested.value,
            *UNAVAILABLE_STATES,
        )
    if requested is None or observed is None:
        return requested is None and observed is None
    if isinstance(requested, bool) or isinstance(observed, bool):
        return bool(requested) == bool(observed)
    if isinstance(requested, (list, tuple)):
        return (
            isinstance(observed, (list, tuple))
            and len(requested) == len(observed)
            and all(values_match(prop, a, b) for a, b in zip(requested, observed, strict=True))
        )
    left, right = _number(requested), _number(observed)
    if left is not None and right is not None:
        return abs(left - right) <= TOLERANCES.get(prop, DEFAULT_TOLERANCE)
    a, b = str(requested), str(observed)
    if a == b:
        return True
    # "07:30" requested, "07:30:00" reported
    return len(a) == 5 and a[2:3] == ":" and b == f"{a}:00"
