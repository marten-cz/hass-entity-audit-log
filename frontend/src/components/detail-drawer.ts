import { css, html, nothing, type PropertyValues } from "lit";
import type { AuditRecord, Evidence } from "../models/types";
import type { Api } from "../services/api";
import { actorName, describeChange, entityName, formatTime, formatValue, primaryChange } from "../services/format";
import { shared } from "../styles/shared";
import { AuditElement } from "./base";

/** Record details: a side drawer on wide screens, full screen on narrow ones. */
export class DetailDrawer extends AuditElement {
  static override properties = {
    ...AuditElement.properties, record: { attribute: false }, api: { attribute: false },
    related: { state: true }, copied: { state: true },
  };
  declare record: AuditRecord;
  declare api: Api;
  declare related: AuditRecord[] | undefined;
  declare copied: boolean;

  static override styles = [shared, css`
    .scrim { position: fixed; inset: 0; background: rgba(0, 0, 0, 0.45); z-index: 100; }
    aside {
      position: fixed; z-index: 101; top: 0; right: 0; bottom: 0; width: min(460px, 100vw);
      overflow: auto; padding: 16px 20px 32px;
      padding-top: calc(16px + var(--safe-area-inset-top, 0px));
      padding-bottom: calc(32px + var(--safe-area-inset-bottom, 0px));
      background: var(--card-background-color); color: var(--primary-text-color);
      box-shadow: -4px 0 24px rgba(0, 0, 0, 0.3);
    }
    @media (max-width: 700px) { aside { width: 100vw; } }
    header { display: flex; gap: 8px; align-items: flex-start; }
    h2 { margin: 0; font-size: 1.25rem; font-weight: 500; flex: 1; overflow-wrap: anywhere; }
    h3 { font-size: 0.9375rem; margin: 20px 0 6px; padding-top: 12px; border-top: 1px solid var(--divider-color); }
    .headline { font-size: 1.375rem; margin: 12px 0; overflow-wrap: anywhere; }
    dl { display: grid; grid-template-columns: minmax(110px, 40%) minmax(0, 1fr); gap: 4px 12px; margin: 8px 0; }
    dt { color: var(--secondary-text-color); }
    dd { margin: 0; overflow-wrap: anywhere; }
    pre { margin: 4px 0; padding: 8px; border-radius: 8px; background: var(--secondary-background-color);
      white-space: pre-wrap; overflow-wrap: anywhere; font-size: 0.8125rem; }
    table { width: 100%; border-collapse: collapse; font-size: 0.875rem; }
    th, td { text-align: left; padding: 4px 6px 4px 0; border-bottom: 1px solid var(--divider-color); overflow-wrap: anywhere; }
    ul { padding-left: 18px; margin: 6px 0; }
    .actions { margin-top: 16px; }
  `];

  private readonly onKey = (event: KeyboardEvent) => {
    if (event.key === "Escape") this.emit("drawer-closed");
  };

  override connectedCallback(): void {
    super.connectedCallback();
    window.addEventListener("keydown", this.onKey);
  }

  override disconnectedCallback(): void {
    window.removeEventListener("keydown", this.onKey);
    super.disconnectedCallback();
  }

  protected override willUpdate(changed: PropertyValues): void {
    const previous = changed.get("record") as AuditRecord | undefined;
    if (changed.has("record") && previous?.id !== this.record.id) {
      this.related = undefined;
      this.copied = false;
    }
  }

  protected override firstUpdated(): void {
    this.renderRoot.querySelector<HTMLButtonElement>(".close")?.focus();
  }

  private technical(): string {
    return JSON.stringify(this.record, null, 2);
  }

  private async copy(): Promise<void> {
    const text = this.technical();
    try {
      await navigator.clipboard.writeText(text);
    } catch {
      // Plain-http installations have no async clipboard.
      const area = document.createElement("textarea");
      area.value = text;
      document.body.appendChild(area);
      area.select();
      document.execCommand("copy");
      area.remove();
    }
    this.copied = true;
  }

  private async loadRelated(): Promise<void> {
    this.related = (await this.api.related(this.record.id)).records;
  }

  private evidence(item: Evidence): string {
    return this.t(`evidence.${item.code}`, item);
  }

  private rows(pairs: [string, unknown][]) {
    return html`<dl>${pairs.filter(([, v]) => v !== null && v !== undefined && v !== "")
      .map(([k, v]) => html`<dt>${this.t(k)}</dt><dd>${v}</dd>`)}</dl>`;
  }

