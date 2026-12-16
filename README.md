# g2-thai

`g2-thai` patches the Even Realities G2 2.5.0.14 firmware with a Thai bitmap
fallback font. It uses Maitree ExtraLight at native pixel resolution and preserves the stock
LVGL/FreeType paths for Latin, Japanese, and other unrelated glyphs.

The project does not redistribute Even's firmware. The build downloads the
vendor image from Even's CDN, verifies its SHA-256, applies a committed binary
patch, verifies every EVENOTA checksum, and writes:

```text
build/g2_2.5.0.14_thai.bin
```

## Build

From a plain clone, run:

```sh
make build
```

The build initializes [`third_party/g2flash`](https://github.com/jimrandomh/g2flash)
automatically at reviewed commit `877c8d9490db0d3717ca012dd0f54556af3701bd`.
It supplies the Thumb-2 compiler helper; no sibling checkout is needed.
Existing helper checkouts must match that revision and have no source changes.
Set `G2FLASH_ROOT=/path/to/g2flash` to use a separately managed checkout with
the same checks. Firmware writes use the
vendored WebFlasher Case-USB route documented in [`docs/flashing.md`](docs/flashing.md).

`make build` needs only Python 3 and its standard library. To regenerate the
font payload and committed patch after source changes (Python 3.10+):

```sh
python3 -m pip install -r requirements-dev.txt
make patch
make check
```

Patch regeneration also writes `build/thai-preview.png`, rendered from the
same packed glyph payload and positioning logic used by the firmware callback.

GitHub Actions derives archive paths and the artifact name from the committed
patch's firmware version. `python3 tools/prepare_ci_artifact.py` verifies the
built image against its patch/rebase digests and renders the preview from the
embedded font before packaging the firmware, checksum manifest, current rebase
evidence and font license. This keeps archive inputs aligned after a rebase.

The production font is [Maitree ExtraLight](fonts/maitree/Maitree-ExtraLight.ttf),
the lightest published Google Fonts weight (CSS 200), pinned by SHA-256 and
Google Fonts commit. Its original outlines, advances and hinting remain intact.
The [OFL license](fonts/maitree/OFL.txt) and [source provenance](fonts/maitree/source.json)
are vendored with it. Regeneration uses Pillow 11.3.0, FreeType 2.13.3 and
fontTools 4.66.1. It uses native monochrome rasterization without erosion,
skeletonization or bitmap enlargement.

[Thai font research](docs/thai-pixel-font.md) documents the stock renderer,
Maitree's contextual vowel/tone forms, สระลอย checks, and the lossless storage.
The earlier user-supplied AMD font remains only for historical comparison tests.
Its embedded copyright is "All rights reserved" with no license field; the
existing permission covers this project's reproduction, not reuse elsewhere.

## Rendering performance

The default 2.5.0.14 build uses the stock bitmap callback with an immutable
Thai A1 atlas, reads glyph metrics from the native table, and has a fast
path for ASCII and Thai UTF-8. It uses 31% fewer CPU instructions than the
first A1 build in Blackwall's dense Thai fixture.

Run `make benchmark-blackwall` with the development requirements, Clang and
Docker available. The target initializes the optional `third_party/blackwall`
submodule and profiles the stock and patched 2.5.0.14 font routines. Use
`make benchmark-blackwall BLACKWALL_ARGS=--smoke` for a short run.

The [Blackwall benchmark and improvement plan](docs/thai-performance-blackwall.md)
records the measurements, the reproduction steps and the remaining display
tests on glasses.

## Firmware updates and rebasing

Configure the extracted app constants locally as described in the
[firmware URL guide](docs/firmware-download.md), then resolve a public G2 or R1 URL:

```sh
python3 even_firmware.py --save-login --email you@example.com --serial YOUR_G2_SERIAL
python3 even_firmware.py --firmware-version 2.4.0.24 --json
python3 even_firmware.py --r1 --serial YOUR_R1_SERIAL --json
```

The first command saves the login in macOS Keychain; later G2 and R1 requests
reuse it. The client prints metadata and URLs without downloading or flashing.
The client's recovered app header is still `2.4.0`. Discovery of the current
`2.5.0.14` release used the authenticated `check_latest_firmware` endpoint
and signed app version `2.5.0`. The `--firmware-version` flag validates the
version offered by the server. See the [current rebase](docs/rebases/2.5.0.14.md).
See the [firmware URL guide](docs/firmware-download.md) for version overrides,
login removal, environment variables and tests, and the
[Android 2.4.0 protocol evidence](docs/protocol.md) for the recovered request contract.

When the installed glasses version changes, follow the complete
[`docs/firmware-rebase.md`](docs/firmware-rebase.md) playbook before rebuilding
or flashing. It covers official OTA discovery, APK/API analysis, address
relocation, checksum and MRAM gates, rollback evidence, and worked versioned
rebase records.

## Flash and roll back

`flash.sh` reproduces the whole flow. The write itself stays a manual step in
the Case-USB WebFlasher, one temple at a time.

```sh
./flash.sh prepare ~/Downloads/g2-thai-flash   # build, check pins, copy both images + SHA256SUMS
./flash.sh flash ~/Downloads/g2-thai-flash     # verify, print the steps, serve the writer
./flash.sh rollback ~/Downloads/g2-thai-flash  # verify stock, print the steps, serve the writer
./flash.sh verify ~/Downloads/g2-thai-flash    # identify each .bin by SHA-256
```

The kit directory defaults to `build/flash-kit` and is never committed: it holds
Even's stock image, which this project does not redistribute. Keep it after
flashing, because its stock image is the rollback, and `flash`/`rollback` seed
the build cache from it so recovery does not depend on Even's CDN. `flash`
refuses to start without a verified rollback image. The step-by-step guide,
checks between temples and rollback notes are in [`docs/flashing.md`](docs/flashing.md).

## Flashing companion (vendored WebFlasher)

Hardware flashes use the charging-case USB writer from AM-Guru's
`evenRealities-webflasher`, vendored as a submodule at
`third_party/evenRealities-webflasher` and carried as
[`patches/webflasher_case_usb_thai.patch`](patches/webflasher_case_usb_thai.patch)
on top of pinned upstream commit `946d619` (2026-12-05). The patch adds exact-hash
Case-USB pins for our custom images and the matching stock rollback image
(`localTempleFlashTargets.js`); direct Bluetooth flashing stays rejected.

Upstream's later commits are taken (stock 2.2.10.10 to 2.5.0.14 archived and pinned,
Case-port picker and pogo recovery safeguards), except `0a94940` "Remove custom firmware
support", which the patch reverts so local-file custom images keep working.
The archived stock 2.5.0.14 is byte-identical to the two Even CDN downloads
(SHA-256 `f6a55cd1…652e`); see the [2.5.0.14 rebase evidence](docs/rebases/2.5.0.14.md).

