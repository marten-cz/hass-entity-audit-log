"""Orchestrates filtering, attribution, correlation and record creation.

Every method is synchronous, in-memory and runs on the event loop; persistence
is handed to a bounded queue through ``sink``.
"""

from __future__ import annotations

import logging
from collections import OrderedDict, deque
from collections.abc import Callable, Mapping
from typing import Any

from homeassistant.core import Context, HomeAssistant, State, SupportsResponse, callback
from homeassistant.util import dt as dt_util
from homeassistant.util.ulid import ulid_at_time

from . import domains
from .const import (
    CONFIDENCE_INFERRED,
    CONFIDENCE_UNKNOWN,
    CONFIDENCE_VERIFIED,
    DOMAIN,
    KIND_CHANGE,
    KIND_COMMAND,
    KIND_EXECUTION,
    KIND_SYSTEM,
    MAX_RECENT_KEYS,
    MAX_TARGETS_PER_CALL,
    OBSERVED_MERGE_WINDOW,
    SOURCE_API,
    SOURCE_DEVICE,
    SOURCE_SYSTEM,
    SOURCE_UNKNOWN,
    SOURCE_USER,
    STATUS_CONFIRMED,
    STATUS_OBSERVED,
    STATUS_PENDING,
    STATUS_UNCONFIRMED,
)
from .correlation import MATCH_HEURISTIC, Assignment, Correlator, PendingCommand
from .entity_resolver import EntityResolver
from .filters import Filters
from .models import ANY_PROPERTY, Attribution, AuditRecord, Change, EntityInfo
from .normalizer import diff_states, property_value
from .redaction import (
    is_sensitive_property,
    limit_payload,
    redact_property,
    redact_service_data,
    redact_value,
)
from .settings import Settings
from .source_resolver import Mechanism, SourceResolver
from .user_resolver import UserDirectory

_LOGGER = logging.getLogger(__name__)

# Sink returns False if the record could not be queued.
Sink = Callable[[AuditRecord], bool]

_NESTED_FORWARD_SECONDS = 2.0
_SUPPRESSION_REPORT_SECONDS = 60.0


