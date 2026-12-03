"""Attribution rules."""

from __future__ import annotations

from homeassistant.core import Context, HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.entity_audit_log.source_resolver import Mechanism, SourceResolver

from .conftest import ctx, setup_audit


class Users:
    def name(self, user_id):
        return {"u1": "Martin", "sys": "Supervisor"}.get(user_id)

    def is_system(self, user_id):
        return user_id == "sys"


def resolver(**kwargs) -> SourceResolver:
    return SourceResolver(Users(), **kwargs)


def test_user_system_unknown() -> None:
    r = resolver()
    assert r.resolve("c", None, "u1").source_type == "user"
    assert r.resolve("c", None, "sys").source_type == "system"
    unknown = r.resolve("c", None, None)
    assert (unknown.source_type, unknown.actor, unknown.confidence) == ("unknown", None, "unknown")
    assert r.resolve("c", "missing", None).evidence[0]["code"] == "parent_not_observed"


def test_automation_triggered_by_a_user_change_is_not_the_user() -> None:
    r = resolver()
    r.touch("user", None, "u1", 0)
    r.touch("auto", "user", None, 1).automation = Mechanism("automation.x", "X")
    result = r.resolve("auto", "user", None)
    assert (result.source_type, result.actor, result.user_id) == ("automation", "X", None)
    assert {"code": "triggered_by_change_from", "user": "Martin"} in result.evidence
    assert r.correlation_id("auto", "user") == "user"


def test_nested_chain_and_inheritance() -> None:
    r = resolver()
    info = r.touch("auto", None, None, 0)
    info.automation = Mechanism("automation.x", "X")
    info.scripts += [Mechanism("script.a", "A"), Mechanism("script.b", "B")]
    result = r.resolve("auto", None, None)
    assert (result.actor, result.source_name, result.script_id) == ("X", "B", "script.b")
    r.script_finished("script.b")
    assert r.resolve("auto", None, None).source_name == "A"
    r.script_finished("script.a")
    assert r.resolve("auto", None, None).script_id is None
    child = r.resolve("child", "auto", None)
    assert (child.source_type, child.confidence) == ("automation", "inferred")


def test_cache_is_bounded() -> None:
    r = resolver(max_contexts=10)
    for index in range(100):
        r.touch(str(index), None, None, index)
    assert len(r) == 10
    r.prune(10**9)
    assert len(r) == 0


async def test_direct_state_write_is_api(hass: HomeAssistant, users, audit):
    martin, _ = users
    hass.states.async_set("switch.x", "off")
    hass.states.async_set("switch.x", "on", context=ctx(martin))
    (record,) = await audit.records()
    assert (record["source_type"], record["confidence"], record["username"]) == (
        "api",
        "inferred",
        "Martin",
    )


async def test_username_is_historical(hass: HomeAssistant, users, audit):
    martin, _ = users
    hass.states.async_set("switch.x", "off")
    hass.states.async_set("switch.x", "on", context=ctx(martin))
    await hass.auth.async_update_user(martin, name="Martin K")
    await hass.async_block_till_done()
    hass.states.async_set("switch.x", "off", context=ctx(martin))
    await hass.auth.async_remove_user(martin)
    await hass.async_block_till_done()
    assert [r["username"] for r in await audit.records()] == ["Martin", "Martin K"]


async def test_user_created_after_setup(hass: HomeAssistant, audit):
    late = await hass.auth.async_create_user("Late")
    hass.states.async_set("switch.x", "off")
    hass.states.async_set("switch.x", "on", context=Context(user_id=late.id))
    (record,) = await audit.records()
    assert record["username"] == "Late"


async def test_device_is_only_claimed_when_opted_in(hass: HomeAssistant):
    entry = MockConfigEntry(domain="test")
    entry.add_to_hass(hass)
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={("test", "d")}
    )
    er.async_get(hass).async_get_or_create(
        "switch", "test", "1", suggested_object_id="plug", device_id=device.id
    )
    audit = await setup_audit(hass)
    hass.states.async_set("switch.plug", "off")
    hass.states.async_set("switch.plug", "on")
    assert (await audit.records())[0]["source_type"] == "unknown"
    hass.config_entries.async_update_entry(audit.entry, options={"classify_device_changes": True})
    await hass.async_block_till_done()
    hass.states.async_set("switch.plug", "off")
    record = (await audit.records())[1]
    assert (record["source_type"], record["confidence"]) == ("device", "inferred")
    await hass.config_entries.async_unload(audit.entry.entry_id)
