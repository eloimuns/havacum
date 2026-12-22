"""Base entity for HA Vacuum."""
from __future__ import annotations

from typing import Any

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import HavacumCoordinator


class HavacumEntity(CoordinatorEntity[HavacumCoordinator]):
    """Common base class for all HA Vacuum entities."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: HavacumCoordinator, unique_suffix: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{coordinator.device_id}_{unique_suffix}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.device_id)},
            name=coordinator.device_name,
            manufacturer="Cecotec / Tuya Local",
            model="Conga 9590 Spin Revolution (Tuya Laser)",
        )

    @property
    def dps(self) -> dict[str, Any]:
        return self.coordinator.data or {}
