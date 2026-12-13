#!/usr/bin/env python3
"""Read the g2-thai revision and self-test from the right temple's settings reply.

The patched firmware appends two protobuf fields to the sid 0x09 settings READ
reply: field 100 "g2-thai/<n>" and field 120, the self-test record. Stock
firmware replies without them.

  python3 tools/read_thai_info.py --decode <reply payload hex>
  python3 tools/read_thai_info.py --ble <right temple address or name fragment>

--ble needs `pip install bleak` and a computer the glasses are bonded to, like
the official app. It sends one read-only settings READ; it never writes
settings or firmware. Frame format and characteristics follow open-g2-hub's
protocol notes. It has not yet been run against real glasses.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys

SETTINGS_SID = 0x09
READ_REQUEST = bytes.fromhex("08011000")  # G2SettingPackage{commandId: 1, magic: 0}
WRITE_UUID = "00002760-08c2-11e1-9073-0e8ac72e5401"
NOTIFY_UUID = "00002760-08c2-11e1-9073-0e8ac72e5402"
SELFTEST_BITS = ("glyph", "shaping", "line_break", "cjk_preserved", "decoder")


def crc16_ccitt_false(data: bytes) -> int:
    crc = 0xFFFF
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return crc


def request_frame(seq: int, payload: bytes = READ_REQUEST, sid: int = SETTINGS_SID) -> bytes:
    crc = crc16_ccitt_false(payload)
    body = payload + bytes((crc & 0xFF, crc >> 8))
    if len(body) > 0xFF:
        raise ValueError("payload too long for one frame")
    return bytes((0xAA, 0x21, seq & 0xFF, len(body), 1, 1, sid, 0x20)) + body


def parse_frame(frame: bytes) -> tuple[int, int, int, bytes]:
    """Return (sid, total, number, payload) of one glasses-to-phone frame."""
    if len(frame) < 10 or frame[0] != 0xAA or frame[1] != 0x12:
        raise ValueError("not a glasses reply frame")
    length, total, number, sid = frame[3], frame[4], frame[5], frame[6]
    body = frame[8:8 + length]
    if len(body) != length:
        raise ValueError("truncated frame")
    if number == total:
        payload, crc = body[:-2], body[-2] | body[-1] << 8
        if crc16_ccitt_false(payload) != crc:
            raise ValueError("frame CRC mismatch")
        return sid, total, number, payload
    return sid, total, number, body


def read_varint(data: bytes, pos: int) -> tuple[int, int]:
    value = shift = 0
    while True:
        if pos >= len(data):
            raise ValueError("truncated varint")
        byte = data[pos]
        pos += 1
        value |= (byte & 0x7F) << shift
        if not byte & 0x80:
            return value, pos
        shift += 7


def protobuf_fields(data: bytes) -> dict[int, object]:
    fields: dict[int, object] = {}
    pos = 0
    while pos < len(data):
        key, pos = read_varint(data, pos)
        number, wire = key >> 3, key & 7
        if wire == 0:
            fields[number], pos = read_varint(data, pos)
        elif wire == 2:
            size, pos = read_varint(data, pos)
            if pos + size > len(data):
                raise ValueError(f"field {number} overruns the message")
            fields[number] = data[pos:pos + size]
            pos += size
        elif wire == 5:
            fields[number] = data[pos:pos + 4]
            pos += 4
        elif wire == 1:
            fields[number] = data[pos:pos + 8]
            pos += 8
        else:
            raise ValueError(f"unsupported wire type {wire}")
    return fields


def decode_reply(payload: bytes) -> dict[str, object]:
    fields = protobuf_fields(payload)
    revision = fields.get(100)
    status = fields.get(120)
    result: dict[str, object] = {"firmware": "stock or unknown", "revision": None}
    if isinstance(revision, bytes):
        text = revision.decode("utf-8", "replace")
        result["revision"] = text
        result["firmware"] = "g2-thai" if text.startswith("g2-thai/") else "other custom firmware"
    if isinstance(status, bytes) and len(status) >= 6 and status[:2] == b"TH":
        bits = status[3]
        result["self_test"] = {name: bool(bits & (1 << i)) for i, name in enumerate(SELFTEST_BITS)}
        result["self_test_passed"] = all(result["self_test"].values())
        result["chains_with_thai"] = status[4]
        result["chains_present"] = status[5]
    return result


async def read_over_ble(target: str, timeout: float) -> bytes:
    try:
        from bleak import BleakClient, BleakScanner
    except ImportError as error:
        raise SystemExit("--ble needs bleak: python3 -m pip install bleak") from error
    device = await BleakScanner.find_device_by_filter(
        lambda d, _ad: target.lower() in (d.address.lower(), (d.name or "").lower())
        or target.lower() in (d.name or "").lower(),
        timeout=timeout,
    )
    if device is None:
        raise SystemExit(f"no glasses temple matching {target!r} found")
    parts: list[bytes] = []
    done = asyncio.Event()

    def on_notify(_handle: object, data: bytearray) -> None:
        try:
            sid, total, number, payload = parse_frame(bytes(data))
        except ValueError:
            return
        if sid != SETTINGS_SID:
            return
        parts.append(payload)
        if number == total:
            done.set()

    async with BleakClient(device) as client:
        await client.start_notify(NOTIFY_UUID, on_notify)
        await client.write_gatt_char(WRITE_UUID, request_frame(seq=0x5A), response=False)
        await asyncio.wait_for(done.wait(), timeout)
        await client.stop_notify(NOTIFY_UUID)
    return b"".join(parts)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--decode", metavar="HEX", help="decode a captured settings reply payload")
    mode.add_argument("--ble", metavar="TARGET", help="right temple address or name fragment")
    parser.add_argument("--timeout", type=float, default=10.0)
    args = parser.parse_args()
    if args.decode:
        payload = bytes.fromhex(args.decode.replace(" ", ""))
    else:
        payload = asyncio.run(read_over_ble(args.ble, args.timeout))
    print(json.dumps(decode_reply(payload), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
