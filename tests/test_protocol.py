"""Unit tests for the pure-Python Tuya LAN & Laser vacuum protocol modules."""
from __future__ import annotations

import base64
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "custom_components" / "havacum" / "protocol"))

from laser_protocol import (  # noqa: E402
    CMD_CUSTOM_ROOM_CLEAN,
    CMD_CUSTOM_ROOM_CLEAN_REPLY,
    CMD_PARTITION_DIVISION,
    CMD_PARTITION_MERGE,
    CMD_ROOM_CLEAN,
    CMD_ROOM_ORDER,
    CMD_SET_ROOM_NAME,
    CMD_USE_MAP,
    CMD_USE_MAP_REPLY,
    CMD_VIRTUAL_AREA,
    CMD_VIRTUAL_WALL,
    RestrictedZone,
    VirtualWall,
    ZONE_MODE_NO_GO,
    ZONE_MODE_NO_MOP,
    decode_command_trans,
    decode_room_clean_0x59,
    decode_room_names_0x25,
    decode_virtual_areas_0x39,
    decode_virtual_walls_0x13,
    encode_partition_division_0x1c,
    encode_partition_merge_0x1e,
    encode_raw_hex,
    encode_room_clean_0x14,
    encode_room_clean_0x58,
    encode_room_order_0x26,
    encode_set_room_name_0x24,
    encode_use_map_0x2e,
    encode_virtual_areas_0x38,
    encode_virtual_walls_0x12,
)
from map_parser import (  # noqa: E402
    extract_map_metadata,
    lz4_decompress_block,
    parse_tuya_map_bin,
    render_placeholder_png,
    render_tuya_map_png,
)
from slam_archive import (  # noqa: E402
    is_slam_tar_gz,
    read_slam_area_setting,
    read_slam_rooms,
    update_slam_area_setting,
)
from tuya_client import (  # noqa: E402
    PREFIX_55AA,
    SUFFIX_55AA,
    aes_ecb_decrypt,
    aes_ecb_encrypt,
    pack_55aa,
)


class TestTuyaCryptoAndFraming(unittest.TestCase):
    def test_aes_ecb_roundtrip(self) -> None:
        key = b"0123456789abcdef"
        plaintext = b'{"dps":{"1":true,"9":"strong"}}'
        ciphertext = aes_ecb_encrypt(key, plaintext)
        self.assertNotEqual(ciphertext, plaintext)
        self.assertEqual(aes_ecb_decrypt(key, ciphertext), plaintext)

    def test_pack_55aa_crc32(self) -> None:
        pkt = pack_55aa(seq=1, cmd=0x0A, payload=b"hello", use_hmac=False)
        prefix, seq, cmd, length = struct.unpack(">IIII", pkt[:16])
        self.assertEqual(prefix, PREFIX_55AA)
        self.assertEqual(seq, 1)
        self.assertEqual(cmd, 0x0A)
        self.assertEqual(length, len(b"hello") + 8)
        suffix = struct.unpack(">I", pkt[-4:])[0]
        self.assertEqual(suffix, SUFFIX_55AA)


