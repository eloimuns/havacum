"""HA Vacuum integration setup (100% local Conga / Tuya Laser Vacuum)."""
from __future__ import annotations

import logging

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import config_validation as cv

from .const import (
    DOMAIN,
    SERVICE_CLEAN_ROOMS,
    SERVICE_MERGE_ROOMS,
    SERVICE_RENAME_ROOMS,
    SERVICE_SEND_RAW_COMMAND,
    SERVICE_SET_RESTRICTED_ZONES,
    SERVICE_SET_ROOM_ORDER,
    SERVICE_SET_VIRTUAL_WALLS,
    SERVICE_SPLIT_ROOM,
    SERVICE_SWITCH_MAP,
    SUCTION_MODES,
    WATER_LEVELS,
    WORK_MODES,
)
from .coordinator import HavacumCoordinator
from .map_server import async_register_map_view

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [
    Platform.VACUUM,
    Platform.IMAGE,
    Platform.SELECT,
    Platform.SWITCH,
    Platform.NUMBER,
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
]

SERVICE_CLEAN_ROOMS_SCHEMA = vol.Schema(
    {
        vol.Optional("entry_id"): cv.string,
        vol.Required("rooms"): vol.All(cv.ensure_list, [vol.Any(cv.string, int)]),
        vol.Optional("passes", default=1): vol.All(vol.Coerce(int), vol.Range(min=1, max=3)),
        vol.Optional("work_mode"): vol.In(WORK_MODES),
        vol.Optional("suction"): vol.In(SUCTION_MODES),
        vol.Optional("water_level"): vol.In(WATER_LEVELS),
        vol.Optional("map_name"): cv.string,
    }
)

SERVICE_SWITCH_MAP_SCHEMA = vol.Schema(
    {
        vol.Optional("entry_id"): cv.string,
        vol.Optional("map_name"): cv.string,
        vol.Optional("map_id"): vol.Coerce(int),
        vol.Optional("url", default=""): cv.string,
    }
)

SERVICE_SEND_RAW_SCHEMA = vol.Schema(
    {
        vol.Optional("entry_id"): cv.string,
        vol.Required("hex_payload"): cv.string,
    }
)

SERVICE_RESTRICTED_ZONES_SCHEMA = vol.Schema(
    {
        vol.Optional("entry_id"): cv.string,
        vol.Required("zones"): list,
    }
)

SERVICE_VIRTUAL_WALLS_SCHEMA = vol.Schema(
    {
        vol.Optional("entry_id"): cv.string,
        vol.Required("walls"): list,
    }
)

SERVICE_SPLIT_ROOM_SCHEMA = vol.Schema(
    {
        vol.Optional("entry_id"): cv.string,
        vol.Required("room"): vol.Any(cv.string, int),
        vol.Required("x1"): vol.Coerce(int),
        vol.Required("y1"): vol.Coerce(int),
        vol.Required("x2"): vol.Coerce(int),
        vol.Required("y2"): vol.Coerce(int),
    }
)

SERVICE_MERGE_ROOMS_SCHEMA = vol.Schema(
    {
        vol.Optional("entry_id"): cv.string,
        vol.Required("room_1"): vol.Any(cv.string, int),
        vol.Required("room_2"): vol.Any(cv.string, int),
    }
)

SERVICE_RENAME_ROOMS_SCHEMA = vol.Schema(
    {
        vol.Optional("entry_id"): cv.string,
        vol.Required("rooms"): dict,
    }
)

SERVICE_ROOM_ORDER_SCHEMA = vol.Schema(
    {
        vol.Optional("entry_id"): cv.string,
        vol.Required("rooms"): vol.All(cv.ensure_list, [vol.Any(cv.string, int)]),
    }
)


