"""Correlation rules: exact, parent, delayed, competing and ambiguous cases."""

from __future__ import annotations

from homeassistant.core import Context, HomeAssistant

from custom_components.entity_audit_log.correlation import Correlator, PendingCommand
from custom_components.entity_audit_log.domains import expected_changes, values_match

from .conftest import FakeThermostat, add_thermostats, ctx, set_temperature, triple


def command(record, context, value, created=0.0, prop="temperature"):
    return PendingCommand(
        record, "climate.a", context, "climate.set_temperature", created, 60, {prop: value}
    )


def match(
    correlator, values, context="fresh", parent=None, heuristic=True, now=1.0, allow_parent=True
):
    return correlator.match(
        "climate.a",
        values,
        context_id=context,
        parent_id=parent,
        allow_parent=allow_parent,
        allow_heuristic=heuristic,
        now=now,
    )


def test_exact_and_parent_context() -> None:
    c = Correlator()
    c.add(command("r1", "c1", 23))
    result = match(c, {"temperature": 23.0}, context="c1", heuristic=False)
    assert result.assignments[0].method == "context"
    c.add(command("r2", "c2", 25))
    result = match(c, {"temperature": 25}, context="child", parent="c2", heuristic=False)
    assert result.assignments[0].method == "parent_context"


def test_heuristic_needs_a_single_matching_request() -> None:
    c = Correlator()
    c.add(command("martin", "c1", 23))
    assert match(c, {"temperature": 18}).assignments == []
    assert match(c, {"temperature": 23}, heuristic=False).assignments == []
    assert match(c, {"temperature": 23}).assignments[0].method == "heuristic"


def test_competing_requests_are_ambiguous() -> None:
    c = Correlator()
    c.add(command("martin", "c1", 23))
    c.add(command("petra", "c2", 19))
    result = match(c, {"temperature": 19})
    assert result.assignments == []
    assert result.ambiguous == {"temperature": ["martin", "petra"]}


def test_contaminated_context_is_not_attributed() -> None:
    """Martin's delayed value arrives carrying Petra's (newer) context."""
    c = Correlator()
    c.add(command("martin", "c1", 23))
    c.add(command("petra", "c2", 19))
    result = match(c, {"temperature": 23}, context="c2")
    assert result.assignments == []
    assert "temperature" in result.ambiguous


def test_retained_context_with_a_different_value() -> None:
    c = Correlator()
    c.add(command("martin", "c1", 23))
    match(c, {"temperature": 23}, context="c1")
    result = match(c, {"temperature": 17}, context="c1")
    assert result.assignments == [] and result.retained == {"temperature"}


def test_expiry_and_noop() -> None:
    c = Correlator()
    c.add(command("r1", "c1", 23))
    noop = command("r2", "c2", 21)
    noop.already.add("temperature")
    c.add(noop)
    assert [x.record_id for x in c.expire(10)] == ["r2"]
    assert noop.final_status() == "no_change"
    (expired,) = c.expire(61)
    assert expired.final_status() == "unconfirmed"
    assert len(c) == 0


def test_bounded() -> None:
    c = Correlator(max_pending=3)
    evicted = []
    for index in range(10):
        evicted += c.add(command(f"r{index}", f"c{index}", index, created=index))
    assert len(c) == 3 and len(evicted) == 7


def test_multiple_attributes_all_required() -> None:
    c = Correlator()
    cmd = PendingCommand(
        "r", "climate.a", "c", "light.turn_on", 0, 60, {"state": "on", "brightness": 204}
    )
    c.add(cmd)
    match(c, {"state": "on"}, context="c")
    assert not cmd.confirmed
    match(c, {"brightness": 203}, context="c")
    assert cmd.confirmed


