@ TEST ONLY. Start of Aria's SoftResetCheck (vanilla 0x08000950), once per frame: the four displaced instructions
@ (push {r4, lr} / movs r4, #0 / ldr r0, =<EWRAM base pointer> / ldr r2, [r0]) are re-done around a call of
@ probe_aria_step(frame counter), then execution resumes at 0x08000958. As in testhooks/aria-to-fusion/hook.s.
    .syntax unified
    .thumb
    .section .text.test_probe_aria, "ax", %progbits
    .global probe_aria_softreset_hook
    .type probe_aria_softreset_hook, %function
    .thumb_func
probe_aria_softreset_hook:
    push    {r4, lr}                    @ displaced
    ldr     r0, =aria_frame_counter
    ldr     r0, [r0]
    ldr     r3, =probe_aria_step
    bl      2f                          @ C call via r3 (r4 is kept by the callee)
    movs    r4, #0                      @ displaced
    ldr     r0, =aria_ewram_data_ptr_probe  @ displaced (translated Aria address)
    ldr     r2, [r0]                    @ displaced
    ldr     r3, =aria_softresetcheck_resume
    bx      r3
2:
    bx      r3
    .pool
    .size probe_aria_softreset_hook, . - probe_aria_softreset_hook
