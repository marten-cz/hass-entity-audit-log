import { css, html, nothing } from "lit";
import type { AuditRecord } from "../models/types";
import { actorName, dayHeading, describeChange, entityName, formatTime, primaryChange } from "../services/format";
import { shared } from "../styles/shared";
import { AuditElement } from "./base";

/** Timeline / card list grouped by day. Emits "record-selected". */
export class RecordList extends AuditElement {
  static override properties = { ...AuditElement.properties, records: { attribute: false } };
  declare records: AuditRecord[];

  constructor() {
    super();
    this.records = [];
  }

  static override styles = [shared, css`
    h3 { margin: 12px 4px 6px; font-size: 0.875rem; font-weight: 500; color: var(--secondary-text-color); }
    ul { list-style: none; margin: 0; padding: 0; overflow: hidden; }
    li + li { border-top: 1px solid var(--divider-color); }
    button.item {
      display: grid; grid-template-columns: 76px minmax(0, 1fr) auto; gap: 2px 12px; width: 100%;
      padding: 10px 14px; background: none; border: 0; text-align: left; cursor: pointer;
    }
    button.item:hover { background: var(--secondary-background-color); }
    .time { grid-row: span 3; font-variant-numeric: tabular-nums; }
    .name { font-weight: 500; display: flex; gap: 6px; align-items: center; min-width: 0; }
    .name span, .change { overflow-wrap: anywhere; }
    .status { grid-column: 3; grid-row: 1 / span 3; align-self: end; justify-self: end; }
    .who { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
    @media (max-width: 600px) {
      button.item { grid-template-columns: minmax(0, 1fr); padding: 12px; }
      .time, .status { grid-column: 1; grid-row: auto; justify-self: start; }
    }
  `];

  override render() {
    const groups = new Map<string, AuditRecord[]>();
    for (const record of this.records) {
      const day = dayHeading(this.hass, this.t, record.ts);
      groups.set(day, [...(groups.get(day) ?? []), record]);
    }
    return html`${[...groups].map(([day, records]) => html`
      <h3>${day}</h3>
      <ul class="card">${records.map((record) => {
        const text = describeChange(this.t, this.hass, record, primaryChange(record));
        const extra = record.changes.length - 1;
        return html`<li><button class="item" @click=${() => this.emit("record-selected", record)}>
          <span class="time">${formatTime(this.hass, this.t, record.ts, "time")}</span>
          <span class="name">${this.entityIcon(record.entity_id, record.domain)}<span>${entityName(this.t, record)}</span></span>
          <span class="change">${text.summary}${extra > 0 ? html` <span class="muted">${this.t("value.more_changes", { count: extra })}</span>` : nothing}</span>
          <span class="who"><span>${actorName(this.t, record)}</span>${this.sourceBadge(record)}</span>
          <span class="status">${this.statusBadge(record)}</span>
        </button></li>`;
      })}</ul>`)}`;
  }
}
customElements.define("eal-record-list", RecordList);
