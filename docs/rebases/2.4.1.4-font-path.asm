; Stock SHA-256: 1706cf2fecf787a101a97e0abeb7646b55a5964cbcf1cb1c2015564d48bbe306
; Thumb addresses are installed MRAM addresses, not OTA file offsets.

; font-manager background chain call
00476d3c  0421       movs     r1, #4
00476d3e  7648       ldr      r0, [pc, #0x1d8]
00476d40  fff774fb   bl       #0x47642c
00476d44  2060       str      r0, [r4]
00476d46  2068       ldr      r0, [r4]
00476d48  0028       cmp      r0, #0
00476d4a  05d0       beq      #0x476d58
00476d4c  2068       ldr      r0, [r4]
00476d4e  fff7a8fd   bl       #0x4768a2
00476d52  7249       ldr      r1, [pc, #0x1c8]
00476d54  0860       str      r0, [r1]
00476d56  1fe0       b        #0x476d98

; font-manager foreground chain call
00476d9a  0421       movs     r1, #4
00476d9c  6448       ldr      r0, [pc, #0x190]
00476d9e  fff745fb   bl       #0x47642c
00476da2  2060       str      r0, [r4]
00476da4  2068       ldr      r0, [r4]
00476da6  0028       cmp      r0, #0
00476da8  05d0       beq      #0x476db6
00476daa  2068       ldr      r0, [r4]
00476dac  fff779fd   bl       #0x4768a2
00476db0  6049       ldr      r1, [pc, #0x180]
00476db2  0860       str      r0, [r1]
00476db4  1fe0       b        #0x476df6

; stock chain builder entry
0047642c  2de9fe4f   push.w   {r1, r2, r3, r4, r5, r6, r7, r8, sb, sl, fp, lr}
00476430  0600       movs     r6, r0
00476432  0f00       movs     r7, r1
00476434  c7f7f9f8   bl       #0x43d62a
00476438  8007       lsls     r0, r0, #0x1e
0047643a  0dd5       bpl      #0x476458
0047643c  dff8e008   ldr.w    r0, [pc, #0x8e0]
00476440  0190       str      r0, [sp, #4]
00476442  4120       movs     r0, #0x41
00476444  0090       str      r0, [sp]
00476446  dff8dc38   ldr.w    r3, [pc, #0x8dc]
0047644a  dff8082a   ldr.w    r2, [pc, #0xa08]
0047644e  dff8081a   ldr.w    r1, [pc, #0xa08]
00476452  0320       movs     r0, #3
00476454  c7f790fb   bl       #0x43db78
00476458  c7f7e7f8   bl       #0x43d62a
0047645c  c007       lsls     r0, r0, #0x1f
0047645e  03d4       bmi      #0x476468
00476460  c7f7e3f8   bl       #0x43d62a
00476464  4007       lsls     r0, r0, #0x1d
00476466  06d5       bpl      #0x476476
00476468  dff8bc18   ldr.w    r1, [pc, #0x8bc]
0047646c  0a00       movs     r2, r1
0047646e  5ff04060   movs.w   r0, #0xc000000
00476472  c6f724fd   bl       #0x43cebe

; allocator
004813ba  70b5       push     {r4, r5, r6, lr}
004813bc  0400       movs     r4, r0
004813be  0025       movs     r5, #0
004813c0  824e       ldr      r6, [pc, #0x208]
004813c2  4ff47a71   mov.w    r1, #0x3e8
004813c6  3068       ldr      r0, [r6]
004813c8  c1f79efd   bl       #0x442f08
004813cc  0028       cmp      r0, #0
004813ce  09d1       bne      #0x4813e4
004813d0  2100       movs     r1, r4
004813d2  7f48       ldr      r0, [pc, #0x1fc]
004813d4  0068       ldr      r0, [r0]
004813d6  75f03afd   bl       #0x4f6e4e
004813da  0500       movs     r5, r0
004813dc  3068       ldr      r0, [r6]
004813de  c1f7c6fd   bl       #0x442f6e
004813e2  0ae0       b        #0x4813fa
004813e4  7b48       ldr      r0, [pc, #0x1ec]
004813e6  fdf75cfc   bl       #0x47eca2
004813ea  40f23a42   movw     r2, #0x43a
004813ee  6a49       ldr      r1, [pc, #0x1a8]
004813f0  63a0       adr      r0, #0x18c
004813f2  75f075fe   bl       #0x4f70e0
004813f6  aff30080   nop.w
004813fa  2800       movs     r0, r5
004813fc  70bd       pop      {r4, r5, r6, pc}

; XIP acquire and release guards
0047b532  80b5       push     {r7, lr}
0047b534  fff7a0ff   bl       #0x47b478
0047b538  dff8980c   ldr.w    r0, [pc, #0xc98]
0047b53c  0078       ldrb     r0, [r0]
0047b53e  0128       cmp      r0, #1
0047b540  01d0       beq      #0x47b546
0047b542  fff75cff   bl       #0x47b3fe
0047b546  01bd       pop      {r0, pc}
0047b548  80b5       push     {r7, lr}
0047b54a  dff8880c   ldr.w    r0, [pc, #0xc88]
0047b54e  0078       ldrb     r0, [r0]
0047b550  0128       cmp      r0, #1
0047b552  01d0       beq      #0x47b558
0047b554  fff743ff   bl       #0x47b3de
0047b558  fff7bdff   bl       #0x47b4d6
0047b55c  01bd       pop      {r0, pc}

; bitmap dispatch
0050a4fa  feb5       push     {r1, r2, r3, r4, r5, r6, r7, lr}
0050a4fc  0500       movs     r5, r0
0050a4fe  0e00       movs     r6, r1
0050a500  2c68       ldr      r4, [r5]
0050a502  002c       cmp      r4, #0
0050a504  10d1       bne      #0x50a528
0050a506  8e48       ldr      r0, [pc, #0x238]
0050a508  0290       str      r0, [sp, #8]
0050a50a  8e48       ldr      r0, [pc, #0x238]
0050a50c  0190       str      r0, [sp, #4]
0050a50e  8e48       ldr      r0, [pc, #0x238]
0050a510  0090       str      r0, [sp]
0050a512  8e4b       ldr      r3, [pc, #0x238]
0050a514  3622       movs     r2, #0x36
0050a516  8e49       ldr      r1, [pc, #0x238]
0050a518  0320       movs     r0, #3
0050a51a  46f75df8   bl       #0x4505d8
0050a51e  0020       movs     r0, #0
0050a520  5ff0ff31   movs.w   r1, #-1
0050a524  0860       str      r0, [r1]
0050a526  fae7       b        #0x50a51e
0050a528  8a4f       ldr      r7, [pc, #0x228]
0050a52a  a069       ldr      r0, [r4, #0x18]
0050a52c  b842       cmp      r0, r7
0050a52e  01d3       blo      #0x50a534
0050a530  70f7ffff   bl       #0x47b532
0050a534  3100       movs     r1, r6
0050a536  2800       movs     r0, r5
0050a538  6268       ldr      r2, [r4, #4]
0050a53a  9047       blx      r2
0050a53c  0500       movs     r5, r0
0050a53e  a069       ldr      r0, [r4, #0x18]
0050a540  b842       cmp      r0, r7
0050a542  01d3       blo      #0x50a548
0050a544  71f700f8   bl       #0x47b548
0050a548  2800       movs     r0, r5
0050a54a  febd       pop      {r1, r2, r3, r4, r5, r6, r7, pc}

; glyph release
0050a54c  7fb5       push     {r0, r1, r2, r3, r4, r5, r6, lr}
0050a54e  0500       movs     r5, r0
0050a550  002d       cmp      r5, #0
0050a552  10d1       bne      #0x50a576
0050a554  7a48       ldr      r0, [pc, #0x1e8]
0050a556  0290       str      r0, [sp, #8]
0050a558  7f48       ldr      r0, [pc, #0x1fc]
0050a55a  0190       str      r0, [sp, #4]
0050a55c  7a48       ldr      r0, [pc, #0x1e8]
0050a55e  0090       str      r0, [sp]
0050a560  7e4b       ldr      r3, [pc, #0x1f8]
0050a562  4322       movs     r2, #0x43
0050a564  7a49       ldr      r1, [pc, #0x1e8]
0050a566  0320       movs     r0, #3
0050a568  46f736f8   bl       #0x4505d8
0050a56c  0020       movs     r0, #0
0050a56e  5ff0ff31   movs.w   r1, #-1
0050a572  0860       str      r0, [r1]
0050a574  fae7       b        #0x50a56c
0050a576  e869       ldr      r0, [r5, #0x1c]
0050a578  0028       cmp      r0, #0
0050a57a  14d0       beq      #0x50a5a6
0050a57c  2c68       ldr      r4, [r5]
0050a57e  002c       cmp      r4, #0
0050a580  11d0       beq      #0x50a5a6
0050a582  a068       ldr      r0, [r4, #8]
0050a584  0028       cmp      r0, #0
0050a586  0ed0       beq      #0x50a5a6
0050a588  724e       ldr      r6, [pc, #0x1c8]
0050a58a  a069       ldr      r0, [r4, #0x18]
0050a58c  b042       cmp      r0, r6
0050a58e  01d3       blo      #0x50a594
0050a590  70f7cfff   bl       #0x47b532
0050a594  2900       movs     r1, r5
0050a596  2000       movs     r0, r4
0050a598  a268       ldr      r2, [r4, #8]
0050a59a  9047       blx      r2
0050a59c  a069       ldr      r0, [r4, #0x18]
0050a59e  b042       cmp      r0, r6
0050a5a0  01d3       blo      #0x50a5a6
0050a5a2  70f7d1ff   bl       #0x47b548
0050a5a6  7fbd       pop      {r0, r1, r2, r3, r4, r5, r6, pc}

; glyph descriptor fallback dispatch
0050a5a8  2de9fe4f   push.w   {r1, r2, r3, r4, r5, r6, r7, r8, sb, sl, fp, lr}
0050a5ac  0700       movs     r7, r0
0050a5ae  9146       mov      sb, r2
0050a5b0  9846       mov      r8, r3
0050a5b2  002f       cmp      r7, #0
0050a5b4  10d1       bne      #0x50a5d8
0050a5b6  6248       ldr      r0, [pc, #0x188]
0050a5b8  0290       str      r0, [sp, #8]
0050a5ba  6248       ldr      r0, [pc, #0x188]
0050a5bc  0190       str      r0, [sp, #4]
0050a5be  6248       ldr      r0, [pc, #0x188]
0050a5c0  0090       str      r0, [sp]
0050a5c2  674b       ldr      r3, [pc, #0x19c]
0050a5c4  5a22       movs     r2, #0x5a
0050a5c6  6249       ldr      r1, [pc, #0x188]
0050a5c8  0320       movs     r0, #3
0050a5ca  46f705f8   bl       #0x4505d8
0050a5ce  0020       movs     r0, #0
0050a5d0  5ff0ff31   movs.w   r1, #-1
0050a5d4  0860       str      r0, [r1]
0050a5d6  fae7       b        #0x50a5ce
0050a5d8  0e00       movs     r6, r1
0050a5da  002e       cmp      r6, #0
0050a5dc  10d1       bne      #0x50a600
0050a5de  5848       ldr      r0, [pc, #0x160]
0050a5e0  0290       str      r0, [sp, #8]
0050a5e2  6048       ldr      r0, [pc, #0x180]
0050a5e4  0190       str      r0, [sp, #4]
0050a5e6  5848       ldr      r0, [pc, #0x160]
0050a5e8  0090       str      r0, [sp]
0050a5ea  5d4b       ldr      r3, [pc, #0x174]
0050a5ec  5b22       movs     r2, #0x5b
0050a5ee  5849       ldr      r1, [pc, #0x160]
0050a5f0  0320       movs     r0, #3
0050a5f2  45f7f1ff   bl       #0x4505d8
0050a5f6  0020       movs     r0, #0
0050a5f8  5ff0ff31   movs.w   r1, #-1
0050a5fc  0860       str      r0, [r1]
0050a5fe  fae7       b        #0x50a5f6
0050a600  0024       movs     r4, #0
0050a602  3d00       movs     r5, r7
0050a604  2021       movs     r1, #0x20
0050a606  3000       movs     r0, r6
0050a608  fff736ff   bl       #0x50a478
0050a60c  25e0       b        #0x50a65a
0050a60e  dff844a1   ldr.w    sl, [pc, #0x144]
0050a612  a869       ldr      r0, [r5, #0x18]
0050a614  5045       cmp      r0, sl
0050a616  01d3       blo      #0x50a61c
0050a618  70f78bff   bl       #0x47b532
0050a61c  287d       ldrb     r0, [r5, #0x14]
0050a61e  c0f38000   ubfx     r0, r0, #2, #1
0050a622  c0b2       uxtb     r0, r0
0050a624  0028       cmp      r0, #0
0050a626  20d0       beq      #0x50a66a
0050a628  0023       movs     r3, #0
0050a62a  4a46       mov      r2, sb
0050a62c  3100       movs     r1, r6
0050a62e  2800       movs     r0, r5
0050a630  d5f800c0   ldr.w    ip, [r5]
0050a634  e047       blx      ip
0050a636  8346       mov      fp, r0
0050a638  a869       ldr      r0, [r5, #0x18]
0050a63a  5045       cmp      r0, sl
0050a63c  01d3       blo      #0x50a642
0050a63e  70f783ff   bl       #0x47b548
0050a642  5ffa8bfb   uxtb.w   fp, fp
0050a646  bbf1000f   cmp.w    fp, #0
0050a64a  05d0       beq      #0x50a658
0050a64c  f07b       ldrb     r0, [r6, #0xf]
0050a64e  c007       lsls     r0, r0, #0x1f
0050a650  0dd5       bpl      #0x50a66e
0050a652  002c       cmp      r4, #0
0050a654  00d1       bne      #0x50a658
0050a656  2c00       movs     r4, r5
0050a658  ed69       ldr      r5, [r5, #0x1c]
0050a65a  002d       cmp      r5, #0
0050a65c  0ad0       beq      #0x50a674
0050a65e  2868       ldr      r0, [r5]
0050a660  40f20111   movw     r1, #0x101
0050a664  8842       cmp      r0, r1
0050a666  d2d2       bhs      #0x50a60e
0050a668  fee7       b        #0x50a668
0050a66a  4346       mov      r3, r8
0050a66c  dde7       b        #0x50a62a
0050a66e  3560       str      r5, [r6]
0050a670  0120       movs     r0, #1
0050a672  31e0       b        #0x50a6d8
0050a674  002c       cmp      r4, #0
0050a676  1bd0       beq      #0x50a6b0
0050a678  364d       ldr      r5, [pc, #0xd8]
0050a67a  a069       ldr      r0, [r4, #0x18]
0050a67c  a842       cmp      r0, r5
0050a67e  01d3       blo      #0x50a684
0050a680  70f757ff   bl       #0x47b532
0050a684  207d       ldrb     r0, [r4, #0x14]
0050a686  c0f38000   ubfx     r0, r0, #2, #1
0050a68a  c0b2       uxtb     r0, r0
0050a68c  0028       cmp      r0, #0
0050a68e  01d0       beq      #0x50a694
0050a690  0023       movs     r3, #0
0050a692  00e0       b        #0x50a696
0050a694  4346       mov      r3, r8
0050a696  4a46       mov      r2, sb
0050a698  3100       movs     r1, r6
0050a69a  2000       movs     r0, r4
0050a69c  2768       ldr      r7, [r4]
0050a69e  b847       blx      r7
0050a6a0  a069       ldr      r0, [r4, #0x18]
0050a6a2  a842       cmp      r0, r5
0050a6a4  01d3       blo      #0x50a6aa
0050a6a6  70f74fff   bl       #0x47b548
0050a6aa  3460       str      r4, [r6]
0050a6ac  0120       movs     r0, #1
0050a6ae  13e0       b        #0x50a6d8
0050a6b0  0220       movs     r0, #2
0050a6b2  f080       strh     r0, [r6, #6]
0050a6b4  f088       ldrh     r0, [r6, #6]
0050a6b6  4000       lsls     r0, r0, #1
0050a6b8  b080       strh     r0, [r6, #4]
0050a6ba  0020       movs     r0, #0
0050a6bc  3060       str      r0, [r6]
0050a6be  f868       ldr      r0, [r7, #0xc]
0050a6c0  3081       strh     r0, [r6, #8]
0050a6c2  0020       movs     r0, #0
0050a6c4  7081       strh     r0, [r6, #0xa]
0050a6c6  0020       movs     r0, #0
0050a6c8  b081       strh     r0, [r6, #0xc]
0050a6ca  0120       movs     r0, #1
0050a6cc  b073       strb     r0, [r6, #0xe]
0050a6ce  f07b       ldrb     r0, [r6, #0xf]
0050a6d0  50f00100   orrs     r0, r0, #1
0050a6d4  f073       strb     r0, [r6, #0xf]
0050a6d6  0020       movs     r0, #0
0050a6d8  bde8fe8f   pop.w    {r1, r2, r3, r4, r5, r6, r7, r8, sb, sl, fp, pc}
