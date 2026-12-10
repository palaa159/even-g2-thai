/* Cluster-safe Thai line-break opportunities.

   Stock LVGL only breaks at break characters and between CJK letters
   (lv_text_is_a_word). Thai has no spaces between words, so a Thai run is one
   long word that overflows and is cut at whatever character does not fit. That
   strands leading vowels at a line end and pushes following vowels, tone marks
   and ฯ/ๆ to the next line.

   lv_text_get_next_word asks lv_text_is_a_word(letter_next) with the current
   letter still in r11. The patch redirects that one call here. Stock answers
   first, so CJK is unchanged. Between two Thai letters a break is allowed
   unless it would separate a mark or dependent vowel from its base. There is
   no dictionary, so a syllable's final consonant can still move to the next
   line, but no vowel or mark is ever stranded. */

typedef uint32_t (*stock_is_a_word_fn)(uint32_t letter);

static int is_thai_letter(uint32_t cp) {
    return cp >= 0x0E01u && cp <= 0x0E5Bu;
}

static int no_break_before(uint32_t cp) {
    /* Combining marks, following vowels, PAIYANNOI and MAIYAMOK. */
    return is_combining_mark(cp) || cp == 0x0E2Fu || cp == 0x0E30u ||
           cp == 0x0E32u || cp == SARA_AM || cp == 0x0E45u || cp == 0x0E46u;
}

static int no_break_after(uint32_t cp) {
    /* Leading vowels SARA E .. SARA AI MAIMALAI precede their consonant.
       MAI HAN-AKAT and MAITAIKHU always take a final consonant. */
    return (cp >= 0x0E40u && cp <= 0x0E44u) || cp == 0x0E31u || cp == 0x0E47u;
}

__attribute__((used, noinline))
uint32_t thai_word_break(uint32_t letter_next, uint32_t letter) {
    stock_is_a_word_fn stock = (stock_is_a_word_fn)(uintptr_t)STOCK_IS_A_WORD_THUMB;
    if(stock(letter_next) & 0xFFu) return 1u;
    return is_thai_letter(letter) && is_thai_letter(letter_next) &&
           !no_break_before(letter_next) && !no_break_after(letter);
}

/* Entered by the patched BL at the lv_text_is_a_word(letter_next) call site:
   r0 holds letter_next and r11 the current letter. */
__attribute__((used, naked, noinline))
uint32_t thai_word_break_entry(uint32_t letter_next) {
    __asm volatile(
        "mov r1, r11\n"
        "b.w thai_word_break\n");
}
