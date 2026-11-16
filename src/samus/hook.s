@ The Samus unit (shipping; copied from testhooks/samus-all/hook.s).
    .syntax unified
    .thumb
    .section .text.samus_aria, "ax", %progbits
@ m3: the draw hook moved from SoftResetCheck (0x08000950, where the test units hero-probe and front-probe hook) to
@ the entry of cvaos sub_0803DB6C, the first call of AgbMain's loop body, right after SoftResetCheck returns, once a
@ frame at the same moment. Displaced: push {r4-r7, lr} / sub sp, #4 / movs r2, #0 / str r2, [sp]; r0-r3 are free at
@ the entry (each is written before it is read), so r3 carries the jump.
    .global sm_aria_frame_hook
    .type sm_aria_frame_hook, %function
    .thumb_func
sm_aria_frame_hook:
    push    {lr}
    ldr     r3, =sm_aria_draw
    bl      2f                          @ C call via r3 (r4-r7 kept by the callee)
    pop     {r3}
    mov     lr, r3
    push    {r4, r5, r6, r7, lr}        @ displaced
    sub     sp, #4                      @ displaced
    movs    r2, #0                      @ displaced
    str     r2, [sp]                    @ displaced
    ldr     r3, =sm_aria_frame_resume
    bx      r3
2:
    bx      r3
    .pool
    .size sm_aria_frame_hook, . - sm_aria_frame_hook

@ Fusion's SoundPlay / SoundStop gates (patches.json). Inside Samus's swap in Aria the unit writes SALL_MAGIC to EWRAM
@ 0x0203B0BC (CTL+0xBC) and clears it before swapping back; there Fusion's sound state is absent, so the call returns.
@ Otherwise the displaced instructions are re-done (pool words read from their ROM addresses, so no ROM bytes here)
@ and the function resumes. ASSUMED: when Fusion runs as its own engine its EWRAM word at 0x0203B0BC never holds the
@ magic by chance (a 1 in 2^32 coincidence; the unit never leaves it set outside the swap).
    .equ SALL_MAGIC_ADDR, 0x0203B0BC
    .global sm_soundplay_gate
    .type sm_soundplay_gate, %function
    .thumb_func
sm_soundplay_gate:
    ldr     r3, =SALL_MAGIC_ADDR
    ldr     r3, [r3]
    ldr     r2, =0x53414D55             @ "UMAS"
    cmp     r3, r2
    bne     1f
    ldr     r3, =sm_snd_request         @ m4 sound: inside her swap the id is written down (sound.c), r0 = id
    bx      r3
