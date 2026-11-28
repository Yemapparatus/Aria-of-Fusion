@ hooks.s - the Fusion unit's entry points from patched vanilla code (Thumb). The logic is in crossing.c.
@
@ Every routine here is reached from a guarded patch in patches.json. Addresses are VANILLA Fusion addresses
@ (Fusion is not moved in the image). Each routine says which vanilla instructions it displaced, re-does them as
@ mnemonics, and which registers are free at the site (checked against the disassembly of the vanilla ROM; see
@ docs/design/m1-fusion-track.md, section 3). Kernel routines are ARM: call them through a register
@ ("bl 9f" ... "9: bx r3"), as kernel.inc shows.

    .syntax unified
    .thumb
    .include "kernel.inc"

    .section .text.fusion_hooks, "ax", %progbits

@ ---------------------------------------------------------------------------------------------------------------
@ fusion_hook_init_dispcnt  <- longjump (r0) at 0x080007A0, InitializeGame
@ Vanilla 0x080007A0-0x080007A7:  movs r1, #0x80 / lsls r1, r1, #19 / movs r0, #0x80 / strh r0, [r1]
@ i.e. DISPCNT = forced blank, which shows WHITE for the ~17 frames of Fusion's start-up. When an arrival into
@ Fusion is pending (a crossing, or a cold-boot arrival) write DISPCNT = 0 instead: no layers, black backdrop (the
@ kernel left palette RAM zeroed, and ClearGfxRam zeroes it again). Without a pending Fusion arrival the vanilla value
@ is written, so a cold boot is unchanged.
@ Free here: r0-r3, r12 (r0/r1 are rewritten by the displaced code and reloaded at 0x080007A8/0x080007BA before any
@ read; r2/r3 are not read before 0x080007CC / the epilogue). lr was pushed by InitializeGame's prologue (0x08000798)
@ and is only used through that stack slot, so the call below may clobber it. The kernel peek uses no stack.
    .global fusion_hook_init_dispcnt
    .type fusion_hook_init_dispcnt, %function
    .thumb_func
fusion_hook_init_dispcnt:
    ldr     r3, =kernel_peek_arrival
    bl      9f                          @ r0 = pending id, or 0xFFFF (bit 15 set) when none / not Fusion
    lsrs    r0, r0, #15                 @ 0: Fusion arrival pending; 1: none, or Aria's
    lsls    r0, r0, #7                  @ 0 or 0x80 (DCNT_BLANK)
    movs    r1, #0x80                   @ displaced
    lsls    r1, r1, #19                 @ displaced: r1 = REG_DISPCNT
    strh    r0, [r1]                    @ displaced store, with the value chosen above
    ldr     r3, =fusion_init_after_dispcnt
    bx      r3
9:  bx      r3
    .pool
    .size fusion_hook_init_dispcnt, . - fusion_hook_init_dispcnt

