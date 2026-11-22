@ Round R2, lane D (drops.c; docs/design/m14-drops.md): the gates of the seed's enemy drops (by kind: the soul drop
@ and the item drop slots, the lead's "drops by kind", 2026-11-22) and of the soul canister broken by Soma. Assembled to
@ nothing unless the image has the one item pool (AOF_ONE_POOL, which needs SM_PICKUPS); the three patches that reach
@ them name AOF_ONE_POOL (patches.json "define").
    .ifdef AOF_ONE_POOL
    .syntax unified
    .thumb
    .section .text.samus_drops, "ax", %progbits

@ cvaos sub_080683BC (the enemy's death), at 0x08068488, after it has put x in sl and y - 8 in r0, before its soul
@ roll. r0-r4 are dead there (r4 is written before it is read on every path on). Displaced: str r0, [sp, #0x18];
@ ldrb r0, [r6, #0x12]; cmp r0, #0; beq 0x0806852C. sm_drop_kill(entity r7, record r6, x, y), its answer's low byte:
@ 0 Aria's own code (the displaced test and on), 1 the epilogue 0x08068678 (made, or no drop at all), 2 Aria's item
@ roll at 0x0806852C, 3 Aria's own item made at 0x080685C4 (r7 the item, from bits 16-31; [sp, #0x1C] its slot, 0 item
@ 1 or 1 item 2, from bits 8-15: what Aria's item roll leaves there, so its enemy-list bit is set as in vanilla; sb, r8,
@ sl and [sp, #0x18]/[sp, #0x20] are as the routine set them before the site), 4 its money and hearts at 0x080685FC.
    .global sm_drop_kill_gate
    .type sm_drop_kill_gate, %function
    .thumb_func
sm_drop_kill_gate:
    str     r0, [sp, #0x18]             @ displaced
    adds    r3, r0, #0
    mov     r2, sl
    adds    r1, r6, #0
    adds    r0, r7, #0
    ldr     r4, =sm_drop_kill
    bl      9f
    lsls    r1, r0, #24
    lsrs    r1, r1, #24                 @ the answer
    cmp     r1, #1
    beq     1f
    cmp     r1, #2
    beq     2f
    cmp     r1, #3
    beq     3f
    cmp     r1, #4
    beq     4f
    ldrb    r0, [r6, #0x12]             @ displaced
    cmp     r0, #0
    beq     2f
    ldr     r4, =sm_aria_kill_soul_resume
    bx      r4
1:  ldr     r4, =sm_aria_kill_end
    bx      r4
2:  ldr     r4, =sm_aria_kill_no_soul
    bx      r4
3:  lsrs    r7, r0, #16                 @ the item, in Aria's r7 there
    lsls    r1, r0, #16
    lsrs    r1, r1, #24                 @ its slot
    str     r1, [sp, #0x1c]
    ldr     r4, =sm_aria_kill_item_make
    bx      r4
4:  ldr     r4, =sm_aria_kill_money
    bx      r4
9:  bx      r4
    .pool
    .size sm_drop_kill_gate, . - sm_drop_kill_gate

@ cvaos sub_080D7308(x, y, enemy id, flag), a boss's soul, at 0x080D7310 after its push, sub sp and r7 = flag; r4
@ (pushed) carries the jump. Displaced: lsrs r4, r0, #16; lsls r1, r1, #16; lsrs r5, r1, #16; lsls r0, r2, #3.
@ sm_drop_boss(x, y, id, flag): 0 Aria's own code (0x080D7318 with r0 and r2 as the displaced code left them),
@ else the routine's epilogue (0x080D735E). ip carries the call (r0-r3 are its arguments, r4 and r5 are live).
    .global sm_drop_boss_gate
    .type sm_drop_boss_gate, %function
    .thumb_func
sm_drop_boss_gate:
    lsrs    r4, r0, #16                 @ displaced: x
    lsls    r1, r1, #16                 @ displaced
    lsrs    r5, r1, #16                 @ displaced: y
    lsls    r0, r2, #3                  @ displaced
    push    {r0, r2}
    lsls    r0, r4, #16
    asrs    r0, r0, #16                 @ x as the routine passes it on (s16)
    lsls    r1, r5, #16
    asrs    r1, r1, #16                 @ y
    ldr     r3, =sm_drop_boss
    mov     ip, r3
    adds    r3, r7, #0                  @ the flag (r2 is the id)
    bl      9f
    cmp     r0, #0
    pop     {r0, r2}
    bne     1f
    ldr     r1, =sm_aria_boss_soul_resume   @ r1 is written there before it is read
    bx      r1
1:  ldr     r1, =sm_aria_boss_soul_end
    bx      r1
9:  bx      ip
    .pool
    .size sm_drop_boss_gate, . - sm_drop_boss_gate

@ The soul canister's break (in cvaos sub_08044848's caller's case, read 2026-11-22), at 0x080448F0 where Aria makes
@ the canister's soul: movs r4, #0; str r4, [sp]; bl sub_0804459C (displaced, 8 bytes), r6 the canister. r4 carries
@ the jump (it is overwritten with the result after the call). pickups.c sm_pk_canister_soul(canister) makes the
@ table's Fusion item or Aria's own soul and returns the entity in r0, as the call did; Aria goes on at 0x080448F8.
    .global sm_canister_soul_gate
    .type sm_canister_soul_gate, %function
    .thumb_func
sm_canister_soul_gate:
    movs    r4, #0                      @ displaced
    str     r4, [sp]                    @ displaced (the call's fifth argument, 0)
    adds    r0, r6, #0
    ldr     r4, =sm_pk_canister_soul
    bl      9f
    ldr     r4, =sm_aria_canister_soul_resume
    bx      r4
9:  bx      r4
    .pool
    .size sm_canister_soul_gate, . - sm_canister_soul_gate
    .endif
