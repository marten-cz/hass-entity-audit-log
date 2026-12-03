"""Storage: persistence, pagination, filtering, migrations, failures."""

from __future__ import annotations

import asyncio
import sqlite3

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir

from custom_components.entity_audit_log.const import DOMAIN
from custom_components.entity_audit_log.database import Database
from custom_components.entity_audit_log.migrations import (
    MIGRATIONS,
    SCHEMA_VERSION,
    SchemaTooNewError,
    migrate,
)
from custom_components.entity_audit_log.models import Attribution, AuditRecord, Change
from custom_components.entity_audit_log.store import AuditStore, serialize


def record(index: int, **kwargs) -> AuditRecord:
    values = {
        "entity_id": f"light.l{index % 3}",
        "entity_name": f"Lamp {index % 3}",
        "domain": "light",
        "attribution": Attribution("user", "verified", "Martin", user_id="u1", username="Martin"),
        "changes": [Change("state", "off", "on", "on", has_requested=True, has_observed=True)],
        **kwargs,
    }
    return AuditRecord(f"r{index:05}", 1000.0 + index, **values)


@pytest.fixture
def db(tmp_path):
    database = Database(tmp_path / "a.db")
    conn = database.open()
    yield database, conn
    conn.close()


def test_pagination_filtering_sorting_and_update(db) -> None:
    database, conn = db
    database.write(conn, [serialize(record(i)) for i in range(120)])
    page = database.query(conn, {}, page=3, page_size=50)
    assert page["total"] == 120 and len(page["records"]) == 20
    assert database.query(conn, {"entity_ids": ["light.l1"]})["total"] == 40
    assert database.query(conn, {"properties": ["state"], "start": 1100})["total"] == 20
    assert database.query(conn, {"search": "lamp 2 martin"})["total"] == 40
    ascending = database.query(conn, {}, sort="entity", descending=False, page_size=25)
    assert ascending["records"][0]["entity_name"] == "Lamp 0"
    updated = record(5)
    updated.status = "confirmed"
    database.write(conn, [serialize(updated)])
    assert database.get(conn, "r00005")["status"] == "confirmed"
    assert database.query(conn, {})["total"] == 120


def test_values_keep_their_types(db) -> None:
    database, conn = db
    item = record(
        1,
        changes=[
            Change("rgb_color", [1, 2, 3], {"a": 1}, True, has_requested=True, has_observed=True)
        ],
    )
    database.write(conn, [serialize(item)])
    stored = database.get(conn, item.id)
    assert stored["previous_value"] == [1, 2, 3]
    assert stored["requested_value"] == {"a": 1}
    assert stored["observed_value"] is True


@pytest.mark.parametrize("hostile", ["'; DROP TABLE records; --", "%", "_", "\\", '" OR 1=1 --'])
def test_injection_is_inert(db, hostile) -> None:
    database, conn = db
    database.write(conn, [serialize(record(1))])
    for key in ("entity_ids", "user_ids", "properties", "actors"):
        assert database.query(conn, {key: [hostile]})["total"] == 0
    assert database.query(conn, {"search": hostile})["total"] == 0
    assert database.query(conn, {"context_id": hostile})["total"] == 0
    assert database.query(conn, {})["total"] == 1


def test_ordinary_pages_use_indexes(db) -> None:
    _, conn = db
    for where in ("", "WHERE entity_id = 'a'", "WHERE user_id = 'a'", "WHERE ts >= 5"):
        plan = " ".join(
            r[3]
            for r in conn.execute(
                f"EXPLAIN QUERY PLAN SELECT * FROM records {where} "
                "ORDER BY ts DESC, id DESC LIMIT 50"
            )
        )
        assert "USING INDEX" in plan and "TEMP B-TREE" not in plan, plan


