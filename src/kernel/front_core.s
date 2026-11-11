@ front_core.s - frame pacing for the kernel's front end (Thumb; docs/design/m1-front-end.md).
@
@ void kfront_wait_vblank(void): wait for the start of the next VBlank without an interrupt handler. The front end
@ runs with IME = 0 and CPSR.I set (kernel_front_entry), so no interrupt is ever taken; BIOS Halt (SWI 2) still
@ resumes as soon as IE AND IF != 0 (GBATEK; the hand-over's sync uses the same rule with the VCount request). The
@ VBlank request is enabled in DISPSTAT, a stale request is acknowledged first, and the new one afterwards.
@ Uses r0-r2 (AAPCS scratch).

    .syntax unified
    .thumb
    .section .text.kernel_front_core, "ax", %progbits
    .global kfront_wait_vblank
    .type kfront_wait_vblank, %function
    .thumb_func
kfront_wait_vblank:
    ldr     r1, =0x04000000
    movs    r0, #0x08
    strh    r0, [r1, #0x04]             @ DISPSTAT: VBlank IRQ request enabled (nothing else)
    ldr     r2, =0x04000200
    movs    r0, #0x01
    strh    r0, [r2, #0x02]             @ IF: acknowledge a stale VBlank request
    strh    r0, [r2, #0x00]             @ IE = VBlank (IME stays 0)
    swi     0x02                        @ BIOS Halt until IE AND IF != 0
    movs    r0, #0x01
    strh    r0, [r2, #0x02]             @ IF: acknowledge it
    bx      lr
    .pool
    .size kfront_wait_vblank, . - kfront_wait_vblank
