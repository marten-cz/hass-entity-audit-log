"""Benchmarks (not collected by default).

    pytest tests/bench_performance.py -s -o python_files=bench_*.py --show-capture=no

``BENCH_ROWS`` sets the database size for the query benchmark (default 500000).
"""

from __future__ import annotations

import gc
import os
import platform
import time
import tracemalloc
from datetime import UTC

from homeassistant.core import Context, HomeAssistant

from custom_components.entity_audit_log import statistics
from custom_components.entity_audit_log.database import Database
from custom_components.entity_audit_log.store import serialize

from .conftest import setup_audit
from .test_database import record

ENTITIES = 200
EVENTS = 20000


async def drive(hass: HomeAssistant, domain: str, user, rounds: int) -> tuple[float, float]:
    wall, cpu = time.perf_counter(), time.process_time()
    for index in range(rounds):
        entity = f"{domain}.e{index % ENTITIES}"
        value = "on" if (index // ENTITIES) % 2 == 0 else "off"
        if user:
            await hass.services.async_call(
                "switch",
                f"turn_{value}",
                {"entity_id": entity},
                blocking=True,
                context=Context(user_id=user.id),
            )
        else:
            hass.states.async_set(entity, value, {"n": index})
        if index % 500 == 499:
            await hass.async_block_till_done()
    await hass.async_block_till_done()
    return time.perf_counter() - wall, time.process_time() - cpu


async def test_event_throughput(hass: HomeAssistant, users) -> None:
    martin, _ = users
    print(f"\nload average at start: {os.getloadavg()[0]:.1f}")

    async def handler(call):
        state = "on" if call.service == "turn_on" else "off"
        hass.states.async_set(call.data["entity_id"], state, context=call.context)

    hass.services.async_register("switch", "turn_on", handler)
    hass.services.async_register("switch", "turn_off", handler)
    for domain in ("switch", "sensor"):
        for index in range(ENTITIES):
            hass.states.async_set(f"{domain}.e{index}", "off")

    base_commands = await drive(hass, "switch", martin, EVENTS // 4)
    base_telemetry = await drive(hass, "sensor", None, EVENTS)

    audit = await setup_audit(hass, rate_limit_per_minute=10000, queue_limit=100000)
    store = audit.runtime.store
    telemetry = await drive(hass, "sensor", None, EVENTS)
    assert (await store.async_read(store.database.query, {}))["total"] == 0

    gc.collect()
    tracemalloc.start()
    before = tracemalloc.get_traced_memory()[0]
    size_before = store.database.size()
    commands = await drive(hass, "switch", martin, EVENTS // 4)
    flush = time.perf_counter()
    await store.async_flush()
    flush = time.perf_counter() - flush
    gc.collect()
    held, peak = tracemalloc.get_traced_memory()
    pending = audit.runtime.engine.pending_count
    await audit.expire()
    await store.async_flush()
    gc.collect()
    after_expiry = tracemalloc.get_traced_memory()[0]
    tracemalloc.stop()
    await store.async_write_call(store.database.compact)
    count = (await store.async_read(store.database.query, {}))["total"]
    assert store.health()["dropped_total"] == 0

    print(
        f"\n{platform.machine()} {platform.processor()} cores={os.cpu_count()} "
        f"python={platform.python_version()}"
    )
    n = EVENTS
    print(
        f"ignored telemetry: +{(telemetry[1] - base_telemetry[1]) / n * 1e6:.1f} us CPU per event "
        f"({n} events)"
    )
    c = EVENTS // 4
    print(
        f"audited user commands: +{(commands[1] - base_commands[1]) / c * 1e6:.0f}"
        " us CPU per command "
        f"(call + state change), {c / commands[0]:.0f} commands/s sustained, {count} records, "
        "0 dropped, final flush {:.2f}s".format(flush)
    )
    print("(tracemalloc is active during the audited run, which inflates its CPU figure)")
    print(
        f"memory: {(held - before) / 1e6:.1f} MB held with {pending} pending commands, "
        f"peak {peak / 1e6:.1f} MB, {(after_expiry - before) / 1e6:.1f} MB after expiry"
    )
    print(
        f"database growth: {(store.database.size() - size_before) / max(count, 1):.0f} bytes/record"
    )
    await hass.config_entries.async_unload(audit.entry.entry_id)


def test_query_latency(tmp_path) -> None:
    rows = int(os.environ.get("BENCH_ROWS", "500000"))
    print(f"\nload average at start: {os.getloadavg()[0]:.1f}")
    database = Database(tmp_path / "bench.db")
    conn = database.open()
    now = time.time()
    span = 365 * 86400
    batch = []
    started = time.perf_counter()
    for index in range(rows):
        item = record(index)
        item.id = f"r{index:08}"
        item.ts = now - span + index * span / rows
        item.entity_id = f"light.l{index % 300}"
        item.entity_name = f"Lamp {index % 300}"
        item.attribution.user_id = f"u{index % 5}"
        item.context_id = item.correlation_id = f"c{index}"
        batch.append(serialize(item))
        if len(batch) == 200:
            database.write(conn, batch)
            batch = []
    if batch:
        database.write(conn, batch)
    elapsed = time.perf_counter() - started
    database.compact(conn)
    print(
        f"\n{rows} records: {rows / elapsed:.0f} writes/s in batches of 200, "
        f"{database.size() / 1e6:.0f} MB ({database.size() / rows:.0f} bytes/record)"
    )
    today = {"start": now - 86400}
    month = {"start": now - 30 * 86400}
    cases = {
        "page, today": lambda: database.query(conn, today),
        "page 1, all time": lambda: database.query(conn, {}),
        "page 200, all time": lambda: database.query(conn, {}, page=200),
        "one entity": lambda: database.query(conn, {"entity_ids": ["light.l7"]}),
        "one user, 30 days": lambda: database.query(conn, {**month, "user_ids": ["u1"]}),
        "attribute, today": lambda: database.query(conn, {**today, "properties": ["state"]}),
        "search, today": lambda: database.query(conn, {**today, "search": "lamp 7"}),
        "search, all time": lambda: database.query(conn, {"search": "lamp 7"}),
        "related events": lambda: database.related(conn, "r00000100"),
        "overview, today": lambda: statistics.overview(conn, today, UTC),
        "overview, 30 days": lambda: statistics.overview(conn, month, UTC),
        "entities, all time": lambda: statistics.entity_stats(conn, {}),
        "users, all time": lambda: statistics.user_stats(conn, {}),
        "filter options": lambda: statistics.filter_options(conn),
    }
    for name, run in cases.items():
        samples = []
        for _ in range(3):
            start = time.perf_counter()
            run()
            samples.append((time.perf_counter() - start) * 1000)
        print(f"  {name:22} {sorted(samples)[1]:8.1f} ms")
    conn.close()
