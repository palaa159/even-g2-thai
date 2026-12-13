"""Firmware identity (field 100) and on-glasses self-test (field 120).

The patched settings responder appends two protobuf fields to the sid 0x09
settings READ reply before it is sent. These tests call the injected wrapper in
the built image under Unicorn, with the stock sender stubbed to return the
length it was given, and decode what was appended.
"""
from __future__ import annotations

import json
from pathlib import Path
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "tools"))
import firmware_target  # noqa: E402
import test_thai_device_path as device  # noqa: E402
import read_thai_info  # noqa: E402

TARGET = firmware_target.load()
REVISION = b"g2-thai/1"
STATUS_MAGIC = b"TH"
ALL_TESTS = 0x1F  # glyph, shaping, break rule, CJK preserved, decoder slot
STOCK_PREFIX = bytes.fromhex("08011000")  # commandId=1, magic=0


def read_varint(data: bytes, pos: int) -> tuple[int, int]:
    value = shift = 0
    while True:
        byte = data[pos]
        pos += 1
        value |= (byte & 0x7F) << shift
        if not byte & 0x80:
            return value, pos
        shift += 7


def fields(data: bytes) -> dict[int, bytes | int]:
    out, pos = {}, 0
    while pos < len(data):
        key, pos = read_varint(data, pos)
        number, wire = key >> 3, key & 7
        if wire == 0:
            out[number], pos = read_varint(data, pos)
        elif wire == 2:
            size, pos = read_varint(data, pos)
            out[number] = data[pos:pos + size]
            pos += size
        else:
            raise AssertionError(f"unexpected wire type {wire}")
    return out


class ThaiInfoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        device.ThaiDevicePathTests.setUpClass()
        spec = json.loads((ROOT / "patches/thai_patches.json").read_text())
        cls.wrapper = int(spec["metadata"]["settings_wrapper_address"], 16)

    def setUp(self) -> None:
        self.vm = device.ThaiDevicePathTests("test_built_chain_wrapper_creates_renderable_runtime_font")
        self.vm.setUp()
        # Stub the stock sender as `movs r0, r3; bx lr` so it returns the length.
        self.vm.uc.mem_write(TARGET.settings_send, bytes.fromhex("18007047"))
        self.buffer = TARGET.settings_buffer
        self.vm.write_words(TARGET.font_root_slots[0], [0])
        self.vm.write_words(TARGET.font_root_slots[1], [0])

    def attach_thai_to_background(self) -> None:
        root = self.vm.alloc(36)
        words = [0] * 9
        words[3] = 43
        words[7] = self.vm.font_arrays()[28]["address"]
        self.vm.write_words(root, words)
        self.vm.write_words(TARGET.font_root_slots[0], [root])
        other = self.vm.alloc(36)
        self.vm.write_words(other, [0] * 9)
        self.vm.write_words(TARGET.font_root_slots[1], [other])

    def respond(self, sid: int = 9, buffer: int | None = None, body: bytes = STOCK_PREFIX) -> bytes:
        address = self.buffer if buffer is None else buffer
        self.vm.uc.mem_write(address, body + bytes(TARGET.settings_capacity - len(body)))
        length = self.vm.call(self.wrapper, [1, sid, address, len(body)])
        return bytes(self.vm.uc.mem_read(address, length))

    def test_reply_keeps_stock_fields_and_adds_revision(self) -> None:
        reply = fields(self.respond())
        self.assertEqual(reply[1], 1)
        self.assertEqual(reply[2], 0)
        self.assertEqual(reply[100], REVISION)

    def test_self_test_passes_and_counts_attached_chains(self) -> None:
        self.attach_thai_to_background()
        status = fields(self.respond())[120]
        self.assertEqual(status[:3], STATUS_MAGIC + b"\x01")
        self.assertEqual(status[3], ALL_TESTS, f"self-test bits {status[3]:#04x}")
        self.assertEqual((status[4], status[5]), (1, 2))  # Thai on 1 of 2 chains

    def test_other_services_and_buffers_are_untouched(self) -> None:
        self.assertEqual(self.respond(sid=0x10), STOCK_PREFIX)
        other = self.vm.alloc(TARGET.settings_capacity)
        self.assertEqual(self.respond(buffer=other), STOCK_PREFIX)

    def test_nearly_full_buffer_is_sent_unchanged(self) -> None:
        body = STOCK_PREFIX + bytes.fromhex("1a") + bytes([TARGET.settings_capacity - 10]) + \
            bytes(TARGET.settings_capacity - 10)
        self.assertEqual(self.respond(body=body), body)

    def test_decoder_reads_emulated_reply(self) -> None:
        self.attach_thai_to_background()
        result = read_thai_info.decode_reply(self.respond())
        self.assertEqual(result["firmware"], "g2-thai")
        self.assertEqual(result["revision"], REVISION.decode())
        self.assertTrue(result["self_test_passed"], result)
        self.assertEqual((result["chains_with_thai"], result["chains_present"]), (1, 2))


class ReadThaiInfoToolTests(unittest.TestCase):
    def test_crc_matches_ccitt_false_check_value(self) -> None:
        self.assertEqual(read_thai_info.crc16_ccitt_false(b"123456789"), 0x29B1)

    def test_request_frame_layout(self) -> None:
        frame = read_thai_info.request_frame(seq=7)
        self.assertEqual(frame[:8], bytes((0xAA, 0x21, 7, 6, 1, 1, 0x09, 0x20)))
        self.assertEqual(frame[8:12], STOCK_PREFIX)
        crc = read_thai_info.crc16_ccitt_false(STOCK_PREFIX)
        self.assertEqual(frame[12:], bytes((crc & 0xFF, crc >> 8)))

    def test_reply_frame_round_trip_and_bad_crc(self) -> None:
        payload = STOCK_PREFIX
        crc = read_thai_info.crc16_ccitt_false(payload)
        frame = bytes((0xAA, 0x12, 1, len(payload) + 2, 1, 1, 0x09, 0)) + payload + bytes((crc & 0xFF, crc >> 8))
        self.assertEqual(read_thai_info.parse_frame(frame), (0x09, 1, 1, payload))
        with self.assertRaises(ValueError):
            read_thai_info.parse_frame(frame[:-1] + bytes((frame[-1] ^ 1,)))

    def test_stock_reply_is_reported_as_stock(self) -> None:
        self.assertEqual(read_thai_info.decode_reply(STOCK_PREFIX)["firmware"], "stock or unknown")


if __name__ == "__main__":
    unittest.main()
