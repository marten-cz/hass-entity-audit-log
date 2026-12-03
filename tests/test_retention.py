"""Retention and size management."""

from __future__ import annotations

import time

from homeassistant.core import HomeAssistant

from custom_components.entity_audit_log.database import Database
from custom_components.entity_audit_log.store import serialize

from .test_database import make_store, record, total


async def test_age_retention(hass: HomeAssistant, tmp_path):
    store = await make_store(hass, tmp_path, retention_days=30)
    now = time.time()
    for index, age in enumerate((1, 29, 31, 400)):
        item = record(index)
        item.ts = now - age * 86400
        store.put(item)
    assert (await store.async_cleanup())["expired"] in (0, 2)  # may have run already
    assert await total(store) == 2
    await store.async_stop()


def test_size_limit_removes_oldest(tmp_path) -> None:
    database = Database(tmp_path / "a.db")
    conn = database.open()
    rows = []
    for index in range(6000):
        item = record(index)
        item.metadata = {"pad": "x" * 600}
        rows.append(serialize(item))
    database.write(conn, rows)
    database.compact(conn)
    before = database.size()
    limit = before // 2
    deleted = database.enforce_size(conn, limit)
    assert deleted > 0 and database.size() <= limit < before
    assert database.query(conn, {}, descending=False)["records"][0]["id"] > "r00000"
    assert database.query(conn, {})["records"][0]["id"] == "r05999"
    conn.close()
