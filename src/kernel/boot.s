@ boot.s - kernel_boot, the first code to run in the combined image (ARM; at the kernel region base).
@
@ The cartridge entry word at 0x08000000 is patched to `b kernel_boot` by tools/build_combined.py, and the BIOS
@ (power-on, or a BIOS SoftReset such as Aria's soft-reset chord) jumps there in ARM state with fresh stacks.
@
@ Order of decisions:
@   1. Built with a cold-boot arrival (AOF_COLD_BOOT_ARRIVAL != 0xFFFF; build_combined.py --cold-boot-arrival):
@      write that token and start its engine. For demos and tests.
@   2. A valid pending token: start the engine it names (the token stays pending for that engine's entry hook).
@   3. Otherwise the v0 selector: AOF_BOOT_KEY_MASK (SELECT) held starts Aria, else Fusion.
@ Each engine is entered at its own crt0, which sets its stacks, CPU mode and IRQ vector from scratch.
@ At power-on the hardware is in its BIOS reset state, so no hand-over reset is needed here.

    .syntax unified
    .arm
    .section .text.unit_first, "ax", %progbits
    .global kernel_boot
    .type kernel_boot, %function

    .equ REG_BASE,     0x04000000
    .equ REG_KEYINPUT, 0x130            @ 16-bit, active low

kernel_boot:
.if AOF_COLD_BOOT_ARRIVAL != 0xFFFF
    ldr     r0, =AOF_COLD_BOOT_ARRIVAL
    bl      kernel_token_write
    ldr     r0, =AOF_COLD_BOOT_ARRIVAL
.else
    bl      kernel_peek_arrival         @ r0 = pending id or 0xFFFF
    ldr     r1, =0xFFFF
    cmp     r0, r1
    bne     kernel_enter_engine
    mov     r0, #REG_BASE
    add     r0, r0, #REG_KEYINPUT       @ ldrh takes an 8-bit offset only
    ldrh    r1, [r0]
    tst     r1, #AOF_BOOT_KEY_MASK      @ Z set <=> key held
    ldrne   r0, =fusion_crt0
    ldreq   r0, =aria_crt0
    bx      r0
.endif

@ kernel_enter_engine: r0 = arrival id; bit 15 picks the engine. Jumps to that engine's crt0 (ARM, bit 0 clear).
    .global kernel_enter_engine
    .type kernel_enter_engine, %function
kernel_enter_engine:
    tst     r0, #0x8000
    ldreq   r0, =fusion_crt0
    ldrne   r0, =aria_crt0
    bx      r0
    .size kernel_enter_engine, . - kernel_enter_engine

    .ltorg
    .size kernel_boot, . - kernel_boot
