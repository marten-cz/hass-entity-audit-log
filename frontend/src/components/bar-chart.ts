import { css, html } from "lit";
import type { Overview } from "../models/types";
import { formatTime } from "../services/format";
import { shared } from "../styles/shared";
import { AuditElement } from "./base";

/** Dependency-free, theme-aware activity chart. */
export class BarChart extends AuditElement {
  static override properties = { ...AuditElement.properties, data: { attribute: false } };
  declare data: Overview["timeline"];

  static override styles = [shared, css`
    .chart { display: flex; align-items: flex-end; gap: 2px; height: 140px; }
    .col { flex: 1; min-width: 0; height: 100%; display: flex; align-items: flex-end; }
    .bar { width: 100%; background: var(--primary-color); border-radius: 3px 3px 0 0; }
    .axis { display: flex; justify-content: space-between; margin-top: 4px; }
  `];

  override render() {
    const { buckets, unit } = this.data ?? { buckets: [], unit: "hour" as const };
    if (!buckets.length) return html`<div class="notice">${this.t("empty.records")}</div>`;
    const max = Math.max(1, ...buckets.map((b) => b.count));
    const label = (ts: number) => formatTime(this.hass, this.t, ts, unit === "hour" ? "hour" : "day");
    return html`
      <div class="muted">${this.t(`overview.per_${unit}`, { max })}</div>
      <div class="chart" role="img" aria-label=${this.t("overview.activity_over_time")}>
        ${buckets.map((b) => html`<div class="col" title="${label(b.ts)}: ${b.count}">
          <div class="bar" style="height:${b.count ? Math.max(3, (b.count / max) * 100) : 0}%"></div></div>`)}
      </div>
      <div class="axis muted"><span>${label(buckets[0].ts)}</span>
        <span>${label(buckets[Math.floor(buckets.length / 2)].ts)}</span>
        <span>${label(buckets[buckets.length - 1].ts)}</span></div>`;
  }
}
customElements.define("eal-bar-chart", BarChart);
