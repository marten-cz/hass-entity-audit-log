import { describe, expect, it } from "vitest";
import { AuditLogPanel } from "../src/components/panel";
import { cleanFilters } from "../src/services/api";
import { describeChange, formatValue } from "../src/services/format";
import { LANGUAGES, localizer } from "../src/services/i18n";
import { mockHass, record } from "./helpers";

const t = localizer("en");
const hass = mockHass().hass;
const show = (property: string, value: unknown, unit: string | null = null, domain = "light") =>
  formatValue(t, hass, { property, unit }, value, domain);

describe("formatting", () => {
  it("converts internal values", () => {
    expect(show("brightness", 204)).toBe("80%");
    expect(show("brightness", 1)).toBe("1%");
    expect(show("volume_level", 0.45, null, "media_player")).toBe("45%");
    expect(show("temperature", 21.5, "°C", "climate")).toBe("21.5°C");
    expect(show("state", 1200, "W", "number")).toBe("1,200 W");
    expect(show("state", "armed_away", null, "alarm_control_panel")).toBe("Armed away");
    expect(show("state", "my_option", null, "select")).toBe("my_option");
    expect(show("oscillating", true)).toBe("On");
    expect(show("state", "**REDACTED**")).toBe("Hidden");
    expect(show("state", null)).toBe("—");
  });

  it("distinguishes requested from observed", () => {
    const base = record().changes[0];
    const differs = describeChange(t, hass, record(), { ...base, observed: 22.5 });
    expect(differs.note).toBe("differs");
    expect(differs.summary).toContain("requested 23°C");
  });

  it("drops empty filters and custom bounds", () => {
    expect(cleanFilters({ range: "today", start_local: "2026-01-01", user_ids: [], search: "" })).toEqual({ range: "today" });
  });
});

describe("translations", () => {
  const keys = (tree: object, prefix = ""): string[] => Object.entries(tree).flatMap(([k, v]) =>
    typeof v === "string" ? [prefix + k] : keys(v as object, `${prefix}${k}.`));

  it("every language has the same keys", () => {
    for (const [code, tree] of Object.entries(LANGUAGES)) {
      expect(keys(tree).sort(), code).toEqual(keys(LANGUAGES.en).sort());
    }
  });

  it("falls back to English and the key", () => {
    expect(localizer("de")("tab.users")).toBe("Users");
    expect(t("nope.nothing")).toBe("nope.nothing");
  });
});

describe("theming", () => {
  it("takes surfaces and text from Home Assistant theme variables", () => {
    const css = String((AuditLogPanel.styles as unknown[]).join("\n"));
    expect(css).toContain("var(--primary-background-color)");
    expect(css).toContain("var(--primary-text-color)");
    // Literal colours are allowed only as var() fallbacks or translucent shadows and scrims.
    const stripped = css.replace(/var\([^()]*(\([^()]*\))?[^()]*\)/g, "").replace(/rgba\([^)]*\)/g, "");
    expect(stripped).not.toMatch(/#[0-9a-f]{3,6}\b/i);
  });
});
