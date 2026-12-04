"""Validate guest counters, font decisions, geometry, and pixels."""
from collections import OrderedDict, deque
import hashlib
import json
import re
import struct

from PIL import Image

from font_blob import HEADER, RECORD
from maitree_shaping import adjustment, record_index, rounded_units, shape_for_preview
from render_preview import glyph_index
from blackwall_perf.inputs import MAIN_BASE, NATIVE_FONT, SIZES

STAGES = ("decode", "lookup", "latin_bitmap", "thai_hit", "thai_miss", "thai_bypass", "release", "thai_raw")
THAI_FONT = 0x20005000
LATIN_FONT = 0x20001000
THAI_FIRST, THAI_LAST = 0x0E00, 0x0E7F
PHASE = re.compile(r"^THAI_PHASE (\d+) (\d+) ([0-9,]+) ([0-9,]+) (\d+) (\d+) (\d+)$", re.M)


def parse_phases(log, frames):
    phases = []
    for index, counter, cycles, calls, flushes, glyph_pixels, buffer_bytes in PHASE.findall(log):
        phases.append((int(index), int(counter), [int(i) for i in cycles.split(",")],
                       [int(i) for i in calls.split(",")], int(flushes), int(glyph_pixels), int(buffer_bytes)))
    if [p[0] for p in phases] != list(range(3 * frames)):
        raise ValueError("Missing or out-of-order Renode phase markers")
    return phases


def phase_diff(before, after):
    return dict(
        total=after[1] - before[1],
        instructions=dict(zip(STAGES, (b-a for a, b in zip(before[2], after[2], strict=True)), strict=True)),
        calls=dict(zip(STAGES, (b-a for a, b in zip(before[3], after[3], strict=True)), strict=True)),
        flush_calls=after[4] - before[4],
        glyph_pixels=after[5] - before[5],
        draw_buffer_bytes=after[6] - before[6],
    )


def verify_measurements(log, case, frames, slots, cache_admission_window, native_a1):
    phases = parse_phases(log, case.frames)
    cache = OrderedDict()
    recent_misses = deque(maxlen=cache_admission_window)
    measurements = []
    for frame, lines in enumerate(frames):
        start, middle, end = phases[3 * frame : 3 * frame + 3]
        layout, draw = phase_diff(start, middle), phase_diff(middle, end)
        count = sum(len(line) for line in lines)
        hits, misses, bypassed, fills, raw = 0, 0, 0, 0, 0
        for line in lines:
            for original, shaped in zip(line, shape_for_preview(line), strict=True):
                if not THAI_FIRST <= ord(original) <= THAI_LAST:
                    continue
                if native_a1:
                    raw += 1
                elif case.cache == "busy":
                    bypassed += 1
                elif shaped in cache:
                    hits += 1
                    cache.move_to_end(shaped)
                else:
                    misses += 1
                    if not cache_admission_window or shaped in recent_misses:
                        fills += 1
                        cache[shaped] = None
                        if len(cache) > slots:
                            cache.popitem(last=False)
                    recent_misses.append(shaped)
        thai = hits + misses + bypassed + raw
        if case.detail:
            assert layout["calls"] == dict.fromkeys(STAGES, 0) | {"decode": count, "lookup": count}
            assert draw["calls"] == dict(decode=count, lookup=count, release=count,
                                         latin_bitmap=count-thai, thai_hit=hits, thai_miss=misses,
                                         thai_bypass=bypassed, thai_raw=raw)
            assert layout["flush_calls"] == 0 and draw["flush_calls"] == hits+misses+bypassed
            for section in (layout, draw):
                assert 0 < sum(section["instructions"].values()) < section["total"]
        measurements.append(dict(frame=frame+1, codepoints=count, thai=thai,
                                 cache_fills=fills, cache_hits=hits,
                                 instructions=layout["total"]+draw["total"], layout=layout, draw=draw))
    return measurements


