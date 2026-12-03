import { css, html } from "lit";
import type { EntityStat } from "../models/types";
import { actorName, describeChange, formatTime, prettify, primaryChange } from "../services/format";
import { shared } from "../styles/shared";
import { DataView } from "./data-view";

export class EntitiesView extends DataView<EntityStat[]> {
  static override properties = { ...DataView.properties, group: { state: true }, needle: { state: true } };
  declare group: "domain" | "area";
  declare needle: string;

  constructor() {
    super();
    this.group = "domain";
    this.needle = "";
  }

  static override styles = [shared, css`
    :host { display: flex; flex-direction: column; gap: 10px; }
    h3 { margin: 8px 4px 0; font-size: 0.9375rem; font-weight: 500; }
    .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 320px), 1fr)); gap: 8px; }
    button.entity { display: flex; flex-direction: column; gap: 4px; padding: 12px; text-align: left; cursor: pointer; overflow-wrap: anywhere; }
    .title { display: flex; gap: 8px; align-items: center; font-weight: 500; }
    .search { flex: 1; min-width: 160px; }
  `];

  protected async fetch(): Promise<EntityStat[]> {
    return (await this.api.entities({})).entities;
  }

  override render() {
    const t = this.t;
    const needle = this.needle.toLocaleLowerCase();
    const items = (this.data ?? []).filter(
      (e) => !needle || `${e.entity_name} ${e.entity_id} ${e.area_name ?? ""}`.toLocaleLowerCase().includes(needle));
    const groups = new Map<string, EntityStat[]>();
    for (const item of items) {
      const key = this.group === "area"
        ? item.area_name ?? t("entities.no_area")
        : t.maybe(`domain.${item.domain}`) ?? prettify(item.domain ?? "");
      groups.set(key, [...(groups.get(key) ?? []), item]);
    }
    return html`
      <div class="row">
        <input class="field search" type="search" placeholder=${t("filter.find")} aria-label=${t("filter.find")}
          @input=${(e: Event) => (this.needle = (e.target as HTMLInputElement).value)} />
        ${(["domain", "area"] as const).map((g) => html`<button class="btn" aria-pressed=${this.group === g}
          @click=${() => (this.group = g)}>${t(`entities.by_${g}`)}</button>`)}
      </div>
      ${this.state() ?? (items.length === 0 ? html`<div class="card notice empty">${t("empty.records")}</div>`
        : [...groups].sort(([a], [b]) => a.localeCompare(b)).map(([name, list]) => html`
          <h3>${name}</h3><div class="grid">${list.map((e) => html`
            <button class="card entity" @click=${() => this.emit("show-activity", { range: "all", entity_ids: [e.entity_id] })}>
              <span class="title">${this.entityIcon(e.entity_id, e.domain)}<span>${e.entity_name}</span></span>
              <span class="muted">${e.entity_id}${e.area_name ? ` · ${e.area_name}` : ""}</span>
              <span>${describeChange(t, this.hass, e, primaryChange(e)).summary}</span>
              <span class="muted">${actorName(t, e)} · ${formatTime(this.hass, t, e.last_ts)} · ${t("entities.count", { count: e.count })}</span>
            </button>`)}</div>`))}
    `;
  }
}
customElements.define("eal-entities-view", EntitiesView);
