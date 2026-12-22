"""Local HTTP server view for serving saved robot map binaries without internet.

If the robot's multi-map switch command (0x2e) expects an HTTP URL to download a saved
map binary, this view serves files from `<ha_config>/havacum_maps/<filename>` directly
over the local network at `/api/havacum/maps/<filename>`.
"""
from __future__ import annotations

from pathlib import Path

from aiohttp import web
from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant

from .const import DOMAIN, MAP_URL_PREFIX

MAPS_DIR_NAME = f"{DOMAIN}_maps"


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


def async_register_map_view(hass: HomeAssistant) -> Path:
    """Ensure map directory exists and register the local HTTP view once."""
    maps_dir = Path(hass.config.path(MAPS_DIR_NAME))
    maps_dir.mkdir(parents=True, exist_ok=True)
    key = f"{DOMAIN}_map_view_registered"
    if not hass.data.get(key):
        hass.http.register_view(HavacumLocalMapView(maps_dir))
        hass.data[key] = True
    return maps_dir
