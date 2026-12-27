"""Select entities for work mode, cleaning way, water level, carpet mode, mop wash strength, and floor map."""
from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    CARPET_MODES,
    CLEANING_WAYS,
    DOMAIN,
    DP_CARPET_PREFER,
    DP_CISTERN,
    DP_CLEANING_WAY,
    DP_SELF_CLEAN_STRENGTH,
    DP_SUCTION,
    DP_WORK_MODE,
    SELF_CLEAN_STRENGTHS,
    SUCTION_MODES,
    WATER_LEVELS,
    WORK_MODES,
)
from .coordinator import HavacumCoordinator
from .entity import HavacumEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: HavacumCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[SelectEntity] = [
        HavacumDpSelect(coordinator, "work_mode", DP_WORK_MODE, WORK_MODES, "mdi:broom"),
        HavacumDpSelect(coordinator, "suction", DP_SUCTION, SUCTION_MODES, "mdi:fan"),
        HavacumDpSelect(coordinator, "cleaning_way", DP_CLEANING_WAY, CLEANING_WAYS, "mdi:map-marker-path"),
        HavacumDpSelect(coordinator, "water_level", DP_CISTERN, WATER_LEVELS, "mdi:water"),
        HavacumDpSelect(coordinator, "carpet_mode", DP_CARPET_PREFER, CARPET_MODES, "mdi:rug", EntityCategory.CONFIG),
        HavacumDpSelect(
            coordinator,
            "self_clean_strength",
            DP_SELF_CLEAN_STRENGTH,
            SELF_CLEAN_STRENGTHS,
            "mdi:water-sync",
            EntityCategory.CONFIG,
            False,
        ),
    ]
    if coordinator.maps_config:
        entities.append(HavacumActiveMapSelect(coordinator))
    async_add_entities(entities)


class HavacumDpSelect(HavacumEntity, SelectEntity):
    """Select entity bound to an enum Tuya DP."""

    def __init__(
        self,
        coordinator: HavacumCoordinator,
        translation_key: str,
        dp_id: str,
        options: list[str],
        icon: str,
        category: EntityCategory | None = None,
        enabled_default: bool = True,
    ) -> None:
        super().__init__(coordinator, translation_key)
        self._attr_translation_key = translation_key
        self._attr_options = options
        self._attr_icon = icon
        self._attr_entity_category = category
        self._attr_entity_registry_enabled_default = enabled_default
        self._dp_id = dp_id

    @property
    def current_option(self) -> str | None:
        val = self.dps.get(self._dp_id)
        if val is None:
            return None
        sval = str(val)
        return sval if sval in self._attr_options else None

    async def async_select_option(self, option: str) -> None:
        await self.coordinator.async_set_dp(self._dp_id, option)


class HavacumActiveMapSelect(HavacumEntity, SelectEntity):
    """Select entity to switch between configured floors/maps."""

    _attr_translation_key = "active_map"
    _attr_icon = "mdi:floor-plan"

    def __init__(self, coordinator: HavacumCoordinator) -> None:
        super().__init__(coordinator, "active_map")

    @property
    def options(self) -> list[str]:
        return list(self.coordinator.maps_config.keys())

    @property
    def current_option(self) -> str | None:
        opts = self.options
        if not opts:
            return None
        if self.coordinator.active_map_name in opts:
            return self.coordinator.active_map_name
        return opts[0]

    async def async_select_option(self, option: str) -> None:
        await self.coordinator.async_switch_map(map_name=option)