@ ---------------------------------------------------------------------------------------------------------------
@ fusion_hook_init_tail  <- longjump (r3) at 0x0800088A, InitializeGame's epilogue (a 2-mod-4 site: 10 bytes)
@ Vanilla 0x0800088A-0x08000893:  add sp, #4 / pop {r3} / mov r8, r3 / pop {r4-r7} / pop {r0}
@ (and 0x08000894 bx r0, now unreachable). This is "AgbMain after InitializeGame" (AD-08 a): RAM is cleared, SRAM
@ read, the L+R test at 0x08000824 is done (so the kernel's L+R gate saw the token), and the stores of
@ 0x08000878-0x08000889 (input cleared, gDisableSoftReset = 0) have run. fusion_arrive() takes the arrival exactly
@ once and, for an arrival record, turns the state into "new game, about to load the arrival room".
@ r3 is free at the site (the displaced "pop {r3}" reloads it). The epilogue is re-done first, so the C call runs
@ with AgbMain's callee-saved registers restored; the C code preserves r4-r11 (AAPCS), and InitializeGame's return
@ value is unused (void).
    .global fusion_hook_init_tail
    .type fusion_hook_init_tail, %function
    .thumb_func
fusion_hook_init_tail:
    add     sp, #4                      @ displaced
    pop     {r3}                        @ displaced
    mov     r8, r3                      @ displaced
    pop     {r4, r5, r6, r7}            @ displaced
    ldr     r3, =fusion_arrive
    bl      9f
    pop     {r0}                        @ displaced: InitializeGame's saved lr
    bx      r0                          @ = vanilla 0x08000894: return to AgbMain (0x08000236)
9:  bx      r3
    .pool
    .size fusion_hook_init_tail, . - fusion_hook_init_tail

@ ---------------------------------------------------------------------------------------------------------------
@ fusion_hook_roomreset_door  <- longjump (r0) at 0x08064B80, RoomReset (new-game branch: gUnk_3000be3 == 0 and
@ not loading a file)
@ Vanilla 0x08064B80-0x08064B87:  movs r0, #0 / strb r0, [r4] / strb r0, [r5] / ldrb r1, [r1]
@ with r4 = &gPreviousCutscene, r5 = &gLastDoorUsed, r1 = &gCurrentDemo (loaded at 0x08064B6C-0x08064B70).
@ A new game always loads through door 0; an arrival must keep the door fusion_arrive() put in gLastDoorUsed, so
@ that RoomReset (0x08064DCC ff.) takes the room from that door and places Samus at its exit, exactly as for a
@ door transition. The flag is one-shot: it is cleared here, so the next new game behaves as vanilla. On the
@ arrival path fusion_arrival_pose() also turns the new game's "facing the screen" Samus (SamusInit ran just before,
@ in InitAndLoadGenerics) into a standing Samus facing into the room.
@ Free here: r0 (rewritten by the displaced code), r2, r3 (not read between 0x08064B88 and the call at 0x08064B9A,
@ which clobbers them; the path through 0x08064B92 is a call too). r1 is live (&gCurrentDemo) and is saved around
@ the C call; r4/r5 are callee-saved by the C code; lr was pushed by RoomReset's prologue (0x08064AEC).
    .global fusion_hook_roomreset_door
    .type fusion_hook_roomreset_door, %function
    .thumb_func
fusion_hook_roomreset_door:
    movs    r0, #0                      @ displaced
    strb    r0, [r4]                    @ displaced: gPreviousCutscene = 0
    ldr     r2, =fusion_xing_keep_door
    ldrb    r3, [r2]
    cmp     r3, #1                      @ exactly the value fusion_arrive() writes; anything else is vanilla
    beq     1f
    strb    r0, [r5]                    @ displaced (vanilla): gLastDoorUsed = 0
    b       2f
1:  strb    r0, [r2]                    @ arrival: keep gLastDoorUsed, clear the one-shot flag
    push    {r1}
    ldr     r3, =fusion_arrival_pose
    bl      9f
    pop     {r1}
    movs    r0, #0                      @ as after the displaced code
2:  ldrb    r1, [r1]                    @ displaced: r1 = gCurrentDemo
    ldr     r2, =fusion_roomreset_after_door
    bx      r2
9:  bx      r3
    .pool
    .size fusion_hook_roomreset_door, . - fusion_hook_roomreset_door

@ ---------------------------------------------------------------------------------------------------------------
@ fusion_hook_area_connection  <- longjump (r3) at 0x0806937C, entry of ConnectionCheckAreaConnection(y, x)
@ Vanilla 0x0806937C-0x08069383:  push {r4-r7, lr} / mov r7, sl / mov r6, r9 / mov r5, r8
@ fusion_try_exit(y, x) runs first. If Samus touches an AREA_CONNECTION door listed as a crossing exit, it starts
@ the fade towards the crossing and returns 1: we return TRUE to the caller as vanilla does after starting a
@ transition, and no vanilla code ever looks up sAreaConnections or sAreaDoorPointers for a destination (review
@ R-d). Otherwise the prologue is re-done and the vanilla body runs unchanged with the original y, x.
@ Free at the entry: r2, r3 (two arguments, r0 = y, r1 = x). The vanilla body writes r3 at 0x08069388 before reading
@ it. lr is the caller's return address and is restored before either path continues.
    .global fusion_hook_area_connection
    .type fusion_hook_area_connection, %function
    .thumb_func
