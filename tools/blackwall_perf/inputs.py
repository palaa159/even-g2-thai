"""Prepare the private 2.5.0.14 M55 firmware and text fixtures."""
from dataclasses import dataclass
from importlib.util import module_from_spec, spec_from_file_location
import hashlib
import json
from pathlib import Path
import struct

from compact_font import expand_blob
from font_blob import HEADER, RECORD, SIZE_RECORD
from native_a1_atlas import NATIVE_BITMAP_THUMB

ROOT = Path(__file__).resolve().parents[2]
TOOLS = Path(__file__).resolve().parent
VERSION = "2.5.0.14"
MAIN_BASE = 0x438000
NATIVE_FONT = 0x78EF14
GUEST_BASE = 0x20040000
SIZES = (16, 20, 24, 28, 32, 36, 40, 48)
COLUMNS = (32, 32, 32, 24, 24, 24, 16, 16)

LATIN = ("JuneTime", "ParkView", "NiceWalk", "CoolWind")
THAI = ("น้ำนี้ดี", "ภาษาไทยฯ", "เก่งมากฯ", "กุ้งชอบฯ", "สวัสดีฯล", "กรุงเทพฯ")
THRASH = ("กขคงจฉชซ", "ญฎฏฐฑฒณด", "ตถทธนบปผ", "ฝพฟภมยรล", "วศษสหฬอฮ")
ASSET = "ota/s200_firmware_ota.bin"


@dataclass(frozen=True)
class Case:
    name: str
    size: int = 16
    text: str = "varied"
    quarters: int = 4
    cache: str = "normal"
    firmware: str = "thai"
    tight: bool = False
    scrolling: bool = False
    frames: int = 3
    detail: bool = True


def cases(smoke, native_a1=False):
    density = [Case(f"density-{25 * i}", quarters=i) for i in range(5)]
    comparison = [
        Case("stock-latin", quarters=0, firmware="stock"),
        Case("repeated-16", text="repeat"),
        Case("varied-busy-16", cache="busy"),
    ]
    if smoke:
        return [density[0], density[2], density[4], *comparison[:2 if native_a1 else 3]]
    sizes = [
        Case(f"{text}-{size}", size, text=text)
        for size in SIZES for text in ("varied", "repeat", "thrash")
        if (size, text) not in {(16, "varied"), (16, "repeat")}
    ]
    controls = [
        Case(f"{text}-{cache}-{size}", size, text=text, cache=cache)
        for size in SIZES for text in ("varied", "repeat") for cache in ("busy",)
        if (size, text) != (16, "varied")
    ]
    controls += [Case(f"varied-{slots}-slot", cache=str(slots)) for slots in (1, 2)]
    controls += [Case("varied-tight", tight=True), Case("repeat-tight", text="repeat", tight=True)]
    controls += [
        Case(f"scroll-{size}{suffix}", size, scrolling=True, frames=5, cache=cache)
        for size in (16, 28, 48) for suffix, cache in (("", "normal"), ("-busy", "busy"))
    ]
    plain = [Case(name=f"{c.name}-plain", quarters=c.quarters, detail=False) for c in (density[0], density[2], density[4])]
    matrix = density + comparison + sizes + controls + plain
    if native_a1:
        return [case for case in matrix if case.cache == "normal" and not case.tight]
    return matrix


def bundle_main(bundle, expected_sha):
    data = bundle.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected_sha:
        raise ValueError(f"Firmware does not match the patch manifest: {bundle}")
    count = struct.unpack_from("<I", data, 8)[0]
    for index in range(count):
        _, start, size, _ = struct.unpack_from("<4I", data, 0x40 + 16 * index)
        name = data[start + 48 : start + 128].split(b"\0")[0].decode("ascii")
        if name == ASSET:
            return data[start + 160 : start + size]
    raise ValueError(f"Main firmware component missing in {bundle}")


def firmware_inputs(bench, stock, patched, spec):
    target = spec["metadata"]["target"]
    if target != f"Even Realities G2 {VERSION}":
        raise ValueError(f"The renderer addresses require G2 {VERSION}, found {target}")
    images = {
        "stock": bundle_main(stock, spec["base_sha256"]),
        "thai": bundle_main(patched, spec["output_sha256"]),
    }
    for name, image in images.items():
        lane = bench / name
        lane.mkdir()
        (lane / "main.bin").write_bytes(image)
    append = next(bytes.fromhex(p["new"]) for p in spec["patches"] if p["desc"].startswith("append Thai"))
    metadata = spec["metadata"]
    start = metadata["font_blob_offset_in_append"]
    raw_font = append[start : start + metadata["font_blob_bytes"]]
    assert hashlib.sha256(raw_font).hexdigest() == metadata["font_blob_sha256"]
    assert images["thai"].count(raw_font) == 1
    return images, expand_blob(raw_font)


