"""Filter precedence."""

from __future__ import annotations

from custom_components.entity_audit_log.filters import Filters
from custom_components.entity_audit_log.settings import Settings


def filters(**options) -> Filters:
    return Filters(Settings.from_options(options))


def test_defaults() -> None:
    f = filters()
    assert f.change_allowed("light.a", None)
    assert not f.change_allowed("sensor.a", None)
    assert not f.change_allowed("switch.a", "diagnostic")
    assert f.command_allowed("sensor.a")
    assert not f.command_allowed("entity_audit_log.x")
    assert f.attribute_allowed("climate.a", "temperature")
    assert not f.attribute_allowed("climate.a", "current_temperature")
    assert not f.attribute_allowed("light.a", "friendly_name")
    assert f.attribute_allowed("future.a", "flavour")
    assert not f.attribute_allowed("future.a", "battery_level")


def test_precedence() -> None:
    f = filters(
        excluded_domains=["light"],
        included_entities=["light.keep"],
        excluded_entities=["light.never"],
        included_domains=["sensor"],
    )
    assert f.change_allowed("light.keep", None)
    assert not f.command_allowed("light.other")
    assert f.change_allowed("sensor.a", None)
    both = filters(included_entities=["light.a"], excluded_entities=["light.a"])
    assert not both.command_allowed("light.a")


def test_allowlist_only_mode() -> None:
    f = filters(restrict_to_included=True, included_domains=["lock"])
    assert f.change_allowed("lock.a", None)
    assert not f.command_allowed("light.a")
    assert not f.domain_command_allowed("light")


def test_attribute_lists() -> None:
    f = filters(
        included_attributes=["climate.current_temperature", "x"],
        excluded_attributes=["x", "light.a:brightness"],
    )
    assert f.attribute_allowed("climate.a", "current_temperature")
    assert not f.attribute_allowed("climate.a", "x")
    assert not f.attribute_allowed("light.a", "brightness")
    assert f.attribute_allowed("light.b", "brightness")


def test_noise_filter_off_and_sources() -> None:
    f = filters(noise_filtering=False, audit_automation=False)
    assert f.change_allowed("sensor.a", None)
    assert f.attribute_allowed("climate.a", "current_temperature")
    assert not f.source_allowed("automation") and f.source_allowed("user")


def test_invalid_options_fall_back() -> None:
    s = Settings.from_options({"retention_days": -4, "queue_limit": "x", "enabled": False})
    assert (s.retention_days, s.queue_limit, s.enabled) == (365, 10000, False)
