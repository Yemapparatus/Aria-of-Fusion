@ doppel.s - Lane D, the Doppelganger in the castle (docs/design/m10-doppelganger.md): the entry from Aria's in-game
@ SELECT test into doppel.c. Vanilla addresses throughout; the site is patches.json "doppel-select".

    .syntax unified
    .thumb

    .section .text.aria_doppel, "ax", %progbits

@ ---------------------------------------------------------------------------------------------------------------------
@ aria_dg_select_hook: GameModeInGameUpdate (cvaos code_0800B700.c), play's sub-state 1, once the frame may pause
@ (gEwramData+0xA074 bit 1). Vanilla at 0x0800C1E6-0x0800C202:
@     ldrh r1, [r2, #22]          newInput (r2 = gEwramData)
@     movs r0, #4 / ands r0, r1 / cmp r0, #0 / beq 0x0800C20C      no SELECT: the START test
@     ldr r0, [r7, #40] / cmp r0, #0 / beq 0x0800C20C              no map: the START test
@     adds r0, r7, #0 / bl sub_0801093C / adds r0, r7, #0 / bl sub_08011338 / b 0x0800C592   the map
@ patches.json writes a long jump (through r0) over 0x0800C1E8-0x0800C1EF (the SELECT test). Here: no SELECT goes
@ on to the START test as vanilla; with SELECT, aria_dg_select (C) answers 0 for vanilla's own path (the map test at
@ 0x0800C1F0, which needs only r7) or 1 when it swapped the sets, and then the frame's case ends at 0x0800C592, as
@ after the map, so START is not also taken this frame.
@ Registers: r0 is dead at the site (vanilla sets it with `movs r0, #4`); r1 holds newInput; r7 (gEwramData+0x60)
@ and sl (read at 0x0800C596) are callee-saved through the C call; r0-r3 are reloaded by both vanilla paths before
@ they are read. lr is free: the vanilla paths call with `bl` too. Stack: the C call uses the stack below the
@ in-game update's frame, as vanilla's calls do.
    .global aria_dg_select_hook
    .type aria_dg_select_hook, %function
    .thumb_func
aria_dg_select_hook:
    movs    r0, #4                      @ displaced: SELECT this frame?
    ands    r0, r1
    beq     1f
    ldr     r3, =aria_dg_select         @ r0 = 0 vanilla (the map), 1 swapped
    bl      .Ldg_call_r3
    cmp     r0, #0
    bne     2f
    ldr     r3, =aria_ingame_select_map
    bx      r3
2:
    ldr     r3, =aria_ingame_case_end
    bx      r3
1:
    ldr     r3, =aria_ingame_start_test
    bx      r3
    .size aria_dg_select_hook, . - aria_dg_select_hook

.Ldg_call_r3:
    bx      r3

@ ---------------------------------------------------------------------------------------------------------------------
@ Round 5, lane M2 (m10-doppelganger.md 10): aria_dg_hud_hook, from patches.json "doppel-hud", a long jump through r3
@ over the first 8 bytes of sub_08042E98, the HP display's draw (r0 = its entity; r1-r3 free at the entry). The
@ displaced instructions are done here, then aria_dg_hud (C) draws or clears the mark of Soma's set beside the HUD,
@ and the draw goes on at 0x08042EA0 (`ldr r0, =gEwramData`, PC-relative in ROM; r0-r3 are all reloaded before they
@ are read there). r5 (the entity), r7 and r8 are callee-saved through the C call; lr is on the stack (the displaced
@ push), so the call's bl is free to clobber it.
    .global aria_dg_hud_hook
    .type aria_dg_hud_hook, %function
    .thumb_func
aria_dg_hud_hook:
    push    {r4, r5, r6, r7, lr}        @ displaced: 0x08042E98-0x08042E9F
    mov     r7, r8
    push    {r7}
    adds    r5, r0, #0
    ldr     r3, =aria_dg_hud
    bl      .Ldg_call_r3
    ldr     r3, =aria_compass_hud       @ the playtest batch after R2, lane CP (compass.c): the compass beside the
    bl      .Ldg_call_r3                @ HUD, either hero; nothing while the seed's table is off
.ifdef AOF_ONE_POOL
    ldr     r3, =aria_fmsg_frame        @ batch 16, lane C (fmsg.c): a Samus item's two-line box, its hold; before the
    bl      .Ldg_call_r3                @ L+R swap below, which refuses while the box holds the hero
.endif
.if AOF_SAVE_LAYER && AOF_HERO_UNITS
    ldr     r3, =aria_lr_frame          @ R2 playtest, lane SW (menu_swap.c): L and R held ask for a swap
    bl      .Ldg_call_r3
.if AOF_SHIP_DEPART
    ldr     r3, =aria_ship_frame        @ lane X2, 2026-11-26 (ship.c): the ship in 05-07, its landing and its touch;
    bl      .Ldg_call_r3                @ returns at once in every other room (before the landing's question below)
.endif
    ldr     r3, =aria_swap_state        @ R1 lane S2: the ship's landing question (swap.c aria_landing_frame), only
    ldrb    r3, [r3, #5]                @ while one is pending or up (aria_swap_state +5 non-zero: never elsewhere)
    cmp     r3, #0
    beq     1f
    ldr     r3, =aria_landing_frame
    bl      .Ldg_call_r3
1:
.endif
.if AOF_GOAL
    ldr     r3, =aria_goal_frame        @ R2 lane GA (goal.c): the finale's two ends closed (05-05's hole, 05-07's
    bl      .Ldg_call_r3                @ ceiling); returns at once in every other room
.endif
    ldr     r3, =aria_hud_draw_resume
    bx      r3
    .size aria_dg_hud_hook, . - aria_dg_hud_hook

    .pool
