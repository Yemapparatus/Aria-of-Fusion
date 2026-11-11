@ boot.s - kernel_boot, the first code to run in the combined image (ARM; at the kernel region base).
@
@ The cartridge entry word at 0x08000000 is patched to `b kernel_boot` by tools/build_combined.py, and the BIOS
@ (power-on, or a BIOS SoftReset such as Aria's soft-reset chord) jumps there in ARM state with fresh stacks.
@
@ Order of decisions:
@   1. Built with a cold-boot arrival (AOF_COLD_BOOT_ARRIVAL != 0xFFFF; build_combined.py --cold-boot-arrival):
@      the cold-boot save rule (below), then write that token and start its engine. For demos and tests.
@   2. A valid pending token: start the engine it names (the token stays pending for that engine's entry hook).
@      Nothing is done to the save chip: this continues a hand-over.
@   3. A front-end image (AOF_FRONT_END = 1: no cold-boot arrival, save layer on; the default image and the demos):
@      the kernel's new/continue screen (kernel_front_entry, handover.s; front.c). Nothing is written to the save
@      chip at power-on unless a commit was cut short by a power cut (then it is settled first).
@   4. Otherwise (built with --boot-selector, or without the save layer; tests): the cold-boot save rule, then the v0
@      selector: AOF_BOOT_KEY_MASK (SELECT) held starts Aria, else Fusion.
@ The cold-boot save rule (decision D3, docs/design/m1-shared-save.md; only with AOF_SAVE_LAYER = 1; cases 1 and 4):
@ a power-on or a BIOS soft reset starts a NEW adventure. ksave_cold_boot (save.c) settles an interrupted commit,
@ then makes file 0 a new adventure (no checkpoint, nothing committed or live) with no live copy of file 1 valid,
@ creating or repairing the directory if needed; the games' slots are not touched. A hand-over never comes through
@ here: kernel_handover enters the target's crt0 directly.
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
.if AOF_SAVE_LAYER
    @ The save work takes several scanlines before the engine starts. A power-on leaves DISPCNT at its reset value
    @ (forced blank, drawn white). Fusion's arrival hook replaces Fusion's forced blank with DISPCNT = 0 (black
    @ backdrop), so for a built-in Fusion arrival the kernel does the same first; measured in mGBA, without it rows
    @ 127-134 of the first frame stay white. Aria keeps the power-on value until its first main-loop pass (whole
    @ white frames, which the Aria checks expect at power-on), so a built-in Aria arrival leaves DISPCNT alone.
.if (AOF_COLD_BOOT_ARRIVAL & 0x8000) == 0
    mov     r0, #REG_BASE
    mov     r1, #0
    strh    r1, [r0]
.endif
    bl      ksave_boot
.endif
    ldr     r0, =AOF_COLD_BOOT_ARRIVAL
    bl      kernel_token_write
    ldr     r0, =AOF_COLD_BOOT_ARRIVAL
.else
    bl      kernel_peek_arrival         @ r0 = pending id or 0xFFFF
    ldr     r1, =0xFFFF
    cmp     r0, r1
    bne     kernel_enter_engine
.if AOF_FRONT_END
    mov     r0, #1                      @ KFRONT_POWER_ON
    b       kernel_front_entry          @ quiesce (display black at once), then the screen; never returns
.else
.if AOF_SAVE_LAYER
    bl      ksave_boot
.endif
    mov     r0, #REG_BASE
    add     r0, r0, #REG_KEYINPUT       @ ldrh takes an 8-bit offset only
    ldrh    r1, [r0]
    tst     r1, #AOF_BOOT_KEY_MASK      @ Z set <=> key held
    ldrne   r0, =fusion_crt0
    ldreq   r0, =aria_crt0
    bx      r0
.endif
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

.if AOF_SAVE_LAYER
@ ksave_boot: the cold-boot save rule, from ARM with a plain bl (r0-r3, r11, r12 clobbered). Runs the Thumb C routine
@ ksave_cold_boot on the System-mode stack at its power-on value, then puts back what a power-on leaves: the stack
@ area it may use (0x03007D00-0x03007EFF) zeroed and WAITCNT = 0, so the engine's start-up begins as from power-on.
@ Since the shared block (docs/design/m3-hero-kernel.md) ksave_cold_boot needs about 380 bytes of stack (sb_fresh,
@ seal, CRC, chip_read; measured from the disassembly), more than the 0x100 bytes zeroed before; 0x200 leaves room.
@ Both engines' System stacks cover this range (Fusion's starts at 0x03007E60, Aria's at 0x03007F00): no game data.
    .global ksave_boot
    .type ksave_boot, %function
ksave_boot:
    mov     r11, lr                     @ callee-saved in the C routine
    msr     cpsr_c, #0xDF               @ System mode, IRQ and FIQ masked (crt0 sets the modes again)
    ldr     sp, =0x03007F00             @ the BIOS power-on value of SP_sys
    ldr     r0, =ksave_cold_boot        @ Thumb: bit 0 set
    mov     lr, pc
    bx      r0                          @ returns with bx lr to the next instruction, in ARM state
    mov     r0, #0
    ldr     r1, =0x03007D00
    ldr     r2, =0x03007F00
1:
    str     r0, [r1], #4
    cmp     r1, r2
    blo     1b
    mov     r1, #REG_BASE
    add     r1, r1, #0x200
    strh    r0, [r1, #0x04]             @ WAITCNT = 0 (its power-on value)
    bx      r11
    .ltorg
    .size ksave_boot, . - ksave_boot
.endif
