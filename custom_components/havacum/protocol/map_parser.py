"""Pure-Python Tuya Laser Vacuum .bin map parser & PNG renderer (zero external deps).

Parses Tuya v1/v2/v3 LZ4-compressed binary floor maps (extracting pixel grid,
room IDs, UTF-8 room names, and charger coordinates) and renders clean PNG images
with optional red restricted-zone (0x39) and virtual-wall (0x13) overlays.
"""
from __future__ import annotations

import struct
import zlib
from dataclasses import dataclass
from typing import Any

# Distinct pleasant pastel room colors (R, G, B)
ROOM_PALETTE: list[tuple[int, int, int]] = [
    (112, 161, 255),  # blue
    (123, 237, 159),  # mint
    (255, 165, 2),    # amber
    (255, 107, 129),  # coral
    (162, 155, 254),  # lavender
    (46, 213, 115),   # green
    (255, 190, 118),  # peach
    (116, 185, 255),  # sky
    (253, 121, 168),  # pink
    (85, 239, 196),   # teal
    (255, 234, 167),  # sand
    (129, 236, 236),  # cyan
]

COLOR_BG = (24, 28, 36)
COLOR_WALL = (220, 226, 235)
COLOR_FLOOR = (72, 84, 102)
COLOR_CHARGER = (46, 213, 115)
COLOR_NO_GO = (235, 59, 90)
COLOR_NO_MOP = (250, 130, 49)
COLOR_VWALL = (255, 71, 87)


@dataclass
class ParsedMapRoom:
    room_id: int
    name: str
    order: int = 0


@dataclass
class ParsedTuyaMap:
    version: int
    map_id: int
    width: int
    height: int
    origin_x: int
    origin_y: int
    resolution: int
    charge_x: int
    charge_y: int
    pixels: bytes
    rooms: list[ParsedMapRoom]


def lz4_decompress_block(src: bytes, max_output: int = 4 * 1024 * 1024) -> bytes:
    """Pure-Python LZ4 raw block decompressor (compatible with Tuya map payloads)."""
    out = bytearray()
    i = 0
    n = len(src)
    while i < n:
        token = src[i]
        i += 1
        lit_len = token >> 4
        if lit_len == 15:
            while i < n:
                b = src[i]
                i += 1
                lit_len += b
                if b != 255:
                    break
        if lit_len:
            out.extend(src[i : i + lit_len])
            i += lit_len
        if i >= n:
            break
        if i + 2 > n:
            break
        offset = src[i] | (src[i + 1] << 8)
        i += 2
        if offset == 0 or offset > len(out):
            break
        match_len = (token & 0x0F) + 4
        if (token & 0x0F) == 15:
            while i < n:
                b = src[i]
                i += 1
                match_len += b
                if b != 255:
                    break
        start = len(out) - offset
        for k in range(match_len):
            out.append(out[start + (k % offset)])
        if len(out) > max_output:
            break
    return bytes(out)


def parse_tuya_map_rooms(tail: bytes) -> list[ParsedMapRoom]:
    """Parse room metadata table appended after pixel grid in Tuya v1/v2/v3 maps."""
    if len(tail) < 2:
        return []
    count = tail[1]
    rooms: list[ParsedMapRoom] = []
    pos = 2
    for _ in range(count):
        if pos + 47 > len(tail):
            break
        room_id = (tail[pos] << 8) | tail[pos + 1]
        order = (tail[pos + 2] << 8) | tail[pos + 3]
        name_len = min(tail[pos + 26], 19)
        name = tail[pos + 27 : pos + 27 + name_len].decode("utf-8", errors="replace").strip("\x00")
        vert_count = tail[pos + 46]
        rooms.append(ParsedMapRoom(room_id=room_id, name=name or f"Habitación {room_id}", order=order))
        pos += 47 + vert_count * 4
    return rooms


def parse_tuya_map_bin(raw: bytes) -> ParsedTuyaMap | None:
    """Parse a Tuya laser vacuum .bin floor map file."""
    if len(raw) < 24:
        return None
    version = raw[0]
    header_len = 26 if version == 3 else 24
    if len(raw) < header_len:
        return None

    map_id = struct.unpack(">H", raw[1:3])[0]
    width, height = struct.unpack(">HH", raw[4:8])
    origin_x, origin_y = struct.unpack(">hh", raw[8:12])
    resolution = struct.unpack(">H", raw[12:14])[0]
    charge_x, charge_y = struct.unpack(">hh", raw[14:18])
    off = 20 if version == 3 else 18
    len_before = struct.unpack(">I", raw[off : off + 4])[0]
    len_after = struct.unpack(">H", raw[off + 4 : off + 6])[0]

    if width == 0 or height == 0 or width > 2048 or height > 2048:
        return None

    body = raw[header_len:]
    if len_after > 0:
        data = lz4_decompress_block(body[:len_after], max_output=max(len_before * 2, width * height * 2))
    else:
        data = body

    total = width * height
    if len(data) < total:
        return None

    pixels = data[:total]
    rooms = parse_tuya_map_rooms(data[total:]) if version >= 1 else []
    return ParsedTuyaMap(
        version=version,
        map_id=map_id,
        width=width,
        height=height,
        origin_x=origin_x,
        origin_y=origin_y,
        resolution=resolution,
        charge_x=charge_x,
        charge_y=charge_y,
        pixels=pixels,
        rooms=rooms,
    )


