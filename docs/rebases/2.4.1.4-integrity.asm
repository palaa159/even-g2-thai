; Stock SHA-256: 1706cf2fecf787a101a97e0abeb7646b55a5964cbcf1cb1c2015564d48bbe306
; Thumb addresses are installed MRAM addresses, not OTA file offsets.

; OTA flag read
0044ac68  dff8a405   ldr.w    r0, [pc, #0x5a4]
0044ac6c  0068       ldr      r0, [r0]
0044ac6e  b0f1553f   cmp.w    r0, #0x55555555
0044ac72  08d1       bne      #0x44ac86
0044ac74  48f0b2f9   bl       #0x492fdc

; MRAM settings write
00484194  2e00       movs     r6, r5
00484196  3000       movs     r0, r6
00484198  b7f7a4ff   bl       #0x43c0e4
0048419c  fbf726f8   bl       #0x47f1ec
004841a0  0600       movs     r6, r0
004841a2  2388       ldrh     r3, [r4]
004841a4  9bb2       uxth     r3, r3
004841a6  9b08       lsrs     r3, r3, #2
004841a8  9bb2       uxth     r3, r3
004841aa  724a       ldr      r2, [pc, #0x1c8]
004841ac  2900       movs     r1, r5
004841ae  7248       ldr      r0, [pc, #0x1c8]
004841b0  72f0d2ff   bl       #0x4f7158
004841b4  0400       movs     r4, r0
004841b6  3000       movs     r0, r6
004841b8  80f31088   msr      primask, r0

; OTA flag write
0048424c  38b5       push     {r3, r4, r5, lr}
0048424e  88b0       sub      sp, #0x20
00484250  0500       movs     r5, r0
00484252  4e4c       ldr      r4, [pc, #0x138]
00484254  b9f7e9f9   bl       #0x43d62a
00484258  8007       lsls     r0, r0, #0x1e
0048425a  0cd5       bpl      #0x484276
0048425c  0395       str      r5, [sp, #0xc]
0048425e  2068       ldr      r0, [r4]
00484260  0290       str      r0, [sp, #8]
00484262  4b48       ldr      r0, [pc, #0x12c]
00484264  0190       str      r0, [sp, #4]
00484266  d620       movs     r0, #0xd6
00484268  0090       str      r0, [sp]
0048426a  4a4b       ldr      r3, [pc, #0x128]
0048426c  3c4a       ldr      r2, [pc, #0xf0]
0048426e  3d49       ldr      r1, [pc, #0xf4]
00484270  0420       movs     r0, #4
00484272  b9f781fc   bl       #0x43db78
00484276  b9f7d8f9   bl       #0x43d62a
0048427a  c007       lsls     r0, r0, #0x1f
0048427c  03d4       bmi      #0x484286
0048427e  b9f7d4f9   bl       #0x43d62a
00484282  4007       lsls     r0, r0, #0x1d
00484284  07d5       bpl      #0x484296
00484286  4449       ldr      r1, [pc, #0x110]
00484288  0095       str      r5, [sp]
0048428a  2368       ldr      r3, [r4]
0048428c  0a00       movs     r2, r1
0048428e  5ff08450   movs.w   r0, #0x10800000
00484292  b8f714fe   bl       #0x43cebe
00484296  2023       movs     r3, #0x20
00484298  2200       movs     r2, r4
0048429a  1021       movs     r1, #0x10
0048429c  3f48       ldr      r0, [pc, #0xfc]
0048429e  b9f717ff   bl       #0x43e0d0
004842a2  2068       ldr      r0, [r4]
004842a4  8542       cmp      r5, r0
004842a6  52d0       beq      #0x48434e
004842a8  04a8       add      r0, sp, #0x10
004842aa  3d49       ldr      r1, [pc, #0xf4]
004842ac  1022       movs     r2, #0x10
004842ae  b5f7a9fc   bl       #0x439c04
004842b2  0495       str      r5, [sp, #0x10]
004842b4  b9f7b9f9   bl       #0x43d62a
004842b8  8007       lsls     r0, r0, #0x1e
004842ba  0bd5       bpl      #0x4842d4
004842bc  0395       str      r5, [sp, #0xc]
004842be  0294       str      r4, [sp, #8]
004842c0  3848       ldr      r0, [pc, #0xe0]
004842c2  0190       str      r0, [sp, #4]
004842c4  dd20       movs     r0, #0xdd
004842c6  0090       str      r0, [sp]
004842c8  324b       ldr      r3, [pc, #0xc8]
004842ca  254a       ldr      r2, [pc, #0x94]
004842cc  2549       ldr      r1, [pc, #0x94]
004842ce  0420       movs     r0, #4
004842d0  b9f752fc   bl       #0x43db78
004842d4  b9f7a9f9   bl       #0x43d62a
004842d8  c007       lsls     r0, r0, #0x1f
004842da  03d4       bmi      #0x4842e4
004842dc  b9f7a5f9   bl       #0x43d62a
004842e0  4007       lsls     r0, r0, #0x1d
004842e2  07d5       bpl      #0x4842f4
004842e4  304a       ldr      r2, [pc, #0xc0]
004842e6  0095       str      r5, [sp]
004842e8  2300       movs     r3, r4
004842ea  1100       movs     r1, r2
004842ec  5ff08450   movs.w   r0, #0x10800000
004842f0  b8f7e5fd   bl       #0x43cebe
004842f4  faf77aff   bl       #0x47f1ec
004842f8  0500       movs     r5, r0
004842fa  0423       movs     r3, #4
004842fc  2200       movs     r2, r4
004842fe  04a9       add      r1, sp, #0x10
00484300  1d48       ldr      r0, [pc, #0x74]
00484302  72f029ff   bl       #0x4f7158
00484306  0400       movs     r4, r0
00484308  2800       movs     r0, r5
0048430a  80f31088   msr      primask, r0
0048430e  002c       cmp      r4, #0
00484310  1dd0       beq      #0x48434e
00484312  b9f78af9   bl       #0x43d62a
00484316  8007       lsls     r0, r0, #0x1e
00484318  0ad5       bpl      #0x484330
0048431a  0294       str      r4, [sp, #8]
0048431c  1748       ldr      r0, [pc, #0x5c]
0048431e  0190       str      r0, [sp, #4]
00484320  e720       movs     r0, #0xe7
00484322  0090       str      r0, [sp]
00484324  1b4b       ldr      r3, [pc, #0x6c]
00484326  0e4a       ldr      r2, [pc, #0x38]
00484328  0e49       ldr      r1, [pc, #0x38]
0048432a  0120       movs     r0, #1
0048432c  b9f724fc   bl       #0x43db78
00484330  b9f77bf9   bl       #0x43d62a
00484334  c007       lsls     r0, r0, #0x1f
00484336  03d4       bmi      #0x484340
00484338  b9f777f9   bl       #0x43d62a
0048433c  4007       lsls     r0, r0, #0x1d
0048433e  06d5       bpl      #0x48434e
00484340  1049       ldr      r1, [pc, #0x40]
00484342  2300       movs     r3, r4
00484344  0a00       movs     r2, r1
00484346  5ff08860   movs.w   r0, #0x4400000
0048434a  b8f7b8fd   bl       #0x43cebe
0048434e  09b0       add      sp, #0x24
00484350  30bd       pop      {r4, r5, pc}
