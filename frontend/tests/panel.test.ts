import { afterEach, describe, expect, it, vi } from "vitest";
import type { ActivityView } from "../src/views/activity-view";
import { deep, mockHass, mount, record, settle, text } from "./helpers";

afterEach(() => {
  document.body.innerHTML = "";
  localStorage.clear();
  vi.useRealTimers();
});

const sleep = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms));
const view = (panel: Element) => deep<ActivityView>(panel, "eal-activity-view")[0];

describe("activity", () => {
  it("renders human readable changes with status", async () => {
    const panel = await mount(mockHass());
    const shown = text(panel);
    for (const part of ["Living Room Thermostat", "Martin", "Target temperature", "21°C", "23°C", "Confirmed"]) {
      expect(shown).toContain(part);
    }
    expect(deep(panel, "th").map((th) => th.textContent?.trim().replace(" ▼", ""))).toContain("Previous");
    expect(shown).toContain("Actions today");
    expect(shown).toContain("142");
  });

  it("labels a requested but unobserved value", async () => {
    const pending = record({ status: "unconfirmed", changes: [{ property: "temperature", previous: 22, requested: 24,
      observed: null, unit: "°C", has_requested: true, has_observed: false }] });
    const shown = text(await mount(mockHass([pending])));
    expect(shown).toContain("requested");
    expect(shown).toContain("Unconfirmed");
  });

  it("never renders record data as HTML", async () => {
    const evil = '<img src=x onerror="window.pwned=1">';
    const panel = await mount(mockHass([record({ entity_name: evil, actor: evil })]));
    expect(deep(panel, "img")).toHaveLength(0);
    expect(text(panel)).toContain(evil);
  });

  it("shows empty and error states and can retry", async () => {
    const empty = await mount(mockHass([]));
    expect(deep(empty, ".empty")).toHaveLength(1);
    document.body.innerHTML = "";
    const mock = mockHass();
    mock.fail.add("records/query");
    const panel = await mount(mock);
    expect(text(panel)).toContain("boom");
    mock.fail.clear();
    deep<HTMLButtonElement>(panel, ".retry")[0].click();
    await settle();
    expect(text(panel)).toContain("Living Room Thermostat");
  });

  it("shows a loading state", async () => {
    const mock = mockHass();
    const original = mock.hass.callWS;
    mock.hass.callWS = ((m: Record<string, unknown>) =>
      String(m.type).endsWith("records/query") ? new Promise(() => undefined) : original(m)) as typeof original;
    const panel = await mount(mock);
    expect(deep(panel, ".loading")).toHaveLength(1);
  });

  it("applies filters server side, searches and clears", async () => {
    const mock = mockHass();
    const panel = await mount(mock);
    expect(mock.last("records/query")!.filters).toEqual({ range: "today" });
    const select = deep<HTMLSelectElement>(panel, "eal-filter-bar").flatMap((b) => deep<HTMLSelectElement>(b, "select.range"))[0];
    select.value = "7d";
    select.dispatchEvent(new Event("change"));
    await settle();
    expect(mock.last("records/query")!.filters).toEqual({ range: "7d" });
    const search = deep<HTMLInputElement>(panel, 'input[type="search"]')[0];
    search.value = "thermo";
    search.dispatchEvent(new Event("input"));
    await sleep(400);
    await settle();
    expect(mock.last("records/query")!.filters).toEqual({ range: "7d", search: "thermo" });
    deep<HTMLButtonElement>(panel, ".clear").find((b) => b.classList.contains("link"))!.click();
    await settle();
    expect(mock.last("records/query")!.filters).toEqual({ range: "all" });
  });

  it("selects users through the multi select and shows a removable chip", async () => {
    const mock = mockHass();
    const panel = await mount(mock);
    const users = deep(panel, "eal-multi-select")[0];
    deep<HTMLButtonElement>(users, "button")[0].click();
    await settle();
    deep<HTMLInputElement>(users, 'input[type="checkbox"]')[0].click();
    await settle();
    expect(mock.last("records/query")!.filters).toEqual({ range: "today", user_ids: ["u1"] });
    const chip = deep<HTMLButtonElement>(panel, ".chip").find((c) => c.textContent?.includes("User: Martin"))!;
    chip.click();
    await settle();
    expect(mock.last("records/query")!.filters).toEqual({ range: "today" });
  });

  it("paginates on the server", async () => {
    const mock = mockHass();
    mock.total = 142;
    const panel = await mount(mock);
    expect(text(panel)).toContain("Showing 1–50 of 142");
    deep<HTMLButtonElement>(panel, 'button[aria-label="Next page"]')[0].click();
    await settle();
    expect(mock.last("records/query")!.page).toBe(2);
    const size = deep<HTMLSelectElement>(panel, 'select[aria-label="Records per page"]')[0];
    size.value = "100";
    size.dispatchEvent(new Event("change"));
    await settle();
    expect(mock.last("records/query")).toMatchObject({ page: 1, page_size: 100 });
  });

  it("follows live updates at the top", async () => {
    const mock = mockHass();
    const panel = await mount(mock);
    mock.records = [record({ id: "r2", entity_name: "Kitchen Light" }), ...mock.records];
    mock.push({ event: "records", ids: ["r2"], created: ["r2"] });
    await sleep(950);
    await settle();
    expect(text(panel)).toContain("Kitchen Light");
    expect(deep(panel, ".new-records")).toHaveLength(0);
  });

  it("announces new records instead of moving a reader of history", async () => {
    const mock = mockHass();
    mock.total = 142;
    const panel = await mount(mock);
    deep<HTMLButtonElement>(panel, 'button[aria-label="Next page"]')[0].click();
    await settle();
    const queries = () => mock.calls.filter((c) => String(c.type).endsWith("records/query")).length;
    const before = queries();
    await view(panel).live({ event: "records", ids: ["n1", "n2"], created: ["n1", "n2"] });
    await settle();
    expect(queries()).toBe(before);
    expect(text(panel)).toContain("2 new records available");
    deep<HTMLButtonElement>(panel, ".new-records")[0].click();
    await settle();
    expect(mock.last("records/query")!.page).toBe(1);
  });

  it("opens the detail drawer with evidence and actions", async () => {
    const inferred = record({ confidence: "inferred", metadata: { correlation_methods: ["heuristic"] },
      evidence: [{ code: "heuristic_confirmation" }] });
    const mock = mockHass([inferred]);
    const panel = await mount(mock);
    deep<HTMLElement>(panel, "tr.record")[0].click();
    await settle();
    const drawer = deep(panel, "eal-detail-drawer")[0];
    const shown = text(drawer);
    for (const part of ["Initiated by", "ctx-1", "climate.set_temperature", "inferred", "sole pending request"]) {
      expect(shown).toContain(part);
    }
    const moreInfo = vi.fn();
    document.body.addEventListener("hass-more-info", moreInfo);
    deep<HTMLButtonElement>(drawer, "button").find((b) => b.textContent?.includes("Open entity"))!.click();
    expect(moreInfo.mock.calls[0][0].detail).toEqual({ entityId: "climate.living_room" });
    await settle();
    deep<HTMLElement>(panel, "tr.record")[0].click();
    await settle();
    deep<HTMLButtonElement>(panel, "button").find((b) => b.textContent?.includes("All actions by actor"))!.click();
    await settle();
    expect(deep(panel, "eal-detail-drawer")).toHaveLength(0);
    expect(mock.last("records/query")!.filters).toEqual({ range: "all", user_ids: ["u1"] });
  });

  it("uses cards without a table on narrow screens", async () => {
    const panel = await mount(mockHass());
    panel.compact = true;
    await settle();
    expect(deep(panel, "table")).toHaveLength(0);
    expect(deep(panel, "eal-record-list")).toHaveLength(1);
    expect(deep(panel, ".toggle")).toHaveLength(1);
    expect(deep(panel, "select.range")).toHaveLength(0);
    deep<HTMLButtonElement>(panel, ".toggle")[0].click();
    await settle();
    expect(deep(panel, "select.range")).toHaveLength(1);
  });
});

