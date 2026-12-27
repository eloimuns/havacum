"""Vacuum entity for HA Vacuum (Conga 9590 / Tuya Local Laser).

Implements Home Assistant's official Vacuum API including native Area Cleaning
(VacuumEntityFeature.CLEAN_AREA, Segment, async_get_segments, async_clean_segments).
"""
from __future__ import annotations

from typing import Any

from homeassistant.components.vacuum import (
    StateVacuumEntity,
    VacuumActivity,
    VacuumEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

try:
    from homeassistant.components.vacuum import Segment
except ImportError:  # Older Home Assistant versions without native CLEAN_AREA
    Segment = None  # type: ignore[assignment,misc]

from .const import (
    DOMAIN,
    DP_BATTERY,
    DP_CISTERN,
    DP_CLEAN_AREA,
    DP_CLEAN_TIME,
    DP_MAP_STATUS,
    DP_MODE,
    DP_MOP_STATE,
    DP_STATUS,
    DP_SUCTION,
    DP_WORK_MODE,
    STATUS_TO_ACTIVITY,
    SUCTION_MODES,
)
from .coordinator import HavacumCoordinator
from .entity import HavacumEntity

ACTIVITY_MAP: dict[str, VacuumActivity] = {
    "cleaning": VacuumActivity.CLEANING,
    "docked": VacuumActivity.DOCKED,
    "paused": VacuumActivity.PAUSED,
    "returning": VacuumActivity.RETURNING,
    "idle": VacuumActivity.IDLE,
    "error": VacuumActivity.ERROR,
}

SEGMENT_SEP = "::"


def make_segment_id(map_name: str, room_id: int) -> str:
    """Create a unique segment ID across multiple floors/maps."""
    return f"{map_name}{SEGMENT_SEP}{room_id}"


def parse_segment_id(segment_id: str) -> tuple[str | None, int]:
    """Parse a segment ID back into (map_name | None, room_id)."""
    if SEGMENT_SEP in segment_id:
        map_name, raw_id = segment_id.rsplit(SEGMENT_SEP, 1)
        return map_name, int(raw_id)
    return None, int(segment_id)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: HavacumCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([HavacumVacuumEntity(coordinator)])


class HavacumVacuumEntity(HavacumEntity, StateVacuumEntity):
    """Main vacuum entity implementing official HA Vacuum + native Area Cleaning API."""

    _attr_name = None
    _attr_translation_key = "vacuum"
    _attr_fan_speed_list = SUCTION_MODES

    def __init__(self, coordinator: HavacumCoordinator) -> None:
        super().__init__(coordinator, "vacuum")
        features = (
            VacuumEntityFeature.START
            | VacuumEntityFeature.PAUSE
            | VacuumEntityFeature.STOP
            | VacuumEntityFeature.RETURN_HOME
            | VacuumEntityFeature.LOCATE
            | VacuumEntityFeature.FAN_SPEED
            | VacuumEntityFeature.STATE
            | VacuumEntityFeature.SEND_COMMAND
        )
        if hasattr(VacuumEntityFeature, "CLEAN_AREA") and Segment is not None:
            features |= VacuumEntityFeature.CLEAN_AREA
        self._attr_supported_features = features

    @property
    def activity(self) -> VacuumActivity | None:
        raw_status = str(self.dps.get(DP_STATUS, "")).lower()
        normalized = STATUS_TO_ACTIVITY.get(raw_status)
        if normalized is None:
            return VacuumActivity.IDLE if raw_status else None
        return ACTIVITY_MAP.get(normalized, VacuumActivity.IDLE)

    @property
    def fan_speed(self) -> str | None:
        val = self.dps.get(DP_SUCTION)
        return str(val) if val is not None else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {
            "raw_status": self.dps.get(DP_STATUS),
            "mode": self.dps.get(DP_MODE),
            "work_mode": self.dps.get(DP_WORK_MODE),
            "water_level": self.dps.get(DP_CISTERN),
            "battery": self.dps.get(DP_BATTERY),
            "clean_area_m2": self.dps.get(DP_CLEAN_AREA),
            "clean_time_min": self.dps.get(DP_CLEAN_TIME),
            "mop_state": self.dps.get(DP_MOP_STATE),
            "map_status": self.dps.get(DP_MAP_STATUS),
            "active_map": self.coordinator.active_map_name,
            "configured_maps": list(self.coordinator.maps_config.keys()),
            "configured_rooms": self.coordinator.get_active_rooms_map(),
            "discovered_room_ids": self.coordinator.discovered_room_ids,
            "restricted_zones": self.coordinator.active_restricted_zones,
            "virtual_walls": self.coordinator.active_virtual_walls,
        }

    # --- Official Home Assistant Area Cleaning API (vacuum.clean_area) ---

    async def async_get_segments(self) -> list[Any]:
        """Return configured + auto-discovered rooms grouped by floor/map for HA's Area mapping UI."""
        if Segment is None:
            return []
        segments: list[Any] = []
        known_ids: set[int] = set()
        for map_name, cfg in self.coordinator.maps_config.items():
            rooms = cfg.get("rooms", {})
            if not isinstance(rooms, dict):
                continue
            for room_name, room_id in rooms.items():
                rid = int(room_id)
                known_ids.add(rid)
                segments.append(
                    Segment(
                        id=make_segment_id(str(map_name), rid),
                        name=str(room_name),
                        group=str(map_name),
                    )
                )
        # Also expose auto-discovered room IDs (zero-JSON setup!)
        for rid in self.coordinator.discovered_room_ids:
            if rid not in known_ids:
                segments.append(
                    Segment(
                        id=str(rid),
                        name=self.coordinator.discovered_room_names.get(rid, f"Habitación {rid}"),
                        group="Auto-detectadas",
                    )
                )
        return segments

    async def async_clean_segments(self, segment_ids: list[str], **kwargs: Any) -> None:
        """Clean rooms resolved from Home Assistant Areas via official vacuum.clean_area."""
        if not segment_ids:
            return

        target_maps: set[str] = set()
        room_ids: list[int] = []
        for seg_id in segment_ids:
            map_name, rid = parse_segment_id(seg_id)
            if map_name:
                target_maps.add(map_name)
            room_ids.append(rid)

        if len(target_maps) > 1:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="multiple_floors_selected",
                translation_placeholders={"floors": ", ".join(sorted(target_maps))},
            )

        selected_map = next(iter(target_maps), None)
        active_map = self.coordinator.active_map_name
        if selected_map and active_map and selected_map != active_map:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="wrong_active_floor",
                translation_placeholders={
                    "selected_floor": selected_map,
                    "active_floor": active_map,
                },
            )

        await self.coordinator.async_clean_rooms(rooms=room_ids, map_name=selected_map)

    # --- Standard Vacuum actions ---

    async def async_start(self) -> None:
        await self.coordinator.async_start()

    async def async_pause(self) -> None:
        await self.coordinator.async_pause()

    async def async_stop(self, **kwargs: Any) -> None:
        await self.coordinator.async_stop()

    async def async_return_to_base(self, **kwargs: Any) -> None:
        await self.coordinator.async_return_to_base()

    async def async_locate(self, **kwargs: Any) -> None:
        await self.coordinator.async_locate()

    async def async_set_fan_speed(self, fan_speed: str, **kwargs: Any) -> None:
        await self.coordinator.async_set_suction(fan_speed)

    async def async_send_command(
        self,
        command: str,
        params: dict[str, Any] | list[Any] | None = None,
        **kwargs: Any,
    ) -> None:
        """Allow vacuum.send_command compatibility for interactive map cards."""
        if command == "clean_rooms" and isinstance(params, dict):
            raw_passes = params.get("passes")
            await self.coordinator.async_clean_rooms(
                rooms=params.get("rooms", []),
                passes=int(raw_passes) if raw_passes is not None else None,
                work_mode=params.get("work_mode"),
                suction=params.get("suction"),
                water_level=params.get("water_level"),
                map_name=params.get("map_name"),
            )
        elif command == "switch_map" and isinstance(params, dict):
            await self.coordinator.async_switch_map(
                map_name=params.get("map_name"),
                map_id=params.get("map_id"),
                url=params.get("url", ""),
            )
        elif command == "raw_dp15" and isinstance(params, str):
            await self.coordinator.async_send_raw_command(params)
        else:
            raise ValueError(f"Unsupported vacuum command '{command}'")
