---
read_when:
  - Investigating slow Thai notifications, dashboard redraws, or scrolling
  - Comparing Thai cache admission, bitmap expansion, or contextual shaping
  - Updating the Blackwall submodule or porting the firmware benchmark
---

# Thai rendering performance on G2 2.5.0.14

The default build combines native glyph metrics and a fast UTF-8 decoder.
It uses 31% fewer CPU instructions than the first native A1 build in the
192-code-point Thai fixture. The first A1 build matched stock English's
GPU submission counts in the integrated 96-code-point fixture and improved
dense Thai rendering in the maintainer's on-glasses trial. See the
[integrated display results](#integrated-display-boundary).

The matched CPU-only smoke runs produced identical composed pixels in all
five shared workloads. For varied 100% Thai at 16 px (192 code points),
median guest work fell from 356,558 instructions with tuned A8 to 190,910
with native A1, a 46.5% reduction. Each A1 frame had 192 raw Thai bitmap calls
and zero Thai flush requests. Both English controls had identical counts
before and after. These measurements cover font routines and the guest caller.

## Native glyph metrics and fast UTF-8 decoding

In the first A1 image, the 192-code-point varied Thai frame spent
87,388 instructions in text decode and shaping, 60,480 in descriptor
lookup and 7,680 in raw bitmap dispatch. The native bitmap is already the
smallest of those three costs.

| 16 px, 192 code points per frame | First A1 | Direct metrics only | Fast decode only | Current default |
| --- | ---: | ---: | ---: | ---: |
| English on patched firmware | 454,822 | 454,822 | 438,034 | 438,034 |
| 50% Thai | 325,034 | 312,778 | 299,012 | 286,756 |
| Varied Thai | 190,910 | 166,366 | 155,562 | 131,018 |
| Repeated ก | 174,598 | 150,406 | 139,258 | 115,066 |

The current default used 31% fewer instructions on varied Thai and
left 67,744 bytes below the OTA flag. The direct-metrics and combined runs
each completed 35 workload cases and 111 measured frames. All final-frame
pixels and descriptors matched the first A1 build. Two direct-metrics
containers timed out during shutdown after capturing complete guest results.
Physical update latency and full GPU submission need separate measurements
for these images.

`--a1-direct-metrics` reads the stock-compatible glyph table for advance and
geometry and reuses the same glyph index for the bitmap callback. Contextual
placement still applies the original offsets. With direct metrics alone,
both English controls used the same number of instructions as the first A1 image.

`--a1-fast-decode` handles ASCII and Thai UTF-8 when the firmware's decoder
slot resolves to the pinned stock function. Other byte sequences, including
malformed Thai, retain stock decoding and offset behavior. In a separate
decoder replay, the change reduced instructions by 40% for a Thai sentence
and 38% for a mixed Thai, Japanese, English and emoji sentence. A Japanese
sentence took 12% more decoder instructions. All four control sentences
returned identical scalars and offsets.

The generator enables both optimizations by default. Select one flag to
measure that optimization by itself, or use `--baseline-a1` to reproduce
the first A1 image. Regenerate `build/thai_font.bin` with `make patch` if needed.

```sh
lane=build/a1-baseline
python3 tools/generate_patch.py --baseline-a1 \
  --stock .cache/g2_2.5.0.14.bin --font-blob build/thai_font.bin \
  --compiler-helper third_party/g2flash/patches/build.py --output "$lane/spec.json"
python3 tools/apply_patches.py .cache/g2_2.5.0.14.bin "$lane/spec.json" "$lane/firmware.bin"
python3 tools/profile_thai_blackwall.py --spec "$lane/spec.json" \
  --patched "$lane/firmware.bin" --output "$lane/blackwall"
```

Use separate output directories for additional runs.

## Historical A8 tuning results

Medians from the matched 16 px renders. Both builds rendered identical
input and used the same guest caller. The stock English control uses the
original firmware’s embedded Latin font.

| 192 code points per frame | Original Thai patch | Tuned Thai patch | Tuned vs. stock English |
| --- | ---: | ---: | ---: |
| Stock English | 445,412 | 445,412 | — |
| English on patched firmware | 455,396 | 456,164 | +2.4% |
| 25% Thai | 471,421 | 437,397 | −1.8% |
| 50% Thai | 483,869 | 416,558 | −6.5% |
| 75% Thai | 498,346 | 384,859 | −13.6% |
| Varied Thai | 502,356 | 357,324 | −19.8% |
| Thai consonants with no cache hits | 568,241 | 427,683 | −4.0% |
| Repeated ก | 337,340 | 297,860 | −33.1% |

The tuned patch adds 768 instructions per English frame relative to the
original Thai patch (0.17%). Varied Thai’s two passes spent 87,388
instructions on text decoding and shaping, down from 116,300. Bitmap work
fell from 291,464 to 175,344 instructions. The warm cache hit 44 times per
varied frame, up from 16, and filled zero slots, down from 176. Every Thai
draw still requests one cache flush. The larger Thai cases are compared
to their own 2.5.0.14 baselines.

| Thai size | Varied text, instruction reduction |
| --- | ---: |
| 16 px | 28.9% |
| 20 px | 32.3% |
| 24 px | 33.0% |
| 28 px | 36.7% |
| 32 px | 39.0% |
| 36 px | 40.2% |
| 40 px | 33.9% |
| 48 px | 36.3% |

The five-frame scrolling medians fell 28.9%, 36.7%, and 36.4% at 16, 28,
and 48 px respectively. Each build completed 186 measured frames. The
tuned run verified 8,312 final-frame glyphs against independent pixel
and geometry references. One container timed out during Renode shutdown
after saving its complete guest result. The report records that exit
separately and verifies the guest evidence.

## Run it locally

Install the development requirements and make Clang and Docker available.
The default target builds the firmware and initializes
`third_party/blackwall` at the checkout’s gitlink. Blackwall’s pinned Linux
ARM64 Renode image is pulled if missing. The benchmark was exercised on
macOS ARM64 with OrbStack.

```sh
python3 -m pip install -r requirements-dev.txt
make benchmark-blackwall BLACKWALL_ARGS=--smoke
make benchmark-blackwall
```

The native A1 smoke run checks five workloads (English, 50% Thai, 100% Thai,
stock English and repeated ก), three frames each. The default output
directory is `build/blackwall-profile-<timestamp>/`.
It contains a JSON report, per-frame CSV, logs, and 576×288 images composed
from the guest’s glyph pixels. The container has no network and mounts
temporary extracted firmware read-only. No firmware is included in the
reports. Use `--output` for a separate new result directory, `--case` to
select a particular case, and `--spec` with `--patched` to profile a local
candidate. The supplied patch manifest authenticates both firmware inputs.

## What the benchmark executes

The M55 guest calls the original UTF-8 and font paths at their
2.5.0.14 addresses. It performs a layout-like pass with text decoding and
descriptor lookup, followed by a draw-preparation pass that repeats both
and calls bitmap dispatch and release. Latin uses the embedded 16 px
native font with a test-owned draw buffer. Thai uses the Maitree
shaping and requests the native raw A1 pointer on the default image. The
legacy A8 lane uses a test-owned draw buffer and Thai bitmap cache. Reported
totals include the guest caller. The
per-routine counters include the connecting Thumb call instruction.

Each static workload uses three frames.
The scrolling fixture advances one row per frame and runs five frames.
The observer counts raw Thai calls and checks that the native path uses no
bitmap cache or flush requests. For legacy A8 it checks hits, misses, bypasses
and final cache state against a replay of the shaped glyph sequence.
Observer-free repetitions check that instrumentation preserves the
instruction totals and output. Independent host decoders check every
final-frame glyph’s pixels and geometry. Glyph composition runs outside
the measured guest.

The fixture starts at the font APIs, with a test-owned draw buffer and
cache-flush and stride callbacks for draw-buffer paths. It validates native
raw pointers against the atlas and checks their pixels against the compact
font source. The report counts flush requests and draw-buffer bytes. It
leaves GPU submission, real cache maintenance,
external XIP font timing, layout invalidation, screen transfer, and
physical FPS unmeasured.

## Historical A8 baseline

### Density and rendering stages

The 16 px frames use six rows of 32 code points, including combining marks.
Totals are medians across the three frames. Percentage changes use patched
Latin as the reference. Baseline OTA SHA-256
`e696da77d7e6bdd14861d261f98788ec9a1fc5c666ed6bd08b1625566f1fabba`.

| Text | Total instructions | Change | Thai cache misses |
| --- | ---: | ---: | ---: |
| Stock Latin | 445,412 | −2.2% | — |
| Patched Latin | 455,396 | — | — |
| 25% Thai | 471,421 | +3.5% | 43 of 48 |
| 50% Thai | 483,869 | +6.3% | 87 of 96 |
| 75% Thai | 498,346 | +9.4% | 134 of 144 |
| 100% varied Thai | 502,356 | +10.3% | 176 of 192 |
| 100% varied Thai, cache bypassed | 406,852 | −10.7% | 192 bypassed |
| 100% repeated ก | 337,340 | −25.9% | 0 of 192, warm |

| CPU work per frame | Patched Latin | Varied Thai | Same Thai, cache bypassed |
| --- | ---: | ---: | ---: |
| Text decoding and contextual selection, two passes | 35,604 | 116,300 | 116,300 |
| Glyph descriptor lookup, two passes | 116,544 | 56,544 | 56,544 |
| Bitmap dispatch and raster work | 266,352 | 291,464 | 195,960 |
| Glyph release | 1,728 | 1,728 | 1,728 |
| Guest caller and phase markers | 35,168 | 36,320 | 36,320 |

Varied Thai requested 192 flush callbacks per frame, including cache hits.
The fixture counts the callback and runs a stub. These 192 glyphs produce
10,080 A8 pixels in 12,288 bytes of stride-aligned draw-buffer rows.
For the same text, warm traffic through one, two and four cache slots
cost 511,692, 506,132 and 502,356 instructions respectively. Tight stride
reduced the four-slot total by 0.14% on this workload.

### All supported sizes

Values are median instructions per code point. The rows and columns are
reduced at larger sizes to keep all glyphs visible. The repeated and
distinct-consonant cases bracket the range of cache reuse.

| Size | Code points | Varied | Varied, cache bypassed | Repeated ก | Distinct consonants |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 16 px | 192 | 2,616 | 2,119 | 1,757 | 2,960 |
| 20 px | 192 | 2,955 | 2,388 | 1,396 | 3,744 |
| 24 px | 192 | 3,296 | 2,728 | 2,096 | 4,459 |
| 28 px | 144 | 3,765 | 3,136 | 1,470 | 5,329 |
| 32 px | 120 | 4,561 | 3,626 | 2,341 | 6,233 |
| 36 px | 96 | 4,862 | 4,062 | 2,478 | 6,948 |
| 40 px | 64 | 5,517 | 4,608 | 2,440 | 7,846 |
| 48 px | 48 | 6,989 | 6,018 | 1,760 | 10,221 |

Bypassing the cache reduced varied Thai CPU work by 13.9–20.5%, and
increased repeated ก work by 38.0–268.8%, depending on size. The scrolling
fixture reproduced the same direction at 16, 28 and 48 px.

## Improvement plan

1. The firmware now admits a bitmap when its glyph appears among the
   preceding four misses. The four-slot LRU and 8 KiB pixel budget remain.
   The recent-miss history uses 16 bytes per runtime font. Tests cover
   cache admission, eviction, reentrancy, and the allocator fallback.
2. Letter shaping skips lookaround for Thai scalars whose glyph cannot
   change. Tile expansion writes up to four A8 pixels at a time and walks
   the tiles without per-tile division. The measured small-font results
   favored the existing decoder for non-tile rows, so those codecs retain
   their original loop. A full A8 atlas would consume 234,600 bytes of
   aligned bitmap data before metadata, against 114,716 bytes of app
   headroom. Selective pre-expansion can be tested if larger sizes remain
   slow on the device.
3. Verify physical parity with the [on-glasses timing harness](thai-performance-device.md).
   Compare previously flashed baseline, candidate,
   and stock controls on the same temple with the same brightness, font
   size, screen area and text update cadence. Include English, Japanese,
   Thai prose, mixed text, and Thai with little glyph reuse. Record cold
   first-paint, warm p50/p95 update latency, dropped updates, and optical
   output. Use an external high-speed capture or firmware timestamps to
   separate rendering from delivery. Start with a 5% CPU instruction
   tolerance against English in the matched offline test and a 10%
   warm p95 latency tolerance against the stock-script scenes on glasses.

## Integrated display boundary

Blackwall’s public stock 2.4.0.24 scenario passed and captured a complete
display frame. Under that board profile, stock and patched 2.5.0.14 both
entered main application reset, then the strict GPIO model rejected a
32-bit read of `0x40010414` at PC `0x00497D9C` after 110,160,583 CPU
instructions. Relocating Blackwall’s existing GPIO156 input model to the
authenticated read PC allowed all five expected samples in stock and the
tuned firmware. Both continued to PC `0x0047763E` and then stopped at the
32-bit load from `0x80100000` after 114,414,881 instructions. That address
belongs to the external font bank. A genuine external font image or a
physical device is needed to exercise native Japanese glyphs.
Relocating Blackwall’s two missing-header diagnostics also let both
images continue to the same IOM6 command-queue guard at `0x40056234`
(PC `0x0058B282`, zero display captures). That diagnostic supplies
invalid headers to exercise the firmware’s missing-font path and leaves
the real external glyphs unavailable.
[Blackwall GPIO156 contract](https://github.com/hmmhmmhm/blackwall/blob/f8f632ae0a8e6146dfbbe6279b440ac8c82ccefa/docs/hardware/power/gpio-role-input-contract.md)

### Paired startup diagnostics beyond IOM6

In temporary copies of the pinned model, both images continued past the
IOM6 guard after relocating its retention-read checkpoint to
`0x0058B282`. The 12-byte instruction window is identical in stock
2.4.0.24, stock 2.5.0.14, and the tuned image. Both images performed one
retention read with global command-queue inputs still unknown and reached
the GPIO117 consumer at `0x00505D36`. Relocating the controller's existing
read checkpoints allowed both to consume its startup event and reach the
firmware's cleared OTA-marker fixture. No guest instructions were replaced.
[Blackwall IOM6 retention contract](https://github.com/hmmhmmhm/blackwall/blob/f8f632ae0a8e6146dfbbe6279b440ac8c82ccefa/docs/hardware/power/iom6-retention-copy-contract.md)

The original virtual controller fixture expected 32 LE Encrypt requests
before advertising. The 2.5.0.14 runs issued 38. The diagnostic checked the
changed request against the actual virtual FIFO and firmware buffer,
verified the fixed response with OpenSSL, and accepted additional
zero-key test requests only at that stage. Both images completed 65
controller commands and consumed 66 replies, then stopped at the
display-bus retention read `0x400602B0` at `0x004ECBAC`. Its 24-byte
instruction window matches the stock 2.4 checkpoint. With that checkpoint
relocated, both reached the same Cortex-M55 retention configuration write
to `0xE001E300` at `0x00496DF2`.

### Completed home-screen frames

The paired run then relocated the existing CPU sleep checkpoints, waited
for the original runtime, and used Blackwall’s modeled touch and UART
exchange. Stock and tuned 2.5.0.14 each reached UI dispatch and renderer
entry. The modeled display captured a complete 576×288 frame. Both captures
matched guest SRAM byte-for-byte and matched each other, with 5,545 nonzero
pixels. The raw frame SHA-256 is
`81200ab102c507de6a5853a33086958d16bcb93168ff631ee76b6c8c391adba2`.

The home-screen content is the clock and English news placeholder. The
paired result covers boot, input handling, and framebuffer output under
Blackwall's reference model. Physical radio, GPU, and lens timing are
unmeasured.

### Full-path Thai bottleneck

Matched news-panel fixtures substituted 13 English or Thai code points in
the temporary guest image’s two existing label strings. The English frame
completed. The Thai run submitted A8 alpha textures, exposing a missing
reference-GPU format. After adding a scoped A8 diagnostic model, Thai issued
66 GPU doorbell writes before the run stopped at a UART1 warning. English
completed with 51. The runs end at different points, so these counts do not
give a completed-frame speed ratio.

The guest logged `CPU GPU sync required for unaligned bitmap` from
`draw_letter_cb`. In the 2.5.0.14 renderer, the raw-texture fast path
checks the identity of the font bitmap callback. A Thai glyph reaches the
synchronized draw-buffer path even when its buffer pointer is aligned.
The CPU-only benchmark exercises bitmap generation with a flush stub and
therefore misses this per-glyph GPU submission and wait. [Ambiq label renderer](https://github.com/AmbiqMicro/LVGL/blob/827744ea0df395a96986baea7a75bf62c5b53164/src/draw/nema_gfx/lv_draw_nema_gfx_label.c)

The first native A1 build used the stock bitmap callback at Thumb
`0x004DC5B1` and immutable bitmap data. Isolated execution verified the
actual image's descriptors, native raw pointer returns, and all
1,104 unpacked Thai and contextual glyph bitmaps. The atlas occupies
28,536 bytes and its native tables occupy 17,952 bytes. The image
leaves 68,056 bytes below the OTA flag. Its fast-path texture submission
used Nema A1 rather than A8. [Ambiq texture formats](https://github.com/AmbiqMicro/LVGL/blob/827744ea0df395a96986baea7a75bf62c5b53164/libs/nema_gfx/include/nema_graphics.h)

With bounded binary-A1 sampling added to the temporary GPU model, the
prototype produced a complete Thai framebuffer that matched guest SRAM.
All 13 Thai code points used the native raw paths (10 flat, 3 aligned),
with zero synchronized fallback calls. The matched English frame recorded
51 GPU doorbells, 27 command lists and 24 completion events. The Thai A1
frame recorded 52 doorbells, 28 lists and 24 completion events. This
short fixture verifies the mechanism and framebuffer output.

A separate dense CPU replay used 192 code points per frame and three
frames per case. The stock English raw path used 149,280 instructions.
Varied Thai used 153,344 with the A1 probe, **2.7% above English** and
51.1% below the tuned A8 path (313,352). Distinct Thai consonants used
142,880. The replay counts actual decoder, descriptor, bitmap and release
instructions in Unicorn. It leaves framebuffer and device timing to the
full display and on-glasses tests.

The full display test also used four lines of 24 characters in the existing
news subtitle. The fixture supplied the string before the firmware’s label
setter allocated and copied it. This left layout, glyph drawing, GPU
submission, and framebuffer conversion to the firmware.

| Matched 96-code-point workload | GPU doorbells | Command lists | Completions | Instructions from dispatch to capture |
| --- | ---: | ---: | ---: | ---: |
| Stock English | 63 | 39 | 24 | 65,027,187 |
| A1 build, English | 63 | 39 | 24 | 65,008,829 |
| A1 build, Thai | 63 | 39 | 24 | 65,166,343 |

Stock and A1 English produced byte-identical frames. Both dense Thai runs
displayed all four lines, produced the same frame hash, and routed all 96
Thai code points through the native bitmap path (76 flat, 20 aligned).
The model recorded zero synchronization fallbacks or GPU rejections.
The dispatch-to-capture count includes other UI work in the same virtual
scene. Native Japanese and physical timing remain unmeasured.

Rebuild and verify the default artifact with `make patch && make check`.
Use the diagnostic wrapper to extract the main payload and layout report.

```sh
make patch
python3 tools/build_native_a1_probe.py --output build/native-a1-probe
python3 tools/verify_native_a1_probe.py build/native-a1-probe
```

Choose a new output directory when repeating the build. Pass
`--baseline-a1` to the wrapper to reproduce the first A1 image used in the
integrated display fixture.

The diagnostic OTA is byte-identical to the default firmware. Both checks
compare raw pointers, unpacked pixels and geometry for 1,104 canonical
cases and 680 contextual cases. For Case USB preparation and physical timing,
see the [on-glasses timing guide](thai-performance-device.md).

Blackwall pin
[`f8f632a`](https://github.com/hmmhmmhm/blackwall/tree/f8f632ae0a8e6146dfbbe6279b440ac8c82ccefa).
See the [2.5.0.14 rebase record](rebases/2.5.0.14.md) for firmware hashes,
memory bounds and build provenance.