def compile_guest(bench):
    helper = spec_from_file_location("g2flash_compiler", ROOT / "third_party/g2flash/patches/build.py")
    compiler = module_from_spec(helper)
    helper.loader.exec_module(compiler)
    compiler.OBJ_DIR = str(bench / "obj")
    guest, names, data_len = compiler.compile_text(str(TOOLS / "guest.c"))
    if data_len:
        raise ValueError("Unexpected guest read-only data")
    symbols = {name: GUEST_BASE + offset for name, offset, _ in names}
    offset = symbols["invoke"] - GUEST_BASE
    # Thumb encoding of the single BLX r4 in the naked 16-byte shim.
    invoke = guest[offset : offset + 16]
    if invoke.count(b"\xa0\x47") != 1:
        raise ValueError("Unexpected invoke shim")
    symbols["call"] = symbols["invoke"] + invoke.index(b"\xa0\x47")
    symbols["returned"] = symbols["call"] + 2
    (bench / "guest.bin").write_bytes(guest)
    (bench / "symbols.json").write_text(json.dumps(symbols))
    (bench / "stride.bin").write_bytes(struct.pack("<I", symbols["row_stride"] | 1))
    return symbols


def thai_font_data(main, font, size, native_a1):
    index = SIZES.index(size)
    _, _, _, glyphs, _, record_start = HEADER.unpack_from(font)
    _, height, baseline, _ = SIZE_RECORD.unpack_from(font, HEADER.size + index * SIZE_RECORD.size)
    layouts = []
    end = MAIN_BASE + len(main)
    start = (len(main) - 0x20000) & ~3
    for offset in range(start, len(main) - 35, 4):
        dsc, bitmap, release, line, base, flags, descriptor, fallback, size_index = struct.unpack_from(
            "<9I", main, offset)
        if (release, line, base, flags, fallback, size_index) != (0, height, baseline, 0, 0, index):
            continue
        if not MAIN_BASE + start <= dsc < end or not dsc & 1:
            continue
        if native_a1:
            if bitmap != NATIVE_BITMAP_THUMB or not MAIN_BASE + start <= descriptor < end:
                continue
        elif descriptor or not MAIN_BASE + start <= bitmap < end or not bitmap & 1:
            continue
        layouts.append(main[offset:offset + 36])
    if len(layouts) != 1:
        raise ValueError(f"Expected one injected font for {size}px, found {len(layouts)}")
    if native_a1:
        return layouts[0], height, baseline, 0
    offset = record_start + index * glyphs * RECORD.size
    records = list(RECORD.iter_unpack(font[offset : offset + glyphs * RECORD.size]))
    slot_bytes = max(((width + 3) & ~3) * rows for _, _, width, rows, _, _, _, present in records if present)
    return layouts[0], height, baseline, slot_bytes


def row_text(case, row, frame, columns):
    chunks = THRASH if case.text == "thrash" else THAI
    phase = row + (frame if case.scrolling else 0)
    return "".join(
        ("ก" * 8 if case.text == "repeat" else chunks[(phase * 4 + col) % len(chunks)])
        if (col + phase) % 4 < case.quarters else LATIN[(col + phase) % len(LATIN)]
        for col in range(columns // 8)
    )


def prepare_case(directory, case, images, font, symbols, native_a1):
    main = images[case.firmware]
    native = NATIVE_FONT - MAIN_BASE
    font_fields, height, baseline, slot_bytes = thai_font_data(images["thai"], font, case.size, native_a1)
    rows = min(6, 264 // height)
    columns = COLUMNS[SIZES.index(case.size)]
    slot_count = min(4, 8192 // slot_bytes) if slot_bytes else 0
    if case.cache.isdigit():
        slot_count = min(slot_count, int(case.cache))
    ram = bytearray(0x8000)
    struct.pack_into("<5I", ram, 0, rows, columns, case.frames, case.scrolling, case.tight)
    ram[0x1000:0x1024] = main[native:native + 36]
    if struct.unpack_from("<2I", ram, 0x1000) != (0x4DC8B9, 0x4DC5B1):
        raise ValueError("Unexpected embedded Latin callback pointers")
    if case.firmware == "thai":
        struct.pack_into("<I", ram, 0x101C, 0x20005000)
        ram[0x5000:0x5024] = font_fields
        struct.pack_into("<IIHBB", ram, 0x5024, 0x43414854, 0, slot_bytes, slot_count, case.cache == "busy")
    struct.pack_into("<I", ram, 0x1310, symbols["flush_buffer"] | 1)
    frames = [[row_text(case, row, frame, columns) for row in range(rows)] for frame in range(case.frames)]
    for frame, lines in enumerate(frames):
        for row, text in enumerate(lines):
            data = text.encode("utf-8")
            assert len(text) == columns and len(data) < 128
            offset = 0x3000 + (frame * 6 + row) * 128
            ram[offset : offset + len(data)] = data
    (directory / "ram.bin").write_bytes(ram)
    (directory / "config.json").write_text(json.dumps(dict(rows=rows, columns=columns, detail=case.detail)))
    return frames, height, baseline, slot_count, slot_bytes
