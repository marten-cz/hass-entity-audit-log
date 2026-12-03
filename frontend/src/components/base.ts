import { LitElement, html, nothing } from "lit";
import type { AuditRecord, Hass } from "../models/types";
import { SOURCE_ICONS, STATUS_ICONS, domainIcon } from "../services/format";
import { localizer, type Localize } from "../services/i18n";

/** Common base: access to hass and translations. */
export class AuditElement extends LitElement {
  static override properties: Record<string, object> = { hass: { attribute: false } };
  declare hass: Hass;
  private cached?: Localize;
  private cachedLanguage?: string;

  get t(): Localize {
    const language = this.hass?.locale?.language ?? this.hass?.language;
    if (!this.cached || language !== this.cachedLanguage) {
      this.cachedLanguage = language;
      this.cached = localizer(language);
    }
    return this.cached;
  }

  emit(name: string, detail?: unknown): void {
    this.dispatchEvent(new CustomEvent(name, { detail, bubbles: true, composed: true }));
  }

  statusBadge(record: AuditRecord) {
    if (record.kind === "system") return nothing;
    const inferred = record.confidence === "inferred";
    return html`<span class="badge ${record.status}">
      <ha-icon icon=${STATUS_ICONS[record.status]} aria-hidden="true"></ha-icon>
      <span>${this.t(`status.${record.status}`)}</span>
      ${inferred ? html`<span class="muted inferred">${this.t("confidence.inferred")}</span>` : nothing}
    </span>`;
  }

  sourceBadge(record: AuditRecord) {
    return html`<span class="badge ${record.source_type}">
      <ha-icon icon=${SOURCE_ICONS[record.source_type]} aria-hidden="true"></ha-icon>
      <span>${this.t(`source.${record.source_type}`)}</span>
    </span>`;
  }

  entityIcon(entityId: string | null, domain: string | null) {
    const state = entityId ? this.hass?.states?.[entityId] : undefined;
    if (state && customElements.get("ha-state-icon")) {
      return html`<ha-state-icon .hass=${this.hass} .stateObj=${state} aria-hidden="true"></ha-state-icon>`;
    }
    return html`<ha-icon icon=${domainIcon(domain)} aria-hidden="true"></ha-icon>`;
  }
}
