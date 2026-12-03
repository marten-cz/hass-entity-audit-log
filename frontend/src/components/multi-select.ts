import { css, html, nothing } from "lit";
import type { Option } from "../models/types";
import { shared } from "../styles/shared";
import { AuditElement } from "./base";

/** Compact multi-select dropdown with search. Emits "selection-changed". */
export class MultiSelect extends AuditElement {
  static override properties = {
    ...AuditElement.properties,
    label: {}, options: { attribute: false }, selected: { attribute: false },
    open: { state: true }, needle: { state: true },
  };
  declare label: string;
  declare options: Option[];
  declare selected: string[];
  declare open: boolean;
  declare needle: string;

  constructor() {
    super();
    this.label = "";
    this.options = [];
    this.selected = [];
    this.open = false;
    this.needle = "";
  }

  static override styles = [shared, css`
    :host { position: relative; display: inline-block; }
    .menu {
      position: absolute; z-index: 20; top: calc(100% + 4px); left: 0; width: 280px; max-width: 86vw;
      padding: 8px; box-shadow: 0 6px 24px rgba(0, 0, 0, 0.25);
    }
    .items { max-height: 260px; overflow: auto; margin-top: 6px; }
    label { display: flex; gap: 10px; align-items: center; padding: 8px 4px; cursor: pointer; overflow-wrap: anywhere; }
    input[type="search"] { width: 100%; }
    @media (max-width: 600px) {
      :host { position: static; }
      .menu { left: 12px; right: 12px; width: auto; max-width: none; top: auto; }
    }
  `];

  private readonly outside = (event: Event) => {
    if (!event.composedPath().includes(this)) this.open = false;
  };

  override connectedCallback(): void {
    super.connectedCallback();
    document.addEventListener("pointerdown", this.outside);
  }

  override disconnectedCallback(): void {
    document.removeEventListener("pointerdown", this.outside);
    super.disconnectedCallback();
  }

  private toggle(id: string, checked: boolean): void {
    const next = checked ? [...this.selected, id] : this.selected.filter((v) => v !== id);
    this.dispatchEvent(new CustomEvent("selection-changed", { detail: next }));
  }

  override render() {
    const needle = this.needle.toLocaleLowerCase();
    const visible = this.options
      .filter((o) => !needle || `${o.name} ${o.id}`.toLocaleLowerCase().includes(needle))
      .slice(0, 200);
    return html`
      <button class="btn" aria-haspopup="true" aria-expanded=${this.open}
        aria-pressed=${this.selected.length > 0} @click=${() => (this.open = !this.open)}>
        ${this.label}${this.selected.length ? ` (${this.selected.length})` : ""}
        <ha-icon icon="mdi:chevron-down" aria-hidden="true"></ha-icon>
      </button>
      ${this.open ? html`
        <div class="card menu" @keydown=${(e: KeyboardEvent) => e.key === "Escape" && (this.open = false)}>
          ${this.options.length > 8 ? html`<input class="field" type="search" aria-label=${this.t("filter.find")}
            placeholder=${this.t("filter.find")} .value=${this.needle}
            @input=${(e: Event) => (this.needle = (e.target as HTMLInputElement).value)} />` : nothing}
          <div class="items">
            ${visible.length ? visible.map((o) => html`
              <label><input type="checkbox" .checked=${this.selected.includes(o.id)}
                @change=${(e: Event) => this.toggle(o.id, (e.target as HTMLInputElement).checked)} />
                <span>${o.name}</span></label>`) : html`<div class="muted">${this.t("filter.none")}</div>`}
          </div>
        </div>` : nothing}
    `;
  }
}
customElements.define("eal-multi-select", MultiSelect);
