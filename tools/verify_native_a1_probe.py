#!/usr/bin/env python3
"""Replay the prototype's real Thai descriptors and native bitmap callback."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

from native_a1_atlas import NATIVE_BITMAP_THUMB, pack_a1
from font_blob import ALT_START, SIZES
from generate_patch import APP_LOAD_ADDR, APP_PREAMBLE, mainapp
from maitree_shaping import ALIASES, NATIVE, TAG_START, adjustment, record_index, rounded_units, shape_for_preview
from native_font_record import glyph_record
from pixel_codec import decode_native_bitmap
from verify_firmware import verify

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from test_thai_device_path import ThaiDevicePathTests

FONT_WORDS = struct.Struct("<9I")
GLYPH = struct.Struct("<IHHHhhBBIIII")


def find_fonts(main: bytes, atlas_end: int) -> dict[int, tuple[int, int, int]]:
    fonts = {}
    main_end = APP_LOAD_ADDR + len(main)
    for offset in range(0, len(main) - FONT_WORDS.size + 1, 4):
        desc, bitmap, release, _, _, flags, native, fallback, size = FONT_WORDS.unpack_from(main, offset)
        if (bitmap != NATIVE_BITMAP_THUMB or size >= len(SIZES) or release or flags or fallback
                or not atlas_end <= native < main_end or not APP_LOAD_ADDR < desc < atlas_end):
            continue
        if size in fonts:
            raise ValueError(f"Duplicate native Thai font for size {SIZES[size]}")
        fonts[size] = (APP_LOAD_ADDR + offset, desc, native)
    if set(fonts) != set(range(len(SIZES))):
        raise ValueError("Could not find every injected native font")
    return fonts


def points() -> tuple[list[int], set[int]]:
    canonical = [*NATIVE, *range(ALT_START, ALT_START + len(ALIASES))]
    corpus = json.loads((ROOT / "fonts/maitree/shaping-reference.json").read_text())["cases"]
    tagged = {cp for group in corpus.values() for text in group
              for cp in shape_for_preview(text) if cp >= TAG_START}
    return canonical, tagged


def verify_probe(folder: Path, blob: bytes) -> dict[str, int | str]:
    meta = json.loads((folder / "layout.json").read_text())
    ota = (folder / "native-a1-probe-ota.bin").read_bytes()
    _, start, size = mainapp(ota)
    main = ota[start + 128 + APP_PREAMBLE:start + 128 + size]
    if (sha256(main).hexdigest() != meta["main_sha256"] or
            main != (folder / "main.bin").read_bytes()):
        raise ValueError("Prototype OTA, main payload, and manifest disagree")
    return verify_ota(ota, blob, meta, meta["ota_sha256"])


def verify_ota(ota: bytes, blob: bytes, layout: dict, expected_sha256: str) -> dict[str, int | str]:
    verify(ota)
    digest = sha256(ota).hexdigest()
    if digest != expected_sha256:
        raise ValueError("Native A1 OTA digest differs from its manifest")
    _, start, size = mainapp(ota)
    payload = ota[start + 128:start + 128 + size]
    main = payload[APP_PREAMBLE:]
    atlas = int(layout["atlas_address"], 16)
    atlas_end = atlas + layout["atlas"]
    fonts = find_fonts(main, atlas_end)
    canonical, tagged = points()

    vm = ThaiDevicePathTests()
    vm.payload = payload
    vm.setUp()
    # The raw path touches the mapped ITCM page even when draw_buf is null.
    vm.uc.mem_map(0, 0x1000)
    vm.uc.mem_write(0, b"\xa5" * 0x1000)
    descriptor, draw, guarded = vm.alloc(32), vm.alloc(32), vm.alloc(4096 + 16)
    vm.write_words(draw + 16, [guarded + 8])

    for size, (font, desc_cb, native) in fonts.items():
        bits, table, _, _, _, flags = struct.unpack_from("<4I2H", main, native - APP_LOAD_ADDR)
        if bits != atlas or flags >> 9 != 1:
            raise ValueError(f"Unexpected native descriptor at {SIZES[size]} px")
        for codepoint in (*canonical, *sorted(tagged)):
            source, advance, w, h, x, y = glyph_record(blob, size, codepoint)
            expected = decode_native_bitmap(blob, source, w, h)
            dx, dy = adjustment(codepoint)
            index = record_index(codepoint) + 1
            geometry = (font, advance, w, h, x + rounded_units(dx, SIZES[size]),
                        y + rounded_units(dy, SIZES[size]), 1, 0)
            context = f"{SIZES[size]} px U+{codepoint:04X}"
            found = vm.call(desc_cb, [font, descriptor, codepoint, 0])
            fields = GLYPH.unpack(vm.uc.mem_read(descriptor, GLYPH.size))
            if found != 1 or fields[:8] != geometry or fields[8:] != (0, 0, index, 0):
                raise ValueError(f"Native Thai glyph descriptor differs at {context}")

            bitmap_offset = struct.unpack_from("<I", main, table - APP_LOAD_ADDR + index * 16)[0]
            packed = pack_a1(expected, w, h)
            vm.write_words(descriptor + 20, [1])
            pointer = vm.call(NATIVE_BITMAP_THUMB, [descriptor, 0])
            if (pointer != bits + bitmap_offset or not atlas <= pointer <= atlas_end - len(packed)
                    or bytes(vm.uc.mem_read(pointer, len(packed))) != packed):
                raise ValueError(f"Native raw bitmap differs at {context}")
            vm.write_words(descriptor + 20, [0])
            vm.uc.mem_write(guarded, b"\xa5" * (len(expected) + 16))
            dest = vm.call(NATIVE_BITMAP_THUMB, [descriptor, draw])
            pixels = bytes(vm.uc.mem_read(guarded, len(expected) + 16))
            if dest != draw or pixels != b"\xa5" * 8 + expected + b"\xa5" * 8:
                raise ValueError(f"Native draw-buffer pixels or bounds differ at {context}")
    return {"bundle_sha256": digest, "canonical_checks": len(canonical) * len(fonts),
            "contextual_checks": len(tagged) * len(fonts)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("probe", type=Path)
    parser.add_argument("--font", type=Path, default=ROOT / "build/thai_font.bin")
    args = parser.parse_args()
    print(json.dumps(verify_probe(args.probe, args.font.read_bytes()), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