def encode_rgb_png(width: int, height: int, rgb: bytearray) -> bytes:
    """Encode an RGB bytearray (width * height * 3) as a standard PNG image using stdlib zlib."""
    def chunk(tag: bytes, payload: bytes) -> bytes:
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)

    stride = width * 3
    raw_rows = bytearray()
    for y in range(height):
        raw_rows.append(0)  # filter type 0 (None)
        start = y * stride
        raw_rows.extend(rgb[start : start + stride])

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(raw_rows), level=6)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


def _draw_line(rgb: bytearray, w: int, h: int, x0: int, y0: int, x1: int, y1: int, color: tuple[int, int, int]) -> None:
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        for oy in (-1, 0, 1):
            for ox in (-1, 0, 1):
                px, py = x0 + ox, y0 + oy
                if 0 <= px < w and 0 <= py < h:
                    idx = (py * w + px) * 3
                    rgb[idx : idx + 3] = bytes(color)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def _point_in_poly(px: int, py: int, poly: list[tuple[int, int]]) -> bool:
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > py) != (yj > py)) and (px < (xj - xi) * (py - yi) / (yj - yi) + xi):
            inside = not inside
        j = i
    return inside


def _fill_poly_alpha(
    rgb: bytearray,
    w: int,
    h: int,
    poly: list[tuple[int, int]],
    color: tuple[int, int, int],
    alpha: float = 0.28,
) -> None:
    if len(poly) < 3:
        return
    min_x = max(0, min(p[0] for p in poly))
    max_x = min(w - 1, max(p[0] for p in poly))
    min_y = max(0, min(p[1] for p in poly))
    max_y = min(h - 1, max(p[1] for p in poly))
    inv = 1.0 - alpha
    cr, cg, cb = color
    for y in range(min_y, max_y + 1):
        row_off = y * w * 3
        for x in range(min_x, max_x + 1):
            if _point_in_poly(x, y, poly):
                pos = row_off + x * 3
                rgb[pos] = int(rgb[pos] * inv + cr * alpha)
                rgb[pos + 1] = int(rgb[pos + 1] * inv + cg * alpha)
                rgb[pos + 2] = int(rgb[pos + 2] * inv + cb * alpha)


