#!/usr/bin/env bash
# Reproduce the Thai font flash and its rollback on both G2 temples.
#
# The write itself happens in the vendored WebFlasher (Case USB, in a browser),
# so this script prepares and verifies the images, serves the writer and prints
# the operator steps. See docs/flashing.md for the full procedure.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
SPEC="$ROOT/patches/thai_patches.json"

spec_field() {
  python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))[sys.argv[2]])' "$SPEC" "$1"
}

STOCK_FILE="$(spec_field base)"
STOCK_SHA256="$(spec_field base_sha256)"
THAI_FILE="${STOCK_FILE%.bin}_thai.bin"
THAI_SHA256="$(spec_field output_sha256)"
VERSION="${STOCK_FILE#g2_}"
VERSION="${VERSION%.bin}"
DEFAULT_KIT="$ROOT/build/flash-kit"

usage() {
  cat >&2 <<EOF
usage: $0 <command> [KIT_DIR]

  prepare [KIT_DIR]   build, check the WebFlasher pins, and copy the Thai image
                      and its stock rollback image into KIT_DIR with SHA256SUMS
  verify [KIT_DIR]    identify every .bin in KIT_DIR by SHA-256
  flash [KIT_DIR]     verify, print the flash steps, and serve the writer
  rollback [KIT_DIR]  verify the stock image, print the rollback steps, and
                      serve the writer

KIT_DIR defaults to build/flash-kit. Keep the kit: it holds the only rollback
image you can flash without Even's CDN.
EOF
  exit 2
}

sha256_file() {
  if command -v shasum >/dev/null 2>&1; then
    shasum -a 256 "$1" | awk '{print $1}'
  else
    sha256sum "$1" | awk '{print $1}'
  fi
}

# Prints the path of the .bin in $1 whose SHA-256 is $2, or nothing.
find_by_sha() {
  local dir="$1" expected="$2" file
  for file in "$dir"/*.bin; do
    [[ -f "$file" ]] || continue
    if [[ "$(sha256_file "$file")" == "$expected" ]]; then
      echo "$file"
      return
    fi
  done
}

verify_kit() {
  local dir="$1" file sha found_stock=0 found_thai=0
  [[ -d "$dir" ]] || { echo "no kit at $dir; run $0 prepare" >&2; return 1; }
  for file in "$dir"/*.bin; do
    [[ -f "$file" ]] || continue
    sha="$(sha256_file "$file")"
    case "$sha" in
      "$STOCK_SHA256") echo "stock $VERSION rollback  $file"; found_stock=1 ;;
      "$THAI_SHA256") echo "Thai $VERSION build       $file"; found_thai=1 ;;
      *) echo "unknown image ($sha)  $file" ;;
    esac
  done
  [[ "$found_stock" -eq 1 ]] || echo "missing stock $VERSION rollback image ($STOCK_SHA256)" >&2
  [[ "$found_thai" -eq 1 ]] || echo "missing Thai $VERSION image ($THAI_SHA256)" >&2
  FOUND_STOCK="$found_stock"
  FOUND_THAI="$found_thai"
}

prepare() {
  local dir="$1"
  make -C "$ROOT" build webflasher
  mkdir -p "$dir"
  cp -p "$ROOT/.cache/$STOCK_FILE" "$ROOT/build/$THAI_FILE" "$dir/"
  (cd "$dir" && for f in "$STOCK_FILE" "$THAI_FILE"; do echo "$(sha256_file "$f")  $f"; done) \
    > "$dir/SHA256SUMS"
  verify_kit "$dir"
  echo "flash kit ready in $dir"
}

# Seed the build cache from the kit so the writer's pin check (make webflasher)
# does not need Even's CDN again.
seed_stock_cache() {
  local stock="$1"
  [[ -f "$ROOT/.cache/$STOCK_FILE" ]] && return
  mkdir -p "$ROOT/.cache"
  cp -p "$stock" "$ROOT/.cache/$STOCK_FILE"
}

print_flash_steps() {
  local thai="$1"
  cat <<EOF

Flash the Thai build, one temple at a time:
  1. Charge the Case and computer. Connect the Case by USB-C data cable and
     seat both temples. Both must report $VERSION.
  2. Open http://127.0.0.1:3000 and choose the local file
       $thai
     It must show "Validated locally" and the Thai Case-USB-only pin.
  3. Advanced Mode → Recovery Console → Running-temple recovery through the
     Case. Never use "Recover with update over USB" (it picks the stock catalog).
  4. Pick ONE temple, acknowledge the single-slot risk, type
     FLASH GLASSES FIRMWARE and start the write. Keep everything still.
  5. Check that temple: the Even app reconnects, repeated dimple double-taps do
     not reboot the dashboard, and ภาษาไทย / กรุงเทพมหานคร / น้ำ / เก่ง render.
  6. Only then repeat 4 and 5 for the other temple.
The Thai build still reports $VERSION; only the rendering checks tell it apart.
Rollback: $0 rollback $(dirname "$thai")

EOF
}

print_rollback_steps() {
  local stock="$1"
  cat <<EOF

Roll back to stock $VERSION, one temple at a time:
  1. Connect the Case by USB-C data cable with both temples seated.
  2. Open http://127.0.0.1:3000 and choose the local file
       $stock
  3. Advanced Mode → Recovery Console → Running-temple recovery through the
     Case. Pick ONE temple, type FLASH GLASSES FIRMWARE and write.
  4. Confirm the Even app reconnects and Thai text falls back to stock
     rendering, then repeat for the other temple.

EOF
}

command="${1:-}"
dir="${2:-$DEFAULT_KIT}"
[[ $# -le 2 ]] || usage
FOUND_STOCK=0
FOUND_THAI=0

case "$command" in
  prepare)
    prepare "$dir"
    ;;
  verify)
    verify_kit "$dir"
    [[ "$FOUND_STOCK" -eq 1 && "$FOUND_THAI" -eq 1 ]]
    ;;
  flash)
    verify_kit "$dir"
    [[ "$FOUND_STOCK" -eq 1 ]] || { echo "refusing to flash without a verified rollback image" >&2; exit 1; }
    [[ "$FOUND_THAI" -eq 1 ]] || exit 1
    seed_stock_cache "$(find_by_sha "$dir" "$STOCK_SHA256")"
    print_flash_steps "$(find_by_sha "$dir" "$THAI_SHA256")"
    make -C "$ROOT" webflasher-serve
    ;;
  rollback)
    verify_kit "$dir" || true
    [[ "$FOUND_STOCK" -eq 1 ]] || exit 1
    seed_stock_cache "$(find_by_sha "$dir" "$STOCK_SHA256")"
    print_rollback_steps "$(find_by_sha "$dir" "$STOCK_SHA256")"
    make -C "$ROOT" webflasher-serve
    ;;
  *)
    usage
    ;;
esac
