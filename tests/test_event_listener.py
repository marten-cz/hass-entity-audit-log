"""Event capture."""

from __future__ import annotations

import pytest
from homeassistant.core import Context, HomeAssistant, SupportsResponse
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from .conftest import (
    FakeThermostat,
    add_thermostats,
    change,
    ctx,
    set_temperature,
    setup_audit,
    triple,
)


async def test_user_call_and_attribute_only_change(hass: HomeAssistant, users, audit):
    martin, _ = users
    await add_thermostats(hass, FakeThermostat())
    await set_temperature(hass, 23, ctx(martin))
    (record,) = await audit.records()
    assert record["kind"] == "command"
    assert record["username"] == "Martin"
    assert record["service_name"] == "set_temperature"
    assert record["service_data"] == {"entity_id": "climate.living_room", "temperature": 23}
    assert record["property"] == "temperature"
    assert triple(record) == (21, 23, 23)
    assert record["status"] == "confirmed"
    assert record["request_ts"] <= record["confirm_ts"]


async def test_multi_entity_area_and_device_targets(hass: HomeAssistant, users, audit):
    martin, _ = users
    entry = MockConfigEntry(domain="test")
    entry.add_to_hass(hass)
    area = ar.async_get(hass).async_create("Upstairs")
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={("test", "d1")}
    )
    registry = er.async_get(hass)
    for name in ("a", "b", "c"):
        registry.async_get_or_create("climate", "climate", name.upper(), suggested_object_id=name)
    await add_thermostats(hass, *(FakeThermostat(n.upper()) for n in ("a", "b", "c")))
    registry.async_update_entity("climate.a", area_id=area.id)
    registry.async_update_entity("climate.b", device_id=device.id)

    async def call(data):
        await hass.services.async_call(
            "climate",
            "set_temperature",
            {"temperature": 18, **data},
            blocking=True,
            context=ctx(martin),
        )

    await call({"area_id": area.id})
    records = await audit.records()
    assert [r["entity_id"] for r in records] == ["climate.a"]
    assert records[0]["area_id"] == area.id

    await call({"device_id": device.id})
    assert (await audit.records())[-1]["entity_id"] == "climate.b"

    await call({"entity_id": ["climate.a", "climate.c"]})
    records = (await audit.records())[2:]
    assert {r["entity_id"] for r in records} == {"climate.a", "climate.c"}
    assert len({r["correlation_id"] for r in records}) == 1
    statuses = {r["entity_id"]: r["status"] for r in records}
    assert statuses["climate.c"] == "confirmed"
    assert statuses["climate.a"] == "pending"  # already at 18: nothing will change
    await audit.expire()
    statuses = {r["entity_id"]: r["status"] for r in (await audit.records())[2:]}
    assert statuses["climate.a"] == "no_change"


async def test_new_entities_and_telemetry(hass: HomeAssistant, audit):
    hass.states.async_set("switch.new", "off")
    hass.states.async_set("switch.new", "on")
    hass.states.async_set("sensor.power", "1")
    hass.states.async_set("sensor.power", "2")
    hass.states.async_set("future_domain.thing", "a")
    hass.states.async_set("future_domain.thing", "b")
    hass.states.async_set("switch.new", "on", {"battery_level": 4})
    records = await audit.records()
    assert [(r["entity_id"], r["status"], r["source_type"]) for r in records] == [
        ("switch.new", "observed", "unknown")
    ]


async def test_generic_domain_command_uses_fallback(hass: HomeAssistant, users, audit):
    martin, _ = users

    async def handler(call):
        hass.states.async_set("future_domain.thing", "b", context=call.context)

    hass.services.async_register("future_domain", "poke", handler)
    hass.states.async_set("future_domain.thing", "a")
    await hass.services.async_call(
        "future_domain",
        "poke",
        {"entity_id": "future_domain.thing", "note": "private text"},
        blocking=True,
        context=ctx(martin),
    )
    (record,) = await audit.records()
    assert record["status"] == "confirmed"
    assert (record["previous_value"], record["observed_value"]) == ("a", "b")
    assert record["service_data"]["note"] == "**REDACTED**"


