"""Constants and Data Point (DP) mappings for HA Vacuum (Conga 9590 / Tuya Local Laser)."""
from __future__ import annotations

DOMAIN = "havacum"
DEFAULT_NAME = "Conga 9590"
DEFAULT_PORT = 6668
DEFAULT_PROTOCOL_VERSION = "3.3"

# Config / Options keys
CONF_DEVICE_ID = "device_id"
CONF_LOCAL_KEY = "local_key"
CONF_PROTOCOL_VERSION = "protocol_version"
CONF_MAPS = "maps"
CONF_ROOMS = "rooms"
CONF_PROTOCOL_SUBVERSION = "laser_protocol_version"

# Confirmed Tuya Data Points (DPs) from Conga 9590 Spin Revolution (h381v50_1 / v3.3)
DP_POWER_GO = "1"             # bool: start/stop cleaning
DP_PAUSE = "2"                # bool: pause/resume
DP_SWITCH_CHARGE = "3"        # bool: return to dock
DP_MODE = "4"                 # enum: smart, select_room, zone, pose, part, chargego
DP_STATUS = "5"               # enum: standby, smart, mapping, paused, goto_charge, charging, charge_done, ...
DP_CLEAN_TIME = "6"           # int: current cleaning time (minutes)
DP_CLEAN_AREA = "7"           # int: current cleaning area (m²)
DP_BATTERY = "8"              # int: battery percentage (0-100)
DP_SUCTION = "9"              # enum: closed, gentle, normal, strong, max (to be verified in live capture)
DP_CISTERN = "10"             # enum: closed, low, middle, high (to be verified in live capture)
DP_COMMAND_TRANS = "15"       # raw (base64): laser protocol tunnel (rooms, zones, multi-map)
DP_REQUEST = "16"             # enum: get_map, get_path, get_both
DP_EDGE_BRUSH_LIFE = "17"     # int: remaining minutes
DP_ROLL_BRUSH_LIFE = "19"     # int: remaining minutes
DP_FILTER_LIFE = "21"         # int: remaining minutes
DP_MOP_LIFE = "23"            # int: remaining minutes
DP_DO_NOT_DISTURB = "25"      # bool
DP_VOLUME = "26"              # int: 0-100
DP_BREAK_CLEAN = "27"         # bool: resume after recharge
DP_FAULT = "28"               # bitmap int: fault flags
DP_DUST_COLLECTION_NUM = "29" # int
DP_DUST_COLLECTION_SW = "30"  # int/bool
DP_CLEAN_TIMES = "37"         # int: cleaning passes (1-2)
DP_CHILD_LOCK = "38"          # bool
DP_MOP_STATE = "40"           # enum: installed, none
DP_WORK_MODE = "41"           # enum: both_work, only_sweep, only_mop (to be verified in live capture)
DP_CARPET_PREFER = "44"       # enum: evade, adaptive, ignore (to be verified in live capture)
DP_AUTO_BOOST = "45"          # bool: carpet suction boost
DP_Y_MOP = "47"               # bool: Y-shaped mopping pattern
DP_CLEAN_ROUTE = "53"         # enum: normal, deep, quick
DP_MAP_STATUS = "120"         # enum: map_unstable, ...

# Confirmed enum options from live Conga 9590 Spin Revolution capture
SUCTION_MODES: list[str] = ["close", "gentle", "normal", "strong", "max"]
WATER_LEVELS: list[str] = ["close", "low", "middle", "high"]
WORK_MODES: list[str] = ["both_work", "only_sweep", "only_mop"]
CARPET_MODES: list[str] = ["evade", "adaptive", "ignore"]
CLEAN_MODES: list[str] = ["smart", "select_room", "zone", "pose", "chargego"]

# Numeric level tables used inside Conga 9590 DP 15 opcode 0x58/0x59
SUCTION_TO_INT: dict[str, int] = {
    "close": 0,
    "gentle": 1,
    "normal": 2,
    "strong": 3,
    "max": 4,
}
WATER_TO_INT: dict[str, int] = {
    "close": 0,
    "low": 1,
    "middle": 2,
    "high": 3,
}

# Mapping from Tuya DP 5 (status) strings to normalized vacuum activity names
STATUS_TO_ACTIVITY: dict[str, str] = {
    "standby": "idle",
    "sleep": "idle",
    "idle": "idle",
    "smart": "cleaning",
    "cleaning": "cleaning",
    "mapping": "cleaning",
    "zone_clean": "cleaning",
    "part_clean": "cleaning",
    "select_room": "cleaning",
    "select_room_clean": "cleaning",
    "spot_clean": "cleaning",
    "goto_pos": "cleaning",
    "pos_arrived": "idle",
    "paused": "paused",
    "pause": "paused",
    "goto_charge": "returning",
    "chargego": "returning",
    "returning": "returning",
    "charging": "docked",
    "charge_done": "docked",
    "docked": "docked",
    "collecting_dust": "docked",
    "washing_mop": "docked",
    "drying_mop": "docked",
    "fault": "error",
    "error": "error",
}

# Service names
SERVICE_CLEAN_ROOMS = "clean_rooms"
SERVICE_SWITCH_MAP = "switch_map"
SERVICE_SET_RESTRICTED_ZONES = "set_restricted_zones"
SERVICE_SET_VIRTUAL_WALLS = "set_virtual_walls"
SERVICE_SPLIT_ROOM = "split_room"
SERVICE_MERGE_ROOMS = "merge_rooms"
SERVICE_RENAME_ROOMS = "rename_rooms"
SERVICE_SET_ROOM_ORDER = "set_room_order"
SERVICE_SEND_RAW_COMMAND = "send_raw_command"

# Storage / Local HTTP Map Server
STORAGE_KEY = f"{DOMAIN}.maps"
STORAGE_VERSION = 1
MAP_URL_PREFIX = f"/api/{DOMAIN}/maps"
