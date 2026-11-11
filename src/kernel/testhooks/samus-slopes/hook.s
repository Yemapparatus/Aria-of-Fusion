@ TEST ONLY (samus-slopes, copied from samus-proto). Start of Aria's SoftResetCheck (vanilla 0x08000950), once per frame: the four displaced instructions
@ (push {r4, lr} / movs r4, #0 / ldr r0, =<EWRAM base pointer> / ldr r2, [r0]) are re-done around a call of
@ sslp_aria_step(), then execution resumes at 0x08000958. As in testhooks/front-probe/probe_hook.s.
    .syntax unified
    .thumb
    .section .text.test_samus_slopes_aria, "ax", %progbits
    .global sslp_aria_softreset_hook
    .type sslp_aria_softreset_hook, %function
    .thumb_func
sslp_aria_softreset_hook:
    push    {r4, lr}                    @ displaced
    ldr     r3, =sslp_aria_step
    bl      2f                          @ C call via r3 (r4 is kept by the callee)
    movs    r4, #0                      @ displaced
    ldr     r0, =sslp_aria_ewram_data_ptr @ displaced (translated Aria address)
    ldr     r2, [r0]                    @ displaced
    ldr     r3, =sslp_aria_softresetcheck_resume
    bx      r3
2:
    bx      r3
    .pool
    .size sslp_aria_softreset_hook, . - sslp_aria_softreset_hook
