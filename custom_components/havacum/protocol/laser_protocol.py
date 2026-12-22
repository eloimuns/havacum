"""Tuya Laser Robot Vacuum binary protocol (DP 15 / command_trans) encoder & decoder.

Supports Tuya Ray/Laser sweeper command framing:
  - Protocol v0: [0xAA] [0x00] [len_1B] [cmd_1B] [data...] [checksum_1B]
  - Protocol v1: [0xAA] [0x01] [len_4B_BE] [cmd_1B] [data...] [checksum_1B]

Where:
  - len = 1 (cmd) + len(data)
  - checksum = sum(cmd + data) & 0xFF

Note: Exact payload formats for room clean (0x14 / 0x15) and multi-map switch (0x2e)
will be verified against live captures from the Conga 9590 Spin Revolution (h381v50_1).
"""
from __future__ import annotations

import base64
import struct
from dataclasses import dataclass

FRAME_HEADER = 0xAA
ACK_HEADER = 0xAB

# Confirmed Conga 9590 Spin Revolution (h381v50_1) command_trans opcodes
CMD_VIRTUAL_WALL = 0x12
CMD_VIRTUAL_WALL_REPLY = 0x13
CMD_ROOM_CLEAN = 0x14
CMD_ROOM_CLEAN_REPLY = 0x15
CMD_PARTITION_DIVISION = 0x1C
CMD_PARTITION_DIVISION_REPLY = 0x1D
CMD_PARTITION_MERGE = 0x1E
CMD_PARTITION_MERGE_REPLY = 0x1F
CMD_ROOM_PROPERTY = 0x22
CMD_SET_ROOM_NAME = 0x24
CMD_SET_ROOM_NAME_REPLY = 0x25
CMD_ROOM_ORDER = 0x26
CMD_ROOM_ORDER_REPLY = 0x27
CMD_SAVE_MAP = 0x2A
CMD_SAVE_MAP_REPLY = 0x2B
CMD_USE_MAP = 0x2E
CMD_USE_MAP_REPLY = 0x2F
CMD_VIRTUAL_AREA = 0x38
CMD_VIRTUAL_AREA_REPLY = 0x39
CMD_ZONE_CLEAN = 0x3A
CMD_CUSTOM_ROOM_CLEAN = 0x58
CMD_CUSTOM_ROOM_CLEAN_REPLY = 0x59

# Restricted zone modes (to be confirmed against Conga 9590 capture)
ZONE_MODE_NO_GO = 0      # Avoid completely (sweep & mop)
ZONE_MODE_NO_SWEEP = 1   # Sweep forbidden
ZONE_MODE_NO_MOP = 2     # Mop forbidden (sweep allowed)


@dataclass(frozen=True)
class VirtualWall:
    """Straight virtual barrier line in map coordinates."""

    x1: int
    y1: int
    x2: int
    y2: int


@dataclass(frozen=True)
class RestrictedZone:
    """Rectangular or polygonal restricted zone (no-go / no-mop) in map coordinates."""

    points: list[tuple[int, int]]
    mode: int = ZONE_MODE_NO_GO
    name: str = ""

    @classmethod
    def from_rect(
        cls,
        x1: int,
        y1: int,
        x2: int,
        y2: int,
        *,
        mode: int = ZONE_MODE_NO_GO,
        name: str = "",
    ) -> RestrictedZone:
        return cls(
            points=[(x1, y1), (x2, y1), (x2, y2), (x1, y2)],
            mode=mode,
            name=name,
        )


@dataclass(frozen=True)
class CommandTransFrame:
    """Decoded Tuya command_trans binary frame."""

    protocol_version: int
    cmd: int
    data: bytes
    checksum: int
    checksum_valid: bool
    raw: bytes

    @property
    def hex(self) -> str:
        return self.raw.hex()

    @property
    def ascii_strings(self) -> list[str]:
        """Extract printable ASCII runs (>= 4 chars), helpful for URLs or room labels."""
        found: list[str] = []
        buf: list[str] = []
        for b in self.data:
            if 32 <= b < 127:
                buf.append(chr(b))
            else:
                if len(buf) >= 4:
                    found.append("".join(buf))
                buf = []
        if len(buf) >= 4:
            found.append("".join(buf))
        return found


def calc_checksum(cmd: int, data: bytes) -> int:
    """Compute Tuya laser protocol 8-bit sum checksum over cmd + data."""
    return (cmd + sum(data)) & 0xFF


