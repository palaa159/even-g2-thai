#!/usr/bin/env python3
"""Compare EvenHub acknowledgments with first visible optical frames."""
import argparse
import csv
import json
import math
from pathlib import Path
from statistics import median

SUITE, SDK = "g2-display-v1", "0.0.16"
FIELDS = ["marker", "phone_frame", "lens_frame"]
PAIR_FIELDS = ("suite", "sdk", "rows", "columns", "samples", "warmup", "cadenceMs")


def timings(samples):
    if not samples:
        return None
    ordered = sorted(samples)
    return {
        "p50_ms": median(ordered),
        "p95_ms": ordered[math.ceil(0.95 * len(ordered)) - 1],
        "max_ms": ordered[-1],
    }


def manifest_profile(manifest):
    if any(manifest.get(field) != value for field, value in {
        "suite": SUITE, "sdk": SDK, "columns": 16, "samples": 30,
        "warmup": 2, "cadenceMs": 600,
    }.items()):
        raise ValueError("Unsupported benchmark protocol or unequal workload settings")
    script = manifest.get("script")
    rows = manifest.get("rows")
    if (script not in {"english", "japanese", "thai", "thai-repeat"} or rows not in {1, 6}
            or manifest.get("build") not in {"stock", "baseline", "tuned"}):
        raise ValueError("Unsupported workload or firmware label")
    entries = manifest["attempts"]
    max_count = 1 + manifest["warmup"] + manifest["samples"]
    if (len(entries) > max_count
            or (manifest["complete"] and len(entries) != max_count)):
        raise ValueError("Timing log has an inconsistent sample count")
    encoded_bytes = 4 + rows * (16 * (1 if script == "english" else 3) + 1)
    for seq, entry in enumerate(entries, 1):
        kind = "startup" if seq == 1 else "warmup" if seq <= 3 else "sample"
        if (entry["marker"] != f"F{seq:03d}" or entry["sequence"] != seq
                or entry["kind"] != kind or entry["bytes"] != encoded_bytes):
            raise ValueError(f"Unexpected marker, payload length or phase for entry {seq}")
        phase = entry["result"]
        ack, lead = entry["ackMs"], entry["phoneLeadMs"]
        if (phase not in {"ok", "rejected", "error"} or
                (phase in {"ok", "rejected"} and not valid_time(ack)) or
                (phase == "error" and ack is not None) or not valid_time(lead)):
            raise ValueError(f"Malformed timing sample {seq}")
        if phase != "ok" and (seq != len(entries) or manifest["complete"]):
            raise ValueError("An update failed before the reported end of the run")
    return entries


def valid_time(value):
    return type(value) in (int, float) and math.isfinite(value) and value >= 0


def parse_capture(capture, entries):
    reader = csv.DictReader(capture)
    if reader.fieldnames != FIELDS:
        raise ValueError("Expected CSV columns marker,phone_frame,lens_frame")
    result = {}
    previous_phone = previous_lens = -1
    for row in reader:
        marker, phone, lens = (row[field] for field in FIELDS)
        if None in row or marker in result or phone is None or lens is None:
            raise ValueError(f"Malformed or duplicate optical annotation for {marker}")
        phone = int(phone)
        lens = int(lens) if lens.strip() else None
        if (phone <= previous_phone or
                (lens is not None and (lens < phone or lens <= previous_lens))):
            raise ValueError(f"Invalid frame order for {marker}")
        previous_phone = phone
        if lens is not None:
            previous_lens = lens
        result[marker] = (phone, lens)
    if list(result) != [entry["marker"] for entry in entries]:
        raise ValueError("Annotate each attempted marker in order. Use an empty lens frame for a miss.")
    phone_frames = [phone for phone, _ in result.values()]
    for i, (marker, (_, lens)) in enumerate(result.items()):
        if lens is not None and i + 1 < len(phone_frames) and lens >= phone_frames[i + 1]:
            raise ValueError(f"{marker} appeared after the next phone marker; leave its lens frame empty")
    return result