class AuditEngine:
    """The audit pipeline."""

    def __init__(
        self,
        hass: HomeAssistant,
        settings: Settings,
        users: UserDirectory,
        sink: Sink,
    ) -> None:
        """Wire the components together."""
        self.hass = hass
        self.users = users
        self.sink = sink
        self.entities = EntityResolver(hass)
        self.sources = SourceResolver(users)
        self.correlator = Correlator()
        self.counters: dict[str, int] = {
            "records": 0,
            "duplicates_suppressed": 0,
            "rate_limited": 0,
            "targets_truncated": 0,
            "errors": 0,
        }
        # Last state per entity *in event order*. hass.states can already be
        # newer than the event being processed, so it is not used for "previous".
        self._mirror: dict[str, State] = {}
        # Last settled state of entities that are unavailable or in transition.
        self._baseline: dict[str, State] = {}
        self._active: dict[str, AuditRecord] = {}
        self._observed: OrderedDict[tuple[str, str], AuditRecord] = OrderedDict()
        self._duplicates: OrderedDict[tuple[Any, ...], float] = OrderedDict()
        self._rate: dict[str, deque[float]] = {}
        self._suppressed: dict[str, int] = {}
        self._suppressed_since: float | None = None
        self.apply_settings(settings)

    @callback
    def apply_settings(self, settings: Settings) -> None:
        """Adopt new settings without losing correlation state."""
        self.settings = settings
        self.filters = Filters(settings)

    @callback
    def prime(self) -> None:
        """Seed the state mirror from the state machine."""
        for state in self.hass.states.async_all():
            self._mirror.setdefault(state.entity_id, state)

    # ------------------------------------------------------------------ calls

    @callback
    def handle_service_call(
        self,
        domain: str,
        service: str,
        data: Mapping[str, Any],
        context: Context,
        now: float,
    ) -> None:
        """Process a call_service event."""
        key = f"{domain}.{service}"
        if (
            not self.settings.enabled
            or domain == DOMAIN
            or service == "reload"
            or domain in domains.IGNORED_SERVICE_DOMAINS
            or key in domains.IGNORED_SERVICES
        ):
            return
        targets, targeted = self.entities.targets(domain, service, data)
        if any(t.partition(".")[2].startswith(DOMAIN) for t in targets):
            return
        info = self.sources.touch(context.id, context.parent_id, context.user_id, now)
        info.services.append(key)
        del info.services[:-20]
        info.targets.update(targets[:MAX_TARGETS_PER_CALL])
        attribution = self.sources.resolve(context.id, context.parent_id, context.user_id)
        if attribution.source_type == SOURCE_UNKNOWN and not context.parent_id:
            return  # internal integration activity: only its effects are audited
        if not self.filters.source_allowed(attribution.source_type):
            return
        # Checked after the context is remembered, so that a change such a call
        # causes after all is still recorded and attributed.
        if not self.settings.record_read_only_calls and self._read_only(domain, service):
            return
        service_data = limit_payload(
            redact_service_data(domain, service, data), self.settings.max_payload_bytes
        )

        if not targets:
            if not targeted and attribution.user_id and self.filters.domain_command_allowed(domain):
                record = self._new_record(now, KIND_COMMAND, None, attribution, context)
                record.domain = domain
                record.service_domain, record.service_name = domain, service
                record.service_data = service_data
                record.status = STATUS_UNCONFIRMED
                record.metadata["no_observable_effect"] = True
                self._emit(record)
            return

        if len(targets) > MAX_TARGETS_PER_CALL:
            self.counters["targets_truncated"] += len(targets) - MAX_TARGETS_PER_CALL
            _LOGGER.warning(
                "%s targets %d entities; only the first %d are audited",
                key,
                len(targets),
                MAX_TARGETS_PER_CALL,
            )
        for entity_id in targets[:MAX_TARGETS_PER_CALL]:
            if self.filters.command_allowed(entity_id):
                self._command(
                    entity_id,
                    domain,
                    service,
                    data,
                    service_data,
                    context,
                    attribution,
                    now,
                )

    def _read_only(self, domain: str, service: str) -> bool:
        services = self.hass.services
        return domains.is_read_only_name(service) or (
            services.has_service(domain, service)
            and services.supports_response(domain, service) is SupportsResponse.ONLY
        )

    def _command(
        self,
        entity_id: str,
        domain: str,
        service: str,
        data: Mapping[str, Any],
        service_data: dict[str, Any],
        context: Context,
        attribution: Attribution,
        now: float,
    ) -> None:
        state = self._mirror.get(entity_id) or self.hass.states.get(entity_id)
        info = self.entities.info(entity_id, state)
        expected = domains.expected_changes(
            domain, service, data, info.domain, state.state if state else None
        )
        existing = self.correlator.find(entity_id, context.id)
        if (
            existing
            and existing.service.startswith("homeassistant.")
            and domain != "homeassistant"
            and now - existing.created < _NESTED_FORWARD_SECONDS
        ):
            if record := self._active.get(existing.record_id):
                record.metadata["forwarded_to"] = f"{domain}.{service}"
                self._emit(record)
            return
        fingerprint = ("call", entity_id, context.id, domain, service, repr(service_data))
        if self._is_duplicate(fingerprint, now):
            return
        if not attribution.user_id and self._rate_limited(entity_id, now):
            return

        record = self._new_record(now, KIND_COMMAND, info, attribution, context)
        record.request_ts = now
        record.service_domain, record.service_name = domain, service
        record.service_data = service_data
        already: set[str] = set()
        for prop, requested in expected.items():
            if prop == ANY_PROPERTY:
                continue
            if prop == "execution":
                record.changes.append(
                    Change(prop, requested=f"{domain}.{service}", has_requested=True)
                )
                continue
            previous = property_value(state, prop)
            if previous is not None and domains.values_match(prop, requested, previous):
                already.add(prop)
            shown = "on" if isinstance(requested, domains.NotState) else requested
            secret = self._sensitive(info, prop, state)
            record.changes.append(
                Change(
                    prop,
                    previous=redact_property(previous, sensitive=secret),
                    requested=redact_property(shown, sensitive=secret),
                    unit=self.entities.unit(entity_id, prop, state),
                    has_requested=True,
                )
            )
        if not record.changes and state is not None:
            record.changes.append(
                Change(
                    "state",
                    previous=redact_property(
                        property_value(state, "state"),
                        sensitive=self._sensitive(info, "state", state),
                    ),
                    unit=self.entities.unit(entity_id, "state", state),
                )
            )

        if not expected:
            record.status = STATUS_UNCONFIRMED
            record.metadata["no_observable_effect"] = True
            self._emit(record)
            return
        record.status = STATUS_PENDING
        command = PendingCommand(
            record.id,
            entity_id,
            context.id,
            f"{domain}.{service}",
            now,
            float(self.settings.correlation_window),
            expected,
            already,
        )
        self._active[record.id] = record
        for evicted in self.correlator.add(command):
            self._finalize(evicted, evicted_early=True)
        self._emit(record)

    # ----------------------------------------------------------------- states

    @callback
    def handle_state_changed(
        self,
        entity_id: str,
        old: State | None,
        new: State | None,
        context: Context,
        now: float,
    ) -> None:
        """Process a state_changed event."""
        if new is None:
            self._mirror.pop(entity_id, None)
            self._baseline.pop(entity_id, None)
            return
        self._mirror[entity_id] = new
        domain = new.domain
        if domain == "script" and new.state == "off":
            self.sources.script_finished(entity_id)
        if old is None or not self.settings.enabled:
            return
        if entity_id.startswith(f"{DOMAIN}."):
            return

        diffs = diff_states(old, new, self.filters)
        pending = self.correlator.pending(entity_id, now)
        if domain in domains.NO_OBSERVED_STATE_DOMAINS and not any(
            c.waiting_for("state") for c in pending
        ):
            diffs.pop("state", None)  # running or not is told by the execution
        if not diffs and entity_id not in self._baseline:
            return

        leftover = list(diffs)
        ambiguous: dict[str, list[str]] = {}
        retained: set[str] = set()
        if pending and diffs and new.state != "unavailable":
            source = self.sources.get(context.id)
            fresh = source is None and not context.user_id and not context.parent_id
            result = self.correlator.match(
                entity_id,
                {prop: pair[1] for prop, pair in diffs.items()},
                context_id=context.id,
                parent_id=context.parent_id,
                allow_parent=source is None or source.automation is None,
                allow_heuristic=fresh and self.settings.heuristic_correlation,
                now=now,
            )
            leftover, ambiguous, retained = (
                result.leftover,
                result.ambiguous,
                result.retained,
            )
            # A command's "previous" is the settled value, not a transitional one.
            settled = self._baseline.get(entity_id)
            applied = {
                prop: (
                    property_value(settled, prop) if settled else pair[0],
                    pair[1],
                )
                for prop, pair in diffs.items()
            }
            for assignment in result.assignments:
                self._apply(assignment, applied, new, context, now)
            if result.assignments and new.state not in domains.TRANSITIONAL_STATES.get(domain, ()):
                self._baseline.pop(entity_id, None)

        # Unrequested changes are compared against the last settled state.
        transitional = new.state in domains.TRANSITIONAL_STATES.get(domain, ())
        if (
            new.state == "unavailable"
            or transitional
            or (new.state == "unknown" and domain not in domains.TIMESTAMP_STATE_DOMAINS)
        ):
            if old.state not in domains.UNAVAILABLE_STATES and old.state not in (
                domains.TRANSITIONAL_STATES.get(domain, ())
            ):
                self._baseline.setdefault(entity_id, old)
            if not (retained or ambiguous):
                return
        elif (base := self._baseline.pop(entity_id, None)) is not None:
            handled = set(diffs) - set(leftover)
            diffs = {
                k: v for k, v in diff_states(base, new, self.filters).items() if k not in handled
            }
            leftover = list(diffs)
        elif old.state in domains.UNAVAILABLE_STATES and (
            domain not in domains.TIMESTAMP_STATE_DOMAINS or old.state == "unavailable"
        ):
            return  # availability recovery without a known previous value

        if not leftover:
            return
        self._observed_change(
            entity_id,
            new,
            {p: diffs[p] for p in leftover if p in diffs},
            context,
            ambiguous,
            retained,
            now,
        )

    def _apply(
        self,
        assignment: Assignment,
        diffs: Mapping[str, tuple[Any, Any]],
        new: State,
        context: Context,
        now: float,
    ) -> None:
        command = assignment.command
        record = self._active.get(command.record_id)
        if record is None:
            return
        info = self.entities.info(command.entity_id, new)
        for prop in assignment.properties:
            previous, observed = diffs[prop]
            secret = self._sensitive(info, prop, new)
            change = record.change_for(prop)
            if change is None:
                change = Change(
                    prop,
                    previous=redact_property(previous, sensitive=secret),
                    unit=self.entities.unit(command.entity_id, prop, new),
                )
                record.changes.append(change)
            change.observed = redact_property(observed, sensitive=secret)
            change.has_observed = True
            change.unit = change.unit or self.entities.unit(command.entity_id, prop, new)
        if command.confirmed:
            record.status = STATUS_CONFIRMED
            record.confirm_ts = record.confirm_ts or now
        elif record.status == STATUS_CONFIRMED:
            record.status = STATUS_PENDING
        matched = record.metadata.setdefault("correlation_methods", [])
        if assignment.method not in matched:
            matched.append(assignment.method)
            if assignment.method == MATCH_HEURISTIC:
                record.attribution.confidence = CONFIDENCE_INFERRED
                record.attribution.add_evidence("heuristic_confirmation")
            else:
                record.attribution.add_evidence(f"confirmed_by_{assignment.method}")
        if context.id != record.context_id:
            record.metadata["confirmation_context_id"] = context.id
        self._emit(record)

    def _observed_change(
        self,
        entity_id: str,
        new: State,
        diffs: Mapping[str, tuple[Any, Any]],
        context: Context,
        ambiguous: Mapping[str, list[str]],
        retained: set[str],
        now: float,
    ) -> None:
        if not diffs:
            return
        info = self.entities.info(entity_id, new)
        if not self.filters.change_allowed(entity_id, info.entity_category):
            return
        attribution = self._attribute_change(info, context, ambiguous, retained)
        if not self.filters.source_allowed(attribution.source_type):
            return
        fingerprint = ("state", entity_id, context.id, repr(sorted(diffs.items())))
        if self._is_duplicate(fingerprint, now):
            return

        key = (entity_id, context.id)
        record = self._observed.get(key)
        if record is None or now - record.ts > OBSERVED_MERGE_WINDOW or ambiguous or retained:
            if not attribution.user_id and self._rate_limited(entity_id, now):
                return
            record = self._new_record(now, KIND_CHANGE, info, attribution, context)
            record.status = STATUS_OBSERVED
            record.confirm_ts = now
            if ambiguous:
                record.metadata["competing_records"] = sorted(
                    {r for ids in ambiguous.values() for r in ids}
                )
            self._observed[key] = record
            while len(self._observed) > MAX_RECENT_KEYS:
                self._observed.popitem(last=False)
        for prop, (previous, observed) in diffs.items():
            secret = self._sensitive(info, prop, new)
            change = record.change_for(prop)
            if change is None:
                change = Change(
                    prop,
                    previous=redact_property(previous, sensitive=secret),
                    unit=self.entities.unit(entity_id, prop, new),
                )
                record.changes.append(change)
            change.observed = redact_property(observed, sensitive=secret)
            change.has_observed = True
        self._emit(record)

    def _attribute_change(
        self,
        info: EntityInfo,
        context: Context,
        ambiguous: Mapping[str, list[str]],
        retained: set[str],
    ) -> Attribution:
        if ambiguous or retained:
            attribution = Attribution()
            attribution.add_evidence(
                "competing_commands" if ambiguous else "context_retained_value_differs"
            )
            return attribution
        source = self.sources.get(context.id)
        attribution = self.sources.resolve(context.id, context.parent_id, context.user_id)
        if context.user_id:
            if source is None or not source.services:
                if attribution.source_type != SOURCE_SYSTEM:
                    attribution.source_type = SOURCE_API
                attribution.confidence = CONFIDENCE_INFERRED
                attribution.add_evidence("state_written_without_service_call")
            elif info.entity_id not in source.targets:
                attribution.confidence = CONFIDENCE_INFERRED
                attribution.add_evidence("side_effect_of_call", service=source.services[0])
        elif attribution.source_type == SOURCE_UNKNOWN:
            attribution.confidence = CONFIDENCE_UNKNOWN
            if (
                self.settings.classify_device_changes
                and info.device_id
                and context.parent_id is None
                and source is None
            ):
                attribution.source_type = SOURCE_DEVICE
                attribution.confidence = CONFIDENCE_INFERRED
                attribution.add_evidence("device_entity_without_context", integration=info.platform)
        return attribution

    # ------------------------------------------------------------- executions

    @callback
    def handle_automation_triggered(
        self, data: Mapping[str, Any], context: Context, now: float
    ) -> None:
        """Process an automation_triggered event."""
        entity_id = data.get("entity_id")
        if not isinstance(entity_id, str):
            return
        name = str(data.get("name") or entity_id)
        manual = self.correlator.find(entity_id, context.parent_id) if context.parent_id else None
        if manual and manual.service != "automation.trigger":
            manual = None
        info = self.sources.touch(context.id, context.parent_id, context.user_id, now)
        info.automation = Mechanism(entity_id, name)
        if manual and (parent := self.sources.get(context.parent_id)):
            info.manual_user_id = parent.user_id
        if not self.settings.enabled:
            return
        trigger = redact_value(data.get("source")) if data.get("source") else None
        if manual and self._executed(manual, context, trigger, now):
            return
        if not self.settings.audit_automation or not self.filters.command_allowed(entity_id):
            return
        attribution = self.sources.resolve(context.id, context.parent_id, context.user_id)
        if self._rate_limited(entity_id, now):
            return
        self._execution_record(entity_id, name, attribution, context, trigger, now)

    @callback
    def handle_script_started(self, data: Mapping[str, Any], context: Context, now: float) -> None:
        """Process a script_started event."""
        entity_id = data.get("entity_id")
        if not isinstance(entity_id, str):
            return
        name = str(data.get("name") or entity_id)
        # Attribution of the run itself is decided by whoever started it.
        attribution = self.sources.resolve(context.id, context.parent_id, context.user_id)
        info = self.sources.touch(context.id, context.parent_id, context.user_id, now)
        info.scripts.append(Mechanism(entity_id, name))
        del info.scripts[:-20]
        if not self.settings.enabled:
            return
        command = self.correlator.find(entity_id, context.id)
        if (
            command
            and "execution" in command.expected
            and self._executed(command, context, None, now)
        ):
            return
        if not self.settings.audit_script or not self.filters.command_allowed(entity_id):
            return
        if attribution.source_type == SOURCE_UNKNOWN:
            attribution = self.sources.resolve(context.id, context.parent_id, context.user_id)
        if not self.filters.source_allowed(attribution.source_type):
            return
        self._execution_record(entity_id, name, attribution, context, None, now)

    def _executed(
        self, command: PendingCommand, context: Context, trigger: Any, now: float
    ) -> bool:
        record = self._active.get(command.record_id)
        if record is None:
            return False
        command.satisfied.add("execution")
        command.observed_any = True
        record.kind = KIND_EXECUTION
        record.status = STATUS_CONFIRMED
        record.confirm_ts = now
        if change := record.change_for("execution"):
            change.observed, change.has_observed = "started", True
        if trigger:
            record.metadata["trigger"] = trigger
        if context.id != record.context_id:
            record.metadata["run_context_id"] = context.id
        record.attribution.add_evidence("execution_event")
        self._emit(record)
        return True

    def _execution_record(
        self,
        entity_id: str,
        name: str,
        attribution: Attribution,
        context: Context,
        trigger: Any,
        now: float,
    ) -> None:
        info = self.entities.info(entity_id, self._mirror.get(entity_id))
        info.name = name
        record = self._new_record(now, KIND_EXECUTION, info, attribution, context)
        record.status = STATUS_CONFIRMED
        record.confirm_ts = now
        record.changes.append(Change("execution", observed="started", has_observed=True))
        record.attribution.add_evidence("execution_event")
        if trigger:
            record.metadata["trigger"] = trigger
        self._emit(record)

    # ------------------------------------------------------------ housekeeping

    @callback
    def tick(self, now: float) -> None:
        """Close expired correlation windows and prune caches."""
        for command in self.correlator.expire(now):
            self._finalize(command)
        self.sources.prune(now)
        if (
            self._suppressed_since is not None
            and now - self._suppressed_since >= _SUPPRESSION_REPORT_SECONDS
        ):
            self.report_suppressed(now)

    @callback
    def report_suppressed(self, now: float) -> None:
        """Leave a visible marker for records withheld by rate protection."""
        if not self._suppressed:
            return
        attribution = Attribution(source_type=SOURCE_SYSTEM)
        attribution.actor = "Entity Audit Log"
        record = AuditRecord(ulid_at_time(now), now, KIND_SYSTEM, attribution=attribution)
        record.metadata = {
            "marker": "rate_limited",
            "since": self._suppressed_since,
            "total": sum(self._suppressed.values()),
            "entities": dict(sorted(self._suppressed.items(), key=lambda i: -i[1])[:50]),
        }
        self._suppressed.clear()
        self._suppressed_since = None
        self._emit(record)

    @callback
    def record_history_cleared(self, user_id: str, count: int) -> None:
        """The first record of a cleared log states who cleared it."""
        now = dt_util.utcnow().timestamp()
        attribution = Attribution(
            source_type=SOURCE_USER, confidence=CONFIDENCE_VERIFIED, user_id=user_id
        )
        record = AuditRecord(ulid_at_time(now), now, KIND_SYSTEM, attribution=attribution)
        record.status = STATUS_CONFIRMED
        record.metadata = {"marker": "history_cleared", "total": count}
        self._active.clear()
        self._observed.clear()
        self.correlator.clear()
        self._emit(record)

    @callback
    def shutdown(self, now: float) -> None:
        """Flush markers. Pending commands stay pending until the next start."""
        self.report_suppressed(now)

    def _finalize(self, command: PendingCommand, *, evicted_early: bool = False) -> None:
        record = self._active.pop(command.record_id, None)
        if record is None:
            return
        status = command.final_status()
        if evicted_early:
            record.metadata["correlation_evicted"] = True
        if status != record.status:
            record.status = status
            self._emit(record)

    @property
    def pending_count(self) -> int:
        """Commands still inside their correlation window."""
        return len(self.correlator)

    def _new_record(
        self,
        now: float,
        kind: str,
        info: EntityInfo | None,
        attribution: Attribution,
        context: Context,
    ) -> AuditRecord:
        # Each record owns its attribution so evidence is not shared.
        own = Attribution(
            **{
                name: getattr(attribution, name)
                for name in Attribution.__slots__
                if name != "evidence"
            },
            evidence=list(attribution.evidence),
        )
        record = AuditRecord(ulid_at_time(now), now, kind, attribution=own)
        record.context_id = context.id
        record.parent_id = context.parent_id
        record.correlation_id = self.sources.correlation_id(context.id, context.parent_id)
        if info:
            record.entity_id = info.entity_id
            record.entity_registry_id = info.registry_id
            record.device_id = info.device_id
            record.area_id = info.area_id
            record.entity_name = info.name
            record.domain = info.domain
        return record

    def _emit(self, record: AuditRecord) -> None:
        user_id = record.attribution.user_id
        if user_id and record.attribution.username is None:
            if name := self.users.name(user_id):
                self._set_username(record, name)
            elif not self.users.known(user_id):
                self.hass.async_create_task(self._async_name(record), eager_start=False)
        if self.sink(record):
            self.counters["records"] += 1

    def _set_username(self, record: AuditRecord, name: str) -> None:
        record.attribution.username = name
        record.attribution.actor = record.attribution.actor or name

    async def _async_name(self, record: AuditRecord) -> None:
        user_id = record.attribution.user_id
        if user_id and (name := await self.users.async_fetch(user_id)):
            self._set_username(record, name)
            self.sink(record)

    def _sensitive(self, info: EntityInfo, prop: str, state: State | None) -> bool:
        return is_sensitive_property(
            info.entity_id,
            info.domain,
            prop,
            state.attributes if state else None,
            record_text_values=self.settings.record_text_values,
        )

    def _is_duplicate(self, key: tuple[Any, ...], now: float) -> bool:
        window = self.settings.duplicate_window
        if not window:
            return False
        last = self._duplicates.get(key)
        if last is not None and now - last < window:
            self.counters["duplicates_suppressed"] += 1
            return True
        self._duplicates[key] = now
        self._duplicates.move_to_end(key)
        while len(self._duplicates) > MAX_RECENT_KEYS:
            self._duplicates.popitem(last=False)
        return False

    def _rate_limited(self, entity_id: str, now: float) -> bool:
        """Per-entity protection against floods of non-user records."""
        stamps = self._rate.setdefault(entity_id, deque())
        while stamps and now - stamps[0] > 60:
            stamps.popleft()
        if len(stamps) >= self.settings.rate_limit_per_minute:
            self.counters["rate_limited"] += 1
            self._suppressed[entity_id] = self._suppressed.get(entity_id, 0) + 1
            if self._suppressed_since is None:
                self._suppressed_since = now
            return True
        stamps.append(now)
        return False
