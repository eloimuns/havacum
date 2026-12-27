"""Number entities for voice volume and auto-empty frequency."""
from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, DP_DUST_COLLECTION_NUM, DP_VOLUME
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
            HavacumDpNumber(coordinator, "volume", DP_VOLUME, 0, 100, 5, "mdi:volume-high", EntityCategory.CONFIG, True),
            HavacumDpNumber(
                coordinator,
                "dust_collection_freq",
                DP_DUST_COLLECTION_NUM,
                0,
                10,
                1,
                "mdi:delete-clock",
                EntityCategory.CONFIG,
                False,
            ),
        ]
    )


class HavacumDpNumber(HavacumEntity, NumberEntity):
    """Numeric Tuya DP entity."""

    _attr_mode = NumberMode.SLIDER

    def __init__(
        self,
        coordinator: HavacumCoordinator,
        key: str,
        dp_id: str,
        min_val: float,
        max_val: float,
        step: float,
        icon: str,
        category: EntityCategory | None = None,
        enabled_default: bool = True,
    ) -> None:
        super().__init__(coordinator, key)
        self._attr_translation_key = key
        self._attr_native_min_value = min_val
        self._attr_native_max_value = max_val
        self._attr_native_step = step
        self._attr_icon = icon
        self._attr_entity_category = category
        self._attr_entity_registry_enabled_default = enabled_default
        self._dp_id = dp_id

    @property
    def native_value(self) -> float | None:
        val = self.dps.get(self._dp_id)
        return float(val) if val is not None else None

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.async_set_dp(self._dp_id, int(value))
