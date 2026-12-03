"""The primary acceptance scenario, end to end inside Home Assistant."""

from __future__ import annotations

import csv
import io

from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component

from .conftest import (
    FakeThermostat,
    add_thermostats,
    ctx,
    set_temperature,
    setup_audit,
    triple,
)

THERMOSTAT = "climate.living_room"


async def test_acceptance_scenario(
    hass: HomeAssistant,
    users,
    freezer,
    hass_ws_client,
    hass_client,
    hass_admin_user,
    hass_read_only_access_token,
) -> None:
    martin, petra = users
    thermostat = FakeThermostat()
    await add_thermostats(hass, thermostat)
    audit = await setup_audit(hass)

    async def step(seconds: int = 30) -> None:
        freezer.tick(seconds)
        await audit.expire(0)

    await step()
    await set_temperature(hass, 23, ctx(martin))
    await step()
    await set_temperature(hass, 19, ctx(petra))
    await step()

    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": {
                "alias": "Heating automation",
                "id": "heating",
                "triggers": {"trigger": "event", "event_type": "heat_now"},
                "actions": {
                    "action": "climate.set_temperature",
                    "data": {"entity_id": THERMOSTAT, "temperature": 20},
                },
            }
        },
    )
    hass.bus.async_fire("heat_now")
    await hass.async_block_till_done()
    await step()

    # Routine telemetry must not appear.
    for value in (20.1, 20.2, 20.4, 20.9):
        thermostat.report(current_temperature=value)
        await step(10)

    await step(120)
    thermostat.report(target_temperature=22)
    await step()

    thermostat.responsive = False
    await set_temperature(hass, 24, ctx(martin))
    await step(120)
    await audit.expire(0)
    await audit.reload()  # restart of the integration against the same database

    records = await audit.records(entity_ids=[THERMOSTAT])
    summary = [(r["actor"], *triple(r), r["status"]) for r in records]
    assert summary == [
        ("Martin", 21, 23, 23, "confirmed"),
        ("Petra", 23, 19, 19, "confirmed"),
        ("Heating automation", 19, 20, 20, "confirmed"),
        (None, 20, None, 22, "observed"),
        ("Martin", 22, 24, None, "unconfirmed"),
    ]
    assert [r["source_type"] for r in records] == [
        "user",
        "user",
        "automation",
        "unknown",
        "user",
    ]
    assert [r["confidence"] for r in records] == [
        "verified",
        "verified",
        "verified",
        "unknown",
        "verified",
    ]
    assert all(r["unit"] == "°C" for r in records)
    assert all(r["context_id"] and r["correlation_id"] for r in records)
    assert len(await audit.records()) == 6  # plus the automation execution itself

    # Filtering by user, entity, property and date range.
    assert len(await audit.records(user_ids=[martin.id])) == 2
    assert len(await audit.records(properties=["temperature"])) == 5
    first, last = records[0]["ts"], records[-1]["ts"]
    assert len(await audit.records(entity_ids=[THERMOSTAT], start=first, end=last)) == 4

    ws = await hass_ws_client(hass)
    await ws.send_json_auto_id(
        {
            "type": "entity_audit_log/records/query",
            "filters": {"user_ids": [martin.id], "properties": ["temperature"]},
        }
    )
    reply = await ws.receive_json()
    assert reply["success"] and reply["result"]["total"] == 2

    await ws.send_json_auto_id(
        {
            "type": "entity_audit_log/export",
            "format": "csv",
            "filters": {"user_ids": [martin.id]},
        }
    )
    url = (await ws.receive_json())["result"]["url"]
    client = await hass_client()
    response = await client.get(url)
    assert response.status == 200
    rows = list(csv.DictReader(io.StringIO((await response.text()).lstrip("﻿"))))
    assert {r["username"] for r in rows} == {"Martin"}
    assert sorted(r["observed_value"] for r in rows) == ["", "23.0"]

    reader = await hass_ws_client(hass, hass_read_only_access_token)
    await reader.send_json_auto_id({"type": "entity_audit_log/records/query"})
    assert (await reader.receive_json())["error"]["code"] == "unauthorized"

    await hass.config_entries.async_unload(audit.entry.entry_id)