1:  push    {lr}                        @ displaced
    lsls    r0, r0, #16                 @ displaced
    ldr     r3, =sm_fusion_soundplay_lit0
    ldr     r3, [r3]                    @ displaced (ldr r3, [pc, #28])
    ldr     r1, =sm_fusion_soundplay_lit1
    ldr     r1, [r1]                    @ displaced (ldr r1, [pc, #32])
    ldr     r2, =sm_fusion_soundplay_resume
    bx      r2                          @ r2 is not live at 0x08002714
    .pool
    .size sm_soundplay_gate, . - sm_soundplay_gate

    .global sm_soundstop_gate
    .type sm_soundstop_gate, %function
    .thumb_func
sm_soundstop_gate:
    ldr     r3, =SALL_MAGIC_ADDR
    ldr     r3, [r3]
    ldr     r2, =0x53414D55
    cmp     r3, r2
    bne     1f
    ldr     r3, =sm_snd_stop_request    @ m4 sound: inside her swap the stop is written down (sound.c), r0 = id
    bx      r3
1:  push    {lr}                        @ displaced
    lsls    r0, r0, #16                 @ displaced
    ldr     r2, =sm_fusion_soundstop_lit0
    ldr     r2, [r2]                    @ displaced (ldr r2, [pc, #44])
    ldr     r1, =sm_fusion_soundstop_lit1
    ldr     r1, [r1]                    @ displaced (ldr r1, [pc, #48])
    ldr     r3, =sm_fusion_soundstop_resume
    bx      r3                          @ r3 is written at 0x08002742 before any read
    .pool
    .size sm_soundstop_gate, . - sm_soundstop_gate

@ m3: Fusion's collision routines, gated like the sound routines (the test unit replaced them unconditionally, which
@ an image that also runs Fusion as an engine cannot have). Inside her swap in Aria (the magic word at CTL+0xBC) they
@ answer from Aria's cells (samus.c); otherwise the displaced instructions are re-done and Fusion's own routine runs.
@ The displaced instructions are the same on vanilla, mars and mars-demo (patches.json guards each base).

@ SamusCheckCollisionAtPosition (Fusion 0x0800A4E0): the 16-byte patch saves r4, jumps here through r12 and restores
@ r4, so r0-r3 and the stacked fifth argument are as the caller left them.
    .global sm_checkcollision_gate
    .type sm_checkcollision_gate, %function
    .thumb_func
sm_checkcollision_gate:
    push    {r4, r5}
    ldr     r4, =SALL_MAGIC_ADDR
    ldr     r4, [r4]
    ldr     r5, =0x53414D55
    cmp     r4, r5
    pop     {r4, r5}                    @ pop leaves the flags alone
    bne     1f
    push    {r4}
    ldr     r4, =sm_check_collision_at
    mov     r12, r4
    pop     {r4}
    bx      r12                         @ the C replacement, same arguments
1:  push    {r4, r5, r6, r7, lr}        @ displaced (0x0800A4E0-0x0800A4EF)
    mov     r7, r8
    push    {r7}
    mov     r8, r2
    adds    r7, r3, #0
    ldr     r4, [sp, #24]
    lsls    r0, r0, #16
    lsrs    r5, r0, #16
    ldr     r3, =sm_fusion_checkcollision_resume
    bx      r3                          @ r3 was copied to r7 above; r2 and r3 are not read before the bl at 0x0800A4F8
    .pool
    .size sm_checkcollision_gate, . - sm_checkcollision_gate

@ ClipdataProcessForSamus (Fusion 0x08068B1C): the 8-byte patch jumps here through r3 (r2 and r3 are free at its
@ entry: r2 is written at 0x08068B20 and r3 at 0x08068B28 before any read).
    .global sm_clipforsamus_gate
    .type sm_clipforsamus_gate, %function
    .thumb_func
sm_clipforsamus_gate:
    ldr     r3, =SALL_MAGIC_ADDR
    ldr     r3, [r3]
    ldr     r2, =0x53414D55
    cmp     r3, r2
    bne     1f
    ldr     r3, =sm_clip_for_samus
    bx      r3
1:  push    {r4, r5, r6, lr}            @ displaced (0x08068B1C-0x08068B23)
    sub     sp, #28
    lsls    r2, r0, #16
    lsrs    r5, r2, #16
    ldr     r3, =sm_fusion_clipforsamus_resume
    bx      r3                          @ r3 is written at 0x08068B28 before any read
    .pool
    .size sm_clipforsamus_gate, . - sm_clipforsamus_gate

@ ClipdataProcess (Fusion 0x08068BC0): the routine her projectiles ask about terrain. The 8-byte patch jumps here
@ through r3 (r0 and r1 are its arguments, y and x in sub-pixels, the same order the bridge takes; r2 and r3 are free
@ at its entry). Inside her swap the bridge answers, so her shots collide with Aria's walls (the lead, 2026-11-13:
@ "if wave beam is not equipped, shots should collide with walls and stop"); Fusion's own Wave beam code goes on
@ through a solid answer by itself.
    .global sm_clipproc_gate
    .type sm_clipproc_gate, %function
    .thumb_func
sm_clipproc_gate:
    ldr     r3, =SALL_MAGIC_ADDR
    ldr     r3, [r3]
    ldr     r2, =0x53414D55
    cmp     r3, r2
    bne     1f
    ldr     r3, =sm_clip_for_samus
    bx      r3
1:  push    {r4, r5, r6, r7, lr}        @ displaced (0x08068BC0-0x08068BC7)
    mov     r7, r9
    mov     r6, r8
    push    {r6, r7}
    ldr     r3, =sm_fusion_clipproc_resume
    bx      r3                          @ r3 is written at 0x08068BD6 before any read
    .pool
    .size sm_clipproc_gate, . - sm_clipproc_gate

@ m3: two more of Fusion's sound wrappers (mf src/audio_wrappers.c 0x08002774 "stops every music/sound", 0x080027A8
@ "to document"), gated the same way. Measured before this gate: her death pose reached 0x08002774 inside her swap,
@ and with Fusion's sound state absent it stored into the save chip (offsets 0x04F9 and 0x0521, frame 1757 of the
@ samus-in-aria check: an ownership violation). Both take no arguments; r0-r3 are free at entry. Outside her swap the
@ displaced push, the pool load (read from the ROM at run time) and the two shifts are re-done.
    .macro sm_sound_gate name, lit, resume, request
    .global \name
    .type \name, %function
    .thumb_func
\name:
    ldr     r3, =SALL_MAGIC_ADDR
    ldr     r3, [r3]
    ldr     r2, =0x53414D55
    cmp     r3, r2
    bne     1f
    .ifnb \request
    ldr     r3, =\request               @ m4 sound: inside her swap the request is written down (sound.c)
    bx      r3
    .else
    bx      lr                          @ inside her swap: no Fusion sound
    .endif
1:  push    {r4, r5, lr}                @ displaced
    ldr     r0, =\lit
    ldr     r0, [r0]                    @ displaced (ldr r0, [pc, #N])
    lsls    r0, r0, #16                 @ displaced
    lsrs    r0, r0, #16                 @ displaced
    ldr     r3, =\resume
    bx      r3                          @ r3 is not read in the rest of the routine
    .pool
    .size \name, . - \name
    .endm

    sm_sound_gate sm_stopall_gate, sm_fusion_stopall_lit, sm_fusion_stopall_resume, sm_snd_stopall_request
    sm_sound_gate sm_sound27a8_gate, sm_fusion_sound27a8_lit, sm_fusion_sound27a8_resume

@ ---- m4 sound (docs/design/m4-sound.md): the wrapper her hurt pose uses (mf src/music_wrappers.c unk_3b78, Fusion
@ 0x08003B78: SamusSetHurtPose and the low-energy beep call it, not SoundPlay). It was not gated: measured before this
@ gate, a hit on her in the castle ran it inside her swap against Aria's RAM at Fusion's addresses (m4-sound.md 2).
@ Inside her swap the id is written down for sound.c; otherwise the displaced push, two shifts and the pool load (read
@ from the ROM at run time) are re-done and the routine resumes at 0x08003B80. r1 and r2 are free at that point (r1 is
@ written at 0x08003B80, r2 at 0x08003B98 or 0x08003BA6, before any read).
    .global sm_voicesound_gate
    .type sm_voicesound_gate, %function
    .thumb_func
sm_voicesound_gate:
    ldr     r3, =SALL_MAGIC_ADDR
    ldr     r3, [r3]
    ldr     r2, =0x53414D55
    cmp     r3, r2
    bne     1f
    ldr     r3, =sm_snd_voice_request   @ inside her swap: r0 = id
    bx      r3
1:  push    {r4, r5, lr}                @ displaced
    lsls    r0, r0, #16                 @ displaced
    lsrs    r3, r0, #16                 @ displaced
    ldr     r0, =sm_fusion_voicesound_lit
    ldr     r0, [r0]                    @ displaced (ldr r0, [pc, #28])
    ldr     r2, =sm_fusion_voicesound_resume
    bx      r2
    .pool
    .size sm_voicesound_gate, . - sm_voicesound_gate

@ ---- m5 (the castle's slow motion, docs/design/m5-samus-speed.md): ProjectileCheckHittingSprite (mf projectile.c,
@ Fusion 0x08082888) tests a power bomb, her contact damage and her projectiles against Fusion's sprite table. In the
@ castle Fusion has no sprites (the table in her swap buffer stays empty; her hits on Aria's enemies are the unit's own
@ hit pass, weapons.c), yet the routine walks the 24 sprite slots once for each of 16 draw orders every frame Fusion's
@ ProjectileUpdate runs. Inside her swap it returns at once, unless test switch CTL+0xBB bit 5 is set (then it runs as
@ before); elsewhere the displaced push and three moves are re-done and it resumes at 0x08082890. It takes no
@ arguments, so r0-r3 are free at its entry, and r3 is written after 0x08082890 before any read.
    .global sm_hitsprite_gate
    .type sm_hitsprite_gate, %function
    .thumb_func
sm_hitsprite_gate:
    ldr     r3, =SALL_MAGIC_ADDR
    ldr     r3, [r3]
    ldr     r2, =0x53414D55
    cmp     r3, r2
    bne     1f
    ldr     r3, =0x0203B0BB
    ldrb    r3, [r3]
    lsls    r3, r3, #26                 @ test switch bit 5 to the sign
    bmi     1f
    bx      lr                          @ inside her swap: no Fusion sprite to test
1:  push    {r4, r5, r6, r7, lr}        @ displaced (0x08082888-0x0808288F)
    mov     r7, sl
    mov     r6, r9
    mov     r5, r8
    ldr     r3, =sm_fusion_hitsprite_resume
    bx      r3
    .pool
    .size sm_hitsprite_gate, . - sm_hitsprite_gate

@ ---- m5 (the castle's slow motion, m5-samus-speed.md 8): BlockApplyClipdataAction (mf block.c, Fusion 0x0806B424),
@ which Fusion's ClipdataProcess calls for each projectile's wall test: it tests Fusion's hatches (her copy of Fusion's
@ hatch table is empty in the castle) and Fusion's breakable blocks (none: Fusion's clipdata map is the unit's zeroed
@ table there). Measured 1.3 scanlines a frame with three beam shots alive. Inside her swap it returns 0 (no block
@ affected) at once, unless test switch CTL+0xBB bit 5 is set; elsewhere the displaced push, sub sp and two shifts
@ are re-done and it resumes at 0x0806B42C. r3 is written at 0x0806B432 before any read (r0-r2 are its arguments).
    .global sm_blockaction_gate
    .type sm_blockaction_gate, %function
    .thumb_func
sm_blockaction_gate:
    push    {r0, r1}
    ldr     r3, =SALL_MAGIC_ADDR
    ldr     r3, [r3]
    ldr     r0, =0x53414D55
    cmp     r3, r0
    bne     1f
    ldr     r3, =0x0203B0BB
    ldrb    r3, [r3]
    lsls    r3, r3, #26                 @ test switch bit 5 to the sign
    bmi     1f
    add     sp, #8
    movs    r0, #0
    bx      lr                          @ inside her swap: no Fusion block or hatch
1:  pop     {r0, r1}
    push    {r4, r5, r6, lr}            @ displaced (0x0806B424-0x0806B42B)
    sub     sp, #12
    lsls    r0, r0, #16
    lsrs    r4, r0, #16
    ldr     r3, =sm_fusion_blockaction_resume
    bx      r3
    .pool
    .size sm_blockaction_gate, . - sm_blockaction_gate

@ ---- m5 47 (the lead, 2026-11-15: "Fusion's underwater physics"): the call in SamusUpdatePhysics (mf samus.c,
@ 0x08004E7C) of ClipdataCheckCurrentAffectingAtPosition (mf clipdata.c, 0x08068E70), the question of the block at her
@ feet from which Fusion chooses her land or her underwater physics. The 8-byte patch replaces the bl and the two
@ instructions after it and jumps here through r3, with r0 her y and r1 her x in sub-pixels, as the bl had them.
@ Inside her swap in Aria the unit answers from Aria's cells (samus.c sm_affecting); elsewhere Fusion's own routine is
@ called, as the bl called it. Then the displaced adds and movs are re-done and SamusUpdatePhysics resumes at
@ 0x08004E84. r2 and r3 are dead there on every path (written at 0x08004EA6/0x08004EB0 or 0x08004EC0/0x08004ECA before
@ any read); lr was pushed at the routine's entry and the bl wrote it anyway. Only this one call is answered: the
@ routine itself is not patched, because Fusion copies it with the rest of its clipdata code into IWRAM
@ (0x03001484 on, its copy at 0x0300162C) and runs it from there on the station (measured: soma-native found the patched
@ entry in that copy), and because Fusion's environmental effects, which ask it too, would put Fusion's splash and
@ bubbles on Aria's tiles.
    .global sm_physwater_gate
    .type sm_physwater_gate, %function
    .thumb_func
sm_physwater_gate:
    ldr     r3, =SALL_MAGIC_ADDR
    ldr     r3, [r3]
    ldr     r2, =0x53414D55
    cmp     r3, r2
    bne     1f
    ldr     r3, =sm_affecting           @ inside her swap: Aria's water
    b       3f
1:  ldr     r3, =sm_fusion_affecting    @ elsewhere: Fusion's own routine
3:  bl      2f                          @ call via r3 (r0 y, r1 x; the answer in r0)
    adds    r1, r0, #0                  @ displaced (0x08004E80)
    movs    r0, #255                    @ displaced (0x08004E82)
    ldr     r3, =sm_fusion_physwater_resume
    bx      r3
2:  bx      r3
    .pool
    .size sm_physwater_gate, . - sm_physwater_gate

@ ---- m5 (the lead's third play report, 2026-11-13: soul canisters): the entry of a soul canister's update (cvaos
@ 0x08044840, patches.json samus-aria-canister). A canister is a room entity of type 4, so it lives in Aria's pickup
@ pool (slots 0x49-0xCF) and not in the room-entity slots the unit's breakable pass walks; gating its own update costs
@ nothing on the frames no canister is in the room. sm_canister_hit (candles.c) answers non-zero when it broke it,
@ on which the update has nothing left to do this frame (the C makes the animation step its own path ends with);
@ otherwise the four displaced instructions are re-done and the update resumes at 0x08044848. r0 is the canister, so
@ it is kept across the call; r3 carries the jump (it is dead at the resume point: a bl follows at 0x0804484A).
    .global sm_aria_canister_gate
    .type sm_aria_canister_gate, %function
    .thumb_func
sm_aria_canister_gate:
    push    {r0, lr}
    ldr     r3, =sm_canister_hit
    bl      2f                          @ C call via r3 (r0 = the canister, the result in r0)
    cmp     r0, #0
    pop     {r0, r3}                    @ pop leaves the flags alone; r0 is the canister again
    mov     lr, r3
    bne     3f
    push    {r4, r5, r6, r7, lr}        @ displaced (0x08044840-0x08044847)
    sub     sp, #24                     @ displaced
    adds    r6, r0, #0                  @ displaced
    add     r0, sp, #8                  @ displaced
    ldr     r3, =sm_aria_canister_resume
    bx      r3
2:  bx      r3
3:  bx      lr
    .pool
    .size sm_aria_canister_gate, . - sm_aria_canister_gate
