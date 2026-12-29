"""Config flow and visual menu-driven OptionsFlow (zero JSON!) for HA Vacuum."""
from __future__ import annotations

import copy
import logging
import unicodedata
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
from .protocol.map_parser import ParsedTuyaMap, parse_tuya_map_bin
from .protocol.slam_archive import is_slam_tar_gz

_LOGGER = logging.getLogger(__name__)

PROTOCOL_VERSIONS = ["3.3", "3.4", "3.5"]


def _norm_text(text: str) -> str:
    """Normalize text (lowercase, strip accents & extra spaces) for smart Area matching."""
    nfkd = unicodedata.normalize("NFKD", text.strip().lower())
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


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

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Allow updating IP, Device ID, Local Key, or Protocol Version without losing maps/rooms."""
        errors: dict[str, str] = {}
        entry = self._get_reconfigure_entry()

        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            device_id = user_input[CONF_DEVICE_ID].strip()
            local_key = user_input[CONF_LOCAL_KEY].strip()
            version = user_input[CONF_PROTOCOL_VERSION]

            # Briefly release the active coordinator socket so single-client vacuums accept validation
            coord = self.hass.data.get(DOMAIN, {}).get(entry.entry_id)
            if coord is not None and getattr(coord, "client", None) is not None:
                try:
                    await coord.client.disconnect()
                except Exception:
                    pass

            client = AsyncTuyaClient(host=host, device_id=device_id, local_key=local_key, version=version)
            try:
                await client.connect()
                await client.query_dps()
            except Exception as err:
                _LOGGER.error("Failed to reconnect locally during reconfigure to %s: %s", host, err)
                errors["base"] = "cannot_connect"
            finally:
                await client.close()

            if not errors:
                return self.async_update_reload_and_abort(
                    entry,
                    data_updates={
                        CONF_HOST: host,
                        CONF_DEVICE_ID: device_id,
                        CONF_LOCAL_KEY: local_key,
                        CONF_PROTOCOL_VERSION: version,
                    },
                )

        current = user_input or entry.data
        schema = vol.Schema(
            {
                vol.Required(CONF_HOST, default=current.get(CONF_HOST, "")): str,
                vol.Required(CONF_DEVICE_ID, default=current.get(CONF_DEVICE_ID, "")): str,
                vol.Required(CONF_LOCAL_KEY, default=current.get(CONF_LOCAL_KEY, "")): str,
                vol.Required(
                    CONF_PROTOCOL_VERSION,
                    default=current.get(CONF_PROTOCOL_VERSION, DEFAULT_PROTOCOL_VERSION),
                ): vol.In(PROTOCOL_VERSIONS),
            }
        )
        return self.async_show_form(step_id="reconfigure", data_schema=schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry) -> HavacumOptionsFlow:
        return HavacumOptionsFlow()


class HavacumOptionsFlow(config_entries.OptionsFlow):
    """Visual menu-driven configuration for floors, rooms, and local map files (no JSON!)."""

    def __init__(self) -> None:
        self._selected_floor_for_rooms: str | None = None
        self._selected_floor_for_areas: str | None = None
        self._field_to_room_id: dict[str, int] = {}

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

    def _maps_dir(self) -> Path:
        return Path(self.hass.config.path(MAPS_DIR_NAME))

    def _list_local_map_files(self) -> list[str]:
        maps_dir = self._maps_dir()
        if not maps_dir.is_dir():
            return [""]
        files = sorted(
            p.name
            for p in maps_dir.iterdir()
            if p.is_file()
            and p.suffix.lower() in (".bin", ".png", ".jpg", ".jpeg")
            and not is_slam_tar_gz(p)
        )
        return [""] + files

    async def _async_parse_local_bin(self, map_file: str) -> ParsedTuyaMap | None:
        if not map_file or not map_file.lower().endswith(".bin"):
            return None
        maps_dir = self._maps_dir()
        target = (maps_dir / Path(map_file).name).resolve()
        if not target.is_relative_to(maps_dir.resolve()) or not target.is_file():
            return None

        def _read_and_parse() -> ParsedTuyaMap | None:
            return parse_tuya_map_bin(target.read_bytes())

        return await self.hass.async_add_executor_job(_read_and_parse)

    @staticmethod
    def _merge_bin_rooms(existing: dict[str, int], parsed: ParsedTuyaMap) -> dict[str, int]:
        """Merge rooms parsed from a .bin map without overwriting user-renamed room IDs."""
        merged: dict[str, int] = {str(k): int(v) for k, v in existing.items()}
        existing_ids = set(merged.values())
        for room in parsed.rooms:
            if room.room_id in existing_ids:
                continue
            base_name = room.name.strip() or f"Habitación {room.room_id}"
            candidate = base_name
            if candidate in merged:
                candidate = f"{base_name} ({room.room_id})"
            merged[candidate] = int(room.room_id)
            existing_ids.add(int(room.room_id))
        return merged

    def _get_discovered_info(self) -> tuple[list[int], dict[int, str]]:
        coord = self.hass.data.get(DOMAIN, {}).get(self.config_entry.entry_id)
        if coord is None:
            return [], {}
        return list(coord.discovered_room_ids), dict(coord.discovered_room_names)

    async def _async_collect_floor_rooms(self, floor_cfg: dict[str, Any]) -> dict[int, str]:
        """Collect all known room_id -> name entries for a floor (saved + .bin + discovered)."""
        existing_rooms = floor_cfg.get("rooms", {})
        id_to_name: dict[int, str] = {}
        if isinstance(existing_rooms, dict):
            for name, rid in existing_rooms.items():
                id_to_name[int(rid)] = str(name)

        parsed = await self._async_parse_local_bin(str(floor_cfg.get("map_file", "")))
        if parsed is not None:
            for room in parsed.rooms:
                id_to_name.setdefault(int(room.room_id), room.name.strip() or f"ID {room.room_id}")

        if not id_to_name:
            discovered_ids, discovered_names = self._get_discovered_info()
            for rid in discovered_ids:
                id_to_name.setdefault(int(rid), discovered_names.get(rid, f"ID {rid}"))

        return id_to_name

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Main visual options menu."""
        menu_options = ["add_map"]
        if self._current_maps():
            menu_options.append("select_floor_areas")
            menu_options.append("select_floor_rooms")
        menu_options.append("add_room")
        menu_options.append("manage_zones")
        if self._current_maps():
            menu_options.append("delete_item")
        menu_options.append("advanced")
        return self.async_show_menu(step_id="init", menu_options=menu_options)

    async def async_step_add_map(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Add or update a floor / map with automatic .bin room & map_id import."""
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
                map_id = int(user_input.get("map_id", 0))
                auto_import = bool(user_input.get("auto_import_rooms", True))

                rooms: dict[str, int] = dict(existing.get("rooms", {}))
                parsed = await self._async_parse_local_bin(map_file)
                if parsed is not None:
                    if map_id == 0 and parsed.map_id:
                        map_id = int(parsed.map_id)
                    if auto_import and parsed.rooms:
                        rooms = self._merge_bin_rooms(rooms, parsed)

                # Do NOT auto-populate `url` for visual app_map .bin files — sending an app_map
                # in 0x2E would overwrite the robot's internal SLAM map in RAM.
                maps[floor_name] = {
                    "map_id": map_id,
                    "map_file": map_file,
                    "url": url,
                    "rooms": rooms,
                    "room_areas": dict(existing.get("room_areas", {})),
                }
                return self._save_options(maps)

        default_name = "Piso abajo" if not maps else ("Piso arriba" if len(maps) == 1 else f"Planta {len(maps) + 1}")
        schema = vol.Schema(
            {
                vol.Required("floor_name", default=default_name): str,
                vol.Optional("map_file", default=""): vol.In(local_files),
                vol.Optional("auto_import_rooms", default=True): bool,
                vol.Optional("map_id", default=0): selector.NumberSelector(
                    selector.NumberSelectorConfig(min=0, max=4294967295, mode=selector.NumberSelectorMode.BOX)
                ),
                vol.Optional("url", default=""): str,
            }
        )
        return self.async_show_form(step_id="add_map", data_schema=schema, errors=errors)

    async def async_step_select_floor_areas(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Choose a floor to link ALL its rooms directly to existing Home Assistant Areas."""
        maps = self._current_maps()
        if not maps:
            return self.async_abort(reason="no_items")

        floor_names = list(maps.keys())
        if len(floor_names) == 1:
            self._selected_floor_for_areas = floor_names[0]
            return await self.async_step_link_areas()

        if user_input is not None:
            self._selected_floor_for_areas = user_input["floor_name"]
            return await self.async_step_link_areas()

        schema = vol.Schema({vol.Required("floor_name", default=floor_names[0]): vol.In(floor_names)})
        return self.async_show_form(step_id="select_floor_areas", data_schema=schema)

    async def async_step_link_areas(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Link ALL detected rooms of a floor to existing Home Assistant Areas in one single screen."""
        maps = self._current_maps()
        floor_name = self._selected_floor_for_areas or next(iter(maps.keys()), None)
        if not floor_name or floor_name not in maps:
            return self.async_abort(reason="no_items")

        floor_cfg = maps[floor_name]
        id_to_name = await self._async_collect_floor_rooms(floor_cfg)
        if not id_to_name:
            return self.async_abort(reason="no_items")

        area_reg = ar.async_get(self.hass)
        areas_by_id = {area.id: area for area in area_reg.async_list_areas()}
        areas_by_norm = {_norm_text(area.name): area.id for area in areas_by_id.values()}
        saved_areas: dict[str, str] = dict(floor_cfg.get("room_areas", {}))
        sorted_ids = sorted(id_to_name.keys())

        if user_input is not None:
            new_rooms: dict[str, int] = {}
            new_room_areas: dict[str, str] = {}
            for field_key, rid in self._field_to_room_id.items():
                area_id = str(user_input.get(field_key) or "").strip()
                if area_id and area_id in areas_by_id:
                    chosen_name = areas_by_id[area_id].name
                    new_room_areas[str(rid)] = area_id
                else:
                    chosen_name = id_to_name[rid]
                final_name = chosen_name if chosen_name not in new_rooms else f"{chosen_name} ({rid})"
                new_rooms[final_name] = rid

            maps[floor_name]["rooms"] = new_rooms
            maps[floor_name]["room_areas"] = new_room_areas
            return self._save_options(maps)

        fields: dict[Any, Any] = {}
        self._field_to_room_id = {}
        for rid in sorted_ids:
            rname = id_to_name[rid]
            label = f"ID {rid} — {rname}"
            self._field_to_room_id[label] = rid

            # Pre-select previously saved Area OR smart-match by name (case & accent insensitive)
            suggested = saved_areas.get(str(rid))
            if suggested not in areas_by_id:
                suggested = areas_by_norm.get(_norm_text(rname))

            if suggested:
                key = vol.Optional(label, description={"suggested_value": suggested})
            else:
                key = vol.Optional(label)
            fields[key] = selector.AreaSelector()

        return self.async_show_form(
            step_id="link_areas",
            data_schema=vol.Schema(fields),
            description_placeholders={
                "floor_name": floor_name,
                "room_count": str(len(sorted_ids)),
            },
        )

    async def async_step_select_floor_rooms(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Choose a floor to bulk-edit or rename all its rooms in one screen."""
        maps = self._current_maps()
        if not maps:
            return self.async_abort(reason="no_items")

        floor_names = list(maps.keys())
        if len(floor_names) == 1:
            self._selected_floor_for_rooms = floor_names[0]
            return await self.async_step_edit_rooms()

        if user_input is not None:
            self._selected_floor_for_rooms = user_input["floor_name"]
            return await self.async_step_edit_rooms()

        schema = vol.Schema({vol.Required("floor_name", default=floor_names[0]): vol.In(floor_names)})
        return self.async_show_form(step_id="select_floor_rooms", data_schema=schema)

    async def async_step_edit_rooms(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Define or rename ALL rooms of the selected floor in a single form."""
        maps = self._current_maps()
        floor_name = self._selected_floor_for_rooms or next(iter(maps.keys()), None)
        if not floor_name or floor_name not in maps:
            return self.async_abort(reason="no_items")

        floor_cfg = maps[floor_name]
        id_to_name = await self._async_collect_floor_rooms(floor_cfg)
        sorted_ids = sorted(id_to_name.keys())

        if user_input is not None:
            new_rooms: dict[str, int] = {}
            for field_key, rid in self._field_to_room_id.items():
                val = str(user_input.get(field_key, "")).strip()
                if val:
                    name = val if val not in new_rooms else f"{val} ({rid})"
                    new_rooms[name] = rid

            raw_extra = str(user_input.get("extra_rooms", "")).strip()
            if raw_extra:
                for chunk in raw_extra.replace(",", "\n").splitlines():
                    part = chunk.strip()
                    if not part or "=" not in part:
                        continue
                    rid_str, rname = part.split("=", 1)
                    rid_str = rid_str.strip()
                    rname = rname.strip()
                    if rid_str.isdigit() and rname:
                        rid_int = int(rid_str)
                        if 0 <= rid_int <= 255:
                            for k_old, v_old in list(new_rooms.items()):
                                if v_old == rid_int:
                                    del new_rooms[k_old]
                            name = rname if rname not in new_rooms else f"{rname} ({rid_int})"
                            new_rooms[name] = rid_int

            maps[floor_name]["rooms"] = new_rooms
            return self._save_options(maps)

        fields: dict[Any, Any] = {}
        self._field_to_room_id = {}
        for rid in sorted_ids:
            label = f"ID {rid} — {id_to_name[rid]}"
            self._field_to_room_id[label] = rid
            fields[vol.Optional(label, description={"suggested_value": id_to_name[rid]})] = str
        fields[vol.Optional("extra_rooms", default="")] = selector.TextSelector(
            selector.TextSelectorConfig(multiline=True)
        )

        return self.async_show_form(
            step_id="edit_rooms",
            data_schema=vol.Schema(fields),
            description_placeholders={
                "floor_name": floor_name,
                "room_count": str(len(sorted_ids)),
            },
        )

    async def async_step_add_room(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Add or link a single room using a dropdown (no 0-255 slider!)."""
        errors: dict[str, str] = {}
        maps = self._current_maps()
        if not maps:
            maps["Piso abajo"] = {"map_id": 1, "map_file": "", "url": "", "rooms": {}}

        discovered_ids, discovered_names = self._get_discovered_info()
        floor_names = list(maps.keys())

        # Build clean dropdown options from all configured floors + .bin files + discovered rooms
        room_options: list[selector.SelectOptionDict] = []
        seen_vals: set[str] = set()
        for fname, cfg in maps.items():
            f_rooms = await self._async_collect_floor_rooms(cfg)
            for rid in sorted(f_rooms.keys()):
                val = str(rid)
                lbl = f"ID {rid} — {f_rooms[rid]} ({fname})" if len(maps) > 1 else f"ID {rid} — {f_rooms[rid]}"
                if val not in seen_vals:
                    room_options.append(selector.SelectOptionDict(value=val, label=lbl))
                    seen_vals.add(val)
        for rid in discovered_ids:
            val = str(rid)
            if val not in seen_vals:
                rname = discovered_names.get(rid, f"ID {rid}")
                room_options.append(selector.SelectOptionDict(value=val, label=f"ID {rid} — {rname}"))
                seen_vals.add(val)

        if user_input is not None:
            floor_name = user_input["floor_name"]
            raw_rid = str(user_input.get("room_id", "")).strip()
            # Accept either numeric string ("5") or "ID 5 — Cuina"
            digits = "".join(ch for ch in raw_rid.split("—")[0] if ch.isdigit())
            if not digits or not (0 <= int(digits) <= 255):
                errors["room_id"] = "invalid_room_id"
            else:
                room_id = int(digits)
                area_id = str(user_input.get("area_id") or "").strip()
                room_name = str(user_input.get("room_name") or "").strip()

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
                    if area_id:
                        maps[floor_name].setdefault("room_areas", {})[str(room_id)] = area_id
                    return self._save_options(maps)

        hint = ", ".join(
            f"{rid} ({discovered_names[rid]})" if rid in discovered_names else str(rid)
            for rid in discovered_ids
        ) or "auto-detectats del .bin"

        if room_options:
            room_id_selector: Any = selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=room_options,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                    custom_value=True,
                )
            )
            default_rid: Any = room_options[0]["value"]
        else:
            room_id_selector = selector.NumberSelector(
                selector.NumberSelectorConfig(min=0, max=255, mode=selector.NumberSelectorMode.BOX)
            )
            default_rid = 1

        schema = vol.Schema(
            {
                vol.Required("floor_name", default=floor_names[0]): vol.In(floor_names),
                vol.Required("room_id", default=default_rid): room_id_selector,
                vol.Optional("area_id"): selector.AreaSelector(),
                vol.Optional("room_name", default=""): str,
            }
        )
        return self.async_show_form(
            step_id="add_room",
            data_schema=schema,
            errors=errors,
            description_placeholders={"discovered_hint": hint},
        )

    def _get_coordinator(self) -> Any | None:
        return self.hass.data.get(DOMAIN, {}).get(self.config_entry.entry_id)

    async def async_step_manage_zones(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Submenu to add or remove restricted (no-go / no-mop) zones directly on the robot."""
        coord = self._get_coordinator()
        zones = list(coord.active_restricted_zones) if coord is not None else []
        menu_options = ["add_zone"]
        if zones:
            menu_options.append("delete_zone")
        return self.async_show_menu(
            step_id="manage_zones",
            menu_options=menu_options,
            description_placeholders={"zone_count": str(len(zones))},
        )

    async def async_step_add_zone(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Add a rectangular restricted zone (no-go / no-mop) and send 0x38 to the robot."""
        coord = self._get_coordinator()
        if coord is None:
            return self.async_abort(reason="no_items")

        # Compute coordinate range hint from the active floor's .bin map
        range_hint = "X: -2000..2000, Y: -2000..2000"
        maps = self._current_maps()
        active_floor = coord.active_map_name or next(iter(maps.keys()), None)
        if active_floor and active_floor in maps:
            parsed = await self._async_parse_local_bin(str(maps[active_floor].get("map_file", "")))
            if parsed is not None:
                uses_tenths = parsed.version >= 2 or abs(parsed.origin_x) > parsed.width
                if uses_tenths:
                    min_x = -int(parsed.origin_x)
                    max_x = int(parsed.width * 10 - parsed.origin_x)
                    min_y = int(parsed.origin_y - parsed.height * 10)
                    max_y = int(parsed.origin_y)
                    range_hint = f"X: {min_x}..{max_x}, Y: {min_y}..{max_y}"

        if user_input is not None:
            existing = list(coord.active_restricted_zones)
            existing.append(
                {
                    "name": str(user_input.get("name", "")).strip(),
                    "mode": str(user_input.get("mode", "no_go")),
                    "x1": int(user_input["x1"]),
                    "y1": int(user_input["y1"]),
                    "x2": int(user_input["x2"]),
                    "y2": int(user_input["y2"]),
                }
            )
            await coord.async_set_restricted_zones(existing)
            return self._save_options(self._current_maps())

        num_box = selector.NumberSelector(
            selector.NumberSelectorConfig(min=-32768, max=32767, mode=selector.NumberSelectorMode.BOX)
        )
        schema = vol.Schema(
            {
                vol.Optional("name", default=""): str,
                vol.Required("mode", default="no_go"): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=["no_go", "no_mop"],
                        translation_key="zone_mode",
                        mode=selector.SelectSelectorMode.DROPDOWN,
                    )
                ),
                vol.Required("x1", default=-500): num_box,
                vol.Required("y1", default=-500): num_box,
                vol.Required("x2", default=500): num_box,
                vol.Required("y2", default=500): num_box,
            }
        )
        return self.async_show_form(
            step_id="add_zone",
            data_schema=schema,
            description_placeholders={"range_hint": range_hint},
        )

    async def async_step_delete_zone(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Delete one or all active restricted zones on the robot via 0x38."""
        coord = self._get_coordinator()
        if coord is None or not coord.active_restricted_zones:
            return self.async_abort(reason="no_items")

        zones = list(coord.active_restricted_zones)
        choices: dict[str, str] = {"__ALL__": f"ALL ({len(zones)})"}
        for idx, z in enumerate(zones):
            mode_lbl = "No-Mop" if z.get("mode") == 2 else "No-Go"
            zname = z.get("name") or f"#{idx + 1}"
            pts = z.get("points", [])
            pt_hint = f"{pts[0]}..{pts[2]}" if len(pts) >= 3 else str(pts)
            choices[str(idx)] = f"{zname} ({mode_lbl}) {pt_hint}"

        if user_input is not None:
            target = user_input["target"]
            if target == "__ALL__":
                remaining: list[dict[str, Any]] = []
            else:
                rm_idx = int(target)
                remaining = [z for i, z in enumerate(zones) if i != rm_idx]
            await coord.async_set_restricted_zones(remaining)
            return self._save_options(self._current_maps())

        schema = vol.Schema({vol.Required("target"): vol.In(choices)})
        return self.async_show_form(step_id="delete_zone", data_schema=schema)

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
