"""DataUpdateCoordinator for HA Vacuum (100% local Tuya push + fallback poll)."""
from __future__ import annotations

import asyncio
import base64
import logging
from datetime import timedelta
from pathlib import Path
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers.network import NoURLAvailableError, get_url
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import (
    CONF_DEVICE_ID,
    CONF_LOCAL_KEY,
    CONF_MAPS,
    CONF_PROTOCOL_SUBVERSION,
    CONF_PROTOCOL_VERSION,
    DEFAULT_PROTOCOL_VERSION,
    DOMAIN,
    DP_AUTO_BOOST,
    DP_CARPET_PREFER,
    DP_CISTERN,
    DP_COMMAND_TRANS,
    DP_FAULT,
    DP_MODE,
    DP_PAUSE,
    DP_POWER_GO,
    DP_SEEK,
    DP_STATUS,
    DP_SUCTION,
    DP_SWITCH_CHARGE,
    DP_WORK_MODE,
    DP_Y_MOP,
    MAP_URL_PREFIX,
    STORAGE_KEY,
    STORAGE_VERSION,
    SUCTION_TO_INT,
    WATER_TO_INT,
    FAULT_LABELS,
    decode_fault_bitmap,
)
from .map_server import MAPS_DIR_NAME
from .protocol import (
    AsyncTuyaClient,
    RestrictedZone,
    VirtualWall,
    ZONE_MODE_NO_GO,
    ZONE_MODE_NO_MOP,
    ZONE_MODE_NO_SWEEP,
    decode_command_trans,
    decode_room_clean_0x59,
    decode_room_names_0x25,
    decode_virtual_areas_0x39,
    decode_virtual_walls_0x13,
    encode_partition_division_0x1c,
    encode_partition_merge_0x1e,
    encode_raw_hex,
    encode_room_clean_0x14,
    encode_room_clean_0x58,
    encode_room_order_0x26,
    encode_set_room_name_0x24,
    encode_use_map_0x2e,
    encode_virtual_areas_0x38,
    encode_virtual_walls_0x12,
)
from .protocol.map_parser import extract_map_metadata, parse_tuya_map_bin
from .protocol.slam_archive import is_slam_tar_gz, update_slam_area_setting

ZONE_MODE_BY_NAME = {
    "no_go": ZONE_MODE_NO_GO,
    "no_sweep": ZONE_MODE_NO_SWEEP,
    "no_mop": ZONE_MODE_NO_MOP,
}

_LOGGER = logging.getLogger(__name__)


class HavacumCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinates 100% local state and commands with a Tuya Laser Vacuum."""

    config_entry: ConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{entry.entry_id}",
            update_interval=timedelta(seconds=60),
        )
        self.config_entry = entry
        self.device_name: str = entry.data.get(CONF_NAME, "Conga 9590")
        self.host: str = entry.data[CONF_HOST]
        self.device_id: str = entry.data[CONF_DEVICE_ID]
        self.protocol_version: str = entry.data.get(CONF_PROTOCOL_VERSION, DEFAULT_PROTOCOL_VERSION)

        self.client = AsyncTuyaClient(
            host=self.host,
            device_id=self.device_id,
            local_key=entry.data[CONF_LOCAL_KEY],
            version=self.protocol_version,
        )
        self._dps: dict[str, Any] = {}
        self.active_map_name: str | None = None
        self.twice_mode: bool = False
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{STORAGE_KEY}.{entry.entry_id}")
        self.discovered_room_ids: list[int] = []
        self.discovered_room_names: dict[int, str] = {}
        self.last_room_clean: dict[str, Any] | None = None
        self.active_cleaning_room_ids: list[int] = []
        self.active_restricted_zones: list[dict[str, Any]] = []
        self.active_virtual_walls: list[dict[str, Any]] = []
        self.floor_virtual_walls: dict[str, list[dict[str, Any]]] = {}
        self._last_seen_fault_bitmap: int = 0
        self.last_fault: str = "none"
        self.last_fault_code: int = 0
        self.last_fault_time: str | None = None
        self.fault_history: list[dict[str, Any]] = []

    @property
    def maps_config(self) -> dict[str, dict[str, Any]]:
        """Return configured floors/maps from entry options.

        Schema:
          {
            "Piso abajo": {
              "map_id": 1,
              "url": "",            # optional local URL e.g. http://HA_IP:8123/api/havacum/maps/piso_abajo.bin
              "raw_hex": "",        # optional exact captured hex frame override
              "rooms": {"Cocina": 1, "Comedor": 2}
            },
            "Piso arriba": { ... }
          }
        """
        raw = self.config_entry.options.get(CONF_MAPS, {})
        return raw if isinstance(raw, dict) else {}

    @property
    def laser_protocol_version(self) -> int:
        return int(self.config_entry.options.get(CONF_PROTOCOL_SUBVERSION, 1))

    def get_active_rooms_map(self) -> dict[str, int]:
        """Return room name -> room_id dictionary for the active map (or merged across maps)."""
        maps = self.maps_config
        if self.active_map_name and self.active_map_name in maps:
            rooms = maps[self.active_map_name].get("rooms", {})
            if isinstance(rooms, dict):
                return {str(k): int(v) for k, v in rooms.items()}
        merged: dict[str, int] = {}
        for cfg in maps.values():
            rooms = cfg.get("rooms", {})
            if isinstance(rooms, dict):
                for k, v in rooms.items():
                    merged[str(k)] = int(v)
        return merged

    async def async_start_client(self) -> None:
        """Load persisted auto-discovered rooms/zones, query initial DPs, and start push listener."""
        saved = await self._store.async_load()
        if isinstance(saved, dict):
            self.discovered_room_ids = sorted({int(r) for r in saved.get("discovered_room_ids", [])})
            raw_names = saved.get("discovered_room_names", {})
            if isinstance(raw_names, dict):
                self.discovered_room_names = {int(k): str(v) for k, v in raw_names.items() if v}
            self.active_restricted_zones = list(saved.get("active_restricted_zones", []))
            self.active_virtual_walls = list(saved.get("active_virtual_walls", []))
            raw_floor_walls = saved.get("floor_virtual_walls", {})
            if isinstance(raw_floor_walls, dict):
                self.floor_virtual_walls = {
                    str(k): list(v) for k, v in raw_floor_walls.items() if isinstance(v, list)
                }
            if isinstance(saved.get("last_fault"), str):
                self.last_fault = saved["last_fault"]
            if isinstance(saved.get("last_fault_code"), int):
                self.last_fault_code = saved["last_fault_code"]
            if isinstance(saved.get("last_fault_time"), str):
                self.last_fault_time = saved["last_fault_time"]
            if isinstance(saved.get("fault_history"), list):
                self.fault_history = list(saved["fault_history"])[:50]
            if isinstance(saved.get("active_cleaning_room_ids"), list):
                self.active_cleaning_room_ids = [int(r) for r in saved["active_cleaning_room_ids"]]
            if isinstance(saved.get("active_map_name"), str):
                self.active_map_name = saved["active_map_name"]
            if "twice_mode" in saved:
                self.twice_mode = bool(saved["twice_mode"])

        if self.maps_config and self.active_map_name not in self.maps_config:
            self.active_map_name = next(iter(self.maps_config.keys()))

        try:
            initial_dps = await self.client.query_dps()
            self._dps.update(initial_dps)
            changed = self._inspect_dp15(initial_dps)
            if self._inspect_fault(initial_dps):
                changed = True
            if changed:
                await self._async_save_discovered()
            self.async_set_updated_data(dict(self._dps))
        except Exception as err:
            _LOGGER.warning("Initial local query failed for %s: %s", self.host, err)
        self.client.start_background(on_dps=self._handle_dp_push)

    async def async_shutdown(self) -> None:
        await self.client.close()
        await super().async_shutdown()

    def _inspect_dp15(self, dps: dict[str, Any]) -> bool:
        """Auto-discover room IDs, restricted zones, and virtual walls from incoming DP 15 frames."""
        raw_val = dps.get(DP_COMMAND_TRANS)
        if not isinstance(raw_val, str):
            return False
        frame = decode_command_trans(raw_val)
        if frame is None or not frame.checksum_valid:
            return False

        changed = False
        parsed_59 = decode_room_clean_0x59(frame)
        if parsed_59 is not None:
            self.last_room_clean = parsed_59
            rids = parsed_59.get("room_ids", [])
            if isinstance(rids, list):
                self.active_cleaning_room_ids = [int(r) for r in rids]
                merged = sorted(set(self.discovered_room_ids) | {int(r) for r in rids})
                if merged != self.discovered_room_ids:
                    self.discovered_room_ids = merged
                    changed = True

        zones = decode_virtual_areas_0x39(frame)
        if zones is not None:
            serialized_zones = [
                {"name": z.name, "mode": z.mode, "points": [list(p) for p in z.points]}
                for z in zones
            ]
            if serialized_zones != self.active_restricted_zones:
                self.active_restricted_zones = serialized_zones
                changed = True

        walls = decode_virtual_walls_0x13(frame)
        if walls is not None:
            serialized_walls = [
                {"x1": w.x1, "y1": w.y1, "x2": w.x2, "y2": w.y2}
                for w in walls
            ]
            if serialized_walls != self.active_virtual_walls:
                self.active_virtual_walls = serialized_walls
                changed = True

        room_names = decode_room_names_0x25(frame)
        if room_names:
            for rid, rname in room_names.items():
                if rname and self.discovered_room_names.get(rid) != rname:
                    self.discovered_room_names[rid] = rname
                    changed = True
                if rid not in self.discovered_room_ids:
                    self.discovered_room_ids = sorted(set(self.discovered_room_ids) | {rid})
                    changed = True

        return changed

    def _inspect_fault(self, dps: dict[str, Any]) -> bool:
        """Record every non-zero DP 28 fault transition into persisted history and fire a HA event."""
        if DP_FAULT not in dps:
            return False
        raw = dps.get(DP_FAULT)
        if not isinstance(raw, int):
            return False
        if raw == 0:
            self._last_seen_fault_bitmap = 0
            return False
        if raw == self._last_seen_fault_bitmap:
            return False

        self._last_seen_fault_bitmap = raw
        active = decode_fault_bitmap(raw)
        if not active:
            return False

        ts = dt_util.now().isoformat(timespec="seconds")
        primary = active[0] if active[0] in FAULT_LABELS else "unknown"
        self.last_fault = primary
        self.last_fault_code = raw
        self.last_fault_time = ts
        entry = {"time": ts, "fault_code": raw, "faults": active}
        self.fault_history = [entry, *self.fault_history][:50]

        _LOGGER.warning("%s reported fault: %s (code=%s)", self.device_name, ", ".join(active), raw)
        self.hass.bus.async_fire(
            f"{DOMAIN}_fault",
            {
                "entry_id": self.config_entry.entry_id,
                "device_name": self.device_name,
                "fault_code": raw,
                "faults": active,
                "primary_fault": primary,
                "time": ts,
            },
        )
        return True

    async def _async_save_discovered(self) -> None:
        await self._store.async_save(
            {
                "discovered_room_ids": self.discovered_room_ids,
                "discovered_room_names": {str(k): v for k, v in self.discovered_room_names.items()},
                "active_restricted_zones": self.active_restricted_zones,
                "active_virtual_walls": self.active_virtual_walls,
                "floor_virtual_walls": self.floor_virtual_walls,
                "active_map_name": self.active_map_name,
                "twice_mode": self.twice_mode,
                "last_fault": self.last_fault,
                "last_fault_code": self.last_fault_code,
                "last_fault_time": self.last_fault_time,
                "fault_history": self.fault_history,
                "active_cleaning_room_ids": self.active_cleaning_room_ids,
            }
        )

    async def async_set_twice_mode(self, enabled: bool) -> None:
        self.twice_mode = bool(enabled)
        await self._async_save_discovered()
        self.async_set_updated_data(dict(self._dps))

    def _handle_dp_push(self, dps: dict[str, Any]) -> None:
        self._dps.update(dps)
        changed = self._inspect_dp15(dps)
        if self._inspect_fault(dps):
            changed = True
        if changed:
            self.hass.async_create_task(self._async_save_discovered())
        self.async_set_updated_data(dict(self._dps))

    async def _async_update_data(self) -> dict[str, Any]:
        """Fallback poll to keep state in sync if a push was missed."""
        try:
            fresh = await self.client.query_dps()
            if fresh:
                self._dps.update(fresh)
                changed = self._inspect_dp15(fresh)
                if self._inspect_fault(fresh):
                    changed = True
                if changed:
                    await self._async_save_discovered()
            return dict(self._dps)
        except Exception as err:
            if self._dps:
                _LOGGER.debug("Fallback poll failed for %s: %s", self.host, err)
                return dict(self._dps)
            raise UpdateFailed(f"Error communicating with {self.host}: {err}") from err

    # --- High-level local control methods ---

    async def async_set_dp(self, dp_id: str, value: Any) -> None:
        await self.client.set_dps({dp_id: value})
        self._dps[str(dp_id)] = value
        self.async_set_updated_data(dict(self._dps))

    async def async_set_dps(self, dps: dict[str, Any]) -> None:
        await self.client.set_dps(dps)
        for k, v in dps.items():
            self._dps[str(k)] = v
        self.async_set_updated_data(dict(self._dps))

    async def async_start(self) -> None:
        await self.async_set_dps({DP_MODE: "smart", DP_PAUSE: False, DP_POWER_GO: True})

    async def async_pause(self) -> None:
        await self.async_set_dp(DP_PAUSE, True)

    async def async_stop(self) -> None:
        await self.async_set_dp(DP_POWER_GO, False)

    async def async_return_to_base(self) -> None:
        await self.async_set_dps({DP_SWITCH_CHARGE: True, DP_MODE: "chargego"})

    async def async_locate(self) -> None:
        await self.async_set_dp(DP_SEEK, True)

    async def async_set_suction(self, suction: str) -> None:
        await self.async_set_dp(DP_SUCTION, suction)

    async def async_set_water_level(self, level: str) -> None:
        await self.async_set_dp(DP_CISTERN, level)

    async def async_set_work_mode(self, mode: str) -> None:
        await self.async_set_dp(DP_WORK_MODE, mode)

    async def async_set_carpet_mode(self, mode: str) -> None:
        await self.async_set_dp(DP_CARPET_PREFER, mode)

    def resolve_room_ids(self, rooms: list[str | int], map_name: str | None = None) -> list[int]:
        """Resolve room names (case-insensitive) or numeric IDs into integer room IDs."""
        if map_name and map_name in self.maps_config:
            lookup = {k.lower(): int(v) for k, v in self.maps_config[map_name].get("rooms", {}).items()}
        else:
            lookup = {k.lower(): v for k, v in self.get_active_rooms_map().items()}

        resolved: list[int] = []
        for item in rooms:
            if isinstance(item, int):
                resolved.append(item)
            elif isinstance(item, str) and item.strip().isdigit():
                resolved.append(int(item.strip()))
            elif isinstance(item, str):
                key = item.strip().lower()
                if key not in lookup:
                    raise ValueError(f"Unknown room '{item}'. Configured rooms: {sorted(lookup.keys())}")
                resolved.append(lookup[key])
            else:
                raise ValueError(f"Invalid room identifier: {item!r}")
        return resolved

    async def async_clean_rooms(
        self,
        rooms: list[str | int],
        *,
        passes: int | None = None,
        work_mode: str | None = None,
        suction: str | None = None,
        water_level: str | None = None,
        auto_boost: bool | None = None,
        y_mop: bool | None = None,
        map_name: str | None = None,
    ) -> None:
        """Start selective room cleaning via Conga 9590 DP 15 opcode 0x58.

        Uses the robot's current suction, water level, Modo Twice (x2), carpet auto-boost,
        and Y-mop settings unless explicitly overridden.
        """
        if map_name and self.active_map_name and map_name != self.active_map_name:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="wrong_active_floor",
                translation_placeholders={
                    "selected_floor": map_name,
                    "active_floor": self.active_map_name,
                },
            )
        room_ids = self.resolve_room_ids(rooms, map_name=map_name)

        eff_passes = (2 if self.twice_mode else 1) if passes is None else int(passes)
        eff_suction = suction or str(self._dps.get(DP_SUCTION, "normal"))
        eff_water = water_level or str(self._dps.get(DP_CISTERN, "close"))
        eff_boost = bool(self._dps.get(DP_AUTO_BOOST, False)) if auto_boost is None else bool(auto_boost)
        eff_ymop = bool(self._dps.get(DP_Y_MOP, False)) if y_mop is None else bool(y_mop)

        if work_mode == "only_sweep":
            eff_water = "close"
            eff_ymop = False
            if eff_suction == "close":
                eff_suction = "normal"
        elif work_mode == "only_mop":
            eff_suction = "close"
            if eff_water == "close":
                eff_water = "middle"
        elif work_mode == "both_work":
            if eff_suction == "close":
                eff_suction = "normal"
            if eff_water == "close":
                eff_water = "middle"

        suction_int = SUCTION_TO_INT.get(eff_suction, 2)
        water_int = WATER_TO_INT.get(eff_water, 0)
        if water_int == 0:
            eff_ymop = False

        payload_b64 = encode_room_clean_0x58(
            room_ids,
            clean_times=eff_passes,
            suction=suction_int,
            water_level=water_int,
            auto_boost=eff_boost,
            mop_enable=eff_ymop,
            protocol_version=self.laser_protocol_version,
        )
        self.active_cleaning_room_ids = list(room_ids)
        await self._async_save_discovered()
        await self.async_set_dp(DP_COMMAND_TRANS, payload_b64)

    def get_current_cleaning_rooms(self) -> tuple[list[int], list[str]]:
        """Return (room_ids, room_names) currently being cleaned, or ([], []) when idle."""
        status = str(self._dps.get(DP_STATUS, "")).lower()
        if status not in ("select_room", "paused", "cleaning_to_continue"):
            return [], []
        if not self.active_cleaning_room_ids:
            return [], []

        active_map = self.active_map_name or next(iter(self.maps_config.keys()), None)
        cfg = self.maps_config.get(active_map, {}) if active_map else {}
        rooms_cfg = cfg.get("rooms", {}) if isinstance(cfg.get("rooms"), dict) else {}
        room_areas = cfg.get("room_areas", {}) if isinstance(cfg.get("room_areas"), dict) else {}
        names_by_id: dict[int, str] = {int(rid): str(rname) for rname, rid in rooms_cfg.items()}

        area_reg = ar.async_get(self.hass)
        for rid_s, area_id in room_areas.items():
            area = area_reg.async_get_area(str(area_id))
            if area is not None:
                names_by_id[int(rid_s)] = area.name

        rids = list(self.active_cleaning_room_ids)
        names = [
            names_by_id.get(rid) or self.discovered_room_names.get(rid) or f"ID {rid}"
            for rid in rids
        ]
        return rids, names

    def _is_visual_app_map(self, map_file: str) -> bool:
        """Return True if a local .bin is a Tuya display app_map (NOT a robot_use_file SLAM archive).

        Sending a visual app_map via 0x2E wipes the robot's active SLAM map in RAM, so we must
        only use app_map files for Home Assistant rendering and never push them via 0x2E.
        """
        if not map_file or not map_file.lower().endswith(".bin"):
            return True
        maps_dir = Path(self.hass.config.path(MAPS_DIR_NAME))
        target = (maps_dir / Path(map_file).name).resolve()
        if not target.is_relative_to(maps_dir.resolve()) or not target.is_file():
            return True
        try:
            return parse_tuya_map_bin(target.read_bytes()) is not None
        except Exception:
            return True

    def _resolve_local_map_url(self, raw_url: str, map_file: str = "") -> str:
        """Convert a relative /api/havacum/maps/... path into a full LAN HTTP URL."""
        url = (raw_url or "").strip()
        if url.startswith("/"):
            try:
                base = get_url(self.hass, allow_external=False, allow_ip=True, prefer_external=False)
            except NoURLAvailableError:
                try:
                    base = get_url(self.hass, allow_ip=True, prefer_external=False)
                except NoURLAvailableError:
                    base = ""
            if base:
                url = f"{base.rstrip('/')}{url}"
        return url

    async def async_switch_map(self, map_name: str | None = None, map_id: int | None = None, url: str = "") -> None:
        """Switch active floor/map in HA, and only send 0x2E to the robot when a real robot_use_file URL/hex is given."""
        raw_hex = ""
        map_file = ""
        explicit_url = (url or "").strip()
        if map_name:
            cfg = self.maps_config.get(map_name)
            if cfg is None:
                raise ValueError(f"Unknown map '{map_name}'. Configured maps: {list(self.maps_config.keys())}")
            map_id = int(cfg.get("map_id", 0))
            map_file = str(cfg.get("map_file", "")).strip()
            cfg_url = str(cfg.get("url", "")).strip()
            # Guard: ignore legacy auto-generated /api/havacum/maps/<app_map>.bin URLs so 0x2E never wipes SLAM RAM
            if not explicit_url and cfg_url:
                auto_prefix = f"{MAP_URL_PREFIX}/{map_file}" if map_file else ""
                is_local_app_map = (
                    (cfg_url == auto_prefix or cfg_url.endswith(f"/{map_file}"))
                    and await self.hass.async_add_executor_job(self._is_visual_app_map, map_file)
                )
                if not is_local_app_map:
                    explicit_url = cfg_url
                else:
                    _LOGGER.debug(
                        "Skipping 0x2E for visual app_map '%s' (switching HA active floor & UI only)",
                        map_file,
                    )
            raw_hex = str(cfg.get("raw_hex", "")).strip()

        full_url = self._resolve_local_map_url(explicit_url, map_file=map_file)

        if raw_hex:
            await self.async_set_dp(DP_COMMAND_TRANS, encode_raw_hex(raw_hex))
        elif full_url and map_id is not None:
            payload_b64 = encode_use_map_0x2e(
                map_id=map_id,
                url=full_url,
                protocol_version=self.laser_protocol_version,
            )
            await self.async_set_dp(DP_COMMAND_TRANS, payload_b64)
        elif not map_name:
            raise ValueError("Either map_name or map_id with a valid robot_use_file URL must be provided")

        if map_name:
            self.active_map_name = map_name
            await self._async_save_discovered()
            self.async_set_updated_data(dict(self._dps))
            if full_url and self.floor_virtual_walls.get(map_name):
                self.hass.async_create_task(self._async_reapply_floor_walls(map_name))

    async def _async_reapply_floor_walls(self, map_name: str) -> None:
        """Re-apply per-floor virtual walls shortly after a 0x2E SLAM map load."""
        await asyncio.sleep(2.5)
        if self.active_map_name != map_name:
            return
        walls = self.floor_virtual_walls.get(map_name)
        if not walls:
            return
        try:
            parsed = [
                VirtualWall(int(w["x1"]), int(w["y1"]), int(w["x2"]), int(w["y2"]))
                for w in walls
            ]
            payload_b64 = encode_virtual_walls_0x12(parsed, protocol_version=self.laser_protocol_version)
            await self.async_set_dp(DP_COMMAND_TRANS, payload_b64)
        except Exception as err:
            _LOGGER.warning("Could not re-apply saved virtual walls for %s: %s", map_name, err)

    def _resolve_active_slam_file(self, map_name: str | None = None) -> Path | None:
        """Return the local `*_slam.bin` (.tar.gz) archive path for the active floor, if configured."""
        target_name = map_name or self.active_map_name
        if not target_name or target_name not in self.maps_config:
            return None
        cfg = self.maps_config[target_name]
        cfg_url = str(cfg.get("url", "")).strip()
        if MAP_URL_PREFIX not in cfg_url:
            return None
        fname = cfg_url.split(f"{MAP_URL_PREFIX}/", 1)[-1].split("?", 1)[0].strip()
        if not fname or Path(fname).name != fname:
            return None
        maps_dir = Path(self.hass.config.path(MAPS_DIR_NAME)).resolve()
        candidate = (maps_dir / fname).resolve()
        if not candidate.is_relative_to(maps_dir) or not candidate.is_file():
            return None
        return candidate if is_slam_tar_gz(candidate) else None

    def _resolve_active_visual_map_file(self, map_name: str | None = None) -> Path | None:
        """Return the local visual `.bin` map path for the active floor, if present."""
        target_name = map_name or self.active_map_name or next(iter(self.maps_config.keys()), None)
        maps_dir = Path(self.hass.config.path(MAPS_DIR_NAME)).resolve()
        if not maps_dir.is_dir():
            return None
        if target_name and target_name in self.maps_config:
            fname = str(self.maps_config[target_name].get("map_file", "")).strip()
            if fname:
                candidate = (maps_dir / Path(fname).name).resolve()
                if candidate.is_relative_to(maps_dir) and candidate.is_file():
                    return candidate
        return None

    async def _async_persist_slam_archive(
        self,
        *,
        zones: list[dict[str, Any]] | None = None,
        room_names: dict[int, str] | None = None,
        room_order: list[int] | None = None,
    ) -> bool:
        """Persist map edits into the active floor's local `*_slam.bin` AreaSetting JSON."""
        slam_path = await self.hass.async_add_executor_job(self._resolve_active_slam_file)
        if slam_path is None:
            return False
        try:
            updated = await self.hass.async_add_executor_job(
                lambda: update_slam_area_setting(
                    slam_path,
                    zones=zones,
                    room_names=room_names,
                    room_order=room_order,
                )
            )
            if updated:
                _LOGGER.info("Persisted AreaSetting updates into local SLAM archive %s", slam_path.name)
            return updated
        except Exception as err:
            _LOGGER.warning("Failed to persist AreaSetting into %s: %s", slam_path.name, err)
            return False

    async def async_get_interactive_map_data(self) -> dict[str, Any]:
        """Return complete floorplan metadata, clean PNG, room RLE hitmask, zones, and walls for the UI card."""
        active_map = self.active_map_name or next(iter(self.maps_config.keys()), None)
        cfg = self.maps_config.get(active_map, {}) if active_map else {}
        rooms_cfg: dict[str, int] = cfg.get("rooms", {}) if isinstance(cfg.get("rooms"), dict) else {}
        room_areas: dict[str, str] = cfg.get("room_areas", {}) if isinstance(cfg.get("room_areas"), dict) else {}
        names_by_id = {int(rid): str(rname) for rname, rid in rooms_cfg.items()}

        area_reg = ar.async_get(self.hass)
        area_icons: dict[int, tuple[str, str]] = {}
        for rid_s, area_id in room_areas.items():
            area = area_reg.async_get_area(str(area_id))
            if area is not None:
                area_icons[int(rid_s)] = (area.icon or "", str(area.id))
                names_by_id[int(rid_s)] = area.name

        def _load_sync() -> tuple[dict[str, Any] | None, str | None]:
            slam_path = self._resolve_active_slam_file(active_map)
            slam_name = slam_path.name if slam_path is not None else None
            vis_path = self._resolve_active_visual_map_file(active_map)
            if vis_path is None or vis_path.suffix.lower() != ".bin":
                return None, slam_name
            parsed = parse_tuya_map_bin(vis_path.read_bytes())
            if parsed is None:
                return None, slam_name
            meta = extract_map_metadata(parsed, room_names_override=names_by_id)
            return meta, slam_name

        meta, slam_name = await self.hass.async_add_executor_job(_load_sync)
        rooms_list: list[dict[str, Any]] = []
        base_png_b64 = ""
        width = height = 0
        ox = oy = 0.0
        coord_div = 10.0
        uses_tenths = True
        charge_px = None
        room_rle: list[int] = []

        if meta is not None:
            width = int(meta["width"])
            height = int(meta["height"])
            ox = float(meta["ox"])
            oy = float(meta["oy"])
            coord_div = float(meta["coord_div"])
            uses_tenths = bool(meta["uses_tenths"])
            charge_px = meta["charge_px"]
            room_rle = meta["room_rle"]
            base_png_b64 = base64.b64encode(meta["base_png"]).decode("ascii")
            for r in meta["rooms"]:
                rid = int(r["room_id"])
                icon, area_id = area_icons.get(rid, ("", ""))
                rooms_list.append(
                    {
                        "room_id": rid,
                        "name": r["name"],
                        "icon": icon,
                        "area_id": area_id,
                        "cx": r["cx"],
                        "cy": r["cy"],
                        "color": r["color"],
                    }
                )
        else:
            for rid, rname in sorted(names_by_id.items()):
                icon, area_id = area_icons.get(rid, ("", ""))
                rooms_list.append(
                    {
                        "room_id": rid,
                        "name": rname,
                        "icon": icon,
                        "area_id": area_id,
                        "cx": None,
                        "cy": None,
                        "color": "#70a1ff",
                    }
                )

        cleaning_rids, cleaning_names = self.get_current_cleaning_rooms()
        return {
            "entry_id": self.config_entry.entry_id,
            "device_name": self.device_name,
            "active_map": active_map,
            "maps": list(self.maps_config.keys()),
            "has_slam_file": slam_name is not None,
            "slam_filename": slam_name,
            "robot_status": str(self._dps.get(DP_STATUS, "")),
            "cleaning_room_ids": cleaning_rids,
            "cleaning_room_names": cleaning_names,
            "width": width,
            "height": height,
            "ox": ox,
            "oy": oy,
            "coord_div": coord_div,
            "uses_tenths": uses_tenths,
            "charge_px": charge_px,
            "base_png_b64": base_png_b64,
            "rooms": rooms_list,
            "room_rle": room_rle,
            "zones": self.active_restricted_zones,
            "walls": self.active_virtual_walls,
        }

    async def async_set_restricted_zones(self, zones: list[dict[str, Any]]) -> None:
        """Send restricted (no-go / no-mop) zones to the robot locally via DP 15 (0x38) and persist in SLAM archive."""
        parsed: list[RestrictedZone] = []
        for z in zones:
            mode_val = z.get("mode", "no_go")
            mode = ZONE_MODE_BY_NAME[mode_val] if isinstance(mode_val, str) else int(mode_val)
            name = str(z.get("name", ""))
            if "points" in z:
                pts = [(int(p[0]), int(p[1])) for p in z["points"]]
                parsed.append(RestrictedZone(points=pts, mode=mode, name=name))
            else:
                parsed.append(
                    RestrictedZone.from_rect(
                        int(z["x1"]),
                        int(z["y1"]),
                        int(z["x2"]),
                        int(z["y2"]),
                        mode=mode,
                        name=name,
                    )
                )
        payload_b64 = encode_virtual_areas_0x38(parsed, protocol_version=self.laser_protocol_version)
        await self.async_set_dp(DP_COMMAND_TRANS, payload_b64)
        serialized = [
            {"name": z.name, "mode": z.mode, "points": [list(p) for p in z.points]}
            for z in parsed
        ]
        self.active_restricted_zones = serialized
        await self._async_save_discovered()
        await self._async_persist_slam_archive(zones=serialized)
        self.async_set_updated_data(dict(self._dps))

    async def async_set_virtual_walls(self, walls: list[dict[str, Any]]) -> None:
        """Send virtual barrier lines to the robot locally via DP 15 (0x12) and persist per floor."""
        parsed = [
            VirtualWall(int(w["x1"]), int(w["y1"]), int(w["x2"]), int(w["y2"]))
            for w in walls
        ]
        payload_b64 = encode_virtual_walls_0x12(parsed, protocol_version=self.laser_protocol_version)
        await self.async_set_dp(DP_COMMAND_TRANS, payload_b64)
        serialized = [{"x1": w.x1, "y1": w.y1, "x2": w.x2, "y2": w.y2} for w in parsed]
        self.active_virtual_walls = serialized
        if self.active_map_name:
            self.floor_virtual_walls[self.active_map_name] = serialized
        await self._async_save_discovered()
        self.async_set_updated_data(dict(self._dps))

    async def async_split_room(self, room: str | int, x1: int, y1: int, x2: int, y2: int) -> None:
        """Split a room along a line (x1, y1)-(x2, y2) locally via DP 15 (0x1C)."""
        rid = self.resolve_room_ids([room])[0]
        payload_b64 = encode_partition_division_0x1c(
            rid, x1, y1, x2, y2, protocol_version=self.laser_protocol_version
        )
        await self.async_set_dp(DP_COMMAND_TRANS, payload_b64)

    async def async_merge_rooms(self, room_1: str | int, room_2: str | int) -> None:
        """Merge two adjacent rooms locally via DP 15 (0x1E)."""
        rid1, rid2 = self.resolve_room_ids([room_1, room_2])
        payload_b64 = encode_partition_merge_0x1e(
            rid1, rid2, protocol_version=self.laser_protocol_version
        )
        await self.async_set_dp(DP_COMMAND_TRANS, payload_b64)

    async def async_rename_rooms(self, rooms: dict[str | int, str]) -> None:
        """Rename one or more rooms on the robot locally via DP 15 (0x24)."""
        resolved: dict[int, str] = {}
        for k, name in rooms.items():
            rid = self.resolve_room_ids([k])[0]
            resolved[rid] = str(name)
        payload_b64 = encode_set_room_name_0x24(
            resolved, protocol_version=self.laser_protocol_version
        )
        await self.async_set_dp(DP_COMMAND_TRANS, payload_b64)
        self.discovered_room_names.update(resolved)
        self.discovered_room_ids = sorted(set(self.discovered_room_ids) | set(resolved.keys()))
        await self._async_save_discovered()
        await self._async_persist_slam_archive(room_names=resolved)

    async def async_set_room_order(self, rooms: list[str | int]) -> None:
        """Set cleaning sequence order locally via DP 15 (0x26) and persist in SLAM archive."""
        rids = self.resolve_room_ids(rooms)
        payload_b64 = encode_room_order_0x26(rids, protocol_version=self.laser_protocol_version)
        await self.async_set_dp(DP_COMMAND_TRANS, payload_b64)
        await self._async_persist_slam_archive(room_order=rids)

    async def async_send_raw_command(self, hex_payload: str) -> None:
        """Send an arbitrary hex frame directly to DP 15 (command_trans)."""
        payload_b64 = encode_raw_hex(hex_payload)
        await self.async_set_dp(DP_COMMAND_TRANS, payload_b64)
