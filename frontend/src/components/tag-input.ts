import { css, html } from "lit";
import type { Option } from "../models/types";
import { shared } from "../styles/shared";
import { AuditElement } from "./base";

/** List editor with suggestions. Emits "value-changed". */
export class TagInput extends AuditElement {
  static override properties = {
    ...AuditElement.properties, label: {}, value: { attribute: false }, suggestions: { attribute: false },
  };
  declare label: string;
  declare value: string[];
  declare suggestions: Option[];

  constructor() {
    super();
    this.value = [];
    this.suggestions = [];
  }

  static override styles = [shared, css`
    :host { display: block; }
    .row { margin-top: 4px; }
    input { flex: 1; min-width: 0; }
    .chip { min-height: 30px; padding: 2px 10px; border-radius: 16px; overflow-wrap: anywhere; }
  `];

  private add(): void {
    const input = this.renderRoot.querySelector("input") as HTMLInputElement;
    const items = input.value.split(",").map((v) => v.trim()).filter((v) => v && !this.value.includes(v));
    input.value = "";
    if (items.length) this.dispatchEvent(new CustomEvent("value-changed", { detail: [...this.value, ...items] }));
  }

  override render() {
    return html`<label>${this.label}</label>
      <div class="row">${this.value.map((item) => html`<button class="btn chip" aria-label=${this.t("filter.remove", { name: item })}
        @click=${() => this.dispatchEvent(new CustomEvent("value-changed", { detail: this.value.filter((v) => v !== item) }))}>
        ${item}<ha-icon icon="mdi:close" aria-hidden="true"></ha-icon></button>`)}</div>
      <div class="row">
        <input class="field" list="suggestions" aria-label=${this.label}
          @change=${this.add} @keydown=${(e: KeyboardEvent) => e.key === "Enter" && this.add()} />
        <button class="btn" @click=${this.add}>${this.t("common.add")}</button>
      </div>
      <datalist id="suggestions">${this.suggestions.slice(0, 1000).map((s) => html`<option value=${s.id}>${s.name}</option>`)}</datalist>`;
  }
}
customElements.define("eal-tag-input", TagInput);
