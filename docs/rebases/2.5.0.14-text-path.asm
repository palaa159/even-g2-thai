; Stock SHA-256: f6a55cd1826634830cf054897c9e8dbfa56705054db7e71bafaef1af608b652e
; Thumb addresses are installed MRAM addresses, not OTA file offsets.

; letter-pair helper and NULL-safe decoder
004a08f4  2de9f041   push.w   {r4, r5, r6, r7, r8, lr}
004a08f8  0500       movs     r5, r0
004a08fa  0e00       movs     r6, r1
004a08fc  1400       movs     r4, r2
004a08fe  1f00       movs     r7, r3
004a0900  dff86083   ldr.w    r8, [pc, #0x360]
004a0904  3900       movs     r1, r7
004a0906  2800       movs     r0, r5
004a0908  d8f80020   ldr.w    r2, [r8]
004a090c  9047       blx      r2
004a090e  3060       str      r0, [r6]
004a0910  3068       ldr      r0, [r6]
004a0912  0028       cmp      r0, #0
004a0914  06d0       beq      #0x4a0924
004a0916  0021       movs     r1, #0
004a0918  3868       ldr      r0, [r7]
004a091a  2844       add      r0, r5
004a091c  d8f80020   ldr.w    r2, [r8]
004a0920  9047       blx      r2
004a0922  00e0       b        #0x4a0926
004a0924  0020       movs     r0, #0
004a0926  2060       str      r0, [r4]
004a0928  bde8f081   pop.w    {r4, r5, r6, r7, r8, pc}
004a092c  0178       ldrb     r1, [r0]
004a092e  0906       lsls     r1, r1, #0x18
004a0930  01d4       bmi      #0x4a0936
004a0932  0120       movs     r0, #1
004a0934  15e0       b        #0x4a0962
004a0936  0178       ldrb     r1, [r0]
004a0938  11f0e001   ands     r1, r1, #0xe0
004a093c  c029       cmp      r1, #0xc0
004a093e  01d1       bne      #0x4a0944
004a0940  0220       movs     r0, #2
004a0942  0ee0       b        #0x4a0962
004a0944  0178       ldrb     r1, [r0]
004a0946  11f0f001   ands     r1, r1, #0xf0
004a094a  e029       cmp      r1, #0xe0
004a094c  01d1       bne      #0x4a0952
004a094e  0320       movs     r0, #3
004a0950  07e0       b        #0x4a0962
004a0952  0078       ldrb     r0, [r0]
004a0954  10f0f800   ands     r0, r0, #0xf8
004a0958  f028       cmp      r0, #0xf0
004a095a  01d1       bne      #0x4a0960
004a095c  0420       movs     r0, #4
004a095e  00e0       b        #0x4a0962
004a0960  0020       movs     r0, #0
004a0962  7047       bx       lr
004a0964  81b0       sub      sp, #4
004a0966  8028       cmp      r0, #0x80
004a0968  16d3       blo      #0x4a0998
004a096a  b0f5006f   cmp.w    r0, #0x800
004a096e  15d2       bhs      #0x4a099c
004a0970  0100       movs     r1, r0
004a0972  8909       lsrs     r1, r1, #6
004a0974  11f01f01   ands     r1, r1, #0x1f
004a0978  51f0c001   orrs     r1, r1, #0xc0
004a097c  8df80010   strb.w   r1, [sp]
004a0980  6946       mov      r1, sp
004a0982  10f03f00   ands     r0, r0, #0x3f
004a0986  50f08000   orrs     r0, r0, #0x80
004a098a  4870       strb     r0, [r1, #1]
004a098c  0020       movs     r0, #0
004a098e  8870       strb     r0, [r1, #2]
004a0990  0020       movs     r0, #0
004a0992  c870       strb     r0, [r1, #3]
004a0994  6846       mov      r0, sp
004a0996  0068       ldr      r0, [r0]
004a0998  01b0       add      sp, #4
004a099a  7047       bx       lr
004a099c  b0f5803f   cmp.w    r0, #0x10000
004a09a0  17d2       bhs      #0x4a09d2
004a09a2  0100       movs     r1, r0
004a09a4  090b       lsrs     r1, r1, #0xc
004a09a6  11f00f01   ands     r1, r1, #0xf
004a09aa  51f0e001   orrs     r1, r1, #0xe0
004a09ae  8df80010   strb.w   r1, [sp]
004a09b2  6946       mov      r1, sp
004a09b4  0200       movs     r2, r0
004a09b6  9209       lsrs     r2, r2, #6
004a09b8  12f03f02   ands     r2, r2, #0x3f
004a09bc  52f08002   orrs     r2, r2, #0x80
004a09c0  4a70       strb     r2, [r1, #1]
004a09c2  10f03f00   ands     r0, r0, #0x3f
004a09c6  50f08000   orrs     r0, r0, #0x80
004a09ca  8870       strb     r0, [r1, #2]
004a09cc  0020       movs     r0, #0
004a09ce  c870       strb     r0, [r1, #3]
004a09d0  e0e7       b        #0x4a0994
004a09d2  b0f5881f   cmp.w    r0, #0x110000
004a09d6  1cd2       bhs      #0x4a0a12
004a09d8  0100       movs     r1, r0
004a09da  890c       lsrs     r1, r1, #0x12
004a09dc  11f00701   ands     r1, r1, #7
004a09e0  51f0f001   orrs     r1, r1, #0xf0
004a09e4  8df80010   strb.w   r1, [sp]
004a09e8  6946       mov      r1, sp
004a09ea  0200       movs     r2, r0
004a09ec  120b       lsrs     r2, r2, #0xc
004a09ee  12f03f02   ands     r2, r2, #0x3f
004a09f2  52f08002   orrs     r2, r2, #0x80
004a09f6  4a70       strb     r2, [r1, #1]
004a09f8  0200       movs     r2, r0
004a09fa  9209       lsrs     r2, r2, #6
004a09fc  12f03f02   ands     r2, r2, #0x3f
004a0a00  52f08002   orrs     r2, r2, #0x80
004a0a04  8a70       strb     r2, [r1, #2]
004a0a06  10f03f00   ands     r0, r0, #0x3f
004a0a0a  50f08000   orrs     r0, r0, #0x80
004a0a0e  c870       strb     r0, [r1, #3]
004a0a10  c0e7       b        #0x4a0994
004a0a12  0020       movs     r0, #0
004a0a14  c0e7       b        #0x4a0998
004a0a16  81b0       sub      sp, #4
004a0a18  0022       movs     r2, #0
004a0a1a  0023       movs     r3, #0
004a0a1c  0093       str      r3, [sp]
004a0a1e  0029       cmp      r1, #0
004a0a20  00d1       bne      #0x4a0a24
004a0a22  6946       mov      r1, sp
004a0a24  0028       cmp      r0, #0
004a0a26  03d0       beq      #0x4a0a30
004a0a28  0b68       ldr      r3, [r1]
004a0a2a  c35c       ldrb     r3, [r0, r3]
004a0a2c  002b       cmp      r3, #0
004a0a2e  01d1       bne      #0x4a0a34
004a0a30  1000       movs     r0, r2
004a0a32  9de0       b        #0x4a0b70
004a0a34  0b68       ldr      r3, [r1]
004a0a36  c35c       ldrb     r3, [r0, r3]
004a0a38  1b06       lsls     r3, r3, #0x18
004a0a3a  05d4       bmi      #0x4a0a48
004a0a3c  0a68       ldr      r2, [r1]
004a0a3e  825c       ldrb     r2, [r0, r2]
004a0a40  0868       ldr      r0, [r1]
004a0a42  401c       adds     r0, r0, #1
004a0a44  0860       str      r0, [r1]
004a0a46  92e0       b        #0x4a0b6e
004a0a48  0b68       ldr      r3, [r1]
004a0a4a  c35c       ldrb     r3, [r0, r3]
004a0a4c  13f0e003   ands     r3, r3, #0xe0
004a0a50  c02b       cmp      r3, #0xc0
004a0a52  18d1       bne      #0x4a0a86
004a0a54  0a68       ldr      r2, [r1]
004a0a56  835c       ldrb     r3, [r0, r2]
004a0a58  13f01f03   ands     r3, r3, #0x1f
004a0a5c  9b01       lsls     r3, r3, #6
004a0a5e  0a68       ldr      r2, [r1]
004a0a60  521c       adds     r2, r2, #1
004a0a62  0a60       str      r2, [r1]
004a0a64  0a68       ldr      r2, [r1]
004a0a66  825c       ldrb     r2, [r0, r2]
004a0a68  12f0c002   ands     r2, r2, #0xc0
004a0a6c  802a       cmp      r2, #0x80
004a0a6e  01d0       beq      #0x4a0a74
004a0a70  0020       movs     r0, #0
004a0a72  7de0       b        #0x4a0b70
004a0a74  0a68       ldr      r2, [r1]
004a0a76  825c       ldrb     r2, [r0, r2]
004a0a78  12f03f02   ands     r2, r2, #0x3f
004a0a7c  d218       adds     r2, r2, r3
004a0a7e  0868       ldr      r0, [r1]
004a0a80  401c       adds     r0, r0, #1
004a0a82  0860       str      r0, [r1]
004a0a84  73e0       b        #0x4a0b6e
004a0a86  0b68       ldr      r3, [r1]
004a0a88  c35c       ldrb     r3, [r0, r3]
004a0a8a  13f0f003   ands     r3, r3, #0xf0
004a0a8e  e02b       cmp      r3, #0xe0
004a0a90  29d1       bne      #0x4a0ae6
004a0a92  0a68       ldr      r2, [r1]
004a0a94  835c       ldrb     r3, [r0, r2]
004a0a96  13f00f03   ands     r3, r3, #0xf
004a0a9a  1b03       lsls     r3, r3, #0xc
004a0a9c  0a68       ldr      r2, [r1]
004a0a9e  521c       adds     r2, r2, #1
004a0aa0  0a60       str      r2, [r1]
004a0aa2  0a68       ldr      r2, [r1]
004a0aa4  825c       ldrb     r2, [r0, r2]
004a0aa6  12f0c002   ands     r2, r2, #0xc0
004a0aaa  802a       cmp      r2, #0x80
004a0aac  01d0       beq      #0x4a0ab2
004a0aae  0020       movs     r0, #0
004a0ab0  5ee0       b        #0x4a0b70
004a0ab2  0a68       ldr      r2, [r1]
004a0ab4  825c       ldrb     r2, [r0, r2]
004a0ab6  12f03f02   ands     r2, r2, #0x3f
004a0aba  13eb8213   adds.w   r3, r3, r2, lsl #6
004a0abe  0a68       ldr      r2, [r1]
004a0ac0  521c       adds     r2, r2, #1
004a0ac2  0a60       str      r2, [r1]
004a0ac4  0a68       ldr      r2, [r1]
004a0ac6  825c       ldrb     r2, [r0, r2]
004a0ac8  12f0c002   ands     r2, r2, #0xc0
004a0acc  802a       cmp      r2, #0x80
004a0ace  01d0       beq      #0x4a0ad4
004a0ad0  0020       movs     r0, #0
004a0ad2  4de0       b        #0x4a0b70
004a0ad4  0a68       ldr      r2, [r1]
004a0ad6  825c       ldrb     r2, [r0, r2]
004a0ad8  12f03f02   ands     r2, r2, #0x3f
004a0adc  d218       adds     r2, r2, r3
004a0ade  0868       ldr      r0, [r1]
004a0ae0  401c       adds     r0, r0, #1
004a0ae2  0860       str      r0, [r1]
004a0ae4  43e0       b        #0x4a0b6e
004a0ae6  0b68       ldr      r3, [r1]
004a0ae8  c35c       ldrb     r3, [r0, r3]
004a0aea  13f0f803   ands     r3, r3, #0xf8
004a0aee  f02b       cmp      r3, #0xf0
004a0af0  3ad1       bne      #0x4a0b68
004a0af2  0a68       ldr      r2, [r1]
004a0af4  835c       ldrb     r3, [r0, r2]
004a0af6  13f00703   ands     r3, r3, #7
004a0afa  9b04       lsls     r3, r3, #0x12
004a0afc  0a68       ldr      r2, [r1]
004a0afe  521c       adds     r2, r2, #1
004a0b00  0a60       str      r2, [r1]
004a0b02  0a68       ldr      r2, [r1]
004a0b04  825c       ldrb     r2, [r0, r2]
004a0b06  12f0c002   ands     r2, r2, #0xc0
004a0b0a  802a       cmp      r2, #0x80
004a0b0c  01d0       beq      #0x4a0b12
004a0b0e  0020       movs     r0, #0
004a0b10  2ee0       b        #0x4a0b70
004a0b12  0a68       ldr      r2, [r1]
004a0b14  825c       ldrb     r2, [r0, r2]
004a0b16  12f03f02   ands     r2, r2, #0x3f
004a0b1a  13eb0233   adds.w   r3, r3, r2, lsl #12
004a0b1e  0a68       ldr      r2, [r1]
004a0b20  521c       adds     r2, r2, #1
004a0b22  0a60       str      r2, [r1]
004a0b24  0a68       ldr      r2, [r1]
004a0b26  825c       ldrb     r2, [r0, r2]
004a0b28  12f0c002   ands     r2, r2, #0xc0
004a0b2c  802a       cmp      r2, #0x80
004a0b2e  01d0       beq      #0x4a0b34
004a0b30  0020       movs     r0, #0
004a0b32  1de0       b        #0x4a0b70
004a0b34  0a68       ldr      r2, [r1]
004a0b36  825c       ldrb     r2, [r0, r2]
004a0b38  12f03f02   ands     r2, r2, #0x3f
004a0b3c  13eb8213   adds.w   r3, r3, r2, lsl #6
004a0b40  0a68       ldr      r2, [r1]
004a0b42  521c       adds     r2, r2, #1
004a0b44  0a60       str      r2, [r1]
004a0b46  0a68       ldr      r2, [r1]
