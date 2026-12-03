"""Noise and allow/block filtering.

Precedence, highest first (see docs/configuration.md):

1. The integration's own domain is never audited.
2. Excluded entities.
3. Included entities (override every domain rule below).
4. Excluded domains.
5. Included domains (extra domains to watch).
6. "Only audit included" mode: anything not matched above is dropped.
7. Authenticated or automated *commands* are audited for every domain.
8. Unrequested *changes* are audited for controllable domains only, and never
   for diagnostic entities.

Attributes: excluded > included > noisy list (if noise filtering is on)
> per-domain tracked attributes (all attributes for non-specialised domains).
"""

from __future__ import annotations

from .const import DOMAIN, SOURCE_TYPES
from .domains import (
    CONTROLLABLE_ATTRIBUTES,
    NOISY_ATTRIBUTES,
    STRUCTURAL_ATTRIBUTES,
)
from .settings import Settings


class Filters:
    """Evaluate filter settings."""

    def __init__(self, settings: Settings) -> None:
        """Precompute lookup sets."""
        self.settings = settings
        self._in_domains = frozenset(settings.included_domains)
        self._ex_domains = frozenset(settings.excluded_domains)
        self._in_entities = frozenset(settings.included_entities)
        self._ex_entities = frozenset(settings.excluded_entities)
        self._in_attrs = frozenset(settings.included_attributes)
        self._ex_attrs = frozenset(settings.excluded_attributes)
        self._sources = frozenset(s for s in SOURCE_TYPES if getattr(settings, f"audit_{s}"))

    def source_allowed(self, source_type: str) -> bool:
        """Whether records from a source are kept."""
        return source_type in self._sources

    def _explicit(self, entity_id: str) -> bool | None:
        """Apply rules 1-6; None means no explicit rule decided."""
        domain, _, object_id = entity_id.partition(".")
        if domain == DOMAIN or object_id.startswith(f"{DOMAIN}_"):
            return False
        if entity_id in self._ex_entities:
            return False
        if entity_id in self._in_entities:
            return True
        if domain in self._ex_domains:
            return False
        if domain in self._in_domains:
            return True
        if self.settings.restrict_to_included:
            return False
        return None

    def command_allowed(self, entity_id: str) -> bool:
        """Whether a command against an entity is audited."""
        return self._explicit(entity_id) is not False

    def domain_command_allowed(self, domain: str) -> bool:
        """Whether a command without an entity target is audited."""
        if domain == DOMAIN or domain in self._ex_domains:
            return False
        return not self.settings.restrict_to_included or domain in self._in_domains

    def change_allowed(self, entity_id: str, entity_category: str | None) -> bool:
        """Whether an unrequested change of an entity is audited."""
        if (explicit := self._explicit(entity_id)) is not None:
            return explicit
        if not self.settings.noise_filtering:
            return True
        if entity_category == "diagnostic":
            return False
        return entity_id.partition(".")[0] in CONTROLLABLE_ATTRIBUTES

    def attribute_allowed(self, entity_id: str, attribute: str) -> bool:
        """Whether an attribute is tracked."""
        domain = entity_id.partition(".")[0]
        keys = (attribute, f"{domain}.{attribute}", f"{entity_id}:{attribute}")
        if any(k in self._ex_attrs for k in keys):
            return False
        if any(k in self._in_attrs for k in keys):
            return True
        if attribute in STRUCTURAL_ATTRIBUTES:
            return False
        if attribute == "state":
            return True
        tracked = CONTROLLABLE_ATTRIBUTES.get(domain)
        if not self.settings.noise_filtering:
            return True
        if attribute in NOISY_ATTRIBUTES:
            return False
        return tracked is None or attribute in tracked