class TestLaserProtocol(unittest.TestCase):
    def test_encode_decode_room_clean_v1(self) -> None:
        b64 = encode_room_clean_0x14([1, 3], clean_times=2, protocol_version=1)
        frame = decode_command_trans(b64)
        self.assertIsNotNone(frame)
        assert frame is not None
        self.assertEqual(frame.protocol_version, 1)
        self.assertEqual(frame.cmd, CMD_ROOM_CLEAN)
        self.assertEqual(frame.data, bytes([2, 2, 1, 3]))
        self.assertTrue(frame.checksum_valid)

    def test_encode_decode_room_clean_v0(self) -> None:
        b64 = encode_room_clean_0x14([5], clean_times=1, protocol_version=0)
        frame = decode_command_trans(b64)
        self.assertIsNotNone(frame)
        assert frame is not None
        self.assertEqual(frame.protocol_version, 0)
        self.assertEqual(frame.cmd, CMD_ROOM_CLEAN)
        self.assertEqual(frame.data, bytes([1, 1, 5]))
        self.assertTrue(frame.checksum_valid)

    def test_encode_decode_use_map_with_local_url(self) -> None:
        url = "http://192.168.1.50:8123/api/havacum/maps/piso_abajo.bin"
        b64 = encode_use_map_0x2e(map_id=42, url=url, protocol_version=1)
        frame = decode_command_trans(b64)
        self.assertIsNotNone(frame)
        assert frame is not None
        self.assertEqual(frame.cmd, CMD_USE_MAP)
        self.assertTrue(frame.checksum_valid)
        self.assertIn(url.encode("utf-8"), frame.data)
        self.assertTrue(any(url in s for s in frame.ascii_strings))

    def test_encode_raw_hex(self) -> None:
        b64 = encode_raw_hex("aa 00 04 14 01 01 02 18")
        self.assertEqual(base64.b64decode(b64), bytes.fromhex("aa00041401010218"))

    def test_encode_decode_restricted_zones(self) -> None:
        zones = [
            RestrictedZone.from_rect(100, 200, 250, 350, mode=ZONE_MODE_NO_GO, name="Arbol"),
            RestrictedZone.from_rect(-50, 10, 40, 80, mode=ZONE_MODE_NO_MOP, name="Cables"),
        ]
        b64 = encode_virtual_areas_0x38(zones, protocol_version=1)
        frame = decode_command_trans(b64)
        self.assertIsNotNone(frame)
        assert frame is not None
        self.assertEqual(frame.cmd, CMD_VIRTUAL_AREA)
        self.assertTrue(frame.checksum_valid)
        self.assertIn(b"Arbol", frame.data)
        self.assertIn(b"Cables", frame.data)

    def test_encode_decode_virtual_walls(self) -> None:
        walls = [VirtualWall(10, 20, 300, 20)]
        b64 = encode_virtual_walls_0x12(walls, protocol_version=1)
        frame = decode_command_trans(b64)
        self.assertIsNotNone(frame)
        assert frame is not None
        self.assertEqual(frame.cmd, CMD_VIRTUAL_WALL)
        self.assertTrue(frame.checksum_valid)
        self.assertEqual(frame.data[0], 1)

    def test_conga_9590_real_captured_frames(self) -> None:
        # Real 0x59 reply from Conga 9590: 2 rooms [1, 3], 1x, suction=2(normal), water=1(low), boost=0, mop=1
        frame_59 = decode_command_trans("qgEAAAALWQECAQMBAQIBAAFm")
        self.assertIsNotNone(frame_59)
        assert frame_59 is not None
        self.assertTrue(frame_59.checksum_valid)
        self.assertEqual(frame_59.cmd, CMD_CUSTOM_ROOM_CLEAN_REPLY)
        parsed = decode_room_clean_0x59(frame_59)
        self.assertEqual(
            parsed,
            {
                "subversion": 1,
                "room_ids": [1, 3],
                "mode_flag": 1,
                "clean_times": 1,
                "suction": 2,
                "water_level": 1,
                "auto_boost": False,
                "mop_enable": True,
            },
        )

        # Verify our 0x58 encoder produces identical data payload to the real 0x59 reply
        b64_58 = encode_room_clean_0x58([1, 3], clean_times=1, suction=2, water_level=1, auto_boost=False, mop_enable=True)
        frame_58 = decode_command_trans(b64_58)
        assert frame_58 is not None
        self.assertEqual(frame_58.cmd, CMD_CUSTOM_ROOM_CLEAN)
        self.assertEqual(frame_58.data, frame_59.data)
        self.assertTrue(frame_58.checksum_valid)

        # Real 0xAB map switch ACK (0x2F = 0x01)
        frame_2f = decode_command_trans("qwAAAAACLwEw")
        assert frame_2f is not None
        self.assertEqual(frame_2f.cmd, CMD_USE_MAP_REPLY)
        self.assertEqual(frame_2f.data, b"\x01")
        self.assertTrue(frame_2f.checksum_valid)

        # Real 0x39 restricted zone captured from Conga 9590
        frame_39 = decode_command_trans("qgEAAAApOQEBAAT6wQGo/AwARfuo/+f6XgFLAAAAAAAAAAAAAAAAAAAAAAAAAAAd")
        assert frame_39 is not None
        self.assertTrue(frame_39.checksum_valid)
        zones = decode_virtual_areas_0x39(frame_39)
        self.assertIsNotNone(zones)
        assert zones is not None
        self.assertEqual(len(zones), 1)
        self.assertEqual(zones[0].mode, ZONE_MODE_NO_GO)
        self.assertEqual(zones[0].points, [(-1343, 424), (-1012, 69), (-1112, -25), (-1442, 331)])

        # Real 0x13 virtual walls captured from Conga 9590 (0 walls)
        frame_13 = decode_command_trans("qgEAAAACEwAT")
        assert frame_13 is not None
        self.assertEqual(decode_virtual_walls_0x13(frame_13), [])

    def test_split_merge_rename_order_rooms(self) -> None:
        # Split room 2 along (-100, 0) -> (100, 0)
        f_split = decode_command_trans(encode_partition_division_0x1c(2, -100, 0, 100, 0))
        assert f_split is not None
        self.assertEqual(f_split.cmd, CMD_PARTITION_DIVISION)
        self.assertTrue(f_split.checksum_valid)
        self.assertEqual(f_split.data[0], 2)

        # Merge rooms 2 and 5
        f_merge = decode_command_trans(encode_partition_merge_0x1e(2, 5))
        assert f_merge is not None
        self.assertEqual(f_merge.cmd, CMD_PARTITION_MERGE)
        self.assertTrue(f_merge.checksum_valid)
        self.assertEqual(f_merge.data, bytes([2, 5]))

        # Rename rooms (roundtrip encode 0x24 -> decode 0x25)
        f_name = decode_command_trans(encode_set_room_name_0x24({1: "Cocina", 3: "Comedor"}))
        assert f_name is not None
        self.assertEqual(f_name.cmd, CMD_SET_ROOM_NAME)
        self.assertTrue(f_name.checksum_valid)
        self.assertEqual(decode_room_names_0x25(f_name), {1: "Cocina", 3: "Comedor"})

        # Room cleaning order
        f_ord = decode_command_trans(encode_room_order_0x26([3, 1, 7]))
        assert f_ord is not None
        self.assertEqual(f_ord.cmd, CMD_ROOM_ORDER)
        self.assertTrue(f_ord.checksum_valid)
        self.assertEqual(f_ord.data, bytes([3, 3, 1, 7]))

    def test_invalid_room_clean_args(self) -> None:
        with self.assertRaises(ValueError):
            encode_room_clean_0x14([])
        with self.assertRaises(ValueError):
            encode_room_clean_0x14([1], clean_times=5)


