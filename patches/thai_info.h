/* Firmware identity and an on-glasses self-test in the settings READ reply.

   Stock and Thai 2.5.0.14 report the same version, so the reply gains two
   protobuf fields far above the stock message's (1..19). Stock decoders and
   the official app skip unknown fields.

     field 100 (string): "g2-thai/<revision>". The revision is bumped whenever
       anything a tool can observe changes. g2flash uses the same field with a
       "Faceclaw/<n>" prefix, so tools can tell the two apart.
     field 120 (bytes): 'T' 'H' version, self-test bits, chains with Thai,
       chains present, then two reserved zero bytes.

   The settings responder sends only from the right temple, after building the
   reply in its own 256-byte static buffer. The patch retargets that one BL
   here. The reply is extended only in that exact buffer, only for sid 0x09,
   and only when both fields fit. Otherwise the stock reply goes out
   unchanged. */

#define G2THAI_REVISION "g2-thai/1"
#define THAI_INFO_REVISION_FIELD_KEY0 0xA2u /* field 100, wire type 2 */
#define THAI_INFO_REVISION_FIELD_KEY1 0x06u
#define THAI_INFO_STATUS_FIELD_KEY0 0xC2u   /* field 120, wire type 2 */
#define THAI_INFO_STATUS_FIELD_KEY1 0x07u
#define THAI_INFO_STATUS_BYTES 8u
#define THAI_INFO_SETTINGS_SID 9

#define THAI_SELFTEST_GLYPH 0x01u
#define THAI_SELFTEST_SHAPING 0x02u
#define THAI_SELFTEST_BREAK 0x04u
#define THAI_SELFTEST_CJK 0x08u
#define THAI_SELFTEST_DECODER 0x10u

typedef int (*stock_settings_send_fn)(int type, int sid, uint8_t *buffer, uint32_t length);

/* Walk a stock fallback chain the way thai_lookup_covered does: bounded depth,
   reading only each node's fallback word. */
static const uint32_t *thai_attached_font(const uint32_t *node) {
    for(uint32_t depth = 0; node && depth < 12u; depth++) {
        if(is_thai_font(node)) return node;
        node = (const uint32_t *)(uintptr_t)node[7];
    }
    return 0;
}

static uint32_t thai_selftest(const uint32_t *font) {
    uint32_t bits = 0;
    uint32_t descriptor[GLYPH_DSC_SIZE / 4u];
    if(thai_get_glyph_dsc(font ? font : thai_font_28, descriptor, 0x0E01u, 0u) &&
       (descriptor[1] >> 16) != 0u) bits |= THAI_SELFTEST_GLYPH;
    /* "น้ำ": the tone before SARA AM must take its raised contextual form. */
    static const char sample[] = "\xe0\xb8\x99\xe0\xb9\x89\xe0\xb8\xb3";
    if(shape_thai(sample, 0x0E49u, SARA_AM, 6u) != 0x0E49u) bits |= THAI_SELFTEST_SHAPING;
    if(!thai_word_break(0x0E32u, 0x0E23u) && thai_word_break(0x0E01u, 0x0E32u) &&
       !thai_word_break(0x0E01u, 0x0E40u)) bits |= THAI_SELFTEST_BREAK;
    if(thai_word_break(0x4E00u, 0x4E00u)) bits |= THAI_SELFTEST_CJK;
    if(stock_decoder()) bits |= THAI_SELFTEST_DECODER;
    return bits;
}

static uint32_t thai_info_append(uint8_t *buffer, uint32_t length) {
    static const char revision[] = G2THAI_REVISION;
    const uint32_t revision_bytes = sizeof(revision) - 1u;
    const uint32_t extra = 3u + revision_bytes + 3u + THAI_INFO_STATUS_BYTES;
    if(length > STOCK_SETTINGS_CAPACITY || extra > STOCK_SETTINGS_CAPACITY - length) return length;

    const uint32_t *roots[2] = {
        *(const uint32_t *const *)(uintptr_t)STOCK_FONT_ROOT_BG,
        *(const uint32_t *const *)(uintptr_t)STOCK_FONT_ROOT_FG,
    };
    uint32_t present = 0, attached = 0;
    const uint32_t *probe = 0;
    for(uint32_t index = 0; index < 2u; index++) {
        if(!roots[index]) continue;
        present++;
        const uint32_t *font = thai_attached_font(roots[index]);
        if(font) {
            attached++;
            if(!probe) probe = font;
        }
    }

    uint8_t *out = buffer + length;
    *out++ = THAI_INFO_REVISION_FIELD_KEY0;
    *out++ = THAI_INFO_REVISION_FIELD_KEY1;
    *out++ = (uint8_t)revision_bytes;
    for(uint32_t index = 0; index < revision_bytes; index++) *out++ = (uint8_t)revision[index];
    *out++ = THAI_INFO_STATUS_FIELD_KEY0;
    *out++ = THAI_INFO_STATUS_FIELD_KEY1;
    *out++ = THAI_INFO_STATUS_BYTES;
    *out++ = 'T';
    *out++ = 'H';
    *out++ = 1u;
    *out++ = (uint8_t)thai_selftest(probe);
    *out++ = (uint8_t)attached;
    *out++ = (uint8_t)present;
    *out++ = 0u;
    *out++ = 0u;
    return length + extra;
}

__attribute__((used, noinline))
int thai_settings_send(int type, int sid, uint8_t *buffer, uint32_t length) {
    stock_settings_send_fn send = (stock_settings_send_fn)(uintptr_t)STOCK_SETTINGS_SEND_THUMB;
    if(sid == THAI_INFO_SETTINGS_SID && (uintptr_t)buffer == STOCK_SETTINGS_BUFFER) {
        length = thai_info_append(buffer, length);
    }
    return send(type, sid, buffer, length);
}
