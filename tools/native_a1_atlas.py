"""Pack Format 5 glyphs for the stock G2 bitmap callback."""
from __future__ import annotations

import struct

from font_blob import HEADER
from native_font_record import RECORD_SIZE, unpack_record
from pixel_codec import decode_native_bitmap
import firmware_target

_TARGET = firmware_target.load()
NATIVE_BITMAP_THUMB = _TARGET.native_bitmap.address | 1
NATIVE_BITMAP_ANCHOR = _TARGET.native_bitmap.expect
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
        raise ValueError("Native A1 requires the authenticated Format 5 font")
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
