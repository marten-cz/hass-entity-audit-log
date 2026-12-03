import type {
  AuditRecord, EntityStat, FilterOptions, Filters, Hass, LiveEvent, Overview, QueryResult,
  Settings, StorageStats, UserStat,
} from "../models/types";

const type = (name: string): string => `entity_audit_log/${name}`;

/** Drop empty values so the backend schema sees only active filters. */
export function cleanFilters(filters: Filters): Filters {
  const result: Record<string, unknown> = {};
  for (const [key, value] of Object.entries(filters)) {
    if (value === undefined || value === "" || (Array.isArray(value) && value.length === 0)) continue;
    result[key] = value;
  }
  if (result.range !== "custom") {
    delete result.start_local;
    delete result.end_local;
  }
  return result as Filters;
}

export class Api {
  constructor(private readonly hass: () => Hass) {}

  private call<T>(name: string, data: Record<string, unknown> = {}): Promise<T> {
    return this.hass().callWS<T>({ type: type(name), ...data });
  }

  query(filters: Filters, page: number, pageSize: number, sort: string, descending: boolean) {
    return this.call<QueryResult>("records/query", {
      filters: cleanFilters(filters), page, page_size: pageSize, sort, descending,
    });
  }
  get(recordId: string) {
    return this.call<{ record: AuditRecord | null }>("records/get", { record_id: recordId });
  }
  related(recordId: string) {
    return this.call<{ records: AuditRecord[] }>("records/related", { record_id: recordId });
  }
  overview(filters: Filters) {
    return this.call<Overview>("stats/overview", { filters: cleanFilters(filters) });
  }
  entities(filters: Filters) {
    return this.call<{ entities: EntityStat[] }>("stats/entities", { filters: cleanFilters(filters) });
  }
  users(filters: Filters) {
    return this.call<{ users: UserStat[] }>("stats/users", { filters: cleanFilters(filters) });
  }
  storage() {
    return this.call<StorageStats>("stats/storage");
  }
  filterOptions() {
    return this.call<FilterOptions>("filters/get");
  }
  config() {
    return this.call<{ settings: Settings; version: string }>("config/get");
  }
  updateConfig(changes: Partial<Settings>) {
    return this.call<{ settings: Settings; version: string }>("config/update", { changes });
  }
  exportUrl(format: "csv" | "json", filters: Filters) {
    return this.call<{ url: string }>("export", { format, filters: cleanFilters(filters) });
  }
  cleanup() {
    return this.call<{ expired: number; oversize: number }>("maintenance/cleanup");
  }
  integrity() {
    return this.call<{ result: string }>("maintenance/integrity");
  }
  clear() {
    return this.call<{ deleted: number }>("maintenance/clear", { confirm: "DELETE" });
  }
  subscribe(callback: (event: LiveEvent) => void) {
    return this.hass().connection.subscribeMessage<LiveEvent>(callback, { type: type("subscribe") });
  }
}

export async function download(api: Api, format: "csv" | "json", filters: Filters): Promise<void> {
  const { url } = await api.exportUrl(format, filters);
  const link = document.createElement("a");
  link.href = url;
  link.download = "";
  link.rel = "noopener";
  document.body.appendChild(link);
  link.click();
  link.remove();
}
