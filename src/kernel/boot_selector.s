@ boot_selector.s - first code to run in the combined image (linked at 0x09000000, see kernel.ld).
@
@ The cartridge entry word at 0x08000000 is patched to `b boot_selector` by tools/build_combined.py.
@ The BIOS jumps there in ARM state, so this file is ARM code.
@
@ v0 behaviour: start Fusion, unless BOOT_KEY is held at power-on, then start Aria.
@ Later this will read the save directory and the handoff record in SRAM instead (feasibility-combined-rom.md 1.4).
@
@ Symbols supplied with --defsym by tools/build_combined.py (values come from layout.json and the ROM headers,
@ so nothing here is hard-wired to an address):
@   FUSION_ENTRY   Fusion's crt0 in the combined image (target of Fusion's own entry branch, 0x080000C0)
@   ARIA_ENTRY     Aria's crt0 in the combined image (vanilla target + ARIA_DELTA, 0x088000C0)
@   BOOT_KEY_MASK  KEYINPUT bit of the key that selects Aria (SELECT = bit 2 = 0x0004)
@
@ Register state: only r0 and r1 are changed. Both games' crt0s set up their own stacks, CPU modes and IRQ
@ vectors from scratch, so nothing else needs preserving.

    .syntax unified
    .arm
    .section .text.boot_selector, "ax", %progbits
    .global boot_selector
    .type boot_selector, %function

    .equ REG_BASE,     0x04000000
    .equ REG_KEYINPUT, 0x130        @ 16-bit, active low: a 0 bit means the key is held

boot_selector:
    mov     r0, #REG_BASE
    add     r0, r0, #REG_KEYINPUT   @ ldrh only takes an 8-bit immediate offset, and 0x130 does not fit
    ldrh    r1, [r0]
    tst     r1, #BOOT_KEY_MASK      @ Z set <=> bit clear <=> key held
    ldrne   r0, =FUSION_ENTRY
    ldreq   r0, =ARIA_ENTRY
    bx      r0                      @ both targets are ARM crt0 code (bit 0 clear), so the state stays ARM

    .ltorg
    .size boot_selector, . - boot_selector
