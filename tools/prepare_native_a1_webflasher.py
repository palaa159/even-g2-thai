#!/usr/bin/env python3
"""Prepare a separate Case-USB WebFlasher checkout for the native A1 experiment."""
from __future__ import annotations

import argparse
from io import BytesIO
import json
import os
from pathlib import Path
import re
import subprocess
import tarfile

from check_webflasher_pin import image_identity
from verify_native_a1_probe import verify_probe

ROOT = Path(__file__).resolve().parents[1]
COMPANION = ROOT / "third_party/evenRealities-webflasher"
COMPANION_COMMIT = "c437fdf22b71c7e3c0b9de2b4669d8a4847ce919"
OVERLAY = ROOT / "patches/webflasher_case_usb_thai.patch"
TARGETS = "src/lib/localTempleFlashTargets.js"


def replace_probe_pin(source: str, probe: dict, release: dict) -> str:
    for key in ("imageSha256", "mainSha256", "mainBytes"):
        before = f"    {key}: {json.dumps(release[key])},"
        after = f"    {key}: {json.dumps(probe[key])},"
        if source.count(before) != 1:
            raise ValueError(f"The compiled release overlay has an unexpected {key} pin")
        source = source.replace(before, after)
    source, changes = re.subn(
        r'    label: "Thai G2 2\.5\.0\.14[^"\n]+",',
        '    label: "Thai G2 2.5.0.14 · Native A1 diagnostic · local Case USB only",',
        source,
    )
    if changes != 1:
        raise ValueError("Expected one custom Thai target in the release overlay")
    return source


def prepare(folder: Path, output: Path) -> None:
    validation = verify_probe(folder, (ROOT / "build/thai_font.bin").read_bytes())
    probe = image_identity(folder / "native-a1-probe-ota.bin", validation["bundle_sha256"])
    manifest = json.loads((ROOT / "patches/thai_patches.json").read_text())
    release = image_identity(ROOT / "build/g2_2.5.0.14_thai.bin", manifest["output_sha256"])
    archive = subprocess.check_output(["git", "-C", str(COMPANION), "archive", COMPANION_COMMIT])
    output.mkdir(mode=0o700, parents=True)
    with tarfile.open(fileobj=BytesIO(archive)) as src:
        src.extractall(output, filter="data")

    # Apply to this isolated checkout, even when it sits under the main repository.
    env = {**os.environ, "GIT_CEILING_DIRECTORIES": str(output.parent)}
    for args in (["--check"], []):
        subprocess.run(["git", "apply", *args, str(OVERLAY)], cwd=output, env=env, check=True)
    pins = output / TARGETS
    pins.write_text(replace_probe_pin(pins.read_text(), probe, release), encoding="utf-8")
    (output / "native-a1-test-manifest.json").write_text(json.dumps({
        "companion_commit": COMPANION_COMMIT, "probe": probe, "verification": validation,
        "stock_rollback": manifest["base_sha256"],
        "hardware_validated": False,
    }, indent=2) + "\n")
    print(f"Prepared isolated Case-USB test checkout at {output}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("probe", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    prepare(args.probe.resolve(), args.output.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
