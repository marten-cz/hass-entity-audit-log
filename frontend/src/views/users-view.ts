import { css, html } from "lit";
import type { UserStat } from "../models/types";
import { formatTime } from "../services/format";
import { shared } from "../styles/shared";
import { DataView } from "./data-view";

export class UsersView extends DataView<UserStat[]> {
  static override styles = [shared, css`
    :host { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 320px), 1fr)); gap: 8px; align-items: start; }
    article { display: flex; flex-direction: column; gap: 8px; padding: 14px; overflow-wrap: anywhere; }
    h2 { margin: 0; font-size: 1.0625rem; font-weight: 500; display: flex; gap: 8px; align-items: center; }
    .notice { grid-column: 1 / -1; }
  `];

  protected async fetch(): Promise<UserStat[]> {
    return (await this.api.users({})).users;
  }

  override render() {
    const t = this.t;
    const state = this.state();
    if (state) return state;
    const users = this.data ?? [];
    if (!users.length) return html`<div class="card notice empty">${t("empty.users")}</div>`;
    return html`${users.map((user) => {
      const name = user.username ?? user.user_id;
      const history = { range: "all", user_ids: [user.user_id] };
      return html`<article class="card">
        <h2><ha-icon icon="mdi:account" aria-hidden="true"></ha-icon>${name}</h2>
        <div>${t("users.total", { count: user.count })}</div>
        <div class="muted">${t("users.last")}: ${formatTime(this.hass, t, user.last_ts)}</div>
        <div class="row">${user.top_entities.map((e) => html`<button class="btn"
          @click=${() => this.emit("show-activity", { ...history, entity_ids: [e.entity_id] })}>
          ${e.entity_name ?? e.entity_id} (${e.count})</button>`)}</div>
        <div><button class="btn primary history" @click=${() => this.emit("show-activity", history)}>${t("users.history")}</button></div>
      </article>`;
    })}`;
  }
}
customElements.define("eal-users-view", UsersView);
