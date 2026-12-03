import type { AuditRecord, Change, Hass } from "../models/types";
import type { Localize } from "./i18n";

export const REDACTED = "**REDACTED**";
const EMPTY = "—";

export function prettify(text: string): string {
  const spaced = text.replace(/_/g, " ");
  return spaced.charAt(0).toUpperCase() + spaced.slice(1);
}

export function propertyLabel(t: Localize, prop: string | null, domain: string | null): string {
  if (!prop) return "";
  return (
    t.maybe(`property_by_domain.${domain}.${prop}`) ?? t.maybe(`property.${prop}`) ?? prettify(prop)
  );
}

const ISO = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?([+-]\d{2}:\d{2}|Z)$/;
// Free-text domains: their values are shown exactly as stored.
const VERBATIM = new Set(["input_text", "text", "select", "input_select", "sensor", "input_datetime"]);

export function formatValue(
  t: Localize, hass: Hass | undefined, change: Pick<Change, "property" | "unit">, value: unknown,
  domain: string | null,
): string {
  if (value === null || value === undefined || value === "") return EMPTY;
  if (value === REDACTED) return t("value.redacted");
  const prop = change.property;
  if (typeof value === "boolean") return t(value ? "value.on" : "value.off");
  if (prop === "brightness" && typeof value === "number") {
    return `${value > 0 ? Math.max(1, Math.round((value / 255) * 100)) : 0}%`;
  }
  if (prop === "volume_level" && typeof value === "number") return `${Math.round(value * 100)}%`;
  const numeric =
    typeof value === "number" ||
    (typeof value === "string" && change.unit !== null && /^-?\d+(\.\d+)?$/.test(value));
  if (numeric) {
    const text = new Intl.NumberFormat(t.language, { maximumFractionDigits: 2 }).format(Number(value));
    if (!change.unit) return text;
    return /^[°%]/.test(change.unit) ? `${text}${change.unit}` : `${text} ${change.unit}`;
  }
  if (Array.isArray(value)) return value.map((v) => String(v)).join(", ");
  if (typeof value === "object") return JSON.stringify(value);
  const text = String(value);
  if (ISO.test(text)) return formatTime(hass, t, Date.parse(text) / 1000, "datetime");
  if (VERBATIM.has(domain ?? "") && prop === "state") return text;
  if (prop === "state" || prop === "hvac_mode" || prop === "execution") {
    return t.maybe(`state.${text}`) ?? (/^[a-z_]+$/.test(text) ? prettify(text) : text);
  }
  return text;
}

export function timeZone(hass: Hass | undefined): string | undefined {
  // "local" means the browser's zone; anything else follows the server.
  return hass?.locale?.time_zone === "local" ? undefined : hass?.config?.time_zone;
}

export type TimeStyle = "time" | "datetime" | "date" | "precise" | "hour" | "day";

export function formatTime(
  hass: Hass | undefined, t: Localize, ts: number | null | undefined, style: TimeStyle = "datetime",
): string {
  if (ts === null || ts === undefined) return EMPTY;
  const time: Intl.DateTimeFormatOptions = { hour: "2-digit", minute: "2-digit", second: "2-digit" };
  const date: Intl.DateTimeFormatOptions = { year: "numeric", month: "numeric", day: "numeric" };
  const options: Intl.DateTimeFormatOptions = {
    time,
    datetime: { ...date, ...time },
    date: { weekday: "long", day: "numeric", month: "long", year: "numeric" } as const,
    precise: { ...date, ...time, fractionalSecondDigits: 3 as const },
    hour: { hour: "2-digit" } as const,
    day: { day: "numeric", month: "numeric" } as const,
  }[style];
  const format = hass?.locale?.time_format;
  if (format === "12" || format === "24") options.hourCycle = format === "12" ? "h12" : "h23";
  return new Intl.DateTimeFormat(t.language, { ...options, timeZone: timeZone(hass) }).format(ts * 1000);
}

export function dayHeading(hass: Hass | undefined, t: Localize, ts: number): string {
  const key = (value: number) => formatTime(hass, t, value, "date");
  const now = Date.now() / 1000;
  const text = key(ts);
  if (text === key(now)) return `${t("range.today")}, ${text}`;
  if (text === key(now - 86400)) return `${t("range.yesterday")}, ${text}`;
  return text;
}

