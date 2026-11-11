@ elevator_hooks.s - the elevator arrival's entry point (Thumb). The logic is in elevator.c; design and evidence in
@ docs/design/m2-boundaries-elevators.md. Addresses are VANILLA Fusion addresses; the site's bytes are equal in the
@ MARS 0.14.1 base (same guard).

    .syntax unified
    .thumb

    .section .text.fusion_elevator_hooks, "ax", %progbits

@ ---------------------------------------------------------------------------------------------------------------
@ fusion_hook_elevator_arrive  <- longjump (r3) at 0x08064F04, RoomReset's tail (patch fusion-elevator-arrive)
@ Vanilla 0x08064F04-0x08064F0B:  strh r1, [r0] / ldrb r0, [r5, #1] / cmp r0, #23 / bne 0x08064F12
@ with r0 = 0x03001226 (the last of four halfwords cleared from 0x08064EF4), r1 = 0, r5 = &gSamusData (set at
@ 0x08064EA8 on every path that reaches here: the door tail, and the loaded-file path does not come here).
@ 0x08064F0C sets gDisableDoorsAndTanks = 0x80 for a riding Samus; 0x08064F12 is the epilogue (pop {r3-r5} first).
@ fusion_elevator_arrive() runs between the displaced store and the pose test, so an elevator arrival gets the same
@ gDisableDoorsAndTanks as a vanilla ride.
@ Free here: r2, r3 (not read before the epilogue's pop {r3, r4, r5}; the path through 0x08064F0C writes r1, r0).
@ r0/r1 are rewritten by the displaced code; r4/r5 are callee-saved by the C code (r5 is re-read below). lr was
@ pushed by RoomReset's prologue (0x08064AEC), so the C call may clobber it. No branch in RoomReset targets
@ 0x08064F06-0x08064F0B (read in the disassembly of 0x08064AEC-0x08064F33).
    .global fusion_hook_elevator_arrive
    .type fusion_hook_elevator_arrive, %function
    .thumb_func
fusion_hook_elevator_arrive:
    strh    r1, [r0]                    @ displaced
    ldr     r3, =fusion_elevator_arrive
    bl      9f
    ldrb    r0, [r5, #1]                @ displaced: gSamusData.pose
    cmp     r0, #23                     @ displaced: SPOSE_USING_ELEVATOR
    bne     1f                          @ displaced (bne 0x08064F12)
    ldr     r3, =fusion_roomreset_elev_doors
    bx      r3                          @ 0x08064F0C: gDisableDoorsAndTanks = 0x80, then the epilogue
1:  ldr     r3, =fusion_roomreset_epilogue
    bx      r3
9:  bx      r3
    .pool
    .size fusion_hook_elevator_arrive, . - fusion_hook_elevator_arrive
