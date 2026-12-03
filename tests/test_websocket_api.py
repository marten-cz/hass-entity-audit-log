"""API authorisation, validation, export and live updates."""

from __future__ import annotations

import csv
import io
import json
import time
from urllib.parse import urlencode

import pytest
from homeassistant.core import HomeAssistant

from custom_components.entity_audit_log.export import safe_cell

from .conftest import ctx

COMMANDS = [
    {"type": "records/query"},
    {"type": "records/get", "record_id": "x"},
    {"type": "records/related", "record_id": "x"},
    {"type": "subscribe"},
    {"type": "stats/overview"},
    {"type": "stats/entities"},
    {"type": "stats/users"},
    {"type": "stats/storage"},
    {"type": "filters/get"},
    {"type": "config/get"},
    {"type": "config/update", "changes": {"enabled": False}},
    {"type": "export", "format": "csv"},
    {"type": "maintenance/cleanup"},
    {"type": "maintenance/integrity"},
    {"type": "maintenance/clear", "confirm": "DELETE"},
]


async def call(ws, kind: str, **data):
    await ws.send_json_auto_id({"type": f"entity_audit_log/{kind}", **data})
    return await ws.receive_json()


async def seed(hass, user, name="Lamp"):
    hass.states.async_set("switch.x", "off", {"friendly_name": name})
    hass.states.async_set("switch.x", "on", {"friendly_name": name}, context=ctx(user))


@pytest.mark.parametrize("message", COMMANDS, ids=lambda m: m["type"])
async def test_non_admin_rejected(
    hass: HomeAssistant, audit, hass_ws_client, hass_read_only_access_token, message
):
    ws = await hass_ws_client(hass, hass_read_only_access_token)
    data = dict(message)
    reply = await call(ws, data.pop("type"), **data)
    assert not reply["success"] and reply["error"]["code"] == "unauthorized"
    assert audit.runtime.settings.enabled


async def test_export_requires_admin(
    hass: HomeAssistant, audit, hass_client, hass_client_no_auth, hass_read_only_access_token
):
    anonymous = await hass_client_no_auth()
    assert (await anonymous.get("/api/entity_audit_log/export")).status == 401
    reader = await hass_client(hass_read_only_access_token)
    assert (await reader.get("/api/entity_audit_log/export")).status == 403


async def test_queries_and_statistics(hass: HomeAssistant, users, audit, hass_ws_client):
    martin, _ = users
    await seed(hass, martin)
    await audit.records()
    ws = await hass_ws_client(hass)
    reply = await call(ws, "records/query", filters={"range": "today", "search": "lamp"})
    assert reply["result"]["total"] == 1
    record_id = reply["result"]["records"][0]["id"]
    assert (await call(ws, "records/get", record_id=record_id))["result"]["record"]["id"]
    assert (await call(ws, "records/related", record_id=record_id))["success"]
    overview = (await call(ws, "stats/overview", filters={"range": "today"}))["result"]
    assert overview["totals"]["total"] == 1
    assert sum(b["count"] for b in overview["timeline"]["buckets"]) == 1
    custom = {"range": "custom", "start_local": "2000-01-01", "end_local": "2100-01-01T10:00"}
    assert (await call(ws, "records/query", filters=custom))["result"]["total"] == 1
    bad = await call(ws, "records/query", filters={"start_local": "2000-13-45"})
    assert bad["error"]["code"] == "invalid_format"
    for rng in ("yesterday", "7d", "30d", "all"):
        assert (await call(ws, "stats/overview", filters={"range": rng}))["success"], rng
    entities = (await call(ws, "stats/entities"))["result"]["entities"]
    assert entities[0]["entity_id"] == "switch.x" and entities[0]["count"] == 1
    (user,) = (await call(ws, "stats/users"))["result"]["users"]
    assert (user["username"], user["count"]) == ("Martin", 1)
    assert user["top_entities"] == [{"entity_id": "switch.x", "entity_name": "Lamp", "count": 1}]
    options = (await call(ws, "filters/get"))["result"]
    assert options["domains"] == ["switch"] and options["properties"] == ["state"]
    assert options["users"] == [{"id": martin.id, "name": "Martin"}]
    assert options["entities"] == [{"id": "switch.x", "name": "Lamp"}]
    storage = (await call(ws, "stats/storage"))["result"]
    assert storage["records"] == 1 and storage["health"]["healthy"]
    assert (await call(ws, "maintenance/integrity"))["result"]["result"] == "ok"
    assert (await call(ws, "maintenance/cleanup"))["success"]