async def test_automation_and_script_chain(hass: HomeAssistant, users, audit):
    martin, _ = users
    await add_thermostats(hass, FakeThermostat())
    assert await async_setup_component(
        hass,
        "script",
        {
            "script": {
                "evening": {
                    "alias": "Evening Heating Script",
                    "sequence": [
                        {
                            "action": "climate.set_temperature",
                            "data": {"entity_id": "climate.living_room", "temperature": 22},
                        }
                    ],
                }
            }
        },
    )
    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": {
                "alias": "Night Mode",
                "triggers": {"trigger": "event", "event_type": "night"},
                "actions": {"action": "script.evening"},
            }
        },
    )
    await hass.services.async_call("script", "evening", {}, blocking=True, context=ctx(martin))
    records = await audit.records()
    run, effect = records
    assert (run["entity_id"], run["kind"], run["status"]) == (
        "script.evening",
        "execution",
        "confirmed",
    )
    assert (effect["actor"], effect["source_type"]) == ("Martin", "user")
    assert effect["source_name"] == "Evening Heating Script"
    assert effect["script_id"] == "script.evening"
    assert effect["status"] == "confirmed"
    assert [c["property"] for c in run["changes"]] == ["execution"]
    assert run["correlation_id"] == effect["correlation_id"]

    hass.data["entity_components"]["climate"].get_entity("climate.living_room").report(
        target_temperature=15
    )
    await audit.expire()
    hass.bus.async_fire("night")
    await hass.async_block_till_done()
    records = (await audit.records())[-3:]
    assert [r["entity_id"] for r in records] == [
        "automation.night_mode",
        "script.evening",
        "climate.living_room",
    ]
    effect = records[-1]
    assert (effect["actor"], effect["source_type"]) == ("Night Mode", "automation")
    assert effect["source_name"] == "Evening Heating Script"
    assert effect["automation_id"] == "automation.night_mode"
    assert effect["user_id"] is None


async def test_manual_automation_trigger_keeps_the_user(hass: HomeAssistant, users, audit):
    martin, _ = users
    await add_thermostats(hass, FakeThermostat())
    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": {
                "alias": "Boost",
                "triggers": {"trigger": "event", "event_type": "never"},
                "actions": {
                    "action": "climate.set_temperature",
                    "data": {"entity_id": "climate.living_room", "temperature": 25},
                },
            }
        },
    )
    await hass.services.async_call(
        "automation",
        "trigger",
        {"entity_id": "automation.boost"},
        blocking=True,
        context=ctx(martin),
    )
    run, effect = await audit.records()
    assert (run["kind"], run["status"], run["actor"]) == ("execution", "confirmed", "Martin")
    assert (effect["actor"], effect["source_type"], effect["source_name"]) == (
        "Martin",
        "user",
        "Boost",
    )


async def test_previous_value_when_automation_reacts_to_a_state(hass: HomeAssistant, audit):
    """Nested events are queued: hass.states is ahead of the event being handled."""
    thermostat = FakeThermostat()
    await add_thermostats(hass, thermostat)
    hass.states.async_set("input_boolean.eco", "off")
    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": {
                "alias": "Eco",
                "triggers": {"trigger": "state", "entity_id": "input_boolean.eco", "to": "on"},
                "actions": {
                    "action": "climate.set_temperature",
                    "data": {"entity_id": "climate.living_room", "temperature": 17},
                },
            }
        },
    )
    hass.states.async_set("input_boolean.eco", "on")
    records = await audit.records(entity_ids=["climate.living_room"])
    assert [(*triple(r), r["status"]) for r in records] == [(21, 17, 17, "confirmed")]


async def test_availability_and_transitions(hass: HomeAssistant, audit):
    hass.states.async_set("cover.door", "closed", {"current_position": 0})
    hass.states.async_set("cover.door", "unavailable")
    hass.states.async_set("cover.door", "closed", {"current_position": 0})
    assert await audit.records() == []
    hass.states.async_set("cover.door", "opening", {"current_position": 10})
    hass.states.async_set("cover.door", "opening", {"current_position": 60})
    hass.states.async_set("cover.door", "open", {"current_position": 100})
    (record,) = await audit.records()
    assert (record["previous_value"], record["observed_value"]) == ("closed", "open")
    assert change(record, "current_position")["previous"] == 0
    hass.states.async_set("cover.door", "unavailable")
    hass.states.async_set("cover.door", "closed", {"current_position": 0})
    assert len(await audit.records()) == 2


