@ Round R2, lane D (drops.c; docs/design/m14-drops.md): the gates of the seed's enemy drops and of the soul canister
@ broken by Soma. Assembled to nothing unless the image has the one item pool (AOF_ONE_POOL, which needs SM_PICKUPS);
@ the three patches that reach them name AOF_ONE_POOL (patches.json "define").
    .ifdef AOF_ONE_POOL
    .syntax unified
    .thumb
    .section .text.samus_drops, "ax", %progbits

@ cvaos sub_080683BC (the enemy's death), at 0x08068488, after it has put x in sl and y - 8 in r0, before its soul
@ roll. r0-r4 are dead there (r4 is written before it is read on every path on). Displaced: str r0, [sp, #0x18];
@ ldrb r0, [r6, #0x12]; cmp r0, #0; beq 0x0806852C. sm_drop_kill(entity r7, record r6, x, y): 0 Aria's own code
@ (the displaced test and on), 1 the seed's thing dropped (the epilogue 0x08068678, as after Aria's soul), 2 it did
@ not (Aria's item roll at 0x0806852C).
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
    cmp     r0, #1
    beq     1f
    cmp     r0, #2
    beq     2f
    ldrb    r0, [r6, #0x12]             @ displaced
    cmp     r0, #0
    beq     2f
    ldr     r4, =sm_aria_kill_soul_resume
    bx      r4
1:  ldr     r4, =sm_aria_kill_end
    bx      r4
2:  ldr     r4, =sm_aria_kill_no_soul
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

@ cvaos sub_0800E708(index, type, z), a soul's banner (site 0x0800E708: somabox.c sm_soul_banner takes the call);
@ this is the routine itself for sm_soul_banner to call: its displaced push {r4-r7, lr}; mov r7, sl; mov r6, sb;
@ mov r5, r8, then 0x0800E710 (r4 is pushed and not yet read there: it carries the jump).
    .global sm_aria_soul_banner_orig
    .type sm_aria_soul_banner_orig, %function
    .thumb_func
sm_aria_soul_banner_orig:
    push    {r4, r5, r6, r7, lr}
    mov     r7, sl
    mov     r6, r9
    mov     r5, r8
    ldr     r4, =sm_aria_soul_banner_resume
    bx      r4
    .pool
    .size sm_aria_soul_banner_orig, . - sm_aria_soul_banner_orig
    .endif
