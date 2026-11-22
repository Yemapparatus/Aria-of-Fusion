@ The Samus playtest mode's pickups (pickups.c; docs/design/m7-samus-pickups.md). Assembled to nothing unless the image
@ is built with build_combined.py --samus-pickups (SM_PICKUPS), and both patches that reach these gates name that
@ define (patches.json "define"), so every other image is as it was.
    .ifdef SM_PICKUPS
    .syntax unified
    .thumb
    .section .text.samus_pickups, "ax", %progbits

@ cvaos sub_08044054(x, y, kind, value, room), the routine that makes a pickup entity: Aria's room-entity create
@ (sub_0800F1FC, case 4) calls it with room = 1 for a room pickup whose collected flag is clear, and then writes the
@ flag's index into the entity it returns (+0x30). The patch is at 0x0804405C, after the prologue (push {r4-r7, lr};
@ mov r7, sb; mov r6, r8; push {r6, r7}), where r4 and r7 are free: r4 carries the jump. Displaced: mov r8, r0;
@ mov sb, r1; adds r6, r2, #0; adds r5, r3, #0. With room = 1 the C side is asked first (sm_pk_create): 1 = not
@ ours, Aria's own code goes on with its arguments put back; anything else is the entity to return (0 when the pool
@ is full, as Aria returns), through the routine's own epilogue at 0x080441DC, which returns r4.
    .global sm_pk_create_gate
    .type sm_pk_create_gate, %function
    .thumb_func
sm_pk_create_gate:
    mov     r8, r0                      @ displaced
    mov     r9, r1                      @ displaced
    adds    r6, r2, #0                  @ displaced
    adds    r5, r3, #0                  @ displaced
    ldr     r4, [sp, #0x1C]             @ the fifth argument (above the 28 bytes the prologue pushed)
    cmp     r4, #1
    bne     1f
    ldr     r4, =sm_pk_create
    bl      9f                          @ C call via r4: sm_pk_create(x, y, kind, value)
    cmp     r0, #1
    beq     2f
    adds    r4, r0, #0
    ldr     r0, =sm_aria_pickup_done
    bx      r0
2:  mov     r0, r8                      @ not ours: the arguments again (r5, r6, r8, r9 are callee-saved)
    mov     r1, r9
    adds    r2, r6, #0
    adds    r3, r5, #0
1:  ldr     r4, =sm_aria_pickup_resume  @ r4 is dead there: the routine writes it before it reads it
    bx      r4
9:  bx      r4
    .pool
    .size sm_pk_create_gate, . - sm_pk_create_gate

@ cvaos sub_08041434(id): a text id to its string (the table at 0x08506B38, by the language). Aria's item box
@ (sub_0800EF98 -> sub_0800E0E8) shows the string of the id it is given, so the Fusion items' names are ids of ours
@ from SM_PK_TEXT_FIRST up (above every id of Aria's three languages, 3 x 0x3C4). The patch is at the entry: r3
@ carries the jump (r1-r3 are written before they are read). Displaced: push {lr}; adds r2, r0, #0; movs r1, #0;
@ ldr r0, =<the ROM word holding gEwramData> (vanilla 0x084F0B14, named in symbols.txt), then resume at 0x0804143C.
    .equ SM_PK_TEXT_FIRST, 0x7F00
    .equ SM_PK_TEXTS, 32
    .global sm_pk_text_gate
    .type sm_pk_text_gate, %function
    .thumb_func
sm_pk_text_gate:
    ldr     r3, =SM_PK_TEXT_FIRST
    subs    r3, r0, r3
    .ifdef AOF_ONE_POOL
    @ m14 (--one-pool): 32 more ids, sm_pk_texts_more ("Samus: <name>", the Metroid's name); R2 (lane D, somabox.c):
    @ the id after them is the composed "Soma: <Aria's text>" (its buffer, EWRAM 0x0203F2B8)
    cmp     r3, #2 * SM_PK_TEXTS
    beq     4f
    bhs     5f
    cmp     r3, #SM_PK_TEXTS
    blo     3f
    subs    r3, #SM_PK_TEXTS
    lsls    r3, r3, #2
    ldr     r0, =sm_pk_texts_more
    ldr     r0, [r0, r3]
    bx      lr
3:
    .else
    cmp     r3, #SM_PK_TEXTS
    bhs     1f
    .endif
    lsls    r3, r3, #2
    ldr     r0, =sm_pk_texts
    ldr     r0, [r0, r3]
    bx      lr
    .ifdef AOF_ONE_POOL
4:  ldr     r0, =0x0203F2B8             @ somabox.c BUF
    bx      lr
5:  ldr     r3, =0x0203F2E6             @ somabox.c SOUL_ID: a soul's name while its banner draws for Samus
    ldrh    r3, [r3]
    cmp     r3, #0
    beq     1f
    cmp     r3, r0
    bne     1f
    push    {r0, lr}
    ldr     r3, =sm_soma_text           @ the name, composed: BUF (or 0: Aria's own)
    bl      8f
    cmp     r0, #0
    beq     6f
    pop     {r1, r3}
    bx      r3
6:  pop     {r0, r3}
    mov     lr, r3
    b       1f
8:  bx      r3
    .endif
1:  push    {lr}                        @ displaced
    adds    r2, r0, #0                  @ displaced
    movs    r1, #0                      @ displaced
    ldr     r0, =sm_aria_wall_flags_ptr @ displaced: the ROM word holding gEwramData
    ldr     r3, =sm_aria_text_resume
    bx      r3
    .pool
    .size sm_pk_text_gate, . - sm_pk_text_gate
    .endif