def _get_coordinator(hass: HomeAssistant, entry_id: str | None) -> HavacumCoordinator:
    entries: dict[str, HavacumCoordinator] = hass.data.get(DOMAIN, {})
    if not entries:
        raise ValueError("No HA Vacuum devices configured")
    if entry_id:
        if entry_id not in entries:
            raise ValueError(f"Unknown entry_id '{entry_id}'")
        return entries[entry_id]
    return next(iter(entries.values()))


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up HA Vacuum from a config entry."""
    hass.data.setdefault(DOMAIN, {})
    async_register_map_view(hass)

    coordinator = HavacumCoordinator(hass, entry)
    await coordinator.async_start_client()
    hass.data[DOMAIN][entry.entry_id] = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))

    _async_register_services(hass)
    _async_register_websocket(hass)
    return True


async def _async_options_updated(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    coordinator: HavacumCoordinator | None = hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
    if coordinator is not None:
        await coordinator.async_shutdown()

    if not hass.data.get(DOMAIN):
        for svc in (
            SERVICE_CLEAN_ROOMS,
            SERVICE_SWITCH_MAP,
            SERVICE_SET_RESTRICTED_ZONES,
            SERVICE_SET_VIRTUAL_WALLS,
            SERVICE_SPLIT_ROOM,
            SERVICE_MERGE_ROOMS,
            SERVICE_RENAME_ROOMS,
            SERVICE_SET_ROOM_ORDER,
            SERVICE_SEND_RAW_COMMAND,
        ):
            if hass.services.has_service(DOMAIN, svc):
                hass.services.async_remove(DOMAIN, svc)

    return unload_ok


def _async_register_services(hass: HomeAssistant) -> None:
    if hass.services.has_service(DOMAIN, SERVICE_CLEAN_ROOMS):
        return

    async def handle_clean_rooms(call: ServiceCall) -> None:
        coordinator = _get_coordinator(hass, call.data.get("entry_id"))
        await coordinator.async_clean_rooms(
            rooms=call.data["rooms"],
            passes=call.data["passes"],
            work_mode=call.data.get("work_mode"),
            suction=call.data.get("suction"),
            water_level=call.data.get("water_level"),
            map_name=call.data.get("map_name"),
        )

    async def handle_switch_map(call: ServiceCall) -> None:
        coordinator = _get_coordinator(hass, call.data.get("entry_id"))
        await coordinator.async_switch_map(
            map_name=call.data.get("map_name"),
            map_id=call.data.get("map_id"),
            url=call.data.get("url", ""),
        )

    async def handle_set_zones(call: ServiceCall) -> None:
        coordinator = _get_coordinator(hass, call.data.get("entry_id"))
        await coordinator.async_set_restricted_zones(call.data["zones"])

    async def handle_set_walls(call: ServiceCall) -> None:
        coordinator = _get_coordinator(hass, call.data.get("entry_id"))
        await coordinator.async_set_virtual_walls(call.data["walls"])

    async def handle_split_room(call: ServiceCall) -> None:
        coordinator = _get_coordinator(hass, call.data.get("entry_id"))
        await coordinator.async_split_room(
            room=call.data["room"],
            x1=call.data["x1"],
            y1=call.data["y1"],
            x2=call.data["x2"],
            y2=call.data["y2"],
        )

    async def handle_merge_rooms(call: ServiceCall) -> None:
        coordinator = _get_coordinator(hass, call.data.get("entry_id"))
        await coordinator.async_merge_rooms(call.data["room_1"], call.data["room_2"])

    async def handle_rename_rooms(call: ServiceCall) -> None:
        coordinator = _get_coordinator(hass, call.data.get("entry_id"))
        await coordinator.async_rename_rooms(call.data["rooms"])

    async def handle_room_order(call: ServiceCall) -> None:
        coordinator = _get_coordinator(hass, call.data.get("entry_id"))
        await coordinator.async_set_room_order(call.data["rooms"])

    async def handle_send_raw(call: ServiceCall) -> None:
        coordinator = _get_coordinator(hass, call.data.get("entry_id"))
        await coordinator.async_send_raw_command(call.data["hex_payload"])

    hass.services.async_register(
        DOMAIN, SERVICE_CLEAN_ROOMS, handle_clean_rooms, schema=SERVICE_CLEAN_ROOMS_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_SWITCH_MAP, handle_switch_map, schema=SERVICE_SWITCH_MAP_SCHEMA
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SET_RESTRICTED_ZONES,
        handle_set_zones,
        schema=SERVICE_RESTRICTED_ZONES_SCHEMA,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SET_VIRTUAL_WALLS,
        handle_set_walls,
        schema=SERVICE_VIRTUAL_WALLS_SCHEMA,
    )
    hass.services.async_register(
        DOMAIN, SERVICE_SPLIT_ROOM, handle_split_room, schema=SERVICE_SPLIT_ROOM_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_MERGE_ROOMS, handle_merge_rooms, schema=SERVICE_MERGE_ROOMS_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_RENAME_ROOMS, handle_rename_rooms, schema=SERVICE_RENAME_ROOMS_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_SET_ROOM_ORDER, handle_room_order, schema=SERVICE_ROOM_ORDER_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_SEND_RAW_COMMAND, handle_send_raw, schema=SERVICE_SEND_RAW_SCHEMA
    )


def _async_register_websocket(hass: HomeAssistant) -> None:
    """Register authenticated Home Assistant WebSocket API for the interactive map card."""
    ws_key = f"{DOMAIN}_ws_registered"
    if hass.data.get(ws_key):
        return

    @websocket_api.websocket_command(
        {
            vol.Required("type"): f"{DOMAIN}/map_data",
            vol.Optional("entry_id"): cv.string,
        }
    )
    @websocket_api.async_response
    async def ws_get_map_data(
        hass: HomeAssistant,
        connection: websocket_api.ActiveConnection,
        msg: dict,
    ) -> None:
        try:
            coordinator = _get_coordinator(hass, msg.get("entry_id"))
            data = await coordinator.async_get_interactive_map_data()
            connection.send_result(msg["id"], data)
        except Exception as err:
            connection.send_error(msg["id"], "map_data_error", str(err))

    websocket_api.async_register_command(hass, ws_get_map_data)
    hass.data[ws_key] = True
