; Stock SHA-256: f6a55cd1826634830cf054897c9e8dbfa56705054db7e71bafaef1af608b652e
; Thumb addresses are installed MRAM addresses, not OTA file offsets.

; OTA flag read
0044ac9c  dff8a405   ldr.w    r0, [pc, #0x5a4]
0044aca0  0068       ldr      r0, [r0]
0044aca2  b0f1553f   cmp.w    r0, #0x55555555
0044aca6  08d1       bne      #0x44acba
0044aca8  48f0f6fe   bl       #0x493a98

; MRAM settings write
00484c50  2e00       movs     r6, r5
00484c52  3000       movs     r0, r6
00484c54  b7f746fa   bl       #0x43c0e4
00484c58  fbf726f8   bl       #0x47fca8
00484c5c  0600       movs     r6, r0
00484c5e  2388       ldrh     r3, [r4]
00484c60  9bb2       uxth     r3, r3
00484c62  9b08       lsrs     r3, r3, #2
00484c64  9bb2       uxth     r3, r3
00484c66  724a       ldr      r2, [pc, #0x1c8]
00484c68  2900       movs     r1, r5
00484c6a  7248       ldr      r0, [pc, #0x1c8]
00484c6c  74f062fa   bl       #0x4f9134
00484c70  0400       movs     r4, r0
00484c72  3000       movs     r0, r6
00484c74  80f31088   msr      primask, r0

; OTA flag write
00484d08  38b5       push     {r3, r4, r5, lr}
00484d0a  88b0       sub      sp, #0x20
00484d0c  0500       movs     r5, r0
00484d0e  4e4c       ldr      r4, [pc, #0x138]
00484d10  b8f78bfc   bl       #0x43d62a
00484d14  8007       lsls     r0, r0, #0x1e
00484d16  0cd5       bpl      #0x484d32
00484d18  0395       str      r5, [sp, #0xc]
00484d1a  2068       ldr      r0, [r4]
00484d1c  0290       str      r0, [sp, #8]
00484d1e  4b48       ldr      r0, [pc, #0x12c]
00484d20  0190       str      r0, [sp, #4]
00484d22  d620       movs     r0, #0xd6
00484d24  0090       str      r0, [sp]
00484d26  4a4b       ldr      r3, [pc, #0x128]
00484d28  3c4a       ldr      r2, [pc, #0xf0]
00484d2a  3d49       ldr      r1, [pc, #0xf4]
00484d2c  0420       movs     r0, #4
00484d2e  b8f723ff   bl       #0x43db78
00484d32  b8f77afc   bl       #0x43d62a
00484d36  c007       lsls     r0, r0, #0x1f
00484d38  03d4       bmi      #0x484d42
00484d3a  b8f776fc   bl       #0x43d62a
00484d3e  4007       lsls     r0, r0, #0x1d
00484d40  07d5       bpl      #0x484d52
00484d42  4449       ldr      r1, [pc, #0x110]
00484d44  0095       str      r5, [sp]
00484d46  2368       ldr      r3, [r4]
00484d48  0a00       movs     r2, r1
00484d4a  5ff08450   movs.w   r0, #0x10800000
00484d4e  b8f7b6f8   bl       #0x43cebe
00484d52  2023       movs     r3, #0x20
00484d54  2200       movs     r2, r4
00484d56  1021       movs     r1, #0x10
00484d58  3f48       ldr      r0, [pc, #0xfc]
00484d5a  b9f7b9f9   bl       #0x43e0d0
00484d5e  2068       ldr      r0, [r4]
00484d60  8542       cmp      r5, r0
00484d62  52d0       beq      #0x484e0a
00484d64  04a8       add      r0, sp, #0x10
00484d66  3d49       ldr      r1, [pc, #0xf4]
00484d68  1022       movs     r2, #0x10
00484d6a  b4f74bff   bl       #0x439c04
00484d6e  0495       str      r5, [sp, #0x10]
00484d70  b8f75bfc   bl       #0x43d62a
00484d74  8007       lsls     r0, r0, #0x1e
00484d76  0bd5       bpl      #0x484d90
00484d78  0395       str      r5, [sp, #0xc]
00484d7a  0294       str      r4, [sp, #8]
00484d7c  3848       ldr      r0, [pc, #0xe0]
00484d7e  0190       str      r0, [sp, #4]
00484d80  dd20       movs     r0, #0xdd
00484d82  0090       str      r0, [sp]
00484d84  324b       ldr      r3, [pc, #0xc8]
00484d86  254a       ldr      r2, [pc, #0x94]
00484d88  2549       ldr      r1, [pc, #0x94]
00484d8a  0420       movs     r0, #4
00484d8c  b8f7f4fe   bl       #0x43db78
00484d90  b8f74bfc   bl       #0x43d62a
00484d94  c007       lsls     r0, r0, #0x1f
00484d96  03d4       bmi      #0x484da0
00484d98  b8f747fc   bl       #0x43d62a
00484d9c  4007       lsls     r0, r0, #0x1d
00484d9e  07d5       bpl      #0x484db0
00484da0  304a       ldr      r2, [pc, #0xc0]
00484da2  0095       str      r5, [sp]
00484da4  2300       movs     r3, r4
00484da6  1100       movs     r1, r2
00484da8  5ff08450   movs.w   r0, #0x10800000
00484dac  b8f787f8   bl       #0x43cebe
00484db0  faf77aff   bl       #0x47fca8
00484db4  0500       movs     r5, r0
00484db6  0423       movs     r3, #4
00484db8  2200       movs     r2, r4
00484dba  04a9       add      r1, sp, #0x10
00484dbc  1d48       ldr      r0, [pc, #0x74]
00484dbe  74f0b9f9   bl       #0x4f9134
00484dc2  0400       movs     r4, r0
00484dc4  2800       movs     r0, r5
00484dc6  80f31088   msr      primask, r0
00484dca  002c       cmp      r4, #0
00484dcc  1dd0       beq      #0x484e0a
00484dce  b8f72cfc   bl       #0x43d62a
00484dd2  8007       lsls     r0, r0, #0x1e
00484dd4  0ad5       bpl      #0x484dec
00484dd6  0294       str      r4, [sp, #8]
00484dd8  1748       ldr      r0, [pc, #0x5c]
00484dda  0190       str      r0, [sp, #4]
00484ddc  e720       movs     r0, #0xe7
00484dde  0090       str      r0, [sp]
00484de0  1b4b       ldr      r3, [pc, #0x6c]
00484de2  0e4a       ldr      r2, [pc, #0x38]
00484de4  0e49       ldr      r1, [pc, #0x38]
00484de6  0120       movs     r0, #1
00484de8  b8f7c6fe   bl       #0x43db78
00484dec  b8f71dfc   bl       #0x43d62a
00484df0  c007       lsls     r0, r0, #0x1f
00484df2  03d4       bmi      #0x484dfc
00484df4  b8f719fc   bl       #0x43d62a
00484df8  4007       lsls     r0, r0, #0x1d
00484dfa  06d5       bpl      #0x484e0a
00484dfc  1049       ldr      r1, [pc, #0x40]
00484dfe  2300       movs     r3, r4
00484e00  0a00       movs     r2, r1
00484e02  5ff08860   movs.w   r0, #0x4400000
00484e06  b8f75af8   bl       #0x43cebe
00484e0a  09b0       add      sp, #0x24
00484e0c  30bd       pop      {r4, r5, pc}
