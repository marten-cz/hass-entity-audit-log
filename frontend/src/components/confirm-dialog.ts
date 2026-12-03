import { css, html, nothing } from "lit";
import { shared } from "../styles/shared";
import { AuditElement } from "./base";

/** Modal confirmation. With `phrase`, it must be typed. Emits "confirmed" / "cancelled". */
export class ConfirmDialog extends AuditElement {
  static override properties = {
    ...AuditElement.properties, heading: {}, message: {}, phrase: {}, typed: { state: true },
  };
  declare heading: string;
  declare message: string;
  declare phrase: string;
  declare typed: string;

  constructor() {
    super();
    this.phrase = "";
    this.typed = "";
  }

  static override styles = [shared, css`
    .scrim { position: fixed; inset: 0; z-index: 200; display: flex; align-items: center; justify-content: center; padding: 16px; background: rgba(0, 0, 0, 0.5); }
    .card { padding: 20px; max-width: 440px; width: 100%; }
    h2 { margin: 0 0 8px; font-size: 1.125rem; font-weight: 500; }
    input { width: 100%; margin-top: 4px; }
    .row { justify-content: flex-end; margin-top: 16px; }
  `];

  override render() {
    return html`<div class="scrim" @keydown=${(e: KeyboardEvent) => e.key === "Escape" && this.emit("cancelled")}>
      <div class="card" role="alertdialog" aria-modal="true" aria-label=${this.heading}>
        <h2>${this.heading}</h2><p>${this.message}</p>
        ${this.phrase ? html`<label>${this.t("common.type_to_confirm", { phrase: this.phrase })}
          <input class="field" autocomplete="off" .value=${this.typed}
            @input=${(e: Event) => (this.typed = (e.target as HTMLInputElement).value)} /></label>` : nothing}
        <div class="row">
          <button class="btn cancel" @click=${() => this.emit("cancelled")}>${this.t("common.cancel")}</button>
          <button class="btn danger confirm" ?disabled=${!!this.phrase && this.typed !== this.phrase}
            @click=${() => this.emit("confirmed")}>${this.t("common.confirm")}</button>
        </div>
      </div></div>`;
  }
}
customElements.define("eal-confirm-dialog", ConfirmDialog);