fusion_hook_area_connection:
    push    {r0, r1, r4, lr}
    ldr     r3, =fusion_try_exit
    bl      9f                          @ r0 = 1: a crossing exit was started
    cmp     r0, #0
    bne     1f
    pop     {r0, r1, r4}                @ original arguments
    pop     {r3}
    mov     lr, r3                      @ the caller's return address
    push    {r4, r5, r6, r7, lr}        @ displaced
    mov     r7, sl                      @ displaced
    mov     r6, r9                      @ displaced
    mov     r5, r8                      @ displaced
    ldr     r3, =fusion_area_conn_body
    bx      r3
1:  add     sp, #8                      @ drop the saved arguments
    pop     {r4}
    pop     {r3}
    movs    r0, #1                      @ TRUE, as vanilla returns after starting an area transition
    bx      r3
9:  bx      r3
    .pool
    .size fusion_hook_area_connection, . - fusion_hook_area_connection

@ ---------------------------------------------------------------------------------------------------------------
@ fusion_hook_ingame_case0  <- InGameHandler's jump table, entry for gSubGameMode1 == 0 (word at 0x0800DD4C)
@ InGameHandler dispatches with "ldr r0, [r0]; mov pc, r0" (0x0800DD3E), so we arrive in Thumb state with r0 = our
@ address and r1 = the table base; vanilla case 0 (0x0800DD68) reloads r0 first and never reads r1. Case 0 is where
@ the next room is loaded (InitAndLoadGenerics), i.e. the first frame after the exit fade finished. If a crossing
@ exit is pending (fusion_xing_exit == 0x10000 | id, exactly), hand the machine over instead of loading a Fusion room; the screen is black at this point (the
@ fade ended with every palette black and BLDY at maximum darkness). kernel_handover never returns and is called in
@ System mode (Fusion's main loop runs in System mode: crt0 0x080000CC).
    .global fusion_hook_ingame_case0
    .type fusion_hook_ingame_case0, %function
    .thumb_func
fusion_hook_ingame_case0:
    ldr     r1, =fusion_xing_exit
    ldr     r0, [r1]
    lsrs    r1, r0, #16                 @ only the exact form fusion_try_exit writes (0x0001xxxx) counts as pending:
    cmp     r1, #1                      @ the slice is provisional kernel RAM (architecture 3.4), and a stray
    beq     1f                          @ non-zero word must not turn an ordinary door into a hand-over
    ldr     r0, =fusion_ingame_case0    @ vanilla case 0
    bx      r0
1:  lsls    r0, r0, #16
    lsrs    r0, r0, #16                 @ r0 = arrival id
    ldr     r1, =fusion_leave           @ writes the live copy, marks it, then kernel_handover(r0): never returns
    bx      r1
    .pool
    .size fusion_hook_ingame_case0, . - fusion_hook_ingame_case0

@ ---------------------------------------------------------------------------------------------------------------
@ fusion_hook_roomreset_loading  <- longjump (r0) at 0x08064D50, RoomReset's "if (gIsLoadingFile)" test (mf room.c)
@ Vanilla 0x08064D50-0x08064D57:  movs r0, #0 / ldrsb r0, [r1, r0] / cmp r0, #0 / beq 0x08064E28
@ with r1 = &gIsLoadingFile (mov r1, sl at 0x08064D4E). Non-zero: 0x08064D58 (the Main Deck room 0 special case,
@ then return with the saved position). Zero: 0x08064E28, the door tail: camera reset, Samus placed at
@ gLastDoorUsed's exit. That tail reads r2 (must be 0: it is stored as the camera's x and y; r2 is 0 here, the end
@ value of the counter loop at 0x08064D2C-0x08064D3C) and r4 (the door record, callee-saved by C).
@ A resumed arrival (fusion_xing_resume == 1, exactly) takes the door tail with gIsLoadingFile cleared
@ (fusion_resume_place); everything else is vanilla.
@ Free here: r0 (rewritten by the displaced code), r3 (written at 0x08064E3C before any read; not read at 0x08064D58
@ ff. before 0x08064D78's branch to the epilogue, which pops it), r1 (reloaded on both paths: 0x08064E2A,
@ 0x08064D58 loads r0 and the path writes r1 before reading it). lr was pushed by RoomReset's prologue (0x08064AEC).
    .global fusion_hook_roomreset_loading
    .type fusion_hook_roomreset_loading, %function
    .thumb_func
