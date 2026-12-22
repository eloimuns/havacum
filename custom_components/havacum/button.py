"""Per-room clean Button entities so each HA Area can have a direct clean button."""
from __future__ import annotations

import re

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import HavacumCoordinator
from .entity import HavacumEntity


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_") or "room"


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: HavacumCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[ButtonEntity] = []
    for map_name, cfg in coordinator.maps_config.items():
        rooms = cfg.get("rooms", {})
        if not isinstance(rooms, dict):
            continue
        for room_name, room_id in rooms.items():
            entities.append(
                HavacumCleanRoomButton(
                    coordinator=coordinator,
                    map_name=str(map_name),
                    room_name=str(room_name),
                    room_id=int(room_id),
                )
            )
    if entities:
        async_add_entities(entities)


class HavacumCleanRoomButton(HavacumEntity, ButtonEntity):
    """One-tap button to clean a specific room (assignable to its HA Area)."""

    _attr_icon = "mdi:robot-vacuum"

    def __init__(
        self,
        coordinator: HavacumCoordinator,
        map_name: str,
        room_name: str,
        room_id: int,
    ) -> None:
        super().__init__(coordinator, f"clean_{_slug(map_name)}_{room_id}")
        self._map_name = map_name
        self._room_name = room_name
        self._room_id = room_id
        self._attr_name = f"Limpiar {room_name}"

    async def async_press(self) -> None:
        if self._map_name != self.coordinator.active_map_name:
            cfg = self.coordinator.maps_config.get(self._map_name, {})
            if cfg.get("raw_hex") or cfg.get("url") or cfg.get("map_id") is not None:
                await self.coordinator.async_switch_map(map_name=self._map_name)
        await self.coordinator.async_clean_rooms(rooms=[self._room_id], map_name=self._map_name)
