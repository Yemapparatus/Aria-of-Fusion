@ The Samus unit, her life in the castle (docs/design/m4-samus-life.md): the one Aria code site the life code needs.
    .syntax unified
    .thumb
    .section .text.samus_life, "ax", %progbits

@ Aria's DamagePlayer (vanilla 0x08021654, cvaos sub_08021654) at 0x0802173C: the damage of a hit on the player is in
@ r4 and has just been through Soma's DEF and weakness steps; the next instructions clamp it to at least 1 and then
@ subtract it from the HP word. Displaced (8 bytes): cmp r4, #0 / bgt +2 / movs r4, #1 / ldr r3, [pc, #88]. The hook
@ re-does them (the pool word is read from its ROM address at run time, so no ROM byte is here), and in between asks
@ sm_life_scale_hit (life.c) for the damage that counts: unchanged while Soma is the player, scaled (decision H4,
@ k = 1/2) while Samus is, so that Aria's own subtraction, its own "HP reached 0" test and its own damage number all
@ work on the energy she really loses. Live at the site: r2 (gEwramData), r4 (the damage), r5-r9. Free: r0, r1 and r3
@ (each written before it is read from 0x08021744 on), r12, and lr (the function pushed it at its entry).
    .global sm_aria_damage_hook
    .type sm_aria_damage_hook, %function
    .thumb_func
sm_aria_damage_hook:
    cmp     r4, #0                      @ displaced
    bgt     1f                          @ displaced
    movs    r4, #1                      @ displaced
1:  push    {r2, r3}
    adds    r0, r4, #0
    ldr     r3, =sm_life_scale_hit
    bl      2f
    adds    r4, r0, #0
    pop     {r2, r3}
    ldr     r3, =sm_aria_dmg_lit
    ldr     r3, [r3]                    @ displaced (ldr r3, [pc, #88])
    ldr     r0, =sm_aria_dmg_resume
    bx      r0
2:  bx      r3
    .pool
    .size sm_aria_damage_hook, . - sm_aria_damage_hook

@ Aria's DamagePlayer again, at 0x08021710: the player's own currentDEF (cvaos 0x020131F0) has just been loaded into
@ r0 and the next instructions double it, take it off the attack in r3 and halve the result into r4. Displaced
@ (8 bytes): lsls r0, r0, #1 / subs r3, r3, r0 / asrs r4, r3, #1 / ldr r0, [pc, #124]. The hook asks
@ sm_life_defence (life.c) which defence this hit is taken through -- Aria's own while Soma is the player, hers
@ (a base and her suits) while Samus is -- and then re-does the four, so Aria's own formula, its resist path and its
@ curse step all run on that figure. The pool word of the displaced load is read from its ROM address at run time,
@ so no ROM byte is here. Live at the site: r0 (the defence just loaded, which is why the jump may not use it),
@ r1 (gEwramData, read at 0x08021718), r2 (&gEwramData, read at 0x0802172A), r3 (the attack, read again at
@ 0x08021728), r5-r9. Free: r4 (the jump's register: the displaced code writes it before reading it), r12, lr.
    .global sm_aria_defence_hook
    .type sm_aria_defence_hook, %function
    .thumb_func
sm_aria_defence_hook:
    push    {r1, r2, r3}
    ldr     r3, =sm_life_defence
    bl      2f
    pop     {r1, r2, r3}
    lsls    r0, r0, #1                  @ displaced
    subs    r3, r3, r0                  @ displaced
    asrs    r4, r3, #1                  @ displaced
    ldr     r0, =sm_aria_def_resume
    mov     r12, r0
    ldr     r0, =sm_aria_def_lit
    ldr     r0, [r0]                    @ displaced (ldr r0, [pc, #124])
    bx      r12
2:  bx      r3
    .pool
    .size sm_aria_defence_hook, . - sm_aria_defence_hook
