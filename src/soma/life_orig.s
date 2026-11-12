@ Soma unit, his life on the station (docs/design/m4-soma-life.md, life.c). Five Fusion routines are entered through a
@ longjump (patches.json, block "soma-life") and are still needed whole while the switch is clear (Samus is the hero)
@ and, for the damage routine, also while he plays. Each stub re-does the 8 bytes its longjump displaced, written as
@ mnemonics from the vanilla disassembly (no ROM bytes), and continues in the original routine. The 8 bytes are the
@ same on the MARS bases (VERIFIED: tools/spikes/soma-life/dis.py, and the guards hold on every base), so one stub
@ serves every base; the resume addresses are symbols in symbols.txt.

    .syntax unified
    .thumb
    .text

@ SpriteUtilTakeDamageFromSprite (vanilla 0x0800FE18; r0 knockback flag, r1 sprite slot, r2 multiplier):
@ push {r4-r6, lr}; lsls r0, r0, #24; lsrs r6, r0, #24; lsls r1, r1, #24; continues at 0x0800FE20 (lsrs r1, r1, #24).
@ r3 is written at 0x0800FE2E before it is read, so it is free here.
    .global sa_TakeDamageFromSprite_orig
    .thumb_func
sa_TakeDamageFromSprite_orig:
    push    {r4, r5, r6, lr}
    lsls    r0, r0, #24
    lsrs    r6, r0, #24
    lsls    r1, r1, #24
    ldr     r3, =sa_TakeDamageFromSprite_resume
    bx      r3

@ SpriteUtilRefillEnergy (vanilla 0x08012340, no arguments): push {lr}; ldr r2, [pc, #28] (the literal is the
@ address of gEquipment); ldrh r0, [r2, #0]; ldrh r3, [r2, #2]; continues at 0x08012348 (adds r1, r3, #0), which
@ writes r1 before reading it.
    .global sa_RefillEnergy_orig
    .thumb_func
sa_RefillEnergy_orig:
    push    {lr}
    ldr     r2, =sa_gEquipment
    ldrh    r0, [r2, #0]
    ldrh    r3, [r2, #2]
    ldr     r1, =sa_RefillEnergy_resume
    bx      r1

@ SpriteUtilRefillMissiles (vanilla 0x0801236C): the same with ldrh r0, [r2, #4]; ldrh r3, [r2, #6]; continues at
@ 0x08012374.
    .global sa_RefillMissiles_orig
    .thumb_func
sa_RefillMissiles_orig:
    push    {lr}
    ldr     r2, =sa_gEquipment
    ldrh    r0, [r2, #4]
    ldrh    r3, [r2, #6]
    ldr     r1, =sa_RefillMissiles_resume
    bx      r1

@ SpriteUtilRefillPowerBombs (vanilla 0x08012398): the same with ldrb r0, [r2, #8]; ldrb r3, [r2, #9]; continues at
@ 0x080123A0.
    .global sa_RefillPowerBombs_orig
    .thumb_func
sa_RefillPowerBombs_orig:
    push    {lr}
    ldr     r2, =sa_gEquipment
    ldrb    r0, [r2, #8]
    ldrb    r3, [r2, #9]
    ldr     r1, =sa_RefillPowerBombs_resume
    bx      r1

@ SpriteUtilRefillSamus (vanilla 0x080123C4; r0 energy, r1 missiles, r2 power bombs): push {r4, r5, lr};
@ lsls r0, r0, #16; lsls r1, r1, #16; lsrs r4, r1, #16; continues at 0x080123CC (lsls r2, r2, #16), after which r1 is
@ loaded from a literal before it is read.
    .global sa_RefillSamus_orig
    .thumb_func
sa_RefillSamus_orig:
    push    {r4, r5, lr}
    lsls    r0, r0, #16
    lsls    r1, r1, #16
    lsrs    r4, r1, #16
    ldr     r1, =sa_RefillSamus_resume
    bx      r1

    .pool
