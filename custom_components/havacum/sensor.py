"""Sensor entities for battery, cleaning stats, status, and consumables."""
from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, UnitOfArea, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    DOMAIN,
    DP_BATTERY,
    DP_CLEAN_AREA,
    DP_CLEAN_AREA_TOTAL,
    DP_CLEAN_COUNT_TOTAL,
    DP_CLEAN_TIME,
    DP_CLEAN_TIME_TOTAL,
    DP_EDGE_BRUSH_LIFE,
    DP_FAULT,
    DP_FILTER_LIFE,
    DP_MOP_LIFE,
    DP_ROLL_BRUSH_LIFE,
    DP_STATUS,
    FAULT_LABELS,
    decode_fault_bitmap,
)
from .coordinator import HavacumCoordinator
from .entity import HavacumEntity


@dataclass(frozen=True)
class DpSensorSpec:
    key: str
    dp_id: str
    unit: str | None = None
    device_class: SensorDeviceClass | None = None
    state_class: SensorStateClass | None = None
    icon: str | None = None
    options: list[str] | None = None


STATUS_OPTIONS = [
    "standby",
    "smart",
    "zone_clean",
    "paused",
    "goto_pos",
    "pos_arrived",
    "pos_unarrive",
    "goto_charge",
    "charging",
    "charge_done",
    "sleep",
    "select_room",
    "part_clean",
    "game",
    "mapping",
    "collecting_dust",
    "manual",
    "cleaning_to_continue",
    "charging_to_continue",
]

SENSOR_SPECS = [
    DpSensorSpec("battery", DP_BATTERY, PERCENTAGE, SensorDeviceClass.BATTERY, SensorStateClass.MEASUREMENT),
    DpSensorSpec("status", DP_STATUS, None, SensorDeviceClass.ENUM, None, "mdi:robot-vacuum", STATUS_OPTIONS),
    DpSensorSpec("clean_time", DP_CLEAN_TIME, UnitOfTime.MINUTES, SensorDeviceClass.DURATION, SensorStateClass.MEASUREMENT, "mdi:timer-outline"),
    DpSensorSpec("clean_area", DP_CLEAN_AREA, UnitOfArea.SQUARE_METERS, None, SensorStateClass.MEASUREMENT, "mdi:texture-box"),
    DpSensorSpec("clean_area_total", DP_CLEAN_AREA_TOTAL, UnitOfArea.SQUARE_METERS, None, SensorStateClass.TOTAL_INCREASING, "mdi:chart-areaspline"),
    DpSensorSpec("clean_time_total", DP_CLEAN_TIME_TOTAL, UnitOfTime.MINUTES, SensorDeviceClass.DURATION, SensorStateClass.TOTAL_INCREASING, "mdi:history"),
    DpSensorSpec("clean_count_total", DP_CLEAN_COUNT_TOTAL, None, None, SensorStateClass.TOTAL_INCREASING, "mdi:counter"),
    DpSensorSpec("side_brush_life", DP_EDGE_BRUSH_LIFE, UnitOfTime.MINUTES, SensorDeviceClass.DURATION, icon="mdi:broom"),
    DpSensorSpec("main_brush_life", DP_ROLL_BRUSH_LIFE, UnitOfTime.MINUTES, SensorDeviceClass.DURATION, icon="mdi:brush"),
    DpSensorSpec("filter_life", DP_FILTER_LIFE, UnitOfTime.MINUTES, SensorDeviceClass.DURATION, icon="mdi:air-filter"),
    DpSensorSpec("mop_life", DP_MOP_LIFE, UnitOfTime.MINUTES, SensorDeviceClass.DURATION, icon="mdi:water-outline"),
]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: HavacumCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[SensorEntity] = [HavacumDpSensor(coordinator, spec) for spec in SENSOR_SPECS]
    entities.extend(
        [
            HavacumDiscoveredRoomsSensor(coordinator),
            HavacumRestrictedZonesSensor(coordinator),
            HavacumFaultDetailSensor(coordinator),
            HavacumCurrentRoomSensor(coordinator),
        ]
    )
    async_add_entities(entities)


