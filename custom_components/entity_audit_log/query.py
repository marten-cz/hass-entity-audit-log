"""Validation of query filters shared by the WebSocket API and exports."""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import voluptuous as vol
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.util import dt as dt_util

from .const import CONFIDENCES, SOURCE_TYPES, STATUSES

RANGES = ("today", "yesterday", "7d", "30d", "custom", "all")
_ID = vol.All(str, vol.Length(max=255))
_IDS = vol.All([_ID], vol.Length(max=200))
_TIME = vol.All(vol.Coerce(float), vol.Range(min=0, max=4102444800))
_LOCAL = vol.All(str, vol.Match(r"^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}(:\d{2})?)?$"))

FILTER_SCHEMA = vol.Schema(
    {
        vol.Optional("range"): vol.In(RANGES),
        vol.Optional("start"): _TIME,
        vol.Optional("end"): _TIME,
        # Wall-clock bounds, interpreted in Home Assistant's time zone.
        vol.Optional("start_local"): _LOCAL,
        vol.Optional("end_local"): _LOCAL,
        vol.Optional("user_ids"): _IDS,
        vol.Optional("source_types"): [vol.In(SOURCE_TYPES)],
        vol.Optional("automation_ids"): _IDS,
        vol.Optional("script_ids"): _IDS,
        vol.Optional("entity_ids"): _IDS,
        vol.Optional("domains"): _IDS,
        vol.Optional("device_ids"): _IDS,
        vol.Optional("area_ids"): _IDS,
        vol.Optional("properties"): _IDS,
        vol.Optional("statuses"): [vol.In(STATUSES)],
        vol.Optional("confidences"): [vol.In(CONFIDENCES)],
        vol.Optional("kinds"): _IDS,
        vol.Optional("actors"): _IDS,
        vol.Optional("context_id"): _ID,
        vol.Optional("correlation_id"): _ID,
        vol.Optional("search"): vol.All(str, vol.Length(max=200)),
    }
)


def _local_bound(value: str, *, end: bool) -> float:
    """Timestamp of a local date or date-time; an end date includes the whole day."""
    if len(value) == 10:
        date = dt_util.parse_date(value)
        if date is None:
            raise vol.Invalid(f"invalid date {value}")
        if end:
            date += timedelta(days=1)
        return dt_util.start_of_local_day(date).timestamp()
    moment = dt_util.parse_datetime(value)
    if moment is None:
        raise vol.Invalid(f"invalid date and time {value}")
    moment = moment.replace(tzinfo=dt_util.get_default_time_zone())
    # The end bound is exclusive; include the whole final minute.
    return moment.timestamp() + (60 if end and len(value) == 16 else 0)


@callback
def resolve_range(filters: dict[str, Any]) -> dict[str, Any]:
    """Turn a named range into UTC bounds using Home Assistant's time zone."""
    result = dict(filters)
    name = result.pop("range", None)
    start_local = result.pop("start_local", None)
    end_local = result.pop("end_local", None)
    if name in (None, "custom"):
        if start_local:
            result["start"] = _local_bound(start_local, end=False)
        if end_local:
            result["end"] = _local_bound(end_local, end=True)
        return result
    result.pop("start", None)
    result.pop("end", None)
    if name == "all":
        return result
    today = dt_util.start_of_local_day()

    def day(offset: int) -> float:
        date = (today - timedelta(days=offset)).date()
        return dt_util.start_of_local_day(date).timestamp()

    result["end"] = day(0) if name == "yesterday" else day(-1)
    result["start"] = day({"today": 0, "yesterday": 1, "7d": 6, "30d": 29}[name])
    return result


@callback
def enrich(hass: HomeAssistant, record: dict[str, Any]) -> dict[str, Any]:
    """Add current area and device names for display."""
    if area_id := record.get("area_id"):
        area = ar.async_get(hass).async_get_area(area_id)
        record["area_name"] = area.name if area else None
    if device_id := record.get("device_id"):
        device = dr.async_get(hass).async_get(device_id)
        record["device_name"] = (device.name_by_user or device.name) if device else None
    return record
