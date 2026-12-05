/* Stock text dispatch and the optional A1 UTF-8 path. */
/* The stock letter helper loads its UTF-8 decoder through the double pointer
   at 0x004A0C64 (slot address, then function pointer) so it always matches
   the firmware's active text encoder. Calling any hardcoded entry instead
   breaks that contract: the old 2.2.9.22 helper at 0x00491E24 dereferences its offset
   argument unconditionally and faults when the lookahead pass passes NULL,
   which is exactly how the stock helper invokes its decoder. */
#define STOCK_DECODE_SLOT_INDIRECT 0x004A0C64u
#define STOCK_UTF8_DECODE_THUMB 0x004A0A17u

typedef uint32_t (*stock_decode_fn)(const char *text, uint32_t *offset);

static stock_decode_fn stock_decoder(void) {
    uint32_t storage = read_u32((const uint8_t *)(uintptr_t)STOCK_DECODE_SLOT_INDIRECT);
    if(!storage) return 0;
    return (stock_decode_fn)(uintptr_t)read_u32((const uint8_t *)(uintptr_t)storage);
}

#ifdef THAI_A1_FAST_DECODE
/* Only the stock UTF-8 decoder has the offset rules used here. Keep partial
   and other multibyte sequences on the firmware decoder. */
static inline __attribute__((always_inline))
uint32_t decode_common_utf8(stock_decode_fn decode, const char *text, uint32_t *offset) {
    const uint8_t *p = (const uint8_t *)text + (offset ? *offset : 0u);
    uint32_t lead = p[0];
    if(lead < 0x80u) {
        if(lead && offset) ++*offset;
        return lead;
    }
    if(lead == 0xE0u) {
        uint32_t middle = p[1] - 0xB8u;
        if(middle <= 1u) {
            uint32_t tail = p[2] - 0x80u;
            if(tail < 64u) {
                if(offset) *offset += 3u;
                return 0x0E00u + (middle << 6) + tail;
            }
        }
    }
    return decode(text, offset);
}
#endif

__attribute__((used, noinline))
void thai_text_encoded_letter_next_2(const char *text, uint32_t *letter,
                                     uint32_t *letter_next, uint32_t *offset) {
    stock_decode_fn decode = stock_decoder();
    uint32_t local_offset = 0;
    uint32_t *active_offset = offset ? offset : &local_offset;
    uint32_t current = 0;
    uint32_t next = 0;
#ifdef THAI_A1_FAST_DECODE
    if(text && (uintptr_t)decode == STOCK_UTF8_DECODE_THUMB) {
        current = decode_common_utf8(decode, text, active_offset);
        if(current) next = decode_common_utf8(decode, text + *active_offset, 0);
    } else
#endif
    {
        if(decode) current = decode(text, active_offset);
        if(decode && current) next = decode(text + *active_offset, 0);
    }
    current = shape_thai(text, current, next, *active_offset);
    *letter = current;
    *letter_next = next;
}
