"""Minimal .env loader (stdlib-only, zero external dependencies)."""
from __future__ import annotations

import os
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent


def load_dotenv(env_path: Path | None = None) -> dict[str, str]:
    path = env_path or (ROOT_DIR / ".env")
    values: dict[str, str] = {}
    if path.is_file():
        for raw_line in path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip()
            if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
                val = val[1:-1]
            values[key] = val
            os.environ.setdefault(key, val)
    return values


def get_robot_config() -> tuple[str, str, str, str]:
    load_dotenv()
    ip = os.environ.get("CONGA_IP", "").strip()
    dev_id = os.environ.get("CONGA_DEVICE_ID", "").strip()
    local_key = os.environ.get("CONGA_LOCAL_KEY", "").strip()
    version = os.environ.get("CONGA_PROTOCOL_VERSION", "3.3").strip() or "3.3"
    missing = [k for k, v in [("CONGA_IP", ip), ("CONGA_DEVICE_ID", dev_id), ("CONGA_LOCAL_KEY", local_key)] if not v]
    if missing:
        raise SystemExit(f"Missing required variables in .env: {', '.join(missing)}")
    return ip, dev_id, local_key, version