```sh
make webflasher
make webflasher-serve
```

The target initializes the submodule, moves an older checkout onto the pinned base
(stashing any local edits there first), applies the patch, and verifies the native A1
bundle and stock rollback hashes. `make webflasher-serve` installs the committed WebFlasher
dependencies with `npm ci` before starting Vite, so a fresh checkout does not
fail with `vite: command not found`. Run the vendored project's own tests and
production build inside the submodule before touching hardware.

After a future patch change, run `make patch`, update the local bundle/main
pins, regenerate `patches/webflasher_case_usb_thai.patch` including its new-file
diff, then run `make webflasher` and `node tools/check_webflasher_artifacts.mjs`.
Unknown custom files still fail closed; each build needs its own exact pins.

## Scope and current boundary

- Thai code points `U+0E01..U+0E3A`, `U+0E3F`, and `U+0E40..U+0E5B`.
- Eight native sizes: 16, 20, 24, 28, 32, 36, 40 and 48. Binary A1 pixels
  use lossless row/tile storage; every stored pixel decodes exactly. The fixed
  stock integration line heights and baselines remain unchanged.
- Zero-advance vowels and tones use Maitree's mark attachments, including
  narrower forms on ป/ฝ/ฟ, tail variants for ญ/ฐ/ฎ/ฏ, and the shorter ฬ finial
  under upper marks. SARA AM preserves its nikhahit below the preceding tone.
- The patch implements a finite set of font-specific GSUB/GPOS rules with
  51 contextual glyphs. HarfBuzz is used only as an independent build-time
  research oracle; no general shaping engine runs on the glasses. Tests
  compare 1,936 reference clusters on all eight grids and execute the final
  decoder and bitmap callbacks under emulation.
- Advances follow Maitree instead of the earlier font; Thai text wrapping can change.
- Thai lines wrap at cluster-safe points. Stock LVGL breaks only at spaces and
  between CJK letters, so it cut long Thai runs at any character. The patch
  never strands a leading vowel, ั or ็ at a line end, or a mark, following
  vowel, ฯ or ๆ at a line start. There is no dictionary, so a final consonant
  can still wrap (`บ้า|น`). `tests/test_thai_wrap.py` runs the firmware's own
  `lv_text_get_next_line` under emulation.
- Offline firmware construction and checksum verification are automated.
  Real-glass rendering and recovery remain hardware validation gates.

Read [`docs/research.md`](docs/research.md) for the hook evidence and
[`docs/flashing.md`](docs/flashing.md) before writing either lens.

## Check which firmware the glasses run

Stock and Thai 2.5.0.14 report the same version. The patched firmware adds a
`g2-thai/<n>` revision and an on-glasses self-test to the settings reply:

```sh
python3 tools/read_thai_info.py --ble <right temple address or name fragment>
```

See [firmware identity and self-test](docs/firmware-info.md) for the fields
and what each self-test bit checks.

## Safety

Custom firmware voids the warranty and can brick a lens. Building never
connects to the glasses. Flashing is a separate, explicit command and should be
preceded by the dry-run and rollback preparation in the flashing guide.

Code is MIT licensed. Maitree and its generated bitmap data are OFL-1.1.
