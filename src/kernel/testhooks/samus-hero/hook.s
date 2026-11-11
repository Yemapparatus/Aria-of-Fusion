@ TEST ONLY. Start of Aria's SoftResetCheck (vanilla 0x08000950), once per frame: the four displaced instructions
@ (push {r4, lr} / movs r4, #0 / ldr r0, =<EWRAM base pointer> / ldr r2, [r0]) are re-done around a call of
@ shero_aria_draw(), then execution resumes at 0x08000958. As in testhooks/front-probe/probe_hook.s.
    .syntax unified
    .thumb
    .section .text.test_samus_hero_aria, "ax", %progbits
    .global shero_aria_softreset_hook
    .type shero_aria_softreset_hook, %function
    .thumb_func
shero_aria_softreset_hook:
    push    {r4, lr}                    @ displaced
    ldr     r3, =shero_aria_draw
    bl      2f                          @ C call via r3 (r4 is kept by the callee)
    movs    r4, #0                      @ displaced
    ldr     r0, =shero_aria_ewram_data_ptr @ displaced (translated Aria address)
    ldr     r2, [r0]                    @ displaced
    ldr     r3, =shero_aria_softresetcheck_resume
    bx      r3
2:
    bx      r3
    .pool
    .size shero_aria_softreset_hook, . - shero_aria_softreset_hook