export function primaryChange(record: AuditRecord): Change | undefined {
  return record.changes.find((c) => c.property === record.property) ?? record.changes[0];
}

export interface ChangeText {
  label: string;
  previous: string;
  next: string;
  /** Why "next" is not simply the observed value. */
  note: "" | "requested" | "differs";
  requested: string;
  summary: string;
}

export function describeChange(
  t: Localize, hass: Hass | undefined, record: AuditRecord, change: Change | undefined,
): ChangeText {
  const service = record.service_domain ? `${record.service_domain}.${record.service_name}` : "";
  if (record.kind === "system") {
    const marker = String(record.metadata?.marker ?? "unknown");
    const label = t(`marker.${marker}`, { total: record.metadata?.total });
    return { label, previous: EMPTY, next: EMPTY, note: "", requested: "", summary: label };
  }
  if (!change) {
    return { label: service, previous: EMPTY, next: EMPTY, note: "", requested: "", summary: service };
  }
  const label = propertyLabel(t, change.property, record.domain);
  if (change.property === "execution") {
    const next = change.has_observed ? t("value.executed") : t("value.execution_requested");
    return { label, previous: EMPTY, next, note: "", requested: "", summary: next };
  }
  const show = (value: unknown) => formatValue(t, hass, change, value, record.domain);
  const previous = show(change.previous);
  const requested = change.has_requested ? show(change.requested) : "";
  let next = EMPTY;
  let note: ChangeText["note"] = "";
  if (change.has_observed) {
    next = show(change.observed);
    if (change.has_requested && requested !== next) note = "differs";
  } else if (change.has_requested) {
    next = requested;
    note = "requested";
  }
  if (!change.has_observed && !change.has_requested) {
    // A service without a predictable effect: name the action instead.
    return { label, previous, next, note, requested, summary: service || `${label}: ${previous}` };
  }
  let summary = `${label}: ${previous} → ${next}`;
  if (note === "requested") summary += ` (${t("value.requested")})`;
  if (note === "differs") summary += ` (${t("value.requested")} ${requested})`;
  return { label, previous, next, note, requested, summary };
}

export function actorName(t: Localize, record: AuditRecord): string {
  return record.actor ?? record.username ?? record.source_name ?? t(`source.${record.source_type}`);
}

export function entityName(t: Localize, record: AuditRecord): string {
  if (record.entity_name) return record.entity_name;
  if (record.service_domain) return `${record.service_domain}.${record.service_name}`;
  return record.kind === "system" ? "Entity Audit Log" : t("value.no_entity");
}

const DOMAIN_ICONS: Record<string, string> = {
  alarm_control_panel: "mdi:shield-home", automation: "mdi:robot", button: "mdi:gesture-tap-button",
  climate: "mdi:thermostat", cover: "mdi:window-shutter", fan: "mdi:fan", humidifier: "mdi:air-humidifier",
  input_boolean: "mdi:toggle-switch-outline", input_datetime: "mdi:calendar-clock", input_number: "mdi:ray-vertex",
  input_select: "mdi:format-list-bulleted", input_text: "mdi:form-textbox", light: "mdi:lightbulb",
  lock: "mdi:lock", media_player: "mdi:cast", number: "mdi:ray-vertex", remote: "mdi:remote",
  scene: "mdi:palette", script: "mdi:script-text", select: "mdi:format-list-bulleted", switch: "mdi:toggle-switch",
  vacuum: "mdi:robot-vacuum", valve: "mdi:valve", water_heater: "mdi:water-boiler",
};

export const domainIcon = (domain: string | null): string => DOMAIN_ICONS[domain ?? ""] ?? "mdi:cube-outline";

export const SOURCE_ICONS: Record<string, string> = {
  user: "mdi:account", automation: "mdi:robot", script: "mdi:script-text", api: "mdi:api",
  device: "mdi:chip", system: "mdi:cog", unknown: "mdi:help-circle-outline",
};

export const STATUS_ICONS: Record<string, string> = {
  confirmed: "mdi:check-circle", pending: "mdi:clock-outline", unconfirmed: "mdi:alert",
  no_change: "mdi:minus-circle-outline", failed: "mdi:close-circle", observed: "mdi:eye-outline",
};

export function formatBytes(bytes: number): string {
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}
