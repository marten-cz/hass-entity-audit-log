"""Configuration, options and lifecycle."""

from __future__ import annotations

from pathlib import Path

from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.setup import async_setup_component

from custom_components.entity_audit_log.const import DB_FILENAME, DOMAIN, PANEL_URL_PATH

from .conftest import ctx, setup_audit


async def test_install_options_reload_remove(hass: HomeAssistant, users):
    martin, _ = users
    assert await async_setup_component(hass, "homeassistant", {})
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            "audit_user": True,
            "audit_automation": True,
            "audit_script": False,
            "audit_unattributed": False,
            "retention_days": 30,
            "noise_filtering": True,
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    entry = result["result"]
    assert entry.state is ConfigEntryState.LOADED
    assert entry.options["audit_unknown"] is False and entry.options["retention_days"] == 30
    panel = hass.data["frontend_panels"][PANEL_URL_PATH]
    assert panel.require_admin and panel.sidebar_title == "Audit Log"

    again = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert again["type"] is FlowResultType.ABORT

    flow = await hass.config_entries.options.async_init(entry.entry_id)
    assert flow["type"] is FlowResultType.MENU
    flow = await hass.config_entries.options.async_configure(
        flow["flow_id"], {"next_step_id": "filtering"}
    )
    flow = await hass.config_entries.options.async_configure(
        flow["flow_id"],
        {
            "noise_filtering": True,
            "restrict_to_included": False,
            "record_text_values": False,
            "excluded_domains": ["light"],
        },
    )
    assert flow["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.runtime_data.settings.excluded_domains == ["light"]
    assert entry.options["retention_days"] == 30

    for section in ("general", "sources", "storage", "advanced"):
        flow = await hass.config_entries.options.async_init(entry.entry_id)
        flow = await hass.config_entries.options.async_configure(
            flow["flow_id"], {"next_step_id": section}
        )
        flow = await hass.config_entries.options.async_configure(flow["flow_id"], {})
        assert flow["type"] is FlowResultType.CREATE_ENTRY, section

    hass.states.async_set("switch.x", "off")
    hass.states.async_set("switch.x", "on", context=ctx(martin))
    path = Path(hass.config.path(".storage", DB_FILENAME))
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert PANEL_URL_PATH not in hass.data["frontend_panels"]
    assert path.exists() and oct(path.stat().st_mode)[-3:] == "600"
    assert await hass.config_entries.async_setup(entry.entry_id)
    store = entry.runtime_data.store
    assert (await store.async_read(store.database.query, {}))["total"] == 1
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert path.exists()


async def test_final_write_flushes(hass: HomeAssistant):
    audit = await setup_audit(hass)
    hass.states.async_set("switch.x", "off")
    hass.states.async_set("switch.x", "on")
    store = audit.runtime.store
    hass.bus.async_fire("homeassistant_final_write")
    await hass.async_block_till_done()
    assert store.queue_size == 0 and audit.runtime.stopped
    await hass.config_entries.async_unload(audit.entry.entry_id)


async def test_diagnostics_contain_no_records(hass: HomeAssistant, audit):
    from custom_components.entity_audit_log.diagnostics import (
        async_get_config_entry_diagnostics,
    )

    hass.states.async_set("switch.private_name", "off")
    hass.states.async_set("switch.private_name", "on")
    await audit.records()
    result = await async_get_config_entry_diagnostics(hass, audit.entry)
    assert result["storage"]["records"] == 1
    assert "private_name" not in str(result)


async def test_backup_hooks(hass: HomeAssistant, audit):
    from custom_components.entity_audit_log.backup import async_post_backup, async_pre_backup

    await async_pre_backup(hass)
    hass.states.async_set("switch.x", "off")
    hass.states.async_set("switch.x", "on")
    assert audit.runtime.store.queue_size == 1
    await async_post_backup(hass)
    assert len(await audit.records()) == 1