def build_frame(cmd: int, data: bytes, protocol_version: int = 1) -> bytes:
    """Build a raw binary frame for DP 15 (command_trans)."""
    body = bytes([cmd]) + data
    chk = calc_checksum(cmd, data)
    if protocol_version == 0:
        if len(body) > 255:
            raise ValueError("Protocol v0 frames support at most 255 body bytes")
        return bytes([FRAME_HEADER, 0x00, len(body)]) + body + bytes([chk])
    if protocol_version == 1:
        return bytes([FRAME_HEADER, 0x01]) + struct.pack(">I", len(body)) + body + bytes([chk])
    raise ValueError(f"Unsupported laser protocol version: {protocol_version}")


def frame_to_base64(frame: bytes) -> str:
    return base64.b64encode(frame).decode("ascii")


def encode_raw_hex(hex_str: str) -> str:
    """Convert a hex string (spaces allowed) into base64 for Tuya raw DP 15."""
    cleaned = hex_str.replace(" ", "").replace("0x", "").strip()
    return frame_to_base64(bytes.fromhex(cleaned))


def encode_room_clean_0x14(
    room_ids: list[int],
    clean_times: int = 1,
    protocol_version: int = 1,
) -> str:
    """Encode selective room clean (0x14) payload as base64 for DP 15.

    Standard Tuya Laser format:
      data = [clean_times (1B)] [room_count (1B)] [room_id_1 (1B)] ... [room_id_n (1B)]
    """
    if not room_ids:
        raise ValueError("At least one room_id is required")
    if not 1 <= clean_times <= 3:
        raise ValueError("clean_times must be between 1 and 3")
    for rid in room_ids:
        if not 0 <= rid <= 255:
            raise ValueError(f"Invalid room_id {rid}: must be 0..255")

    data = bytes([clean_times, len(room_ids), *room_ids])
    return frame_to_base64(build_frame(CMD_ROOM_CLEAN, data, protocol_version=protocol_version))


def encode_room_clean_0x58(
    room_ids: list[int],
    *,
    clean_times: int = 1,
    suction: int = 2,
    water_level: int = 0,
    auto_boost: bool = False,
    mop_enable: bool | None = None,
    protocol_version: int = 1,
) -> str:
    """Encode Conga 9590 / h381v50 selective room clean with per-task settings (0x58).

    Verified byte-for-byte against live Conga 9590 Spin Revolution (0x59 reply) captures:
      data = [0x01] [room_count] [room_id_1 ... room_id_n]
             [0x01] [clean_times] [suction] [water_level] [auto_boost] [mop_enable]

    Levels:
      - clean_times: 1 (x1) or 2 (twice x2)
      - suction:     0=close, 1=gentle, 2=normal, 3=strong, 4=max
      - water_level: 0=close, 1=low, 2=middle, 3=high
      - auto_boost:  0=off, 1=on (carpet boost / DP 45)
      - mop_enable:  0=sweep only (DP 104 false), 1=mop active (DP 104 true)
    """
    if not room_ids:
        raise ValueError("At least one room_id is required")
    if not 1 <= clean_times <= 3:
        raise ValueError("clean_times must be between 1 and 3")
    for rid in room_ids:
        if not 0 <= rid <= 255:
            raise ValueError(f"Invalid room_id {rid}: must be 0..255")

    mop_flag = (water_level > 0) if mop_enable is None else bool(mop_enable)
    data = bytes(
        [
            0x01,
            len(room_ids),
            *room_ids,
            0x01,
            clean_times & 0xFF,
            suction & 0xFF,
            water_level & 0xFF,
            1 if auto_boost else 0,
            1 if mop_flag else 0,
        ]
    )
    return frame_to_base64(build_frame(CMD_CUSTOM_ROOM_CLEAN, data, protocol_version=protocol_version))


def decode_room_clean_0x59(frame: CommandTransFrame) -> dict[str, object] | None:
    """Decode a 0x58/0x59 room clean frame into human-readable fields."""
    if frame.cmd not in (CMD_CUSTOM_ROOM_CLEAN, CMD_CUSTOM_ROOM_CLEAN_REPLY):
        return None
    d = frame.data
    if len(d) < 8:
        return None
    subver = d[0]
    count = d[1]
    if len(d) < 2 + count + 6:
        return None
    rooms = list(d[2 : 2 + count])
    tail = d[2 + count : 2 + count + 6]
    return {
        "subversion": subver,
        "room_ids": rooms,
        "mode_flag": tail[0],
        "clean_times": tail[1],
        "suction": tail[2],
        "water_level": tail[3],
        "auto_boost": bool(tail[4]),
        "mop_enable": bool(tail[5]),
    }


