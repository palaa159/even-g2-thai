/* All codecs preserve full-resolution A1 pixels and write caller-owned A8. */
static void expand_nibble(uint8_t *target, uint32_t nibble, uint32_t width) {
    static const uint32_t a8[] = {
        0x00000000u, 0xff000000u, 0x00ff0000u, 0xffff0000u,
        0x0000ff00u, 0xff00ff00u, 0x00ffff00u, 0xffffff00u,
        0x000000ffu, 0xff0000ffu, 0x00ff00ffu, 0xffff00ffu,
        0x0000ffffu, 0xff00ffffu, 0x00ffffffu, 0xffffffffu,
    };
    uint32_t pixels = a8[nibble];
    if(width == 4u && ((uintptr_t)target & 3u) == 0u) {
        *(alias_u32_t *)(uintptr_t)target = pixels;
        return;
    }
    for(uint32_t x = 0; x < width; ++x) {
        target[x] = (uint8_t)pixels;
        pixels >>= 8;
    }
}

static int decode_a1(const uint8_t *font_data, const thai_glyph_t *glyph,
                     uint8_t *target, uint16_t stride) {
    const uint8_t *source = font_data + glyph->bitmap_offset;
    uint32_t codec = *source++;
    if(codec == 3u) {
        const uint8_t *palette = font_data + read_u16(font_data + 22);
        uint32_t count = read_u16(palette);
        if(!count || count > 256u) return 0;
        palette += 2;
        uint32_t rows = ((uint32_t)glyph->box_h + 1u) / 2u;
        uint32_t total = (((uint32_t)glyph->box_w + 3u) / 4u) * rows;
        uint32_t cursor = 0, last = 0, have_last = 0, left = 0, top = 0;
        while(cursor < total) {
            uint32_t token = *source++, repeat = 1, tile;
            if(token >= 0xF0u) {
                if(!have_last) return 0;
                repeat = (token & 15u) + 1u;
                tile = last;
            }
            else {
                if(token >= 128u) {
                    if(token != 128u) return 0;
                    token = *source++;
                }
                if(token >= count) return 0;
                last = tile = palette[token];
                have_last = 1;
            }
            if(repeat > total - cursor) return 0;
            while(repeat--) {
                uint32_t width = (uint32_t)glyph->box_w - left;
                if(width > 4u) width = 4u;
                uint8_t *out = target + top * stride + left;
                expand_nibble(out, tile >> 4, width);
                if(top + 1u < glyph->box_h) expand_nibble(out + stride, tile & 15u, width);
                top += 2u;
                if(top >= glyph->box_h) {
                    top = 0;
                    left += 4u;
                }
                cursor++;
            }
        }
        return 1;
    }
    uint32_t row_bytes = ((uint32_t)glyph->box_w + 7u) / 8u;
    uint32_t count = 0, bits = 0;
    const uint8_t *dictionary = 0, *indices = 0;
    if(codec == 2u) {
        count = *source++;
        if(!count || count > glyph->box_h) return 0;
        bits = count <= 2u ? 1u : count <= 4u ? 2u : count <= 16u ? 4u : 8u;
        dictionary = source;
        indices = source + count * row_bytes;
    }
    else if(codec > 1u) return 0;
    for(uint32_t y = 0; y < glyph->box_h;) {
        uint32_t repeat = 1;
        const uint8_t *row = source;
        if(codec == 1u) {
            repeat = (uint32_t)*source++ + 1u;
            if(repeat > glyph->box_h - y) return 0;
            row = source;
        }
        else if(codec == 2u) {
            uint32_t bit = y * bits;
            uint32_t index = (indices[bit / 8u] >> (8u - bits - bit % 8u)) & ((1u << bits) - 1u);
            if(index >= count) return 0;
            row = dictionary + index * row_bytes;
        }
        uint8_t *out = target + y * stride;
        for(uint32_t x = 0; x < glyph->box_w; x++) {
            out[x] = (row[x / 8u] & (0x80u >> (x & 7u))) ? 255u : 0u;
        }
        if(codec != 2u) source += row_bytes;
        for(uint32_t i = 1; i < repeat; i++) copy_bytes(out + i * stride, out, glyph->box_w);
        y += repeat;
    }
    return 1;
}