fusion_hook_roomreset_loading:
    ldr     r0, =fusion_xing_resume
    ldrb    r0, [r0]
    cmp     r0, #1
    beq     2f
    cmp     r0, #2                      @ R2 playtest, lane SW: a swap's resume away from a pad (crossing.c
    beq     3f                          @ fusion_resume_swap): the saved position, in Main Deck room 0 too
    movs    r0, #0                      @ displaced
    ldrsb   r0, [r1, r0]                @ displaced: gIsLoadingFile
    cmp     r0, #0                      @ displaced
    beq     1f                          @ displaced (beq 0x08064E28)
    ldr     r0, =fusion_roomreset_loading
    bx      r0
1:
.if AOF_HERO_UNITS && AOF_SAVE_LAYER
    ldr     r3, =fusion_swap_blocks_room_load   @ R2 batch 14, lane SW (blocks.c): an ordinary room load: a swap's
    bl      9f                          @ kept blocks are Fusion's own again (batch 16, lane K: only after a swap)
    movs    r2, #0                      @ the door tail's camera x/y value, as on the vanilla path
.endif
    ldr     r0, =fusion_roomreset_door_tail
    bx      r0
2:  ldr     r3, =fusion_resume_place
    bl      9f
    movs    r2, #0                      @ the door tail's camera x/y value, as on the vanilla path
    ldr     r0, =fusion_roomreset_door_tail
    bx      r0
@ R2 playtest, lane SW (docs/design/m15-swap-anywhere.md 2): the byte is taken (cleared); with gIsLoadingFile set, on
@ to the loaded file's return (0x08064D78: `b 0x08064F12`) past the Main Deck room 0 case, which would put the hero
@ at the ship's spot (measured: x 1600 for 676, tools/spikes/swap-anywhere/room0_probe.py); in any other room that
@ case does nothing, so this is vanilla there. Without gIsLoadingFile (a stale byte): the vanilla test.
3:  ldr     r0, =fusion_xing_resume
    movs    r3, #0
    strb    r3, [r0]
    movs    r0, #0
    ldrsb   r0, [r1, r0]                @ gIsLoadingFile
    cmp     r0, #0
    beq     1b
    ldr     r0, =fusion_roomreset_saved_return
    bx      r0
9:  bx      r3
    .pool
    .size fusion_hook_roomreset_loading, . - fusion_hook_roomreset_loading