def encode_use_map_0x2e(
    map_id: int,
    url: str = "",
    protocol_version: int = 1,
) -> str:
    """Encode multi-map switch (0x2e) payload as base64 for DP 15.

    Exact official Tuya Laser format (@ray-js/robot-protocol encodeUseMap0x2e):
      [0xAB] [0x00] [len_4B_BE] [0x2E] [map_id (4B BE)] [url_len (4B BE)] [url_utf8...] [chk]
    """
    url_bytes = url.encode("utf-8")
    data = struct.pack(">II", int(map_id), len(url_bytes)) + url_bytes
    body = bytes([CMD_USE_MAP]) + data
    chk = calc_checksum(CMD_USE_MAP, data)
    frame = bytes([ACK_HEADER, 0x00]) + struct.pack(">I", len(body)) + body + bytes([chk])
    return frame_to_base64(frame)


def decode_virtual_walls_0x13(frame: CommandTransFrame) -> list[VirtualWall] | None:
    """Decode robot virtual wall report (0x12/0x13) into VirtualWall objects."""
    if frame.cmd not in (CMD_VIRTUAL_WALL, CMD_VIRTUAL_WALL_REPLY):
        return None
    if not frame.data:
        return []
    count = frame.data[0]
    walls: list[VirtualWall] = []
    offset = 1
    for _ in range(count):
        if offset + 8 > len(frame.data):
            break
        x1, y1, x2, y2 = struct.unpack(">hhhh", frame.data[offset : offset + 8])
        walls.append(VirtualWall(x1=x1, y1=y1, x2=x2, y2=y2))
        offset += 8
    return walls


def decode_virtual_areas_0x39(frame: CommandTransFrame) -> list[RestrictedZone] | None:
    """Decode robot restricted zone report (0x38/0x39) into RestrictedZone objects."""
    if frame.cmd not in (CMD_VIRTUAL_AREA, CMD_VIRTUAL_AREA_REPLY):
        return None
    d = frame.data
    if len(d) < 2:
        return []
    area_ver = d[0]
    count = d[1]
    zones: list[RestrictedZone] = []
    offset = 2
    for _ in range(count):
        if offset + 2 > len(d):
            break
        mode = d[offset]
        offset += 1
        if area_ver >= 2:
            # v2 has an extra polygon_type byte before vertex count
            offset += 1
        if offset >= len(d):
            break
        num_pts = d[offset]
        offset += 1
        pts: list[tuple[int, int]] = []
        for _ in range(num_pts):
            if offset + 4 > len(d):
                break
            x, y = struct.unpack(">hh", d[offset : offset + 4])
            pts.append((x, y))
            offset += 4
        name = ""
        if area_ver >= 1 and offset + 20 <= len(d):
            name_len = min(d[offset], 19)
            name = d[offset + 1 : offset + 1 + name_len].decode("utf-8", errors="replace")
            offset += 20
        zones.append(RestrictedZone(points=pts, mode=mode, name=name))
    return zones


def encode_virtual_walls_0x12(
    walls: list[VirtualWall],
    protocol_version: int = 1,
) -> str:
    """Encode virtual barrier walls (0x12) payload as base64 for DP 15.

    Empty list clears all virtual walls on the active map.
    """
    buf = bytearray([len(walls)])
    for wall in walls:
        buf.extend(struct.pack(">hhhh", wall.x1, wall.y1, wall.x2, wall.y2))
    return frame_to_base64(build_frame(CMD_VIRTUAL_WALL, bytes(buf), protocol_version=protocol_version))


def encode_virtual_areas_0x38(
    zones: list[RestrictedZone],
    *,
    protocol_version: int = 1,
    area_protocol_version: int = 1,
) -> str:
    """Encode restricted zones / no-go / no-mop areas (0x38) as base64 for DP 15.

    Empty list clears all restricted zones on the active map.
    Note: Exact byte order/padding will be verified against live Conga 9590 captures.
    """
    buf = bytearray([area_protocol_version, len(zones)])
    for zone in zones:
        if len(zone.points) < 3:
            raise ValueError("A restricted zone must have at least 3 vertices")
        buf.append(zone.mode & 0xFF)
        buf.append(len(zone.points) & 0xFF)
        for x, y in zone.points:
            buf.extend(struct.pack(">hh", int(x), int(y)))
        if area_protocol_version >= 1:
            name_bytes = zone.name.encode("utf-8")[:19]
            buf.append(len(name_bytes))
            buf.extend(name_bytes.ljust(19, b"\x00"))
    return frame_to_base64(build_frame(CMD_VIRTUAL_AREA, bytes(buf), protocol_version=protocol_version))


