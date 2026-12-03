import { css, html, nothing } from "lit";
import "../components/confirm-dialog";
import "../components/tag-input";
import type { Option, Settings, StorageStats } from "../models/types";
import { download } from "../services/api";
import { formatBytes, formatTime } from "../services/format";
import { shared } from "../styles/shared";
import { DataView } from "./data-view";

type Kind = "bool" | "number" | "view" | "range" | "domains" | "entities" | "attributes";

export const SECTIONS: [string, [string, Kind, number?, number?][]][] = [
  ["general", [["enabled", "bool"], ["live_updates", "bool"], ["default_view", "view"], ["default_range", "range"]]],
  ["sources", ["audit_user", "audit_automation", "audit_script", "audit_api", "audit_device", "audit_unknown",
    "audit_system", "classify_device_changes"].map((k) => [k, "bool"] as [string, Kind])],
  ["filtering", [["noise_filtering", "bool"], ["record_read_only_calls", "bool"],
    ["restrict_to_included", "bool"], ["included_domains", "domains"],
    ["excluded_domains", "domains"], ["included_entities", "entities"], ["excluded_entities", "entities"],
    ["included_attributes", "attributes"], ["excluded_attributes", "attributes"], ["record_text_values", "bool"]]],
  ["storage", [["retention_days", "number", 1, 3650], ["max_db_size_mb", "number", 10, 10240]]],
  ["advanced", [["correlation_window", "number", 5, 600], ["heuristic_correlation", "bool"],
    ["queue_limit", "number", 100, 100000], ["rate_limit_per_minute", "number", 5, 10000],
    ["duplicate_window", "number", 0, 60], ["max_payload_bytes", "number", 512, 65536], ["debug_logging", "bool"]]],
];

interface Data {
  settings: Settings;
  version: string;
  storage: StorageStats;
}

export class SettingsView extends DataView<Data> {
  static override properties = {
    ...DataView.properties, changes: { state: true }, message: { state: true }, busy: { state: true },
    confirming: { state: true },
  };
  declare changes: Partial<Settings>;
  declare message: string;
  declare busy: boolean;
  declare confirming: boolean;

  constructor() {
    super();
    this.changes = {};
    this.message = "";
    this.busy = false;
    this.confirming = false;
  }

  static override styles = [shared, css`
    :host { display: flex; flex-direction: column; gap: 12px; max-width: 860px; width: 100%; margin: 0 auto; }
    section { padding: 16px; display: flex; flex-direction: column; gap: 12px; }
    h2 { margin: 0; font-size: 1.0625rem; font-weight: 500; }
    .setting { display: flex; gap: 12px; align-items: center; justify-content: space-between; min-height: 36px; }
    .setting input[type="number"] { width: 120px; }
    input[type="checkbox"] { width: 20px; height: 20px; accent-color: var(--primary-color); }
    dl { display: grid; grid-template-columns: minmax(130px, 45%) 1fr; gap: 4px 12px; margin: 0; }
    dt { color: var(--secondary-text-color); } dd { margin: 0; overflow-wrap: anywhere; }
    .save { position: sticky; bottom: 0; padding: 10px; }
  `];

  protected async fetch(): Promise<Data> {
    const [config, storage] = await Promise.all([this.api.config(), this.api.storage()]);
    return { ...config, storage };
  }

  private change(key: string, value: Settings[string]): void {
    this.changes = { ...this.changes, [key]: value };
    this.message = "";
  }

  private async run(action: () => Promise<string>): Promise<void> {
    this.busy = true;
    try {
      this.message = await action();
      await this.load(true);
    } catch (err) {
      this.message = `${this.t("common.error")}: ${(err as { message?: string })?.message ?? err}`;
    }
    this.busy = false;
  }

  private save(): void {
    void this.run(async () => {
      const result = await this.api.updateConfig(this.changes);
      this.changes = {};
      this.emit("settings-saved", result.settings);
      return this.t("settings.saved");
    });
  }

  private suggestions(kind: Kind): Option[] {
    const states = Object.values(this.hass?.states ?? {});
    if (kind === "entities") {
      return states.map((s) => ({ id: s.entity_id, name: String(s.attributes.friendly_name ?? s.entity_id) }));
    }
    const values = kind === "domains"
      ? states.map((s) => s.entity_id.split(".")[0])
      : states.flatMap((s) => Object.keys(s.attributes));
    return [...new Set(values)].sort().map((id) => ({ id, name: id }));
  }

