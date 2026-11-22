@ swap_hooks.s - lanes S and S2 of round R1 (docs/design/m14-swap.md 5, 9, 10): the save station's answer, the prompt's
@ text and its cursor, into swap.c. Vanilla addresses throughout; the same bytes on vanilla, mars and mars-demo at
@ every site (guards compared per base). The sites are patches.json "swap-station-answer", "swap-prompt-text" and
@ "swap-prompt-cursor" (all "define": "AOF_HERO_UNITS", "group": "save"); "swap-ship-prompt" (GunshipSavePrompt)
@ needs no stub: its long jump goes to swap.c fusion_gunship_save_prompt directly.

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

@ ---------------------------------------------------------------------------------------------------------------------
@ Lane S2: fusion_banner_text_hook, TextDrawMessageBanner (0x080797D0; r0 the message id, r1 the banner's graphics
@ slot, r2 the stage), a long jump through r3 over its first 8 bytes:
@     push {r4, lr} / sub sp, #8 / lsls r0, r0, #24 / lsrs r0, r0, #24
@ swap.c fusion_prompt_text draws our two lines at stages 5 and 4 of message 0xC (it answers 1: back to the banner,
@ nothing of the routine's pushed yet); otherwise the displaced instructions and on at 0x080797D8 with the arguments
@ as they came (r3 is written at 0x080797DE before it is read).
    .global fusion_banner_text_hook
    .type fusion_banner_text_hook, %function
    .thumb_func
fusion_banner_text_hook:
    push    {r0, r1, r2, lr}
    ldr     r3, =fusion_prompt_text
    bl      .Lcall_r3
    cmp     r0, #0
    pop     {r0, r1, r2}
    pop     {r3}
    bne     1f
    mov     lr, r3
    push    {r4, lr}                    @ displaced
    sub     sp, #8                      @ displaced
    lsls    r0, r0, #24                 @ displaced
    lsrs    r0, r0, #24                 @ displaced
    ldr     r3, =fusion_banner_text_resume
    bx      r3
1:  bx      r3                          @ drawn: back to the banner
    .size fusion_banner_text_hook, . - fusion_banner_text_hook

@ Lane S2: fusion_cursor_hook, SaveYesNoCursor (0x0802ACEC, no arguments, gCurrentSprite the cursor), a long jump
@ through r3 over its first 8 bytes:
@     push {r4-r7, lr} / mov r7, r8 / push {r7} / ldr r5, [pc, #44]
@ (the literal at 0x0802AD20 is gCurrentSprite, 0x030006BC: the guard covers it). swap.c fusion_prompt_cursor answers
@ 1 (done here: back to the caller), 0 (the routine as vanilla: called as a subroutine, it comes back here through
@ its own epilogue) or 2 (the routine, then fusion_prompt_cursor_placed). From 0x0802ACF4 on, r3 is written before it
@ is read on every path.
    .global fusion_cursor_hook
    .type fusion_cursor_hook, %function
    .thumb_func
fusion_cursor_hook:
    push    {r4, lr}
    ldr     r3, =fusion_prompt_cursor
    bl      .Lcall_r3
    cmp     r0, #1
    beq     9f
    adds    r4, r0, #0
    bl      .Lcursor_vanilla
    cmp     r4, #2
    bne     9f
    ldr     r3, =fusion_prompt_cursor_placed
    bl      .Lcall_r3
9:  pop     {r4}
    pop     {r3}
    bx      r3
.Lcursor_vanilla:
    push    {r4, r5, r6, r7, lr}        @ displaced
    mov     r7, r8                      @ displaced
    push    {r7}                        @ displaced
    ldr     r5, =gCurrentSprite         @ displaced (its literal)
    ldr     r3, =fusion_cursor_resume
    bx      r3
    .size fusion_cursor_hook, . - fusion_cursor_hook

.Lcall_r3:
    bx      r3

.Lcall_r1:
    bx      r1

    .pool
.endif