def encode_partition_division_0x1c(
    room_id: int,
    x1: int,
    y1: int,
    x2: int,
    y2: int,
    protocol_version: int = 1,
) -> str:
    """Encode split room (0x1C) along a line (x1, y1)-(x2, y2) in map coordinates."""
    if not 0 <= room_id <= 255:
        raise ValueError(f"Invalid room_id {room_id}: must be 0..255")
    data = bytes([room_id]) + struct.pack(">hhhh", int(x1), int(y1), int(x2), int(y2))
    return frame_to_base64(build_frame(CMD_PARTITION_DIVISION, data, protocol_version=protocol_version))


def encode_partition_merge_0x1e(
    room_id_1: int,
    room_id_2: int,
    protocol_version: int = 1,
) -> str:
    """Encode merge two adjacent rooms (0x1E)."""
    for rid in (room_id_1, room_id_2):
        if not 0 <= rid <= 255:
            raise ValueError(f"Invalid room_id {rid}: must be 0..255")
    data = bytes([room_id_1, room_id_2])
    return frame_to_base64(build_frame(CMD_PARTITION_MERGE, data, protocol_version=protocol_version))


def encode_set_room_name_0x24(
    rooms: dict[int, str],
    protocol_version: int = 1,
) -> str:
    """Encode rename rooms (0x24): {room_id: name} -> [count][rid, len, name(19B padded)]..."""
    if not rooms:
        raise ValueError("At least one room_id -> name mapping is required")
    buf = bytearray([len(rooms)])
    for rid, name in rooms.items():
        if not 0 <= int(rid) <= 255:
            raise ValueError(f"Invalid room_id {rid}: must be 0..255")
        name_bytes = str(name).encode("utf-8")[:19]
        buf.append(int(rid))
        buf.append(len(name_bytes))
        buf.extend(name_bytes.ljust(19, b"\x00"))
    return frame_to_base64(build_frame(CMD_SET_ROOM_NAME, bytes(buf), protocol_version=protocol_version))


def decode_room_names_0x25(frame: CommandTransFrame) -> dict[int, str] | None:
    """Decode room name report (0x24/0x25) into {room_id: name}."""
    if frame.cmd not in (CMD_SET_ROOM_NAME, CMD_SET_ROOM_NAME_REPLY):
        return None
    d = frame.data
    if not d:
        return {}
    count = d[0]
    result: dict[int, str] = {}
    offset = 1
    for _ in range(count):
        if offset + 21 > len(d):
            break
        rid = d[offset]
        name_len = min(d[offset + 1], 19)
        name = d[offset + 2 : offset + 2 + name_len].decode("utf-8", errors="replace")
        result[rid] = name
        offset += 21
    return result


def encode_room_order_0x26(
    room_ids: list[int],
    protocol_version: int = 1,
) -> str:
    """Encode preferred room cleaning sequence (0x26)."""
    if not room_ids:
        raise ValueError("At least one room_id is required")
    for rid in room_ids:
        if not 0 <= rid <= 255:
            raise ValueError(f"Invalid room_id {rid}: must be 0..255")
    data = bytes([len(room_ids), *room_ids])
    return frame_to_base64(build_frame(CMD_ROOM_ORDER, data, protocol_version=protocol_version))


def decode_command_trans(payload: str | bytes) -> CommandTransFrame | None:
    """Decode a base64 string or raw bytes from DP 15 into a CommandTransFrame."""
    if isinstance(payload, str):
        try:
            raw = base64.b64decode(payload, validate=True)
        except Exception:
            return None
    else:
        raw = payload

    if len(raw) < 5 or raw[0] not in (FRAME_HEADER, ACK_HEADER):
        return None

    is_ack = raw[0] == ACK_HEADER
    version = raw[1]
    if is_ack:
        # Robot ACK frame: [0xAB] [0x00] [len_4B_BE] [cmd] [data...] [checksum]
        if len(raw) < 8:
            return None
        length = struct.unpack(">I", raw[2:6])[0]
        if len(raw) < 6 + length + 1:
            return None
        cmd = raw[6]
        data = raw[7 : 6 + length]
        checksum = raw[6 + length]
    elif version == 0:
        length = raw[2]
        if len(raw) < 3 + length + 1:
            return None
        cmd = raw[3]
        data = raw[4 : 3 + length]
        checksum = raw[3 + length]
    elif version == 1:
        if len(raw) < 8:
            return None
        length = struct.unpack(">I", raw[2:6])[0]
        if len(raw) < 6 + length + 1:
            return None
        cmd = raw[6]
        data = raw[7 : 6 + length]
        checksum = raw[6 + length]
    else:
        return None

    expected = calc_checksum(cmd, data)
    return CommandTransFrame(
        protocol_version=version,
        cmd=cmd,
        data=data,
        checksum=checksum,
        checksum_valid=(checksum == expected),
        raw=raw,
    )
