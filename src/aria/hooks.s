@ hooks.s - the code entries from vanilla Aria into this unit (Thumb). Vanilla addresses throughout; see patches.json
@ for the sites and docs/design/m1-aria-track.md for the register and stack reasoning.

    .syntax unified
    .thumb
    .include "kernel.inc"

    .equ REG_BLDCNT, 0x04000050
    .equ ARRIVAL_ARIA_FIRST, 0x8001     @ the first Aria arrival id (local 1)
    .equ ARIA_ADVENTURE_MAGIC, 0x41466F41   @ "AoFA" in aria_adventure_word (same value in crossing.c)
    .equ ARIA_CONTINUE_ID, KERNEL_ARRIVAL_ARIA_BIT | KERNEL_LOCAL_CONTINUE   @ 0xFFFE

    .section .text.aria_hooks, "ax", %progbits

@ ---------------------------------------------------------------------------------------------------------------------
@ aria_boot_blank_hook: prologue of sub_080006CC, which AgbMain calls once per boot just before its main loop. It
@ loads a font palette whose colour 0 is white into palette RAM; with the display left on by the hand-over
@ (DISPCNT = 0, no forced blank) the backdrop would show white until mode 4 darkens the screen. When an Aria arrival
@ 1..N or the kernel's continue entry (KERNEL_LOCAL_CONTINUE) is pending (peek only; the token stays for
@ aria_mode_reset), set BLDCNT = all layers and backdrop, brightness
@ decrease, and BLDY = 16 in hardware first. The first main-loop pass then copies the shadow registers that
@ aria_mode_reset has set to the same values, so the screen stays black until the room fades in.
@ patches.json writes a long jump (through r3) over 0x080006CC-0x080006D3:
@     push {r4, r5, lr} / sub sp, #4 / movs r3, #0 / str r3, [sp]
@ Those are re-done here and execution resumes at 0x080006D4. Registers: at the entry r0-r3 and r12 are free (no
@ arguments); kernel_peek_arrival clobbers r0-r3 and r12 only and uses no stack; lr is pushed first, as in vanilla.
@ The function relies on r3 == 0 from 0x080006D0 to its end (it never writes r3 again and stores it as the DMA fill
@ value), so r3 is set to 0 last and the jump back goes through r1, which 0x080006D6 overwrites before any read.
    .global aria_boot_blank_hook
    .type aria_boot_blank_hook, %function
    .thumb_func
aria_boot_blank_hook:
    push    {r4, r5, lr}                @ displaced
    sub     sp, #4                      @ displaced
    ldr     r3, =kernel_peek_arrival
    bl      .Lcall_r3                   @ r0 = pending id or 0xFFFF
    ldr     r1, =ARIA_CONTINUE_ID       @ the kernel's "continue from the checkpoint" into Aria: also black
    cmp     r0, r1
    beq     2f
    ldr     r1, =ARRIVAL_ARIA_FIRST
    subs    r0, r0, r1                  @ local - 1 for an Aria id; huge (unsigned) for Fusion ids, 0x8000 and 0xFFFF
    ldr     r1, =aria_arrival_count
    ldr     r1, [r1]
    cmp     r0, r1
    bhs     1f