def summarize(manifest, capture, fps):
    if not valid_time(fps) or fps <= 0:
        raise ValueError("Capture FPS must be positive")
    entries = manifest_profile(manifest)
    optical = parse_capture(capture, entries)
    frame_ms = 1000 / fps
    samples, ack, lead = [], [], []
    missing, pre_sample_missed, rejected = 0, 0, 0
    cold = None
    startup_ok = False
    for entry in entries:
        phone, lens = optical[entry["marker"]]
        observed = (lens - phone) * frame_ms if lens is not None else None
        if entry["kind"] == "startup":
            cold = {"optical_ms": observed, "sdk_ack_ms": entry["ackMs"]}
            startup_ok = observed is not None and entry["result"] == "ok"
        if entry["kind"] != "sample":
            pre_sample_missed += observed is None
            continue
        if observed is None:
            missing += 1
        else:
            samples.append(observed)
        if entry["result"] == "ok":
            ack.append(entry["ackMs"])
        else:
            rejected += 1
        lead.append(entry["phoneLeadMs"])
    return {
        "complete": manifest["complete"] and len(samples) == manifest["samples"]
                    and not rejected and not pre_sample_missed and startup_ok,
        "build": manifest["build"], "script": manifest["script"], "rows": manifest["rows"],
        "fps": fps, "frame_ms": frame_ms, "cold": cold, "sample_observed": len(samples),
        "sample_missed": missing, "pre_sample_missed": pre_sample_missed, "sample_rejected": rejected,
        "warm_optical": timings(samples), "warm_sdk_ack": timings(ack), "warm_phone_lead": timings(lead),
    }


def compare(manifest, capture, reference, reference_capture):
    if any(manifest[key] != reference[key] for key in PAIR_FIELDS):
        raise ValueError("Comparison requires the same density, cadence, and SDK settings")
    if manifest["build"] != "tuned" or manifest["script"] not in {"thai", "thai-repeat"}:
        raise ValueError("Use the tuned Thai capture as the candidate")
    if reference["build"] != "stock" or reference["script"] not in {"english", "japanese"}:
        raise ValueError("Use a stock English or Japanese capture as the reference")
    if not capture["complete"] or not reference_capture["complete"]:
        return {"result": "incomplete", "reason": "Complete, visible captures are required on both builds"}
    target = capture["warm_optical"]["p95_ms"]
    control = reference_capture["warm_optical"]["p95_ms"]
    margin = target - 1.1 * control
    uncertainty = capture["frame_ms"] + 1.1 * reference_capture["frame_ms"]
    if margin <= -uncertainty:
        result = "within-tolerance"
    elif margin > uncertainty:
        result = "outside-tolerance"
    else:
        result = "inconclusive"
    return {"result": result, "tolerance": 0.10, "tuned_p95_ms": target,
            "stock_p95_ms": control, "margin_ms": margin, "camera_uncertainty_ms": uncertainty}


def read_run(log, capture_path, fps):
    manifest = json.loads(log.read_text())
    with capture_path.open(newline="") as file:
        return manifest, summarize(manifest, file, fps)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--fps", required=True, type=float, help="Original optical recording frame rate")
    parser.add_argument("--reference", type=Path, nargs=2, metavar=("LOG", "CAPTURE"))
    parser.add_argument("--reference-fps", type=float)
    args = parser.parse_args()
    if args.reference_fps is not None and not args.reference:
        parser.error("--reference-fps requires --reference")
    try:
        manifest, profile = read_run(args.log, args.capture, args.fps)
        data = {"capture": profile}
        if args.reference:
            fps = args.fps if args.reference_fps is None else args.reference_fps
            reference, stock = read_run(*args.reference, fps)
            data.update(reference=stock, comparison=compare(manifest, profile, reference, stock))
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.error(str(error))
    print(json.dumps(data, indent=2))


if __name__ == "__main__":
    main()
