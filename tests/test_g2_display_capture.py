from io import StringIO
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from analyze_g2_display_capture import compare, summarize


def run_fixture(build, script, lens_latency, miss=None):
    manifest = dict(suite="g2-display-v1", sdk="0.0.16", columns=16,
                    rows=6, warmup=2, samples=30, cadenceMs=600,
                    build=build, script=script, complete=True, attempts=[])
    csv = "marker,phone_frame,lens_frame\n"
    for i in range(1, 34):
        marker = f"F{i:03d}"
        manifest["attempts"].append(dict(
            sequence=i, marker=marker, bytes=106 if script == "english" else 298,
            kind="startup" if i == 1 else "warmup" if i <= 3 else "sample",
            phoneLeadMs=20, ackMs=35, result="ok",
        ))
        phone = i * 160
        lens = "" if i == miss else phone + (lens_latency + 20 if i == 1 else lens_latency)
        csv += f"{marker},{phone},{lens}\n"
    return manifest, csv


class DisplayCaptureTests(unittest.TestCase):
    def test_optical_and_bridge_timings_are_separate(self):
        manifest, csv = run_fixture("tuned", "thai", 36)
        profile = summarize(manifest, StringIO(csv), 240)
        self.assertTrue(profile["complete"])
        self.assertEqual(profile["warm_optical"]["p95_ms"], 150)
        self.assertEqual(profile["warm_sdk_ack"]["p95_ms"], 35)
        self.assertAlmostEqual(profile["cold"]["optical_ms"], 56 * 1000 / 240)

    def test_comparison_accounts_for_camera_frame_uncertainty(self):
        ref, csv = run_fixture("stock", "japanese", 36)
        stock = summarize(ref, StringIO(csv), 240)
        for frames, result in ((36, "within-tolerance"), (39, "inconclusive"), (45, "outside-tolerance")):
            manifest, csv = run_fixture("tuned", "thai", frames)
            got = compare(manifest, summarize(manifest, StringIO(csv), 240), ref, stock)
            self.assertEqual(got["result"], result)

    def test_missing_lens_marker_prevents_a_parity_pass(self):
        manifest, csv = run_fixture("tuned", "thai", 36, miss=13)
        candidate = summarize(manifest, StringIO(csv), 240)
        self.assertEqual(candidate["sample_missed"], 1)
        self.assertFalse(candidate["complete"])
        ref, csv = run_fixture("stock", "english", 36)
        self.assertEqual(compare(manifest, candidate, ref, summarize(ref, StringIO(csv), 240))["result"],
                         "incomplete")

    def test_missing_warmup_prevents_a_parity_pass(self):
        manifest, csv = run_fixture("tuned", "thai", 36, miss=2)
        candidate = summarize(manifest, StringIO(csv), 240)
        self.assertEqual(candidate["pre_sample_missed"], 1)
        self.assertEqual(candidate["sample_observed"], 30)
        self.assertFalse(candidate["complete"])

    def test_requires_one_ordered_annotation_for_each_attempt(self):
        manifest, csv = run_fixture("stock", "english", 36)
        for bad_csv in (csv.replace("F013,2080,2116\n", ""), csv.replace("F013,", "F012,")):
            with self.assertRaises(ValueError):
                summarize(manifest, StringIO(bad_csv), 240)
