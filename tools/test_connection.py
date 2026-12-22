#!/usr/bin/env python3
"""Read-only local connection test using credentials from .env."""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "custom_components" / "havacum" / "protocol"))

from tuya_client import AsyncTuyaClient  # noqa: E402
from tools._env import get_robot_config  # noqa: E402


async def main() -> None:
    ip, dev_id, local_key, version = get_robot_config()
    client = AsyncTuyaClient(host=ip, device_id=dev_id, local_key=local_key, version=version)
    try:
        await client.connect()
        dps = await client.query_dps()
        print(f"Connected locally to {ip} (protocol v{version}) - {len(dps)} DPs received:")
        print(json.dumps(dps, indent=2, sort_keys=True, ensure_ascii=False))
    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())
