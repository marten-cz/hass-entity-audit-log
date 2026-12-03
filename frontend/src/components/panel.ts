import { css, html, nothing, type PropertyValues } from "lit";
import type { AuditRecord, FilterOptions, Filters, LiveEvent, Overview, Settings } from "../models/types";
import { Api } from "../services/api";
import { loadPrefs, savePrefs, type Prefs } from "../services/prefs";
import { shared } from "../styles/shared";
import "../views/activity-view";
import type { ActivityView } from "../views/activity-view";
import "../views/entities-view";
import "../views/overview-view";
import "../views/settings-view";
import "../views/users-view";
import type { DataView } from "../views/data-view";
import { AuditElement } from "./base";
import "./detail-drawer";

const TABS = ["overview", "activity", "entities", "users", "settings"] as const;
const COMPACT_WIDTH = 870;
const LIVE_DEBOUNCE = 800;
const OPTIONS_MAX_AGE = 30_000;

export class AuditLogPanel extends AuditElement {
  static override properties = {
    ...AuditElement.properties, narrow: { type: Boolean },
    prefs: { state: true }, filters: { state: true }, options: { state: true }, settings: { state: true },
    today: { state: true }, selected: { state: true }, compact: { state: true }, live: { state: true },
    version: { state: true }, failure: { state: true },
  };
  declare narrow: boolean;
  declare prefs: Prefs;
  declare filters: Filters | undefined;
  declare options: FilterOptions | undefined;
  declare settings: Settings | undefined;
  declare today: Overview["totals"] | undefined;
  declare selected: AuditRecord | undefined;
  declare compact: boolean;
  declare live: boolean;
  declare version: number;
  declare failure: string;

  readonly api = new Api(() => this.hass);
  private unsubscribe?: () => unknown;
  private observer?: ResizeObserver;
  private pending: LiveEvent[] = [];
  private timer?: number;
  private started = false;
  private optionsAt = 0;

  constructor() {
    super();
    this.prefs = loadPrefs();
    this.compact = false;
    this.live = false;
    this.version = 0;
    this.failure = "";
    this.narrow = false;
  }

  static override styles = [shared, css`
    :host {
      display: flex; flex-direction: column; height: 100vh; height: 100dvh; overflow: hidden;
      background: var(--primary-background-color); color: var(--primary-text-color);
      font-family: var(--ha-font-family-body, Roboto, "Noto Sans", sans-serif); line-height: 1.4;
    }
    header {
      display: flex; align-items: center; gap: 12px; padding: 8px 16px;
      padding-top: calc(8px + var(--safe-area-inset-top, 0px));
      background: var(--app-header-background-color, var(--primary-color));
      color: var(--app-header-text-color, var(--text-primary-color, #fff));
      border-bottom: var(--app-header-border-bottom, none);
    }
    h1 { margin: 0; font-size: 1.25rem; font-weight: 400; }
    .subtitle { font-size: 0.8125rem; opacity: 0.8; }
    header button { background: none; border: 0; color: inherit; cursor: pointer; min-width: 40px; min-height: 40px; }
    .live { display: flex; align-items: center; gap: 6px; font-size: 0.875rem; white-space: nowrap; }
    .dot { width: 8px; height: 8px; border-radius: 50%; border: 1px solid currentColor; }
    .dot.on { background: currentColor; }
    .scroll { flex: 1; overflow: auto; padding-bottom: var(--safe-area-inset-bottom, 0px); }
    .content { max-width: 1400px; margin: 0 auto; padding: 12px; display: flex; flex-direction: column; gap: 12px; }
    .summary { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); overflow: hidden; }
    .summary div { padding: 8px 12px; text-align: center; }
    .summary div + div { border-left: 1px solid var(--divider-color); }
    .summary strong { display: block; font-size: 1.25rem; font-weight: 500; }
    nav { display: flex; gap: 4px; overflow-x: auto; border-bottom: 1px solid var(--divider-color); }
    nav button {
      background: none; border: 0; border-bottom: 2px solid transparent; padding: 10px 14px; min-height: 44px;
      cursor: pointer; white-space: nowrap;
    }
    nav button[aria-selected="true"] { border-bottom-color: var(--primary-color); color: var(--primary-color); font-weight: 500; }
    @media (max-width: 600px) {
      header { padding-left: 4px; padding-right: 4px; gap: 4px; }
      .subtitle { display: none; }
      .summary div { padding: 6px 2px; }
      .summary .muted { font-size: 0.6875rem; }
      nav button { padding: 10px; }
      .content { padding: 8px; }
    }
  `];

