/** Non-sensitive display preferences only: no filters, names or records. */
export interface Prefs {
  tab: string;
  view: "table" | "timeline" | "";
  pageSize: number;
  hiddenColumns: string[];
}

const KEY = "entity_audit_log.prefs";
const DEFAULTS: Prefs = { tab: "overview", view: "", pageSize: 50, hiddenColumns: [] };

export function loadPrefs(): Prefs {
  try {
    return { ...DEFAULTS, ...JSON.parse(localStorage.getItem(KEY) ?? "{}") };
  } catch {
    return { ...DEFAULTS };
  }
}

export function savePrefs(prefs: Prefs): void {
  try {
    localStorage.setItem(KEY, JSON.stringify(prefs));
  } catch {
    /* private mode */
  }
}
