@ Lane X2, batch 15 (the lead, 2026-11-26: "Yes, with his normal endgame shop option"; docs/design/m14-ship-garden.md 7):
@ Hammer in 05-07 sells his endgame stock, whatever the story flags say. The shop's setup, sub_08067310, chooses its
@ pool from two event flags (the halfword gEwramData+0x37E: bit 0x10 pool 1, bit 0x02 pool 2, else pool 0; the pool
@ byte is gEwramData+0x430, r2 here). aria_shop_pool_hook, from patches.json "hammer-shop-pool", a long jump through r3
@ over 0x080673C8-0x080673CF (ldr r4, =gEwramData; ldr r0, [r4]; ldr r3, =0x37E; adds r0, r0, r3; r3 is written there,
@ so it is free at the entry): it re-does those four, then in 05-07 stores pool 2 and resumes after the choice
@ (0x080673F0, which needs r4 alone), and everywhere else resumes at the vanilla tests (0x080673D0, ldrh r1, [r0]:
@ r1 is written there before it is read). No flag is touched (the coordinating session, 2026-11-26).
@ ARIA_MUT_HAMMER_POOL (hammer-garden's breakage): the vanilla choice in 05-07 too.
    .syntax unified
    .thumb
.if AOF_SHIP_DEPART
    .section .text.aria_hammer, "ax", %progbits
    .global aria_shop_pool_hook
    .type aria_shop_pool_hook, %function
    .thumb_func
aria_shop_pool_hook:
    ldr     r4, =aria_gewram_ptr        @ displaced: 0x080673C8-0x080673CF
    ldr     r0, [r4]
    ldr     r3, =0x37E
    adds    r0, r0, r3
.ifndef ARIA_MUT_HAMMER_POOL
.ifndef ARIA_MUT_HAMMER_POOL_ANY            @ hammer-pool's breakage: pool 2 in every room
    ldr     r1, =aria_cur_sector
    ldrb    r1, [r1]
    cmp     r1, #5
    bne     1f
    ldr     r1, =aria_cur_room
    ldrb    r1, [r1]
    cmp     r1, #7
    bne     1f
.endif
    movs    r0, #2                      @ 05-07: pool 2, the endgame stock
    strb    r0, [r2]
    ldr     r1, =aria_shop_pool_done
    bx      r1
1:
.endif
    ldr     r1, =aria_shop_pool_resume
    bx      r1
    .size aria_shop_pool_hook, . - aria_shop_pool_hook
    .pool
.endif
