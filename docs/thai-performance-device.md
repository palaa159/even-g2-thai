---
read_when:
  - Measuring English, Japanese, and Thai update latency on an Even G2
  - Checking whether the tuned Thai firmware meets the physical parity goal
---

# On-glasses text timing

The [Blackwall benchmark](thai-performance-blackwall.md) measures CPU work
in the firmware font routines. This harness exercises the actual EvenHub
text container through the phone app, BLE, firmware, renderer, and lens.
It separates the SDK acknowledgement from the first camera frame showing
the complete update. The SDK exposes plain text with wrapping and the native
font size. [EvenHub display API](https://hub.evenrealities.com/docs/build/display)

## Prepare the native A1 test build

The Blackwall dense Thai fixture reached the same submission counts as
stock English. To prepare that exact experimental firmware and an isolated
Case-USB companion, use a new pair of output directories.

```sh
make build
python3 tools/build_native_a1_probe.py --output build/native-a1-probe
python3 tools/prepare_native_a1_webflasher.py build/native-a1-probe --output build/native-a1-webflasher
node tools/check_webflasher_artifacts.mjs build/native-a1-webflasher build/native-a1-probe/native-a1-probe-ota.bin
```

The preparation step verifies the actual Thai pixels before pinning the
diagnostic bundle and main payload in the isolated companion. The
companion also has the verified 2.5.0.14 stock rollback pin. Build and
serve it using its existing `npm ci` and `npm run dev` workflow.
See the [flashing guide](flashing.md) for the separate device write.

## Run the local preview

Launch the preview with the LAN address of the computer running it. The Python
launcher checks the pinned EvenHub SDK 0.0.16 package and serves the app and SDK
from the same origin. The default bind address is loopback.

```sh
python3 tools/serve_g2_display_bench.py --bind <computer-lan-ip>
evenhub qr --url http://<computer-lan-ip>:8766/
```

Open the QR from the Even Realities phone app’s developer section. The phone
and computer must share a reachable network. Local preview runs through the
paired phone and glasses without publishing an app. [EvenHub local testing](https://hub.evenrealities.com/docs/test/local-testing)

Select the installed firmware, script, and density on the phone. The firmware
selection is a label. Stock and custom 2.5.0.14 report the same version, so keep
an independent record of which bundle was actually installed before each run.
The preview sends ordinary UI requests. See the [flashing guide](flashing.md)
for any separate firmware change and stock rollback.

## Collect comparable captures

1. Keep phone, glasses, temple, brightness, and camera setup fixed. Record
   the phone marker and one lens in the same shot at 120 fps or faster.
   Prefer 240 fps to resolve small timing differences. Check that all text
   rows and the final `Fnnn` marker fit in the lens before using a capture.
2. Run English and Japanese on stock. Run varied Thai on the tuned firmware,
   and repeat English or Japanese on it to measure any native-script change.
   Vary the order across repeat runs. Run the original Thai firmware as a
   separate before/after control when available.
3. Use matching densities for each pair. Sparse frames contain one line of
   16 code points. Dense frames contain six lines of 16, including Thai
   combining marks. All scripts add the same ASCII frame marker. Japanese
   and Thai have matching UTF-8 payload sizes. English requires fewer
   transport bytes. The repeated ก case exercises hot glyph reuse.
4. Each recording contains one cold page creation, two warm-up updates and
   30 samples. The phone marker changes before each SDK request. The lens
   marker is part of the same text container and follows the workload text.
   The sender serializes updates with a minimum 600 ms interval. Save the
   timing JSON, then reopen the QR preview before starting another run to
   get a fresh page creation.
5. Annotate the first camera frame showing each marker on the phone and the
   first showing the same marker at the end of the complete visible lens
   update. Use the original camera frame numbers and recording frame rate.
   If an update never becomes visible before the next phone marker, leave
   its lens cell empty. Include a row for every dispatched marker.

```csv
marker,phone_frame,lens_frame
F001,100,140
F002,260,290
F003,420,449
```

## Read the results

```sh
python3 tools/analyze_g2_display_capture.py tuned-thai.json tuned-thai.csv --fps 240 \
  --reference stock-japanese.json stock-japanese.csv
```

Run the same comparison with the stock English capture. The analyzer reports
cold first paint, warm p50 and p95 optical delay, missed or rejected updates,
and SDK acknowledgement latency. The `within-tolerance` result uses a 10%
warm p95 tolerance and includes a one-camera-frame uncertainty allowance on
each capture. Data near the boundary are inconclusive. A run with missing
lens frames or an incomplete warm sample cannot pass. Keep the video for
checking Thai tone placement, text wrapping, or partial updates.

Optical elapsed time starts at the visible phone marker and includes
the brief delay before submission, BLE transfer, and visible rendering.
The JSON includes the time spent preparing the phone marker before sending
each request. Camera comparisons therefore cover the user's end-to-end
experience. The Blackwall instruction counts provide separate evidence
about the firmware CPU stage.

## Local verification

```sh
node --test tests/g2_display_bench.test.mjs
python3 -m unittest discover -s tests -p test_g2_display_capture.py
python3 tools/serve_g2_display_bench.py --prepare-only
```

The tests check workload sizes, event sequencing, rejection handling, and
optical comparison outcomes. Physical lens layout and timing require a
recording from the paired G2.
