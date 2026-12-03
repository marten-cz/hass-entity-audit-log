"""Constants for Entity Audit Log."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "entity_audit_log"
NAME: Final = "Entity Audit Log"
VERSION: Final = "0.2.0"

PANEL_URL_PATH: Final = "entity-audit-log"
PANEL_ELEMENT: Final = "entity-audit-log-panel"
PANEL_TITLE: Final = "Audit Log"
PANEL_ICON: Final = "mdi:clipboard-text-clock-outline"
STATIC_URL: Final = "/entity_audit_log_static"
FRONTEND_FILE: Final = "entity-audit-log.js"

DB_FILENAME: Final = "entity_audit_log.db"

# Source types
SOURCE_USER: Final = "user"
SOURCE_AUTOMATION: Final = "automation"
SOURCE_SCRIPT: Final = "script"
SOURCE_API: Final = "api"
SOURCE_DEVICE: Final = "device"
SOURCE_SYSTEM: Final = "system"
SOURCE_UNKNOWN: Final = "unknown"
SOURCE_TYPES: Final = (
    SOURCE_USER,
    SOURCE_AUTOMATION,
    SOURCE_SCRIPT,
    SOURCE_API,
    SOURCE_DEVICE,
    SOURCE_SYSTEM,
    SOURCE_UNKNOWN,
)

# Attribution confidence
CONFIDENCE_VERIFIED: Final = "verified"
CONFIDENCE_INFERRED: Final = "inferred"
CONFIDENCE_UNKNOWN: Final = "unknown"
CONFIDENCES: Final = (CONFIDENCE_VERIFIED, CONFIDENCE_INFERRED, CONFIDENCE_UNKNOWN)

# Execution status
STATUS_PENDING: Final = "pending"
STATUS_CONFIRMED: Final = "confirmed"
STATUS_UNCONFIRMED: Final = "unconfirmed"
STATUS_NO_CHANGE: Final = "no_change"
STATUS_FAILED: Final = "failed"  # reserved: Home Assistant exposes no failure event
STATUS_OBSERVED: Final = "observed"
STATUSES: Final = (
    STATUS_PENDING,
    STATUS_CONFIRMED,
    STATUS_UNCONFIRMED,
    STATUS_NO_CHANGE,
    STATUS_FAILED,
    STATUS_OBSERVED,
)

# Record kinds
KIND_COMMAND: Final = "command"
KIND_CHANGE: Final = "change"
KIND_EXECUTION: Final = "execution"
KIND_SYSTEM: Final = "system"

PAGE_SIZES: Final = (25, 50, 100)
REDACTED: Final = "**REDACTED**"

# Hard bounds on in-memory state (not user configurable)
MAX_CONTEXTS: Final = 5000
CONTEXT_TTL: Final = 24 * 3600
MAX_PENDING_COMMANDS: Final = 2000
MAX_TARGETS_PER_CALL: Final = 500
MAX_RECENT_KEYS: Final = 2000
NOOP_WINDOW: Final = 5.0
OBSERVED_MERGE_WINDOW: Final = 5.0
