@ front_core.s - frame pacing for the kernel's front end (Thumb; docs/design/m1-front-end.md), and since m6 the
@ interrupt handler its title music needs when that music is Fusion's (ARM; docs/design/m6-title-screen.md 6).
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

@ m6. void kfront_wait_vblank_irq(void): the same wait once kfront_irq_on has run (IME = 1, our handler installed):
@ BIOS VBlankIntrWait (SWI 5), which halts until the handler has set the VBlank bit of the BIOS IntrCheck flags
@ (0x03007FF8). Other interrupts (Fusion's DMA 2) are taken while it waits.
    .global kfront_wait_vblank_irq
    .type kfront_wait_vblank_irq, %function
    .thumb_func
kfront_wait_vblank_irq:
    ldr     r1, =0x04000000
    movs    r0, #0x08
    strh    r0, [r1, #0x04]             @ DISPSTAT: VBlank IRQ request enabled
    swi     0x05                        @ BIOS VBlankIntrWait
    bx      lr
    .pool
    .size kfront_wait_vblank_irq, . - kfront_wait_vblank_irq

@ m6. The screen's IRQ handler (ARM, entered from the BIOS's IRQ dispatch in IRQ mode on the IRQ stack 0x03007FA0).
@ Acknowledges what is pending, ORs it into the BIOS IntrCheck flags for VBlankIntrWait, and for DMA 2 calls
@ Fusion's own Dma2IntrCode (mf src/music_wrappers.c), which is what Fusion's own handler does for that request:
@ it counts the FIFO transfers and restarts both sound DMAs at the end of the PCM buffer. Uses r0-r3, r12, lr,
@ which the BIOS saved.
    .arm
    .section .text.kernel_front_irq, "ax", %progbits
    .global kfront_irq
    .type kfront_irq, %function
kfront_irq:
    mov     r3, #0x04000000
    add     r3, r3, #0x200
    ldr     r2, [r3]                    @ IE (low half), IF (high half)
    and     r0, r2, r2, lsr #16         @ pending and enabled
    strh    r0, [r3, #0x02]             @ IF: acknowledge them
    ldr     r1, =0x03007FF8
    ldrh    r2, [r1]
    orr     r2, r2, r0
    strh    r2, [r1]                    @ BIOS IntrCheck
    tst     r0, #0x0400                 @ DMA 2
    bxeq    lr
    stmfd   sp!, {lr}
    ldr     r0, =kf_fusion_dma2_intr    @ Thumb (bit 0 set by the build)
    mov     lr, pc
    bx      r0
    ldmfd   sp!, {lr}
    bx      lr
    .pool
    .size kfront_irq, . - kfront_irq

@ m6. void kfront_irq_on(u32 ie) (ARM, called from Thumb through a long call): install kfront_irq at the BIOS IRQ
@ vector 0x03007FFC, acknowledge anything stale, IE = ie, IME = 1, and clear CPSR.I (System mode, FIQ stays masked).
    .global kfront_irq_on
    .type kfront_irq_on, %function
kfront_irq_on:
    ldr     r1, =0x03007FFC
    ldr     r2, =kfront_irq
    str     r2, [r1]
    ldr     r1, =0x03007FF8
    mov     r2, #0
    strh    r2, [r1]                    @ IntrCheck: nothing yet
    mov     r3, #0x04000000
    add     r3, r3, #0x200
    ldr     r2, =0x3FFF
    strh    r2, [r3, #0x02]             @ IF: acknowledge everything stale
    strh    r0, [r3, #0x00]             @ IE
    mov     r2, #1
    strh    r2, [r3, #0x08]             @ IME
    msr     cpsr_c, #0x5F               @ System mode, IRQ enabled, FIQ masked
    bx      lr
    .pool
    .size kfront_irq_on, . - kfront_irq_on

@ m6. void kfront_irq_off(void) (ARM): back to the screen's own rule, no interrupt ever taken.
    .global kfront_irq_off
    .type kfront_irq_off, %function
kfront_irq_off:
    msr     cpsr_c, #0xDF               @ System mode, IRQ and FIQ masked
    mov     r3, #0x04000000
    add     r3, r3, #0x200
    mov     r2, #0
    strh    r2, [r3, #0x08]             @ IME = 0
    strh    r2, [r3, #0x00]             @ IE = 0
    ldr     r2, =0x3FFF
    strh    r2, [r3, #0x02]             @ IF: acknowledge everything
    bx      lr
    .pool
    .size kfront_irq_off, . - kfront_irq_off
