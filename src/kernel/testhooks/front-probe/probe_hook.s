@ TEST ONLY. Start of Aria's SoftResetCheck (vanilla 0x08000950), once per frame: the four displaced instructions
@ (push {r4, lr} / movs r4, #0 / ldr r0, =<EWRAM base pointer> / ldr r2, [r0]) are re-done around a call of
@ fprobe_aria_step(), then execution resumes at 0x08000958. As in testhooks/save-probe/probe_hook.s.
    .syntax unified
    .thumb
    .section .text.test_front_probe_aria, "ax", %progbits
    .global fprobe_aria_softreset_hook
    .type fprobe_aria_softreset_hook, %function
    .thumb_func
fprobe_aria_softreset_hook:
    push    {r4, lr}                    @ displaced
    ldr     r3, =fprobe_aria_step
    bl      2f                          @ C call via r3 (r4 is kept by the callee)
    movs    r4, #0                      @ displaced
    ldr     r0, =fp_aria_ewram_data_ptr @ displaced (translated Aria address)
    ldr     r2, [r0]                    @ displaced
    ldr     r3, =fp_aria_softresetcheck_resume
    bx      r3
2:
    bx      r3
    .pool
    .size fprobe_aria_softreset_hook, . - fprobe_aria_softreset_hook
