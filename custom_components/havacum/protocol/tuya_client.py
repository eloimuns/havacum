"""Pure asyncio 100% local Tuya LAN client (v3.3 / v3.4 / v3.5) using cryptography."""
from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import logging
import os
import struct
import time
import zlib
from collections.abc import Awaitable, Callable
from typing import Any

from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

_LOGGER = logging.getLogger(__name__)

PREFIX_55AA = 0x000055AA
SUFFIX_55AA = 0x0000AA55
PREFIX_6699 = 0x00006699
SUFFIX_6699 = 0x00009966

CMD_SESS_KEY_NEG_START = 0x03
CMD_SESS_KEY_NEG_RESP = 0x04
CMD_SESS_KEY_NEG_FINISH = 0x05
CMD_CONTROL = 0x07
CMD_STATUS = 0x08
CMD_HEART_BEAT = 0x09
CMD_DP_QUERY = 0x0A
CMD_CONTROL_NEW = 0x0D
CMD_DP_QUERY_NEW = 0x10
CMD_UPDATEDPS = 0x12

HEARTBEAT_INTERVAL = 9.0
READ_TIMEOUT = 35.0
RECONNECT_BASE_DELAY = 2.0
RECONNECT_MAX_DELAY = 60.0

DpUpdateCallback = Callable[[dict[str, Any]], Awaitable[None] | None]


class TuyaProtocolError(Exception):
    """Raised on Tuya LAN protocol or framing errors."""


def aes_ecb_encrypt(key: bytes, data: bytes) -> bytes:
    padder = padding.PKCS7(128).padder()
    padded = padder.update(data) + padder.finalize()
    cipher = Cipher(algorithms.AES(key), modes.ECB())
    encryptor = cipher.encryptor()
    return encryptor.update(padded) + encryptor.finalize()


def aes_ecb_decrypt(key: bytes, data: bytes) -> bytes:
    cipher = Cipher(algorithms.AES(key), modes.ECB())
    decryptor = cipher.decryptor()
    padded = decryptor.update(data) + decryptor.finalize()
    unpadder = padding.PKCS7(128).unpadder()
    return unpadder.update(padded) + unpadder.finalize()


def pack_55aa(seq: int, cmd: int, payload: bytes, key: bytes | None = None, use_hmac: bool = False) -> bytes:
    tail_len = 36 if use_hmac else 8
    header = struct.pack(">IIII", PREFIX_55AA, seq, cmd, len(payload) + tail_len)
    msg = header + payload
    if use_hmac:
        if key is None:
            raise TuyaProtocolError("HMAC key required for v3.4 framing")
        sig = hmac.new(key, msg, hashlib.sha256).digest()
        return msg + sig + struct.pack(">I", SUFFIX_55AA)
    crc = zlib.crc32(msg) & 0xFFFFFFFF
    return msg + struct.pack(">II", crc, SUFFIX_55AA)


def pack_6699(seq: int, cmd: int, payload: bytes, key: bytes) -> bytes:
    iv = os.urandom(12)
    length = len(iv) + len(payload) + 16
    header = struct.pack(">IHIII", PREFIX_6699, 0, seq, cmd, length)
    aad = header[4:]
    ct_tag = AESGCM(key).encrypt(iv, payload, aad)
    return header + iv + ct_tag + struct.pack(">I", SUFFIX_6699)


