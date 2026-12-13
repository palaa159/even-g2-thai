---
read_when:
  - Checking which build a pair of glasses runs, or whether the Thai patch works on them
---

# Firmware identity and on-glasses self-test

Stock and Thai 2.5.0.14 report the same firmware version, so the version in
the Even app cannot tell them apart. The patched firmware answers the settings
READ (service `0x09`) with two extra protobuf fields. Stock decoders and the
official app skip unknown fields. Only the right temple sends this reply.

| Field | Type | Content |
|---|---|---|
| 100 | string | `g2-thai/<revision>`, currently `g2-thai/1`. g2flash uses the same field with `Faceclaw/<n>` |
| 120 | bytes | `T` `H` version(1) · self-test bits · chains with Thai · chains present · 2 reserved bytes |

The self-test runs on the glasses each time the reply is built:

| Bit | Check |
|---|---|
| 0 `glyph` | the descriptor callback returns ก with a non-empty box from an attached Thai font |
| 1 `shaping` | in `น้ำ`, the tone before SARA AM takes its raised contextual form |
| 2 `line_break` | the Thai break rule refuses `ร|า` and `ก|เ` and allows `า|ก` |
| 3 `cjk_preserved` | stock `lv_text_is_a_word` still breaks between CJK letters |
| 4 `decoder` | the stock UTF-8 decoder slot is populated |

"Chains" are the font manager's background and foreground fallback chains,
read from their root variables (`0x2007821C`, `0x20078220`). A healthy boot
reports `2` of `2`.

## Read it

```sh
python3 -m pip install bleak
python3 tools/read_thai_info.py --ble <right temple address or name fragment>
python3 tools/read_thai_info.py --decode <captured reply payload hex>
```

`--ble` sends one read-only settings READ, using the frame format and
characteristics from open-g2-hub's protocol notes. It needs a computer bonded
to the glasses, and **has not yet been run against real glasses**. `--decode`
works on a payload captured by any other tool.

Expected output on a healthy boot (the emulator test attaches Thai to one
chain and checks `1` of `2`):

```json
{
  "firmware": "g2-thai",
  "revision": "g2-thai/1",
  "self_test": {"glyph": true, "shaping": true, "line_break": true,
                "cjk_preserved": true, "decoder": true},
  "self_test_passed": true,
  "chains_with_thai": 2,
  "chains_present": 2
}
```

## How it is hooked

The settings responder builds its reply in a 256-byte static buffer and sends
it with one BL to the BLE sender (`0x004B68D2` → `0x00482EB0`). The patch
retargets that BL. The wrapper extends the reply only for service `0x09`, only
in that exact buffer, and only when both fields fit; otherwise the stock reply
goes out unchanged. `tests/test_thai_info.py` runs the wrapper from the built
image under Unicorn and decodes the result with `tools/read_thai_info.py`.

Bump `G2THAI_REVISION` in `patches/thai_info.h` whenever anything a tool can
observe changes.
