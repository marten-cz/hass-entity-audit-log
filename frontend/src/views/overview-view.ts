import { css, html } from "lit";
import "../components/bar-chart";
import { RANGES } from "../components/filter-bar";
import "../components/record-list";
import type { Filters, Overview } from "../models/types";
import { formatTime } from "../services/format";
import { shared } from "../styles/shared";
import { DataView } from "./data-view";

const STATS: [string, string, Partial<Filters>][] = [
  ["total", "overview.total", {}],
  ["user_actions", "overview.user_actions", { source_types: ["user"] }],
  ["automation_actions", "overview.automation_actions", { source_types: ["automation"] }],
  ["users", "overview.users", { source_types: ["user"] }],
  ["unconfirmed", "overview.unconfirmed", { statuses: ["unconfirmed"] }],
  ["unknown_origin", "overview.unknown", { source_types: ["unknown"] }],
];

export class OverviewView extends DataView<Overview> {
  static override properties = { ...DataView.properties, range: { state: true } };
  declare range: Filters;

  constructor() {
    super();
    this.range = { range: "today" };
  }

  static override styles = [shared, css`
    :host { display: flex; flex-direction: column; gap: 12px; }
    .stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 8px; }
    .stat { padding: 12px; text-align: left; cursor: pointer; }
    .stat strong { display: block; font-size: 1.75rem; font-weight: 500; }
    .columns { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 360px), 1fr)); gap: 12px; align-items: start; }
    section { padding: 12px; }
    h2 { font-size: 1rem; font-weight: 500; margin: 0 0 8px; }
    ol { list-style: none; margin: 0; padding: 0; }
    ol button { display: flex; gap: 8px; align-items: center; width: 100%; padding: 8px 0; background: none; border: 0; cursor: pointer; text-align: left; }
  `];

  protected override triggers(): string[] {
    return ["version", "range"];
  }

  protected fetch(): Promise<Overview> {
    return this.api.overview(this.range);
  }

  private set_(changes: Filters): void {
    this.range = { ...this.range, ...changes };
  }

  private open(extra: Partial<Filters>): void {
    this.emit("show-activity", { ...this.range, ...extra });
  }

  override render() {
    const t = this.t;
    const data = this.data;
    return html`
      <div class="row">
        <select class="field range" aria-label=${t("filter.range")}
          @change=${(e: Event) => this.set_({ range: (e.target as HTMLSelectElement).value as Filters["range"] })}>
          ${RANGES.map((r) => html`<option value=${r} .selected=${this.range.range === r}>${t(`range.${r}`)}</option>`)}
        </select>
        ${this.range.range === "custom" ? (["start_local", "end_local"] as const).map((key) => html`
          <input class="field" type="date" aria-label=${t(key === "start_local" ? "filter.from" : "filter.to")}
            .value=${this.range[key] ?? ""} @change=${(e: Event) => this.set_({ [key]: (e.target as HTMLInputElement).value })} />`) : ""}
      </div>
      ${this.state() ?? (data ? html`
        <div class="stats">${STATS.map(([key, label, filter]) => html`
          <button class="card stat" data-stat=${key} @click=${() => this.open(filter)}>
            <strong>${data.totals[key] ?? 0}</strong><span class="muted">${t(label)}</span></button>`)}</div>
        <section class="card"><h2>${t("overview.activity_over_time")}</h2>
          <eal-bar-chart .hass=${this.hass} .data=${data.timeline}></eal-bar-chart></section>
        <div class="columns">
          <section class="card"><h2>${t("overview.top_entities")}</h2>
            ${data.top_entities.length ? html`<ol>${data.top_entities.map((e) => html`<li>
              <button @click=${() => this.open({ entity_ids: [e.entity_id] })}>
                ${this.entityIcon(e.entity_id, e.domain)}<span>${e.entity_name ?? e.entity_id}</span>
                <span class="spacer"></span><span class="muted">${formatTime(this.hass, t, e.last, "time")}</span><strong>${e.count}</strong>
              </button></li>`)}</ol>` : html`<div class="notice">${t("empty.records")}</div>`}
          </section>
          <div><h2>${t("overview.recent")}</h2>
            ${data.recent.length ? html`<eal-record-list .hass=${this.hass} .records=${data.recent}></eal-record-list>`
              : html`<div class="card notice empty">${t("empty.records")}</div>`}
          </div>
        </div>` : "")}
    `;
  }
}
customElements.define("eal-overview-view", OverviewView);
