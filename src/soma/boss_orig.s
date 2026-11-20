@ Soma unit, lane B of round 5 (docs/design/m8-soma-bosses.md 10, boss.c boss_omega_swipe): Fusion's
@ SpriteUtilTakeDamageFromOmegaMetroidSwiping is entered through a longjump (patches.json "soma-omega-swipe") and is
@ still needed whole while Samus is the hero. The stub re-does the 8 bytes the longjump displaced, written as mnemonics
@ from the vanilla disassembly (no ROM bytes), and continues in the original routine. The 8 bytes are the same on the
@ MARS bases (VERIFIED: the guard holds on vanilla, mars and mars-demo; MARS's own change to the routine is further in,
@ at MARS address 0x0801006E, nonlinear/bosses.s), so one stub serves every base and each base's own rule runs for
@ Samus; the resume address is a symbol in symbols.txt.

    .syntax unified
    .thumb
    .text

@ SpriteUtilTakeDamageFromOmegaMetroidSwiping (vanilla 0x08010028; r0 the sprite slot): push {lr}; lsls r0, r0, #24;
@ lsrs r0, r0, #24; ldr r2, [pc, #36] (the literal is the address of gSpriteData); continues at 0x08010030
@ (lsls r1, r0, #3), which writes r1; r3 is written at 0x08010036 before it is read, so it is free here.
    .global sa_OmegaSwipe_orig
    .thumb_func
sa_OmegaSwipe_orig:
    push    {lr}
    lsls    r0, r0, #24
    lsrs    r0, r0, #24
    ldr     r2, =sa_gSpriteData
    ldr     r3, =sa_OmegaSwipe_resume
    bx      r3

    .pool