async def test_validation_limits(hass: HomeAssistant, audit, hass_ws_client):
    ws = await hass_ws_client(hass)
    for data in (
        {"page_size": 5000},
        {"sort": "ts; DROP TABLE records"},
        {"page": 0},
        {"filters": {"nope": 1}},
        {"filters": {"entity_ids": ["x"] * 1000}},
        {"filters": {"search": "x" * 1000}},
    ):
        reply = await call(ws, "records/query", **data)
        assert reply["error"]["code"] == "invalid_format", data
    assert not (await call(ws, "maintenance/clear"))["success"]


async def test_config_update_is_authoritative(hass: HomeAssistant, audit, hass_ws_client):
    ws = await hass_ws_client(hass)
    reply = await call(ws, "config/update", changes={"retention_days": 10})
    assert reply["result"]["settings"]["retention_days"] == 10
    assert audit.entry.options["retention_days"] == 10
    assert audit.runtime.store.retention_days == 10
    for bad in ({"retention_days": 0}, {"unknown": 1}):
        assert not (await call(ws, "config/update", changes=bad))["success"]


async def test_live_updates_and_unsubscribe(hass: HomeAssistant, users, audit, hass_ws_client):
    martin, _ = users
    ws = await hass_ws_client(hass)
    reply = await call(ws, "subscribe")
    assert reply["success"]
    subscription = reply["id"]
    await seed(hass, martin)
    await audit.runtime.store.async_flush()
    event = await ws.receive_json()
    assert event["event"]["event"] == "records" and event["event"]["count"] == 1
    await ws.send_json_auto_id({"type": "unsubscribe_events", "subscription": subscription})
    assert (await ws.receive_json())["success"]
    assert audit.runtime.store.subscriber_count == 0


async def test_clear_history_leaves_a_trace(hass: HomeAssistant, users, audit, hass_ws_client):
    martin, _ = users
    await seed(hass, martin)
    await audit.records()
    ws = await hass_ws_client(hass)
    assert (await call(ws, "maintenance/clear", confirm="DELETE"))["result"]["deleted"] == 1
    (marker,) = await audit.records()
    assert marker["metadata"] == {"marker": "history_cleared", "total": 1}
    assert marker["user_id"]


async def test_exports_neutralise_formulas(
    hass: HomeAssistant, users, audit, hass_ws_client, hass_client
):
    martin, _ = users
    hostile = '=HYPERLINK("http://evil","x")'
    await seed(hass, martin, hostile)
    ws = await hass_ws_client(hass)
    client = await hass_client()
    url = (await call(ws, "export", format="csv"))["result"]["url"]
    text = (await (await client.get(url)).text()).lstrip("﻿")
    (row,) = csv.DictReader(io.StringIO(text))
    assert row["entity_name"] == "'" + hostile
    assert row["previous_value"] == "off" and row["time_local"] and row["time_utc"]
    url = (await call(ws, "export", format="json"))["result"]["url"]
    data = json.loads(await (await client.get(url)).text())
    assert data["records"][0]["entity_name"] == hostile
    bad = "/api/entity_audit_log/export?" + urlencode({"filters": "{"})
    assert (await client.get(bad)).status == 400


async def test_large_export_streams_every_record(hass: HomeAssistant, audit, hass_client):
    from .test_database import record

    now = time.time()
    for index in range(1234):
        item = record(index)
        item.ts = now - index  # recent enough to survive retention
        audit.runtime.store.put(item)
    client = await hass_client()
    response = await client.get("/api/entity_audit_log/export?format=json")
    data = json.loads(await response.text())
    assert len(data["records"]) == 1234
    assert len({r["id"] for r in data["records"]}) == 1234


def test_safe_cell() -> None:
    for value in ("=1+1", "+cmd", "-cmd", "@x", "\tx", "  =x"):
        assert safe_cell(value).startswith("'"), value
    assert safe_cell(-5) == -5 and safe_cell("-5.5") == "-5.5" and safe_cell(None) == ""
    assert safe_cell(True) == "true" and safe_cell([1]) == "[1]"
