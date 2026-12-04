import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from build_native_a1_probe import pack_a1


class NativeA1PackingTests(unittest.TestCase):
    def test_packs_continuously_across_odd_width_rows(self):
        pixels = bytes((255, 0, 255, 0, 255, 0, 255, 255, 255))
        self.assertEqual(pack_a1(pixels, 3, 3), bytes.fromhex("ab80"))

    def test_rejects_nonbinary_coverage_and_inconsistent_dimensions(self):
        with self.assertRaises(ValueError):
            pack_a1(bytes((0, 85, 255)), 3, 1)
        with self.assertRaises(ValueError):
            pack_a1(bytes((0, 255)), 3, 1)
