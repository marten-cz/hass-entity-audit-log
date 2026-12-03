"""Redaction of sensitive data. Everything is redacted *before* it is stored."""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from typing import Any

from .const import REDACTED

_SENSITIVE_KEY = re.compile(
    r"pass(word|wd|phrase|code)?|(^|_)pwd($|_)|token|secret|api[_-]?key|apikey|"
    r"auth(orization)?($|_|-)|^auth|credential|cookie|private[_-]?key|webhook|"
    r"(^|_)pin($|_)|pin[_-]?code|(^|_)code($|_)|user[_-]?code|lock[_-]?code|"
    r"bearer|session[_-]?id|signature",
    re.IGNORECASE,
)
# Entity ids / names that suggest their *value* is a secret.
_SENSITIVE_ENTITY = re.compile(
    r"pass(word|wd|phrase|code)|(^|_)(pin|code|pwd)($|_)|token|secret|api_?key|"
    r"credential",
    re.IGNORECASE,
)
_SECRET_VALUE = re.compile(
    r"(?i:bearer\s+[a-z0-9._~+/=-]{8,})"
    r"|eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{4,}\.[A-Za-z0-9_-]*"
    r"|[a-z][a-z0-9+.-]*://[^/\s:@]+:[^/\s@]+@"
    r"|(?i:[?&](token|key|api_?key|auth|sig|signature|password|secret|authsig)=)"
    r"|/api/webhook/",
)

# Domains whose service payloads or values are free text or private.
_PRIVATE_TEXT_DOMAINS = frozenset(
    {"notify", "tts", "persistent_notification", "conversation", "assist_satellite"}
)
_TEXT_VALUE_DOMAINS = frozenset({"input_text", "text"})

# Parameters that are safe to keep for any service.
_SAFE_COMMON = frozenset(
    {"entity_id", "device_id", "area_id", "floor_id", "label_id", "transition"}
)

# Per-domain allowlists of safe service parameters.
SAFE_PARAMETERS: dict[str, frozenset[str]] = {
    "alarm_control_panel": frozenset(),
    "automation": frozenset({"skip_condition", "stop_actions"}),
    "button": frozenset(),
    "climate": frozenset(
        {
            "temperature",
            "target_temp_high",
            "target_temp_low",
            "hvac_mode",
            "preset_mode",
            "fan_mode",
            "swing_mode",
            "swing_horizontal_mode",
            "humidity",
        }
    ),
    "cover": frozenset({"position", "tilt_position"}),
    "date": frozenset({"date"}),
    "datetime": frozenset({"datetime"}),
    "fan": frozenset({"percentage", "percentage_step", "direction", "preset_mode", "oscillating"}),
    "homeassistant": frozenset(),
    "humidifier": frozenset({"humidity", "mode"}),
    "input_boolean": frozenset(),
    "input_button": frozenset(),
    "input_datetime": frozenset({"date", "time", "datetime", "timestamp"}),
    "input_number": frozenset({"value"}),
    "input_select": frozenset({"option", "cycle"}),
    "input_text": frozenset(),
    "lawn_mower": frozenset(),
    "light": frozenset(
        {
            "brightness",
            "brightness_pct",
            "brightness_step",
            "brightness_step_pct",
            "color_temp_kelvin",
            "rgb_color",
            "rgbw_color",
            "rgbww_color",
            "hs_color",
            "xy_color",
            "color_name",
            "effect",
            "flash",
            "white",
            "profile",
        }
    ),
    "lock": frozenset(),
    "media_player": frozenset(
        {
            "volume_level",
            "is_volume_muted",
            "source",
            "sound_mode",
            "shuffle",
            "repeat",
            "seek_position",
            "media_content_type",
        }
    ),
    "number": frozenset({"value"}),
    "remote": frozenset({"device", "num_repeats", "delay_secs", "hold_secs", "activity"}),
    "scene": frozenset(),
    "script": frozenset(),
    "select": frozenset({"option", "cycle"}),
    "siren": frozenset({"tone", "duration", "volume_level"}),
    "switch": frozenset(),
    "text": frozenset(),
    "time": frozenset({"time"}),
    "vacuum": frozenset({"fan_speed"}),
    "valve": frozenset({"position"}),
    "water_heater": frozenset({"temperature", "operation_mode", "away_mode"}),
}

_MAX_DEPTH = 8
_MAX_ITEMS = 100
_MAX_STRING = 512


def is_sensitive_key(key: str) -> bool:
    """Whether a mapping key names a secret."""
    return bool(_SENSITIVE_KEY.search(key))


def redact_value(value: Any, _depth: int = 0) -> Any:
    """Recursively redact secrets and bound the size of a structured value."""
    if _depth > _MAX_DEPTH:
        return REDACTED
    if value is None or isinstance(value, (bool, int, float)):
        return value
    if isinstance(value, str):
        if _SECRET_VALUE.search(value):
            return REDACTED
        return value if len(value) <= _MAX_STRING else value[:_MAX_STRING] + "…"
    if isinstance(value, Mapping):
        return {
            str(key)[:128]: (
                REDACTED if is_sensitive_key(str(key)) else redact_value(item, _depth + 1)
            )
            for key, item in list(value.items())[:_MAX_ITEMS]
        }
    if isinstance(value, (list, tuple, set, frozenset)):
        return [redact_value(item, _depth + 1) for item in list(value)[:_MAX_ITEMS]]
    return redact_value(str(value), _depth)


def redact_service_data(
    domain: str, service: str, data: Mapping[str, Any] | None
) -> dict[str, Any]:
    """Keep allowlisted parameters; mask everything else.

    Unknown domains keep only parameter names plus numeric and boolean values,
    because their strings cannot be judged safe.
    """
    result: dict[str, Any] = {}
    allowed = SAFE_PARAMETERS.get(domain)
    for raw_key, value in list((data or {}).items())[:_MAX_ITEMS]:
        key = str(raw_key)[:128]
        if is_sensitive_key(key) or domain in _PRIVATE_TEXT_DOMAINS:
            result[key] = value if key in _SAFE_COMMON else REDACTED
        elif key in _SAFE_COMMON or (allowed is not None and key in allowed):
            result[key] = redact_value(value)
        elif allowed is None and (value is None or isinstance(value, (bool, int, float))):
            result[key] = value
        else:
            result[key] = REDACTED
    return result


def is_sensitive_property(
    entity_id: str | None,
    domain: str | None,
    prop: str,
    attributes: Mapping[str, Any] | None = None,
    *,
    record_text_values: bool = False,
) -> bool:
    """Whether the value of an entity property must not be stored."""
    if is_sensitive_key(prop):
        return True
    if entity_id and _SENSITIVE_ENTITY.search(entity_id.partition(".")[2]):
        return True
    if prop == "state" and domain in _TEXT_VALUE_DOMAINS:
        if attributes and attributes.get("mode") == "password":
            return True
        return not record_text_values
    return False


def redact_property(value: Any, *, sensitive: bool) -> Any:
    """Redact a single property value."""
    if sensitive:
        return None if value is None else REDACTED
    return redact_value(value)


def limit_payload(payload: dict[str, Any], max_bytes: int) -> dict[str, Any]:
    """Replace an oversized payload by a summary of its keys."""
    size = len(json.dumps(payload, default=str).encode())
    if size <= max_bytes:
        return payload
    return {"_truncated": True, "_size": size, "_keys": sorted(payload)[:50]}
