"""The per-version target table is the single source of stock addresses."""
from __future__ import annotations

import hashlib
from pathlib import Path
import re
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import firmware_target  # noqa: E402

ADDRESS = re.compile(r"0x00[4-7][0-9A-Fa-f]{5}")


def _bl_target(pc: int, encoded: bytes) -> int:
    first, second = struct.unpack("<HH", encoded)
    sign = (first >> 10) & 1
    imm10 = first & 0x3FF
    j1, j2 = (second >> 13) & 1, (second >> 11) & 1
    imm11 = second & 0x7FF
    i1, i2 = 1 - (j1 ^ sign), 1 - (j2 ^ sign)
    offset = (sign << 24) | (i1 << 23) | (i2 << 22) | (imm10 << 12) | (imm11 << 1)
    if sign:
        offset -= 1 << 25
    return pc + 4 + offset


class FirmwareTargetTableTests(unittest.TestCase):
    def setUp(self):
        self.target = firmware_target.load()

    def test_current_target_is_declared_once(self):
        current = (ROOT / "patches/targets/CURRENT").read_text().strip()
        self.assertEqual(self.target.version, current)
        self.assertEqual(self.target.stock_file, f"g2_{current}.bin")

    def test_compiler_defines_cover_every_stock_address(self):
        defines = dict(flag[2:].split("=", 1) for flag in self.target.compiler_defines())
        self.assertEqual(
            set(defines),
            {"STOCK_CHAIN_BUILD_THUMB", "LV_MALLOC_THUMB", "STOCK_DECODE_SLOT_INDIRECT",
             "STOCK_UTF8_DECODE_THUMB", "STOCK_IS_A_WORD_THUMB",
             "STOCK_GLYPH_DSC_RESUME_LO16",
             "STOCK_GLYPH_DSC_RESUME_HI16", "STOCK_SETTINGS_SEND_THUMB",
             "STOCK_SETTINGS_BUFFER", "STOCK_SETTINGS_CAPACITY",
             "STOCK_FONT_ROOT_BG", "STOCK_FONT_ROOT_FG"},
        )
        resume = self.target.glyph_lookup.address + 4 | 1
        self.assertEqual(int(defines["STOCK_GLYPH_DSC_RESUME_LO16"], 16), resume & 0xFFFF)
        self.assertEqual(int(defines["STOCK_GLYPH_DSC_RESUME_HI16"], 16), resume >> 16)
        self.assertEqual(int(defines["LV_MALLOC_THUMB"].rstrip("u"), 16),
                         self.target.lv_malloc.address | 1)

    def test_injected_sources_carry_no_stock_addresses(self):
        for path in sorted((ROOT / "patches").glob("thai_*.[ch]")):
            code = re.sub(r"/\*.*?\*/", "", path.read_text(), flags=re.S)
            with self.subTest(path=path.name):
                self.assertEqual(ADDRESS.findall(code), [])

    def test_anchors_match_authenticated_stock_image(self):
        stock = ROOT / ".cache" / self.target.stock_file
        if not stock.exists():
            self.skipTest("stock firmware cache absent")
        image = stock.read_bytes()
        self.assertEqual(hashlib.sha256(image).hexdigest(), self.target.stock_sha256)
        delta = self.target.file_delta
        anchors = [*self.target.chain_calls, self.target.text_helper,
                   self.target.glyph_lookup, self.target.word_break,
                   self.target.settings_hook,
                   self.target.lv_malloc, self.target.native_bitmap]
        for anchor in anchors:
            with self.subTest(address=hex(anchor.address)):
                offset = anchor.address - delta
                self.assertEqual(image[offset:offset + len(anchor.expect)], anchor.expect)
        for call in self.target.chain_calls:
            with self.subTest(chain_call=hex(call.address)):
                self.assertEqual(_bl_target(call.address, call.expect),
                                 self.target.chain_build_thumb & ~1)
        word_break = self.target.word_break
        self.assertEqual(_bl_target(word_break.address, word_break.expect),
                         self.target.is_a_word)
        settings = self.target.settings_hook
        self.assertEqual(_bl_target(settings.address, settings.expect),
                         self.target.settings_send)

        def word(address: int) -> int:
            return struct.unpack_from("<I", image, address - delta)[0]

        # The responder loads its reply buffer, and font init stores both chain
        # roots, through these literals.
        self.assertEqual(word(self.target.settings_buffer_literal), self.target.settings_buffer)
        for slot, literal in zip(self.target.font_root_slots, self.target.font_root_literals):
            with self.subTest(font_root=hex(slot)):
                self.assertEqual(word(literal), slot)


if __name__ == "__main__":
    unittest.main()
