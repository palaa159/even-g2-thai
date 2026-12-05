#!/usr/bin/env python3
"""Build the isolated G2 2.5.0.14 native-A1 rendering probe."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from apply_patches import apply_spec
import generate_patch as patch
from verify_firmware import verify

ROOT = Path(__file__).resolve().parents[1]


def make_image(stock: bytes, font: bytes, compile_result: dict) -> tuple[bytes, dict]:
    spec = patch.build_spec(stock, font, compile_result, native_a1=True)
    image = apply_spec(stock, spec)
    verify(image)
    _, component, _ = patch.mainapp(image)
    meta = spec["metadata"]
    end = int(meta["programmed_end"], 16)
    return image, {
        "payload_offset": component + 128,
        "programmed_end": meta["programmed_end"],
        "available_before_ota_flag": patch.APP_MAX_END - end,
        **meta["native_a1"],
        "code": meta["code_bytes"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stock", type=Path, default=ROOT / ".cache/g2_2.5.0.14.bin")
    parser.add_argument("--font", type=Path, default=ROOT / "build/thai_font.bin")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--baseline-a1", action="store_true", help="reproduce the first native A1 image")
    args = parser.parse_args()
    flags = (patch.NATIVE_A1_FLAG,) if args.baseline_a1 else patch.DEFAULT_A1_FLAGS
    build = patch.compile_hook(ROOT / "third_party/g2flash/patches/build.py",
                               ROOT / "patches/thai_font.c", *flags)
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