  override connectedCallback(): void {
    super.connectedCallback();
    if (typeof ResizeObserver !== "undefined") {
      this.observer = new ResizeObserver(([entry]) => {
        if (entry.contentRect.width) this.compact = entry.contentRect.width < COMPACT_WIDTH;
      });
      this.observer.observe(this);
    }
    if (this.started) void this.connectLive();
  }

  override disconnectedCallback(): void {
    this.observer?.disconnect();
    this.unsubscribe?.();
    this.unsubscribe = undefined;
    this.live = false;
    window.clearTimeout(this.timer);
    this.timer = undefined;
    super.disconnectedCallback();
  }

  protected override updated(changed: PropertyValues): void {
    if (changed.has("hass") && this.hass && !this.started && this.hass.user?.is_admin !== false) {
      this.started = true;
      void this.start();
    }
  }

  private async start(): Promise<void> {
    try {
      const { settings } = await this.api.config();
      this.settings = settings;
      this.filters ??= { range: settings.default_range as Filters["range"] };
      this.failure = "";
      await Promise.all([this.refreshSummary(), this.connectLive()]);
    } catch (err) {
      this.failure = (err as { message?: string })?.message ?? String(err);
      this.filters ??= { range: "today" };
    }
  }

  private async refreshSummary(): Promise<void> {
    this.today = (await this.api.overview({ range: "today" })).totals;
    if (Date.now() - this.optionsAt > OPTIONS_MAX_AGE) {
      this.optionsAt = Date.now();
      this.options = await this.api.filterOptions();
    }
  }

  private async connectLive(): Promise<void> {
    if (this.unsubscribe) return;
    const unsubscribe = await this.api.subscribe((event) => this.onLive(event));
    if (!this.isConnected) {
      void unsubscribe();
      return;
    }
    this.unsubscribe = unsubscribe;
    this.live = true;
  }

  private onLive(event: LiveEvent): void {
    this.pending.push(event);
    // Throttle: a busy house must not turn into continuous querying.
    this.timer ??= window.setTimeout(() => void this.applyLive(), LIVE_DEBOUNCE);
  }

  private async applyLive(): Promise<void> {
    this.timer = undefined;
    const events = this.pending.splice(0);
    const other = events.find((e) => e.event !== "records");
    if (events.some((e) => e.event === "config")) this.settings = (await this.api.config()).settings;
    const merged: LiveEvent = other ?? {
      event: "records",
      ids: [...new Set(events.flatMap((e) => e.ids ?? []))],
      created: events.flatMap((e) => e.created ?? []),
    };
    const view = this.view();
    if (this.prefs.tab === "activity") await (view as ActivityView | null)?.live(merged);
    else if (this.prefs.tab !== "settings") await view?.load(true);
    await this.refreshSummary();
  }

  private view(): DataView<unknown> | null {
    return this.renderRoot.querySelector(".view") as DataView<unknown> | null;
  }

  private get scroller(): HTMLElement | null {
    return this.renderRoot.querySelector(".scroll");
  }

  private setPrefs(changes: Partial<Prefs>): void {
    this.prefs = { ...this.prefs, ...changes };
    savePrefs(this.prefs);
  }

  private showActivity(filters: Filters): void {
    this.selected = undefined;
    this.filters = filters;
    this.setPrefs({ tab: "activity" });
    this.scroller?.scrollTo?.({ top: 0 });
  }

  private menu() {
    if (customElements.get("ha-menu-button")) {
      return html`<ha-menu-button .hass=${this.hass} .narrow=${this.narrow}></ha-menu-button>`;
    }
    return this.narrow ? html`<button aria-label=${this.t("common.menu")}
      @click=${() => this.emit("hass-toggle-menu")}><ha-icon icon="mdi:menu"></ha-icon></button>` : nothing;
  }

