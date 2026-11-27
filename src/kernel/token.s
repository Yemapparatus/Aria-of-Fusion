@ token.s - the pending-arrival token (ARM; leaf routines that touch no stack).
@
@ The token is three bytes in the BIOS-reserved top of IWRAM (layout.json "handover"; vanilla 0x03007FF4):
@   [AOF_TOKEN+0]  check = ((lo + hi) XOR AOF_TOKEN_SALT) AND 0xFF, written last
@   [AOF_TOKEN+1]  arrival id, low byte
@   [AOF_TOKEN+2]  arrival id, high byte
@ Byte accesses only (the id is not halfword-aligned). All-zero and all-0xFF bytes are invalid by construction, and a
@ local index above the engine's arrival count (AOF_ARRIVALS_FUSION / AOF_ARRIVALS_ARIA) is rejected, except
@ AOF_LOCAL_CONTINUE (layout.json front_end.local_continue, KERNEL_LOCAL_CONTINUE): "continue from the checkpoint",
@ AOF_LOCAL_RESUME (front_end.local_resume, KERNEL_LOCAL_RESUME): "resume the one-shot suspend" (m5 39), and
@ AOF_LOCAL_RESUME_LEFT (front_end.local_resume_left, KERNEL_LOCAL_RESUME_LEFT): a swap's re-entry, facing left (R1),
@ and AOF_LOCAL_WARP (front_end.local_warp, KERNEL_LOCAL_WARP): Fusion's warp to start (R2 batch 14, lane SW).
@ Why this place survives both engines' start-up, and the emulator proof: docs/design/m1-crossing-prototype.md.
@
@ Build symbols (--defsym from tools/build_combined.py): AOF_TOKEN, AOF_TOKEN_SALT, AOF_ARRIVALS_FUSION,
@ AOF_ARRIVALS_ARIA.  Register use: r0-r3 and r12 only, so Thumb callers keep r4-r11.

    .syntax unified
    .arm
    .section .text.kernel_token, "ax", %progbits

@ TOKEN_PEEK: r0 = pending arrival id, or 0xFFFF if none is valid. Uses r1-r3.
.macro TOKEN_PEEK
    ldr     r3, =AOF_TOKEN
    ldrb    r1, [r3, #1]
    ldrb    r2, [r3, #2]
    orr     r0, r1, r2, lsl #8
    add     r1, r1, r2
    eor     r1, r1, #AOF_TOKEN_SALT
    and     r1, r1, #0xFF
    ldrb    r2, [r3]
    cmp     r1, r2
    bne     98f
    bic     r2, r0, #0x8000             @ local index
    tst     r0, #0x8000
    ldreq   r1, =AOF_ARRIVALS_FUSION
    ldrne   r1, =AOF_ARRIVALS_ARIA
    cmp     r2, r1
    bls     99f                         @ local <= count: valid
    ldr     r1, =AOF_LOCAL_CONTINUE
    cmp     r2, r1
    beq     99f                         @ continue from the checkpoint: valid
    ldr     r1, =AOF_LOCAL_RESUME
    cmp     r2, r1
    beq     99f                         @ resume a one-shot suspend (m5 39): valid
    ldr     r1, =AOF_LOCAL_RESUME_LEFT
    cmp     r2, r1
    beq     99f                         @ (R1, lane S) a swap's re-entry, the hero facing left: valid
    ldr     r1, =AOF_LOCAL_WARP
    cmp     r2, r1
    beq     99f                         @ (R2 batch 14, lane SW) Fusion's warp to start: valid
98:
    ldr     r0, =0xFFFF
99:
.endm

    .global kernel_peek_arrival
    .type kernel_peek_arrival, %function
kernel_peek_arrival:
    TOKEN_PEEK
    bx      lr
    .size kernel_peek_arrival, . - kernel_peek_arrival

    .global kernel_take_arrival
    .type kernel_take_arrival, %function
kernel_take_arrival:                    @ r0 = engine (0 Fusion, 1 Aria)
    mov     r12, r0
    TOKEN_PEEK
    ldr     r1, =0xFFFF
    cmp     r0, r1
    bxeq    lr                          @ nothing pending
    cmp     r12, r0, lsr #15
    movne   r0, r1                      @ pending, but for the other engine: leave it, report none
    bxne    lr
    bic     r0, r0, #0x8000
    mov     r1, #0
    strb    r1, [r3]                    @ check byte first: the token is invalid from here on
    strb    r1, [r3, #1]
    strb    r1, [r3, #2]
    bx      lr
    .size kernel_take_arrival, . - kernel_take_arrival

    .global kernel_clear_arrival
    .type kernel_clear_arrival, %function
kernel_clear_arrival:
    ldr     r3, =AOF_TOKEN
    mov     r1, #0
    strb    r1, [r3]
    strb    r1, [r3, #1]
    strb    r1, [r3, #2]
    bx      lr
    .size kernel_clear_arrival, . - kernel_clear_arrival

@ kernel_token_write: r0 = arrival id (u16). Kernel-internal (the hand-over and the cold boot write the token).
    .global kernel_token_write
    .type kernel_token_write, %function
kernel_token_write:
    ldr     r3, =AOF_TOKEN
    and     r1, r0, #0xFF
    mov     r2, r0, lsr #8
    and     r2, r2, #0xFF
    strb    r1, [r3, #1]
    strb    r2, [r3, #2]
    add     r1, r1, r2
    eor     r1, r1, #AOF_TOKEN_SALT
    and     r1, r1, #0xFF
    strb    r1, [r3]                    @ check byte last
    bx      lr
    .size kernel_token_write, . - kernel_token_write

    .ltorg
