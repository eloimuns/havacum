"""Local Map Camera entity for HA Vacuum (renders .bin maps, PNG/JPG floorplans, or live zones)."""
from __future__ import annotations

from pathlib import Path

from homeassistant.components.camera import Camera
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import HavacumCoordinator
from .entity import HavacumEntity
from .map_server import MAPS_DIR_NAME
from .protocol.map_parser import (
    parse_tuya_map_bin,
    render_placeholder_png,
    render_tuya_map_png,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: HavacumCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([HavacumMapCamera(coordinator)])


class HavacumMapCamera(HavacumEntity, Camera):
    """Displays the active floor map 100% locally without cloud access."""

    _attr_translation_key = "map_camera"
    _attr_icon = "mdi:map"
    content_type = "image/png"

    def __init__(self, coordinator: HavacumCoordinator) -> None:
        HavacumEntity.__init__(self, coordinator, "map_camera")
        Camera.__init__(self)

    def _resolve_map_file(self) -> Path | None:
        maps_dir = Path(self.hass.config.path(MAPS_DIR_NAME))
        if not maps_dir.is_dir():
            return None

        maps = self.coordinator.maps_config
        active = self.coordinator.active_map_name or next(iter(maps.keys()), None)
        if active and active in maps:
            fname = str(maps[active].get("map_file", "")).strip()
            if fname:
                candidate = (maps_dir / Path(fname).name).resolve()
                if candidate.is_relative_to(maps_dir.resolve()) and candidate.is_file():
                    return candidate

        # Fallback: pick first .bin / .png / .jpg in /config/havacum_maps/
        for ext in (".bin", ".png", ".jpg", ".jpeg"):
            matches = sorted(maps_dir.glob(f"*{ext}"))
            if matches:
                return matches[0]
        return None

    async def async_camera_image(
        self, width: int | None = None, height: int | None = None
    ) -> bytes | None:
        return await self.hass.async_add_executor_job(self._render_image_sync)

    def _render_image_sync(self) -> bytes:
        map_path = self._resolve_map_file()
        zones = self.coordinator.active_restricted_zones
        walls = self.coordinator.active_virtual_walls

        if map_path is not None:
            suffix = map_path.suffix.lower()
            raw = map_path.read_bytes()
            if suffix in (".png", ".jpg", ".jpeg"):
                self.content_type = "image/jpeg" if suffix in (".jpg", ".jpeg") else "image/png"
                return raw
            if suffix == ".bin":
                parsed = parse_tuya_map_bin(raw)
                if parsed is not None:
                    self.content_type = "image/png"
                    return render_tuya_map_png(parsed, restricted_zones=zones, virtual_walls=walls)

        self.content_type = "image/png"
        return render_placeholder_png(restricted_zones=zones, virtual_walls=walls)
