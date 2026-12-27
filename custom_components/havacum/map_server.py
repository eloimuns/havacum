"""Local HTTP server views for serving saved robot map binaries and the interactive Lovelace card.

1. `/api/havacum/maps/<filename>` — serves `<ha_config>/havacum_maps/<filename>` to the robot
   over local LAN HTTP (no auth required so the Conga 9590 can fetch `*_slam.bin` offline).
2. `/havacum/havacum-map-card.js` — serves the built-in interactive map editor & multi-room
   selector Lovelace custom card and auto-registers it with Home Assistant's frontend.
"""
from __future__ import annotations

import logging
from pathlib import Path

from aiohttp import web
from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant

from .const import DOMAIN, MAP_URL_PREFIX

_LOGGER = logging.getLogger(__name__)

MAPS_DIR_NAME = f"{DOMAIN}_maps"
CARD_URL_PATH = f"/{DOMAIN}/havacum-map-card.js"
CARD_VERSION = "0.3.2"


class HavacumLocalMapView(HomeAssistantView):
    """Serve locally cached map binaries to the robot over LAN (no auth required for robot HTTP client)."""

    url = f"{MAP_URL_PREFIX}/{{filename}}"
    name = f"api:{DOMAIN}:maps"
    requires_auth = False

    def __init__(self, maps_dir: Path) -> None:
        self._maps_dir = maps_dir

    async def get(self, request: web.Request, filename: str) -> web.StreamResponse:
        # Strict filename sanitization (no path traversal)
        safe_name = Path(filename).name
        if safe_name != filename or not safe_name.endswith(".bin"):
            return web.Response(status=400, text="Invalid map filename")

        target = (self._maps_dir / safe_name).resolve()
        if not target.is_relative_to(self._maps_dir.resolve()) or not target.is_file():
            return web.Response(status=404, text="Map file not found")

        return web.FileResponse(target)


class HavacumCardJSView(HomeAssistantView):
    """Serve the built-in interactive Lovelace custom card JS."""

    url = CARD_URL_PATH
    name = f"{DOMAIN}:map_card_js"
    requires_auth = False

    def __init__(self, js_path: Path) -> None:
        self._js_path = js_path

    async def get(self, request: web.Request) -> web.StreamResponse:
        if not self._js_path.is_file():
            return web.Response(status=404, text="Card JS not found")
        return web.FileResponse(
            self._js_path,
            headers={
                "Content-Type": "application/javascript; charset=utf-8",
                "Cache-Control": "no-cache",
            },
        )


def async_register_map_view(hass: HomeAssistant) -> Path:
    """Ensure map directory exists and register the local HTTP view + interactive card JS once."""
    maps_dir = Path(hass.config.path(MAPS_DIR_NAME))
    maps_dir.mkdir(parents=True, exist_ok=True)
    key = f"{DOMAIN}_map_view_registered"
    if not hass.data.get(key):
        hass.http.register_view(HavacumLocalMapView(maps_dir))
        js_path = Path(__file__).resolve().parent / "frontend" / "havacum-map-card.js"
        hass.http.register_view(HavacumCardJSView(js_path))
        try:
            from homeassistant.components.frontend import add_extra_js_url

            add_extra_js_url(hass, f"{CARD_URL_PATH}?v={CARD_VERSION}")
        except Exception as err:  # pragma: no cover - optional in unit test stubs
            _LOGGER.debug("Could not auto-register extra JS URL: %s", err)
        hass.data[key] = True
    return maps_dir
