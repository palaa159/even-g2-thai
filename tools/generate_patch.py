#!/usr/bin/env python3
"""Compile the Thai hook and emit a deterministic stock-to-Thai patch spec."""

from __future__ import annotations

import argparse
import hashlib
import json
import struct
import subprocess
import sys
import zlib
from pathlib import Path
from pixel_codec import decode_native_bitmap
from native_font_record import unpack_record, RECORD_SIZE
from native_a1_atlas import (
    DESCRIPTOR_MAGIC, NATIVE_BITMAP_ANCHOR, NATIVE_BITMAP_THUMB,
    NATIVE_FONT_DESCRIPTOR, build_atlas,
)
from maitree_shaping import GLYPH_COUNT
from firmware_layout import (  # noqa: F401 - re-exported for existing callers
    APP_LOAD_ADDR, APP_MAX_END, APP_PREAMBLE, MAINAPP_SUFFIX, crc32c_msb, mainapp,
)
import firmware_target

TARGET = firmware_target.load()
STOCK_SHA256 = TARGET.stock_sha256
FONT_SOURCE = Path(__file__).resolve().parents[1] / "fonts/maitree/Maitree-ExtraLight.ttf"
FONT_SHA256 = hashlib.sha256(FONT_SOURCE.read_bytes()).hexdigest()
FONT_SOURCE_COMMIT = "google/fonts:bd8f81ddb5c74d5c8897b36ad88b440266245103"
G2_FILE_DELTA = TARGET.file_delta
FONT_DSC_MAGIC = 0xA11D0001
FONT_BITMAP_MAGIC = 0xA11D0002
FONT_DATA_MAGIC = 0xA11D0003
NATIVE_A1_FLAG = "-DTHAI_NATIVE_A1_PROBE=1"
A1_DIRECT_METRICS_FLAG = "-DTHAI_A1_DIRECT_METRICS=1"
A1_FAST_DECODE_FLAG = "-DTHAI_A1_FAST_DECODE=1"
DEFAULT_A1_FLAGS = (NATIVE_A1_FLAG, A1_DIRECT_METRICS_FLAG, A1_FAST_DECODE_FLAG)
HOOK_SITES = {anchor.address: anchor.expect for anchor in TARGET.chain_calls}
TEXT_HELPER_SITE = (TARGET.text_helper.address, TARGET.text_helper.expect)
GLYPH_LOOKUP_SITE = (TARGET.glyph_lookup.address, TARGET.glyph_lookup.expect)
LV_MALLOC_SITE = (TARGET.lv_malloc.address, TARGET.lv_malloc.expect)


def align_up(value: int, alignment: int = 4) -> int:
    return (value + alignment - 1) & ~(alignment - 1)


def mram_addr(payload_offset: int) -> int:
    return APP_LOAD_ADDR + payload_offset - APP_PREAMBLE


def encode_bl(pc: int, target: int) -> bytes:
    displacement = target - (pc + 4)
    if displacement & 1 or not -(1 << 24) <= displacement < (1 << 24):
        raise ValueError(f"invalid Thumb BL {pc:#x} -> {target:#x}")
    immediate = (displacement >> 1) & 0xFFFFFF
    sign = (immediate >> 23) & 1
    i1 = (immediate >> 22) & 1
    i2 = (immediate >> 21) & 1
    imm10 = (immediate >> 11) & 0x3FF
    imm11 = immediate & 0x7FF
    j1 = (~(i1 ^ sign)) & 1
    j2 = (~(i2 ^ sign)) & 1
    first = 0xF000 | (sign << 10) | imm10
    second = 0xD000 | (j1 << 13) | (j2 << 11) | imm11
    return struct.pack("<HH", first, second)


def encode_bw(pc: int, target: int) -> bytes:
    displacement = target - (pc + 4)
    if displacement & 1 or not -(1 << 24) <= displacement < (1 << 24):
        raise ValueError(f"invalid Thumb B.W {pc:#x} -> {target:#x}")
    immediate = (displacement >> 1) & 0xFFFFFF
    sign = (immediate >> 23) & 1
    i1 = (immediate >> 22) & 1
    i2 = (immediate >> 21) & 1
    imm10 = (immediate >> 11) & 0x3FF
    imm11 = immediate & 0x7FF
    j1 = (~(i1 ^ sign)) & 1
    j2 = (~(i2 ^ sign)) & 1
    first = 0xF000 | (sign << 10) | imm10
    second = 0x9000 | (j1 << 13) | (j2 << 11) | imm11
    return struct.pack("<HH", first, second)


