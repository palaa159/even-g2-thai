; Stock SHA-256: 1706cf2fecf787a101a97e0abeb7646b55a5964cbcf1cb1c2015564d48bbe306
; Thumb addresses are installed MRAM addresses, not OTA file offsets.

; letter-pair helper and NULL-safe decoder
0049fd28  2de9f041   push.w   {r4, r5, r6, r7, r8, lr}
0049fd2c  0500       movs     r5, r0
0049fd2e  0e00       movs     r6, r1
0049fd30  1400       movs     r4, r2
0049fd32  1f00       movs     r7, r3
0049fd34  dff86083   ldr.w    r8, [pc, #0x360]
0049fd38  3900       movs     r1, r7
0049fd3a  2800       movs     r0, r5
0049fd3c  d8f80020   ldr.w    r2, [r8]
0049fd40  9047       blx      r2
0049fd42  3060       str      r0, [r6]
0049fd44  3068       ldr      r0, [r6]
0049fd46  0028       cmp      r0, #0
0049fd48  06d0       beq      #0x49fd58
0049fd4a  0021       movs     r1, #0
0049fd4c  3868       ldr      r0, [r7]
0049fd4e  2844       add      r0, r5
0049fd50  d8f80020   ldr.w    r2, [r8]
0049fd54  9047       blx      r2
0049fd56  00e0       b        #0x49fd5a
0049fd58  0020       movs     r0, #0
0049fd5a  2060       str      r0, [r4]
0049fd5c  bde8f081   pop.w    {r4, r5, r6, r7, r8, pc}
0049fd60  0178       ldrb     r1, [r0]
0049fd62  0906       lsls     r1, r1, #0x18
0049fd64  01d4       bmi      #0x49fd6a
0049fd66  0120       movs     r0, #1
0049fd68  15e0       b        #0x49fd96
0049fd6a  0178       ldrb     r1, [r0]
0049fd6c  11f0e001   ands     r1, r1, #0xe0
0049fd70  c029       cmp      r1, #0xc0
0049fd72  01d1       bne      #0x49fd78
0049fd74  0220       movs     r0, #2
0049fd76  0ee0       b        #0x49fd96
0049fd78  0178       ldrb     r1, [r0]
0049fd7a  11f0f001   ands     r1, r1, #0xf0
0049fd7e  e029       cmp      r1, #0xe0
0049fd80  01d1       bne      #0x49fd86
0049fd82  0320       movs     r0, #3
0049fd84  07e0       b        #0x49fd96
0049fd86  0078       ldrb     r0, [r0]
0049fd88  10f0f800   ands     r0, r0, #0xf8
0049fd8c  f028       cmp      r0, #0xf0
0049fd8e  01d1       bne      #0x49fd94
0049fd90  0420       movs     r0, #4
0049fd92  00e0       b        #0x49fd96
0049fd94  0020       movs     r0, #0
0049fd96  7047       bx       lr
0049fd98  81b0       sub      sp, #4
0049fd9a  8028       cmp      r0, #0x80
0049fd9c  16d3       blo      #0x49fdcc
0049fd9e  b0f5006f   cmp.w    r0, #0x800
0049fda2  15d2       bhs      #0x49fdd0
0049fda4  0100       movs     r1, r0
0049fda6  8909       lsrs     r1, r1, #6
0049fda8  11f01f01   ands     r1, r1, #0x1f
0049fdac  51f0c001   orrs     r1, r1, #0xc0
0049fdb0  8df80010   strb.w   r1, [sp]
0049fdb4  6946       mov      r1, sp
0049fdb6  10f03f00   ands     r0, r0, #0x3f
0049fdba  50f08000   orrs     r0, r0, #0x80
0049fdbe  4870       strb     r0, [r1, #1]
0049fdc0  0020       movs     r0, #0
0049fdc2  8870       strb     r0, [r1, #2]
0049fdc4  0020       movs     r0, #0
0049fdc6  c870       strb     r0, [r1, #3]
0049fdc8  6846       mov      r0, sp
0049fdca  0068       ldr      r0, [r0]
0049fdcc  01b0       add      sp, #4
0049fdce  7047       bx       lr
0049fdd0  b0f5803f   cmp.w    r0, #0x10000
0049fdd4  17d2       bhs      #0x49fe06
0049fdd6  0100       movs     r1, r0
0049fdd8  090b       lsrs     r1, r1, #0xc
0049fdda  11f00f01   ands     r1, r1, #0xf
0049fdde  51f0e001   orrs     r1, r1, #0xe0
0049fde2  8df80010   strb.w   r1, [sp]
0049fde6  6946       mov      r1, sp
0049fde8  0200       movs     r2, r0
0049fdea  9209       lsrs     r2, r2, #6
0049fdec  12f03f02   ands     r2, r2, #0x3f
0049fdf0  52f08002   orrs     r2, r2, #0x80
0049fdf4  4a70       strb     r2, [r1, #1]
0049fdf6  10f03f00   ands     r0, r0, #0x3f
0049fdfa  50f08000   orrs     r0, r0, #0x80
0049fdfe  8870       strb     r0, [r1, #2]
0049fe00  0020       movs     r0, #0
0049fe02  c870       strb     r0, [r1, #3]
0049fe04  e0e7       b        #0x49fdc8
0049fe06  b0f5881f   cmp.w    r0, #0x110000
0049fe0a  1cd2       bhs      #0x49fe46
0049fe0c  0100       movs     r1, r0
0049fe0e  890c       lsrs     r1, r1, #0x12
0049fe10  11f00701   ands     r1, r1, #7
0049fe14  51f0f001   orrs     r1, r1, #0xf0
0049fe18  8df80010   strb.w   r1, [sp]
0049fe1c  6946       mov      r1, sp
0049fe1e  0200       movs     r2, r0
0049fe20  120b       lsrs     r2, r2, #0xc
0049fe22  12f03f02   ands     r2, r2, #0x3f
0049fe26  52f08002   orrs     r2, r2, #0x80
0049fe2a  4a70       strb     r2, [r1, #1]
0049fe2c  0200       movs     r2, r0
0049fe2e  9209       lsrs     r2, r2, #6
0049fe30  12f03f02   ands     r2, r2, #0x3f
0049fe34  52f08002   orrs     r2, r2, #0x80
0049fe38  8a70       strb     r2, [r1, #2]
0049fe3a  10f03f00   ands     r0, r0, #0x3f
0049fe3e  50f08000   orrs     r0, r0, #0x80
0049fe42  c870       strb     r0, [r1, #3]
0049fe44  c0e7       b        #0x49fdc8
0049fe46  0020       movs     r0, #0
0049fe48  c0e7       b        #0x49fdcc
0049fe4a  81b0       sub      sp, #4
0049fe4c  0022       movs     r2, #0
0049fe4e  0023       movs     r3, #0
0049fe50  0093       str      r3, [sp]
0049fe52  0029       cmp      r1, #0
0049fe54  00d1       bne      #0x49fe58
0049fe56  6946       mov      r1, sp
0049fe58  0028       cmp      r0, #0
0049fe5a  03d0       beq      #0x49fe64
0049fe5c  0b68       ldr      r3, [r1]
0049fe5e  c35c       ldrb     r3, [r0, r3]
0049fe60  002b       cmp      r3, #0
0049fe62  01d1       bne      #0x49fe68
0049fe64  1000       movs     r0, r2
0049fe66  9de0       b        #0x49ffa4
0049fe68  0b68       ldr      r3, [r1]
0049fe6a  c35c       ldrb     r3, [r0, r3]
0049fe6c  1b06       lsls     r3, r3, #0x18
0049fe6e  05d4       bmi      #0x49fe7c
0049fe70  0a68       ldr      r2, [r1]
0049fe72  825c       ldrb     r2, [r0, r2]
0049fe74  0868       ldr      r0, [r1]
0049fe76  401c       adds     r0, r0, #1
0049fe78  0860       str      r0, [r1]
0049fe7a  92e0       b        #0x49ffa2
0049fe7c  0b68       ldr      r3, [r1]
0049fe7e  c35c       ldrb     r3, [r0, r3]
0049fe80  13f0e003   ands     r3, r3, #0xe0
0049fe84  c02b       cmp      r3, #0xc0
0049fe86  18d1       bne      #0x49feba
0049fe88  0a68       ldr      r2, [r1]
0049fe8a  835c       ldrb     r3, [r0, r2]
0049fe8c  13f01f03   ands     r3, r3, #0x1f
0049fe90  9b01       lsls     r3, r3, #6
0049fe92  0a68       ldr      r2, [r1]
0049fe94  521c       adds     r2, r2, #1
0049fe96  0a60       str      r2, [r1]
0049fe98  0a68       ldr      r2, [r1]
0049fe9a  825c       ldrb     r2, [r0, r2]
0049fe9c  12f0c002   ands     r2, r2, #0xc0
0049fea0  802a       cmp      r2, #0x80
0049fea2  01d0       beq      #0x49fea8
0049fea4  0020       movs     r0, #0
0049fea6  7de0       b        #0x49ffa4
0049fea8  0a68       ldr      r2, [r1]
0049feaa  825c       ldrb     r2, [r0, r2]
0049feac  12f03f02   ands     r2, r2, #0x3f
0049feb0  d218       adds     r2, r2, r3
0049feb2  0868       ldr      r0, [r1]
0049feb4  401c       adds     r0, r0, #1
0049feb6  0860       str      r0, [r1]
0049feb8  73e0       b        #0x49ffa2
0049feba  0b68       ldr      r3, [r1]
0049febc  c35c       ldrb     r3, [r0, r3]
0049febe  13f0f003   ands     r3, r3, #0xf0
0049fec2  e02b       cmp      r3, #0xe0
0049fec4  29d1       bne      #0x49ff1a
0049fec6  0a68       ldr      r2, [r1]
0049fec8  835c       ldrb     r3, [r0, r2]
0049feca  13f00f03   ands     r3, r3, #0xf
0049fece  1b03       lsls     r3, r3, #0xc
0049fed0  0a68       ldr      r2, [r1]
0049fed2  521c       adds     r2, r2, #1
0049fed4  0a60       str      r2, [r1]
0049fed6  0a68       ldr      r2, [r1]
0049fed8  825c       ldrb     r2, [r0, r2]
0049feda  12f0c002   ands     r2, r2, #0xc0
0049fede  802a       cmp      r2, #0x80
0049fee0  01d0       beq      #0x49fee6
0049fee2  0020       movs     r0, #0
0049fee4  5ee0       b        #0x49ffa4
0049fee6  0a68       ldr      r2, [r1]
0049fee8  825c       ldrb     r2, [r0, r2]
0049feea  12f03f02   ands     r2, r2, #0x3f
0049feee  13eb8213   adds.w   r3, r3, r2, lsl #6
0049fef2  0a68       ldr      r2, [r1]
0049fef4  521c       adds     r2, r2, #1
0049fef6  0a60       str      r2, [r1]
0049fef8  0a68       ldr      r2, [r1]
0049fefa  825c       ldrb     r2, [r0, r2]
0049fefc  12f0c002   ands     r2, r2, #0xc0
0049ff00  802a       cmp      r2, #0x80
0049ff02  01d0       beq      #0x49ff08
0049ff04  0020       movs     r0, #0
0049ff06  4de0       b        #0x49ffa4
0049ff08  0a68       ldr      r2, [r1]
0049ff0a  825c       ldrb     r2, [r0, r2]
0049ff0c  12f03f02   ands     r2, r2, #0x3f
0049ff10  d218       adds     r2, r2, r3
0049ff12  0868       ldr      r0, [r1]
0049ff14  401c       adds     r0, r0, #1
0049ff16  0860       str      r0, [r1]
0049ff18  43e0       b        #0x49ffa2
0049ff1a  0b68       ldr      r3, [r1]
0049ff1c  c35c       ldrb     r3, [r0, r3]
0049ff1e  13f0f803   ands     r3, r3, #0xf8
0049ff22  f02b       cmp      r3, #0xf0
0049ff24  3ad1       bne      #0x49ff9c
0049ff26  0a68       ldr      r2, [r1]
0049ff28  835c       ldrb     r3, [r0, r2]
0049ff2a  13f00703   ands     r3, r3, #7
0049ff2e  9b04       lsls     r3, r3, #0x12
0049ff30  0a68       ldr      r2, [r1]
0049ff32  521c       adds     r2, r2, #1
0049ff34  0a60       str      r2, [r1]
0049ff36  0a68       ldr      r2, [r1]
0049ff38  825c       ldrb     r2, [r0, r2]
0049ff3a  12f0c002   ands     r2, r2, #0xc0
0049ff3e  802a       cmp      r2, #0x80
0049ff40  01d0       beq      #0x49ff46
0049ff42  0020       movs     r0, #0
0049ff44  2ee0       b        #0x49ffa4
0049ff46  0a68       ldr      r2, [r1]
0049ff48  825c       ldrb     r2, [r0, r2]
0049ff4a  12f03f02   ands     r2, r2, #0x3f
0049ff4e  13eb0233   adds.w   r3, r3, r2, lsl #12
0049ff52  0a68       ldr      r2, [r1]
0049ff54  521c       adds     r2, r2, #1
0049ff56  0a60       str      r2, [r1]
0049ff58  0a68       ldr      r2, [r1]
0049ff5a  825c       ldrb     r2, [r0, r2]
0049ff5c  12f0c002   ands     r2, r2, #0xc0
0049ff60  802a       cmp      r2, #0x80
0049ff62  01d0       beq      #0x49ff68
0049ff64  0020       movs     r0, #0
0049ff66  1de0       b        #0x49ffa4
0049ff68  0a68       ldr      r2, [r1]
0049ff6a  825c       ldrb     r2, [r0, r2]
0049ff6c  12f03f02   ands     r2, r2, #0x3f
0049ff70  13eb8213   adds.w   r3, r3, r2, lsl #6
0049ff74  0a68       ldr      r2, [r1]
0049ff76  521c       adds     r2, r2, #1
0049ff78  0a60       str      r2, [r1]
0049ff7a  0a68       ldr      r2, [r1]