2:
    ldr     r0, =REG_BLDCNT
    movs    r1, #0xFF                   @ BG0-3, OBJ, backdrop as first target; brightness decrease
    strh    r1, [r0]
    movs    r1, #16                     @ BLDY (0x04000054) = 16: fully dark
    strh    r1, [r0, #4]
1:
    movs    r3, #0                      @ displaced
    str     r3, [sp]                    @ displaced
    ldr     r1, =aria_boot_init_resume
    bx      r1
    .size aria_boot_blank_hook, . - aria_boot_blank_hook

@ ---------------------------------------------------------------------------------------------------------------------
@ aria_mode_reset_case: GameModeUpdate's case for game mode 0xD (reset).
@ GameModeUpdate (0x08000500) dispatches with `ldr r0, [table + mode*4]; mov pc, r0` (0x08000516-0x08000518). The
@ table entry for mode 0xD (0x08000558) is patched to this label with bit 0 clear: a Thumb `mov pc` keeps Thumb state.
@ The vanilla case is `bl GameModeResetUpdate; b 0x080005EE`. Here: call aria_mode_reset (C) and continue at
@ 0x080005EE (`adds r3, r0, #0`) with its result in r0, exactly like the vanilla case.
@ Registers: r0-r3 are dead at the case label (r3 = -1 is overwritten at 0x080005EE; r1 and r2 are written before
@ they are read on both paths after it). lr is free: GameModeUpdate pushed it at entry and the vanilla case's `bl`
@ overwrites it too. Stack: the C call uses the stack below GameModeUpdate's frame, as the vanilla call does.
    .global aria_mode_reset_case
    .type aria_mode_reset_case, %function
    .thumb_func
aria_mode_reset_case:
    ldr     r3, =aria_mode_reset
    bl      .Lcall_r3
    ldr     r1, =aria_gamemode_case_end
    bx      r1
    .size aria_mode_reset_case, . - aria_mode_reset_case

@ ---------------------------------------------------------------------------------------------------------------------
@ aria_door_exit_hook: inside the door loader sub_08010350 (called from menu state 3, sub-state 1, with the screen
@ already black: sub_08010244 set BLDCNT brightness decrease and BLDY 16 on the trigger frame).
@ patches.json puts a long jump (through r3) over 0x080104C8-0x080104CF, which held
@     movs r0, #1 / bl sub_08000F60 / (first half of) bl VBlankIntrWait
@ At that point r4 = the chosen door record (set by the search loop 0x08010434-0x0801045E; read again at 0x080104D2).
@ If the door is a linked crossing exit, jump to aria_leave (crossing.c), which writes Soma's live copy to the save
@ chip and hands the machine over (never returns). It runs on this function's stack (sp as at 0x080104C8); the save
@ API and Aria's slot save need well under 1 KiB of it. Otherwise re-do the displaced
@ instructions and resume at 0x080104D2 (`ldr r0, [r4]`), which loads the vanilla destination.
@ Registers: r0-r3, r12 and lr are dead at 0x080104C8 (the displaced calls clobber them anyway); r4-r9 are preserved
@ (the C call follows the AAPCS). lr: sub_08010350 pushed it at entry (0x08010350). Mode: the main loop runs in System
@ mode (cvaos asm/crt0.s), which kernel_handover accepts.
    .global aria_door_exit_hook
    .type aria_door_exit_hook, %function
    .thumb_func
aria_door_exit_hook:
    adds    r0, r4, #0                  @ door record
    ldr     r3, =aria_exit_target
    bl      .Lcall_r3
    ldr     r1, =KERNEL_NO_ARRIVAL
    cmp     r0, r1
    beq     1f
    ldr     r3, =aria_leave             @ Thumb C: writes the live copy, then kernel_handover(r0); never returns
    bx      r3
1:
    movs    r0, #1                      @ displaced
    ldr     r3, =aria_bg_sync           @ displaced: bl sub_08000F60
    bl      .Lcall_r3
    ldr     r3, =aria_vblank_intr_wait  @ displaced: bl VBlankIntrWait
    bl      .Lcall_r3
    ldr     r3, =aria_door_load_resume
    bx      r3
    .size aria_door_exit_hook, . - aria_door_exit_hook

@ ---------------------------------------------------------------------------------------------------------------------
@ aria_mode_guard_case: GameModeUpdate's case for game modes 0 (Konami logo), 1 (title), 2 (file select) and 5 (game
@ over). patches.json points those four jump-table entries here (bit 0 clear, as for aria_mode_reset_case). Calls
@ aria_mode_guard (crossing.c), which in a boot of the kernel's adventure never returns (death: kernel_restore_entry;
@ the others: kernel_reset_entry) and otherwise runs the vanilla update of the current mode and returns its result.
@ Continues at 0x080005EE with r0 = that result, exactly like the vanilla cases (`bl <update>; b 0x080005EE`).
@ Registers and stack: as aria_mode_reset_case.
    .global aria_mode_guard_case
    .type aria_mode_guard_case, %function
    .thumb_func
aria_mode_guard_case:
    ldr     r3, =aria_mode_guard
    bl      .Lcall_r3
    ldr     r1, =aria_gamemode_case_end
    bx      r1
    .size aria_mode_guard_case, . - aria_mode_guard_case

@ ---------------------------------------------------------------------------------------------------------------------
@ aria_save_slot_raw(slot): vanilla SaveData_SaveSlotToSram (0x08013620), whose first 8 bytes the A5 longjump
@ (patches.json "save-slot-commit") replaced with a jump to aria_native_save. Re-does the displaced
@     push {r4-r7, lr} / adds r5, r0, #0 / ldr r7, =<the ROM word holding gEwramData> / lsls r0, r5, #3
@ and resumes at 0x08013628 (`adds r0, r0, r5`). Called like the vanilla routine (Thumb, AAPCS: r0 = slot, returns
@ 0 or the failing address in r0). r3 is free: the vanilla routine first reads it after its `bl` at 0x08013636.
    .global aria_save_slot_raw
    .type aria_save_slot_raw, %function
    .thumb_func
aria_save_slot_raw:
    push    {r4, r5, r6, r7, lr}        @ displaced
    adds    r5, r0, #0                  @ displaced
    ldr     r7, =aria_ewram_base_word   @ displaced (the literal at 0x08013684, translated by the build)
    lsls    r0, r5, #3                  @ displaced
    ldr     r3, =aria_save_slot_resume
    bx      r3
    .size aria_save_slot_raw, . - aria_save_slot_raw

