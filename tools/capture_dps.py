#!/usr/bin/env python3
"""Live local DP monitor & DP 15 (command_trans) decoder using .env credentials.

Captures are stored in captures/ (gitignored) and never contain local keys.
"""
from __future__ import annotations

import argparse
import asyncio
import base64
import json
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "custom_components" / "havacum" / "protocol"))

from laser_protocol import decode_command_trans  # noqa: E402
from tuya_client import AsyncTuyaClient  # noqa: E402
from tools._env import get_robot_config  # noqa: E402

DP_LABELS: dict[str, str] = {
    "1": "power_go",
    "2": "pause",
    "3": "switch_charge",
    "4": "mode",
    "5": "status",
    "6": "clean_time",
    "7": "clean_area",
    "8": "battery",
    "9": "suction",
    "10": "cistern_water",
    "15": "command_trans",
    "16": "request",
    "25": "dnd",
    "26": "volume",
    "27": "break_clean",
    "28": "fault",
    "37": "clean_times",
    "40": "mop_state",
    "41": "work_mode",
    "44": "carpet_prefer",
    "45": "auto_boost",
    "47": "y_mop",
    "53": "clean_route",
    "120": "map_status",
}


def inspect_dps(dps: dict[str, Any]) -> dict[str, Any]:
    decoded_extras: dict[str, Any] = {}
    for dp_id, val in dps.items():
        if isinstance(val, str) and len(val) >= 4:
            frame = decode_command_trans(val)
            if frame is not None:
                decoded_extras[dp_id] = {
                    "laser_proto_ver": frame.protocol_version,
                    "opcode": f"0x{frame.cmd:02x}",
                    "data_hex": frame.data.hex(),
                    "full_hex": frame.hex,
                    "checksum_valid": frame.checksum_valid,
                    "ascii_strings": frame.ascii_strings,
                }
                continue
            try:
                raw = base64.b64decode(val, validate=True)
                if len(raw) >= 2:
                    decoded_extras[dp_id] = {
                        "raw_len": len(raw),
                        "raw_hex": raw.hex(),
                        "ascii": "".join(chr(b) if 32 <= b < 127 else "." for b in raw),
                    }
            except Exception:
                pass
    return decoded_extras


async def run_capture(duration: int, out_file: Path) -> None:
    ip, dev_id, local_key, version = get_robot_config()
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text("", encoding="utf-8")

    def emit(event: dict[str, Any]) -> None:
        line = json.dumps(event, ensure_ascii=False)
        print(line, flush=True)
        with out_file.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")

    def on_dps(dps: dict[str, Any]) -> None:
        labeled = {f"{k}({DP_LABELS.get(k, 'dp')})": v for k, v in dps.items()}
        event: dict[str, Any] = {
            "ts": time.strftime("%H:%M:%S"),
            "dps": dps,
            "labeled": labeled,
        }
        extras = inspect_dps(dps)
        if extras:
            event["decoded_binary"] = extras
        emit(event)

    client = AsyncTuyaClient(host=ip, device_id=dev_id, local_key=local_key, version=version)
    try:
        await client.connect()
        initial = await client.query_dps()
        emit({"ts": time.strftime("%H:%M:%S"), "type": "initial", "dps": initial})
        client.start_background(
            on_dps=on_dps,
            on_disconnect=lambda: emit({"ts": time.strftime("%H:%M:%S"), "type": "disconnected"}),
        )
        await asyncio.sleep(duration)
    finally:
        await client.close()
        emit({"ts": time.strftime("%H:%M:%S"), "type": "done"})


def main() -> None:
    parser = argparse.ArgumentParser(description="Capture live local Tuya DPs from Conga vacuum")
    parser.add_argument("--duration", type=int, default=300, help="Capture duration in seconds")
    parser.add_argument(
        "--out",
        default=str(ROOT / "captures" / f"capture_{time.strftime('%Y%m%d_%H%M%S')}.jsonl"),
        help="Output JSONL log path",
    )
    args = parser.parse_args()
    try:
        asyncio.run(run_capture(args.duration, Path(args.out)))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
