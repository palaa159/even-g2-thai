# Gates: G2 Thai firmware 2.4.1.4 rebase

OWNS: build_thai.sh, patches/thai*, patches/webflasher_case_usb_thai.patch, tools/*, tests/*, docs/*, README.md, GATES.md, third_party/evenRealities-webflasher/src/lib/localTempleFlashTargets.js, third_party/evenRealities-webflasher/tests/firmware.test.mjs, third_party/evenRealities-webflasher/README.md

Scope: authenticate official 2.4.1.4 stock, relocate all hooks and delegates, preserve the Maitree payload, rebuild the candidate and same-version Case-USB rollback pins, regenerate the portable companion patch and archive, and complete offline verification. No device connection, branch change, commit or push.

- [x] G1: Stock mapping, anchors, install boundaries, final hooks and Thai regressions pass
  CHECK: rtk proxy env PATH=/Users/rayriffy/Git/g2-thai/.venv/bin:/Users/rayriffy/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin make check
  EXPECT: /^OK \(skipped=1\)$/m
  EVIDENCE: automatic-evidence=v1; definition-sha256=3ce6112905146cd94c89c002529927981dc8bf43116ff586f2716e039530cf78; exit=0; EXPECT=matched; output-sha256=83baad1e83dd94f174f34d5496f13c23d3e895ef7d20b9656cc2138c4be02c28; output-bytes=22013; shell=/bin/sh; cwd=/Users/rayriffy/Git/g2-thai; path=a97ba71f236f/22 entries
- [x] G2: Real companion parser and writer accept the exact candidate/rollback and reject tampering
  CHECK: rtk proxy /Users/rayriffy/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node tools/check_webflasher_artifacts.mjs
  EXPECT: WEBFLASHER_ARTIFACTS_OK
  EVIDENCE: automatic-evidence=v1; definition-sha256=23c940328866e8961b6beb911d5d025f956204c95828660b43dba90ed0a060c3; exit=0; EXPECT=matched; output-sha256=e0bc46daa99fe534c8ea1f2f74cf0811b2b278a8c6f21c3c3ecb73136d0d97ed; output-bytes=178; shell=/bin/sh; cwd=/Users/rayriffy/Git/g2-thai; path=a97ba71f236f/22 entries
- [x] G3: Archive inputs match the new firmware, rebase evidence and embedded font
  CHECK: rtk proxy .venv/bin/python3 tools/prepare_ci_artifact.py
  EXPECT: firmware=build/g2_2.4.1.4_thai.bin
  EVIDENCE: automatic-evidence=v1; definition-sha256=aa2f6467bce77b5473c00aa80235fd04dafbb33a237e6f2250cd9c8944dba77a; exit=0; EXPECT=matched; output-sha256=7898e66f5e47c1c682efc64c020bcfe4d39fb71c4d619ebf07e15cbd9c96220b; output-bytes=124; shell=/bin/sh; cwd=/Users/rayriffy/Git/g2-thai; path=a97ba71f236f/22 entries
- [x] G4: Independent container validation, portable companion patch, companion tests/build and local documentation links pass
  EVIDENCE: Unmodified pinned G2Flash validates stock/candidate, six components each. Exact regeneration reproduces patches/thai_patches.json; previous-version stock is rejected. Final Capstone disassembly verifies both BL targets plus text/glyph B.W targets. Portable patch applies to clean c437fdf and reproduces all 12 companion files; pre-existing edits were first checked against the old portable patch. Companion 345 JavaScript tests, 25 Python tests and Vite production build pass using the installed Node runtime and existing dependencies (npm is absent). All 69 local documentation links and both parent/submodule diff whitespace checks pass. Seven-file archive build/g2-thai-2.4.1.4.zip verifies each source byte and SHA256SUMS entry.
- [x] G5: Versioned binary evidence and frozen-change review establish no unresolved correctness findings
  EVIDENCE: New versioned JSON, investigation report and three SHA-pinned Thumb listings verified against exact stock bytes. Structured autoreview --mode local --engine codex --no-web-search with versioned binary evidence returned zero findings, patch is correct, confidence 0.97; build/rebase-2.4.1.4-autoreview.json retains the result. Reviewer independently checked hashes, checksums, unique anchors, hook flow, component preservation, unchanged font data and all 12 companion files. All review findings accepted/rejected: none. Hardware remains untested.

Discovery: indexed symbol query `rebase` located tests/test_rebase.py and docs/firmware-rebase.md; TraceDecay located generator and integration tests. Initial unrelated changes: .DS_Store, third_party/ZF#2ndPixelus.ttf, existing companion patch. Preserve all existing companion changes; update only current-version pins and related fixtures/documentation.
Hardware boundary: physical transfer, boot, rendering, power behavior and rollback remain untested.
