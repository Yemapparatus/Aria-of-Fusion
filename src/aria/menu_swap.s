@ menu_swap.s - R2 playtest, lane SW (docs/design/m15-swap-anywhere.md 3): "Swap" in Aria's pause menu. Three entries
@ of the page machine's jump table (sub_08047764, table 0x0804779C, `mov pc, r0`; cvaos asm code_08040A38.s) into
@ menu_swap.c. Vanilla addresses throughout; the sites are patches.json "menu-swap-case2", "menu-swap-case3" and
@ "menu-swap-case7", all with "define": "AOF_HERO_UNITS" (granted 2026-11-22, R2-ram.md).
@ At every case: r5 = the page machine's state (+5 its state byte), r6 = gEwramData + 0xE2C, r4 = the repeated keys,
@ r2 = the new keys, sb = 0 (the function's result), r7 and r8 free; the function's frame on the stack. Every target
@ below is a label of the same function, reached with those registers.

    .syntax unified
    .thumb

    .section .text.aria_menu_swap, "ax", %progbits

.if AOF_HERO_UNITS
@ case 2 (vanilla 0x08047828): the main page fades in. Its eighth row is drawn, then the vanilla case.
    .global aria_menu_case2
    .type aria_menu_case2, %function
    .thumb_func
aria_menu_case2:
    ldr     r3, =aria_menu_draw
    bl      .Lcall_r3
    ldr     r0, =aria_menu_case2_vanilla
    bx      r0
    .size aria_menu_case2, . - aria_menu_case2

@ case 3 (vanilla 0x08047848): the main page's keys. aria_menu_main(r5, r4, r2): 0 the vanilla case (r2 kept across
@ the call), 1 handled: the case's own tail (0x08047812: the page's draw, then the function's tail).
    .global aria_menu_case3
    .type aria_menu_case3, %function
    .thumb_func
aria_menu_case3:
    push    {r2}
    adds    r0, r5, #0
    adds    r1, r4, #0
    ldr     r3, =aria_menu_main
    bl      .Lcall_r3
    pop     {r2}
    cmp     r0, #0
    bne     1f
    ldr     r0, =aria_menu_case3_vanilla
    bx      r0
1:  ldr     r0, =aria_menu_case3_tail
    bx      r0
    .size aria_menu_case3, . - aria_menu_case3

@ case 7 (vanilla 0x08047A9E): the menu closes. aria_menu_close(): 0 the vanilla case, 1 a frame of the swap's fade:
@ the function's tail (0x08047B08) with sb = 0, the menu still up.
    .global aria_menu_case7
    .type aria_menu_case7, %function
    .thumb_func
aria_menu_case7:
    ldr     r3, =aria_menu_close
    bl      .Lcall_r3
    cmp     r0, #0
    bne     1f
    ldr     r0, =aria_menu_case7_vanilla
    bx      r0
1:  ldr     r0, =aria_menu_tail
    bx      r0
    .size aria_menu_case7, . - aria_menu_case7

.Lcall_r3:
    bx      r3

    .pool
.endif