def render_tuya_map_png(
    parsed: ParsedTuyaMap,
    restricted_zones: list[dict[str, Any]] | None = None,
    virtual_walls: list[dict[str, Any]] | None = None,
) -> bytes:
    """Render a ParsedTuyaMap to PNG with rooms, charger dock, and red restricted zones."""
    w, h = parsed.width, parsed.height
    rgb = bytearray(w * h * 3)
    for idx_px, b in enumerate(parsed.pixels):
        px_type = b & 0x07
        if px_type == 0:
            col = COLOR_BG
        elif px_type in (1, 2):
            col = COLOR_WALL
        else:
            room_idx = b >> 3
            col = ROOM_PALETTE[room_idx % len(ROOM_PALETTE)] if room_idx > 0 else COLOR_FLOOR
        pos = idx_px * 3
        rgb[pos : pos + 3] = bytes(col)

    # Tuya v2/v3 stores origin_x/y, charge_x/y, and 0x39/0x13 coords in tenths of a pixel (÷10)
    uses_tenths = (
        parsed.version >= 2
        or abs(parsed.origin_x) > w
        or abs(parsed.origin_y) > h
    )
    if uses_tenths:
        ox = parsed.origin_x / 10.0
        oy = parsed.origin_y / 10.0
        coord_div = 10.0
    else:
        ox = float(parsed.origin_x)
        oy = float(parsed.origin_y)
        coord_div = float(max(parsed.resolution, 1))

    def to_px(x: float, y: float) -> tuple[int, int]:
        mx = int(round(ox + (x / coord_div)))
        my = int(round(oy - (y / coord_div))) if uses_tenths else int(round(h - ((y / coord_div) + oy)))
        return mx, my

    # Overlay restricted zones (translucent fill + crisp red/orange border)
    for zone in restricted_zones or []:
        pts = zone.get("points", [])
        if len(pts) < 2:
            continue
        col = COLOR_NO_MOP if zone.get("mode") == 2 else COLOR_NO_GO
        mapped = [to_px(float(x), float(y)) for x, y in pts]
        _fill_poly_alpha(rgb, w, h, mapped, col, alpha=0.28)
        for i in range(len(mapped)):
            p1 = mapped[i]
            p2 = mapped[(i + 1) % len(mapped)]
            _draw_line(rgb, w, h, p1[0], p1[1], p2[0], p2[1], col)

    # Overlay virtual walls
    for wall in virtual_walls or []:
        p1 = to_px(float(wall.get("x1", 0)), float(wall.get("y1", 0)))
        p2 = to_px(float(wall.get("x2", 0)), float(wall.get("y2", 0)))
        _draw_line(rgb, w, h, p1[0], p1[1], p2[0], p2[1], COLOR_VWALL)

    # Draw green charging dock marker when valid
    if parsed.charge_x != 0 or parsed.charge_y != 0:
        cx = int(round(parsed.charge_x / 10.0)) if uses_tenths else int(parsed.charge_x)
        cy = int(round(parsed.charge_y / 10.0)) if uses_tenths else int(parsed.charge_y)
        if 0 <= cx < w and 0 <= cy < h:
            for dy in range(-3, 4):
                for dx in range(-3, 4):
                    px_x, px_y = cx + dx, cy + dy
                    if 0 <= px_x < w and 0 <= px_y < h:
                        dist2 = dx * dx + dy * dy
                        if dist2 <= 9:
                            col_dot = COLOR_CHARGER if dist2 <= 4 else (255, 255, 255)
                            pos = (px_y * w + px_x) * 3
                            rgb[pos : pos + 3] = bytes(col_dot)

    # Upscale small maps (e.g. 121x158) with crisp nearest-neighbor scaling for HA cards
    upscale = 3 if max(w, h) < 180 else (2 if max(w, h) < 320 else 1)
    if upscale > 1:
        nw, nh = w * upscale, h * upscale
        scaled = bytearray(nw * nh * 3)
        for y in range(h):
            row_start = y * w * 3
            row_out = bytearray()
            for x in range(w):
                px = rgb[row_start + x * 3 : row_start + x * 3 + 3]
                row_out.extend(px * upscale)
            for dy in range(upscale):
                dst = (y * upscale + dy) * nw * 3
                scaled[dst : dst + nw * 3] = row_out
        return encode_rgb_png(nw, nh, scaled)

    return encode_rgb_png(w, h, rgb)


def extract_map_metadata(
    parsed: ParsedTuyaMap,
    room_names_override: dict[int, str] | None = None,
) -> dict[str, Any]:
    """Return coordinate transform, charger pixel, room centroids/colors, and clean base PNG."""
    w, h = parsed.width, parsed.height
    rgb = bytearray(w * h * 3)

    # Build valid room set first (Tuya sentinel IDs >= 27 such as 28 are unassigned/carpet/unknown pixels)
    names_by_id: dict[int, str] = {r.room_id: r.name for r in parsed.rooms}
    if room_names_override:
        for rid, rname in room_names_override.items():
            names_by_id[int(rid)] = str(rname)

    # Accumulate pixel centroids per room_id and compact RLE room_id mask for pixel-exact clicks
    sum_x: dict[int, int] = {}
    sum_y: dict[int, int] = {}
    cnt: dict[int, int] = {}
    room_rle: list[int] = []
    cur_rid = -1
    cur_run = 0

    for idx_px, b in enumerate(parsed.pixels):
        px_type = b & 0x07
        rid_px = 0
        if px_type == 0:
            col = COLOR_BG
        elif px_type in (1, 2):
            col = COLOR_WALL
        else:
            room_idx = b >> 3
            if room_idx > 0:
                col = ROOM_PALETTE[room_idx % len(ROOM_PALETTE)]
                is_valid_room = (room_idx in names_by_id) if names_by_id else (room_idx < 27)
                if is_valid_room:
                    rid_px = room_idx
                    x = idx_px % w
                    y = idx_px // w
                    sum_x[room_idx] = sum_x.get(room_idx, 0) + x
                    sum_y[room_idx] = sum_y.get(room_idx, 0) + y
                    cnt[room_idx] = cnt.get(room_idx, 0) + 1
            else:
                col = COLOR_FLOOR
        if rid_px == cur_rid:
            cur_run += 1
        else:
            if cur_run > 0:
                room_rle.append(cur_rid)
                room_rle.append(cur_run)
            cur_rid = rid_px
            cur_run = 1
        pos = idx_px * 3
        rgb[pos : pos + 3] = bytes(col)

    if cur_run > 0:
        room_rle.append(cur_rid)
        room_rle.append(cur_run)

    uses_tenths = (
        parsed.version >= 2
        or abs(parsed.origin_x) > w
        or abs(parsed.origin_y) > h
    )
    if uses_tenths:
        ox = parsed.origin_x / 10.0
        oy = parsed.origin_y / 10.0
        coord_div = 10.0
    else:
        ox = float(parsed.origin_x)
        oy = float(parsed.origin_y)
        coord_div = float(max(parsed.resolution, 1))

    charge_px: list[float] | None = None
    if parsed.charge_x != 0 or parsed.charge_y != 0:
        cx = parsed.charge_x / 10.0 if uses_tenths else float(parsed.charge_x)
        cy = parsed.charge_y / 10.0 if uses_tenths else float(parsed.charge_y)
        if 0 <= cx < w and 0 <= cy < h:
            charge_px = [round(cx, 1), round(cy, 1)]

    all_room_ids = sorted(set(cnt.keys()) | set(names_by_id.keys()))
    rooms_meta: list[dict[str, Any]] = []
    for rid in all_room_ids:
        c = cnt.get(rid, 0)
        cx_r = round(sum_x[rid] / c, 1) if c else None
        cy_r = round(sum_y[rid] / c, 1) if c else None
        col = ROOM_PALETTE[rid % len(ROOM_PALETTE)]
        rooms_meta.append(
            {
                "room_id": rid,
                "name": names_by_id.get(rid, f"ID {rid}"),
                "cx": cx_r,
                "cy": cy_r,
                "pixels": c,
                "color": f"rgb({col[0]},{col[1]},{col[2]})",
            }
        )

    return {
        "width": w,
        "height": h,
        "ox": round(ox, 2),
        "oy": round(oy, 2),
        "coord_div": coord_div,
        "uses_tenths": uses_tenths,
        "charge_px": charge_px,
        "rooms": rooms_meta,
        "room_rle": room_rle,
        "base_png": encode_rgb_png(w, h, rgb),
    }


