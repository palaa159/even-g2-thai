#!/usr/bin/env python3
"""Emit bounded font-path disassembly from the exact authenticated stock OTA."""
import argparse
import hashlib
from pathlib import Path

from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_MCLASS
from generate_patch import G2_FILE_DELTA, STOCK_SHA256

RANGES = (
    ('font-manager background chain call', 0x4777E4, 0x477800),
    ('font-manager foreground chain call', 0x477842, 0x47785E),
    ('stock chain builder entry', 0x476ED4, 0x476F1E),
    ('allocator', 0x481E76, 0x481EBA),
    ('letter-pair helper and NULL-safe decoder', 0x4A08F4, 0x4A0B48),
    ('XIP acquire and release guards', 0x47BFEE, 0x47C01A),
    ('bitmap dispatch', 0x50D3F6, 0x50D448),
    ('glyph release', 0x50D448, 0x50D4A4),
    ('glyph descriptor fallback dispatch', 0x50D4A4, 0x50D5D8),
    ('OTA flag read', 0x44AC9C, 0x44ACAC),
    ('MRAM settings write', 0x484C50, 0x484C78),
    ('OTA flag write', 0x484D08, 0x484E0E),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stock', type=Path, default=Path('.cache/g2_2.5.0.14.bin'))
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--section', choices=('font', 'text', 'integrity'), default='font')
    args = parser.parse_args()
    data = args.stock.read_bytes()
    if hashlib.sha256(data).hexdigest() != STOCK_SHA256:
        raise ValueError('stock firmware SHA-256 mismatch')
    disassembler = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_MCLASS)
    lines = [f'; Stock SHA-256: {STOCK_SHA256}',
             '; Thumb addresses are installed MRAM addresses, not OTA file offsets.']
    for name, start, end in RANGES:
        section = ('text' if name.startswith('letter-pair') else
                   'integrity' if name.startswith(('OTA ', 'MRAM ')) else 'font')
        if section != args.section:
            continue
        lines.append(f'\n; {name}')
        instructions = list(disassembler.disasm(data[start - G2_FILE_DELTA:
                                                     end - G2_FILE_DELTA], start))
        assert instructions and instructions[-1].address + instructions[-1].size == end
        for insn in instructions:
            lines.append((f'{insn.address:08x}  {insn.bytes.hex():10} '
                          f'{insn.mnemonic:8} {insn.op_str}').rstrip())
    args.output.write_text('\n'.join(lines) + '\n')
    print(f'STOCK_FONT_DISASSEMBLY_OK: {args.output}')


if __name__ == '__main__':
    main()
