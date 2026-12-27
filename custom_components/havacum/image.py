"""Local Map Image entity for HA Vacuum (renders .bin maps, PNG/JPG floorplans, and live zones).

Uses Home Assistant's native ImageEntity (Platform.IMAGE) rather than Camera so the floor map
does NOT appear under the Security section of the Home dashboard.
"""
from __future__ import annotations

import json
from pathlib import Path

from homeassistant.components.image import ImageEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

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
    async_add_entities([HavacumMapImage(hass, coordinator)])


class HavacumMapImage(HavacumEntity, ImageEntity):
    """Displays the active floor map 100% locally without cloud access."""

    _attr_translation_key = "map_image"
    _attr_icon = "mdi:floor-plan"
    _attr_content_type = "image/png"

    def __init__(self, hass: HomeAssistant, coordinator: HavacumCoordinator) -> None:
        HavacumEntity.__init__(self, coordinator, "map_image")
        ImageEntity.__init__(self, hass)
        self._last_signature: str = self._compute_signature()
        self._attr_image_last_updated = dt_util.utcnow()

    def _compute_signature(self) -> str:
        return json.dumps(
            {
                "active_map": self.coordinator.active_map_name,
                "zones": self.coordinator.active_restricted_zones,
                "walls": self.coordinator.active_virtual_walls,
            },
            sort_keys=True,
        )

    @callback
    def _handle_coordinator_update(self) -> None:
        sig = self._compute_signature()
        if sig != self._last_signature:
            self._last_signature = sig
            self._attr_image_last_updated = dt_util.utcnow()
        super()._handle_coordinator_update()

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

        for ext in (".bin", ".png", ".jpg", ".jpeg"):
            matches = sorted(maps_dir.glob(f"*{ext}"))
            if matches:
                return matches[0]
        return None

    async def async_image(self) -> bytes | None:
        return await self.hass.async_add_executor_job(self._render_image_sync)

    def _render_image_sync(self) -> bytes:
        map_path = self._resolve_map_file()
        zones = self.coordinator.active_restricted_zones
        walls = self.coordinator.active_virtual_walls

        if map_path is not None:
            suffix = map_path.suffix.lower()
            raw = map_path.read_bytes()
            if suffix in (".png", ".jpg", ".jpeg"):
                self._attr_content_type = "image/jpeg" if suffix in (".jpg", ".jpeg") else "image/png"
                return raw
            if suffix == ".bin":
                parsed = parse_tuya_map_bin(raw)
                if parsed is not None:
                    self._attr_content_type = "image/png"
                    return render_tuya_map_png(parsed, restricted_zones=zones, virtual_walls=walls)

        self._attr_content_type = "image/png"
        return render_placeholder_png(restricted_zones=zones, virtual_walls=walls)
