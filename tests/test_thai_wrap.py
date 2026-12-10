"""Run the patched firmware's own lv_text_get_next_line on Thai text.

Stock LVGL only breaks at break characters and between CJK letters, so a Thai
run without spaces is one word that overflows and is cut at any character,
stranding leading vowels at a line end or following vowels and marks at a line
start. The patch adds cluster-safe Thai break opportunities.
"""
from __future__ import annotations

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "tools"))
import test_thai_device_path as device  # noqa: E402

GET_NEXT_LINE = 0x004A05B4
# Leading vowels precede their consonant; MAI HAN-AKAT and MAITAIKHU always
# take a final consonant, so none of these may end a wrapped line.
LEADING_VOWELS = set("เแโใไ") | {"ั", "็"}
NO_LINE_START = set("ะาำๅฯๆ") | {chr(cp) for cp in (
    0x0E31, *range(0x0E34, 0x0E3B), *range(0x0E47, 0x0E4F))}
SENTENCES = (
    "สวัสดีครับวันนี้อากาศดีมากเราจะไปเที่ยวทะเลกันไหม",
    "เมื่อวานนี้ฉันไปซื้อแอปเปิ้ลที่ตลาดใกล้บ้าน",
    "น้ำตาลทรายแดงกับมะพร้าวอ่อนเย็นๆ ไม่ใส่น้ำแข็งนะคะ",
    "ประเทศไทยมีจังหวัดทั้งหมดเจ็ดสิบเจ็ดจังหวัดฯ",
)


class ThaiLineWrapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        device.ThaiDevicePathTests.setUpClass()
        cls.vm_class = device.ThaiDevicePathTests

    def setUp(self) -> None:
        self.vm = self.vm_class("test_built_chain_wrapper_creates_renderable_runtime_font")
        self.vm.setUp()

    def wrap(self, text: str, size: int = 28, max_width: int = 160) -> list[tuple[str, int]]:
        vm = self.vm
        font = vm.font_arrays()[size]["address"]
        raw = text.encode("utf-8")
        base = vm.utf8(text)
        lines, offset = [], 0
        while offset < len(raw):
            used = vm.alloc(4)
            vm.write_words(device.STACK_TOP, [max_width, used, 0])
            count = vm.call(GET_NEXT_LINE, [base + offset, len(raw) - offset, font, 0])
            self.assertGreater(count, 0, f"no progress at byte {offset}")
            lines.append((raw[offset:offset + count].decode("utf-8"), vm.read_word(used)))
            offset += count
        return lines

    def test_lines_never_strand_vowels_or_marks(self) -> None:
        for size, width in ((20, 120), (28, 160), (36, 200)):
            for text in SENTENCES:
                with self.subTest(size=size, text=text):
                    lines = self.wrap(text, size, width)
                    self.assertEqual("".join(line for line, _ in lines), text)
                    for index, (line, used) in enumerate(lines):
                        stripped = line.rstrip(" ")
                        if index:
                            self.assertNotIn(line[0], NO_LINE_START, lines)
                        if index < len(lines) - 1 and stripped:
                            self.assertNotIn(stripped[-1], LEADING_VOWELS, lines)
                        self.assertLessEqual(used, width, lines)

    def test_short_thai_text_stays_on_one_line(self) -> None:
        self.assertEqual([line for line, _ in self.wrap("สวัสดี", max_width=400)], ["สวัสดี"])


if __name__ == "__main__":
    unittest.main()