class HavacumDiscoveredRoomsSensor(HavacumEntity, SensorEntity):
    """Auto-discovered room IDs learned passively from robot DP 15 (0x59) reports."""

    _attr_translation_key = "discovered_rooms"
    _attr_icon = "mdi:floor-plan"

    def __init__(self, coordinator: HavacumCoordinator) -> None:
        super().__init__(coordinator, "discovered_rooms")

    @property
    def native_value(self) -> int:
        return len(self.coordinator.discovered_room_ids)

    @property
    def extra_state_attributes(self) -> dict[str, object]:
        return {
            "room_ids": self.coordinator.discovered_room_ids,
            "room_names": self.coordinator.discovered_room_names,
            "last_room_clean": self.coordinator.last_room_clean,
        }


class HavacumRestrictedZonesSensor(HavacumEntity, SensorEntity):
    """Active restricted zones (no-go / no-mop) read automatically from robot DP 15 (0x39)."""

    _attr_translation_key = "restricted_zones"
    _attr_icon = "mdi:cancel"

    def __init__(self, coordinator: HavacumCoordinator) -> None:
        super().__init__(coordinator, "restricted_zones")

    @property
    def native_value(self) -> int:
        return len(self.coordinator.active_restricted_zones)

    @property
    def extra_state_attributes(self) -> dict[str, object]:
        return {
            "zones": self.coordinator.active_restricted_zones,
            "virtual_walls": self.coordinator.active_virtual_walls,
        }


class HavacumFaultDetailSensor(HavacumEntity, SensorEntity):
    """Translated robot fault sensor recording every fault in HA History, Logbook, and persisted log."""

    _attr_translation_key = "fault_detail"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["none", *FAULT_LABELS, "unknown"]

    def __init__(self, coordinator: HavacumCoordinator) -> None:
        super().__init__(coordinator, "fault_detail")

    @property
    def icon(self) -> str:
        raw = self.dps.get(DP_FAULT)
        return "mdi:alert-circle" if isinstance(raw, int) and raw > 0 else "mdi:check-circle-outline"

    @property
    def native_value(self) -> str:
        raw = self.dps.get(DP_FAULT)
        if not isinstance(raw, int) or raw <= 0:
            return "none"
        active = decode_fault_bitmap(raw)
        if not active:
            return "none"
        return active[0] if active[0] in FAULT_LABELS else "unknown"

    @property
    def extra_state_attributes(self) -> dict[str, object]:
        raw = self.dps.get(DP_FAULT)
        code = raw if isinstance(raw, int) else 0
        return {
            "fault_code": code,
            "active_faults": decode_fault_bitmap(code),
            "last_fault": self.coordinator.last_fault,
            "last_fault_code": self.coordinator.last_fault_code,
            "last_fault_time": self.coordinator.last_fault_time,
            "fault_history": self.coordinator.fault_history,
        }


class HavacumCurrentRoomSensor(HavacumEntity, SensorEntity):
    """Displays the room(s) currently being cleaned (resolved from robot 0x59 / active clean)."""

    _attr_translation_key = "current_room"
    _attr_icon = "mdi:broom"

    def __init__(self, coordinator: HavacumCoordinator) -> None:
        super().__init__(coordinator, "current_room")

    @property
    def native_value(self) -> str:
        status = str(self.dps.get(DP_STATUS, "")).lower()
        rids, names = self.coordinator.get_current_cleaning_rooms()
        if names:
            return ", ".join(names)
        if status == "smart":
            return self.coordinator.active_map_name or "Full floor"
        if status in ("zone_clean", "part_clean"):
            return status
        return "—"

    @property
    def extra_state_attributes(self) -> dict[str, object]:
        rids, names = self.coordinator.get_current_cleaning_rooms()
        return {
            "room_ids": rids,
            "room_names": names,
            "robot_status": self.dps.get(DP_STATUS),
            "active_map": self.coordinator.active_map_name,
        }


class HavacumDpSensor(HavacumEntity, SensorEntity):
    """Sensor bound to a Tuya DP."""

    def __init__(self, coordinator: HavacumCoordinator, spec: DpSensorSpec) -> None:
        super().__init__(coordinator, spec.key)
        self._spec = spec
        self._attr_translation_key = spec.key
        self._attr_native_unit_of_measurement = spec.unit
        self._attr_device_class = spec.device_class
        self._attr_state_class = spec.state_class
        if spec.options is not None:
            self._attr_options = spec.options
        if spec.icon:
            self._attr_icon = spec.icon

    @property
    def native_value(self) -> str | int | float | None:
        return self.dps.get(self._spec.dp_id)
