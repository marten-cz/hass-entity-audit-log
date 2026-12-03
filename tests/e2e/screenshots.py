"""Screenshot the real panel and check it in a browser.

python tests/e2e/run_e2e.py --keep --state state.json
python tests/e2e/screenshots.py state.json      # needs playwright + chromium
"""

import json
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

OUT = Path(__file__).resolve().parent.parent.parent / "docs" / "images"


def main() -> None:
    state = json.loads(Path(sys.argv[1]).read_text())
    base, tokens = state["base"], state["tokens"]
    stored = {
        **tokens,
        "hassUrl": base,
        "clientId": base + "/",
        "expires": int((time.time() + tokens["expires_in"]) * 1000),
    }
    problems: list[str] = []
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()

        def open_page(
            width: int, height: int, scheme: str, mobile: bool = False, tab: str = "activity"
        ):
            context = browser.new_context(
                viewport={"width": width, "height": height},
                color_scheme=scheme,
                is_mobile=mobile,
                has_touch=mobile,
                locale="en-GB",
            )
            context.add_init_script(
                f"localStorage.setItem('hassTokens', {json.dumps(json.dumps(stored))});"
                "if (!sessionStorage.getItem('seeded')) {"
                f"localStorage.setItem('entity_audit_log.prefs', JSON.stringify({{tab: '{tab}'}}));"
                "sessionStorage.setItem('seeded', '1'); }"
            )
            page = context.new_page()
            page.on("pageerror", lambda e: problems.append(f"page error: {e}"))
            page.on(
                "console",
                lambda m: (
                    m.type == "error"
                    and "entity-audit" in m.text.lower()
                    and problems.append(m.text)
                ),
            )
            page.goto(base + "/entity-audit-log")
            page.locator("entity-audit-log-panel .summary").wait_for(timeout=60000)
            page.wait_for_timeout(2500)
            return page

        def overflow(page) -> int:
            return page.evaluate(
                """() => {
                  const find = (root) => { for (const el of root.querySelectorAll('*')) {
                    if (el.localName === 'entity-audit-log-panel') return el;
                    if (el.shadowRoot) { const r = find(el.shadowRoot); if (r) return r; } } };
                  const s = find(document).shadowRoot.querySelector('.scroll');
                  return s.scrollWidth - s.clientWidth; }"""
            )

        page = open_page(1360, 860, "light")
        page.screenshot(path=OUT / "activity-light.png")
        problems.extend([] if overflow(page) <= 0 else ["desktop activity overflows"])
        page.locator("eal-record-table tr.record", has_text="Living Room Thermostat").first.click()
        page.locator("eal-detail-drawer aside").wait_for()
        page.wait_for_timeout(500)
        page.screenshot(path=OUT / "detail-drawer.png")
        page.keyboard.press("Escape")
        for tab in ("overview", "entities", "users", "settings"):
            page.locator(f"entity-audit-log-panel [data-tab={tab}]").click()
            page.wait_for_timeout(1500)
            page.screenshot(path=OUT / f"{tab}.png")
        page.context.close()

        page = open_page(1360, 860, "dark")
        page.screenshot(path=OUT / "activity-dark.png")
        page.context.close()

        page = open_page(390, 844, "light", mobile=True)
        page.screenshot(path=OUT / "mobile-activity.png")
        for tab in ("overview", "activity", "entities", "users", "settings"):
            page.locator(f"entity-audit-log-panel [data-tab={tab}]").click()
            page.wait_for_timeout(1200)
            if (extra := overflow(page)) > 0:
                problems.append(f"mobile {tab} scrolls horizontally by {extra}px")
        page.locator("entity-audit-log-panel [data-tab=activity]").click()
        page.wait_for_timeout(800)
        page.locator("eal-record-list button.item", has_text="Living Room").first.click()
        page.wait_for_timeout(600)
        page.screenshot(path=OUT / "mobile-detail.png")
        page.context.close()
        # Behaviour that depends on the real Home Assistant frontend.
        page = open_page(1360, 860, "light")
        with page.expect_download(timeout=20000) as download:
            page.locator("eal-activity-view select.export").select_option("csv:filtered")
        content = Path(download.value.path()).read_text(encoding="utf-8-sig")
        if not content.startswith("record_id,") or "Living Room" not in content:
            problems.append("export button did not download the CSV")
        if "/entity-audit-log" not in page.url:
            problems.append(f"export navigated away to {page.url}")
        rows = page.locator("eal-record-table tr.record")
        before = rows.count()
        request = urllib.request.Request(
            base + "/api/services/light/turn_off",
            data=b'{"entity_id": "light.kitchen"}',
            headers={
                "Authorization": f"Bearer {tokens['access_token']}",
                "Content-Type": "application/json",
            },
        )
        urllib.request.urlopen(request).read()
        page.wait_for_timeout(5000)
        if rows.count() != before + 1:
            problems.append(f"live update missing: {before} -> {rows.count()} rows")
        rows.filter(has_text="Living Room Thermostat").first.click()
        page.locator("eal-detail-drawer button", has_text="Open entity").click()
        try:
            page.locator("ha-more-info-dialog").first.wait_for(state="attached", timeout=15000)
        except Exception:
            problems.append("Open entity did not open the more-info dialog")
        page.context.close()
        browser.close()
    print("\n".join(problems) or "no browser problems")
    sys.exit(bool(problems))


if __name__ == "__main__":
    main()
