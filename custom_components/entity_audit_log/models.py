"""Typed data models shared by the audit components."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from .const import CONFIDENCE_UNKNOWN, KIND_CHANGE, SOURCE_UNKNOWN, STATUS_OBSERVED

# Sentinel property name for "the service is expected to cause some change".
ANY_PROPERTY = "*"


@dataclass(slots=True)
class Change:
    """One property of a logical action."""

    property: str
    previous: Any = None
    requested: Any = None
    observed: Any = None
    unit: str | None = None
    has_requested: bool = False
    has_observed: bool = False

    def as_dict(self) -> dict[str, Any]:
        """Return a plain dictionary."""
        return asdict(self)


@dataclass(slots=True)
class EntityInfo:
    """Entity metadata captured at the time of an event."""

    entity_id: str
    domain: str
    name: str
    registry_id: str | None = None
    device_id: str | None = None
    area_id: str | None = None
    entity_category: str | None = None
    platform: str | None = None


@dataclass(slots=True)
class Attribution:
    """Who or what caused something, and how we know."""

    source_type: str = SOURCE_UNKNOWN
    confidence: str = CONFIDENCE_UNKNOWN
    actor: str | None = None
    source_name: str | None = None
    user_id: str | None = None
    username: str | None = None
    automation_id: str | None = None
    script_id: str | None = None
    evidence: list[dict[str, Any]] = field(default_factory=list)

    def add_evidence(self, code: str, **details: Any) -> None:
        """Append a machine-readable evidence item (translated by the UI)."""
        self.evidence.append({"code": code, **details})


@dataclass(slots=True)
class AuditRecord:
    """One logical action affecting (at most) one entity."""

    id: str
    ts: float
    kind: str = KIND_CHANGE
    request_ts: float | None = None
    confirm_ts: float | None = None
    entity_id: str | None = None
    entity_registry_id: str | None = None
    device_id: str | None = None
    area_id: str | None = None
    entity_name: str | None = None
    domain: str | None = None
    unit: str | None = None
    attribution: Attribution = field(default_factory=Attribution)
    service_domain: str | None = None
    service_name: str | None = None
    service_data: dict[str, Any] | None = None
    context_id: str | None = None
    parent_id: str | None = None
    correlation_id: str | None = None
    status: str = STATUS_OBSERVED
    metadata: dict[str, Any] = field(default_factory=dict)
    changes: list[Change] = field(default_factory=list)

    def primary_change(self) -> Change | None:
        """Return the change shown in single-row views."""
        for change in self.changes:
            if change.has_requested and change.previous != change.requested:
                return change
        for change in self.changes:
            if change.property == "state":
                return change
        return self.changes[0] if self.changes else None

    def change_for(self, prop: str) -> Change | None:
        """Return the change for a property."""
        return next((c for c in self.changes if c.property == prop), None)
