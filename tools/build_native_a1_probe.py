#!/usr/bin/env python3
"""Build the isolated G2 2.5.0.14 native-A1 rendering probe."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import struct
import zlib

from apply_patches import apply_spec
from font_blob import HEADER
import generate_patch as patch
from native_font_record import RECORD_SIZE, unpack_record
from pixel_codec import decode_native_bitmap
from verify_firmware import verify

ROOT = Path(__file__).resolve().parents[1]
NATIVE_BITMAP_THUMB = 0x004DC5B1
NATIVE_BITMAP_ANCHOR = bytes.fromhex("2de9fc470d000168d5f81090d1f818a08169002901d10020")
DESCRIPTOR_MAGIC = 0xA11D0100
NATIVE_GLYPH = struct.Struct("<IHHHHhh")
NATIVE_FONT_DESCRIPTOR = struct.Struct("<4I2H")


def pack_a1(pixels: bytes, width: int, height: int) -> bytes:
    if len(pixels) != width * height:
        raise ValueError("Decoded Thai glyph has an inconsistent area")
    packed = bytearray((len(pixels) + 7) // 8)
    for index, pixel in enumerate(pixels):
        if pixel not in (0, 255):
            raise ValueError("Expected full-resolution binary Thai pixels")
        if pixel:
            packed[index // 8] |= 0x80 >> (index & 7)
    return bytes(packed)


def build_atlas(blob: bytes) -> tuple[bytearray, list[bytearray]]:
    _, version, sizes, glyph_count, record_bytes, start = HEADER.unpack_from(blob)
    if version != 5 or sizes != 8 or record_bytes != RECORD_SIZE:
        raise ValueError("The native probe requires the authenticated Format 5 font")
    atlas = bytearray()
    offsets = {}
    tables = []
    for size in range(sizes):
        table = bytearray(NATIVE_GLYPH.size)
        for index in range(glyph_count):
            record = start + (size * glyph_count + index) * RECORD_SIZE
            offset, advance, width, height, left, bottom = unpack_record(blob, record)
            if not (0 < width <= 63 and 0 < height <= 63 and width * height < 2047):
                raise ValueError("Glyph exceeds the verified native small-bitmap path")
            packed = pack_a1(decode_native_bitmap(blob, offset, width, height), width, height)
            key = width, height, packed
            if key not in offsets:
                offsets[key] = len(atlas)
                atlas.extend(packed)
                atlas.extend(bytes((-len(atlas)) % 4))
            table.extend(NATIVE_GLYPH.pack(offsets[key], 16 * advance, 0, width, height, left, bottom))
        tables.append(table)
    return atlas, tables


def make_image(stock: bytes, font: bytes, compile_result: dict) -> tuple[bytearray, dict]:
    native_entry = (NATIVE_BITMAP_THUMB & ~1) - patch.G2_FILE_DELTA
    if stock[native_entry:native_entry + len(NATIVE_BITMAP_ANCHOR)] != NATIVE_BITMAP_ANCHOR:
        raise ValueError("Unexpected stock bitmap callback instructions")
    spec = patch.build_spec(stock, font, compile_result)
    image = bytearray(apply_spec(stock, spec))
    _, _, stock_size = patch.mainapp(stock)
    index, component, payload_size = patch.mainapp(image)
    payload = component + 128
    if payload + payload_size != len(image):
        raise ValueError("Expected main payload at the end of the OTA")

    atlas, tables = build_atlas(font)
    atlas_addr = patch.mram_addr(payload_size)
    image.extend(atlas)
    descriptor_addresses = []
    for table in tables:
        address = patch.mram_addr(len(image) - payload)
        descriptor_addresses.append(address)
        # No cmap or kerning table is needed for the stock bitmap callback.
        # The Thai descriptor callback already supplies the glyph index and metrics.
        image.extend(NATIVE_FONT_DESCRIPTOR.pack(
            atlas_addr, address + NATIVE_FONT_DESCRIPTOR.size, 0, 0, 0, 2 | (1 << 9)))
        image.extend(table)

    code_start = payload + patch.align_up(stock_size)
    code_end = code_start + spec["metadata"]["code_bytes"]
    injected = bytearray(image[code_start:code_end])
    custom_bitmap = (patch.mram_addr(patch.align_up(stock_size))
                     + patch.function_offset(compile_result, "thai_get_glyph_bitmap")) | 1
    patch.replace_words(injected, custom_bitmap, NATIVE_BITMAP_THUMB, len(tables))
    for index_size, address in enumerate(descriptor_addresses):
        patch.replace_words(injected, DESCRIPTOR_MAGIC + index_size, address, 1)
    image[code_start:code_end] = injected

    payload_size = len(image) - payload
    end = patch.mram_addr(payload_size)
    if end > patch.APP_MAX_END:
        raise ValueError(f"Native A1 probe crosses the authenticated app ceiling at {end:#x}")
    struct.pack_into("<I", image, component + 8, payload_size)
    struct.pack_into("<I", image, 0x40 + 16 * index + 8, payload_size + 128)
    flags = struct.unpack_from("<I", image, payload)[0] & 0xFF000000
    struct.pack_into("<I", image, payload, flags | (payload_size & 0xFFFFFF))
    struct.pack_into("<I", image, payload + 4, zlib.crc32(image[payload + 8:]))
    crc = patch.crc32c_msb(image[payload:])
    struct.pack_into("<I", image, component + 12, crc)
    struct.pack_into("<I", image, 0x40 + 16 * index + 12, crc)
    verify(image)
    return image, {
        "payload_offset": payload, "programmed_end": f"0x{end:08X}",
        "available_before_ota_flag": patch.APP_MAX_END - end,
        "atlas": len(atlas), "atlas_address": f"0x{atlas_addr:08X}",
        "native_tables": sum(NATIVE_FONT_DESCRIPTOR.size + len(table) for table in tables),
        "code": spec["metadata"]["code_bytes"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stock", type=Path, default=ROOT / ".cache/g2_2.5.0.14.bin")
    parser.add_argument("--font", type=Path, default=ROOT / "build/thai_font.bin")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    build = patch.compile_hook(ROOT / "third_party/g2flash/patches/build.py",
                               ROOT / "patches/thai_font.c", "-DTHAI_NATIVE_A1_PROBE=1")
    image, evidence = make_image(args.stock.read_bytes(), args.font.read_bytes(), build)
    main_image = image[evidence["payload_offset"] + patch.APP_PREAMBLE:]
    evidence["ota_sha256"] = hashlib.sha256(image).hexdigest()
    evidence["main_sha256"] = hashlib.sha256(main_image).hexdigest()
    args.output.mkdir(mode=0o700, parents=True)
    (args.output / "native-a1-probe-ota.bin").write_bytes(image)
    (args.output / "main.bin").write_bytes(main_image)
    (args.output / "layout.json").write_text(json.dumps(evidence, indent=2) + "\n")
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
