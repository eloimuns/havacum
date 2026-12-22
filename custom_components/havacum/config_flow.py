"""Config flow and visual menu-driven OptionsFlow (zero JSON!) for HA Vacuum."""
from __future__ import annotations

import copy
import logging
from pathlib import Path
from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_HOST, CONF_NAME
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import area_registry as ar, selector

from .const import (
    CONF_DEVICE_ID,
    CONF_LOCAL_KEY,
    CONF_MAPS,
    CONF_PROTOCOL_SUBVERSION,
    CONF_PROTOCOL_VERSION,
    DEFAULT_NAME,
    DEFAULT_PROTOCOL_VERSION,
    DOMAIN,
    MAP_URL_PREFIX,
)
from .map_server import MAPS_DIR_NAME
from .protocol import AsyncTuyaClient

_LOGGER = logging.getLogger(__name__)

PROTOCOL_VERSIONS = ["3.3", "3.4", "3.5"]


class HavacumConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle UI configuration flow for HA Vacuum."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            device_id = user_input[CONF_DEVICE_ID].strip()
            local_key = user_input[CONF_LOCAL_KEY].strip()
            version = user_input[CONF_PROTOCOL_VERSION]

            await self.async_set_unique_id(device_id)
            self._abort_if_unique_id_configured()

            client = AsyncTuyaClient(host=host, device_id=device_id, local_key=local_key, version=version)
            try:
                await client.connect()
                await client.query_dps()
            except Exception as err:
                _LOGGER.error("Failed to connect locally to %s: %s", host, err)
                errors["base"] = "cannot_connect"
            finally:
                await client.close()

            if not errors:
                return self.async_create_entry(
                    title=user_input[CONF_NAME].strip() or DEFAULT_NAME,
                    data={
                        CONF_NAME: user_input[CONF_NAME].strip() or DEFAULT_NAME,
                        CONF_HOST: host,
                        CONF_DEVICE_ID: device_id,
                        CONF_LOCAL_KEY: local_key,
                        CONF_PROTOCOL_VERSION: version,
                    },
                )

        schema = vol.Schema(
            {
                vol.Required(CONF_NAME, default=DEFAULT_NAME): str,
                vol.Required(CONF_HOST): str,
                vol.Required(CONF_DEVICE_ID): str,
                vol.Required(CONF_LOCAL_KEY): str,
                vol.Required(CONF_PROTOCOL_VERSION, default=DEFAULT_PROTOCOL_VERSION): vol.In(PROTOCOL_VERSIONS),
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry) -> HavacumOptionsFlow:
        return HavacumOptionsFlow()


class HavacumOptionsFlow(config_entries.OptionsFlow):
    """Visual menu-driven configuration for floors, rooms, and local map files (no JSON!)."""

    def _current_maps(self) -> dict[str, dict[str, Any]]:
        raw = self.config_entry.options.get(CONF_MAPS, {})
        return copy.deepcopy(raw) if isinstance(raw, dict) else {}

    def _current_subver(self) -> int:
        return int(self.config_entry.options.get(CONF_PROTOCOL_SUBVERSION, 1))

    def _save_options(self, maps: dict[str, dict[str, Any]], subver: int | None = None) -> FlowResult:
        return self.async_create_entry(
            title="",
            data={
                CONF_MAPS: maps,
                CONF_PROTOCOL_SUBVERSION: self._current_subver() if subver is None else int(subver),
            },
        )

    def _list_local_map_files(self) -> list[str]:
        maps_dir = Path(self.hass.config.path(MAPS_DIR_NAME))
        if not maps_dir.is_dir():
            return [""]
        files = sorted(
            p.name
            for p in maps_dir.iterdir()
            if p.is_file() and p.suffix.lower() in (".bin", ".png", ".jpg", ".jpeg")
        )
        return [""] + files

    def _get_discovered_info(self) -> tuple[list[int], dict[int, str]]:
        coord = self.hass.data.get(DOMAIN, {}).get(self.config_entry.entry_id)
        if coord is None:
            return [], {}
        return list(coord.discovered_room_ids), dict(coord.discovered_room_names)

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Main visual options menu."""
        menu_options = ["add_map", "add_room"]
        if self._current_maps():
            menu_options.append("delete_item")
        menu_options.append("advanced")
        return self.async_show_menu(step_id="init", menu_options=menu_options)

    async def async_step_add_map(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Add or update a floor / map without writing JSON."""
        errors: dict[str, str] = {}
        maps = self._current_maps()
        local_files = self._list_local_map_files()

        if user_input is not None:
            floor_name = user_input["floor_name"].strip()
            if not floor_name:
                errors["floor_name"] = "required"
            else:
                existing = maps.get(floor_name, {})
                map_file = user_input.get("map_file", "").strip()
                url = user_input.get("url", "").strip()
                if not url and map_file.endswith(".bin"):
                    url = f"{MAP_URL_PREFIX}/{map_file}"
                maps[floor_name] = {
                    "map_id": int(user_input["map_id"]),
                    "map_file": map_file,
                    "url": url,
                    "rooms": existing.get("rooms", {}),
                }
                return self._save_options(maps)

        next_id = len(maps) + 1
        schema = vol.Schema(
            {
                vol.Required("floor_name", default=f"Planta {next_id}"): str,
                vol.Required("map_id", default=next_id): vol.All(vol.Coerce(int), vol.Range(min=0, max=99999999)),
                vol.Optional("map_file", default=""): vol.In(local_files),
                vol.Optional("url", default=""): str,
            }
        )
        return self.async_show_form(step_id="add_map", data_schema=schema, errors=errors)

    async def async_step_add_room(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Link a robot room ID directly to an existing Home Assistant Area (or custom name)."""
        errors: dict[str, str] = {}
        maps = self._current_maps()
        if not maps:
            maps["Planta 1"] = {"map_id": 1, "map_file": "", "url": "", "rooms": {}}

        discovered_ids, discovered_names = self._get_discovered_info()
        floor_names = list(maps.keys())

        if user_input is not None:
            floor_name = user_input["floor_name"]
            room_id = int(user_input["room_id"])
            area_id = user_input.get("area_id") or ""
            room_name = (user_input.get("room_name") or "").strip()

            if area_id and not room_name:
                area_reg = ar.async_get(self.hass)
                area = area_reg.async_get_area(area_id)
                room_name = area.name if area else area_id

            if not room_name:
                errors["room_name"] = "required"
            else:
                rooms = maps[floor_name].setdefault("rooms", {})
                for old_name, old_id in list(rooms.items()):
                    if int(old_id) == room_id and old_name != room_name:
                        del rooms[old_name]
                rooms[room_name] = room_id
                return self._save_options(maps)

        default_rid = discovered_ids[0] if discovered_ids else 1
        default_rname = discovered_names.get(default_rid, "")
        hint = ", ".join(
            f"{rid} ({discovered_names[rid]})" if rid in discovered_names else str(rid)
            for rid in discovered_ids
        ) or "ninguno aún (pulsa una habitación en la app)"

        schema = vol.Schema(
            {
                vol.Required("floor_name", default=floor_names[0]): vol.In(floor_names),
                vol.Required("room_id", default=default_rid): vol.All(vol.Coerce(int), vol.Range(min=0, max=255)),
                vol.Optional("area_id"): selector.AreaSelector(),
                vol.Optional("room_name", default=default_rname): str,
            }
        )
        return self.async_show_form(
            step_id="add_room",
            data_schema=schema,
            errors=errors,
            description_placeholders={"discovered_hint": hint},
        )

    async def async_step_delete_item(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Delete a configured floor or room from a dropdown."""
        maps = self._current_maps()
        choices: dict[str, str] = {}
        for floor_name, cfg in maps.items():
            choices[f"floor::{floor_name}"] = f"Planta completa: {floor_name}"
            for room_name, rid in cfg.get("rooms", {}).items():
                choices[f"room::{floor_name}::{room_name}"] = f"{floor_name} → {room_name} (ID {rid})"

        if not choices:
            return self.async_abort(reason="no_items")

        if user_input is not None:
            target = user_input["target"]
            if target.startswith("floor::"):
                maps.pop(target.removeprefix("floor::"), None)
            elif target.startswith("room::"):
                _, floor_name, room_name = target.split("::", 2)
                if floor_name in maps and isinstance(maps[floor_name].get("rooms"), dict):
                    maps[floor_name]["rooms"].pop(room_name, None)
            return self._save_options(maps)

        schema = vol.Schema({vol.Required("target"): vol.In(choices)})
        return self.async_show_form(step_id="delete_item", data_schema=schema)

    async def async_step_advanced(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Advanced laser protocol settings."""
        if user_input is not None:
            return self._save_options(self._current_maps(), subver=int(user_input[CONF_PROTOCOL_SUBVERSION]))

        schema = vol.Schema(
            {
                vol.Required(CONF_PROTOCOL_SUBVERSION, default=self._current_subver()): vol.In([0, 1]),
            }
        )
        return self.async_show_form(step_id="advanced", data_schema=schema)