  private content() {
    const common = { hass: this.hass, api: this.api, version: this.version };
    switch (this.prefs.tab) {
      case "activity":
        return html`<eal-activity-view class="view" .hass=${common.hass} .api=${common.api} .version=${common.version}
          .filters=${this.filters!} .prefs=${this.prefs} .options=${this.options} ?compact=${this.compact}
          .defaultView=${(this.settings?.default_view as "table") ?? "table"}
          .atTop=${() => (this.scroller?.scrollTop ?? 0) < 200 && !this.selected}></eal-activity-view>`;
      case "entities":
        return html`<eal-entities-view class="view" .hass=${common.hass} .api=${common.api} .version=${common.version}></eal-entities-view>`;
      case "users":
        return html`<eal-users-view class="view" .hass=${common.hass} .api=${common.api} .version=${common.version}></eal-users-view>`;
      case "settings":
        return html`<eal-settings-view class="view" .hass=${common.hass} .api=${common.api} .version=${common.version}></eal-settings-view>`;
      default:
        return html`<eal-overview-view class="view" .hass=${common.hass} .api=${common.api} .version=${common.version}></eal-overview-view>`;
    }
  }

  override render() {
    if (!this.hass) return nothing;
    const t = this.t;
    if (this.hass.user && !this.hass.user.is_admin) {
      return html`<div class="notice error" role="alert">${t("common.admin_only")}</div>`;
    }
    const summary: [string, string][] = [["total", "summary.actions"], ["users", "summary.users"],
      ["automation_actions", "summary.automations"], ["unconfirmed", "summary.unconfirmed"]];
    return html`
      <header>
        ${this.menu()}
        <div><h1>${t("title")}</h1><div class="subtitle">${t("subtitle")}</div></div>
        <span class="spacer"></span>
        <span class="live" role="status"><span class="dot ${this.live && this.settings?.live_updates ? "on" : ""}"></span>
          ${t(this.live && this.settings?.live_updates ? "live.on" : "live.off")}</span>
        <button class="settings" aria-label=${t("tab.settings")} @click=${() => this.setPrefs({ tab: "settings" })}>
          <ha-icon icon="mdi:cog" aria-hidden="true"></ha-icon></button>
      </header>
      <div class="scroll"
        @show-activity=${(e: CustomEvent<Filters>) => this.showActivity(e.detail)}
        @filters-changed=${(e: CustomEvent<Filters>) => (this.filters = e.detail)}
        @record-selected=${(e: CustomEvent<AuditRecord>) => (this.selected = e.detail)}
        @prefs-changed=${(e: CustomEvent<Partial<Prefs>>) => this.setPrefs(e.detail)}
        @scroll-top=${() => this.scroller?.scrollTo?.({ top: 0 })}
        @settings-saved=${(e: CustomEvent<Settings>) => (this.settings = e.detail)}>
        <div class="content">
          <div class="card summary">${summary.map(([key, label]) => html`<div data-summary=${key}>
            <strong>${this.today?.[key] ?? "–"}</strong><span class="muted">${t(label)}</span></div>`)}</div>
          <nav role="tablist">${TABS.map((tab) => html`<button role="tab" data-tab=${tab}
            aria-selected=${this.prefs.tab === tab} @click=${() => this.setPrefs({ tab })}>${t(`tab.${tab}`)}</button>`)}</nav>
          ${this.failure ? html`<div class="card notice error" role="alert">${t("common.error")}: ${this.failure}
            <div><button class="btn" @click=${() => this.start()}>${t("common.retry")}</button></div></div>` : nothing}
          ${this.filters ? this.content() : html`<div class="notice" role="status">${t("common.loading")}</div>`}
        </div>
      </div>
      ${this.selected ? html`<eal-detail-drawer .hass=${this.hass} .api=${this.api} .record=${this.selected}
        @drawer-closed=${() => (this.selected = undefined)}
        @record-selected=${(e: CustomEvent<AuditRecord>) => (this.selected = e.detail)}
        @show-activity=${(e: CustomEvent<Filters>) => this.showActivity(e.detail)}
        @hass-more-info=${() => (this.selected = undefined)}></eal-detail-drawer>` : nothing}
    `;
  }
}
customElements.define("entity-audit-log-panel", AuditLogPanel);
