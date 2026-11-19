@ The Soma unit, lane W: a heavy weapon's two hot loops as ARM code run from IWRAM (docs/design/m8-soma-weapons.md 18).
@
@ Fusion runs the cartridge without the prefetch buffer (mf init_game.c: WAITCNT 3/1, no prefetch), so the Thumb loop of
@ weapons.c turn32 cost about 24 cycles a pixel (20 scanlines for a 32 x 32 part, measured) and Claimh Solais's two
@ parts 40 of a frame's 228. These copies run from IWRAM (one cycle an instruction): about 10 cycles a pixel, the
@ texel load from EWRAM included. Both give exactly the output of their cartridge versions in weapons.c (turn32 and
@ tex_field's unpack), which stay as the fallback while the range does not hold this image (weapons.c sw_iw_ready).
@ Nothing here calls out of IWRAM. unit.json "iwram" is the range; tools/units.py links it and loads it after .text.

    .syntax unified
    .arm
    .section .iwram, "ax", %progbits
    .align 2

@ One pixel of the eight of a word: v = y >> 8, u = x >> 8, the texel at v * 64 + u ((y asr 2) AND NOT 63 is
@ (y asr 8) * 64, for negative y too), into its nibble; then the next pixel's x, y.
.macro PIX sh
    and     r9, r10, r7, asr #2
    add     r9, r9, r6, asr #8
    ldrb    r9, [r0, r9]
    .if \sh == 0
    mov     r8, r9
    .else
    orr     r8, r8, r9, lsl #\sh
    .endif
    add     r6, r6, r2
    add     r7, r7, r4
.endm

@ void sw_turn_iw(const u8 *tex, u32 *buf, s32 pa, s32 pb, s32 pc, s32 pd): weapons.c turn32, the same words in the
@ same places. tex: the part's top-left texel in its field (rows 64 bytes apart, a transparent border of 8 around);
@ buf: the buffer's column for band 0 (rows 0-15 at columns +0..3, rows 16-31 at +4..7, tiles of 8 words, the second
@ tile row 16 tiles on). Screen pixel (i, j) of the 32 x 32 box shows texel ((pa (i - 16) + pb (j - 16)) >> 8) + 16,
@ likewise with pc, pd: x starts each row at -16 pa + (j - 16) pb + 16 << 8 and steps by pa, y the same with pc, pd.
    .global sw_turn_iw
    .type sw_turn_iw, %function
sw_turn_iw:
    push    {r4-r11, lr}
    ldr     r4, [sp, #36]           @ pc
    ldr     r5, [sp, #40]           @ pd
    add     r12, r2, r3
    rsb     r12, r12, #256
    mov     r12, r12, lsl #4        @ row 0's x: 4096 - 16 (pa + pb)
    add     lr, r4, r5
    rsb     lr, lr, #256
    mov     lr, lr, lsl #4          @ row 0's y: 4096 - 16 (pc + pd)
    push    {r3, r5}                @ pb, pd: the steps from row to row, at [sp]
    mvn     r10, #63                @ NOT 63
    mov     r11, #0                 @ j
1:  and     r3, r11, #8             @ the row's first word: (j AND 8) x 16 + (j AND 16) x 2 + (j AND 7) words on
    mov     r3, r3, lsl #6
    and     r9, r11, #16
    add     r3, r3, r9, lsl #3
    and     r9, r11, #7
    add     r3, r3, r9, lsl #2
    add     r3, r1, r3
    mov     r6, r12
    mov     r7, lr
    mov     r5, #4                  @ four words a row, 8 words (one tile) apart
2:  PIX 0
    PIX 4
    PIX 8
    PIX 12
    PIX 16
    PIX 20
    PIX 24
    PIX 28
    str     r8, [r3], #32
    subs    r5, r5, #1
    bne     2b
    ldm     sp, {r8, r9}
    add     r12, r12, r8
    add     lr, lr, r9
    add     r11, r11, #1
    cmp     r11, #32
    bne     1b
    add     sp, sp, #8
    pop     {r4-r11, lr}
    bx      lr
    .size sw_turn_iw, . - sw_turn_iw

@ void sw_unpack_iw(const u8 *sheet, u32 txty, u8 *out): tex_field's unpack, a 32 x 32 part of a 4 bpp sheet (16
@ tiles a row, rows of tiles 0x200 bytes apart) at sheet pixel tx = txty AND 0xFF (a multiple of 8), ty = txty >> 8,
@ into one byte a pixel, rows 64 bytes apart. A word of a tile row holds pixels 0-7 as nibbles, low nibble first:
@ lo = w AND 0x0F0F0F0F holds pixels 0, 2, 4, 6 a byte each, hi = (w >> 4) AND 0x0F0F0F0F pixels 1, 3, 5, 7; the two
@ out words are lo's and hi's halves interleaved byte by byte.
    .global sw_unpack_iw
    .type sw_unpack_iw, %function
sw_unpack_iw:
    push    {r4-r11, lr}
    and     r3, r1, #0xF8
    add     r0, r0, r3, lsl #2      @ + (tx >> 3) x 32
    mov     r1, r1, lsr #8          @ the sheet row: ty, then + 1 a row
    ldr     r6, =0x0F0F0F0F
    ldr     r11, =0x00FF00FF
    mov     r12, #32                @ rows
1:  mov     r4, r1, lsr #3
    add     r4, r0, r4, lsl #9      @ + (row >> 3) x 0x200
    and     r5, r1, #7
    add     r4, r4, r5, lsl #2      @ + (row AND 7) x 4
    mov     r5, #4                  @ four tiles a row
2:  ldr     r3, [r4], #32
    and     r7, r6, r3              @ lo
    and     r8, r6, r3, lsr #4      @ hi
    mov     r9, r7, lsl #16         @ pixels 0-3: (lo, hi) AND 0xFFFF spread to bytes 0 and 2, hi's moved up a byte
    mov     r9, r9, lsr #16
    orr     r9, r9, r9, lsl #8
    and     r9, r9, r11
    mov     r10, r8, lsl #16
    mov     r10, r10, lsr #16
    orr     r10, r10, r10, lsl #8
    and     r10, r10, r11
    orr     r9, r9, r10, lsl #8
    str     r9, [r2], #4
    mov     r9, r7, lsr #16         @ pixels 4-7: the high halves the same way
    orr     r9, r9, r9, lsl #8
    and     r9, r9, r11
    mov     r10, r8, lsr #16
    orr     r10, r10, r10, lsl #8
    and     r10, r10, r11
    orr     r9, r9, r10, lsl #8
    str     r9, [r2], #4
    subs    r5, r5, #1
    bne     2b
    add     r2, r2, #32             @ the next row of the field: 64 bytes on
    add     r1, r1, #1
    subs    r12, r12, #1
    bne     1b
    pop     {r4-r11, lr}
    bx      lr
    .pool
    .size sw_unpack_iw, . - sw_unpack_iw