def render_placeholder_png(
    restricted_zones: list[dict[str, Any]] | None = None,
    virtual_walls: list[dict[str, Any]] | None = None,
) -> bytes:
    """Render a clean dark schematic PNG showing any live restricted zones/walls when no map file exists yet."""
    w, h = 320, 240
    rgb = bytearray(bytes(COLOR_BG) * (w * h))

    # Subtle grid
    grid_col = bytes((36, 42, 54))
    for y in range(0, h, 32):
        for x in range(w):
            pos = (y * w + x) * 3
            rgb[pos : pos + 3] = grid_col
    for x in range(0, w, 32):
        for y in range(h):
            pos = (y * w + x) * 3
            rgb[pos : pos + 3] = grid_col

    # Normalize & draw live restricted zones if present
    all_pts: list[tuple[int, int]] = []
    for z in restricted_zones or []:
        for p in z.get("points", []):
            all_pts.append((int(p[0]), int(p[1])))
    for wall in virtual_walls or []:
        all_pts.append((int(wall.get("x1", 0)), int(wall.get("y1", 0))))
        all_pts.append((int(wall.get("x2", 0)), int(wall.get("y2", 0))))

    if all_pts:
        xs = [p[0] for p in all_pts]
        ys = [p[1] for p in all_pts]
        min_x, max_x = min(xs) - 200, max(xs) + 200
        min_y, max_y = min(ys) - 200, max(ys) + 200
        span_x = max(max_x - min_x, 1)
        span_y = max(max_y - min_y, 1)

        def to_px(x: int, y: int) -> tuple[int, int]:
            px = 24 + int((x - min_x) * (w - 48) / span_x)
            py = h - 24 - int((y - min_y) * (h - 48) / span_y)
            return px, py

        for z in restricted_zones or []:
            pts = z.get("points", [])
            if len(pts) >= 2:
                col = COLOR_NO_MOP if z.get("mode") == 2 else COLOR_NO_GO
                mapped = [to_px(int(p[0]), int(p[1])) for p in pts]
                for i in range(len(mapped)):
                    p1, p2 = mapped[i], mapped[(i + 1) % len(mapped)]
                    _draw_line(rgb, w, h, p1[0], p1[1], p2[0], p2[1], col)

        for wall in virtual_walls or []:
            p1 = to_px(int(wall.get("x1", 0)), int(wall.get("y1", 0)))
            p2 = to_px(int(wall.get("x2", 0)), int(wall.get("y2", 0)))
            _draw_line(rgb, w, h, p1[0], p1[1], p2[0], p2[1], COLOR_VWALL)

    return encode_rgb_png(w, h, rgb)
