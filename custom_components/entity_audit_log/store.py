"""Asynchronous storage: a bounded write queue in front of SQLite.

One thread owns the writing connection, so writes are serialised. A second
thread serves queries (WAL lets them proceed while a batch is written).

Queue behaviour: updates to an already queued record replace it and need no
extra room. When the queue is full, *new* records are rejected, counted, logged,
reported as a repair issue and - once writing recovers - marked in the log itself
with a system record stating how many were lost.
"""

from __future__ import annotations

import asyncio
import json
import logging
import sqlite3
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from typing import Any, TypeVar

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import issue_registry as ir
from homeassistant.util.ulid import ulid_at_time

from .const import DOMAIN, KIND_SYSTEM, MAX_RECENT_KEYS, SOURCE_SYSTEM
from .database import Database, QueryTimeoutError, schema_version
from .models import Attribution, AuditRecord

_LOGGER = logging.getLogger(__name__)

FLUSH_INTERVAL = 1.0
BATCH_SIZE = 200
QUERY_TIMEOUT = 15.0
MAINTENANCE_INTERVAL = 3600.0
RETRY_MAX = 60.0

_T = TypeVar("_T")
Listener = Callable[[dict[str, Any]], None]


def serialize(record: AuditRecord) -> dict[str, Any]:
    """Snapshot a record into database columns (safe to hand to a thread)."""
    primary = record.primary_change()
    who = record.attribution

    def dump(value: Any) -> str | None:
        return None if value is None else json.dumps(value, default=str)

    terms: list[Any] = [
        record.entity_name,
        record.entity_id,
        who.username,
        who.actor,
        who.source_name,
    ]
    if record.service_domain:
        terms.append(f"{record.service_domain}.{record.service_name}")
    for change in record.changes:
        terms.append(change.property)
        for value in (change.previous, change.requested, change.observed):
            if value is not None:
                terms.append(value if isinstance(value, str) else dump(value))
    return {
        "id": record.id,
        "ts": record.ts,
        "request_ts": record.request_ts,
        "confirm_ts": record.confirm_ts,
        "kind": record.kind,
        "entity_id": record.entity_id,
        "entity_registry_id": record.entity_registry_id,
        "device_id": record.device_id,
        "area_id": record.area_id,
        "entity_name": record.entity_name,
        "domain": record.domain,
        "property": primary.property if primary else None,
        "previous_value": dump(primary.previous) if primary else None,
        "requested_value": dump(primary.requested) if primary else None,
        "observed_value": dump(primary.observed) if primary else None,
        "unit": primary.unit if primary else None,
        "user_id": who.user_id,
        "username": who.username,
        "source_type": who.source_type,
        "source_name": who.source_name,
        "actor": who.actor,
        "automation_id": who.automation_id
        or (
            record.entity_id
            if record.domain == "automation" and record.kind == "execution"
            else None
        ),
        "script_id": who.script_id
        or (record.entity_id if record.domain == "script" and record.kind == "execution" else None),
        "service_domain": record.service_domain,
        "service_name": record.service_name,
        "service_data": dump(record.service_data),
        "context_id": record.context_id,
        "parent_id": record.parent_id,
        "correlation_id": record.correlation_id,
        "confidence": who.confidence,
        "status": record.status,
        "evidence": dump(who.evidence),
        "metadata": dump(record.metadata),
        "changes": dump([c.as_dict() for c in record.changes]),
        "search_text": " ".join(str(t) for t in terms if t).casefold()[:4000],
        "schema_version": schema_version(),
        "_properties": [c.property for c in record.changes],
    }


