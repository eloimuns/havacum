#!/usr/bin/env python3
"""One-time Tuya Cloud map (.bin) exporter so Home Assistant can run 100% offline afterwards.

Requires a free Tuya IoT Platform project (iot.tuya.com) subscribed to:
  - IoT Core
  - Sweeping Robot Open Service / Robot Vacuum Open APIs

Reads credentials from .env (NEVER commit .env):
  CONGA_DEVICE_ID=...
  TUYA_ACCESS_ID=...
  TUYA_ACCESS_SECRET=...
  TUYA_REGION=eu   # eu, us, cn, in

Outputs deduplicated per-floor `.bin` files + PNG previews into `captures/maps/`.
Copy the `.bin` files to `/config/havacum_maps/` in Home Assistant and configure them
from Settings -> Devices & Services -> HA Vacuum -> Configure (100% offline afterwards!).
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import struct
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "custom_components" / "havacum" / "protocol"))

from laser_protocol import decode_command_trans  # noqa: E402
from map_parser import parse_tuya_map_bin, render_tuya_map_png  # noqa: E402
from slam_archive import read_slam_rooms  # noqa: E402
from tools._env import load_dotenv  # noqa: E402

ENDPOINTS = {
    "eu": "https://openapi.tuyaeu.com",
    "us": "https://openapi.tuyaus.com",
    "cn": "https://openapi.tuyacn.com",
    "in": "https://openapi.tuyain.com",
    "we": "https://openapi-weaz.tuyaeu.com",
    "ue": "https://openapi-ueaz.tuyaus.com",
}


class TuyaOpenApiClient:
    """Minimal stdlib-only Tuya Cloud OpenAPI v2.0 signer (used once to export .bin maps)."""

    def __init__(self, access_id: str, access_secret: str, region: str = "eu") -> None:
        self.access_id = access_id
        self.access_secret = access_secret
        self.base_url = ENDPOINTS.get(region.lower(), region)
        self.access_token = ""

    def _sign_request(self, method: str, path_and_query: str, body: str = "") -> dict[str, str]:
        t = str(int(time.time() * 1000))
        content_hash = hashlib.sha256(body.encode("utf-8")).hexdigest()
        string_to_sign = f"{method.upper()}\n{content_hash}\n\n{path_and_query}"
        sign_str = self.access_id + self.access_token + t + string_to_sign
        sign = hmac.new(
            self.access_secret.encode("utf-8"),
            sign_str.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest().upper()
        headers = {
            "client_id": self.access_id,
            "sign": sign,
            "t": t,
            "sign_method": "HMAC-SHA256",
            "Content-Type": "application/json",
        }
        if self.access_token:
            headers["access_token"] = self.access_token
        return headers

    def request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        body_obj: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if params:
            # Tuya OpenAPI requires unescaped commas in query strings for HMAC-SHA256 signing
            query = "&".join(
                f"{k}={urllib.parse.quote(str(v), safe=',')}"
                for k, v in sorted(params.items())
            )
            full_path = f"{path}?{query}"
        else:
            full_path = path
        body = json.dumps(body_obj, separators=(",", ":")) if body_obj is not None else ""
        headers = self._sign_request(method, full_path, body=body)
        data = body.encode("utf-8") if body else None
        req = urllib.request.Request(self.base_url + full_path, data=data, headers=headers, method=method.upper())
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            err_body = err.read().decode("utf-8", errors="replace")
            return {"success": False, "http_status": err.code, "msg": err_body}

    def connect(self) -> None:
        res = self.request("GET", "/v1.0/token", {"grant_type": 1})
        if not res.get("success"):
            raise RuntimeError(f"Tuya token error: {json.dumps(res, ensure_ascii=False)}")
        self.access_token = res["result"]["access_token"]


def download_url(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=20) as resp:
        return resp.read()


def save_and_parse(out_dir: Path, stem: str, raw: bytes) -> None:
    bin_path = out_dir / f"{stem}.bin"
    bin_path.write_bytes(raw)
    print(f"  Saved {bin_path} ({len(raw)} bytes)")
    parsed = parse_tuya_map_bin(raw)
    if parsed is None:
        print("  (Could not parse as standard Tuya v1/v2/v3 map header; saved raw .bin)")
        return
    print(f"  Parsed map_id={parsed.map_id} ver={parsed.version} size={parsed.width}x{parsed.height}")
    if parsed.rooms:
        print("  Rooms found inside .bin:")
        for room in parsed.rooms:
            print(f"    - ID {room.room_id}: {room.name} (order={room.order})")
    png_path = out_dir / f"{stem}.png"
    png_path.write_bytes(render_tuya_map_png(parsed))
    print(f"  Preview PNG saved to {png_path}")


def main() -> None:
    load_dotenv()
    dev_id = os.environ.get("CONGA_DEVICE_ID", "").strip()
    access_id = os.environ.get("TUYA_ACCESS_ID", "").strip()
    access_secret = os.environ.get("TUYA_ACCESS_SECRET", "").strip()
    region = os.environ.get("TUYA_REGION", "eu").strip() or "eu"

    missing = [
        k
        for k, v in [
            ("CONGA_DEVICE_ID", dev_id),
            ("TUYA_ACCESS_ID", access_id),
            ("TUYA_ACCESS_SECRET", access_secret),
        ]
        if not v
    ]
    if missing:
        raise SystemExit(
            f"Missing in .env: {', '.join(missing)}\n"
            "Add TUYA_ACCESS_ID, TUYA_ACCESS_SECRET, and TUYA_REGION=eu to .env and re-run."
        )

    out_dir = ROOT / "captures" / "maps"
    out_dir.mkdir(parents=True, exist_ok=True)

    api: TuyaOpenApiClient | None = None
    regions_to_try = [region] + [r for r in ("eu", "we", "us", "ue", "cn", "in") if r != region]
    last_err: Exception | None = None
    for reg in regions_to_try:
        candidate = TuyaOpenApiClient(access_id, access_secret, reg)
        print(f"Trying Tuya Cloud region '{reg}' ({candidate.base_url})...")
        try:
            candidate.connect()
            api = candidate
            print(f"Authenticated OK on region '{reg}'!\n")
            break
        except RuntimeError as err:
            print(f"  -> {err}")
            last_err = err
    if api is None:
        raise SystemExit(f"Authentication failed on all regions: {last_err}")

    # 1. Fetch saved cleaning/map history via Tuya Sweeper API (file_type='pic')
    res = api.request(
        "GET",
        f"/v1.0/users/sweepers/file/{dev_id}/list",
        {"page_no": 1, "page_size": 50, "file_type": "pic"},
    )
    if not res.get("success"):
        raise SystemExit(f"Sweeper file list error: {json.dumps(res, ensure_ascii=False)}")

    datas = (res.get("result") or {}).get("datas") or []
    print(f"Found {len(datas)} map records on Tuya Cloud.")

    # Deduplicate by floor map_id prefix in `extend` (keep newest record per floor)
    best_by_floor: dict[str, dict[str, Any]] = {}
    for item in datas:
        ext = str(item.get("extend", ""))
        floor_key = ext.split("_")[0] if "_" in ext else str(item.get("id"))
        prev = best_by_floor.get(floor_key)
        if prev is None or int(item.get("time", 0)) > int(prev.get("time", 0)):
            best_by_floor[floor_key] = item

    print(f"Unique floor map IDs detected: {len(best_by_floor)}\n")
    for idx, (floor_key, item) in enumerate(best_by_floor.items(), 1):
        item_id = item.get("id")
        ext = str(item.get("extend", ""))
        parts = ext.split("_")
        area_hint = f"{parts[4]}m2" if len(parts) >= 5 else "unknown"
        print(f"[{idx}/{len(best_by_floor)}] floor_map_id={floor_key} record_id={item_id} (~{area_hint})")
        dl = api.request(
            "GET",
            f"/v1.0/users/sweepers/file/{dev_id}/download",
            {"id": str(item_id)},
        )
        result = dl.get("result") or {}
        if not dl.get("success") or not isinstance(result, dict):
            print(f"  Download link error: {dl}")
            continue
        for key, url in result.items():
            if isinstance(url, str) and url.startswith("http"):
                raw = download_url(url)
                save_and_parse(out_dir, f"floor_{floor_key}_{area_hint}", raw)

    # 2. Export real robot SLAM archives (.tar.gz) from recent 0x2E (use_map) command logs
    print("\nChecking Tuya Cloud command logs (type=5) for real robot SLAM archives (0x2E)...")
    now_ms = int(time.time() * 1000)
    logs_res = api.request(
        "GET",
        f"/v2.0/cloud/thing/{dev_id}/logs",
        {"type": "5", "start_time": now_ms - 30 * 24 * 3600 * 1000, "end_time": now_ms, "size": 100},
    )
    seen_slam_ids: set[int] = set()
    if logs_res.get("success"):
        for entry in (logs_res.get("result") or {}).get("logs") or []:
            if str(entry.get("code", "")) != "command_trans":
                continue
            frame = decode_command_trans(str(entry.get("value", "")))
            if frame is None or frame.cmd != 0x2E or len(frame.data) < 8:
                continue
            map_id, url_len = struct.unpack(">II", frame.data[:8])
            if map_id in seen_slam_ids:
                continue
            url = frame.data[8 : 8 + url_len].decode("utf-8", errors="replace")
            if not url.startswith("http"):
                continue
            seen_slam_ids.add(map_id)
            slam_path = out_dir / f"floor_{map_id}_slam.bin"
            try:
                raw = download_url(url)
                slam_path.write_bytes(raw)
                slam_rooms = read_slam_rooms(slam_path)
                print(
                    f"  Saved SLAM archive {slam_path.name} ({len(raw)} bytes) "
                    f"map_id={map_id} rooms={slam_rooms}"
                )
            except Exception as err:
                print(f"  Could not download SLAM archive for map_id={map_id} (URL may have expired): {err}")
    if not seen_slam_ids:
        print("  (No recent 0x2E map-switch commands found. Switch floors once in Smart Life and re-run to export SLAM archives.)")

    # 3. Also try realtime-map in case the model populates it
    rt = api.request("GET", f"/v1.0/users/sweepers/file/{dev_id}/realtime-map")
    rt_list = rt.get("result") if rt.get("success") and isinstance(rt.get("result"), list) else []
    for entry in rt_list:
        if isinstance(entry, dict) and entry.get("map_type") == 0 and entry.get("map_url"):
            print("\nDownloading realtime-map (map_type=0)...")
            raw = download_url(str(entry["map_url"]))
            save_and_parse(out_dir, "realtime_map", raw)


if __name__ == "__main__":
    main()