  override render() {
    const r = this.record;
    const t = this.t;
    const main = primaryChange(r);
    const text = describeChange(t, this.hass, r, main);
    const time = (ts: number | null) => (ts ? formatTime(this.hass, t, ts, "precise") : null);
    const service = r.service_domain ? `${r.service_domain}.${r.service_name}` : null;
    const value = (v: unknown) => formatValue(t, this.hass, main ?? { property: "state", unit: null }, v, r.domain);
    const name = entityName(t, r);
    const methods = (r.metadata?.correlation_methods as string[] | undefined) ?? [];
    return html`
      <div class="scrim" @click=${() => this.emit("drawer-closed")}></div>
      <aside role="dialog" aria-modal="true" aria-label=${name}>
        <header>
          ${this.entityIcon(r.entity_id, r.domain)}<h2>${name}</h2>
          <button class="btn close" aria-label=${t("common.close")} @click=${() => this.emit("drawer-closed")}>
            <ha-icon icon="mdi:close" aria-hidden="true"></ha-icon></button>
        </header>
        <div class="muted">${text.label}</div>
        ${r.kind === "system" ? nothing : html`<div class="headline">${text.previous} → ${text.next}
          ${text.note === "requested" ? html`<span class="muted">${t("value.requested")}</span>` : nothing}</div>`}
        ${this.rows([
          ["detail.initiated_by", actorName(t, r)],
          ["detail.source", this.sourceBadge(r)],
          ["detail.mechanism", r.source_name && r.source_name !== r.actor ? r.source_name : null],
          ["detail.requested_at", time(r.request_ts)],
          ["detail.confirmed_at", r.status === "confirmed" ? time(r.confirm_ts) : null],
          ["detail.time", r.request_ts ? null : time(r.ts)],
          ["detail.status", this.statusBadge(r)],
          ["detail.attribution", t(`confidence.${r.confidence}`)],
          ["detail.area", r.area_name],
          ["detail.device", r.device_name],
          ["detail.entity_id", r.entity_id],
          ["detail.service", service],
        ])}
        ${main && main.property !== "execution" ? this.rows([
          ["detail.requested_value", main.has_requested ? value(main.requested) : t("value.nothing_requested")],
          ["detail.previous_value", value(main.previous)],
          ["detail.observed_value", main.has_observed ? value(main.observed) : t("value.not_observed")],
        ]) : nothing}
        ${r.changes.length > 1 ? html`<h3>${t("detail.all_changes")}</h3><table>
          <tr><th>${t("column.property")}</th><th>${t("column.previous")}</th><th>${t("value.requested_title")}</th><th>${t("value.observed_title")}</th></tr>
          ${r.changes.map((c) => {
            const d = describeChange(t, this.hass, r, c);
            return html`<tr><td>${d.label}</td><td>${d.previous}</td><td>${c.has_requested ? d.requested || d.next : "—"}</td>
              <td>${c.has_observed ? d.next : "—"}</td></tr>`;
          })}</table>` : nothing}

        <h3>${t("detail.evidence")}</h3>
        <p>${t(`confidence_help.${r.confidence}`)}</p>
        ${methods.includes("heuristic") ? html`<p class="heuristic">${t("detail.heuristic_explanation")}</p>` : nothing}
        ${r.status === "unconfirmed" ? html`<p>${t(r.metadata?.no_observable_effect ? "detail.no_effect" : "detail.unconfirmed_explanation")}</p>` : nothing}
        <ul>${(r.evidence ?? []).map((e) => html`<li>${this.evidence(e)}</li>`)}</ul>

        <div class="row actions">
          ${r.entity_id ? html`
            <button class="btn" @click=${() => this.emit("hass-more-info", { entityId: r.entity_id })}>${t("detail.open_entity")}</button>
            <button class="btn" @click=${() => this.emit("show-activity", { range: "all", entity_ids: [r.entity_id] })}>${t("detail.entity_history")}</button>` : nothing}
          ${r.user_id || r.actor ? html`<button class="btn" @click=${() => this.emit("show-activity",
            r.user_id ? { range: "all", user_ids: [r.user_id] } : { range: "all", actors: [r.actor] })}>${t("detail.actor_history")}</button>` : nothing}
          <button class="btn related" @click=${this.loadRelated}>${t("detail.related")}</button>
        </div>
        ${this.related ? html`<ul>${this.related.length ? this.related.map((other) => html`<li>
          <button class="link" @click=${() => this.emit("record-selected", other)}>
            ${formatTime(this.hass, t, other.ts, "time")} · ${entityName(t, other)} · ${describeChange(t, this.hass, other, primaryChange(other)).summary}</button>
          </li>`) : html`<li>${t("detail.no_related")}</li>`}</ul>` : nothing}

        <h3>${t("detail.technical")}</h3>
        ${this.rows([
          ["detail.record_id", r.id], ["detail.context_id", r.context_id], ["detail.parent_id", r.parent_id],
          ["detail.correlation_id", r.correlation_id],
        ])}
        ${r.service_data ? html`<div class="muted">${t("detail.service_data")}</div><pre>${JSON.stringify(r.service_data, null, 2)}</pre>` : nothing}
        <details><summary>${t("detail.raw")}</summary><pre>${this.technical()}</pre></details>
        <div class="row actions"><button class="btn copy" @click=${this.copy}>${t(this.copied ? "detail.copied" : "detail.copy")}</button></div>
      </aside>`;
  }
}
customElements.define("eal-detail-drawer", DetailDrawer);
