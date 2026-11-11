@ save_core.s - the save layer's byte loops (Thumb). Used by save.c; see docs/design/m1-shared-save.md.
@
@ Every store to the save chip in a save-layer image happens at one of the five labelled `strb` instructions below.
@ The labels are global so the build lists them in combined.json (kernel_symbols) and the save-chip tracer can tell
@ the writers apart by PC alone:
@     ksram_store_kernel        the kernel's own rows (directory)
@     ksram_store_fusion        Fusion's rows, on Fusion's behalf (the F1 firewall)
@     ksram_store_aria          Aria's rows, on Aria's behalf (A1 write, A4 magic)
@     ksram_store_aria_fill     Aria's rows, on Aria's behalf (A4 zero fill)
@     ksram_store_copy          the kernel's checkpoint copies between a game's committed and live slots, in that
@                               game's rows (writer "kernel-copy"; docs/design/m1-front-end.md)
@ The write loops run from ROM, as both games' own write loops do. Each sets the save-chip wait field of WAITCNT
@ (bits 0-1) to 8 cycles first, keeping the other bits, exactly as Nintendo's libraries do, and stores bytes only.
@
@ Reads of the chip never run from ROM: ksram_read_tmpl .. ksram_read_tmpl_end is a position-independent loop that
@ save.c copies to the stack and calls there (Nintendo's libraries do the same; both games read the chip only from
@ RAM copies of their read loops).
@
@ All routines: r0-r2 arguments, r3 scratch; r4 is saved where used. AAPCS-compatible leaf routines.

    .syntax unified
    .thumb
    .section .text.kernel_save_core, "ax", %progbits

    .equ REG_WAITCNT, 0x04000204

@ WAIT_SRAM: WAITCNT bits 0-1 := 3 (8-cycle save-chip access), other bits kept. Uses r3 and r4 (r4 pushed).
.macro WAIT_SRAM
    push    {r4}
    ldr     r3, =REG_WAITCNT
    ldrh    r4, [r3]
    lsrs    r4, r4, #2
    lsls    r4, r4, #2
    adds    r4, r4, #3
    strh    r4, [r3]
    pop     {r4}
.endm

@ COPY_LOOP label: copy r2 bytes from r0 to r1 (r2 may be 0); the strb is at `label`.
.macro COPY_LOOP label
    WAIT_SRAM
    cmp     r2, #0
    beq     2f
1:
    ldrb    r3, [r0]
    .global \label
\label:
    strb    r3, [r1]
    adds    r0, r0, #1
    adds    r1, r1, #1
    subs    r2, r2, #1
    bne     1b
2:
    bx      lr
.endm

@ void ksram_kernel_copy(const u8 *src, volatile u8 *chip_dst, u32 n)
    .global ksram_kernel_copy
    .type ksram_kernel_copy, %function
    .thumb_func
ksram_kernel_copy:
    COPY_LOOP ksram_store_kernel
    .size ksram_kernel_copy, . - ksram_kernel_copy

@ void ksram_fusion_copy(const u8 *src, volatile u8 *chip_dst, u32 n)
    .global ksram_fusion_copy
    .type ksram_fusion_copy, %function
    .thumb_func
ksram_fusion_copy:
    COPY_LOOP ksram_store_fusion
    .size ksram_fusion_copy, . - ksram_fusion_copy

@ void ksram_aria_copy(const u8 *src, volatile u8 *chip_dst, u32 n)
    .global ksram_aria_copy
    .type ksram_aria_copy, %function
    .thumb_func
ksram_aria_copy:
    COPY_LOOP ksram_store_aria
    .size ksram_aria_copy, . - ksram_aria_copy

@ void ksram_copy_store(const u8 *src, volatile u8 *chip_dst, u32 n): the checkpoint copies (save.c ksave_copy_slot)
    .global ksram_copy_store
    .type ksram_copy_store, %function
    .thumb_func
ksram_copy_store:
    COPY_LOOP ksram_store_copy
    .size ksram_copy_store, . - ksram_copy_store

@ void ksram_aria_fill(volatile u8 *chip_dst, u32 value, u32 n)
    .global ksram_aria_fill
    .type ksram_aria_fill, %function
    .thumb_func
ksram_aria_fill:
    WAIT_SRAM
    cmp     r2, #0
    beq     2f
1:
    .global ksram_store_aria_fill
ksram_store_aria_fill:
    strb    r1, [r0]
    adds    r0, r0, #1
    subs    r2, r2, #1
    bne     1b
2:
    bx      lr
    .size ksram_aria_fill, . - ksram_aria_fill

@ void ksram_wait_sram(void): only the WAITCNT setting (before a RAM read loop runs).
    .global ksram_wait_sram
    .type ksram_wait_sram, %function
    .thumb_func
ksram_wait_sram:
    WAIT_SRAM
    bx      lr
    .size ksram_wait_sram, . - ksram_wait_sram

    .pool

@ The RAM read loop template: void (const volatile u8 *chip_src, u8 *dst, u32 n). Copied as halfwords and called
@ at its copy (Thumb, bit 0 set). Plain labels, not function symbols: C takes their even addresses as data.
    .balign 2
    .global ksram_read_tmpl
    .global ksram_read_tmpl_end
ksram_read_tmpl:
    cmp     r2, #0
    beq     2f
1:
    ldrb    r3, [r0]
    strb    r3, [r1]
    adds    r0, r0, #1
    adds    r1, r1, #1
    subs    r2, r2, #1
    bne     1b
2:
    bx      lr
ksram_read_tmpl_end:
