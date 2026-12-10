#!/usr/bin/env python3
"""EVENOTA main-app layout and checksums, with no third-party dependencies.

The plain build (apply and verify) imports this module, so it must not pull in
the font-regeneration toolchain (Pillow, fontTools, Unicorn).
"""

from __future__ import annotations

import struct

import firmware_target

MAINAPP_SUFFIX = "ota/s200_firmware_ota.bin"
APP_LOAD_ADDR = 0x00438000
APP_PREAMBLE = 0x20
# Version-specific (patches/targets): the OTA flag word below which the patched
# main app must end. See the current rebase's integrity disassembly.
APP_MAX_END = firmware_target.load().app_max_end


def crc32c_msb(data: bytes) -> int:
    polynomial = 0x1EDC6F41
    table = []
    for byte in range(256):
        value = byte << 24
        for _ in range(8):
            value = (
                ((value << 1) ^ polynomial) & 0xFFFFFFFF
                if value & 0x80000000
                else (value << 1) & 0xFFFFFFFF
            )
        table.append(value)
    crc = 0
    for byte in data:
        crc = ((crc << 8) & 0xFFFFFFFF) ^ table[((crc >> 24) ^ byte) & 0xFF]
    return crc


def mainapp(image: bytes) -> tuple[int, int, int]:
    count = struct.unpack_from("<I", image, 8)[0]
    for index in range(count):
        _, offset, _, _ = struct.unpack_from("<IIII", image, 0x40 + index * 16)
        payload_size = struct.unpack_from("<I", image, offset + 8)[0]
        name = image[offset + 48 : offset + 128].split(b"\0")[0].decode("latin1")
        if name.endswith(MAINAPP_SUFFIX):
            return index, offset, payload_size
    raise ValueError("main-app component not found")
