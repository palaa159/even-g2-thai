# Flashing and rollback

This project writes firmware only through the vendored WebFlasher Case-USB
route. Do not use `g2flash.py`, direct BLE flashing, or an automatic stock
recovery panel for the Thai artifact.

`./flash.sh` automates every step below except the write itself; run
`./flash.sh` with no arguments for its commands. The manual equivalent follows.

## 1. Build and verify

```sh
cd even-g2-thai  # your checkout
PATH="$PWD/.venv/bin:$PATH" make check
make webflasher
```

Keep both images:

```text
.cache/g2_2.5.0.14.bin
build/g2_2.5.0.14_thai.bin
```

`make webflasher` verifies the exact native A1 bundle and Apollo-main hashes
in the Case-USB writer. A WebFlasher checkout on an older base (such as the
earlier `c437fdf` one) is moved to the pinned `946d619` base; its local edits are
kept in `git -C third_party/evenRealities-webflasher stash list`.

## 2. Prepare the Case-USB writer

```sh
make webflasher-serve
```

This initializes the pinned WebFlasher submodule, applies the local Thai pin,
installs its `package-lock.json` dependencies, and serves
`http://127.0.0.1:3000`.

Charge the Case and Mac, connect the Case with a USB-C data cable, and seat
both temples. Keep the Case, cable, temples, and browser tab still throughout
the operation. Do not factory-reset or unpair the glasses or R1 ring.

## 3. Flash one lens first

Confirm both temples report `2.5.0.14` before selecting this build.
In WebFlasher, choose the local `build/g2_2.5.0.14_thai.bin` file. It must
show **Validated locally** and the exact Thai Case-USB-only pin.

Open **Advanced Mode → Recovery Console → Running-temple recovery through the
Case**. Never use **Recover with update over USB**: that automatic panel selects
the official stock catalog image.

Choose one temple, confirm it is seated, acknowledge the single-slot risk, and
type `FLASH GLASSES FIRMWARE`. Keep the write button as an explicit operator
action.

After a successful audit, confirm the Even app reconnects, double-tap the
dimple repeatedly to prove the dashboard does not reboot, then test:

```text
ภาษาไทย
กรุงเทพมหานคร
น้ำ
เก่ง
```

Only after these checks pass should the other temple be flashed. The patched
firmware intentionally reports stock version `2.5.0.14`, so version liveness
does not distinguish the Thai build; dashboard and rendering checks do.

To keep both images together outside the build tree:

```sh
./flash.sh prepare ~/Downloads/g2-thai-flash
./flash.sh flash ~/Downloads/g2-thai-flash
```

## Faceclaw firmware on 2.5.0.14

The writer also pins Faceclaw's custom firmware (palaa159/g2flash, revision
45), which is built on the same stock 2.5.0.14 container and still reports
`2.5.0.14`, so the same Case recovery panel and the same stock rollback apply.
There are three Faceclaw images:

- **Faceclaw lite + Thai** (`f9296c1b…85c2`, use this one): Thai at 16, 20 and
  24 px with Faceclaw layered on top (`./build_cfw.sh --with-thai-lite` in
  g2flash). Stock screens keep Thai; text that would use a larger Thai size
  gets 24 px. Faceclaw leaves out mic control, the Bluetooth keyboard, the R1
  ring, iPhone notifications, the ambient light sensor and the compass. Its
  main payload is 3,886,152 B, the same as this Thai build.
- **Faceclaw + Thai** (`088f096d…3c38`): all eight Thai sizes and every
  Faceclaw feature (`./build_cfw.sh --with-thai`). The left temple accepted
  all of its data on 2026-12-17 and then refused it at the final check
  (FINISH status 1). Every image that has passed is at most 3,886,152 B; this
  one is 3,940,152 B. Not recommended.
- **Faceclaw only** (`54537311…9ce6`): replaces the Thai build. Faceclaw's own
  text, Thai included, is drawn on the phone either way.

Build the lite combined image from the kit's stock image and check the hash:

```sh
git clone https://github.com/palaa159/g2flash.git
python3 g2flash/patches/apply_patches.py ~/Downloads/g2-thai-flash/g2_2.5.0.14.bin \
  g2flash/patches/cfw_thai_lite_patches.json ~/Downloads/g2-thai-flash/g2_2.5.0.14_faceclaw_thai_lite.bin
shasum -a 256 ~/Downloads/g2-thai-flash/g2_2.5.0.14_faceclaw_thai_lite.bin
# f9296c1b34f040d223314dad6bd0169ae7293b8fd6b10cbed946b926e87b85c2
```

For the full combined image use `cfw_thai_patches.json` (`088f096d…3c38`); for
Faceclaw only, `cfw_patches.json` (`54537311…9ce6`).

Then `make webflasher-serve`, choose that file, and follow "Flash one lens
first" above: one temple, then check that the Even app or Faceclaw reconnects
before touching the other. Roll back with the stock image as below.

## Rollback

```sh
./flash.sh rollback ~/Downloads/g2-thai-flash
```

This verifies the kit's stock image by SHA-256, copies it into `.cache/` if a
fresh clone lacks it, prints the steps and serves the writer. Manually: use the
same Case recovery panel with `.cache/g2_2.5.0.14.bin`, one temple at a time,
then confirm the Even app reconnects and Thai text falls back to stock
rendering. The retained stock bundle is the deterministic rollback artifact.

The Case-USB writer identifies both 2.5.0.14 images by exact local pins.
Use the local-file selector for rollback.

Offline checks prove container integrity and writer pins only. They cannot
prove boot, display quality, thermal behavior, or recovery on physical glasses.
