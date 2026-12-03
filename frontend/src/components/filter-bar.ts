import { css, html, nothing } from "lit";
import {
  CONFIDENCES, SOURCE_TYPES, STATUSES, type FilterOptions, type Filters, type Option,
} from "../models/types";
import { prettify, propertyLabel } from "../services/format";
import { shared } from "../styles/shared";
import { AuditElement } from "./base";
import "./multi-select";

type ListKey =
  | "user_ids" | "entity_ids" | "area_ids" | "domains" | "source_types" | "automation_ids"
  | "script_ids" | "device_ids" | "properties" | "statuses" | "confidences" | "actors";

const PRIMARY: [ListKey, string][] = [
  ["user_ids", "filter.user"], ["entity_ids", "filter.entity"], ["area_ids", "filter.area"],
  ["domains", "filter.domain"], ["source_types", "filter.source"],
];
const MORE: [ListKey, string][] = [
  ["automation_ids", "filter.automation"], ["script_ids", "filter.script"], ["device_ids", "filter.device"],
  ["properties", "filter.property"], ["statuses", "filter.status"], ["confidences", "filter.confidence"],
];
export const RANGES = ["today", "yesterday", "7d", "30d", "all", "custom"] as const;

/** Emits "filters-changed" with the complete new filter object. */
export class FilterBar extends AuditElement {
  static override properties = {
    ...AuditElement.properties,
    filters: { attribute: false }, options: { attribute: false }, compact: { type: Boolean },
    expanded: { state: true }, more: { state: true },
  };
  declare filters: Filters;
  declare options: FilterOptions | undefined;
  declare compact: boolean;
  declare expanded: boolean;
  declare more: boolean;
  private timer?: number;

  constructor() {
    super();
    this.filters = {};
    this.compact = false;
    this.expanded = false;
    this.more = false;
  }

  static override styles = [shared, css`
    :host { display: flex; flex-direction: column; gap: 8px; }
    .search { display: flex; gap: 8px; }
    .search input { flex: 1; min-width: 0; }
    .chip { min-height: 30px; padding: 2px 10px; border-radius: 16px; max-width: 100%; }
    .chip span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  `];

  private update_(changes: Partial<Filters>): void {
    this.emit("filters-changed", { ...this.filters, ...changes });
  }

  private onSearch(event: Event): void {
    const value = (event.target as HTMLInputElement).value;
    window.clearTimeout(this.timer);
    this.timer = window.setTimeout(() => this.update_({ search: value }), 300);
  }

  private choices(key: ListKey): Option[] {
    const t = this.t;
    const o = this.options;
    const plain = (values: readonly string[], prefix: string) =>
      values.map((id) => ({ id, name: t(`${prefix}.${id}`) }));
    switch (key) {
      case "user_ids": return o?.users ?? [];
      case "entity_ids": return o?.entities ?? [];
      case "area_ids": return o?.areas ?? [];
      case "domains": return (o?.domains ?? []).map((id) => ({ id, name: t.maybe(`domain.${id}`) ?? prettify(id) }));
      case "source_types": return plain(SOURCE_TYPES, "source");
      case "automation_ids": return o?.automations ?? [];
      case "script_ids": return o?.scripts ?? [];
      case "device_ids": return o?.devices ?? [];
      case "properties": return (o?.properties ?? []).map((id) => ({ id, name: propertyLabel(t, id, null) }));
      case "statuses": return plain(STATUSES, "status");
      case "confidences": return plain(CONFIDENCES, "confidence");
      default: return [];
    }
  }

  private select(key: ListKey, label: string) {
    return html`<eal-multi-select .hass=${this.hass} .label=${this.t(label)} .options=${this.choices(key)}
      .selected=${this.filters[key] ?? []}
      @selection-changed=${(e: CustomEvent<string[]>) => this.update_({ [key]: e.detail })}></eal-multi-select>`;
  }

  private chips() {
    const chips: { text: string; remove: () => void }[] = [];
    const range = this.filters.range;
    if (range && range !== "all") {
      let text = this.t(`range.${range}`);
      if (range === "custom") {
        text = `${this.filters.start_local ?? "…"} – ${this.filters.end_local ?? "…"}`;
      }
      chips.push({ text, remove: () => this.update_({ range: "all" }) });
    }
    for (const [key, label] of [...PRIMARY, ...MORE, ["actors", "filter.actor"] as [ListKey, string]]) {
      for (const value of this.filters[key] ?? []) {
        const name = this.choices(key).find((o) => o.id === value)?.name ?? value;
        chips.push({
          text: `${this.t(label)}: ${name}`,
          remove: () => this.update_({ [key]: (this.filters[key] ?? []).filter((v) => v !== value) }),
        });
      }
    }
    if (this.filters.search) {
      chips.push({ text: `“${this.filters.search}”`, remove: () => this.update_({ search: "" }) });
    }
    if (!chips.length) return nothing;
    return html`<div class="row" role="list" aria-label=${this.t("filter.active")}>
      ${chips.map((chip) => html`<button class="btn chip" role="listitem" @click=${chip.remove}
        aria-label=${this.t("filter.remove", { name: chip.text })}>
        <span>${chip.text}</span><ha-icon icon="mdi:close" aria-hidden="true"></ha-icon></button>`)}
      <button class="link clear" @click=${() => this.emit("filters-changed", { range: "all" })}>
        ${this.t("filter.clear")}</button>
    </div>`;
  }

  private dateInput(key: "start_local" | "end_local", label: string) {
    return html`<label class="row muted">${this.t(label)}
      <input class="field" type="datetime-local" .value=${this.filters[key] ?? ""}
        @change=${(e: Event) => this.update_({ [key]: (e.target as HTMLInputElement).value })} /></label>`;
  }

  override render() {
    const show = !this.compact || this.expanded;
    return html`
      <div class="search">
        <input class="field" type="search" maxlength="200" aria-label=${this.t("filter.search")}
          placeholder=${this.t("filter.search")} .value=${this.filters.search ?? ""} @input=${this.onSearch} />
        ${this.compact ? html`<button class="btn toggle" aria-expanded=${this.expanded}
          @click=${() => (this.expanded = !this.expanded)}>
          <ha-icon icon="mdi:filter-variant" aria-hidden="true"></ha-icon>${this.t("filter.filters")}</button>` : nothing}
      </div>
      ${show ? html`<div class="row">
        <select class="field range" aria-label=${this.t("filter.range")}
          @change=${(e: Event) => this.update_({ range: (e.target as HTMLSelectElement).value as Filters["range"] })}>
          ${RANGES.map((r) => html`<option value=${r} .selected=${(this.filters.range ?? "all") === r}>${this.t(`range.${r}`)}</option>`)}
        </select>
        ${PRIMARY.map(([key, label]) => this.select(key, label))}
        <button class="btn" aria-expanded=${this.more} @click=${() => (this.more = !this.more)}>${this.t("filter.more")}</button>
        ${this.more ? MORE.map(([key, label]) => this.select(key, label)) : nothing}
      </div>
      ${this.filters.range === "custom" ? html`<div class="row">
        ${this.dateInput("start_local", "filter.from")}${this.dateInput("end_local", "filter.to")}
        <span class="muted">${this.hass?.config?.time_zone}</span></div>` : nothing}` : nothing}
      ${this.chips()}
    `;
  }
}
customElements.define("eal-filter-bar", FilterBar);
