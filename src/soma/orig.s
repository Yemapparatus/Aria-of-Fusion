@ Soma unit (copied from the test unit soma-all) (soma-all, docs/design/port-soma-all.md). The two Fusion routines soma-all replaces with a longjump
@ (SamusDraw and TransferSamusGraphics) are still needed whole while the flag is clear, so that Samus is drawn as
@ Samus. These stubs re-do the 8 bytes the longjump displaced, written here as mnemonics from the vanilla
@ disassembly (no ROM bytes), and continue in the original routine. The bytes are the same on the MARS bases
@ (whole routines compared, VERIFIED in this session), so one stub serves every base; the resume addresses are
@ symbols in symbols.txt.

    .syntax unified
    .thumb
    .text

@ SamusDraw (vanilla 0x0800C594): push {r4-r7, lr}; mov r7, r10; mov r6, r9; mov r5, r8; continues at 0x0800C59C
@ (push {r5-r7}). SamusDraw takes no argument, and r3 is free at entry and written before it is read.
    .global sa_SamusDraw_orig
    .thumb_func
sa_SamusDraw_orig:
    push    {r4, r5, r6, r7, lr}
    mov     r7, r10
    mov     r6, r9
    mov     r5, r8
    ldr     r3, =sa_SamusDraw_resume
    bx      r3

@ TransferSamusGraphics (vanilla 0x0800DF94, r0 = update palette): push {r4, lr}; adds r4, r0, #0;
@ ldr r0, [pc, #312] (the literal word at 0x0800E0D4); ldrb r0, [r0]; continues at 0x0800DF9C (cmp r0, #0).
@ r3 is written at 0x0800DFA0 before it is read, so it is free here.
    .global sa_TransferSamusGraphics_orig
    .thumb_func
sa_TransferSamusGraphics_orig:
    push    {r4, lr}
    adds    r4, r0, #0
    ldr     r0, =sa_TransferSamusGraphics_lit
    ldr     r0, [r0]
    ldrb    r0, [r0]
    ldr     r3, =sa_TransferSamusGraphics_resume
    bx      r3

    .pool

@ m9 his menu (amenu.c, docs/design/m9-soma-menu.md). Both entries are the same on every base (VERIFIED,
@ tools/spikes/soma-life/dis.py on vanilla, mars and mars-demo).
@ ProcessPauseButtonPress (vanilla 0x08068870, no argument): push {r4, lr}; movs r4, #1; ldr r0, [pc, #52] (the literal
@ at 0x080688AC: &gPreventMovementTimer); ldrh r0, [r0]; continues at 0x08068878 (cmp r0, #0). r3 is free.
    .global sa_ProcessPauseButtonPress_orig
    .thumb_func
sa_ProcessPauseButtonPress_orig:
    push    {r4, lr}
    movs    r4, #1
    ldr     r0, =sa_gPreventMovementTimer
    ldrh    r0, [r0]
    ldr     r3, =sa_ProcessPauseButtonPress_resume
    bx      r3

@ PauseScreenHandler (vanilla 0x080765F8, no argument): push {r4-r7, lr}; sub sp, #4; ldr r0, [pc, #28] (the literal
@ at 0x0807661C: &gNextOamSlot); movs r1, #0; continues at 0x08076600 (strb r1, [r0]). r3 is free.
    .global sa_PauseScreenHandler_orig
    .thumb_func
sa_PauseScreenHandler_orig:
    push    {r4, r5, r6, r7, lr}
    sub     sp, #4
    ldr     r0, =sa_gNextOamSlot
    movs    r1, #0
    ldr     r3, =sa_PauseScreenHandler_resume
    bx      r3

    .pool
