; Stock SHA-256: f6a55cd1826634830cf054897c9e8dbfa56705054db7e71bafaef1af608b652e
; Thumb addresses are installed MRAM addresses, not OTA file offsets.

; font-manager background chain call
004777e4  0421       movs     r1, #4
004777e6  7648       ldr      r0, [pc, #0x1d8]
004777e8  fff774fb   bl       #0x476ed4
004777ec  2060       str      r0, [r4]
004777ee  2068       ldr      r0, [r4]
004777f0  0028       cmp      r0, #0
004777f2  05d0       beq      #0x477800
004777f4  2068       ldr      r0, [r4]
004777f6  fff7a8fd   bl       #0x47734a
004777fa  7249       ldr      r1, [pc, #0x1c8]
004777fc  0860       str      r0, [r1]
004777fe  1fe0       b        #0x477840

; font-manager foreground chain call
00477842  0421       movs     r1, #4
00477844  6448       ldr      r0, [pc, #0x190]
00477846  fff745fb   bl       #0x476ed4
0047784a  2060       str      r0, [r4]
0047784c  2068       ldr      r0, [r4]
0047784e  0028       cmp      r0, #0
00477850  05d0       beq      #0x47785e
00477852  2068       ldr      r0, [r4]
00477854  fff779fd   bl       #0x47734a
00477858  6049       ldr      r1, [pc, #0x180]
0047785a  0860       str      r0, [r1]
0047785c  1fe0       b        #0x47789e

; stock chain builder entry
00476ed4  2de9fe4f   push.w   {r1, r2, r3, r4, r5, r6, r7, r8, sb, sl, fp, lr}
00476ed8  0600       movs     r6, r0
00476eda  0f00       movs     r7, r1
00476edc  c6f7a5fb   bl       #0x43d62a
00476ee0  8007       lsls     r0, r0, #0x1e
00476ee2  0dd5       bpl      #0x476f00
00476ee4  dff8e008   ldr.w    r0, [pc, #0x8e0]
00476ee8  0190       str      r0, [sp, #4]
00476eea  4120       movs     r0, #0x41
00476eec  0090       str      r0, [sp]
00476eee  dff8dc38   ldr.w    r3, [pc, #0x8dc]
00476ef2  dff8082a   ldr.w    r2, [pc, #0xa08]
00476ef6  dff8081a   ldr.w    r1, [pc, #0xa08]
00476efa  0320       movs     r0, #3
00476efc  c6f73cfe   bl       #0x43db78
00476f00  c6f793fb   bl       #0x43d62a
00476f04  c007       lsls     r0, r0, #0x1f
00476f06  03d4       bmi      #0x476f10
00476f08  c6f78ffb   bl       #0x43d62a
00476f0c  4007       lsls     r0, r0, #0x1d
00476f0e  06d5       bpl      #0x476f1e
00476f10  dff8bc18   ldr.w    r1, [pc, #0x8bc]
00476f14  0a00       movs     r2, r1
00476f16  5ff04060   movs.w   r0, #0xc000000
00476f1a  c5f7d0ff   bl       #0x43cebe

; allocator
00481e76  70b5       push     {r4, r5, r6, lr}
00481e78  0400       movs     r4, r0
00481e7a  0025       movs     r5, #0
00481e7c  824e       ldr      r6, [pc, #0x208]
00481e7e  4ff47a71   mov.w    r1, #0x3e8
00481e82  3068       ldr      r0, [r6]
00481e84  c1f740f8   bl       #0x442f08
00481e88  0028       cmp      r0, #0
00481e8a  09d1       bne      #0x481ea0
00481e8c  2100       movs     r1, r4
00481e8e  7f48       ldr      r0, [pc, #0x1fc]
00481e90  0068       ldr      r0, [r0]
00481e92  76f0caff   bl       #0x4f8e2a
00481e96  0500       movs     r5, r0
00481e98  3068       ldr      r0, [r6]
00481e9a  c1f768f8   bl       #0x442f6e
00481e9e  0ae0       b        #0x481eb6
00481ea0  7b48       ldr      r0, [pc, #0x1ec]
00481ea2  fdf75cfc   bl       #0x47f75e
00481ea6  40f23a42   movw     r2, #0x43a
00481eaa  6a49       ldr      r1, [pc, #0x1a8]
00481eac  63a0       adr      r0, #0x18c
00481eae  77f005f9   bl       #0x4f90bc
00481eb2  aff30080   nop.w
00481eb6  2800       movs     r0, r5
00481eb8  70bd       pop      {r4, r5, r6, pc}

; XIP acquire and release guards
0047bfee  80b5       push     {r7, lr}
0047bff0  fff7a0ff   bl       #0x47bf34
0047bff4  dff8980c   ldr.w    r0, [pc, #0xc98]
0047bff8  0078       ldrb     r0, [r0]
0047bffa  0128       cmp      r0, #1
0047bffc  01d0       beq      #0x47c002
0047bffe  fff75cff   bl       #0x47beba
0047c002  01bd       pop      {r0, pc}
0047c004  80b5       push     {r7, lr}
0047c006  dff8880c   ldr.w    r0, [pc, #0xc88]
0047c00a  0078       ldrb     r0, [r0]
0047c00c  0128       cmp      r0, #1
0047c00e  01d0       beq      #0x47c014
0047c010  fff743ff   bl       #0x47be9a
0047c014  fff7bdff   bl       #0x47bf92
0047c018  01bd       pop      {r0, pc}

; bitmap dispatch
0050d3f6  feb5       push     {r1, r2, r3, r4, r5, r6, r7, lr}
0050d3f8  0500       movs     r5, r0
0050d3fa  0e00       movs     r6, r1
0050d3fc  2c68       ldr      r4, [r5]
0050d3fe  002c       cmp      r4, #0
0050d400  10d1       bne      #0x50d424
0050d402  8e48       ldr      r0, [pc, #0x238]
0050d404  0290       str      r0, [sp, #8]
0050d406  8e48       ldr      r0, [pc, #0x238]
0050d408  0190       str      r0, [sp, #4]
0050d40a  8e48       ldr      r0, [pc, #0x238]
0050d40c  0090       str      r0, [sp]
0050d40e  8e4b       ldr      r3, [pc, #0x238]
0050d410  3622       movs     r2, #0x36
0050d412  8e49       ldr      r1, [pc, #0x238]
0050d414  0320       movs     r0, #3
0050d416  43f703f9   bl       #0x450620
0050d41a  0020       movs     r0, #0
0050d41c  5ff0ff31   movs.w   r1, #-1
0050d420  0860       str      r0, [r1]
0050d422  fae7       b        #0x50d41a
0050d424  8a4f       ldr      r7, [pc, #0x228]
0050d426  a069       ldr      r0, [r4, #0x18]
0050d428  b842       cmp      r0, r7
0050d42a  01d3       blo      #0x50d430
0050d42c  6ef7dffd   bl       #0x47bfee
0050d430  3100       movs     r1, r6
0050d432  2800       movs     r0, r5
0050d434  6268       ldr      r2, [r4, #4]
0050d436  9047       blx      r2
0050d438  0500       movs     r5, r0
0050d43a  a069       ldr      r0, [r4, #0x18]
0050d43c  b842       cmp      r0, r7
0050d43e  01d3       blo      #0x50d444
0050d440  6ef7e0fd   bl       #0x47c004
0050d444  2800       movs     r0, r5
0050d446  febd       pop      {r1, r2, r3, r4, r5, r6, r7, pc}

; glyph release
0050d448  7fb5       push     {r0, r1, r2, r3, r4, r5, r6, lr}
0050d44a  0500       movs     r5, r0
0050d44c  002d       cmp      r5, #0
0050d44e  10d1       bne      #0x50d472
0050d450  7a48       ldr      r0, [pc, #0x1e8]
0050d452  0290       str      r0, [sp, #8]
0050d454  7f48       ldr      r0, [pc, #0x1fc]
0050d456  0190       str      r0, [sp, #4]
0050d458  7a48       ldr      r0, [pc, #0x1e8]
0050d45a  0090       str      r0, [sp]
0050d45c  7e4b       ldr      r3, [pc, #0x1f8]
0050d45e  4322       movs     r2, #0x43
0050d460  7a49       ldr      r1, [pc, #0x1e8]
0050d462  0320       movs     r0, #3
0050d464  43f7dcf8   bl       #0x450620
0050d468  0020       movs     r0, #0
0050d46a  5ff0ff31   movs.w   r1, #-1
0050d46e  0860       str      r0, [r1]
0050d470  fae7       b        #0x50d468
0050d472  e869       ldr      r0, [r5, #0x1c]
0050d474  0028       cmp      r0, #0
0050d476  14d0       beq      #0x50d4a2
0050d478  2c68       ldr      r4, [r5]
0050d47a  002c       cmp      r4, #0
0050d47c  11d0       beq      #0x50d4a2
0050d47e  a068       ldr      r0, [r4, #8]
0050d480  0028       cmp      r0, #0
0050d482  0ed0       beq      #0x50d4a2
0050d484  724e       ldr      r6, [pc, #0x1c8]
0050d486  a069       ldr      r0, [r4, #0x18]
0050d488  b042       cmp      r0, r6
0050d48a  01d3       blo      #0x50d490
0050d48c  6ef7affd   bl       #0x47bfee
0050d490  2900       movs     r1, r5
0050d492  2000       movs     r0, r4
0050d494  a268       ldr      r2, [r4, #8]
0050d496  9047       blx      r2
0050d498  a069       ldr      r0, [r4, #0x18]
0050d49a  b042       cmp      r0, r6
0050d49c  01d3       blo      #0x50d4a2
0050d49e  6ef7b1fd   bl       #0x47c004
0050d4a2  7fbd       pop      {r0, r1, r2, r3, r4, r5, r6, pc}

; glyph descriptor fallback dispatch
0050d4a4  2de9fe4f   push.w   {r1, r2, r3, r4, r5, r6, r7, r8, sb, sl, fp, lr}
0050d4a8  0700       movs     r7, r0
0050d4aa  9146       mov      sb, r2
0050d4ac  9846       mov      r8, r3
0050d4ae  002f       cmp      r7, #0
0050d4b0  10d1       bne      #0x50d4d4
0050d4b2  6248       ldr      r0, [pc, #0x188]
0050d4b4  0290       str      r0, [sp, #8]
0050d4b6  6248       ldr      r0, [pc, #0x188]
0050d4b8  0190       str      r0, [sp, #4]
0050d4ba  6248       ldr      r0, [pc, #0x188]
0050d4bc  0090       str      r0, [sp]
0050d4be  674b       ldr      r3, [pc, #0x19c]
0050d4c0  5a22       movs     r2, #0x5a
0050d4c2  6249       ldr      r1, [pc, #0x188]
0050d4c4  0320       movs     r0, #3
0050d4c6  43f7abf8   bl       #0x450620
0050d4ca  0020       movs     r0, #0
0050d4cc  5ff0ff31   movs.w   r1, #-1
0050d4d0  0860       str      r0, [r1]
0050d4d2  fae7       b        #0x50d4ca
0050d4d4  0e00       movs     r6, r1
0050d4d6  002e       cmp      r6, #0
0050d4d8  10d1       bne      #0x50d4fc
0050d4da  5848       ldr      r0, [pc, #0x160]
0050d4dc  0290       str      r0, [sp, #8]
0050d4de  6048       ldr      r0, [pc, #0x180]
0050d4e0  0190       str      r0, [sp, #4]
0050d4e2  5848       ldr      r0, [pc, #0x160]
0050d4e4  0090       str      r0, [sp]
0050d4e6  5d4b       ldr      r3, [pc, #0x174]
0050d4e8  5b22       movs     r2, #0x5b
0050d4ea  5849       ldr      r1, [pc, #0x160]
0050d4ec  0320       movs     r0, #3
0050d4ee  43f797f8   bl       #0x450620
0050d4f2  0020       movs     r0, #0
0050d4f4  5ff0ff31   movs.w   r1, #-1
0050d4f8  0860       str      r0, [r1]
0050d4fa  fae7       b        #0x50d4f2
0050d4fc  0024       movs     r4, #0
0050d4fe  3d00       movs     r5, r7
0050d500  2021       movs     r1, #0x20
0050d502  3000       movs     r0, r6
0050d504  fff736ff   bl       #0x50d374
0050d508  25e0       b        #0x50d556
0050d50a  dff844a1   ldr.w    sl, [pc, #0x144]
0050d50e  a869       ldr      r0, [r5, #0x18]
0050d510  5045       cmp      r0, sl
0050d512  01d3       blo      #0x50d518
0050d514  6ef76bfd   bl       #0x47bfee
0050d518  287d       ldrb     r0, [r5, #0x14]
0050d51a  c0f38000   ubfx     r0, r0, #2, #1
0050d51e  c0b2       uxtb     r0, r0
0050d520  0028       cmp      r0, #0
0050d522  20d0       beq      #0x50d566
0050d524  0023       movs     r3, #0
0050d526  4a46       mov      r2, sb
0050d528  3100       movs     r1, r6
0050d52a  2800       movs     r0, r5
0050d52c  d5f800c0   ldr.w    ip, [r5]
0050d530  e047       blx      ip
0050d532  8346       mov      fp, r0
0050d534  a869       ldr      r0, [r5, #0x18]
0050d536  5045       cmp      r0, sl
0050d538  01d3       blo      #0x50d53e
0050d53a  6ef763fd   bl       #0x47c004
0050d53e  5ffa8bfb   uxtb.w   fp, fp
0050d542  bbf1000f   cmp.w    fp, #0
0050d546  05d0       beq      #0x50d554
0050d548  f07b       ldrb     r0, [r6, #0xf]
0050d54a  c007       lsls     r0, r0, #0x1f
0050d54c  0dd5       bpl      #0x50d56a
0050d54e  002c       cmp      r4, #0
0050d550  00d1       bne      #0x50d554
0050d552  2c00       movs     r4, r5
0050d554  ed69       ldr      r5, [r5, #0x1c]
0050d556  002d       cmp      r5, #0
0050d558  0ad0       beq      #0x50d570
0050d55a  2868       ldr      r0, [r5]
0050d55c  40f20111   movw     r1, #0x101
0050d560  8842       cmp      r0, r1
0050d562  d2d2       bhs      #0x50d50a
0050d564  fee7       b        #0x50d564
0050d566  4346       mov      r3, r8
0050d568  dde7       b        #0x50d526
0050d56a  3560       str      r5, [r6]
0050d56c  0120       movs     r0, #1
0050d56e  31e0       b        #0x50d5d4
0050d570  002c       cmp      r4, #0
0050d572  1bd0       beq      #0x50d5ac
0050d574  364d       ldr      r5, [pc, #0xd8]
0050d576  a069       ldr      r0, [r4, #0x18]
0050d578  a842       cmp      r0, r5
0050d57a  01d3       blo      #0x50d580
0050d57c  6ef737fd   bl       #0x47bfee
0050d580  207d       ldrb     r0, [r4, #0x14]
0050d582  c0f38000   ubfx     r0, r0, #2, #1
0050d586  c0b2       uxtb     r0, r0
0050d588  0028       cmp      r0, #0
0050d58a  01d0       beq      #0x50d590
0050d58c  0023       movs     r3, #0
0050d58e  00e0       b        #0x50d592
0050d590  4346       mov      r3, r8
0050d592  4a46       mov      r2, sb
0050d594  3100       movs     r1, r6
0050d596  2000       movs     r0, r4
0050d598  2768       ldr      r7, [r4]
0050d59a  b847       blx      r7
0050d59c  a069       ldr      r0, [r4, #0x18]
0050d59e  a842       cmp      r0, r5
0050d5a0  01d3       blo      #0x50d5a6
0050d5a2  6ef72ffd   bl       #0x47c004
0050d5a6  3460       str      r4, [r6]
0050d5a8  0120       movs     r0, #1
0050d5aa  13e0       b        #0x50d5d4
0050d5ac  0220       movs     r0, #2
0050d5ae  f080       strh     r0, [r6, #6]
0050d5b0  f088       ldrh     r0, [r6, #6]
0050d5b2  4000       lsls     r0, r0, #1
0050d5b4  b080       strh     r0, [r6, #4]
0050d5b6  0020       movs     r0, #0
0050d5b8  3060       str      r0, [r6]
0050d5ba  f868       ldr      r0, [r7, #0xc]
0050d5bc  3081       strh     r0, [r6, #8]
0050d5be  0020       movs     r0, #0
0050d5c0  7081       strh     r0, [r6, #0xa]
0050d5c2  0020       movs     r0, #0
0050d5c4  b081       strh     r0, [r6, #0xc]
0050d5c6  0120       movs     r0, #1
0050d5c8  b073       strb     r0, [r6, #0xe]
0050d5ca  f07b       ldrb     r0, [r6, #0xf]
0050d5cc  50f00100   orrs     r0, r0, #1
0050d5d0  f073       strb     r0, [r6, #0xf]
0050d5d2  0020       movs     r0, #0
0050d5d4  bde8fe8f   pop.w    {r1, r2, r3, r4, r5, r6, r7, r8, sb, sl, fp, pc}