class TestMapParserAndPng(unittest.TestCase):
    def test_lz4_decompress_literals_and_match(self) -> None:
        # 4 literals "ABCD", match offset=4, len=4+4=8 -> "ABCDABCDABCD"
        compressed = bytes([0x44]) + b"ABCD" + bytes([0x04, 0x00])
        self.assertEqual(lz4_decompress_block(compressed), b"ABCDABCDABCD")

    def test_parse_uncompressed_tuya_bin_and_render_png(self) -> None:
        # Synthetic 4x4 v1 Tuya map with 1 named room ("Cocina")
        w, h = 4, 4
        pixels = bytes([(1 << 3) | 7] * (w * h))
        room_rec = bytearray(47)
        struct.pack_into(">HH", room_rec, 0, 1, 1)  # room_id=1, order=1
        name = b"Cocina"
        room_rec[26] = len(name)
        room_rec[27 : 27 + len(name)] = name
        room_rec[46] = 0  # 0 vertices
        tail = bytes([1, 1]) + bytes(room_rec)
        payload = pixels + tail
        # 24-byte v1 header: ver(1), id(2), stable(1), w(2), h(2), ox(2), oy(2), res(2), cx(2), cy(2), len_before(4), len_after(2)
        header = struct.pack(">BHBHHhhHhhIH", 1, 7, 1, w, h, 2, 2, 5, 1, 1, len(payload), 0)
        self.assertEqual(len(header), 24)

        parsed = parse_tuya_map_bin(header + payload)
        self.assertIsNotNone(parsed)
        assert parsed is not None
        self.assertEqual(parsed.map_id, 7)
        self.assertEqual(len(parsed.rooms), 1)
        self.assertEqual(parsed.rooms[0].name, "Cocina")

        png = render_tuya_map_png(
            parsed,
            restricted_zones=[{"mode": 0, "points": [[0, 0], [10, 0], [10, 10], [0, 10]]}],
        )
        self.assertTrue(png.startswith(b"\x89PNG\r\n\x1a\n"))

    def test_v2_tenths_pixel_zone_and_charger_overlay(self) -> None:
        # Synthetic 40x40 v2 Tuya map with origin=(200, 200) -> (20.0, 20.0) and charger=(200, 200)
        w, h = 40, 40
        pixels = bytes([(1 << 3) | 7] * (w * h))
        tail = bytes([1, 0])
        payload = pixels + tail
        header = struct.pack(">BHBHHhhHhhIH", 2, 123, 1, w, h, 200, 200, 5, 200, 200, len(payload), 0)
        parsed = parse_tuya_map_bin(header + payload)
        assert parsed is not None
        png = render_tuya_map_png(
            parsed,
            restricted_zones=[{"mode": 0, "points": [[-50, 50], [50, 50], [50, -50], [-50, -50]]}],
        )
        self.assertTrue(png.startswith(b"\x89PNG\r\n\x1a\n"))

    def test_render_placeholder_png_with_zones(self) -> None:
        png = render_placeholder_png(
            restricted_zones=[{"mode": 0, "points": [[-1343, 424], [-1012, 69], [-1112, -25], [-1442, 331]]}]
        )
        self.assertTrue(png.startswith(b"\x89PNG\r\n\x1a\n"))

    def test_extract_map_metadata_and_rle(self) -> None:
        w, h = 6, 4
        pixels = bytearray(w * h)
        for y in range(h):
            for x in range(w):
                rid = 1 if x < 3 else 2
                pixels[y * w + x] = (rid << 3) | 7
        tail = bytes([1, 0])
        payload = bytes(pixels) + tail
        header = struct.pack(">BHBHHhhHhhIH", 2, 99, 1, w, h, 30, 20, 5, 30, 20, len(payload), 0)
        parsed = parse_tuya_map_bin(header + payload)
        assert parsed is not None
        meta = extract_map_metadata(parsed, room_names_override={1: "Cuina", 2: "Menjador"})
        self.assertEqual(meta["width"], w)
        self.assertEqual(meta["height"], h)
        self.assertEqual(meta["ox"], 3.0)
        self.assertEqual(meta["oy"], 2.0)
        self.assertEqual(meta["coord_div"], 10.0)
        self.assertTrue(meta["base_png"].startswith(b"\x89PNG\r\n\x1a\n"))
        self.assertEqual([r["name"] for r in meta["rooms"]], ["Cuina", "Menjador"])
        # Verify RLE decodes to exact total pixel count
        rle = meta["room_rle"]
        self.assertEqual(sum(rle[1::2]), w * h)


