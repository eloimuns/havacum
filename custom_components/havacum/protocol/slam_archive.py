"""Pure-Python reader/updater for Conga / Tuya robot_use_file (.tar.gz) SLAM archives.

The Conga 9590 stores each saved floor as a gzip-compressed tar archive containing
`./AreaSetting` (plain JSON with rooms, cleaning order, and restricted zones in mm,
where 1 Tuya protocol unit = 5 mm) alongside binary SLAM layers (`./Grid.map`, etc.).

This module updates `./AreaSetting` atomically (creating a one-time `.bak` backup
before the first modification) while preserving all other archive members byte-for-byte.
"""
from __future__ import annotations

import gzip
import io
import json
import os
import shutil
import tarfile
from pathlib import Path
from typing import Any

# Confirmed from live Conga 9590 0x39 vs AreaSetting comparison: AreaSetting_mm = Tuya_unit * 5
TUYA_TO_MM_SCALE = 5

MODE_TO_FORBID_TYPE = {
    0: "all",     # No-Go (sweep & mop forbidden)
    1: "sweep",   # No-Sweep
    2: "mop",     # No-Mop
}


def is_slam_tar_gz(path: Path) -> bool:
    """Return True if path exists and starts with gzip magic bytes (1F 8B)."""
    try:
        with path.open("rb") as fh:
            return fh.read(2) == b"\x1f\x8b"
    except OSError:
        return False


def _find_area_setting_member(tf: tarfile.TarFile) -> tarfile.TarInfo | None:
    for member in tf.getmembers():
        norm = member.name.lstrip("./")
        if norm == "AreaSetting":
            return member
    return None


def read_slam_area_setting(path: Path) -> dict[str, Any] | None:
    """Read and parse `./AreaSetting` JSON from a `*_slam.bin` (.tar.gz) archive."""
    if not is_slam_tar_gz(path):
        return None
    try:
        raw_tar = gzip.decompress(path.read_bytes())
        with tarfile.open(fileobj=io.BytesIO(raw_tar), mode="r:*") as tf:
            member = _find_area_setting_member(tf)
            if member is None:
                return None
            extracted = tf.extractfile(member)
            if extracted is None:
                return None
            data = json.loads(extracted.read().decode("utf-8"))
            return data if isinstance(data, dict) else None
    except Exception:
        return None


def read_slam_rooms(path: Path) -> dict[int, str]:
    """Return `{room_id: name}` extracted from `./AreaSetting` inside a SLAM archive."""
    area = read_slam_area_setting(path)
    if not area:
        return {}
    out: dict[int, str] = {}
    for item in area.get("autoAreaValue", []):
        if isinstance(item, dict) and "id" in item:
            rid = int(item["id"])
            name = str(item.get("name", "")).strip()
            if name:
                out[rid] = name
    return out


def _zones_to_area_setting_values(zones: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Convert HA/Tuya restricted zones (`0x38`/`0x39` units) to AreaSetting `value` entries (mm)."""
    entries: list[dict[str, Any]] = []
    for idx, z in enumerate(zones):
        pts = z.get("points", [])
        if len(pts) < 3:
            continue
        mode = int(z.get("mode", 0))
        forbid_type = MODE_TO_FORBID_TYPE.get(mode, "all")
        vertexs = [[int(round(float(x) * TUYA_TO_MM_SCALE)), int(round(float(y) * TUYA_TO_MM_SCALE))] for x, y in pts]
        entry: dict[str, Any] = {
            "active": "forbid",
            "forbidType": forbid_type,
            "id": 100 + idx,
            "tag": "fobid",
            "vertexs": vertexs,
        }
        name = str(z.get("name", "")).strip()
        if name:
            entry["name"] = name
        entries.append(entry)
    return entries


def update_slam_area_setting(
    path: Path,
    *,
    zones: list[dict[str, Any]] | None = None,
    room_names: dict[int, str] | None = None,
    room_order: list[int] | None = None,
) -> bool:
    """Atomically update `./AreaSetting` inside a `*_slam.bin` (.tar.gz) archive.

    Preserves all other tar members untouched and creates a one-time `<name>.bak`
    backup before the very first modification. Returns True if updated.
    """
    if not is_slam_tar_gz(path):
        return False

    raw_bytes = path.read_bytes()
    raw_tar = gzip.decompress(raw_bytes)

    with tarfile.open(fileobj=io.BytesIO(raw_tar), mode="r:*") as src_tf:
        area_member = _find_area_setting_member(src_tf)
        if area_member is None:
            return False
        extracted = src_tf.extractfile(area_member)
        if extracted is None:
            return False
        area = json.loads(extracted.read().decode("utf-8"))
        if not isinstance(area, dict):
            return False

        if zones is not None:
            area["value"] = _zones_to_area_setting_values(zones)

        if room_names is not None and isinstance(area.get("autoAreaValue"), list):
            for entry in area["autoAreaValue"]:
                if isinstance(entry, dict) and "id" in entry:
                    rid = int(entry["id"])
                    if rid in room_names:
                        entry["name"] = str(room_names[rid])

        if room_order is not None and isinstance(area.get("autoAreaValue"), list):
            order_map = {int(rid): idx + 1 for idx, rid in enumerate(room_order)}
            for entry in area["autoAreaValue"]:
                if isinstance(entry, dict) and "id" in entry:
                    rid = int(entry["id"])
                    if rid in order_map:
                        entry["cleanOrder"] = order_map[rid]

        new_area_bytes = (json.dumps(area, indent="\t", ensure_ascii=True) + "\n").encode("utf-8")

        out_tar_buf = io.BytesIO()
        with tarfile.open(fileobj=out_tar_buf, mode="w", format=tarfile.USTAR_FORMAT) as dst_tf:
            for member in src_tf.getmembers():
                new_info = tarfile.TarInfo(name=member.name)
                new_info.mode = member.mode
                new_info.uid = member.uid
                new_info.gid = member.gid
                new_info.mtime = member.mtime
                new_info.type = member.type
                new_info.uname = member.uname
                new_info.gname = member.gname
                if member.name == area_member.name:
                    new_info.size = len(new_area_bytes)
                    dst_tf.addfile(new_info, io.BytesIO(new_area_bytes))
                elif member.isfile():
                    fobj = src_tf.extractfile(member)
                    data = fobj.read() if fobj is not None else b""
                    new_info.size = len(data)
                    dst_tf.addfile(new_info, io.BytesIO(data))
                else:
                    dst_tf.addfile(new_info)

    new_gz = gzip.compress(out_tar_buf.getvalue(), compresslevel=6)

    # Create one-time backup before first write
    backup_path = path.with_suffix(path.suffix + ".bak")
    if not backup_path.exists():
        shutil.copy2(path, backup_path)

    tmp_path = path.with_suffix(path.suffix + ".tmp")
    tmp_path.write_bytes(new_gz)
    os.replace(tmp_path, path)
    return True
