#!/usr/bin/env python3
"""One-time Tuya Cloud map (.bin) exporter so Home Assistant can run 100% offline afterwards.

Requires a free Tuya IoT Platform project (iot.tuya.com) subscribed to:
  - IoT Core
  - Robot Vacuum / Sweeping Robot Open Service (if required by your region)

Reads credentials from .env (NEVER commit .env):
  CONGA_DEVICE_ID=...
  TUYA_ACCESS_ID=...
  TUYA_ACCESS_SECRET=...
  TUYA_REGION=eu   # eu, us, cn, in
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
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

from map_parser import parse_tuya_map_bin, render_tuya_map_png  # noqa: E402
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
            query = urllib.parse.urlencode(sorted(params.items()))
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

    # 1. Inspect device logs for command_trans (type=6 app->robot, type=7 robot->app)
    #    This also reveals exact 0x2E mapId + OSS URLs sent when switching floors!
    import base64
    from laser_protocol import decode_command_trans

    now_ms = int(time.time() * 1000)
    day_ago_ms = now_ms - 48 * 3600 * 1000
    for log_type in ("6", "7"):
        res = api.request(
            "GET",
            f"/v1.0/devices/{dev_id}/logs",
            {
                "type": log_type,
                "codes": "command_trans",
                "start_time": day_ago_ms,
                "end_time": now_ms,
                "size": 50,
            },
        )
        logs = (res.get("result") or {}).get("logs", []) if res.get("success") else []
        print(f"Logs type={log_type} command_trans: count={len(logs)}")
        seen_urls: set[str] = set()
        for entry in logs:
            val = entry.get("value", "")
            frame = decode_command_trans(val)
            if frame is not None:
                op = f"0x{frame.cmd:02x}"
                if frame.cmd in (0x2E, 0x2A, 0x24, 0x25, 0x58, 0x59, 0x38, 0x39):
                    print(f"  [{entry.get('event_time')}] {op} len={len(frame.data)} ascii={frame.ascii_strings} hex={frame.hex[:80]}")
                for s in frame.ascii_strings:
                    if "http" in s:
                        url = s[s.find("http") :]
                        if url not in seen_urls:
                            seen_urls.add(url)
                            print(f"  >>> FOUND MAP URL in {op}: {url[:100]}...")
                            try:
                                raw = download_url(url)
                                save_and_parse(out_dir, f"map_from_log_{len(seen_urls)}", raw)
                            except Exception as err:
                                print(f"      Download error: {err}")

    # 2. Try Tuya Sweeper API file list with Tuya's exact param combinations
    for endpoint, params in [
        (f"/v1.0/users/sweepers/file/{dev_id}/list", {"has_url": "true", "limit": 10, "start_id": 0}),
        (f"/v1.0/users/sweepers/file/{dev_id}/list", {"map_type": 0, "limit": 10}),
        (f"/v1.0/users/sweepers/file/{dev_id}/list", {"map_type": 1, "limit": 10}),
        (f"/v1.0/users/sweepers/file/{dev_id}/list", {"type": 0, "limit": 10}),
        (f"/v1.0/users/sweepers/file/{dev_id}/list", {"type": 1, "limit": 10}),
        (f"/v1.0/users/sweepers/file/{dev_id}/download", {"map_id": 1}),
        (f"/v1.0/users/sweepers/file/{dev_id}/download", {"map_id": 2}),
        (f"/v1.0/users/sweepers/file/{dev_id}/realtime-map", {"is_realtime": "true"}),
    ]:
        res = api.request("GET", endpoint, params)
        if res.get("success") or res.get("code") != 115014:
            print(f"\nGET {endpoint} {params} -> {json.dumps(res, ensure_ascii=False)[:600]}")
        else:
            print(f"GET {endpoint} {params} -> param error (115014)")


if __name__ == "__main__":
    main()
