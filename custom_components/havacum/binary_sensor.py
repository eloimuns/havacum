"""Binary sensor entities (mop installed, fault)."""
from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from typing import Any

from .const import DOMAIN, DP_FAULT, DP_MOP_STATE, decode_fault_bitmap
from .coordinator import HavacumCoordinator
from .entity import HavacumEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: HavacumCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            HavacumMopInstalledSensor(coordinator),
            HavacumFaultSensor(coordinator),
        ]
    )


class HavacumMopInstalledSensor(HavacumEntity, BinarySensorEntity):
    _attr_translation_key = "mop_installed"
    _attr_icon = "mdi:water-check"

    def __init__(self, coordinator: HavacumCoordinator) -> None:
        super().__init__(coordinator, "mop_installed")

    @property
    def is_on(self) -> bool | None:
        val = self.dps.get(DP_MOP_STATE)
        return str(val).lower() == "installed" if val is not None else None


class HavacumFaultSensor(HavacumEntity, BinarySensorEntity):
    _attr_translation_key = "fault"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, coordinator: HavacumCoordinator) -> None:
        super().__init__(coordinator, "fault")

    @property
    def is_on(self) -> bool | None:
        val = self.dps.get(DP_FAULT)
        return bool(val) if val is not None else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        raw = self.dps.get(DP_FAULT)
        if not isinstance(raw, int):
            return {}
        return {
            "fault_code": raw,
            "active_faults": decode_fault_bitmap(raw),
            "last_fault": self.coordinator.last_fault,
            "last_fault_time": self.coordinator.last_fault_time,
        }
