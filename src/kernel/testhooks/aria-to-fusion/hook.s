@ TEST ONLY. Runs at the start of Aria's SoftResetCheck (vanilla 0x08000950, cvaos src/main.c), which AgbMain calls
@ once per frame. patches.json writes a long jump (through r3) over its first 8 bytes:
@     push {r4, lr} / movs r4, #0 / ldr r0, =<EWRAM base pointer> / ldr r2, [r0]
@ Those four instructions are re-done here, then execution resumes at 0x08000958 (r3 is free there: the next
@ instructions overwrite it). Before that, once the frame counter reaches AOF_TEST_HANDOVER_FRAME, the hook hands
@ over to Fusion's normal boot. This file is also the worked example of a displaced-instruction hook in assembly.

    .syntax unified
    .thumb
    .include "kernel.inc"

.ifndef AOF_TEST_HANDOVER_FRAME
    .equ AOF_TEST_HANDOVER_FRAME, 120
.endif

    .section .text.test_aria, "ax", %progbits
    .global test_aria_softreset_hook
    .type test_aria_softreset_hook, %function
    .thumb_func
test_aria_softreset_hook:
    push    {r4, lr}                    @ displaced
    movs    r4, #0                      @ displaced
    ldr     r0, =aria_frame_counter
    ldr     r0, [r0]
    ldr     r1, =AOF_TEST_HANDOVER_FRAME
    cmp     r0, r1
    blo     1f
    movs    r0, #0                      @ arrival: Fusion, local 0 (normal boot)
    ldr     r3, =kernel_handover
    bx      r3                          @ never returns
1:
    ldr     r0, =aria_ewram_data_ptr    @ displaced (the build translates the Aria address)
    ldr     r2, [r0]                    @ displaced
    ldr     r3, =aria_softresetcheck_resume
    bx      r3
    .pool
    .size test_aria_softreset_hook, . - test_aria_softreset_hook
