import { css, html, nothing } from "lit";
import type { AuditRecord } from "../models/types";
import { actorName, dayHeading, describeChange, entityName, formatTime, primaryChange } from "../services/format";
import { shared } from "../styles/shared";
import { AuditElement } from "./base";

export const COLUMNS = ["time", "actor", "source", "entity", "property", "previous", "new", "status", "details"] as const;
export type Column = (typeof COLUMNS)[number];
const SORTABLE = new Set<Column>(["time", "actor", "source", "entity", "property", "status"]);

/** Desktop table with sticky header. Emits "record-selected" and "sort-changed". */
export class RecordTable extends AuditElement {
  static override properties = {
    ...AuditElement.properties, records: { attribute: false }, hidden_: { attribute: false },
    sort: {}, descending: { type: Boolean },
  };
  declare records: AuditRecord[];
  declare hidden_: string[];
  declare sort: string;
  declare descending: boolean;

  constructor() {
    super();
    this.records = [];
    this.hidden_ = [];
    this.sort = "time";
    this.descending = true;
  }

  static override styles = [shared, css`
    :host { display: block; }
    .wrap { overflow: auto; max-height: var(--table-height, 70vh); }
    table { width: 100%; border-collapse: collapse; font-size: 0.875rem; }
    th, td { padding: 8px 10px; text-align: left; border-bottom: 1px solid var(--divider-color); vertical-align: middle; }
    th { position: sticky; top: 0; background: var(--card-background-color); z-index: 1; font-weight: 500; white-space: nowrap; }
    th button { background: none; border: 0; padding: 0; cursor: pointer; font-weight: 500; }
    tr.record { cursor: pointer; }
    tr.record:hover { background: var(--secondary-background-color); }
    tr.day td { background: var(--secondary-background-color); color: var(--secondary-text-color); font-weight: 500; padding: 4px 10px; }
    td.time { white-space: nowrap; font-variant-numeric: tabular-nums; }
    .entity { display: flex; gap: 6px; align-items: center; }
    td { overflow-wrap: anywhere; }
    .icon { background: none; border: 0; cursor: pointer; padding: 6px; }
  `];

  private header(column: Column) {
    const label = this.t(`column.${column}`);
    if (!SORTABLE.has(column)) return html`<th scope="col">${label}</th>`;
    const active = this.sort === column;
    return html`<th scope="col" aria-sort=${active ? (this.descending ? "descending" : "ascending") : "none"}>
      <button @click=${() => this.emit("sort-changed", {
        sort: column, descending: active ? !this.descending : column === "time",
      })}>${label}${active ? (this.descending ? " ▼" : " ▲") : ""}</button></th>`;
  }

  private cell(column: Column, record: AuditRecord) {
    const text = describeChange(this.t, this.hass, record, primaryChange(record));
    switch (column) {
      case "time": return html`<td class="time">${formatTime(this.hass, this.t, record.ts, "time")}</td>`;
      case "actor": return html`<td>${actorName(this.t, record)}${record.source_name && record.source_name !== record.actor
        ? html`<div class="muted">${this.t("value.via", { name: record.source_name })}</div>` : nothing}</td>`;
      case "source": return html`<td>${this.sourceBadge(record)}</td>`;
      case "entity": return html`<td><span class="entity">${this.entityIcon(record.entity_id, record.domain)}<span>${entityName(this.t, record)}</span></span></td>`;
      case "property": return html`<td>${text.label}${record.changes.length > 1
        ? html` <span class="muted">${this.t("value.more_changes", { count: record.changes.length - 1 })}</span>` : nothing}</td>`;
      case "previous": return html`<td>${text.previous}</td>`;
      case "new": return html`<td>${text.next}${text.note === "requested"
        ? html`<div class="muted">${this.t("value.requested")}</div>`
        : text.note === "differs" ? html`<div class="muted">${this.t("value.requested")}: ${text.requested}</div>` : nothing}</td>`;
      case "status": return html`<td>${this.statusBadge(record)}</td>`;
      default: return html`<td><button class="icon" aria-label=${this.t("column.details")}
        @click=${(e: Event) => { e.stopPropagation(); this.emit("record-selected", record); }}>
        <ha-icon icon="mdi:chevron-right" aria-hidden="true"></ha-icon></button></td>`;
    }
  }

  override render() {
    const columns = COLUMNS.filter((c) => !this.hidden_.includes(c));
    let day = "";
    const rows = this.records.map((record) => {
      const next = this.sort === "time" ? dayHeading(this.hass, this.t, record.ts) : "";
      const heading = next && next !== day;
      day = next;
      return html`${heading ? html`<tr class="day"><td colspan=${columns.length}>${next}</td></tr>` : nothing}
        <tr class="record" @click=${() => this.emit("record-selected", record)}>
          ${columns.map((c) => this.cell(c, record))}</tr>`;
    });
    return html`<div class="card wrap"><table>
      <thead><tr>${columns.map((c) => this.header(c))}</tr></thead>
      <tbody>${rows}</tbody></table></div>`;
  }
}
customElements.define("eal-record-table", RecordTable);
