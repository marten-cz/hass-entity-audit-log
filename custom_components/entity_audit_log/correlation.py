"""Match observed state changes to the commands that requested them.

The correlator is pure and bounded. The rules, in order:

* **Exact context** - the state carries the command's context id (or the command's
  context is its parent). Home Assistant keeps an entity's context for a few
  seconds, so a context match is rejected when the value contradicts an already
  fulfilled request, or matches a *competing* command's request instead.
* **Heuristic** - only for states with a fresh, anonymous context, only for a
  property that exactly one pending command is waiting on, and only if the value
  equals the requested one. Heuristic matches are labelled inferred.
* Everything else is left unmatched. Nothing is guessed.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from .const import (
    MAX_PENDING_COMMANDS,
    NOOP_WINDOW,
    STATUS_CONFIRMED,
    STATUS_NO_CHANGE,
    STATUS_UNCONFIRMED,
)
from .domains import NotState, values_match
from .models import ANY_PROPERTY

MATCH_CONTEXT = "context"
MATCH_PARENT = "parent_context"
MATCH_HEURISTIC = "heuristic"


@dataclass(slots=True, eq=False)
class PendingCommand:
    """A command waiting for (or collecting) its effects."""

    record_id: str
    entity_id: str
    context_id: str
    service: str
    created: float
    window: float
    expected: dict[str, Any]
    already: set[str] = field(default_factory=set)
    satisfied: set[str] = field(default_factory=set)
    observed_any: bool = False
    finished: bool = False

    @property
    def is_noop(self) -> bool:
        """Every requested value was already in place when requested."""
        specific = set(self.expected) - {ANY_PROPERTY}
        return bool(specific) and specific <= self.already

    @property
    def deadline(self) -> float:
        """When the command stops accepting effects."""
        window = min(self.window, NOOP_WINDOW) if self.is_noop else self.window
        return self.created + window

    @property
    def confirmed(self) -> bool:
        """Whether the observed effects fulfil the request."""
        if ANY_PROPERTY in self.expected:
            return self.observed_any
        if self.is_noop:
            return False
        return set(self.expected) <= self.satisfied | self.already

    def waiting_for(self, prop: str) -> bool:
        """Whether the command still waits for a specific property."""
        return (
            not self.finished
            and prop in self.expected
            and prop not in self.satisfied
            and prop not in self.already
        )

    def final_status(self) -> str:
        """Status once the window has closed."""
        if self.confirmed:
            return STATUS_CONFIRMED
        if self.is_noop and not self.observed_any:
            return STATUS_NO_CHANGE
        return STATUS_UNCONFIRMED


@dataclass(slots=True)
class Assignment:
    """Effects attributed to one command."""

    command: PendingCommand
    method: str
    properties: dict[str, bool] = field(default_factory=dict)  # prop -> satisfies


@dataclass(slots=True)
class MatchResult:
    """Outcome of matching one state change."""

    assignments: list[Assignment] = field(default_factory=list)
    leftover: list[str] = field(default_factory=list)
    ambiguous: dict[str, list[str]] = field(default_factory=dict)
    retained: set[str] = field(default_factory=set)


class Correlator:
    """Bounded registry of pending commands."""

    def __init__(self, max_pending: int = MAX_PENDING_COMMANDS) -> None:
        """Initialise an empty registry."""
        self._by_entity: dict[str, list[PendingCommand]] = {}
        self._count = 0
        self._max = max_pending

    def __len__(self) -> int:
        """Number of tracked commands."""
        return self._count

    def add(self, command: PendingCommand) -> list[PendingCommand]:
        """Track a command; return commands evicted to stay within bounds."""
        self._by_entity.setdefault(command.entity_id, []).append(command)
        self._count += 1
        evicted: list[PendingCommand] = []
        while self._count > self._max:
            oldest = min(
                (cmds[0] for cmds in self._by_entity.values()),
                key=lambda c: c.created,
            )
            self._remove(oldest)
            evicted.append(oldest)
        return evicted

    def _remove(self, command: PendingCommand) -> None:
        commands = self._by_entity[command.entity_id]
        commands.remove(command)
        command.finished = True
        self._count -= 1
        if not commands:
            del self._by_entity[command.entity_id]

    def pending(self, entity_id: str, now: float) -> list[PendingCommand]:
        """Commands for an entity whose window is still open."""
        return [c for c in self._by_entity.get(entity_id, ()) if c.deadline >= now]

    def find(self, entity_id: str, context_id: str | None) -> PendingCommand | None:
        """Latest command for an entity in a context."""
        for command in reversed(self._by_entity.get(entity_id, [])):
            if command.context_id == context_id:
                return command
        return None

    def expire(self, now: float) -> list[PendingCommand]:
        """Remove and return commands whose window has closed."""
        expired = [c for cmds in self._by_entity.values() for c in cmds if c.deadline < now]
        for command in expired:
            self._remove(command)
        return expired

    def clear(self) -> list[PendingCommand]:
        """Remove everything."""
        return self.expire(float("inf"))

    def match(
        self,
        entity_id: str,
        values: Mapping[str, Any],
        *,
        context_id: str | None,
        parent_id: str | None,
        allow_parent: bool,
        allow_heuristic: bool,
        now: float,
    ) -> MatchResult:
        """Distribute new property values over pending commands."""
        result = MatchResult()
        commands = self.pending(entity_id, now)
        if not commands:
            result.leftover = list(values)
            return result

        method = MATCH_CONTEXT
        exact = [c for c in commands if c.context_id == context_id]
        if not exact and allow_parent and parent_id:
            exact = [c for c in commands if c.context_id == parent_id]
            method = MATCH_PARENT

        assigned: dict[int, Assignment] = {}

        def assign(cmd: PendingCommand, prop: str, ok: bool, how: str) -> None:
            entry = assigned.get(id(cmd))
            if entry is None:
                entry = assigned[id(cmd)] = Assignment(cmd, how)
                result.assignments.append(entry)
            entry.properties[prop] = ok
            cmd.observed_any = True
            if ok:
                cmd.satisfied.add(prop)

        if exact:
            others = [c for c in commands if c not in exact]
            for prop, value in values.items():
                self._match_exact(result, exact, others, prop, value, method, assign)
        elif allow_heuristic:
            self._match_heuristic(result, commands, values, assign)
        else:
            result.leftover = list(values)
        return result

    def _match_exact(
        self,
        result: MatchResult,
        exact: list[PendingCommand],
        others: list[PendingCommand],
        prop: str,
        value: Any,
        method: str,
        assign: Any,
    ) -> None:
        waiting = [c for c in exact if c.waiting_for(prop)]
        for command in reversed(waiting):
            if values_match(prop, command.expected[prop], value):
                assign(command, prop, True, method)
                return
        rivals = [
            c.record_id
            for c in others
            if c.waiting_for(prop) and values_match(prop, c.expected[prop], value)
        ]
        if rivals:
            result.ambiguous[prop] = [c.record_id for c in exact] + rivals
            result.leftover.append(prop)
            return
        if waiting:
            assign(waiting[-1], prop, False, method)
            return
        fulfilled = [c for c in exact if prop in c.expected]
        if fulfilled:
            if values_match(prop, fulfilled[-1].expected[prop], value):
                assign(fulfilled[-1], prop, True, method)
            else:
                result.retained.add(prop)
                result.leftover.append(prop)
            return
        assign(exact[-1], prop, False, method)

    def _match_heuristic(
        self,
        result: MatchResult,
        commands: list[PendingCommand],
        values: Mapping[str, Any],
        assign: Any,
    ) -> None:
        unmatched: list[str] = []
        matched: list[PendingCommand] = []
        for prop, value in values.items():
            waiting = [
                c
                for c in commands
                if c.waiting_for(prop) and not isinstance(c.expected[prop], NotState)
            ]
            hits = [c for c in waiting if values_match(prop, c.expected[prop], value)]
            if len(waiting) == 1 and hits:
                assign(hits[0], prop, True, MATCH_HEURISTIC)
                if hits[0] not in matched:
                    matched.append(hits[0])
            elif hits:
                result.ambiguous[prop] = [c.record_id for c in waiting]
                result.leftover.append(prop)
            else:
                unmatched.append(prop)
        # Side effects reported in the same write belong to the single match.
        for prop in unmatched:
            if len(matched) == 1 and not result.ambiguous and prop not in matched[0].expected:
                assign(matched[0], prop, False, MATCH_HEURISTIC)
            else:
                result.leftover.append(prop)
