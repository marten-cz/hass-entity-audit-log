import { vi } from "vitest";
import type { AuditRecord, Hass, LiveEvent } from "../src/models/types";
import "../src/index";
import type { AuditLogPanel } from "../src/components/panel";

export const SETTINGS = {
  enabled: true, live_updates: true, default_view: "table", default_range: "today", retention_days: 365,
  included_domains: [], excluded_domains: [], included_entities: [], excluded_entities: [],
  included_attributes: [], excluded_attributes: [],
};

export function record(overrides: Partial<AuditRecord> = {}): AuditRecord {
  return {
    id: "r1", ts: Date.now() / 1000, request_ts: Date.now() / 1000, confirm_ts: Date.now() / 1000 + 0.7,
    kind: "command", entity_id: "climate.living_room", entity_registry_id: null, device_id: null, area_id: null,
    entity_name: "Living Room Thermostat", domain: "climate", property: "temperature", previous_value: 21,
    requested_value: 23, observed_value: 23, unit: "°C", user_id: "u1", username: "Martin", source_type: "user",
    source_name: null, actor: "Martin", automation_id: null, script_id: null, service_domain: "climate",
    service_name: "set_temperature", service_data: { temperature: 23 }, context_id: "ctx-1", parent_id: null,
    correlation_id: "ctx-1", confidence: "verified", status: "confirmed", evidence: [{ code: "context_user" }],
    metadata: {}, schema_version: 1,
    changes: [{ property: "temperature", previous: 21, requested: 23, observed: 23, unit: "°C",
      has_requested: true, has_observed: true }],
    ...overrides,
  };
}

export interface Mock {
  hass: Hass;
  calls: Record<string, unknown>[];
  records: AuditRecord[];
  total: number;
  fail: Set<string>;
  push(event: LiveEvent): void;
  last(type: string): Record<string, unknown> | undefined;
}

export function mockHass(records: AuditRecord[] = [record()], language = "en", admin = true): Mock {
  let listener: (event: LiveEvent) => void = () => undefined;
  const mock = {
    calls: [] as Record<string, unknown>[], records, total: records.length, fail: new Set<string>(),
    push: (event: LiveEvent) => listener(event),
    last: (type: string) => [...mock.calls].reverse().find((c) => c.type === `entity_audit_log/${type}`),
  } as Mock;
  mock.hass = {
    language, config: { time_zone: "Europe/Prague" }, locale: { language, time_format: "24", time_zone: "server" },
    states: {}, user: { is_admin: admin },
    connection: {
      subscribeMessage: vi.fn(async (callback: (event: never) => void) => {
        listener = callback as (event: LiveEvent) => void;
        return () => undefined;
      }),
    },
    callWS: vi.fn(async (message: Record<string, unknown>) => {
      mock.calls.push(message);
      const type = String(message.type).replace("entity_audit_log/", "");
      if (mock.fail.has(type)) throw { message: "boom" };
      const responses: Record<string, unknown> = {
        "config/get": { settings: SETTINGS, version: "0.1.0" },
        "records/query": { total: mock.total, records: mock.records },
        "records/get": { record: mock.records[0] },
        "records/related": { records: [] },
        "filters/get": { users: [{ id: "u1", name: "Martin" }], entities: [], automations: [], scripts: [],
          areas: [], devices: [], domains: ["climate"], properties: ["temperature"] },
        "stats/overview": { totals: { total: 142, users: 4, automation_actions: 38, unconfirmed: 2, user_actions: 90, unknown_origin: 1 },
          top_entities: [], timeline: { unit: "hour", buckets: [{ ts: 0, count: 3 }] }, recent: mock.records },
        "stats/users": { users: [{ user_id: "u1", username: "Martin", count: 3, last_ts: 1, top_entities: [] }] },
        "stats/entities": { entities: mock.records.map((r) => ({ ...r, count: 1, last_ts: r.ts })) },
        "stats/storage": { records: 1, oldest: 1, latest: 1, size_bytes: 4096, last_cleanup: null,
          last_size_cleanup: null, last_integrity: null, schema_version: 1, pending: 0,
          health: { healthy: true, queue_size: 0, queue_limit: 10, dropped_total: 0 },
          counters: { rate_limited: 0, duplicates_suppressed: 0, errors: 0 } },
        "config/update": { settings: { ...SETTINGS, ...(message.changes as object) }, version: "0.1.0" },
      };
      return responses[type] as never;
    }) as Hass["callWS"],
  };
  return mock;
}

export async function settle(): Promise<void> {
  for (let i = 0; i < 12; i++) await new Promise((resolve) => setTimeout(resolve, 0));
}

export async function mount(mock: Mock, tab = "activity"): Promise<AuditLogPanel> {
  localStorage.setItem("entity_audit_log.prefs", JSON.stringify({ tab }));
  const panel = document.createElement("entity-audit-log-panel") as AuditLogPanel;
  panel.hass = mock.hass;
  document.body.appendChild(panel);
  await settle();
  return panel;
}

/** querySelectorAll across every shadow root. */
export function deep<T extends Element = HTMLElement>(root: Element | ShadowRoot, selector: string): T[] {
  const found: T[] = [];
  const walk = (node: Element | ShadowRoot) => {
    if (node instanceof Element && node.shadowRoot) walk(node.shadowRoot);
    for (const child of Array.from(node.children)) {
      if (child.matches(selector)) found.push(child as T);
      walk(child);
    }
  };
  walk(root);
  return found;
}

export const text = (root: Element): string => {
  let out = "";
  const walk = (node: Node) => {
    if (node instanceof Element && node.shadowRoot) walk(node.shadowRoot);
    if (node.nodeType === 3) out += node.textContent;
    if (node.nodeName !== "STYLE") node.childNodes.forEach(walk);
  };
  walk(root);
  return out.replace(/\s+/g, " ");
};
