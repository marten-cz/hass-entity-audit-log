"""Register the sidebar panel and serve the bundled frontend."""

from __future__ import annotations

from pathlib import Path

from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant, callback
from homeassistant.util.hass_dict import HassKey

from .const import (
    DOMAIN,
    FRONTEND_FILE,
    PANEL_ELEMENT,
    PANEL_ICON,
    PANEL_TITLE,
    PANEL_URL_PATH,
    STATIC_URL,
    VERSION,
)

_STATIC_REGISTERED: HassKey[bool] = HassKey(f"{DOMAIN}_static")
_BUNDLE = Path(__file__).parent / "frontend" / FRONTEND_FILE


async def async_register_panel(hass: HomeAssistant) -> None:
    """Add the admin-only sidebar entry."""
    if not hass.data.get(_STATIC_REGISTERED):
        await hass.http.async_register_static_paths(
            [StaticPathConfig(f"{STATIC_URL}/{FRONTEND_FILE}", str(_BUNDLE), True)]
        )
        hass.data[_STATIC_REGISTERED] = True
    # The modification time busts browser caches after every upgrade.
    stamp = await hass.async_add_executor_job(lambda: int(_BUNDLE.stat().st_mtime))
    if frontend.async_panel_exists(hass, PANEL_URL_PATH):
        return
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=PANEL_URL_PATH,
        webcomponent_name=PANEL_ELEMENT,
        sidebar_title=PANEL_TITLE,
        sidebar_icon=PANEL_ICON,
        module_url=f"{STATIC_URL}/{FRONTEND_FILE}?v={VERSION}-{stamp}",
        require_admin=True,
    )


@callback
def async_remove_panel(hass: HomeAssistant) -> None:
    """Remove the sidebar entry."""
    frontend.async_remove_panel(hass, PANEL_URL_PATH, warn_if_unknown=False)
