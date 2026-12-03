"""The single authoritative configuration model.

Everything configurable lives in the config entry options. The options flow and
the panel's Settings tab both read and write exactly this model.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import asdict, dataclass, field, fields
from typing import Any

import voluptuous as vol


def _str_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        value = value.replace("\n", ",").split(",")
    if not isinstance(value, (list, tuple)):
        raise vol.Invalid("expected a list")
    if len(value) > 1000:
        raise vol.Invalid("list too long")
    out: list[str] = []
    for item in value:
        if not isinstance(item, str) or len(item) > 255:
            raise vol.Invalid("expected short strings")
        item = item.strip()
        if item and item not in out:
            out.append(item)
    return out


def _int(minimum: int, maximum: int) -> Any:
    return vol.All(vol.Coerce(int), vol.Range(min=minimum, max=maximum))


VALIDATORS: dict[str, Any] = {
    # General
    "enabled": bool,
    "live_updates": bool,
    "default_view": vol.In(["table", "timeline"]),
    "default_range": vol.In(["today", "yesterday", "7d", "30d", "all"]),
    # Event sources
    "audit_user": bool,
    "audit_automation": bool,
    "audit_script": bool,
    "audit_api": bool,
    "audit_device": bool,
    "audit_unknown": bool,
    "audit_system": bool,
    "classify_device_changes": bool,
    # Filtering
    "noise_filtering": bool,
    "record_read_only_calls": bool,
    "restrict_to_included": bool,
    "included_domains": _str_list,
    "excluded_domains": _str_list,
    "included_entities": _str_list,
    "excluded_entities": _str_list,
    "included_attributes": _str_list,
    "excluded_attributes": _str_list,
    "record_text_values": bool,
    # Storage
    "retention_days": _int(1, 3650),
    "max_db_size_mb": _int(10, 10240),
    # Advanced
    "correlation_window": _int(5, 600),
    "heuristic_correlation": bool,
    "queue_limit": _int(100, 100000),
    "rate_limit_per_minute": _int(5, 10000),
    "duplicate_window": _int(0, 60),
    "max_payload_bytes": _int(512, 65536),
    "debug_logging": bool,
}


@dataclass(slots=True)
class Settings:
    """Typed view of the config entry options."""

    enabled: bool = True
    live_updates: bool = True
    default_view: str = "table"
    default_range: str = "today"

    audit_user: bool = True
    audit_automation: bool = True
    audit_script: bool = True
    audit_api: bool = True
    audit_device: bool = True
    audit_unknown: bool = True
    audit_system: bool = True
    classify_device_changes: bool = False

    noise_filtering: bool = True
    record_read_only_calls: bool = False
    restrict_to_included: bool = False
    included_domains: list[str] = field(default_factory=list)
    excluded_domains: list[str] = field(default_factory=list)
    included_entities: list[str] = field(default_factory=list)
    excluded_entities: list[str] = field(default_factory=list)
    included_attributes: list[str] = field(default_factory=list)
    excluded_attributes: list[str] = field(default_factory=list)
    record_text_values: bool = False

    retention_days: int = 365
    max_db_size_mb: int = 500

    correlation_window: int = 60
    heuristic_correlation: bool = True
    queue_limit: int = 10000
    rate_limit_per_minute: int = 60
    duplicate_window: int = 2
    max_payload_bytes: int = 8192
    debug_logging: bool = False

    @classmethod
    def from_options(cls, options: Mapping[str, Any]) -> Settings:
        """Build settings, falling back to the default for any invalid value."""
        values: dict[str, Any] = {}
        for item in fields(cls):
            if item.name in options:
                try:
                    values[item.name] = vol.Schema(VALIDATORS[item.name])(options[item.name])
                except vol.Invalid:
                    continue
        return cls(**values)

    def as_dict(self) -> dict[str, Any]:
        """Return a plain dictionary."""
        return asdict(self)


def validate_update(changes: Mapping[str, Any]) -> dict[str, Any]:
    """Strictly validate a partial settings update; unknown keys are rejected."""
    schema = vol.Schema({vol.Optional(key): val for key, val in VALIDATORS.items()})
    result: dict[str, Any] = schema(dict(changes))
    return result