class AuditStore:
    """Queue, writer, reader and maintenance."""

    def __init__(
        self,
        hass: HomeAssistant,
        path: str,
        *,
        queue_limit: int,
        retention_days: int,
        max_size_mb: int,
    ) -> None:
        """Prepare executors; call async_start to open the database."""
        self.hass = hass
        self.database = Database(path)
        self.queue_limit = queue_limit
        self.retention_days = retention_days
        self.max_size_mb = max_size_mb
        self.dropped = 0
        self.dropped_total = 0
        self.write_errors = 0
        self.last_error: str | None = None
        self.healthy = False
        self._queue: dict[str, dict[str, Any]] = {}
        # Recently written ids, to tell live subscribers new records from updates.
        self._written: dict[str, None] = {}
        self._dropped_since: float | None = None
        self._writer = ThreadPoolExecutor(1, thread_name_prefix="audit_write")
        self._reader = ThreadPoolExecutor(1, thread_name_prefix="audit_read")
        self._write_conn: sqlite3.Connection | None = None
        self._read_conn: sqlite3.Connection | None = None
        self._wake = asyncio.Event()
        self._flush_lock = asyncio.Lock()
        self._task: asyncio.Task[None] | None = None
        self._closing = False
        self._paused = False
        self._listeners: list[Listener] = []
        self._next_maintenance = 0.0

    # ------------------------------------------------------------- lifecycle

    async def async_start(self) -> None:
        """Open the database and start the writer task."""
        try:
            await self._on_writer(self._open)
        except BaseException:
            await self._shutdown_executors()
            raise
        self.healthy = True
        if self.database.recovered_from:
            self._issue("database_recovered", path=self.database.recovered_from)
        self._task = self.hass.async_create_background_task(self._run(), "entity_audit_log writer")

    def _open(self) -> None:
        self._write_conn = self.database.open()
        self.database.close_interrupted(self._write_conn)
        self.dropped_total = self.database.get_meta(self._write_conn, "dropped_total", 0)
        self._read_conn = self.database.connect(readonly=True)

    async def async_stop(self) -> None:
        """Flush everything and close."""
        if self._closing:
            return
        self._closing = True
        self._wake.set()
        if self._task:
            await self._task
        self._paused = False
        await self.async_flush()
        if self._queue:
            _LOGGER.error("%d audit records could not be saved", len(self._queue))
        await self._on_reader(self._close, "_read_conn")
        await self._on_writer(self._close, "_write_conn")
        await self._shutdown_executors()

    async def _shutdown_executors(self) -> None:
        for executor in (self._reader, self._writer):
            await self.hass.loop.run_in_executor(None, executor.shutdown)

    def _close(self, attribute: str) -> None:
        if conn := getattr(self, attribute):
            conn.close()
            setattr(self, attribute, None)

    # ----------------------------------------------------------------- queue

    @callback
    def put(self, record: AuditRecord) -> bool:
        """Queue a record without blocking. Returns False if it was rejected."""
        if self._closing:
            return False
        if record.id not in self._queue and len(self._queue) >= self.queue_limit:
            self._drop()
            return False
        self._queue[record.id] = serialize(record)
        if len(self._queue) >= BATCH_SIZE:
            self._wake.set()
        return True

    def _drop(self) -> None:
        self.dropped += 1
        self.dropped_total += 1
        if self._dropped_since is None:
            self._dropped_since = time.time()
            _LOGGER.error(
                "Audit queue is full (%d); new records are being dropped",
                self.queue_limit,
            )
            self._issue("queue_full", limit=str(self.queue_limit))

    @property
    def queue_size(self) -> int:
        """Records waiting to be written."""
        return len(self._queue)

    async def _run(self) -> None:
        while not self._closing:
            delay = FLUSH_INTERVAL
            if self.write_errors:
                delay = min(RETRY_MAX, 2.0 ** min(self.write_errors, 6))
            try:
                async with asyncio.timeout(delay):
                    await self._wake.wait()
            except TimeoutError:
                pass
            self._wake.clear()
            if self._closing:
                break
            await self.async_flush()
            if time.monotonic() >= self._next_maintenance and not self._paused:
                self._next_maintenance = time.monotonic() + MAINTENANCE_INTERVAL
                try:
                    await self.async_cleanup()
                except Exception as err:
                    _LOGGER.error("Audit maintenance failed: %s", err)

    async def async_flush(self) -> None:
        """Write queued records in batches."""
        async with self._flush_lock:
            while not self._paused:
                if self._dropped_since is not None and len(self._queue) < self.queue_limit:
                    self._mark_gap()
                if not self._queue:
                    break
                ids = list(self._queue)[:BATCH_SIZE]
                batch = [self._queue.pop(i) for i in ids]
                try:
                    await self._on_writer(self._write, batch)
                except Exception as err:
                    # Keep the batch (newer snapshots win) and retry later.
                    retry = {r["id"]: r for r in batch}
                    retry.update(self._queue)
                    self._queue = retry
                    await self._handle_write_error(err)
                    return
                if self.write_errors:
                    _LOGGER.info("Audit database writes recovered")
                    self.write_errors = 0
                    self.healthy = True
                    self.last_error = None
                    ir.async_delete_issue(self.hass, DOMAIN, "write_failed")
                created = [i for i in ids if i not in self._written]
                self._written.update(dict.fromkeys(created))
                while len(self._written) > MAX_RECENT_KEYS:
                    del self._written[next(iter(self._written))]
                self._notify(
                    {"event": "records", "ids": ids, "created": created, "count": len(ids)}
                )

    def _write(self, batch: list[dict[str, Any]]) -> None:
        self.database.write(self._writing(), batch)

    def _writing(self) -> sqlite3.Connection:
        if self._write_conn is None:
            raise RuntimeError("audit database is closed")
        return self._write_conn

    async def _handle_write_error(self, err: Exception) -> None:
        self.write_errors += 1
        self.healthy = False
        self.last_error = f"{type(err).__name__}: {err}"
        if self.write_errors == 1:
            _LOGGER.error("Cannot write to the audit database: %s", self.last_error)
            self._issue("write_failed", error=self.last_error)
        corrupt = isinstance(err, sqlite3.DatabaseError) and any(
            text in str(err) for text in ("malformed", "not a database")
        )
        if corrupt:
            await self._on_reader(self._close, "_read_conn")
            await self._on_writer(self._recover)
            self._issue("database_recovered", path=str(self.database.recovered_from))

    def _recover(self) -> None:
        self._close("_write_conn")
        self.database.quarantine()
        self._open()

    def _mark_gap(self) -> None:
        who = Attribution(source_type=SOURCE_SYSTEM, actor="Entity Audit Log")
        now = time.time()
        record = AuditRecord(ulid_at_time(now), now, KIND_SYSTEM, attribution=who)
        record.metadata = {
            "marker": "records_dropped",
            "since": self._dropped_since,
            "total": self.dropped,
        }
        self.dropped = 0
        self._dropped_since = None
        total = self.dropped_total
        self._queue[record.id] = serialize(record)
        ir.async_delete_issue(self.hass, DOMAIN, "queue_full")
        self._writer.submit(self._save_dropped, total)

    def _save_dropped(self, total: int) -> None:
        if self._write_conn:
            self.database.set_meta(self._write_conn, "dropped_total", total)

    def _issue(self, key: str, **placeholders: str) -> None:
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            key,
            is_fixable=False,
            severity=ir.IssueSeverity.ERROR,
            translation_key=key,
            translation_placeholders=placeholders,
        )

    # ------------------------------------------------------------- listeners

    @callback
    def async_subscribe(self, listener: Listener) -> Callable[[], None]:
        """Be told about committed changes."""
        self._listeners.append(listener)

        @callback
        def remove() -> None:
            if listener in self._listeners:
                self._listeners.remove(listener)

        return remove

    @callback
    def request_maintenance(self) -> None:
        """Run retention on the next writer cycle."""
        self._next_maintenance = 0.0
        self._wake.set()

    @callback
    def async_broadcast(self, message: dict[str, Any]) -> None:
        """Tell live subscribers about something."""
        self._notify(message)

    @callback
    def _notify(self, message: dict[str, Any]) -> None:
        for listener in list(self._listeners):
            try:
                listener(message)
            except Exception:
                _LOGGER.exception("Live update listener failed")

    @property
    def subscriber_count(self) -> int:
        """Active live-update subscriptions."""
        return len(self._listeners)

    # ------------------------------------------------------------- execution

    async def _on_writer(self, func: Callable[..., _T], *args: Any) -> _T:
        return await self.hass.loop.run_in_executor(self._writer, func, *args)

    async def _on_reader(self, func: Callable[..., _T], *args: Any) -> _T:
        return await self.hass.loop.run_in_executor(self._reader, func, *args)

    async def async_read(self, func: Callable[..., _T], *args: Any, **kwargs: Any) -> _T:
        """Run ``func(connection, ...)`` on the read connection with a time limit."""

        def run() -> _T:
            conn = self._read_conn
            if conn is None:
                raise RuntimeError("audit database is closed")
            deadline = time.monotonic() + QUERY_TIMEOUT
            conn.set_progress_handler(lambda: time.monotonic() > deadline, 10000)
            try:
                return func(conn, *args, **kwargs)
            except sqlite3.OperationalError as err:
                if "interrupted" in str(err):
                    raise QueryTimeoutError("query took too long") from err
                raise
            finally:
                conn.set_progress_handler(None, 0)

        return await self._on_reader(run)

    async def async_write_call(self, func: Callable[..., _T], *args: Any) -> _T:
        """Run ``func(connection, ...)`` on the writer thread."""

        def run() -> _T:
            return func(self._writing(), *args)

        return await self._on_writer(run)

    # ----------------------------------------------------------- maintenance

    async def async_cleanup(self) -> dict[str, int]:
        """Apply retention and the size limit now."""
        await self.async_flush()
        cutoff = time.time() - self.retention_days * 86400
        expired = await self.async_write_call(self.database.purge_before, cutoff)
        oversize = await self.async_write_call(
            self.database.enforce_size, self.max_size_mb * 1024 * 1024
        )
        if expired or oversize:
            self._notify({"event": "purged", "count": expired + oversize})
        return {"expired": expired, "oversize": oversize}

    async def async_integrity_check(self) -> str:
        """Check the database."""
        result = await self.async_write_call(self.database.integrity_check)
        self.healthy = result == "ok" and not self.write_errors
        return result

    async def async_clear(self) -> int:
        """Delete all records, including queued ones."""
        async with self._flush_lock:
            self._queue.clear()
            count = await self.async_write_call(self.database.clear)
        self._notify({"event": "cleared", "count": count})
        return count

    async def async_pause(self) -> None:
        """Make the database file self-contained while a backup copies it."""
        await self.async_flush()
        async with self._flush_lock:
            self._paused = True
            await self.async_write_call(self.database.compact)

    async def async_resume(self) -> None:
        """Continue writing after a backup."""
        self._paused = False
        self._wake.set()

    def health(self) -> dict[str, Any]:
        """Counters for the UI and diagnostics."""
        return {
            "healthy": self.healthy,
            "queue_size": self.queue_size,
            "queue_limit": self.queue_limit,
            "dropped_total": self.dropped_total,
            "write_errors": self.write_errors,
            "last_error": self.last_error,
            "recovered_from": self.database.recovered_from,
            "paused": self._paused,
        }
