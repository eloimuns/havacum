#!/usr/bin/env python3
"""Interactive local protocol verification tool for Conga 9590 (reads .env)."""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "custom_components" / "havacum" / "protocol"))

from laser_protocol import (  # noqa: E402
    build_frame,
    decode_command_trans,
    decode_room_clean_0x59,
    encode_room_clean_0x58,
    encode_use_map_0x2e,
    frame_to_base64,
)
from tuya_client import AsyncTuyaClient  # noqa: E402
from tools._env import get_robot_config  # noqa: E402


async def run_test(action: str, rooms: list[int], map_id: int | None, hex_cmd: str | None) -> None:
    ip, dev_id, local_key, version = get_robot_config()
    client = AsyncTuyaClient(host=ip, device_id=dev_id, local_key=local_key, version=version)
    events: list[dict[str, Any]] = []

    def on_dps(dps: dict[str, Any]) -> None:
        entry: dict[str, Any] = {"dps": dps}
        if "15" in dps and isinstance(dps["15"], str):
            frame = decode_command_trans(dps["15"])
            if frame is not None:
                entry["dp15"] = {
                    "opcode": f"0x{frame.cmd:02x}",
                    "data_hex": frame.data.hex(),
                    "full_hex": frame.hex,
                    "checksum_valid": frame.checksum_valid,
                    "ascii": frame.ascii_strings,
                }
                parsed_59 = decode_room_clean_0x59(frame)
                if parsed_59:
                    entry["dp15_room_clean"] = parsed_59
        events.append(entry)
        print("RX:", json.dumps(entry, ensure_ascii=False), flush=True)

    await client.connect()
    initial = await client.query_dps()
    print("INITIAL:", json.dumps({k: initial.get(k) for k in ("1", "4", "5", "6", "7", "8", "9", "10", "41", "45", "104", "120", "128")}, ensure_ascii=False), flush=True)
    client.start_background(on_dps=on_dps)
    await asyncio.sleep(0.5)

    try:
        if action == "room_0x58":
            payload = encode_room_clean_0x58(
                rooms,
                clean_times=1,
                suction=2,
                water_level=2,
                auto_boost=False,
                mop_enable=True,
                protocol_version=1,
            )
            frame = decode_command_trans(payload)
            print(f"TX 0x58 rooms={rooms} hex={frame.hex if frame else ''} b64={payload}", flush=True)
            await client.set_dps({"15": payload})
            await asyncio.sleep(3.5)
            # Safety: if robot started cleaning, immediately pause and return to dock
            started = any(
                e["dps"].get("5") in ("smart", "select_room", "cleaning", "zone_clean", "part_clean")
                or e["dps"].get("1") is True
                for e in events
            )
            if started:
                print("SAFETY: Robot started moving -> sending pause + return to base!", flush=True)
                await client.set_dps({"1": False, "3": True, "4": "chargego"})
                await asyncio.sleep(2.0)

        elif action == "test_map_http":
            # Start a tiny temporary local HTTP listener returning 404 (safe: cannot corrupt maps!)
            import struct as _struct
            import base64 as _b64
            from laser_protocol import calc_checksum

            http_hits: list[str] = []

            async def handle_http(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
                peer = writer.get_extra_info("peername")
                req = await asyncio.wait_for(reader.read(1024), timeout=2.0)
                line = req.decode("utf-8", errors="replace").splitlines()[0] if req else ""
                print(f"HTTP HIT from {peer}: {line}", flush=True)
                http_hits.append(f"{peer}: {line}")
                writer.write(b"HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")
                await writer.drain()
                writer.close()

            server = await asyncio.start_server(handle_http, "0.0.0.0", 18765)
            # Determine our LAN IP toward the robot
            import socket as _sock
            tmp = _sock.socket(_sock.AF_INET, _sock.SOCK_DGRAM)
            tmp.connect((ip, 6668))
            local_ip = tmp.getsockname()[0]
            tmp.close()
            test_url = f"http://{local_ip}:18765/probe_map.bin"
            url_bytes = test_url.encode("utf-8")

            try:
                variants = [
                    ("AB00 mapId=1 only", 0xAB, 0x00, _struct.pack(">I", 1)),
                    ("AB00 mapId=2 only", 0xAB, 0x00, _struct.pack(">I", 2)),
                    ("AB00 mapId(4B)+urlLen(4B)+url", 0xAB, 0x00, _struct.pack(">II", 999, len(url_bytes)) + url_bytes),
                    ("AB00 urlLen(4B)+url+mapId(4B)", 0xAB, 0x00, _struct.pack(">I", len(url_bytes)) + url_bytes + _struct.pack(">I", 999)),
                    ("AA01 mapId(4B)+urlLen(4B)+url", 0xAA, 0x01, _struct.pack(">II", 999, len(url_bytes)) + url_bytes),
                    ("AB00 urlLen(1B)+url (no mapId)", 0xAB, 0x00, bytes([len(url_bytes)]) + url_bytes),
                ]
                for label, hdr, ver, payload_data in variants:
                    body = bytes([0x2E]) + payload_data
                    frame = bytes([hdr, ver]) + _struct.pack(">I", len(body)) + body + bytes([calc_checksum(0x2E, payload_data)])
                    print(f"TX 0x2E [{label}] hex={frame.hex()}", flush=True)
                    await client.set_dps({"15": _b64.b64encode(frame).decode("ascii")})
                    await asyncio.sleep(1.5)

                print(f"TOTAL HTTP HITS: {len(http_hits)} -> {http_hits}", flush=True)
            finally:
                server.close()
                await server.wait_closed()

        elif action == "map_0x2e":
            assert map_id is not None
            payload = encode_use_map_0x2e(map_id=map_id, url="", protocol_version=1)
            frame = decode_command_trans(payload)
            print(f"TX 0x2E map_id={map_id} hex={frame.hex if frame else ''} b64={payload}", flush=True)
            await client.set_dps({"15": payload})
            await asyncio.sleep(3.5)

        elif action == "dock":
            print("TX dock: DP 3=True", flush=True)
            await client.set_dps({"3": True})
            await asyncio.sleep(2.0)

        elif action == "query_map_info":
            # Probe standard read-only query opcodes (0x16 get all, 0x24 get room props, 0x30 timers, 0x36, 0x52, 0x56)
            for opcode in (0x16, 0x24, 0x2c, 0x30, 0x36):
                b64 = frame_to_base64(build_frame(opcode, b"", protocol_version=1))
                print(f"TX query 0x{opcode:02x} b64={b64}", flush=True)
                await client.set_dps({"15": b64})
                await asyncio.sleep(1.5)

        elif action == "raw_hex":
            assert hex_cmd is not None
            raw = bytes.fromhex(hex_cmd.replace(" ", ""))
            import base64
            b64 = base64.b64encode(raw).decode("ascii")
            print(f"TX raw hex={raw.hex()} b64={b64}", flush=True)
            await client.set_dps({"15": b64})
            await asyncio.sleep(3.0)
    finally:
        await client.close()


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["room_0x58", "map_0x2e", "test_map_http", "query_map_info", "raw_hex", "dock"])
    p.add_argument("--rooms", nargs="+", type=int, default=[3])
    p.add_argument("--map-id", type=int, default=None)
    p.add_argument("--hex", default=None)
    args = p.parse_args()
    asyncio.run(run_test(args.action, args.rooms, args.map_id, args.hex))


if __name__ == "__main__":
    main()
