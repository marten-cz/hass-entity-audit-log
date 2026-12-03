import { css, html, nothing, type PropertyValues } from "lit";
import "../components/filter-bar";
import "../components/pagination";
import "../components/record-list";
import { COLUMNS } from "../components/record-table";
import type { FilterOptions, Filters, LiveEvent, QueryResult } from "../models/types";
import { download } from "../services/api";
import type { Prefs } from "../services/prefs";
import { shared } from "../styles/shared";
import { DataView } from "./data-view";

const MAX_IN_PLACE = 10;

export class ActivityView extends DataView<QueryResult> {
  static override properties = {
    ...DataView.properties, filters: { attribute: false }, prefs: { attribute: false },
    options: { attribute: false }, compact: { type: Boolean }, defaultView: {},
    page: { state: true }, sort: { state: true }, descending: { state: true }, fresh: { state: true },
  };
  declare filters: Filters;
  declare prefs: Prefs;
  declare options: FilterOptions | undefined;
  declare compact: boolean;
  declare defaultView: "table" | "timeline";
  declare page: number;
  declare sort: string;
  declare descending: boolean;
  declare fresh: number;
  private newIds = new Set<string>();
  /** Supplied by the panel: whether the reader has scrolled away from the top. */
  atTop: () => boolean = () => true;

  constructor() {
    super();
    this.filters = {};
    this.compact = false;
    this.defaultView = "table";
    this.page = 1;
    this.sort = "time";
    this.descending = true;
    this.fresh = 0;
  }

  static override styles = [shared, css`
    :host { display: flex; flex-direction: column; gap: 10px; }
    .columns { position: relative; }
    .columns div { position: absolute; z-index: 15; right: 0; padding: 10px; min-width: 180px; }
    .columns label { display: flex; gap: 8px; padding: 4px 0; }
    summary.btn { list-style: none; }
  `];

  protected override triggers(): string[] {
    return ["version", "filters", "page", "sort", "descending", "pageSize"];
  }

  protected override willUpdate(changed: PropertyValues): void {
    if (this.hasUpdated && changed.has("filters")) this.page = 1;
    if (this.hasUpdated && changed.has("prefs")) {
      const before = changed.get("prefs") as Prefs | undefined;
      if (before && before.pageSize !== this.prefs.pageSize) {
        this.page = 1;
        void this.updateComplete.then(() => this.load());
      }
    }
    super.willUpdate(changed);
  }

  protected fetch(): Promise<QueryResult> {
    this.newIds.clear();
    this.fresh = 0;
    return this.api.query(this.filters, this.page, this.prefs.pageSize, this.sort, this.descending);
  }

  /** React to committed records without moving what the reader is looking at. */
  async live(event: LiveEvent): Promise<void> {
    if (event.event !== "records") {
      await this.load(true);
      return;
    }
    const following = this.page === 1 && this.sort === "time" && this.descending && this.atTop();
    if (following) {
      await this.load(true);
      return;
    }
    for (const id of event.created ?? []) this.newIds.add(id);
    this.fresh = this.newIds.size;
    const shown = new Set(this.data?.records.map((r) => r.id));
    const updated = (event.ids ?? []).filter((id) => shown.has(id)).slice(0, MAX_IN_PLACE);
    for (const id of updated) {
      const { record } = await this.api.get(id);
      if (record && this.data) {
        this.data = { ...this.data, records: this.data.records.map((r) => (r.id === id ? record : r)) };
      }
    }
  }

  private showNew(): void {
    this.page = 1;
    this.sort = "time";
    this.descending = true;
    this.emit("scroll-top");
    void this.updateComplete.then(() => this.load());
  }

  private setPrefs(changes: Partial<Prefs>): void {
    this.emit("prefs-changed", changes);
  }

  private async export_(value: string): Promise<void> {
    const [format, scope] = value.split(":") as ["csv" | "json", string];
    try {
      await download(this.api, format, scope === "all" ? {} : this.filters);
    } catch (err) {
      this.error = (err as { message?: string })?.message ?? String(err);
    }
  }

  override render() {
    const t = this.t;
    const view = this.prefs.view || this.defaultView;
    const timeline = this.compact || view === "timeline";
    const records = this.data?.records ?? [];
    return html`
      <eal-filter-bar .hass=${this.hass} .filters=${this.filters} .options=${this.options} ?compact=${this.compact}></eal-filter-bar>
      <div class="row">
        ${this.compact ? nothing : html`
          <button class="btn view-table" aria-pressed=${view === "table"} @click=${() => this.setPrefs({ view: "table" })}>${t("activity.table")}</button>
          <button class="btn view-timeline" aria-pressed=${view === "timeline"} @click=${() => this.setPrefs({ view: "timeline" })}>${t("activity.timeline")}</button>`}
        <span class="spacer"></span>
        ${timeline ? nothing : html`<details class="columns"><summary class="btn">${t("activity.columns")}</summary>
          <div class="card">${COLUMNS.filter((c) => c !== "details").map((c) => html`<label>
            <input type="checkbox" .checked=${!this.prefs.hiddenColumns.includes(c)}
              @change=${(e: Event) => this.setPrefs({
                hiddenColumns: (e.target as HTMLInputElement).checked
                  ? this.prefs.hiddenColumns.filter((x) => x !== c) : [...this.prefs.hiddenColumns, c],
              })} />${t(`column.${c}`)}</label>`)}</div></details>`}
        <select class="field export" aria-label=${t("activity.export")}
          @change=${(e: Event) => { const s = e.target as HTMLSelectElement; if (s.value) void this.export_(s.value); s.value = ""; }}>
          <option value="">${t("activity.export")}…</option>
          <option value="csv:filtered">${t("activity.export_filtered", { format: "CSV" })}</option>
          <option value="json:filtered">${t("activity.export_filtered", { format: "JSON" })}</option>
          <option value="csv:all">${t("activity.export_all", { format: "CSV" })}</option>
          <option value="json:all">${t("activity.export_all", { format: "JSON" })}</option>
        </select>
        <button class="btn refresh" @click=${() => this.load()} ?disabled=${this.loading}>
          <ha-icon icon="mdi:refresh" aria-hidden="true"></ha-icon>${t("activity.refresh")}</button>
      </div>
      ${this.fresh ? html`<button class="banner new-records" @click=${this.showNew}>${t("activity.new_records", { count: this.fresh })}</button>` : nothing}
      ${this.loading && this.data ? html`<div class="muted" role="status">${t("common.loading")}</div>` : nothing}
      ${this.state() ?? (records.length === 0 ? html`<div class="card notice empty">${t("empty.records")}<div class="muted">${t("empty.hint")}</div></div>`
        : timeline
          ? html`<eal-record-list .hass=${this.hass} .records=${records}></eal-record-list>`
          : html`<eal-record-table .hass=${this.hass} .records=${records} .hidden_=${this.prefs.hiddenColumns}
              .sort=${this.sort} .descending=${this.descending}
              @sort-changed=${(e: CustomEvent) => { this.sort = e.detail.sort; this.descending = e.detail.descending; this.page = 1; }}></eal-record-table>`)}
      <eal-pagination .hass=${this.hass} .page=${this.page} .pageSize=${this.prefs.pageSize} .total=${this.data?.total ?? 0}
        @page-changed=${(e: CustomEvent<number>) => { this.page = e.detail; this.emit("scroll-top"); }}
        @page-size-changed=${(e: CustomEvent<number>) => this.setPrefs({ pageSize: e.detail })}></eal-pagination>
    `;
  }
}
customElements.define("eal-activity-view", ActivityView);
