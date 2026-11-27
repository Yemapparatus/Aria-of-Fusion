@ goal.s - round R2, lane GA (docs/design/m14-goal-castle.md, goal.c): the entry from Graham's first form's hit
@ handler into goal.c, and the tail of Aria's string lookup into text.c. Vanilla addresses throughout; the sites are
@ patches.json "goal-graham-souls" ("define": "AOF_GOAL") and "goal-text" ("define": "AOF_ARIA_TEXT").

    .syntax unified
    .thumb

    .section .text.aria_goal, "ax", %progbits

.if AOF_GOAL
@ ---------------------------------------------------------------------------------------------------------------------
@ aria_goal_graham_hook: sub_080D4C98 (the hit handler of Graham's first form; cvaos code_080D0998.s), on the frame
@ his HP runs out, after `adds r3, r0, r1` (r3 = gEwramData+0x1325C, the hero's block whose +0x0D-+0x0F are the
@ equipped souls; r5 = his controller, the entity his +0x11 names). A long jump through r0 over 0x080D4CEC-0x080D4CF3
@ (`movs r1, #0` / `ldrb r0, [r3, #0xd]` / `cmp r0, #0x2c` / `bne`): aria_goal_graham (C) compares the equipped
@ souls with the seed's and sets the controller's +0x16 bit 3 (and the world flag) when they match, which is what
@ the replaced comparison does with Aria's own three; then execution goes on at 0x080D4D0E (`movs r0, #0xed`, the
@ sound and the return), where Aria's comparison ends either way. r4-r6 are callee-saved through the C call; lr is on
@ the stack (the handler's own push), so the call's bl is free to clobber it.
    .global aria_goal_graham_hook
    .type aria_goal_graham_hook, %function
    .thumb_func
aria_goal_graham_hook:
    adds    r0, r3, #0
    adds    r1, r5, #0
    ldr     r2, =aria_goal_graham
    bl      .Lgoal_call_r2
    ldr     r0, =aria_graham_check_resume
    bx      r0
.Lgoal_call_r2:
    bx      r2
    .size aria_goal_graham_hook, . - aria_goal_graham_hook

    .pool
.endif

.if AOF_ARIA_TEXT
@ ---------------------------------------------------------------------------------------------------------------------
@ aria_goal_text_hook: the tail of sub_08041434 (Aria's string lookup; cvaos code_08040A38.s), a long jump through r0
@ over 0x08041462-0x0804146B, with r2 = the entry asked and r1 = the language's offset. aria_goal_text (C, text.c)
@ answers the string for entry r2 + r1, then the function's own end: `pop {r1}` (its lr, pushed at its entry by Aria's
@ prologue or by the Samus unit's gate that re-does it) and `bx r1`. In images with the goal or the ship
@ (AOF_ARIA_TEXT: the goal's text, Hammer's lines in 05-07; lane HD, 2026-11-26).
    .global aria_goal_text_hook
    .type aria_goal_text_hook, %function
    .thumb_func
aria_goal_text_hook:
    adds    r0, r2, r1
    ldr     r2, =aria_goal_text
    bl      .Ltext_call_r2
    pop     {r1}
    bx      r1
.Ltext_call_r2:
    bx      r2
    .size aria_goal_text_hook, . - aria_goal_text_hook

    .pool
.endif