def packed_pixel(data, start, position):
    return ((data[start + position // 2] >> (0 if position & 1 else 4)) & 15) * 17


def validate_pixels(directory, case, lines, height, baseline, font, images, native_a1):
    state = json.loads((directory / "status.json").read_text())
    if not state["halted"] or state["status"] != 0xBABECAFE or state["cfsr"] or state["hfsr"]:
        raise ValueError(f"{case.name}: guest did not complete cleanly: {state}")
    raw_metrics = (directory / "metrics.bin").read_bytes()
    raw_pixels = (directory / "pixels.bin").read_bytes()
    index_size = SIZES.index(case.size)
    _, _, _, glyphs, _, font_records = HEADER.unpack_from(font)
    assert len(raw_metrics) == sum(map(len, lines)) * 32
    assert len(raw_pixels) == (len(raw_metrics) // 32) * 4096
    stock = images["stock"]
    native_desc = struct.unpack_from("<I", stock, NATIVE_FONT - MAIN_BASE + 24)[0] - MAIN_BASE
    native_bitmap, native_records, native_cmap, _, _, bitmap_format = struct.unpack_from("<4I2H", stock, native_desc)
    assert struct.unpack_from("<IHHIIHBx", stock, native_cmap - MAIN_BASE) == (32,95,1,0,0,0,2)
    assert bitmap_format >> 14 == 0 and (bitmap_format >> 9) & 15 == 4
    display = Image.new("L", (576, 288))
    screen = display.load()
    step = 44 if case.size == 16 else height
    pos = 0
    for row, line in enumerate(lines):
        pen = 14
        for original, shaped in zip(line, shape_for_preview(line), strict=True):
            address, advance, w, h, x, y, fmt, _, _, _, glyph, entry = struct.unpack_from(
                "<IHHHhhBBIIII", raw_metrics, pos*32)
            assert not entry and address in (LATIN_FONT, THAI_FONT)
            assert (address == THAI_FONT) == (THAI_FIRST <= ord(original) <= THAI_LAST)
            offset = pos * 4096
            if address == THAI_FONT:
                assert (glyph, fmt) == ((record_index(shaped) + 1, 1) if native_a1 else (shaped, 8))
                record = font_records + (index_size*glyphs + glyph_index(shaped))*RECORD.size
                source, exp_adv, bw, bh, left, bottom, packed, present = RECORD.unpack_from(font, record)
                dx, dy = adjustment(shaped)
                assert present and (advance,w,h,x,y) == (
                    exp_adv,bw,bh,left+rounded_units(dx,case.size),bottom+rounded_units(dy,case.size))
                expected = bytes(packed_pixel(font, source + gy*packed, gx) for gy in range(h) for gx in range(w))
                stride = w if case.tight else (w+3) & ~3
            else:
                assert glyph == ord(original)-31 and fmt == 4
                source, _, _, bw, bh, left, bottom = struct.unpack_from(
                    "<IHHHHhh", stock, native_records - MAIN_BASE + 16*glyph)
                assert (w,h,x,y) == (bw,bh,left,bottom)
                expected = bytes(packed_pixel(stock, native_bitmap - MAIN_BASE + source, i) for i in range(w*h))
                stride = w
            if address == THAI_FONT and native_a1:
                pointer = struct.unpack_from("<I", raw_pixels, offset)[0]
                atlas_start = int(native_a1["atlas_address"], 16)
                assert atlas_start <= pointer <= atlas_start + native_a1["atlas"] - (w * h + 7) // 8
                start = pointer - MAIN_BASE
                actual = bytes(255 if images["thai"][start + i // 8] & (128 >> (i % 8)) else 0
                               for i in range(w * h))
            else:
                actual = b"".join(raw_pixels[offset + gy*stride : offset + gy*stride + w] for gy in range(h))
            assert actual == expected and any(actual), (case.name, row, original, pos)
            px, py = pen+x, 12 + height - baseline + row*step - h - y
            assert 0 <= px <= 576-w and 0 <= py <= 288-h, (case.name, row, original, px, py)
            for gy in range(h):
                for gx in range(w):
                    screen[px+gx, py+gy] = max(screen[px+gx, py+gy], actual[gy*w+gx])
            pos += 1
            pen += advance
    return display, hashlib.sha256(raw_metrics).hexdigest(), pos


def verify_cache(directory, case, measurements, slots):
    state = (directory / "cache.bin").read_bytes()
    stamp = struct.unpack_from("<I", state, 40)[0]
    used = sum(row["cache_fills"] + row["cache_hits"] for row in measurements)
    assert stamp == used, (case.name, stamp, used)
    if stamp:
        slot_bytes, actual_slots = struct.unpack_from("<HB", state, 44)
        assert 0 < slot_bytes <= 4096 and actual_slots == slots