async def test_slow_cover_command(hass: HomeAssistant, users, audit, freezer):
    martin, _ = users

    async def handler(call):
        hass.states.async_set(
            "cover.door", "opening", {"current_position": 5}, context=call.context
        )

    hass.services.async_register("cover", "open_cover", handler)
    hass.states.async_set("cover.door", "closed", {"current_position": 0})
    await hass.services.async_call(
        "cover", "open_cover", {"entity_id": "cover.door"}, blocking=True, context=ctx(martin)
    )
    (record,) = await audit.records()
    assert record["status"] == "pending"
    freezer.tick(20)
    hass.states.async_set("cover.door", "opening", {"current_position": 70}, context=Context())
    hass.states.async_set("cover.door", "open", {"current_position": 100}, context=Context())
    (record,) = await audit.records()
    assert (record["status"], record["confidence"]) == ("confirmed", "inferred")
    assert (record["previous_value"], record["observed_value"]) == ("closed", "open")


async def test_disabled_sources_and_global_switch(hass: HomeAssistant, users):
    martin, _ = users
    await add_thermostats(hass, FakeThermostat())
    audit = await setup_audit(hass, audit_user=False)
    await set_temperature(hass, 23, ctx(martin))
    assert await audit.records() == []
    hass.config_entries.async_update_entry(audit.entry, options={"enabled": False})
    await hass.async_block_till_done()
    await set_temperature(hass, 24, ctx(martin))
    assert await audit.records() == []
    await hass.config_entries.async_unload(audit.entry.entry_id)


async def test_own_domain_and_internal_calls_ignored(hass: HomeAssistant, audit):
    hass.services.async_register("entity_audit_log", "noop", lambda call: None)
    hass.services.async_register("custom", "internal", lambda call: None)
    await hass.services.async_call("entity_audit_log", "noop", blocking=True)
    await hass.services.async_call("custom", "internal", {"entity_id": "switch.x"}, blocking=True)
    assert await audit.records() == []


async def test_rate_protection_leaves_a_marker(hass: HomeAssistant, freezer):
    audit = await setup_audit(hass, rate_limit_per_minute=5)
    hass.states.async_set("switch.flap", "off")
    for index in range(30):
        hass.states.async_set("switch.flap", "on" if index % 2 == 0 else "off")
    assert len(await audit.records()) == 5
    freezer.tick(61)
    await audit.expire(0)
    records = await audit.records()
    marker = records[-1]
    assert marker["kind"] == "system"
    assert marker["metadata"]["total"] == 25
    assert audit.runtime.engine.counters["rate_limited"] == 25
    await hass.config_entries.async_unload(audit.entry.entry_id)


@pytest.mark.parametrize("record_reads", [False, True])
async def test_read_only_calls(hass: HomeAssistant, users, record_reads):
    martin, _ = users
    audit = await setup_audit(hass, record_read_only_calls=record_reads)

    async def handler(call):
        return {}

    hass.services.async_register("delayed_action", "list", handler)
    hass.services.async_register("custom", "get_config", handler)
    hass.services.async_register(
        "custom", "history", handler, supports_response=SupportsResponse.ONLY
    )
    hass.services.async_register("custom", "getaway", handler)
    for domain, service in (("delayed_action", "list"), ("custom", "get_config")):
        await hass.services.async_call(domain, service, blocking=True, context=ctx(martin))
    await hass.services.async_call(
        "custom", "history", blocking=True, context=ctx(martin), return_response=True
    )
    await hass.services.async_call("custom", "getaway", blocking=True, context=ctx(martin))
    recorded = {record["service_name"] for record in await audit.records()}
    assert recorded == (
        {"list", "get_config", "history", "getaway"} if record_reads else {"getaway"}
    )
    await hass.config_entries.async_unload(audit.entry.entry_id)


async def test_change_caused_by_a_read_only_call_is_still_recorded(
    hass: HomeAssistant, users, audit
):
    martin, _ = users
    hass.states.async_set("switch.pump", "off")

    async def handler(call):
        hass.states.async_set("switch.pump", "on", context=call.context)

    hass.services.async_register("custom", "get_and_start", handler)
    await hass.services.async_call("custom", "get_and_start", blocking=True, context=ctx(martin))
    (record,) = await audit.records()
    assert record["kind"] == "change"
    assert record["username"] == "Martin"
    assert triple(record)[0] == "off"