def test_expectations() -> None:
    assert expected_changes("light", "turn_on", {"brightness_pct": 80}, "light", "off") == {
        "state": "on",
        "brightness": 204,
    }
    assert expected_changes("homeassistant", "toggle", {}, "switch", "on") == {"state": "off"}
    assert expected_changes("cover", "set_cover_position", {"position": 40}, "cover", "open") == {
        "current_position": 40
    }
    assert expected_changes("remote", "send_command", {}, "remote", "on") == {}
    assert values_match("state", 21.0, "21")
    assert values_match("state", "07:30", "07:30:00")
    assert not values_match("temperature", 23, 22.5)


async def test_delayed_device_response_is_inferred(hass: HomeAssistant, users, audit, freezer):
    martin, _ = users
    thermostat = FakeThermostat()
    thermostat.immediate = False
    await add_thermostats(hass, thermostat)
    await set_temperature(hass, 23, ctx(martin))
    freezer.tick(20)  # beyond Home Assistant's context retention
    thermostat.report(target_temperature=23)
    (record,) = await audit.records()
    assert (record["status"], record["confidence"], record["actor"]) == (
        "confirmed",
        "inferred",
        "Martin",
    )
    assert any(e["code"] == "heuristic_confirmation" for e in record["evidence"])


async def test_heuristics_can_be_disabled(hass: HomeAssistant, users, freezer):
    from .conftest import setup_audit

    martin, _ = users
    thermostat = FakeThermostat()
    thermostat.immediate = False
    await add_thermostats(hass, thermostat)
    audit = await setup_audit(hass, heuristic_correlation=False)
    await set_temperature(hass, 23, ctx(martin))
    freezer.tick(20)
    thermostat.report(target_temperature=23)
    await audit.expire()
    first, second = await audit.records()
    assert first["status"] == "unconfirmed"
    assert (second["source_type"], second["user_id"]) == ("unknown", None)
    await hass.config_entries.async_unload(audit.entry.entry_id)


async def test_two_users_competing_without_context(hass: HomeAssistant, users, audit, freezer):
    martin, petra = users
    thermostat = FakeThermostat()
    thermostat.immediate = False
    await add_thermostats(hass, thermostat)
    await set_temperature(hass, 23, ctx(martin))
    freezer.tick(2)
    await set_temperature(hass, 19, ctx(petra))
    freezer.tick(20)
    thermostat.report(target_temperature=19)
    await audit.expire()
    first, second, third = await audit.records()
    assert [first["status"], second["status"]] == ["unconfirmed", "unconfirmed"]
    assert third["user_id"] is None and third["confidence"] == "unknown"
    assert set(third["metadata"]["competing_records"]) == {first["id"], second["id"]}
    store = audit.runtime.store
    related = await store.async_read(store.database.related, third["id"])
    assert {r["id"] for r in related} == {first["id"], second["id"]}


async def test_device_change_inside_context_retention(hass: HomeAssistant, users, audit, freezer):
    martin, _ = users
    thermostat = FakeThermostat()
    await add_thermostats(hass, thermostat)
    await set_temperature(hass, 23, ctx(martin))
    freezer.tick(2)
    thermostat.report(target_temperature=18)  # entity still holds Martin's context
    first, second = await audit.records()
    assert triple(first) == (21, 23, 23)
    assert (second["source_type"], second["user_id"], second["confidence"]) == (
        "unknown",
        None,
        "unknown",
    )
    assert second["evidence"][0]["code"] == "context_retained_value_differs"


async def test_different_value_never_confirms(hass: HomeAssistant, users, audit, freezer):
    martin, _ = users
    thermostat = FakeThermostat()
    thermostat.immediate = False
    await add_thermostats(hass, thermostat)
    await set_temperature(hass, 23, ctx(martin))
    freezer.tick(1)
    thermostat.async_set_context(Context(user_id=martin.id))
    freezer.tick(20)
    thermostat.report(target_temperature=22.5)
    await audit.expire()
    first, second = await audit.records()
    assert (first["status"], first["observed_value"]) == ("unconfirmed", None)
    assert second["observed_value"] == 22.5 and second["user_id"] is None