def test_migrations(tmp_path) -> None:
    conn = sqlite3.connect(tmp_path / "m.db", isolation_level=None)
    assert migrate(conn) == SCHEMA_VERSION
    assert migrate(conn) == SCHEMA_VERSION
    upgraded = (*MIGRATIONS, (SCHEMA_VERSION + 1, ("CREATE TABLE extra (x)",)))
    assert migrate(conn, upgraded) == SCHEMA_VERSION + 1
    broken = (*upgraded, (SCHEMA_VERSION + 2, ("CREATE TABLE y (x)", "NOT SQL")))
    with pytest.raises(sqlite3.OperationalError):
        migrate(conn, broken)
    assert conn.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION + 1
    assert not conn.execute("SELECT 1 FROM sqlite_master WHERE name='y'").fetchone()
    with pytest.raises(SchemaTooNewError):
        migrate(conn)
    conn.close()


def test_corrupt_file_is_preserved(tmp_path) -> None:
    path = tmp_path / "a.db"
    path.write_bytes(b"this is not a database" * 500)
    database = Database(path)
    database.open().close()
    assert database.recovered_from
    assert any(".corrupt-" in p.name for p in tmp_path.iterdir())


async def make_store(hass, tmp_path, **kwargs) -> AuditStore:
    store = AuditStore(
        hass,
        str(tmp_path / "s.db"),
        **{"queue_limit": 100, "retention_days": 100000, "max_size_mb": 500, **kwargs},
    )
    await store.async_start()
    return store


async def total(store: AuditStore) -> int:
    return (await store.async_read(store.database.query, {}))["total"]


async def test_persistence_and_graceful_shutdown(hass: HomeAssistant, tmp_path):
    store = await make_store(hass, tmp_path)
    pending = record(1, status="pending")
    store.put(pending)
    store.put(record(2))
    await store.async_stop()  # nothing was explicitly flushed
    store = await make_store(hass, tmp_path)
    assert await total(store) == 2
    stored = await store.async_read(store.database.get, pending.id)
    assert stored["status"] == "unconfirmed" and stored["metadata"]["interrupted"] is True
    await store.async_stop()


async def test_full_queue_is_counted_and_marked(hass: HomeAssistant, tmp_path):
    store = await make_store(hass, tmp_path, queue_limit=100)
    await store.async_pause()
    results = [store.put(record(i)) for i in range(130)]
    assert results.count(False) == 30
    assert store.put(record(0, status="confirmed"))  # updates need no room
    assert store.health()["dropped_total"] == 30
    assert ir.async_get(hass).async_get_issue(DOMAIN, "queue_full")
    await store.async_resume()
    await store.async_flush()
    result = await store.async_read(store.database.query, {"kinds": ["system"]})
    assert result["records"][0]["metadata"]["total"] == 30
    assert not ir.async_get(hass).async_get_issue(DOMAIN, "queue_full")
    await store.async_stop()


async def test_write_errors_are_retried(hass: HomeAssistant, tmp_path, monkeypatch):
    store = await make_store(hass, tmp_path)
    real = store.database.write

    def fail(conn, rows):
        raise sqlite3.OperationalError("database or disk is full")

    monkeypatch.setattr(store.database, "write", fail)
    store.put(record(1))
    await store.async_flush()
    assert store.queue_size == 1 and not store.health()["healthy"]
    monkeypatch.setattr(store.database, "write", real)
    await store.async_flush()
    assert await total(store) == 1 and store.health()["healthy"]
    await store.async_stop()


async def test_concurrent_reads_and_writes(hass: HomeAssistant, tmp_path):
    store = await make_store(hass, tmp_path, queue_limit=5000)

    async def writer(offset):
        for i in range(200):
            store.put(record(offset + i))
            if i % 20 == 0:
                await store.async_flush()

    async def reader():
        for _ in range(30):
            await total(store)

    await asyncio.gather(writer(0), writer(1000), reader(), reader())
    await store.async_flush()
    assert await total(store) == 400
    assert await store.async_integrity_check() == "ok"
    await store.async_stop()
