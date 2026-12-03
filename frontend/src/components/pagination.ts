import { css, html } from "lit";
import { PAGE_SIZES } from "../models/types";
import { shared } from "../styles/shared";
import { AuditElement } from "./base";

/** Emits "page-changed" and "page-size-changed". */
export class Pagination extends AuditElement {
  static override properties = {
    ...AuditElement.properties, page: { type: Number }, pageSize: { type: Number }, total: { type: Number },
  };
  declare page: number;
  declare pageSize: number;
  declare total: number;

  static override styles = [shared, css`:host { display: block; }`];

  private button(page: number, icon: string, label: string, disabled: boolean) {
    return html`<button class="btn" aria-label=${this.t(label)} ?disabled=${disabled}
      @click=${() => this.emit("page-changed", page)}><ha-icon icon=${icon} aria-hidden="true"></ha-icon></button>`;
  }

  override render() {
    const pages = Math.max(1, Math.ceil(this.total / this.pageSize));
    const from = this.total ? (this.page - 1) * this.pageSize + 1 : 0;
    const to = Math.min(this.total, this.page * this.pageSize);
    return html`<div class="row">
      <span class="muted showing">${this.t("page.showing", { from, to, total: this.total })}</span>
      <span class="spacer"></span>
      <select class="field" aria-label=${this.t("page.size")}
        @change=${(e: Event) => this.emit("page-size-changed", Number((e.target as HTMLSelectElement).value))}>
        ${PAGE_SIZES.map((s) => html`<option value=${s} .selected=${s === this.pageSize}>${s}</option>`)}
      </select>
      ${this.button(1, "mdi:page-first", "page.first", this.page <= 1)}
      ${this.button(this.page - 1, "mdi:chevron-left", "page.previous", this.page <= 1)}
      <span>${this.page} / ${pages}</span>
      ${this.button(this.page + 1, "mdi:chevron-right", "page.next", this.page >= pages)}
      ${this.button(pages, "mdi:page-last", "page.last", this.page >= pages)}
    </div>`;
  }
}
customElements.define("eal-pagination", Pagination);
