@ Soma unit, round 6 lane O (docs/design/m8-soma-souls.md 41; sight.c): the two AI calls of Fusion's SpriteUpdate
@ (vanilla 0x0800E7E8), each sent through ai_call so that sight.c can run a chosen sprite's AI with another place in
@ Samus's place (the Waiter Skeleton's dish, the Killer Doll, Nemesis) or not run it (Chronomage). The whole routine
@ (0x2D4 bytes) is the same on vanilla, mars and mars-demo (VERIFIED: python3 tools/patchspec.py guard on each base),
@ so one stub serves every base. The displaced instructions are written here as mnemonics from the vanilla disassembly
@ (no ROM bytes). Nothing changes while the byte at 0x03006EA0 (struct Sight +0, sight.c) is 0: the AI is entered at
@ once, as by Fusion's _call_via_r0.

    .syntax unified
    .thumb
    .text

@ 0x0800E84C (the secondary sprites' call; r0 = sSecondarySpritesAiPointers, r1 = spriteId * 4):
@   adds r1, r1, r0; ldr r0, [r1, #0]; bl _call_via_r0. Continues at 0x0800E876 (ldr r4, =gCurrentSprite), where the
@ branch at 0x0800E854 would have taken it. r3 is free (written by the longjump, read nowhere before it is written).
    .global soma_ai_sec
    .thumb_func
soma_ai_sec:
    adds    r1, r1, r0
    ldr     r0, [r1]
    bl      ai_call
    ldr     r3, =sa_SpriteUpdate_ai_done
    bx      r3

@ 0x0800E870 (the primary sprites' call; r1 = &sPrimarySpritesAiPointers[spriteId]):
@   ldr r0, [r1, #0]; bl _call_via_r0; ldr r4, [pc, #52] (the literal: &gCurrentSprite). Continues at 0x0800E878.
    .global soma_ai_pri
    .thumb_func
soma_ai_pri:
    ldr     r0, [r1]
    bl      ai_call
    ldr     r4, =sa_gCurrentSprite
    ldr     r3, =sa_SpriteUpdate_ai_after
    bx      r3

@ r0 = the AI. With struct Sight +0 clear the AI is entered with lr as given (it returns to the stub); else sight.c's
@ soma_ai_call(ai), entered the same way.
    .thumb_func
ai_call:
    ldr     r2, =0x03006EA0
    ldrb    r2, [r2]
    cmp     r2, #0
    bne     1f
    bx      r0
1:  ldr     r2, =soma_ai_call
    bx      r2

    .pool