@ ---------------------------------------------------------------------------------------------------------------
@ fusion_hook_spriteload  <- longjump (r0) at 0x0800F6B4, entry of SpriteLoadAllData(void) (called only from
@ InitAndLoadGenerics, after RoomLoad)
@ Vanilla 0x0800F6B4-0x0800F6BB:  push {lr} / ldr r0, =gPauseScreenFlag (literal 0x0800F72C) / ldrb r0, [r0] /
@ lsls r0, r0, #24
@ On a resumed arrival (fusion_xing_loading_fix == 1, exactly) gIsLoadingFile is set back to 1 first, so the sprite
@ globals restored from the save are kept and the rest of the first room load runs as for a loaded file.
@ Lane PC (2026-11-22): fusion_elevator_ride_in() (elevator.c) first: an elevator arrival is moved three blocks back
@ along its ride here, after RoomLoad has set the camera, as vanilla's RoomLoad tail moves a rider.
@ Free here: r0-r3 (a void function's entry; the body writes r1 and r2 before reading them, 0x0800F6D0/0x0800F6DA).
@ lr is pushed first (displaced), so the C call may clobber it; the body's pop {pc} returns to InitAndLoadGenerics.
    .global fusion_hook_spriteload
    .type fusion_hook_spriteload, %function
    .thumb_func
fusion_hook_spriteload:
    push    {lr}                        @ displaced
    ldr     r3, =fusion_elevator_ride_in
    bl      8f
    ldr     r1, =fusion_xing_loading_fix
    ldrb    r0, [r1]
    cmp     r0, #1
    bne     1f
    movs    r0, #0
    strb    r0, [r1]                    @ one-shot
    ldr     r1, =gIsLoadingFile
    movs    r0, #1
    strb    r0, [r1]
1:  ldr     r0, =gPauseScreenFlag       @ displaced (the vanilla literal's value)
    ldrb    r0, [r0]                    @ displaced
    lsls    r0, r0, #24                 @ displaced
    ldr     r1, =fusion_spriteload_body
    bx      r1
8:  bx      r3
    .pool
    .size fusion_hook_spriteload, . - fusion_hook_spriteload

@ ---------------------------------------------------------------------------------------------------------------
@ fusion_hook_checkload  <- longjump (r3) at 0x08080664, entry of Sram_CheckLoadSaveFile(void)
@ Vanilla 0x08080664-0x0808066B:  push {r4-r6, lr} / ldr r2, =gButtonAssignments (literal 0x080806BC) /
@ ldr r0, =sDefaultButtonAssignments (literal 0x080806C0) / ldr r1, [r0, #4]
@ fusion_file_select_load() first (it acts only in the file select's game mode), then the displaced code.
@ Free here: r0-r3 (a void function's entry; the displaced code writes r0-r2, and the body's first use of r3 is the
@ ldm at 0x08080678, which writes it). lr is pushed first, so the C call may clobber it; r4-r6 are callee-saved by C.
    .global fusion_hook_checkload
    .type fusion_hook_checkload, %function
    .thumb_func
fusion_hook_checkload:
    push    {r4, r5, r6, lr}            @ displaced
    ldr     r3, =fusion_file_select_load
    bl      9f
    ldr     r2, =gButtonAssignments     @ displaced (the vanilla literal's value)
    ldr     r0, =sDefaultButtonAssignments  @ displaced (the vanilla literal's value)
    ldr     r1, [r0, #4]                @ displaced
    ldr     r3, =fusion_checkload_body
    bx      r3
9:  bx      r3
    .pool
    .size fusion_hook_checkload, . - fusion_hook_checkload

@ ---------------------------------------------------------------------------------------------------------------
@ The front end (2026-11-11; docs/design/m1-fusion-track.md section 15): AgbMain's game-mode jump table.
@ AgbMain (0x08000230) dispatches gMainGameMode with "ldr r0, [r0]; mov pc, r0" (0x08000262-0x08000264) through the
@ table at 0x08000278. We arrive in Thumb state with r0 = our address and r1 = the table slot; every vanilla case
@ entry below loads its own registers first and reads neither r0 nor r1 (read in the disassembly: 0x080002B4
@ ldr r5, 0x080003AC ldr r6, 0x08000548 bl, 0x080005E4 bl, 0x08000624 ldr r4), so the vanilla paths only need the
@ jump. r4-r6 are AgbMain's and are left alone. The kernel's entries are ARM and never return: entered with bx
@ through r3 (even address), from System mode in the main loop. The patched words are even, like vanilla's.
@ AOF_FRONT_END and AOF_SAVE_LAYER are build defines (--defsym, 0 or 1).

@ GAME_MODE_GAME_OVER (8): every death ends here after Fusion's own death sequence (the dying pose's last palette step
@ sets the mode, mf src/samus.c; a failed escape and the SR388 collision reach it through their cutscenes). The
@ checkpoint is restored by the kernel; Fusion's game-over screen never runs. This patch is in group "save" (left out
@ with the save layer), so the hook always diverts.
    .global fusion_hook_mode_game_over
    .type fusion_hook_mode_game_over, %function
    .thumb_func
fusion_hook_mode_game_over:
    ldr     r3, =kernel_restore_entry
    bx      r3                          @ ARM, never returns: black, restore, continue the checkpoint's engine
    .pool
    .size fusion_hook_mode_game_over, . - fusion_hook_mode_game_over

@ Front-end image: the mode goes to the kernel's screen (kernel_reset_entry). Otherwise: the vanilla case, as before.
    .macro mode_to_front_end name, vanilla
    .global \name
    .type \name, %function
    .thumb_func
\name:
.if AOF_FRONT_END
    ldr     r3, =kernel_reset_entry
    bx      r3                          @ ARM, never returns
.else
    ldr     r0, =\vanilla
    bx      r0
.endif
    .pool
    .size \name, . - \name
    .endm

@ GAME_MODE_SOFT_RESET (2): the chord A+B+START+SELECT (SoftresetCheck 0x080008B4), the game-over "quit", the end of
@ the credits.
    mode_to_front_end fusion_hook_mode_soft_reset, fusion_mode_soft_reset
@ Backstops (architecture 4.5): Fusion's title (0), erase-all-saves menu (6) and file select (7).
    mode_to_front_end fusion_hook_mode_title, fusion_mode_title
    mode_to_front_end fusion_hook_mode_erase_sram, fusion_mode_erase_sram
    mode_to_front_end fusion_hook_mode_file_select, fusion_mode_file_select

.if AOF_SHIP_DEPART
@ ---------------------------------------------------------------------------------------------------------------
@ m7, the ship's departure (crossing.c fusion_ship_depart, fusion_mode_depart_frame; docs/design/m7-samus-mode.md;
@ since R1 lane S2 reached through the ship's prompt, swap.c, and in every image with AOF_SHIP_DEPART).
@ fusion_hook_mode_ending <- AgbMain's jump-table word for GAME_MODE_ENDING (9) at 0x0800029C (patch
@ fusion-mode-ending). Reached by its 'mov pc, r0' dispatch: the departure's check first (returns while the cutscene
@ goes on; hands over and never returns at its end), then vanilla's case at 0x0800069C.
    .global fusion_hook_mode_ending
    .type fusion_hook_mode_ending, %function
    .thumb_func
fusion_hook_mode_ending:
    ldr     r3, =fusion_mode_depart_frame
    bl      2f
    ldr     r0, =fusion_mode_ending
    bx      r0
2:  bx      r3
    .pool
    .size fusion_hook_mode_ending, . - fusion_hook_mode_ending
.endif

.if AOF_WAY_BACK
@ ---------------------------------------------------------------------------------------------------------------
@ m7, the Samus playtest mode's way back (docs/design/m7-samus-mode.md 8.4); since R2 (lane GF,
@ docs/design/m14-goal-station.md 6) in every image with AOF_WAY_BACK.
@ fusion_hook_gunship_init <- longjump (r1) at 0x0801FC6C, GunshipInit's first test of
@ `if (!gIsLoadingFile && !gUnk_3000be3 && !gDebugFlag)` (patch fusion-mode-gunship-release; m7-samus-mode.md 8.4).
@ Displaced: ldr r0, =gIsLoadingFile (its literal at 0x0801FCC0) / ldrb r0, [r0] / lsls r0, r0, #24 / asrs r0, r0, #24.
@ When the way back's return arrival asked for it (crossing.c FUSION_MODE_RELEASE, 0x03006371), the request is
@ cleared and the init goes on at 0x0801FC8C, the new game's branch (gunship pose 0x18, Samus SPOSE_ON_SAVE_PAD): the
@ ship lowers her as at the mode's start. Otherwise the displaced test and on at 0x0801FC74 (`cmp r0, #0`).
@ Registers: r0 is the test's own; r1 is written before it is read on every path from both resume points
@ (0x0801FC8C `adds r1, r4, #0`; 0x0801FCE0 and the branch at 0x0801FCEC set it before the store at 0x0801FCF2).
    .global fusion_hook_gunship_init
    .type fusion_hook_gunship_init, %function
    .thumb_func
fusion_hook_gunship_init:
    ldr     r0, =0x03006371             @ FUSION_MODE_RELEASE
    ldrb    r1, [r0]
    cmp     r1, #0
    beq     1f
    movs    r1, #0
    strb    r1, [r0]
    ldr     r1, =fusion_gunship_init_newgame
    bx      r1
1:  ldr     r0, =gIsLoadingFile         @ displaced
    ldrb    r0, [r0]                    @ displaced
    lsls    r0, r0, #24                 @ displaced
    asrs    r0, r0, #24                 @ displaced
    ldr     r1, =fusion_gunship_init_resume
    bx      r1
    .pool
    .size fusion_hook_gunship_init, . - fusion_hook_gunship_init
.endif

.ifdef AOF_FUSION_MARS
@ ---------------------------------------------------------------------------------------------------------------
@ MARS base only (assembled when the build defines AOF_FUSION_MARS: layout.json "fusion_bases"; m1-mars-base.md).
@ fusion_hook_mars_exitpos  <- longjump (r0) at 0x08064E38, RoomReset's door tail (patch fusion-mars-exit-pos)
@ MARS bytes 0x08064E38-0x08064E3F (MARS src/randomizer/start-location.s, read by disassembly of the patched ROM):
@ ldr r5, =gSamusData / bl SetSamusExitPos (MARS address 0x0808E6D4) / b 0x08064E5C
@ SetSamusExitPos puts Samus at the door's exit (the vanilla formula, r4 = door, r5 = gSamusData) on every room
@ load except the first of a game (gUnk_3000be3 == 0), where it puts her at MARS's StartingLocation and starts that
@ room's music. Every arrival is such a first room load, so an arrival (fusion_xing_place set) is placed here by
@ fusion_mars_exit_pos() instead; every other room load runs MARS's routine exactly as before.
@ Free here: r0-r3 (MARS's own call clobbers them; 0x08064E5C reloads r0, r1, r2 before reading them). r4 (door
@ record) and r5 (gSamusData, read at 0x08064E70) are callee-saved by the C code and set before either call. lr was
@ pushed by RoomReset's prologue (0x08064AEC); MARS's code at this site is a bl too.
    .global fusion_hook_mars_exitpos
    .type fusion_hook_mars_exitpos, %function
    .thumb_func
fusion_hook_mars_exitpos:
    ldr     r5, =gSamusData             @ displaced: ldr r5, =SamusState
    adds    r0, r4, #0                  @ the door record
    ldr     r3, =fusion_mars_exit_pos
    bl      9f                          @ r0 = 1: an arrival, placed
    cmp     r0, #0
    bne     1f
    ldr     r3, =mars_SetSamusExitPos   @ displaced: bl SetSamusExitPos (needs r4, r5)
    bl      9f
1:  ldr     r0, =fusion_roomreset_exitpos_done   @ displaced: b 0x08064E5C
    bx      r0
9:  bx      r3
    .pool
    .size fusion_hook_mars_exitpos, . - fusion_hook_mars_exitpos
.endif
