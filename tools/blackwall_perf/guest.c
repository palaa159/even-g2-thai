#include <stdint.h>
#include <stddef.h>

typedef uint32_t Word;

typedef struct {
    Word font;
    uint16_t advance, width, height;
    int16_t left, bottom;
    uint8_t format, flags;
    Word extra1, extra2, id, entry;
} Glyph;
_Static_assert(sizeof(Glyph) == 32, "firmware glyph descriptor layout");

typedef struct {
    Word color;
    uint16_t width, height, stride, flags;
    Word capacity, pixels, unused, handlers;
} Draw;
_Static_assert(offsetof(Draw, handlers) == 24, "firmware draw buffer layout");

typedef struct {
    Word rows, columns, frames, scrolling, tight_stride;
} Config;

#define CONFIG (*(const Config *)0x20000000u)
#define FONT 0x20001000u
#define THAI 0x20005000u
#define HANDLERS 0x20001300u
#define TEXT ((const char (*)[6][128])0x20003000u)
#define METRICS ((Glyph *)0x20008000u)
#define PIXELS 0x20080000u
#define PIXEL_CAPACITY 4096u
#define STATUS (*(volatile Word *)0x20002ff0u)

#define TEXT_STEP 0x004a08f5u
#define LOOKUP 0x0050d4a5u
#define BITMAP 0x0050d3f7u
#define RELEASE 0x0050d449u

/* Keep call boundaries the same across the profiling and observer-free runs. */
__attribute__((naked, noinline))
Word invoke(Word function, Word a, Word b, Word c, Word d) {
    __asm__ volatile (
        "push {r4, lr}\n"
        "mov r4, r0\n"
        "mov r0, r1\n"
        "mov r1, r2\n"
        "mov r2, r3\n"
        "ldr r3, [sp, #8]\n"
        "blx r4\n"
        "pop {r4, pc}\n"
    );
}

__attribute__((noinline)) void mark(Word phase) {
    __asm__ volatile ("nop" : : "r"(phase) : "memory");
}

Word row_stride(Word width, Word format) {
    (void)format;
    return width;
}

__attribute__((noinline)) void flush_buffer(void *buffer, void *area) {
    (void)buffer;
    (void)area;
    __asm__ volatile ("nop" : : : "memory");
}

int text_pass(Word frame, int paint) {
    for (Word row = 0; row < CONFIG.rows; ++row) {
        Word offset = 0;
        const char *text = TEXT[CONFIG.scrolling ? frame : 0][row];
        for (Word col = 0; col < CONFIG.columns; ++col) {
            Word index = row * CONFIG.columns + col;
            Word letter, next;
            Glyph *glyph = &METRICS[index];
            invoke(TEXT_STEP, (Word)text, (Word)&letter, (Word)&next, (Word)&offset);
            if (!letter || !invoke(LOOKUP, FONT, (Word)glyph, letter, next) ||
                !glyph->width || !glyph->height || glyph->width > 63u || glyph->height > 63u) {
                STATUS = index + 1u;
                return 0;
            }
            if (paint) {
                if (glyph->font == THAI && glyph->format == 1u) {
                    glyph->extra2 |= 1u;
                    Word bitmap = invoke(BITMAP, (Word)glyph, 0, 0, 0);
                    glyph->extra2 &= ~1u;
                    if (!bitmap) {
                        STATUS = index + 1001u;
                        return 0;
                    }
                    *(Word *)(PIXELS + index * PIXEL_CAPACITY) = bitmap;
                    invoke(RELEASE, (Word)glyph, 0, 0, 0);
                    continue;
                }
                Word stride = glyph->width;
                if (glyph->font == THAI && !CONFIG.tight_stride) {
                    stride = (stride + 3u) & ~3u;
                }
                Draw draw;
                draw.color = 14u << 8;
                draw.width = glyph->width;
                draw.height = glyph->height;
                draw.stride = stride;
                draw.flags = 0;
                draw.capacity = PIXEL_CAPACITY;
                draw.pixels = PIXELS + index * PIXEL_CAPACITY;
                draw.unused = 0;
                draw.handlers = HANDLERS;
                if (invoke(BITMAP, (Word)glyph, (Word)&draw, 0, 0) != (Word)&draw) {
                    STATUS = index + 1001u;
                    return 0;
                }
                invoke(RELEASE, (Word)glyph, 0, 0, 0);
            }
        }
        if (text[offset]) {
            STATUS = row + 2001u;
            return 0;
        }
    }
    return 1;
}

__attribute__((noinline, noreturn)) void finished(void) {
    for (;;) {
        __asm__ volatile ("nop");
    }
}

void benchmark(void) {
    for (Word frame = 0; frame < CONFIG.frames; ++frame) {
        mark(frame * 3u);
        if (!text_pass(frame, 0)) finished();
        mark(frame * 3u + 1u);
        if (!text_pass(frame, 1)) finished();
        mark(frame * 3u + 2u);
    }
    STATUS = 0xbabecafeu;
    finished();
}
