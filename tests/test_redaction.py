"""Secrets are removed before storage."""

from __future__ import annotations

import json
import logging

from homeassistant.core import HomeAssistant

from custom_components.entity_audit_log.redaction import (
    limit_payload,
    redact_service_data,
    redact_value,
)

from .conftest import ctx

SECRET = "hunter2-very-secret"
R = "**REDACTED**"


def test_nested_secrets() -> None:
    value = redact_value(
        {
            "a": [{"password": SECRET, "ok": 1}],
            "headers": {"Authorization": SECRET},
            "b": {"api_key": SECRET, "access_token": SECRET, "pin": SECRET, "code": SECRET},
            "url": f"https://user:{SECRET}@example.org/x",
            "q": f"https://example.org/?token={SECRET}",
            "bearer": f"Bearer {SECRET}",
        }
    )
    assert SECRET not in json.dumps(value)
    assert value["a"][0]["ok"] == 1


def test_allowlists() -> None:
    assert redact_service_data(
        "alarm_control_panel",
        "alarm_disarm",
        {"entity_id": "alarm_control_panel.a", "code": "1234"},
    ) == {
        "entity_id": "alarm_control_panel.a",
        "code": R,
    }
    assert redact_service_data("lock", "unlock", {"code": "1"})["code"] == R
    assert redact_service_data("notify", "x", {"message": "hi", "data": {}}) == {
        "message": R,
        "data": R,
    }
    assert redact_service_data("remote", "send_command", {"command": ["a"]})["command"] == R
    assert redact_service_data("input_text", "set_value", {"value": "x"})["value"] == R
    assert redact_service_data("climate", "set_temperature", {"temperature": 20, "x": "y"}) == {
        "temperature": 20,
        "x": R,
    }
    assert redact_service_data("thing", "do", {"n": 3, "s": "free"}) == {"n": 3, "s": R}


def test_payload_limit() -> None:
    assert limit_payload({"a": "x" * 1000}, 100)["_truncated"]


async def test_nothing_secret_reaches_disk_or_logs(
    hass: HomeAssistant, users, audit, caplog, tmp_path
):
    martin, _ = users
    caplog.set_level(logging.DEBUG, logger="custom_components.entity_audit_log")

    async def handler(call):
        entity = call.data["entity_id"]
        value = call.data.get("value", "unlocked")
        hass.states.async_set(entity, value, context=call.context)

    for domain, service in (("input_text", "set_value"), ("lock", "unlock")):
        hass.services.async_register(domain, service, handler)
    hass.states.async_set("input_text.note", "old")
    hass.states.async_set("input_text.wifi_password", "old")
    hass.states.async_set("lock.door", "locked")
    for domain, service, data in (
        ("input_text", "set_value", {"entity_id": "input_text.note", "value": SECRET}),
        ("input_text", "set_value", {"entity_id": "input_text.wifi_password", "value": SECRET}),
        ("lock", "unlock", {"entity_id": "lock.door", "code": SECRET}),
    ):
        await hass.services.async_call(domain, service, data, blocking=True, context=ctx(martin))
    records = await audit.records()
    assert len(records) == 3
    assert records[0]["status"] == "confirmed"
    assert records[0]["observed_value"] == R
    assert SECRET not in json.dumps(records)
    await audit.runtime.store.async_pause()
    assert SECRET.encode() not in audit.runtime.store.database.path.read_bytes()
    await audit.runtime.store.async_resume()
    ours = [r for r in caplog.records if r.name.startswith("custom_components")]
    assert all(SECRET not in r.getMessage() for r in ours)
