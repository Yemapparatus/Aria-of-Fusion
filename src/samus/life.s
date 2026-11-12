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