class AsyncTuyaClient:
    """Async persistent TCP client for Tuya LAN devices (100% local)."""

    def __init__(
        self,
        host: str,
        device_id: str,
        local_key: str,
        version: str = "3.3",
        port: int = 6668,
        timeout: float = 6.0,
    ) -> None:
        self.host = host
        self.device_id = device_id
        self.local_key = local_key.encode("latin1")
        self.session_key = self.local_key
        self.version = str(version)
        self.port = port
        self.timeout = timeout

        self._reader: asyncio.StreamReader | None = None
        self._writer: asyncio.StreamWriter | None = None
        self._seq: int = 1
        self._send_lock = asyncio.Lock()
        self._running = False
        self._listen_task: asyncio.Task[None] | None = None
        self._heartbeat_task: asyncio.Task[None] | None = None
        self._on_dps: DpUpdateCallback | None = None
        self._on_disconnect: Callable[[], None] | None = None
        self._pending_query: asyncio.Future[dict[str, Any]] | None = None

    @property
    def is_connected(self) -> bool:
        return self._writer is not None and not self._writer.is_closing()

    def _next_seq(self) -> int:
        seq = self._seq
        self._seq = (self._seq + 1) & 0x7FFFFFFF
        return seq

    async def connect(self) -> None:
        """Open TCP connection and negotiate session key if v3.4/v3.5."""
        await self.disconnect()
        self.session_key = self.local_key
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(self.host, self.port),
            timeout=self.timeout,
        )
        self._reader = reader
        self._writer = writer
        if self.version in ("3.4", "3.5"):
            await self._negotiate_session_key()

    async def disconnect(self) -> None:
        """Close the active TCP connection cleanly."""
        writer = self._writer
        self._reader = None
        self._writer = None
        if writer is not None:
            try:
                writer.close()
                await writer.wait_closed()
            except Exception:
                pass

    async def close(self) -> None:
        """Stop background tasks and close connection."""
        self._running = False
        for task in (self._heartbeat_task, self._listen_task):
            if task is not None:
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
        self._heartbeat_task = None
        self._listen_task = None
        await self.disconnect()

    async def _recv_packet(self) -> tuple[int, int, bytes]:
        if self._reader is None:
            raise TuyaProtocolError("Not connected")
        hdr4 = await self._reader.readexactly(4)
        prefix = struct.unpack(">I", hdr4)[0]
        if prefix == PREFIX_55AA:
            rest_hdr = await self._reader.readexactly(12)
            _seq, cmd, length = struct.unpack(">III", rest_hdr)
            body = await self._reader.readexactly(length)
            tail = 36 if self.version == "3.4" else 8
            if len(body) < tail:
                raise TuyaProtocolError(f"Short 55AA packet body: {len(body)} bytes")
            payload = body[:-tail]
            retcode = struct.unpack(">I", payload[:4])[0] if len(payload) >= 4 else 0
            return cmd, retcode, payload[4:]
        if prefix == PREFIX_6699:
            rest_hdr = await self._reader.readexactly(14)
            _unk, _seq, cmd, length = struct.unpack(">HIII", rest_hdr)
            body = await self._reader.readexactly(length + 4)
            iv = body[:12]
            ct_tag = body[12:-4]
            plain = AESGCM(self.session_key).decrypt(iv, ct_tag, rest_hdr)
            retcode = struct.unpack(">I", plain[:4])[0] if len(plain) >= 4 else 0
            return cmd, retcode, plain[4:]
        raise TuyaProtocolError(f"Unexpected packet prefix 0x{prefix:08x}")

    async def _send_raw(self, data: bytes) -> None:
        async with self._send_lock:
            if self._writer is None or self._writer.is_closing():
                raise TuyaProtocolError("Not connected")
            self._writer.write(data)
            await self._writer.drain()

    async def _negotiate_session_key(self) -> None:
        local_nonce = os.urandom(16)
        if self.version == "3.4":
            enc_nonce = aes_ecb_encrypt(self.local_key, local_nonce)
            pkt = pack_55aa(self._next_seq(), CMD_SESS_KEY_NEG_START, enc_nonce, self.local_key, use_hmac=True)
            await self._send_raw(pkt)
            _cmd, _ret, data = await asyncio.wait_for(self._recv_packet(), timeout=self.timeout)
            remote_nonce = aes_ecb_decrypt(self.local_key, data)[:16]
            rkey_hmac = hmac.new(self.local_key, remote_nonce, hashlib.sha256).digest()
            pkt2 = pack_55aa(
                self._next_seq(),
                CMD_SESS_KEY_NEG_FINISH,
                aes_ecb_encrypt(self.local_key, rkey_hmac),
                self.local_key,
                use_hmac=True,
            )
            await self._send_raw(pkt2)
            xored = bytes(a ^ b for a, b in zip(local_nonce, remote_nonce))
            self.session_key = aes_ecb_encrypt(self.local_key, xored)[:16]
        elif self.version == "3.5":
            pkt = pack_6699(self._next_seq(), CMD_SESS_KEY_NEG_START, local_nonce, self.local_key)
            await self._send_raw(pkt)
            _cmd, _ret, data = await asyncio.wait_for(self._recv_packet(), timeout=self.timeout)
            remote_nonce = data[:16]
            rkey_hmac = hmac.new(self.local_key, remote_nonce, hashlib.sha256).digest()
            pkt2 = pack_6699(self._next_seq(), CMD_SESS_KEY_NEG_FINISH, rkey_hmac, self.local_key)
            await self._send_raw(pkt2)
            xored = bytes(a ^ b for a, b in zip(local_nonce, remote_nonce))
            self.session_key = AESGCM(self.local_key).encrypt(local_nonce[:12], xored, b"")[:16]

    def decode_payload(self, data: bytes) -> dict[str, Any]:
        if not data:
            return {}
        if self.version == "3.5":
            if data.startswith(b"3.5"):
                data = data[15:]
            return self._parse_json(data)
        if data.startswith((b"3.3", b"3.4")):
            data = data[15:]
        if data.startswith(b"{"):
            return self._parse_json(data)
        plain = aes_ecb_decrypt(self.session_key, data)
        if plain.startswith((b"3.3", b"3.4")):
            plain = plain[15:]
        return self._parse_json(plain)

    @staticmethod
    def _parse_json(raw: bytes) -> dict[str, Any]:
        text = raw.decode("utf-8", errors="replace").strip("\x00 ")
        if not text:
            return {}
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return parsed
        return {"raw": parsed}

    def _build_query_packet(self) -> bytes:
        now = int(time.time())
        if self.version == "3.3":
            payload_json = json.dumps(
                {"gwId": self.device_id, "devId": self.device_id, "uid": self.device_id, "t": str(now)},
                separators=(",", ":"),
            ).encode()
            enc = aes_ecb_encrypt(self.session_key, payload_json)
            return pack_55aa(self._next_seq(), CMD_DP_QUERY, enc, use_hmac=False)
        payload_json = json.dumps({"protocol": 4, "t": now, "data": {}}, separators=(",", ":")).encode()
        if self.version == "3.4":
            enc = aes_ecb_encrypt(self.session_key, payload_json)
            return pack_55aa(self._next_seq(), CMD_DP_QUERY_NEW, enc, self.session_key, use_hmac=True)
        return pack_6699(self._next_seq(), CMD_DP_QUERY_NEW, payload_json, self.session_key)

    def _build_control_packet(self, dps: dict[str, Any]) -> bytes:
        now = int(time.time())
        str_dps = {str(k): v for k, v in dps.items()}
        if self.version == "3.3":
            payload_json = json.dumps(
                {"devId": self.device_id, "uid": self.device_id, "t": str(now), "dps": str_dps},
                separators=(",", ":"),
            ).encode()
            enc = b"3.3" + (b"\x00" * 12) + aes_ecb_encrypt(self.session_key, payload_json)
            return pack_55aa(self._next_seq(), CMD_CONTROL, enc, use_hmac=False)
        payload_json = json.dumps(
            {"protocol": 5, "t": now, "data": {"dps": str_dps}},
            separators=(",", ":"),
        ).encode()
        if self.version == "3.4":
            enc = aes_ecb_encrypt(self.session_key, b"3.4" + (b"\x00" * 12) + payload_json)
            return pack_55aa(self._next_seq(), CMD_CONTROL_NEW, enc, self.session_key, use_hmac=True)
        return pack_6699(self._next_seq(), CMD_CONTROL_NEW, payload_json, self.session_key)

    def _build_heartbeat_packet(self) -> bytes:
        if self.version == "3.3":
            return pack_55aa(self._next_seq(), CMD_HEART_BEAT, b"", use_hmac=False)
        if self.version == "3.4":
            return pack_55aa(self._next_seq(), CMD_HEART_BEAT, b"", self.session_key, use_hmac=True)
        return pack_6699(self._next_seq(), CMD_HEART_BEAT, b"", self.session_key)

    def _build_update_dps_packet(self, dp_ids: list[int]) -> bytes:
        payload_json = json.dumps({"dpId": dp_ids}, separators=(",", ":")).encode()
        if self.version == "3.3":
            enc = aes_ecb_encrypt(self.session_key, payload_json)
            return pack_55aa(self._next_seq(), CMD_UPDATEDPS, enc, use_hmac=False)
        if self.version == "3.4":
            enc = aes_ecb_encrypt(self.session_key, payload_json)
            return pack_55aa(self._next_seq(), CMD_UPDATEDPS, enc, self.session_key, use_hmac=True)
        return pack_6699(self._next_seq(), CMD_UPDATEDPS, payload_json, self.session_key)

    async def query_dps(self) -> dict[str, Any]:
        """Request full DP snapshot from the device."""
        if not self.is_connected:
            await self.connect()
        if self._listen_task is not None and not self._listen_task.done():
            loop = asyncio.get_running_loop()
            fut: asyncio.Future[dict[str, Any]] = loop.create_future()
            self._pending_query = fut
            await self._send_raw(self._build_query_packet())
            try:
                return await asyncio.wait_for(fut, timeout=self.timeout)
            except asyncio.TimeoutError:
                await self.disconnect()
                raise
            finally:
                if self._pending_query is fut:
                    self._pending_query = None
        await self._send_raw(self._build_query_packet())
        try:
            _cmd, _ret, data = await asyncio.wait_for(self._recv_packet(), timeout=self.timeout)
        except asyncio.TimeoutError:
            await self.disconnect()
            raise
        decoded = self.decode_payload(data)
        return self._extract_dps(decoded)

    async def set_dps(self, dps: dict[str, Any]) -> None:
        """Send one or more DP updates locally to the device."""
        if not self.is_connected:
            await self.connect()
        _LOGGER.debug("Sending local DPs to %s: %s", self.host, dps)
        await self._send_raw(self._build_control_packet(dps))

    async def update_dps(self, dp_ids: list[int]) -> None:
        """Request the device to refresh specific DP IDs."""
        if not self.is_connected:
            await self.connect()
        await self._send_raw(self._build_update_dps_packet(dp_ids))

    @staticmethod
    def _extract_dps(decoded: dict[str, Any]) -> dict[str, Any]:
        if "dps" in decoded and isinstance(decoded["dps"], dict):
            return {str(k): v for k, v in decoded["dps"].items()}
        if "data" in decoded and isinstance(decoded["data"], dict):
            inner = decoded["data"].get("dps")
            if isinstance(inner, dict):
                return {str(k): v for k, v in inner.items()}
        return {}

    def start_background(
        self,
        on_dps: DpUpdateCallback,
        on_disconnect: Callable[[], None] | None = None,
    ) -> None:
        """Start persistent listener + heartbeat loop with auto-reconnect."""
        self._on_dps = on_dps
        self._on_disconnect = on_disconnect
        self._running = True
        self._listen_task = asyncio.create_task(self._listen_loop(), name=f"havacum_listen_{self.host}")
        self._heartbeat_task = asyncio.create_task(self._heartbeat_loop(), name=f"havacum_hb_{self.host}")

    async def _heartbeat_loop(self) -> None:
        while self._running:
            await asyncio.sleep(HEARTBEAT_INTERVAL)
            if self.is_connected:
                try:
                    await self._send_raw(self._build_heartbeat_packet())
                except Exception as err:
                    _LOGGER.debug("Heartbeat failed for %s: %s", self.host, err)
                    await self.disconnect()

    async def _listen_loop(self) -> None:
        delay = RECONNECT_BASE_DELAY
        while self._running:
            try:
                if not self.is_connected:
                    await self.connect()
                    delay = RECONNECT_BASE_DELAY
                    # Immediately fetch full state on every reconnect
                    await self._send_raw(self._build_query_packet())

                cmd, _ret, data = await asyncio.wait_for(self._recv_packet(), timeout=READ_TIMEOUT)
                if cmd == CMD_HEART_BEAT:
                    continue
                if not data:
                    continue
                decoded = self.decode_payload(data)
                dps = self._extract_dps(decoded)
                if dps:
                    if cmd in (CMD_DP_QUERY, CMD_DP_QUERY_NEW) and self._pending_query and not self._pending_query.done():
                        self._pending_query.set_result(dps)
                    if self._on_dps is not None:
                        res = self._on_dps(dps)
                        if asyncio.iscoroutine(res):
                            await res
            except asyncio.CancelledError:
                break
            except Exception as err:
                _LOGGER.debug("Listener error for %s: %s (retrying in %.1fs)", self.host, err, delay)
                await self.disconnect()
                if self._on_disconnect is not None:
                    self._on_disconnect()
                if self._pending_query and not self._pending_query.done():
                    self._pending_query.set_exception(err)
                await asyncio.sleep(delay)
                delay = min(delay * 2, RECONNECT_MAX_DELAY)