  private control(key: string, kind: Kind, min?: number, max?: number) {
    const t = this.t;
    const value = (key in this.changes ? this.changes[key] : this.data!.settings[key]) as Settings[string];
    const label = t(`settings.field.${key}`);
    if (kind === "domains" || kind === "entities" || kind === "attributes") {
      return html`<eal-tag-input data-key=${key} .hass=${this.hass} .label=${label} .value=${value as string[]}
        .suggestions=${this.suggestions(kind)} @value-changed=${(e: CustomEvent<string[]>) => this.change(key, e.detail)}></eal-tag-input>`;
    }
    let input;
    if (kind === "bool") {
      input = html`<input type="checkbox" data-key=${key} .checked=${value as boolean}
        @change=${(e: Event) => this.change(key, (e.target as HTMLInputElement).checked)} />`;
    } else if (kind === "number") {
      input = html`<input class="field" type="number" data-key=${key} min=${min!} max=${max!} .value=${String(value)}
        @change=${(e: Event) => this.change(key, Number((e.target as HTMLInputElement).value))} />`;
    } else {
      const options = kind === "view" ? ["table", "timeline"] : ["today", "yesterday", "7d", "30d", "all"];
      input = html`<select class="field" data-key=${key} @change=${(e: Event) => this.change(key, (e.target as HTMLSelectElement).value)}>
        ${options.map((o) => html`<option value=${o} .selected=${o === value}>${t(kind === "view" ? `activity.${o}` : `range.${o}`)}</option>`)}</select>`;
    }
    return html`<label class="setting"><span>${label}</span>${input}</label>`;
  }

  private storage(s: StorageStats) {
    const t = this.t;
    const when = (ts: number | null | undefined) => formatTime(this.hass, t, ts);
    const rows: [string, unknown][] = [
      ["size", formatBytes(s.size_bytes)], ["records", s.records], ["oldest", when(s.oldest)], ["latest", when(s.latest)],
      ["last_cleanup", s.last_cleanup ? `${when(s.last_cleanup.at)} (${s.last_cleanup.deleted})` : "—"],
      ["size_cleanup", s.last_size_cleanup ? `${when(s.last_size_cleanup.at)} (${s.last_size_cleanup.deleted})` : "—"],
      ["health", s.health.healthy ? t("storage.healthy") : `${t("storage.unhealthy")} ${s.health.last_error ?? ""}`],
      ["integrity", s.last_integrity ? `${when(s.last_integrity.at)}: ${s.last_integrity.result}` : "—"],
      ["queue", `${s.health.queue_size} / ${s.health.queue_limit}`], ["dropped", s.health.dropped_total],
      ["rate_limited", s.counters.rate_limited], ["duplicates", s.counters.duplicates_suppressed],
      ["errors", s.counters.errors], ["pending", s.pending], ["schema", s.schema_version],
    ];
    return html`<dl>${rows.map(([k, v]) => html`<dt>${t(`storage.${k}`)}</dt><dd data-storage=${k}>${v}</dd>`)}</dl>`;
  }

  override render() {
    const t = this.t;
    const state = this.state();
    if (state) return state;
    if (!this.data) return nothing;
    const dirty = Object.keys(this.changes).length > 0;
    return html`
      ${SECTIONS.map(([section, fields]) => html`<section class="card">
        <h2>${t(`settings.section.${section}`)}</h2>
        ${fields.map(([key, kind, min, max]) => this.control(key, kind, min, max))}
        ${section === "storage" ? this.storage(this.data!.storage) : nothing}
      </section>`)}
      <section class="card">
        <h2>${t("settings.section.maintenance")}</h2>
        <div class="row">
          <button class="btn" @click=${() => download(this.api, "csv", {})}>${t("activity.export_all", { format: "CSV" })}</button>
          <button class="btn" @click=${() => download(this.api, "json", {})}>${t("activity.export_all", { format: "JSON" })}</button>
          <button class="btn cleanup" ?disabled=${this.busy} @click=${() => this.run(async () => {
            const r = await this.api.cleanup();
            return t("settings.cleanup_done", { count: r.expired + r.oversize });
          })}>${t("settings.cleanup")}</button>
          <button class="btn integrity" ?disabled=${this.busy} @click=${() => this.run(async () =>
            t("settings.integrity_done", { result: (await this.api.integrity()).result }))}>${t("settings.integrity")}</button>
          <button class="btn danger clear" ?disabled=${this.busy} @click=${() => (this.confirming = true)}>${t("settings.clear")}</button>
        </div>
        <div class="muted">${t("settings.version", { version: this.data.version })}</div>
      </section>
      ${dirty || this.message ? html`<div class="card row save" role="status">
        <span>${this.message || t("settings.unsaved")}</span><span class="spacer"></span>
        ${dirty ? html`<button class="btn" @click=${() => (this.changes = {})}>${t("common.cancel")}</button>
          <button class="btn primary apply" ?disabled=${this.busy} @click=${this.save}>${t("settings.save")}</button>` : nothing}
      </div>` : nothing}
      ${this.confirming ? html`<eal-confirm-dialog .hass=${this.hass} .heading=${t("settings.clear")}
        .message=${t("settings.clear_warning")} phrase="DELETE"
        @cancelled=${() => (this.confirming = false)}
        @confirmed=${() => { this.confirming = false; void this.run(async () =>
          t("settings.cleared", { count: (await this.api.clear()).deleted })); }}></eal-confirm-dialog>` : nothing}
    `;
  }
}
customElements.define("eal-settings-view", SettingsView);
