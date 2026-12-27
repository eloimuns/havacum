"""Switch entities for verified Conga 9590 boolean settings & optional dock station features."""
from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    DOMAIN,
    DP_AUTO_BOOST,
    DP_BREAK_CLEAN,
    DP_CHILD_LOCK,
    DP_DO_NOT_DISTURB,
    DP_DRYING,
    DP_DUST_COLLECTION_SW,
    DP_SELF_CLEAN,
    DP_SOUND_SWITCH,
    DP_Y_MOP,
)
from .coordinator import HavacumCoordinator
from .entity import HavacumEntity

# (key, dp_id, icon, entity_category, enabled_default)
# Optional base-station entities (auto-empty / mop-wash / mop-dry) default to disabled so users
# with a standard charging dock don't see unused switches; enable them in Device -> Entities if present.
SWITCH_SPECS: list[tuple[str, str, str, EntityCategory | None, bool]] = [
    ("y_mop", DP_Y_MOP, "mdi:waves", None, True),
    ("auto_boost", DP_AUTO_BOOST, "mdi:fan-plus", None, True),
    ("self_clean", DP_SELF_CLEAN, "mdi:water-sync", EntityCategory.CONFIG, False),
    ("drying", DP_DRYING, "mdi:hair-dryer", EntityCategory.CONFIG, False),
    ("dust_collection", DP_DUST_COLLECTION_SW, "mdi:delete-empty", EntityCategory.CONFIG, False),
    ("sound_switch", DP_SOUND_SWITCH, "mdi:volume-high", EntityCategory.CONFIG, True),
    ("do_not_disturb", DP_DO_NOT_DISTURB, "mdi:bell-off", EntityCategory.CONFIG, True),
    ("resume_cleaning", DP_BREAK_CLEAN, "mdi:play-circle-outline", EntityCategory.CONFIG, True),
    ("child_lock", DP_CHILD_LOCK, "mdi:lock", EntityCategory.CONFIG, True),
]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: HavacumCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[SwitchEntity] = [
        HavacumDpSwitch(coordinator, key, dp_id, icon, category, enabled_default)
        for key, dp_id, icon, category, enabled_default in SWITCH_SPECS
    ]
    entities.append(HavacumTwiceModeSwitch(coordinator))
    async_add_entities(entities)


class HavacumTwiceModeSwitch(HavacumEntity, SwitchEntity):
    """Toggle Modo Twice (x2 passes) used when starting room/area cleaning."""

    _attr_translation_key = "twice_mode"
    _attr_icon = "mdi:numeric-2-box-multiple-outline"

    def __init__(self, coordinator: HavacumCoordinator) -> None:
        super().__init__(coordinator, "twice_mode")

    @property
    def is_on(self) -> bool:
        return self.coordinator.twice_mode

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_twice_mode(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_twice_mode(False)


class HavacumDpSwitch(HavacumEntity, SwitchEntity):
    """Boolean Tuya DP switch."""

    def __init__(
        self,
        coordinator: HavacumCoordinator,
        key: str,
        dp_id: str,
        icon: str,
        category: EntityCategory | None = None,
        enabled_default: bool = True,
    ) -> None:
        super().__init__(coordinator, key)
        self._attr_translation_key = key
        self._attr_icon = icon
        self._attr_entity_category = category
        self._attr_entity_registry_enabled_default = enabled_default
        self._dp_id = dp_id

    @property
    def is_on(self) -> bool | None:
        val = self.dps.get(self._dp_id)
        return bool(val) if val is not None else None

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_dp(self._dp_id, True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_dp(self._dp_id, False)
