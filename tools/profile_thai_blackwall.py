#!/usr/bin/env python3
"""Profile the G2 2.5.0.14 font routines in Blackwall’s pinned Renode runtime."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from datetime import datetime
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from blackwall_perf import inputs as fixtures
from blackwall_perf import verify

ROOT = fixtures.ROOT
BLACKWALL = ROOT / "third_party/blackwall"
IMAGE = ("ghcr.io/hmmhmmhm/blackwall-renode@sha256:"
         "4f5f20c390e8c0d2b6336cdb708023cd2110e98ebaed9ae59f995bc057cbc0f8")
ENGINE = "sha256:e840c2b9a83dbf9be060047839aaaf6d434e7d4c52635191319afc14f4217649"


def runtime():
    if not (BLACKWALL / "tools/run_renode_m55_probe.py").is_file():
        raise ValueError("Initialize Blackwall with git submodule update --init third_party/blackwall")
    git = ["git", "-C", str(BLACKWALL)]
    revision = subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip()
    expected = subprocess.check_output(
        ["git", "-C", str(ROOT), "rev-parse", ":third_party/blackwall"], text=True).strip()
    changed = subprocess.check_output([*git, "status", "--porcelain", "-uno"], text=True).strip()
    if revision != expected or changed:
        raise ValueError(f"Blackwall must match the clean submodule revision {expected}")
    if subprocess.run(["docker", "image", "inspect", ENGINE], stdout=subprocess.DEVNULL,
                      stderr=subprocess.DEVNULL).returncode:
        subprocess.run(["docker", "pull", "--platform", "linux/arm64", IMAGE], check=True)
    image_id = subprocess.check_output(["docker", "image", "inspect", ENGINE, "--format", "{{.Id}}"], text=True).strip()
    if image_id != ENGINE:
        raise ValueError(f"Unexpected Renode image ID {image_id}")
    sys.path.insert(0, str(BLACKWALL / "tools"))
    from run_renode_m55_probe import execute
    return revision, execute


def execute_case(bench, output, case, inputs, execute, cache_admission_window, native_a1):
    directory = bench / case.name
    directory.mkdir(mode=0o700)
    frames, height, baseline, slots, slot_bytes = fixtures.prepare_case(directory, case, *inputs, native_a1)
    lane = bench / case.firmware
    command = ["docker", "run", "--rm", "--pull=never", "--network", "none", "--memory", "512m",
               "--cpus", "1", "--pids-limit", "128", "--cap-drop", "ALL", "--security-opt", "no-new-privileges"]
    for source, target, access in ((fixtures.TOOLS, "tool", "ro"), (bench, "bench", "ro"),
                                   (directory, "case", "ro"), (lane, "firmware", "ro"),
                                   (directory, "out", "rw")):
        command.extend(["-v", f"{source}:/{target}:{access}"])
    command.extend([ENGINE, "--disable-gui", "--console", "-p", "-e", "quit", "/tool/bench.resc"])
    log_file = output / f"{case.name}.log"
    shutdown_timeout = False
    try:
        log = execute(command, directory, "renode", timeout=75, stream=True)
    except subprocess.TimeoutExpired:
        # Renode can hang during disposal after a completed guest run.
        # A missing completion record still fails, even with a partial log.
        if not (directory / "status.json").is_file():
            raise
        log = (directory / "renode.log").read_text()
        shutdown_timeout = True
    finally:
        temporary_log = directory / "renode.log"
        if temporary_log.exists():
            log_file.write_bytes(temporary_log.read_bytes())
    lines = frames[-1]
    image, metrics, count = verify.validate_pixels(directory, case, lines, height, baseline, inputs[1], inputs[0], native_a1)
    measurements = verify.verify_measurements(log, case, frames, slots, cache_admission_window, native_a1)
    verify.verify_cache(directory, case, measurements, slots)
    raster = hashlib.sha256(image.tobytes()).hexdigest()
    if case.name in {"density-0", "density-25", "density-50", "density-75", "density-100", "repeated-16"}:
        image.save(output / f"{case.name}.png")
    cold = measurements[0]["instructions"]
    print(f"{case.name}: {count} glyphs verified, {cold:,} cold instructions", flush=True)
    return dict(case=asdict(case), slots=slots, slot_bytes=slot_bytes, lines=frames,
                shutdown_timeout=shutdown_timeout,
                metrics_sha256=metrics, image_sha256=raster, frames=measurements)


def verify_pairs(results):
    lookup = {row["case"]["name"]: row for row in results}
    pairs = [(name, name.removesuffix("-plain")) for name in lookup
             if name.endswith("-plain") and name.removesuffix("-plain") in lookup]
    for plain, observed in pairs:
        a, b = lookup[plain], lookup[observed]
        assert [f["instructions"] for f in a["frames"]] == [f["instructions"] for f in b["frames"]]
        assert [f["layout"]["total"] for f in a["frames"]] == [f["layout"]["total"] for f in b["frames"]]
    image_pairs = pairs + [("stock-latin", "density-0"), ("varied-busy-16", "density-100")]
    if "varied-tight" in lookup:
        image_pairs.extend([("varied-tight", "density-100"), ("repeat-tight", "repeated-16"),
                            ("varied-1-slot", "density-100"), ("varied-2-slot", "density-100")])
    for name in lookup:
        if name.startswith("scroll-") and name.endswith("-busy"):
            image_pairs.append((name, name.removesuffix("-busy")))
        if "-busy-" in name and name != "varied-busy-16":
            text, _, size = name.split("-")
            baseline = "repeated-16" if (text, size) == ("repeat", "16") else f"{text}-{size}"
            image_pairs.append((name, baseline))
    for name, original in image_pairs:
        if name not in lookup or original not in lookup:
            continue
        assert lookup[name]["metrics_sha256"] == lookup[original]["metrics_sha256"], (name, original)
        assert lookup[name]["image_sha256"] == lookup[original]["image_sha256"], (name, original)


def write_csv(path, results):
    rows = []
    for row in results:
        for frame in row["frames"]:
            record = {**row["case"], "slots": row["slots"], "slot_bytes": row["slot_bytes"],
                      "frame": frame["frame"], "codepoints": frame["codepoints"], "thai": frame["thai"],
                      "instructions": frame["instructions"], "cache_fills": frame["cache_fills"],
                      "cache_hits": frame["cache_hits"]}
            for name in ("layout", "draw"):
                stage = frame[name]
                record[f"{name}_total"] = stage["total"]
                for counter in ("flush_calls", "glyph_pixels", "draw_buffer_bytes"):
                    record[f"{name}_{counter}"] = stage[counter] if row["case"]["detail"] else ""
                for kind in ("instructions", "calls"):
                    for label, value in stage[kind].items():
                        record[f"{name}_{label}_{kind}"] = value if row["case"]["detail"] else ""
            rows.append(record)
    with path.open("w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    if not __debug__:
        parser.error("Run without -O to keep pixel and counter validation enabled")
    version = fixtures.VERSION
    parser.add_argument("--stock", type=Path, default=ROOT / f".cache/g2_{version}.bin")
    parser.add_argument("--patched", type=Path, default=ROOT / f"build/g2_{version}_thai.bin")
    parser.add_argument("--spec", type=Path, default=ROOT / "patches/thai_patches.json")
    parser.add_argument("--output", type=Path, default=ROOT / "build" / datetime.now().strftime("blackwall-profile-%Y%m%d-%H%M%S"))
    parser.add_argument("--smoke", action="store_true", help="run the short profiling matrix")
    parser.add_argument("--jobs", type=int, choices=range(1,5), default=2)
    parser.add_argument("--case", action="append", help="run only the named case; repeat to select more")
    options = parser.parse_args()
    output = options.output.resolve()
    spec = json.loads(options.spec.read_text())
    cache_admission_window = spec["metadata"].get("cache_admission_window", 0)
    native_a1 = spec["metadata"].get("native_a1")
    cases = fixtures.cases(options.smoke, native_a1)
    if options.case:
        unknown = set(options.case) - {case.name for case in cases}
        if unknown:
            parser.error(f"Unknown cases: {', '.join(sorted(unknown))}")
        cases = [case for case in cases if case.name in options.case]
    revision, execute = runtime()
    output.mkdir(mode=0o700, parents=True)
    with TemporaryDirectory(prefix="g2-thai-blackwall-") as work:
        bench = Path(work).resolve()
        images, font = fixtures.firmware_inputs(bench, options.stock, options.patched, spec)
        symbols = fixtures.compile_guest(bench)
        with ThreadPoolExecutor(max_workers=options.jobs) as workers:
            jobs = [workers.submit(execute_case, bench, output, case, (images, font, symbols),
                                   execute, cache_admission_window, native_a1)
                    for case in cases]
            results = [job.result() for job in jobs]
    verify_pairs(results)
    report = dict(firmware=version, blackwall_commit=revision, runtime=IMAGE,
                  stock_sha256=spec["base_sha256"], patched_sha256=spec["output_sha256"],
                  guest_scope="CPU font calls in an isolated M55 with test caller and framebuffer composition on the host",
                  bitmap_backend="native-a1" if native_a1 else "legacy-a8",
                  cache_admission_window=cache_admission_window,
                  cases=results)
    (output / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    write_csv(output / "measurements.csv", results)
    frames = sum(len(result["frames"]) for result in results)
    print(f"BLACKWALL_PROFILE_OK {len(results)} cases, {frames} frames: {output}")


if __name__ == "__main__":
    main()
