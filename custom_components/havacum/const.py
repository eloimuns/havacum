"""Constants and verified official Data Point (DP) mappings for Conga 9590 Spin Revolution (fgp7cc / h381v50_1)."""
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

# Official verified Tuya Data Points (DPs) from Conga 9590 Spin Revolution (modelId fgp7cc)
DP_POWER_GO = "1"               # bool: start/stop cleaning
DP_PAUSE = "2"                  # bool: pause/resume
DP_SWITCH_CHARGE = "3"          # bool: return to dock
DP_MODE = "4"                   # enum: smart, zone, pose, select_room, game, manual
DP_STATUS = "5"                 # enum: standby, smart, zone_clean, paused, goto_charge, charging, charge_done, ...
DP_CLEAN_TIME = "6"             # int: current cleaning time (minutes)
DP_CLEAN_AREA = "7"             # int: current cleaning area (m²)
DP_BATTERY = "8"                # int: battery percentage (0-100)
DP_SUCTION = "9"                # enum: close, gentle, normal, strong, max
DP_CISTERN = "10"               # enum: close, low, middle, high
DP_SEEK = "11"                  # bool: locate robot (beep)
DP_DIRECTION = "12"             # enum: forward, backward, turn_left, turn_right, stop, exit
DP_MAP_RESET = "13"             # bool
DP_PATH_DATA = "14"             # raw
DP_COMMAND_TRANS = "15"         # raw (base64): laser protocol tunnel
DP_REQUEST = "16"               # enum: get_map, get_path, get_both
DP_EDGE_BRUSH_LIFE = "17"       # int: remaining minutes
DP_ROLL_BRUSH_LIFE = "19"       # int: remaining minutes
DP_FILTER_LIFE = "21"           # int: remaining minutes
DP_MOP_LIFE = "23"              # int: remaining minutes (rag_life)
DP_DO_NOT_DISTURB = "25"        # bool
DP_VOLUME = "26"                # int: 0-100
DP_BREAK_CLEAN = "27"           # bool: resume after recharge
DP_FAULT = "28"                 # bitmap int: fault flags
DP_CLEAN_AREA_TOTAL = "29"      # int: lifetime area (m²)
DP_CLEAN_COUNT_TOTAL = "30"     # int: lifetime cleanings
DP_CLEAN_TIME_TOTAL = "31"      # int: lifetime minutes
DP_DUST_COLLECTION_NUM = "37"   # int: auto-empty frequency
DP_DUST_COLLECTION_SW = "38"    # bool: trigger/enable dust collection
DP_CUSTOMIZE_MODE = "39"        # bool: customize_mode_switch
DP_MOP_STATE = "40"             # enum: none, installed
DP_WORK_MODE = "41"             # enum: both_work, only_sweep, only_mop
DP_CARPET_PREFER = "44"         # enum: adaptive, evade, ignore
DP_AUTO_BOOST = "45"            # bool: carpet suction boost
DP_CHILD_LOCK = "47"            # bool: child_lock
DP_SELF_CLEAN = "49"            # bool: mop washing station self-clean
DP_DRYING = "50"                # bool: mop drying
DP_SELF_CLEAN_FREQ = "51"       # int: mop wash frequency
DP_SELF_CLEAN_STRENGTH = "52"   # enum: fast, daily, depth
DP_LAND_STRENGTH = "53"         # enum: slow, normal, fast
DP_Y_MOP = "104"                # bool: y_mop_switch
DP_CLEANING_WAY = "105"         # enum: auto, clean_thoroughly, acrubbing, border, espiral, espiral_cuadrada
DP_SOUND_SWITCH = "108"         # bool: voice/sound enable
DP_QUICK_MAP = "109"            # bool: quick_map
DP_MAP_STATUS = "120"           # enum: map_unstable, twice_cleaning_unfinished, allow_play

# Verified enum lists from Conga 9590 official schema
SUCTION_MODES: list[str] = ["close", "gentle", "normal", "strong", "max"]
WATER_LEVELS: list[str] = ["close", "low", "middle", "high"]
WORK_MODES: list[str] = ["both_work", "only_sweep", "only_mop"]
CARPET_MODES: list[str] = ["evade", "adaptive", "ignore"]
CLEANING_WAYS: list[str] = [
    "auto",
    "clean_thoroughly",
    "acrubbing",
    "border",
    "espiral",
    "espiral_cuadrada",
]
SELF_CLEAN_STRENGTHS: list[str] = ["fast", "daily", "depth"]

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
    "cleaning_to_continue": "cleaning",
    "spot_clean": "cleaning",
    "goto_pos": "cleaning",
    "pos_arrived": "idle",
    "pos_unarrive": "idle",
    "paused": "paused",
    "pause": "paused",
    "goto_charge": "returning",
    "chargego": "returning",
    "returning": "returning",
    "charging": "docked",
    "charging_to_continue": "docked",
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

# Official Conga 9590 DP 28 fault bitmap labels (bit index -> code)
FAULT_LABELS: list[str] = [
    "low_power",
    "poweroff",
    "wheel_trap",
    "cannot_upgrade",
    "collision_stuck",
    "dust_station_full",
    "tile_error",
    "lidar_speed_err",
    "lidar_cover",
    "lidar_point_err",
    "front_wall_dirty",
    "psd_dirty",
    "middle_sweep",
    "side_sweep",
    "fan_speed",
    "dustbox_out",
    "dustbox_full",
    "no_dust_box",
    "dustbox_fullout",
    "trapped",
    "pick_up",
    "no_dust_water_box",
    "water_box_empty",
    "forbid_area",
    "land_check",
    "findcharge_fail",
    "battery_err",
    "kit_wheel",
    "kit_lidar",
    "kit_water_pump",
]


def decode_fault_bitmap(raw: int) -> list[str]:
    """Decode a Tuya DP 28 fault bitmap integer into human-readable fault keys."""
    if not isinstance(raw, int) or raw <= 0:
        return []
    return [
        FAULT_LABELS[bit] if bit < len(FAULT_LABELS) else f"bit_{bit}"
        for bit in range(32)
        if raw & (1 << bit)
    ]


# Storage / Local HTTP Map Server
STORAGE_KEY = f"{DOMAIN}.maps"
STORAGE_VERSION = 1
MAP_URL_PREFIX = f"/api/{DOMAIN}/maps"
