@ Soma unit, lane X of round 3 (docs/design/m8-soma-x.md, xpar.c): Fusion's XParasiteDetermineColor is entered through a
@ longjump (patches.json "soma-x-kind") and is still needed whole, for Samus and, with his figures in her place, for
@ him. The stub re-does the 8 bytes the longjump displaced, written as mnemonics from the vanilla disassembly (no ROM
@ bytes), and continues in the original routine. The 8 bytes are the same on the MARS bases (VERIFIED:
@ tools/spikes/soma-life/dis.py 0x080617C4 on vanilla, mars and mars-demo; MARS's own hijack is further in, at
@ 0x080617E6), so one stub serves every base; the resume address is a symbol in symbols.txt.

    .syntax unified
    .thumb
    .text

@ XParasiteDetermineColor (vanilla 0x080617C4; r0 type, r1 sprite id): push {r4, r5, r6, lr}; lsls r0, r0, #24;
@ lsrs r2, r0, #24; lsls r1, r1, #24; continues at 0x080617CC (lsrs r6, r1, #24). r3 is written at 0x080617D6 before
@ it is read, so it is free here.
    .global sa_XParasiteDetermineColor_orig
    .thumb_func
sa_XParasiteDetermineColor_orig:
    push    {r4, r5, r6, lr}
    lsls    r0, r0, #24
    lsrs    r2, r0, #24
    lsls    r1, r1, #24
    ldr     r3, =sa_XParasiteDetermineColor_resume
    bx      r3

    .pool