def compile_hook(helper: Path, source: Path, *compiler_flags: str) -> dict[str, object]:
    process = subprocess.run(
        [sys.executable, str(helper), str(source), "--json",
         *TARGET.compiler_defines(), *compiler_flags],
        check=False,
        capture_output=True,
        text=True,
    )
    if process.returncode:
        raise RuntimeError(process.stderr or process.stdout)
    return json.loads(process.stdout)


def function_offset(build: dict[str, object], name: str) -> int:
    for function in build["functions"]:
        if function["name"] == name:
            return int(function["offset"])
    raise ValueError(f"compiled function missing: {name}")


def replace_words(blob: bytearray, old: int, new: int, expected: int) -> None:
    needle = struct.pack("<I", old)
    replacement = struct.pack("<I", new)
    offsets = []
    cursor = 0
    while True:
        offset = blob.find(needle, cursor)
        if offset < 0:
            break
        offsets.append(offset)
        cursor = offset + 4
    if len(offsets) != expected:
        raise ValueError(f"magic {old:#x}: expected {expected} occurrences, got {len(offsets)}")
    for offset in offsets:
        blob[offset : offset + 4] = replacement


def build_spec(
    stock: bytes, font_blob: bytes, build: dict[str, object], *, native_a1: bool = False,
) -> dict[str, object]:
    if hashlib.sha256(stock).hexdigest() != STOCK_SHA256:
        raise ValueError("stock firmware SHA-256 mismatch")
    if struct.unpack_from("<IHHHHI", font_blob) != (0x49414854, 5, 8, GLYPH_COUNT, RECORD_SIZE, 80):
        raise ValueError("expected full-resolution A1 pixel font and eight metric sets")
    records_end = 80 + 8 * GLYPH_COUNT * RECORD_SIZE
    if len(font_blob) < records_end:
        raise ValueError("incomplete pixel font metric tables")
    palette_offset = struct.unpack_from("<H", font_blob, 22)[0]
    if palette_offset != records_end or palette_offset + 2 > len(font_blob):
        raise ValueError("invalid pixel font palette position")
    palette_count = struct.unpack_from("<H", font_blob, palette_offset)[0]
    bitmap_start = palette_offset + 2 + palette_count
    if not 1 <= palette_count <= 256 or bitmap_start > len(font_blob):
        raise ValueError("invalid pixel font palette size")
    for size_index in range(8):
        if struct.unpack_from("<H", font_blob, 22 + size_index * 8)[0] != palette_offset:
            raise ValueError("pixel font palette metadata mismatch")
    for index in range(8 * GLYPH_COUNT):
        offset, _, width, height, _, _ = unpack_record(font_blob, 80 + index * RECORD_SIZE)
        if not width:
            continue
        if not height or offset < bitmap_start:
            raise ValueError("invalid pixel font bitmap record")
        decode_native_bitmap(font_blob, offset, width, height)
    malloc_address, malloc_expected = LV_MALLOC_SITE
    malloc_offset = malloc_address - G2_FILE_DELTA
    malloc_actual = bytes(stock[malloc_offset : malloc_offset + len(malloc_expected)])
    if malloc_actual != malloc_expected:
        raise ValueError(
            f"lv_malloc {malloc_address:#x}: expected {malloc_expected.hex()}, "
            f"got {malloc_actual.hex()}"
        )
    index, component_offset, old_size = mainapp(stock)
    if component_offset + 128 + old_size != len(stock):
        raise ValueError("main app is not the final component")

    code_offset = align_up(old_size)
    code_base = mram_addr(code_offset)
    code = bytearray.fromhex(build["text"])
    font_offset = align_up(code_offset + len(code))
    font_base = mram_addr(font_offset)

    dsc_address = code_base + function_offset(build, "thai_get_glyph_dsc") | 1
    replace_words(code, 0xA11D0004, dsc_address, expected=1)
    if native_a1:
        native_entry = (NATIVE_BITMAP_THUMB & ~1) - G2_FILE_DELTA
        if stock[native_entry:native_entry + len(NATIVE_BITMAP_ANCHOR)] != NATIVE_BITMAP_ANCHOR:
            raise ValueError("Unexpected stock bitmap callback instructions")
        bitmap_address = NATIVE_BITMAP_THUMB
    else:
        bitmap_address = code_base + function_offset(build, "thai_get_glyph_bitmap") | 1
    chain_address = code_base + function_offset(build, "thai_chain_build")
    lookup_address = code_base + function_offset(build, "thai_font_get_glyph_dsc")
    text_helper_address = code_base + function_offset(
        build, "thai_text_encoded_letter_next_2"
    )
    word_break_address = code_base + function_offset(build, "thai_word_break_entry")
    settings_address = code_base + function_offset(build, "thai_settings_send")
    replace_words(code, FONT_DSC_MAGIC, dsc_address, 8)
    replace_words(code, FONT_BITMAP_MAGIC, bitmap_address, 8)
    replace_words(code, FONT_DATA_MAGIC, font_base, 1)

    native_metadata = {}
    extra = bytearray()
    font_end = font_offset + len(font_blob)
    if native_a1:
        atlas, tables = build_atlas(font_blob)
        atlas_addr = mram_addr(font_end)
        extra.extend(atlas)
        for index_size, table in enumerate(tables):
            address = mram_addr(font_end + len(extra))
            replace_words(code, DESCRIPTOR_MAGIC + index_size, address, 1)
            # The injected descriptor callback supplies glyph indices and metrics.
            extra.extend(NATIVE_FONT_DESCRIPTOR.pack(
                atlas_addr, address + NATIVE_FONT_DESCRIPTOR.size, 0, 0, 0, 2 | (1 << 9)))
            extra.extend(table)
        native_metadata = {
            "bitmap_backend": "native-a1",
            "native_a1": {
                "atlas": len(atlas),
                "atlas_address": f"0x{atlas_addr:08X}",
                "native_tables": len(extra) - len(atlas),
            },
        }
    new_size = font_end + len(extra)
    programmed_end = mram_addr(new_size)
    if programmed_end > APP_MAX_END:
        raise ValueError(
            f"patched main app ends at {programmed_end:#x}, beyond {APP_MAX_END:#x}"
        )

    append = bytearray(new_size - old_size)
    append[code_offset - old_size : code_offset - old_size + len(code)] = code
    append[font_offset - old_size : font_end - old_size] = font_blob
    append[font_end - old_size:] = extra

    data = bytearray(stock)
    operations: list[dict[str, object]] = []

    def record(offset: int, new: bytes, description: str) -> None:
        old = bytes(data[offset : offset + len(new)])
        if old == new:
            return
        operations.append(
            {"offset": offset, "old": old.hex(), "new": new.hex(), "desc": description}
        )
        data[offset : offset + len(new)] = new

    for address, expected in HOOK_SITES.items():
        offset = address - G2_FILE_DELTA
        actual = bytes(data[offset : offset + 4])
        if actual != expected:
            raise ValueError(
                f"hook {address:#x}: expected {expected.hex()}, got {actual.hex()}"
            )
        record(offset, encode_bl(address, chain_address), f"font chain -> Thai fallback at {address:#x}")

    text_site, text_expected = TEXT_HELPER_SITE
    text_offset = text_site - G2_FILE_DELTA
    text_actual = bytes(data[text_offset : text_offset + 4])
    if text_actual != text_expected:
        raise ValueError(
            f"text helper {text_site:#x}: expected {text_expected.hex()}, got {text_actual.hex()}"
        )
    record(
        text_offset,
        encode_bw(text_site, text_helper_address),
        "LVGL letter-pair decode -> Thai contextual mark wrapper",
    )

    lookup_site, lookup_expected = GLYPH_LOOKUP_SITE
    lookup_offset = lookup_site - G2_FILE_DELTA
    if stock[lookup_offset:lookup_offset + len(lookup_expected)] != lookup_expected:
        raise ValueError("glyph lookup entry anchor mismatch")
    record(lookup_offset, encode_bw(lookup_site, lookup_address),
           "LVGL glyph lookup -> covered Thai shortcut")

    break_site, break_expected = TARGET.word_break.address, TARGET.word_break.expect
    break_offset = break_site - G2_FILE_DELTA
    if bytes(data[break_offset:break_offset + len(break_expected)]) != break_expected:
        raise ValueError(f"word-break call {break_site:#x}: stock preimage mismatch")
    record(break_offset, encode_bl(break_site, word_break_address),
           "LVGL next-word lv_text_is_a_word(next) -> Thai cluster breaks")

    settings_site, settings_expected = TARGET.settings_hook.address, TARGET.settings_hook.expect
    settings_offset = settings_site - G2_FILE_DELTA
    if bytes(data[settings_offset:settings_offset + len(settings_expected)]) != settings_expected:
        raise ValueError(f"settings send call {settings_site:#x}: stock preimage mismatch")
    record(settings_offset, encode_bl(settings_site, settings_address),
           "settings READ reply -> append g2-thai revision and self-test")

    payload_end = component_offset + 128 + old_size
    operations.append(
        {
            "offset": payload_end,
            "old": "",
            "new": append.hex(),
            "desc": "append Thai fallback code and local bitmap payload",
        }
    )
    data.extend(append)

    record(component_offset + 8, struct.pack("<I", new_size), "main-app payload size")
    record(0x40 + index * 16 + 8, struct.pack("<I", new_size + 128), "main-app TOC size")
    preamble = struct.unpack_from("<I", data, component_offset + 128)[0]
    record(
        component_offset + 128,
        struct.pack("<I", (preamble & 0xFF000000) | (new_size & 0xFFFFFF)),
        "main-app preamble length",
    )
    preamble_crc = zlib.crc32(
        data[component_offset + 136 : component_offset + 128 + new_size]
    ) & 0xFFFFFFFF
    record(component_offset + 132, struct.pack("<I", preamble_crc), "main-app preamble CRC-32")
    component_crc = crc32c_msb(data[component_offset + 128 : component_offset + 128 + new_size])
    record(0x40 + index * 16 + 12, struct.pack("<I", component_crc), "main-app TOC CRC-32C")
    record(component_offset + 12, struct.pack("<I", component_crc), "main-app subheader CRC-32C")

    return {
        "schema_version": 1,
        "base": TARGET.stock_file,
        "base_sha256": STOCK_SHA256,
        "output_sha256": hashlib.sha256(data).hexdigest(),
        "metadata": {
            "target": f"Even Realities G2 {TARGET.version}",
            "glyph_lookup_hook_site": f"0x{lookup_site:08X}",
            "glyph_lookup_wrapper_address": f"0x{lookup_address:08X}",
            "component_count": struct.unpack_from("<I", stock, 8)[0],
            "lvgl": "9.3.0-dev",
            "lv_malloc_address": f"0x{malloc_address:08X}",
            "hook_sites": [f"0x{address:08X}" for address in HOOK_SITES],
            "chain_wrapper_address": f"0x{chain_address:08X}",
            "text_helper_hook_site": f"0x{text_site:08X}",
            "text_helper_wrapper_address": f"0x{text_helper_address:08X}",
            "word_break_hook_site": f"0x{break_site:08X}",
            "word_break_wrapper_address": f"0x{word_break_address:08X}",
            "settings_hook_site": f"0x{settings_site:08X}",
            "settings_wrapper_address": f"0x{settings_address:08X}",
            "code_bytes": len(code),
            "font_blob_offset_in_append": font_offset - old_size,
            "font_blob_bytes": len(font_blob),
            "font_storage": ("full-resolution A1 atlas and native bitmap tables; eight sizes"
                             if native_a1 else "full-resolution A1; lossless row/tile storage; eight sizes"),
            "cache_admission_window": 0 if native_a1 else 4,
            **native_metadata,
            "font_family": "Maitree ExtraLight 200",
            "font_blob_sha256": hashlib.sha256(font_blob).hexdigest(),
            "font_source_sha256": FONT_SHA256,
            "font_source_commit": FONT_SOURCE_COMMIT,
            "programmed_end": f"0x{programmed_end:08X}",
            "safe_ceiling": f"0x{APP_MAX_END:08X}",
        },
        "patches": operations,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stock", required=True, type=Path)
    parser.add_argument("--font-blob", required=True, type=Path)
    parser.add_argument("--compiler-helper", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    baseline = parser.add_mutually_exclusive_group()
    baseline.add_argument("--legacy-a8", action="store_true", help="build the historical A8 benchmark image")
    baseline.add_argument("--baseline-a1", action="store_true", help="build the first native A1 image")
    parser.add_argument("--a1-direct-metrics", action="store_true",
                        help="use native tables to look up A1 glyph metrics")
    parser.add_argument("--a1-fast-decode", action="store_true",
                        help="add an ASCII and Thai fast path for the stock UTF-8 decoder")
    args = parser.parse_args()
    if (args.legacy_a8 or args.baseline_a1) and (args.a1_direct_metrics or args.a1_fast_decode):
        parser.error("Choose either a baseline or A1 optimizations")
    return args


def main() -> int:
    args = parse_args()
    source = Path(__file__).resolve().parents[1] / "patches" / "thai_font.c"
    if args.legacy_a8:
        flags = ()
    elif args.baseline_a1:
        flags = (NATIVE_A1_FLAG,)
    elif args.a1_direct_metrics or args.a1_fast_decode:
        flags = (NATIVE_A1_FLAG,)
        if args.a1_direct_metrics:
            flags += (A1_DIRECT_METRICS_FLAG,)
        if args.a1_fast_decode:
            flags += (A1_FAST_DECODE_FLAG,)
    else:
        flags = DEFAULT_A1_FLAGS
    build = compile_hook(args.compiler_helper, source, *flags)
    spec = build_spec(args.stock.read_bytes(), args.font_blob.read_bytes(), build,
                      native_a1=not args.legacy_a8)
    if A1_DIRECT_METRICS_FLAG in flags:
        spec["metadata"]["glyph_metrics"] = "native-table"
    if A1_FAST_DECODE_FLAG in flags:
        spec["metadata"]["text_decode"] = "stock-guarded-ascii-thai"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(spec["metadata"], indent=2, sort_keys=True))
    print(f"output SHA-256 {spec['output_sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
