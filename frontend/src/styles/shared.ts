import { css } from "lit";

export const shared = css`
  * { box-sizing: border-box; }
  button, input, select, textarea { font: inherit; color: inherit; }
  ha-icon, ha-state-icon { --mdc-icon-size: 18px; vertical-align: middle; flex: none; }
  .btn {
    display: inline-flex; align-items: center; justify-content: center; gap: 6px;
    min-height: 36px; padding: 6px 12px; cursor: pointer;
    background: var(--card-background-color); color: var(--primary-text-color);
    border: 1px solid var(--divider-color); border-radius: 8px;
  }
  .btn:hover:not(:disabled) { border-color: var(--primary-color); }
  .btn:disabled { opacity: 0.45; cursor: default; }
  .btn.primary { background: var(--primary-color); border-color: var(--primary-color); color: var(--text-primary-color, #fff); }
  .btn.danger { color: var(--error-color); border-color: var(--error-color); }
  .btn[aria-pressed="true"] { border-color: var(--primary-color); color: var(--primary-color); }
  .link { background: none; border: 0; padding: 0; color: var(--primary-color); cursor: pointer; text-align: left; }
  :focus-visible { outline: 2px solid var(--primary-color); outline-offset: 1px; }
  .field {
    min-height: 36px; padding: 6px 10px; max-width: 100%;
    background: var(--card-background-color); color: var(--primary-text-color);
    border: 1px solid var(--divider-color); border-radius: 8px;
  }
  .card {
    background: var(--card-background-color); border: 1px solid var(--divider-color);
    border-radius: var(--ha-card-border-radius, 12px); min-width: 0;
  }
  .muted { color: var(--secondary-text-color); font-size: 0.875em; }
  .row { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
  .spacer { flex: 1; }
  .notice { padding: 32px 16px; text-align: center; color: var(--secondary-text-color); }
  .error { color: var(--error-color); }
  .banner {
    display: flex; align-items: center; gap: 8px; width: 100%; justify-content: center; padding: 8px;
    border: 1px solid var(--info-color, var(--primary-color)); border-radius: 8px;
    background: var(--card-background-color); cursor: pointer;
  }
  .badge { display: inline-flex; align-items: center; gap: 4px; font-size: 0.9em; white-space: nowrap; }
  .badge ha-icon { --mdc-icon-size: 16px; color: var(--badge-color, var(--secondary-text-color)); }
  .badge.confirmed { --badge-color: var(--success-color, #43a047); }
  .badge.pending { --badge-color: var(--info-color, #039be5); }
  .badge.unconfirmed { --badge-color: var(--warning-color, #ffa600); }
  .badge.failed { --badge-color: var(--error-color, #db4437); }
  .badge.user { --badge-color: var(--primary-color); }
  .badge.automation, .badge.script { --badge-color: var(--accent-color, var(--primary-color)); }
  .inferred { border-bottom: 1px dashed var(--secondary-text-color); }
`;
