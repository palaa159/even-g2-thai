#!/usr/bin/env python3
"""Verify the vendored WebFlasher Case-USB pins for the Thai and stock images."""

from __future__ import annotations

import hashlib
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PIN = (
    ROOT
    / "third_party"
    / "evenRealities-webflasher"
    / "src"
    / "lib"
    / "localTempleFlashTargets.js"
)
PIN_FIELDS = re.compile(
    r'^[ \t]*(\w+):[ \t]*("[^"\n]*"|\d+|true|false),[ \t]*$',
    re.MULTILINE,
)


def image_identity(path: Path, expected_sha: str) -> dict[str, str | int]:
    data = path.read_bytes()
    bundle_sha = hashlib.sha256(data).hexdigest()
    if bundle_sha != expected_sha:
        raise ValueError(f"{path.name} SHA-256 differs from the patch specification")

    count = struct.unpack_from("<I", data, 8)[0]
    for index in range(count):
        offset, _size = struct.unpack_from("<II", data, 0x40 + index * 16 + 4)
        name = data[offset + 48 : offset + 128].split(b"\0")[0].decode()
        if name == "ota/s200_firmware_ota.bin":
            payload_size = struct.unpack_from("<I", data, offset + 8)[0]
            main_payload = data[offset + 128 : offset + 128 + payload_size]
            return {
                "imageSha256": bundle_sha,
                "mainSha256": hashlib.sha256(main_payload).hexdigest(),
                "mainBytes": len(main_payload),
            }
    raise ValueError(f"{path.name} has no Apollo main component")


def main() -> int:
    try:
        spec = json.loads((ROOT / "patches" / "thai_patches.json").read_text())
        stock_path = ROOT / ".cache" / spec["base"]
        artifact_path = ROOT / "build" / f"{stock_path.stem}_thai.bin"
        version = stock_path.stem.removeprefix("g2_")
        pins = [
            dict(PIN_FIELDS.findall(record))
            for record in re.findall(r"Object\.freeze\(\s*\{(.*?)\}\s*\)", PIN.read_text(), re.DOTALL)
        ]
        for label, channel, path, expected_sha in (
            ("artifact", "custom", artifact_path, spec["output_sha256"]),
            ("stock rollback", "official", stock_path, spec["base_sha256"]),
        ):
            expected = image_identity(path, expected_sha)
            image_sha = expected["imageSha256"]
            pin = next((entry for entry in pins if entry.get("imageSha256") == json.dumps(image_sha)), {})
            expected.update(version=version, reportedVersion=version, baseVersion=version,
                            localOnly=True, channel=channel)
            observed = {"channel": '"custom"', **pin}
            if any(observed.get(field) != json.dumps(value) for field, value in expected.items()):
                raise ValueError(f"pin drift detected for {label} {path.name}. "
                                 "Check the bundle and Apollo-main pins in localTempleFlashTargets.js.")
            print(f"webflasher pin matches {label} {image_sha}")
            print(f"  main payload {expected['mainSha256']} ({expected['mainBytes']} bytes)")
    except (OSError, ValueError, KeyError, struct.error) as exc:
        print(f"webflasher pin check FAILED: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
