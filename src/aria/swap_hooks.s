@ swap_hooks.s - lane S of round R1 (docs/design/m14-swap.md): the save statue's dialogue (save, swap characters, or
@ cancel). The three entries from Aria's save statue (Object1CUpdate 0x0805474C, cvaos asm code_08050A3C.s) into
@ swap.c. Vanilla addresses throughout; the sites are patches.json "swap-statue-prompt", "swap-statue-case1" and
@ "swap-statue-case2", all with "define": "AOF_HERO_UNITS".

    .syntax unified
    .thumb

    .section .text.aria_swap, "ax", %progbits

.if AOF_HERO_UNITS
@ ---------------------------------------------------------------------------------------------------------------------
@ aria_swap_prompt_hook: the entry of sub_08054280, the statue's prompt ("Save the game?", "Yes", "No"), called only
@ by Object1CUpdate's state 0 once the hero has touched the statue (it has healed him and taken the hold). A long
@ jump through r3 over 0x08054280-0x08054287:
@     push {r4, r5, r6, r7, lr} / mov r7, r9 / mov r6, r8 / push {r6, r7}
@ aria_swap_prompt (C) draws the dialogue instead and answers 1, or answers 0 and the vanilla prompt is drawn: the
@ displaced prologue is re-done and execution goes on at 0x08054288. Registers: the function takes no argument and
@ its caller keeps nothing in r0-r3 across the call, so r3 is free; lr holds the return into state 0.
    .global aria_swap_prompt_hook
    .type aria_swap_prompt_hook, %function
    .thumb_func
aria_swap_prompt_hook:
    push    {r4, lr}
    ldr     r3, =aria_swap_prompt
    bl      .Lcall_r3
    pop     {r4}
    pop     {r3}
    mov     lr, r3
    cmp     r0, #0
    beq     1f
    bx      lr                          @ ours is drawn: back into state 0
1:  push    {r4, r5, r6, r7, lr}        @ the displaced prologue, then the vanilla prompt
    mov     r7, r9
    mov     r6, r8
    push    {r6, r7}
    ldr     r3, =aria_statue_prompt_resume
    bx      r3
    .size aria_swap_prompt_hook, . - aria_swap_prompt_hook

@ ---------------------------------------------------------------------------------------------------------------------
@ aria_swap_case1 and aria_swap_case2: entries 1 and 2 of Object1CUpdate's jump table (0x08054778), reached by
@ `mov pc, r0` with r6 = the statue's entity, r7 = the address of the gEwramData word, r2 = held keys, r3 = new keys,
@ the update's own frame on the stack. Every target below is a label of that same function with those registers.
@  - case 1 (vanilla 0x080549C2) shows the statue's box child (its Yes and No boxes, OBJ row 14). While ours is up it
@    is skipped: the state goes on to 2 (0x08054BE8) and the boxes stay hidden.
@  - case 2 (vanilla 0x080549F8) answers. While ours is up aria_swap_frame(entity) runs instead and answers:
@      0 not ours: vanilla case 2;   1 stay: the frame's common tail 0x08054DB0 (the hold, the draw);
@      2 Save: vanilla's own yes path 0x08054A0E (summary, the save and its commit, "saved");
@      3 Cancel: vanilla's own no path 0x08054AD8 (sound 0xF0, state 3 closes).
@    r2 and r3 are kept across the call for the vanilla case; the others reload what they read.
    .global aria_swap_case1
    .type aria_swap_case1, %function
    .thumb_func
aria_swap_case1:
    ldr     r3, =aria_swap_open
    bl      .Lcall_r3
    cmp     r0, #0
    bne     1f
    ldr     r0, =aria_statue_case1
    bx      r0
1:  ldr     r0, =aria_statue_next_state
    bx      r0
    .size aria_swap_case1, . - aria_swap_case1

    .global aria_swap_case2
    .type aria_swap_case2, %function
    .thumb_func
aria_swap_case2:
    push    {r2, r3}
    adds    r0, r6, #0
    ldr     r3, =aria_swap_frame
    bl      .Lcall_r3
    pop     {r2, r3}
    cmp     r0, #1
    beq     1f
    cmp     r0, #2
    beq     2f
    cmp     r0, #3
    beq     3f
    ldr     r0, =aria_statue_case2
    bx      r0
1:  ldr     r0, =aria_statue_exit
    bx      r0
2:  ldr     r0, =aria_statue_save_path
    bx      r0
3:  ldr     r0, =aria_statue_no_path
    bx      r0
    .size aria_swap_case2, . - aria_swap_case2

@ aria_swap_case99: entry 99 of the same table (vanilla 0x08054D68, after a save's "saved" sequence: the statue retires).
@ aria_swap_keep(entity) (C) answers 1 when it kept the statue (state 0 again): then the common tail 0x08054DB0;
@ 0: vanilla's case 99 (r6 and r7 are as the table left them: the C call keeps them).
    .global aria_swap_case99
    .type aria_swap_case99, %function
    .thumb_func
aria_swap_case99:
    adds    r0, r6, #0
    ldr     r3, =aria_swap_keep
    bl      .Lcall_r3
    cmp     r0, #0
    bne     1f
    ldr     r0, =aria_statue_case99
    bx      r0
1:  ldr     r0, =aria_statue_exit
    bx      r0
    .size aria_swap_case99, . - aria_swap_case99

@ ---------------------------------------------------------------------------------------------------------------------
@ R2 batch 16, lane K (docs/design/m14-swap.md 11.1): aria_orb_heal_hook, the boss orb's touch in its main update
@ sub_080D6B0C (Create_BossOrb's entity). A long jump through r3 over 0x080D6DE4-0x080D6DEB (patches.json
@ "orb-heal-both"): bl sub_080213BC / movs r5, #0 / movs r0, #0x40. aria_orb_heal (crossing.c) makes that restore and
@ fills both heroes; then the two displaced moves and on at 0x080D6DEC (strb r0, [r6, #0xc]). r3 is dead there (the
@ vanilla call clobbers r0-r3, r12 and lr); r4, r6 and r7 survive the C call.
    .global aria_orb_heal_hook
    .type aria_orb_heal_hook, %function
    .thumb_func
aria_orb_heal_hook:
    ldr     r3, =aria_orb_heal
    bl      .Lcall_r3
    movs    r5, #0                      @ displaced
    movs    r0, #0x40                   @ displaced
    ldr     r3, =aria_orb_touch_resume
    bx      r3
    .size aria_orb_heal_hook, . - aria_orb_heal_hook

.Lcall_r3:
    bx      r3

    .pool
.endif
