@ swap_hooks.s - lane S of round R1 (docs/design/m14-swap.md 5): the save station's answer, into swap.c. Vanilla
@ addresses throughout; the same bytes on vanilla, mars and mars-demo at the site (guards compared per base). The site
@ is patches.json "swap-station-answer" ("define": "AOF_HERO_UNITS", "group": "save"). The escape's save gate
@ ("swap-escape-save", 0x08060DC8) needs no stub: its long jump goes to swap.c fusion_save_disabled directly.

    .syntax unified
    .thumb

    .section .text.fusion_swap, "ax", %progbits

.if AOF_HERO_UNITS && AOF_SAVE_LAYER
@ ---------------------------------------------------------------------------------------------------------------------
@ fusion_station_answer_hook: SavePlatformSpawnSavePrompt (0x0801F628), once the "Save?" banner has closed. A long jump
@ through r1 over 0x0801F68C-0x0801F693:
@     adds r0, #47 / ldrb r0, [r0] / cmp r0, #1 / bne 0x0801F6C0
@ (r0 = the banner's sprite: its work2 is the answer, 1 = Yes). The yes path at 0x0801F694 is `strb r0, [r3]` (the
@ platform's work2 := r0, which must be 1), the no path at 0x0801F6C0 `strb r2, [r3]` (r2 = 0 here: the platform's
@ work1, which was 0 to reach this branch). r3 = &the platform's work2, r4 = gCurrentSprite, r5 = gSpriteData are
@ kept across the C call (r4, r5 callee-saved; r2, r3 pushed); r1 is reloaded by both paths before it is read.
@ fusion_station_answer (C) answers 0 Save, 1 Cancel, 2 Swap (the swap has begun; the no path lets the pad go).
    .global fusion_station_answer_hook
    .type fusion_station_answer_hook, %function
    .thumb_func
fusion_station_answer_hook:
    adds    r0, #47                     @ displaced
    ldrb    r0, [r0]                    @ displaced: the banner's answer
    push    {r2, r3}
    ldr     r1, =fusion_station_answer
    bl      .Lcall_r1
    pop     {r2, r3}
    cmp     r0, #0
    bne     1f
    movs    r0, #1                      @ Save: the yes path stores 1 in the platform's work2
    ldr     r1, =fusion_station_yes_path
    bx      r1
1:  ldr     r1, =fusion_station_no_path @ Cancel, or a Swap under way
    bx      r1
    .size fusion_station_answer_hook, . - fusion_station_answer_hook

.Lcall_r1:
    bx      r1

    .pool
.endif
