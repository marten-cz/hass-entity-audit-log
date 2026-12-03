export type SourceType = "user" | "automation" | "script" | "api" | "device" | "system" | "unknown";
export type Status = "pending" | "confirmed" | "unconfirmed" | "no_change" | "failed" | "observed";
export type Confidence = "verified" | "inferred" | "unknown";

export const SOURCE_TYPES: SourceType[] = ["user", "automation", "script", "api", "device", "system", "unknown"];
export const STATUSES: Status[] = ["pending", "confirmed", "unconfirmed", "no_change", "failed", "observed"];
export const CONFIDENCES: Confidence[] = ["verified", "inferred", "unknown"];
export const PAGE_SIZES = [25, 50, 100] as const;

export interface Change {
  property: string;
  previous: unknown;
  requested: unknown;
  observed: unknown;
  unit: string | null;
  has_requested: boolean;
  has_observed: boolean;
}

export interface Evidence {
  code: string;
  [key: string]: unknown;
}

export interface AuditRecord {
  id: string;
  ts: number;
  request_ts: number | null;
  confirm_ts: number | null;
  kind: "command" | "change" | "execution" | "system";
  entity_id: string | null;
  entity_registry_id: string | null;
  device_id: string | null;
  device_name?: string | null;
  area_id: string | null;
  area_name?: string | null;
  entity_name: string | null;
  domain: string | null;
  property: string | null;
  previous_value: unknown;
  requested_value: unknown;
  observed_value: unknown;
  unit: string | null;
  user_id: string | null;
  username: string | null;
  source_type: SourceType;
  source_name: string | null;
  actor: string | null;
  automation_id: string | null;
  script_id: string | null;
  service_domain: string | null;
  service_name: string | null;
  service_data: Record<string, unknown> | null;
  context_id: string | null;
  parent_id: string | null;
  correlation_id: string | null;
  confidence: Confidence;
  status: Status;
  evidence: Evidence[] | null;
  metadata: Record<string, unknown> | null;
  changes: Change[];
  schema_version: number;
}

export interface Filters {
  range?: "today" | "yesterday" | "7d" | "30d" | "custom" | "all";
  start_local?: string;
  end_local?: string;
  user_ids?: string[];
  source_types?: string[];
  automation_ids?: string[];
  script_ids?: string[];
  entity_ids?: string[];
  domains?: string[];
  device_ids?: string[];
  area_ids?: string[];
  properties?: string[];
  statuses?: string[];
  confidences?: string[];
  actors?: string[];
  search?: string;
}

export interface Option {
  id: string;
  name: string;
}

export interface FilterOptions {
  users: Option[];
  entities: Option[];
  automations: Option[];
  scripts: Option[];
  areas: Option[];
  devices: Option[];
  domains: string[];
  properties: string[];
}

export interface QueryResult {
  total: number;
  records: AuditRecord[];
}

export interface Overview {
  totals: Record<string, number>;
  top_entities: { entity_id: string; entity_name: string; domain: string; count: number; last: number }[];
  timeline: { unit: "hour" | "day"; buckets: { ts: number; count: number }[] };
  recent: AuditRecord[];
}

export type EntityStat = AuditRecord & { count: number; last_ts: number };

export interface UserStat {
  user_id: string;
  username: string | null;
  count: number;
  last_ts: number;
  top_entities: { entity_id: string; entity_name: string; count: number }[];
}

export interface Settings {
  [key: string]: boolean | number | string | string[];
}

export interface StorageStats {
  records: number;
  oldest: number | null;
  latest: number | null;
  size_bytes: number;
  last_cleanup: { at: number; deleted: number } | null;
  last_size_cleanup: { at: number; deleted: number } | null;
  last_integrity: { at: number; result: string } | null;
  schema_version: number;
  health: {
    healthy: boolean;
    queue_size: number;
    queue_limit: number;
    dropped_total: number;
    write_errors: number;
    last_error: string | null;
    recovered_from: string | null;
  };
  counters: Record<string, number>;
  pending: number;
}

export interface LiveEvent {
  event: "records" | "config" | "cleared" | "purged";
  ids?: string[];
  created?: string[];
  count?: number;
}

export interface HassState {
  entity_id: string;
  state: string;
  attributes: Record<string, unknown>;
}

/** The subset of the Home Assistant frontend object this panel relies on. */
export interface Hass {
  callWS<T>(message: Record<string, unknown>): Promise<T>;
  connection: {
    subscribeMessage<T>(callback: (event: T) => void, message: Record<string, unknown>): Promise<() => unknown>;
  };
  language: string;
  locale?: { language: string; time_format?: string; time_zone?: string };
  config: { time_zone: string };
  states: Record<string, HassState>;
  user?: { is_admin: boolean };
}
