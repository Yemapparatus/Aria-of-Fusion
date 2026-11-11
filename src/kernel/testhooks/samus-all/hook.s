@ TEST ONLY. Start of Aria's SoftResetCheck (vanilla 0x08000950), once per frame: the four displaced instructions
@ (push {r4, lr} / movs r4, #0 / ldr r0, =<EWRAM base pointer> / ldr r2, [r0]) are re-done around a call of
@ sall_aria_draw(), then execution resumes at 0x08000958. As in testhooks/front-probe/probe_hook.s.
    .syntax unified
    .thumb
    .section .text.test_samus_all_aria, "ax", %progbits
    .global sall_aria_softreset_hook
    .type sall_aria_softreset_hook, %function
    .thumb_func
sall_aria_softreset_hook:
    push    {r4, lr}                    @ displaced
    ldr     r3, =sall_aria_draw
    bl      2f                          @ C call via r3 (r4 is kept by the callee)
    movs    r4, #0                      @ displaced
    ldr     r0, =sall_aria_ewram_data_ptr @ displaced (translated Aria address)
    ldr     r2, [r0]                    @ displaced
    ldr     r3, =sall_aria_softresetcheck_resume
    bx      r3
2:
    bx      r3
    .pool
    .size sall_aria_softreset_hook, . - sall_aria_softreset_hook

@ Fusion's SoundPlay / SoundStop gates (patches.json). Inside Samus's swap in Aria the unit writes SALL_MAGIC to EWRAM
@ 0x0203B0BC (CTL+0xBC) and clears it before swapping back; there Fusion's sound state is absent, so the call returns.
@ Otherwise the displaced instructions are re-done (pool words read from their ROM addresses, so no ROM bytes here)
@ and the function resumes. ASSUMED: when Fusion runs as its own engine its EWRAM word at 0x0203B0BC never holds the
@ magic by chance (a 1 in 2^32 coincidence; the unit never leaves it set outside the swap).
    .equ SALL_MAGIC_ADDR, 0x0203B0BC
    .global sall_soundplay_gate
    .type sall_soundplay_gate, %function
    .thumb_func
sall_soundplay_gate:
    ldr     r3, =SALL_MAGIC_ADDR
    ldr     r3, [r3]
    ldr     r2, =0x53414D55             @ "UMAS"
    cmp     r3, r2
    bne     1f
    bx      lr                          @ inside her swap: no Fusion sound
1:  push    {lr}                        @ displaced
    lsls    r0, r0, #16                 @ displaced
    ldr     r3, =sall_fusion_soundplay_lit0
    ldr     r3, [r3]                    @ displaced (ldr r3, [pc, #28])
    ldr     r1, =sall_fusion_soundplay_lit1
    ldr     r1, [r1]                    @ displaced (ldr r1, [pc, #32])
    ldr     r2, =sall_fusion_soundplay_resume
    bx      r2                          @ r2 is not live at 0x08002714
    .pool
    .size sall_soundplay_gate, . - sall_soundplay_gate

    .global sall_soundstop_gate
    .type sall_soundstop_gate, %function
    .thumb_func
sall_soundstop_gate:
    ldr     r3, =SALL_MAGIC_ADDR
    ldr     r3, [r3]
    ldr     r2, =0x53414D55
    cmp     r3, r2
    bne     1f
    bx      lr
1:  push    {lr}                        @ displaced
    lsls    r0, r0, #16                 @ displaced
    ldr     r2, =sall_fusion_soundstop_lit0
    ldr     r2, [r2]                    @ displaced (ldr r2, [pc, #44])
    ldr     r1, =sall_fusion_soundstop_lit1
    ldr     r1, [r1]                    @ displaced (ldr r1, [pc, #48])
    ldr     r3, =sall_fusion_soundstop_resume
    bx      r3                          @ r3 is written at 0x08002742 before any read
    .pool
    .size sall_soundstop_gate, . - sall_soundstop_gate