@ ---------------------------------------------------------------------------------------------------------------------
@ aria_sleep_gate: the SLEEP item of the pause menu (sub_0804BD38, its start). patches.json "sleep-refused" puts a
@ long jump over 0x0804BD8C-0x0804BD93, which held the vanilla rule "SLEEP only after the file has a save":
@     ldr r0, [r6, #0x18] / cmp r0, #0 / bne 0x0804BDA8 / ldr r0, =0x361
@ (r6 = the header of the file's slot that sub_08013700 read; +0x18 = its play time). In a boot of the kernel's
@ adventure SLEEP is **allowed** (the lead, 2026-11-15: "vanila's one shot restore from room entry"; m5 39): the
@ vanilla path then writes the file's live copy, where vanilla keeps its own suspend, and leaves play for Aria's
@ title, which in this image is the kernel's screen. aria_native_save records the one-shot suspend with the kernel.
@ Vanilla's own condition -- "not before the first save" -- is not asked in the adventure: the suspend writes the
@ live copy and the kernel's record, neither of which needs a save point first.
@ Until 2026-11-15 the adventure refused it with vanilla's message 0x360 (m1-aria-track.md 12.9);
@ AOF_ARIA_TEST_SLEEP_REFUSED is that behaviour, for the aria-checkpoint check's mutation. Outside the adventure
@ the vanilla rule is unchanged.
@ Registers: r0, r1, r3 are free here (both resume points load r0 first, r1 is next written by the `bl`); r4 (= 0,
@ stored by the question path) and r5-r7 are untouched.
    .global aria_sleep_gate
    .type aria_sleep_gate, %function
    .thumb_func
aria_sleep_gate:
.ifndef AOF_ARIA_TEST_SLEEP_ALLOWED     @ TEST ONLY (aria-checkpoint session B): the vanilla rule, to reach A5's refusal
    ldr     r0, =aria_adventure_word
    ldr     r0, [r0]
    ldr     r1, =ARIA_ADVENTURE_MAGIC
    cmp     r0, r1
.ifdef AOF_ARIA_TEST_SLEEP_REFUSED      @ TEST ONLY: the adventure's rule until 2026-11-15, refused with 0x360
    beq     1f
.else
    beq     2f                          @ m5 39: in the adventure SLEEP is allowed, and writes the live copy
.endif
.endif
    ldr     r0, [r6, #0x18]             @ vanilla: the file's play time at its last save
    cmp     r0, #0
    bne     2f
    ldr     r0, =0x361                  @ vanilla: "not before the first save"
    b       3f
1:
    ldr     r0, =0x360                  @ vanilla's other refusal message
3:
    ldr     r3, =aria_sleep_refuse_resume
    bx      r3
2:
    ldr     r3, =aria_sleep_allow_resume
    bx      r3
    .size aria_sleep_gate, . - aria_sleep_gate

.if AOF_WAY_BACK
@ ---------------------------------------------------------------------------------------------------------------------
@ aria_hook_scene_script: m7, the Samus playtest mode's way back (mode.c; docs/design/m7-samus-mode.md 8); since R2
@ (lane GF, docs/design/m14-goal-station.md 6) in every image with AOF_WAY_BACK.
@ Object20Update (0x0805B510), the update of every story scene, calls its script at 0x0805B596-0x0805B5A7:
@     ldr r1, =<script table 0x085266D8> / movs r2, #0x30 / ldrsh r0, [r4, r2] / lsls r0, r0, #2 / adds r0, r0, r1 /
@     ldr r1, [r0] / adds r0, r4, #0 / bl _call_via_r1
@ and goes on at 0x0805B5A8 (`adds r2, r0, #0`) with the script's result in r0. patches.json "mode-scene-script" (group
@ samus-mode until R2, now "define": "AOF_WAY_BACK") puts a long jump (through r3) over 0x0805B598-0x0805B59F; aria_mode_scene(entity) makes the call itself
@ (or answers in its place while the question is up) and execution goes on at 0x0805B5A8 with its result in r0.
@ Registers: r4 = the entity (Object20Update's, kept by the AAPCS call), r5 and r6 are kept likewise and not read again
@ before they are reloaded; r0-r3 are written by the vanilla call too. lr: Object20Update pushed it at its entry and
@ the vanilla `bl` overwrites it as well. The ldr r1 at 0x0805B596 still runs and is dead.
    .global aria_hook_scene_script
    .type aria_hook_scene_script, %function
    .thumb_func
aria_hook_scene_script:
    adds    r0, r4, #0                  @ the scene's entity
    ldr     r3, =aria_mode_scene
    bl      .Lcall_r3                   @ r0 = the script's result: the player's keys while the scene holds it
    ldr     r3, =aria_scene_script_resume
    bx      r3
    .size aria_hook_scene_script, . - aria_hook_scene_script
.endif

.Lcall_r3:
    bx      r3

    .pool