describe("other views", () => {
  it("overview shows totals", async () => {
    const panel = await mount(mockHass(), "overview");
    expect(deep(panel, '[data-stat="total"] strong')[0].textContent).toBe("142");
    expect(deep(panel, "eal-bar-chart")).toHaveLength(1);
  });

  it("users open filtered activity", async () => {
    const mock = mockHass();
    const panel = await mount(mock, "users");
    deep<HTMLButtonElement>(panel, ".history")[0].click();
    await settle();
    expect(mock.last("records/query")!.filters).toEqual({ range: "all", user_ids: ["u1"] });
  });

  it("entities open their history", async () => {
    const mock = mockHass();
    const panel = await mount(mock, "entities");
    deep<HTMLButtonElement>(panel, "button.entity")[0].click();
    await settle();
    expect(mock.last("records/query")!.filters).toEqual({ range: "all", entity_ids: ["climate.living_room"] });
  });

  it("settings save only changes and require typed confirmation to clear", async () => {
    const mock = mockHass();
    const panel = await mount(mock, "settings");
    const days = deep<HTMLInputElement>(panel, 'input[data-key="retention_days"]')[0];
    days.value = "30";
    days.dispatchEvent(new Event("change"));
    await settle();
    deep<HTMLButtonElement>(panel, ".apply")[0].click();
    await settle();
    expect(mock.last("config/update")!.changes).toEqual({ retention_days: 30 });
    deep<HTMLButtonElement>(panel, "button.clear.danger")[0].click();
    await settle();
    const confirm = deep<HTMLButtonElement>(panel, ".confirm")[0];
    expect(confirm.disabled).toBe(true);
    const input = deep<HTMLInputElement>(deep(panel, "eal-confirm-dialog")[0], "input")[0];
    input.value = "DELETE";
    input.dispatchEvent(new Event("input"));
    await settle();
    confirm.click();
    await settle();
    expect(mock.last("maintenance/clear")!.confirm).toBe("DELETE");
  });

  it("refuses non administrators without calling the API", async () => {
    const mock = mockHass([], "en", false);
    const panel = await mount(mock);
    expect(text(panel)).toContain("administrators only");
    expect(mock.calls).toHaveLength(0);
  });

  it("is translated into Czech", async () => {
    const shown = text(await mount(mockHass([record()], "cs")));
    expect(shown).toContain("Cílová teplota");
    expect(shown).toContain("Potvrzeno");
  });
});