class TestSlamArchivePersistence(unittest.TestCase):
    def test_update_slam_area_setting_roundtrip(self) -> None:
        import gzip
        import io
        import json
        import tarfile
        import tempfile

        area_init = {
            "autoAreaValue": [
                {"id": 1, "name": "Safreig", "cleanOrder": 0},
                {"id": 2, "name": "Estudi", "cleanOrder": 0},
            ],
            "mapId": -1,
            "value": [],
        }
        buf = io.BytesIO()
        with tarfile.open(fileobj=buf, mode="w") as tf:
            area_b = json.dumps(area_init).encode("utf-8")
            ti = tarfile.TarInfo("./AreaSetting")
            ti.size = len(area_b)
            tf.addfile(ti, io.BytesIO(area_b))
            grid_b = b"FAKE_GRID_DATA_12345"
            ti2 = tarfile.TarInfo("./Grid.map")
            ti2.size = len(grid_b)
            tf.addfile(ti2, io.BytesIO(grid_b))

        with tempfile.TemporaryDirectory() as tmpdir:
            slam_path = Path(tmpdir) / "test_slam.bin"
            slam_path.write_bytes(gzip.compress(buf.getvalue()))
            self.assertTrue(is_slam_tar_gz(slam_path))
            self.assertEqual(read_slam_rooms(slam_path), {1: "Safreig", 2: "Estudi"})

            updated = update_slam_area_setting(
                slam_path,
                zones=[{"mode": 0, "points": [[-1343, 424], [-1012, 69], [-1112, -25], [-1442, 331]]}],
                room_names={2: "Despatx"},
                room_order=[2, 1],
            )
            self.assertTrue(updated)
            # Backup must exist and contain original untouched bytes
            bak = slam_path.with_suffix(".bin.bak")
            self.assertTrue(bak.is_file())
            self.assertEqual(read_slam_rooms(bak), {1: "Safreig", 2: "Estudi"})

            # Updated archive must have exact x5 mm coordinates, renamed room, order, AND preserved Grid.map
            area_after = read_slam_area_setting(slam_path)
            assert area_after is not None
            self.assertEqual(len(area_after["value"]), 1)
            self.assertEqual(
                area_after["value"][0]["vertexs"],
                [[-6715, 2120], [-5060, 345], [-5560, -125], [-7210, 1655]],
            )
            self.assertEqual(area_after["value"][0]["forbidType"], "all")
            self.assertEqual(read_slam_rooms(slam_path), {1: "Safreig", 2: "Despatx"})
            orders = {e["id"]: e["cleanOrder"] for e in area_after["autoAreaValue"]}
            self.assertEqual(orders, {2: 1, 1: 2})

            with tarfile.open(fileobj=io.BytesIO(gzip.decompress(slam_path.read_bytes())), mode="r:*") as tf:
                grid_read = tf.extractfile("./Grid.map").read()
            self.assertEqual(grid_read, b"FAKE_GRID_DATA_12345")


class TestFaultBitmapDecoding(unittest.TestCase):
    def test_decode_fault_bitmap(self) -> None:
        sys.path.insert(0, str(ROOT / "custom_components" / "havacum"))
        from const import FAULT_LABELS, decode_fault_bitmap  # noqa: E402

        self.assertEqual(len(FAULT_LABELS), 30)
        self.assertEqual(decode_fault_bitmap(0), [])
        self.assertEqual(decode_fault_bitmap(1 << 16), ["dustbox_full"])
        self.assertEqual(decode_fault_bitmap(1 << 20), ["pick_up"])
        self.assertEqual(decode_fault_bitmap((1 << 16) | (1 << 22)), ["dustbox_full", "water_box_empty"])
        self.assertEqual(decode_fault_bitmap(1 << 31), ["bit_31"])


if __name__ == "__main__":
    unittest.main()
