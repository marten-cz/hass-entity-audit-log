import { html, type PropertyValues } from "lit";
import { AuditElement } from "../components/base";
import type { Api } from "../services/api";

/** A view that loads data and renders loading and error states. */
export abstract class DataView<T> extends AuditElement {
  static override properties: Record<string, object> = {
    ...AuditElement.properties, api: { attribute: false }, version: { type: Number },
    data: { state: true }, loading: { state: true }, error: { state: true },
  };
  declare api: Api;
  declare version: number;
  declare data: T | undefined;
  declare loading: boolean;
  declare error: string;
  private sequence = 0;

  constructor() {
    super();
    this.version = 0;
    this.loading = false;
    this.error = "";
  }

  protected abstract fetch(): Promise<T>;
  /** Property names whose change requires new data. */
  protected triggers(): string[] {
    return ["version"];
  }

  protected override willUpdate(changed: PropertyValues): void {
    if (!this.hasUpdated || this.triggers().some((key) => changed.has(key))) void this.load();
  }

  async load(quiet = false): Promise<void> {
    const sequence = ++this.sequence;
    if (!quiet) this.loading = true;
    try {
      const data = await this.fetch();
      if (sequence !== this.sequence) return; // a newer request superseded this one
      this.data = data;
      this.error = "";
    } catch (err) {
      if (sequence !== this.sequence) return;
      this.error = (err as { message?: string })?.message ?? String(err);
    }
    this.loading = false;
  }

  protected state() {
    if (this.error) {
      return html`<div class="notice error" role="alert">${this.t("common.error")}: ${this.error}
        <div><button class="btn retry" @click=${() => this.load()}>${this.t("common.retry")}</button></div></div>`;
    }
    if (this.loading && !this.data) return html`<div class="notice loading" role="status">${this.t("common.loading")}</div>`;
    return undefined;
  }
}
