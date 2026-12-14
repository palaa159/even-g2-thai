#!/usr/bin/env python3
"""Load the per-version stock firmware target table (standard library only).

Every stock address and anchor the patch depends on lives in
patches/targets/g2-<version>.json. patches/targets/CURRENT names the version
the build targets. A rebase adds a new table and updates CURRENT; the Python
tools, shell build and injected C all read from here.
"""

from __future__ import annotations

import argparse
import json
import shlex
from dataclasses import dataclass
from pathlib import Path

TARGETS = Path(__file__).resolve().parents[1] / "patches" / "targets"


@dataclass(frozen=True)
class Anchor:
    address: int
    expect: bytes


@dataclass(frozen=True)
class FirmwareTarget:
    version: str
    stock_url: str
    stock_sha256: str
    file_delta: int
    app_max_end: int
    chain_calls: tuple[Anchor, ...]
    text_helper: Anchor
    glyph_lookup: Anchor
    word_break: Anchor
    lv_malloc: Anchor
    native_bitmap: Anchor
    chain_build: int
    utf8_decode: int
    decode_slot_indirect: int
    is_a_word: int
    settings_hook: Anchor
    settings_send: int
    settings_buffer: int
    settings_capacity: int
    settings_buffer_literal: int
    font_root_slots: tuple[int, ...]
    font_root_literals: tuple[int, ...]

    @property
    def stock_file(self) -> str:
        return f"g2_{self.version}.bin"

    @property
    def output_file(self) -> str:
        return f"g2_{self.version}_thai.bin"

    @property
    def chain_build_thumb(self) -> int:
        return self.chain_build | 1

    def compiler_defines(self) -> list[str]:
        """-D flags that give the injected C its stock entry points."""
        resume = (self.glyph_lookup.address + 4) | 1
        return [
            f"-DSTOCK_CHAIN_BUILD_THUMB=0x{self.chain_build_thumb:08X}u",
            f"-DLV_MALLOC_THUMB=0x{self.lv_malloc.address | 1:08X}u",
            f"-DSTOCK_DECODE_SLOT_INDIRECT=0x{self.decode_slot_indirect:08X}u",
            f"-DSTOCK_UTF8_DECODE_THUMB=0x{self.utf8_decode | 1:08X}u",
            f"-DSTOCK_IS_A_WORD_THUMB=0x{self.is_a_word | 1:08X}u",
            f"-DSTOCK_GLYPH_DSC_RESUME_LO16=0x{resume & 0xFFFF:04x}",
            f"-DSTOCK_GLYPH_DSC_RESUME_HI16=0x{resume >> 16:04x}",
            f"-DSTOCK_SETTINGS_SEND_THUMB=0x{self.settings_send | 1:08X}u",
            f"-DSTOCK_SETTINGS_BUFFER=0x{self.settings_buffer:08X}u",
            f"-DSTOCK_SETTINGS_CAPACITY={self.settings_capacity}u",
            f"-DSTOCK_FONT_ROOT_BG=0x{self.font_root_slots[0]:08X}u",
            f"-DSTOCK_FONT_ROOT_FG=0x{self.font_root_slots[1]:08X}u",
        ]


def _int(value: str) -> int:
    return int(value, 16)


def _anchor(entry: dict[str, str]) -> Anchor:
    expect = bytes.fromhex(entry["expect"])
    if not expect:
        raise ValueError(f"empty anchor at {entry['address']}")
    return Anchor(_int(entry["address"]), expect)


def current_version() -> str:
    return (TARGETS / "CURRENT").read_text(encoding="utf-8").strip()


def load(version: str | None = None) -> FirmwareTarget:
    version = version or current_version()
    path = TARGETS / f"g2-{version}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema_version") != 1 or data.get("version") != version:
        raise ValueError(f"{path.name}: unexpected schema or version")
    hooks, stock = data["hooks"], data["stock_functions"]
    return FirmwareTarget(
        version=version,
        stock_url=data["stock"]["url"],
        stock_sha256=data["stock"]["sha256"],
        file_delta=_int(data["file_delta"]),
        app_max_end=_int(data["app_max_end"]),
        chain_calls=tuple(_anchor(entry) for entry in hooks["chain_calls"]),
        text_helper=_anchor(hooks["text_helper"]),
        glyph_lookup=_anchor(hooks["glyph_lookup"]),
        word_break=_anchor(hooks["word_break"]),
        lv_malloc=_anchor(stock["lv_malloc"]),
        native_bitmap=_anchor(stock["native_bitmap"]),
        chain_build=_int(stock["chain_build"]),
        utf8_decode=_int(stock["utf8_decode"]),
        decode_slot_indirect=_int(stock["decode_slot_indirect"]),
        is_a_word=_int(stock["is_a_word"]),
        settings_hook=_anchor(hooks["settings_send"]),
        settings_send=_int(stock["settings_send"]),
        settings_buffer=_int(data["settings_buffer"]["address"]),
        settings_capacity=int(data["settings_buffer"]["capacity"]),
        settings_buffer_literal=_int(data["settings_buffer"]["literal"]),
        font_root_slots=tuple(_int(entry["slot"]) for entry in data["font_roots"]),
        font_root_literals=tuple(_int(entry["literal"]) for entry in data["font_roots"]),
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("format", choices=("shell", "defines"))
    args = parser.parse_args()
    target = load()
    if args.format == "defines":
        print(" ".join(target.compiler_defines()))
        return 0
    for name, value in (
        ("TARGET_VERSION", target.version),
        ("STOCK_FILE", target.stock_file),
        ("OUTPUT_FILE", target.output_file),
        ("FW_URL", target.stock_url),
        ("FW_SHA256", target.stock_sha256),
    ):
        print(f"{name}={shlex.quote(value)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
