"""Context chains and source attribution.

A bounded cache remembers what is known about recent contexts. Attribution is
derived only from that evidence; a missing user id never implies a device.
"""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass, field

from .const import (
    CONFIDENCE_INFERRED,
    CONFIDENCE_UNKNOWN,
    CONFIDENCE_VERIFIED,
    CONTEXT_TTL,
    MAX_CONTEXTS,
    SOURCE_AUTOMATION,
    SOURCE_SCRIPT,
    SOURCE_SYSTEM,
    SOURCE_UNKNOWN,
    SOURCE_USER,
)
from .models import Attribution
from .user_resolver import UserDirectory

_MAX_DEPTH = 10


@dataclass(slots=True)
class Mechanism:
    """An automation or script seen running in a context."""

    entity_id: str
    name: str
    finished: bool = False


@dataclass(slots=True)
class ContextInfo:
    """Evidence collected about one context."""

    context_id: str
    seen: float
    parent_id: str | None = None
    user_id: str | None = None
    correlation_id: str | None = None
    automation: Mechanism | None = None
    manual_user_id: str | None = None
    scripts: list[Mechanism] = field(default_factory=list)
    services: list[str] = field(default_factory=list)
    targets: set[str] = field(default_factory=set)

    @property
    def script(self) -> Mechanism | None:
        """The innermost script still running (or the last one seen)."""
        running = [s for s in self.scripts if not s.finished]
        if running:
            return running[-1]
        return None


class SourceResolver:
    """Remember contexts and turn them into attributions."""

    def __init__(self, users: UserDirectory, max_contexts: int = MAX_CONTEXTS) -> None:
        """Initialise the cache."""
        self.users = users
        self._max = max_contexts
        self._cache: OrderedDict[str, ContextInfo] = OrderedDict()

    def __len__(self) -> int:
        """Number of cached contexts."""
        return len(self._cache)

    def get(self, context_id: str | None) -> ContextInfo | None:
        """Return cached evidence."""
        return self._cache.get(context_id) if context_id else None

    def touch(
        self, context_id: str, parent_id: str | None, user_id: str | None, now: float
    ) -> ContextInfo:
        """Return the entry for a context, creating it if needed."""
        info = self._cache.get(context_id)
        if info is None:
            parent = self.get(parent_id)
            correlation = parent.correlation_id if parent else parent_id or context_id
            info = ContextInfo(
                context_id,
                now,
                parent_id=parent_id,
                user_id=user_id,
                correlation_id=correlation,
            )
            self._cache[context_id] = info
            while len(self._cache) > self._max:
                self._cache.popitem(last=False)
        else:
            info.seen = now
            self._cache.move_to_end(context_id)
        return info

    def prune(self, now: float) -> None:
        """Drop expired entries."""
        while self._cache:
            oldest = next(iter(self._cache.values()))
            if now - oldest.seen <= CONTEXT_TTL:
                break
            self._cache.popitem(last=False)

    def script_finished(self, entity_id: str) -> None:
        """Mark a script as no longer running in any context."""
        for info in self._cache.values():
            for script in info.scripts:
                if script.entity_id == entity_id:
                    script.finished = True

    def correlation_id(self, context_id: str, parent_id: str | None) -> str:
        """Identifier shared by everything caused by one root action."""
        info = self.get(context_id)
        if info and info.correlation_id:
            return info.correlation_id
        parent = self.get(parent_id)
        if parent and parent.correlation_id:
            return parent.correlation_id
        return parent_id or context_id

    def resolve(
        self,
        context_id: str,
        parent_id: str | None,
        user_id: str | None,
        _depth: int = 0,
    ) -> Attribution:
        """Attribute something that happened in a context."""
        info = self.get(context_id)
        if info:
            parent_id = parent_id or info.parent_id
            user_id = user_id or info.user_id
        script = info.script if info else None
        automation = info.automation if info else None
        result = Attribution()

        if user_id:
            result.user_id = user_id
            result.username = result.actor = self.users.name(user_id)
            result.source_type = SOURCE_SYSTEM if self.users.is_system(user_id) else SOURCE_USER
            result.confidence = CONFIDENCE_VERIFIED
            result.add_evidence("context_user")
        elif automation and info and info.manual_user_id:
            result.user_id = info.manual_user_id
            result.username = result.actor = self.users.name(info.manual_user_id)
            result.source_type = SOURCE_USER
            result.confidence = CONFIDENCE_VERIFIED
            result.add_evidence("automation_run_by_user", automation=automation.name)
        elif automation:
            result.source_type = SOURCE_AUTOMATION
            result.actor = result.source_name = automation.name
            result.confidence = CONFIDENCE_VERIFIED
            result.add_evidence("automation_context", automation=automation.name)
            if upstream := self._upstream_user(parent_id):
                result.add_evidence("triggered_by_change_from", user=upstream)
        elif info and info.scripts:
            last = script or info.scripts[-1]
            result.source_type = SOURCE_SCRIPT
            result.actor = result.source_name = last.name
            result.script_id = last.entity_id
            result.confidence = CONFIDENCE_VERIFIED
            result.add_evidence("script_context", script=last.name)
        elif (parent := self.get(parent_id)) and parent_id and _depth < _MAX_DEPTH:
            result = self.resolve(parent_id, parent.parent_id, parent.user_id, _depth + 1)
            if result.source_type != SOURCE_UNKNOWN:
                result.confidence = CONFIDENCE_INFERRED
                result.add_evidence("inherited_from_parent")
        elif parent_id:
            result.confidence = CONFIDENCE_UNKNOWN
            result.add_evidence("parent_not_observed")
        else:
            result.add_evidence("no_originating_context")

        if automation:
            result.automation_id = automation.entity_id
            if result.source_type != SOURCE_AUTOMATION:
                result.source_name = automation.name
        if script:
            result.script_id = script.entity_id
            result.source_name = script.name
            result.add_evidence("script_running", script=script.name)
        return result

    def _upstream_user(self, parent_id: str | None) -> str | None:
        """Name of the user whose change set off an automation, if known."""
        for _ in range(_MAX_DEPTH):
            info = self.get(parent_id)
            if info is None:
                return None
            if user_id := info.user_id or info.manual_user_id:
                return self.users.name(user_id) or user_id
            parent_id = info.parent_id
        return None
