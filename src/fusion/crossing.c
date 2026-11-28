/* crossing.c - Fusion's side of a crossing: arriving in a room from the kernel's pending-arrival token, and leaving
 * through a listed exit door. Reached from the assembly entry points in hooks.s (one per patched site).
 *
 * All addresses in comments are VANILLA Fusion addresses (Fusion is not moved in the image). Engine names follow
 * the mf decomp. Design, register-safety proofs, measurements and limits: docs/design/m1-fusion-track.md.
 *
 * Fusion base (2026-11-11): vanilla Fusion, or MARS's 0.14.1 base patch when the build defines AOF_FUSION_MARS
 * (layout.json "fusion_bases"; the differences are marked "MARS base" and designed in docs/design/m1-mars-base.md).
 * Since the shared-save stage, progress survives a
 * crossing: leaving writes Samus's complete save state, built by Fusion's own save code, to the live copy (the backup
 * slot of the file in use) and marks it valid in the kernel directory; arriving resumes from that copy the way
 * Fusion's file select continues a file, or starts Fusion's new game when no valid live copy exists. Design and
 * proofs: docs/design/m1-fusion-track.md, section 14. */
#include "kernel.h"
#include "crossings.h"

static void native_apply(void);       /* Samus's record at an arrival (below, with native_store) */
#if AOF_GOAL_FUSION
extern void fusion_goal_arrive(void);  /* gomode.c: go mode's two counts, at every start-up with an entry */
extern u32 fusion_goal_closed_target(u32 area, u32 room, u32 door);   /* gomode.c: the point of no return */
extern u32 fusion_goal_mimic_seen(void);  /* gomode.c: world flag bit 3 once the mimic is beaten */
#endif
static void fusion_foreign_drain(void);  /* m14: the foreign record at an arrival (below, after native_apply) */

/* ---- Engine symbols (src/fusion/symbols.txt) ---- */
/* A door record (mf include/structs/connection.h, struct Door) is read as bytes: [0] type, [1] srcRoom, [2] xStart,
 * [3] xEnd, [4] yStart, [5] yEnd, [6] dstDoor, [7] xExit (s8), [8] yExit (s8); records are 12 bytes apart and a list
 * ends at type 0 (DOOR_TYPE_NONE). */
#define DOOR_STRIDE 12
#define DOOR_TYPE_MASK 0x0F
#define DOOR_TYPE_NONE 0
#define DOOR_TYPE_AREA_CONNECTION 1
#define AREA_NORMAL_COUNT 7

extern const u8 *const sAreaDoorPointers[];
extern const u32 sDefaultButtonAssignments[2];
extern const u32 sDefaultBootDebugOptions[3];

extern void Sram_InitSaveFile(void);
extern u32 SetLanguage(u32 step);
extern void ColorFadingStart(u32 type);
extern void ColorEffectCopyPalramToEwramPal2And1(void);
extern void FadeAllSounds(u32 timer);
extern void PlayRoomMusicTrack(u32 area, u32 room);
extern void CheckPlayNewMusicTrack(void);

extern volatile u8 gDebugFlag, gMonochromeFading, gDisableMusicFlag, gSkipDoorTransition, gDisableSoftReset;
extern volatile u8 gDisablePauseFlag, gCurrentArea, gCurrentRoom, gLastDoorUsed, gMaxInGameTimeFlag;
extern volatile u8 gPauseScreenFlag, gUnk_3000b85, gEventCounter, gIsLoadingFile, gCurrentCutscene;
extern volatile u8 gSubGameMode2, gUnk_3000be3, gDisableDrawingSamusAndScrollingFlag;
extern volatile u8 gGameCompletion[3];
extern volatile s16 gMainGameMode, gSubGameMode1, gSamusDoorPositionOffset;
extern volatile u16 gButtonInput, gButtonInputCopy, gChangedInput;
extern volatile u32 gButtonAssignments[2];
extern volatile u32 gBootDebugOptions[3];

/* Unit RAM (symbols.txt): zero-filled by InitializeGame at every start-up. */
extern volatile u32 fusion_xing_exit;      /* 0 = none, else 0x10000 | arrival id */
extern volatile u8 fusion_xing_keep_door;  /* 1 = the next new-game room load keeps gLastDoorUsed */
extern volatile u8 fusion_xing_arrival;    /* local index of the arrival being set up */
extern volatile u8 gEquipment_securityHatchLevel;
extern volatile u8 fusion_xing_resume;     /* 1 = the arrival resumes a live copy: RoomReset places Samus at the door;
                                            * 2 = a swap's resume away from a pad: the saved position, room 0 too */
extern volatile u8 fusion_xing_loading_fix; /* 1 = SpriteLoadAllData must see gIsLoadingFile = 1 again (resume) */

/* ---- Fusion's save code (mf asm/disasm_0x0807e678.s, src/sram_misc.c, src/sram/sram.c) ----
 * A file f (0..2) has a 0x1200-byte main copy and a backup copy, both in SRAM and mirrored in EWRAM; every routine
 * below works on file gMostRecentSaveFile. In the shared-save layout the backup slot of file f (f = 0, 1) is the
 * file's live copy (findings 5.3, patch F2). */
#define SAVE_FILE_SIZE 0x1200
#define SAVE_FILE_WORDS (SAVE_FILE_SIZE / 4)
#define FILE_INFO_STRIDE 20                 /* gFileInfo_03000B94: 20 bytes per file, +0 "exists" */
extern void *const sSaveDataEwramPointers[3];        /* EWRAM main copies (mirror of the SRAM main slots) */
extern void *const sSaveDataEwramBackupPointers[3];  /* EWRAM backup copies */
extern void *const sSaveDataSramBackupPointers[3];   /* SRAM backup slots: the live copies of files 0 and 1 */
extern void SramWriteUnchecked(const void *src, void *dst, u32 size);  /* copy; runs its loop from the stack */
extern void *SramCheck(const void *src, const void *dst, u32 size);    /* compare; loop on the stack; 0 = equal */
extern void SramWrite_WorldData(void);          /* maps, never-reform blocks, tanks -> EWRAM main copy + 0x300 */
extern void SramWrite_ToEwram(void);            /* everything else, magic, checksum -> EWRAM main copy */
#ifdef AOF_FUSION_MARS
/* MARS base: MARS reuses 0x0807FB48 for the opposite copy (backup over main, for its game-over reload), so the exit
 * does that routine's two steps itself (fusion_leave). */
extern void WriteMostRecentFileBackupToSram(void); /* SramWrite(EWRAM backup of the file in use -> its backup slot) */
extern volatile s16 gSamusData_position[2];       /* gSamusData + 0x16: xPosition, yPosition (sub-pixels) */
extern volatile u8 fusion_xing_place;             /* 1 = fresh arrival, 2 = resumed: place Samus at the door */
#define FUSION_PLACE_FRESH 1
#define FUSION_PLACE_RESUMED 2
#else
extern void Sram_BackupCurrentFile_Unused(void); /* EWRAM main -> EWRAM backup, then the backup slot := it (SramWrite) */
#endif
extern u32 unk_7fdb0(u32 backup);               /* 0 if the EWRAM main (0) / backup (1) copy passes checksum and magic */
extern void Sram_CheckLoadSaveFile(void);       /* the file select's "start this file": new game or load */
extern void *const sSaveDataSramPointers[3];    /* SRAM main slots: the committed copies of files 0 and 1 */
extern void WriteMostRecentFileToSram(void);    /* SramWrite(EWRAM main copy of the file in use -> its main slot) */
extern volatile u8 fusion_save_flag_3000b90;    /* set by Sram_QuickSave stage 0 (saved at file offset 0x1C) */
extern volatile u8 gMostRecentSaveFile;
extern volatile u8 gFileInfo_03000B94[3 * FILE_INFO_STRIDE];
extern volatile s16 gSamusData_velocity[2];    /* gSamusData + 0x1A: xVelocity, yVelocity */
extern volatile u8 gSamusData_anim[2];          /* gSamusData + 0x21: animationDurationCounter, currentAnimationFrame */
#define GAME_MODE_FILE_SELECT_OR_INTRO 7

#define GAME_MODE_IN_GAME 1
#define SUB_GAME_MODE_PLAYING 2
#define SUB_GAME_MODE_LOADING_ROOM 3
#define COLOR_FADING_BLACK 2        /* fades everything, the HUD too, and ends at full darkness */
#define EXIT_SOUND_FADE 16          /* FadeAllSounds timer, about the length of the black fade */

#define REG_KEYINPUT (*(volatile u16 *)0x04000130)
#define KEY_MASK 0x03FF
#define KEY_RIGHT 0x0010
#define KEY_LEFT 0x0020
#define SPOSE_STANDING 0
#define SPOSE_MORPH_BALL 13             /* mf include/constants/samus.h, enum SamusPose */
#define SPOSE_CROUCHING 7               /* R2 lane SW (resume_pose) */
#define SPOSE_LOADING_SAVE 0x3D

/* gSamusData fields (mf include/structs/samus.h: pose at +0x01, direction at +0x12). */
extern volatile u8 gSamusData_pose;
extern volatile u16 gSamusData_direction;

/* Test images only: send every listed exit to this arrival instead of its linked one (e.g. 0x0002 for a
 * Fusion -> Fusion crossing that measures a real hand-over into a Fusion arrival). Not set in normal builds. */
#ifndef AOF_FUSION_TEST_EXIT_TARGET
#define AOF_FUSION_TEST_EXIT_TARGET CROSSING_NO_ARRIVAL
#endif
/* Test images only: treat every exit as unlisted, so the vanilla path behind the exit hook can be exercised on the
 * very door the hook would otherwise take (tools/emu_checks/fusion_crossing.py, fusion-unlisted-doors). */
#ifndef AOF_FUSION_TEST_IGNORE_EXITS
#define AOF_FUSION_TEST_IGNORE_EXITS 0
#endif

/* The pose an arriving Samus takes at door record d: a one-block passage (trigger box one block wide and one block
 * high, the three Main Deck - sector passages, docs/design/m2-boundaries-fusion.md) is a 16-pixel tunnel, so she
 * arrives as a morph ball, as she would through it in vanilla; anywhere else she stands. */
static u32 arrival_pose_at(const u8 *d)
{
#ifdef AOF_FUSION_TEST_PASSAGE_STANDING
    /* TEST ONLY (x-passages' mutation passage-stand, m14-crossings.md 8): the one-block fix undone */
    return SPOSE_STANDING;
#endif
    if (d != 0 && d[2] == d[3] && d[4] == d[5])
        return SPOSE_MORPH_BALL;
    return SPOSE_STANDING;
}

static const u8 *door_at(u32 area, u32 index)
{
    const u8 *d = sAreaDoorPointers[area];
    u32 i;

    for (i = 0; i < index; i++, d += DOOR_STRIDE)
        if (d[0] == DOOR_TYPE_NONE)
            return 0;               /* index past the end of the list */
    return d[0] == DOOR_TYPE_NONE ? 0 : d;
}

/* Exchange file f's EWRAM main and backup copies, word by word (0x1200 bytes each). */
static void swap_copies(u32 f)
{
    u32 *m = (u32 *)sSaveDataEwramPointers[f];
    u32 *b = (u32 *)sSaveDataEwramBackupPointers[f];
    u32 i, t;

    for (i = 0; i < SAVE_FILE_WORDS; i++) {
        t = m[i];
        m[i] = b[i];
        b[i] = t;
    }
}

/* Resume file f from its live copy, through Fusion's own load path. Returns 1 if Fusion loaded it.
 * 1. Read the live copy (SRAM backup slot) into the EWRAM backup copy with Fusion's own reader (SramWriteUnchecked,
 *    whose loop runs from the stack), so the result never depends on what the boot-time validation left there.
 * 2. Validate it with Fusion's own test (checksum and magic, unk_7fdb0(1)). A bad copy is not loaded.
 * 3. Fusion loads a file from its EWRAM main copy (SramRead_FromEwram, SramRead_WorldData). Swap main and backup,
 *    let Sram_CheckLoadSaveFile run exactly as the file select's "continue" does (gIsLoadingFile = 1, equipment,
 *    events, maps, timer, music, sprite globals; Samus's pose becomes "loading a save"), then swap back, so both
 *    EWRAM copies again equal their SRAM slots: the committed copy (main) and the live copy (backup). */
static u32 fusion_load_live(u32 f)
{
    gMostRecentSaveFile = (u8)f;
    SramWriteUnchecked(sSaveDataSramBackupPointers[f], sSaveDataEwramBackupPointers[f], SAVE_FILE_SIZE);
    if (unk_7fdb0(1) != 0)
        return 0;
    swap_copies(f);
    gFileInfo_03000B94[f * FILE_INFO_STRIDE] = 1;   /* "exists": the load branch (already 1 for a valid copy) */
    Sram_CheckLoadSaveFile();
    swap_copies(f);
    return gIsLoadingFile == 1;
}

/* Input latch: keys held through the hand-over are not new presses (no pause menu from a held START). */
static void latch_held_keys(void)
{
    gButtonInputCopy = (u16)(KEY_MASK & ~REG_KEYINPUT);
    gChangedInput = 0;
}

/* Entry kind "continue" (KERNEL_LOCAL_CONTINUE, docs/design/m1-front-end.md section 5): the kernel restored the
 * checkpoint of the active adventure file (live := committed for both engines) and the checkpoint was made in Fusion.
 * Load Fusion's committed copy (the file's main slot) exactly the way Fusion's own file select continues a file
 * (mf asm/disasm_0x0809deb4.s 0x0809EF24: gMostRecentSaveFile = the file, Sram_CheckLoadSaveFile, then game mode
 * IN_GAME with sub-modes 0): equipment, story, maps, timer, music and Samus herself come from the save, and the first
 * room load keeps the saved room and position (RoomReset's loaded-file branch): Samus stands on the save pad she saved
 * at, in Fusion's own "loading a save" pose. The slot is read from the chip with Fusion's own reader first, so the
 * result never depends on what the boot-time validation left in EWRAM. A copy that fails Fusion's own test cannot be
 * continued; the kernel's screen is then the safe way out (never a loop through a restore). */
void fusion_continue(void)
{
    u32 file = kernel_save_active_file();

    SetLanguage(0);                 /* title step 0: English (USA build), as for an arrival */
    gMostRecentSaveFile = (u8)file;
    SramWriteUnchecked(sSaveDataSramPointers[file], sSaveDataEwramPointers[file], SAVE_FILE_SIZE);
    if (unk_7fdb0(0) != 0)
        kernel_reset_entry();
    gFileInfo_03000B94[file * FILE_INFO_STRIDE] = 1;    /* "exists": Sram_CheckLoadSaveFile's load branch */
    Sram_CheckLoadSaveFile();       /* gIsLoadingFile = 1, SramLoad_CurrentSave, the flags a started file clears */
    if (gIsLoadingFile != 1)
        kernel_reset_entry();
    gCurrentCutscene = 0;
    latch_held_keys();
    gSubGameMode1 = 0;
    gSubGameMode2 = 0;
    gMainGameMode = GAME_MODE_IN_GAME;
}

/* What the title and file select would have done for "new file" (Sram_CheckLoadSaveFile's new-file branch,
 * 0x08080664-0x080806D8 and 0x080806E0-0x08080716). fusion_arrive's fresh start; since batch 14 also a warp's into a
 * file whose checkpoint holds no copy of Fusion (fusion_warp_start). */
static void new_file_state(void)
{
    gButtonAssignments[0] = sDefaultButtonAssignments[0];
    gButtonAssignments[1] = sDefaultButtonAssignments[1];
    gBootDebugOptions[0] = sDefaultBootDebugOptions[0];
    gBootDebugOptions[1] = sDefaultBootDebugOptions[1];
    gBootDebugOptions[2] = sDefaultBootDebugOptions[2];
    gIsLoadingFile = 0;
    Sram_InitSaveFile();
    gGameCompletion[0] = 0;
    gGameCompletion[1] = 0;
    gGameCompletion[2] = 0;
    gUnk_3000be3 = 0;               /* the next room load is the first of a game: graphics, Samus, HUD from scratch */
    gMonochromeFading = 0;
    gDisableSoftReset = 0;
    gMaxInGameTimeFlag = 0;
    gDisableMusicFlag = 0;
    gSkipDoorTransition = 0;
    gPauseScreenFlag = 0;
    gUnk_3000b85 = 0;
    gDisablePauseFlag = 0;
    gSamusDoorPositionOffset = 0;
    gDebugFlag = 0;
}

#if AOF_HERO_UNITS && AOF_SAVE_LAYER
/* Round R1, lane S (docs/design/m14-swap.md 5.1): the kernel's "resume" entry (KERNEL_LOCAL_RESUME), which a swap at
 * a save station hands over to (swap.c, fusion_leave below). Fusion has no suspend of its own, so in Fusion this entry
 * means exactly that: the active file's LIVE copy, which the swap has just written, loaded the way fusion_continue
 * loads the committed one (fusion_load_live: Fusion's own reader and test, then Sram_CheckLoadSaveFile, so
 * gIsLoadingFile = 1). The first room load then keeps the saved room and position (RoomReset's loaded-file branch):
 * the incoming hero stands on the save pad where the outgoing one stood, in Fusion's "loading a save" pose. Samus's
 * kit is then taken from her record when she is the incoming hero (native_apply, as at an arrival: SamusInit leaves a
 * loaded file's equipment alone, mf samus.c, so the record's figures stand); Soma resolves himself at the start-up as
 * at every start of Fusion (src/soma/hero.c). A live copy that is not valid or does not load sends the player to the
 * kernel's screen, as fusion_continue does with a bad committed copy. FUSION_MUT_SWAP_NO_APPLY (a check's breakage)
 * leaves the record out. */
/* R2 playtest, lane SW (docs/design/m15-swap-anywhere.md 4): the pose the incoming hero takes. SramLoad_CurrentSave
 * (0x0807FE60, read in mf's disassembly) puts every loaded file in the loading-save pose (0x3D), which a save pad takes
 * and plays; away from a pad (a swap from the pause menu) it is a second of the save's animation, facing the screen,
 * the facing lost. So the pose saved in the live copy (its SamusState +1, save +0x61) decides: a pad's or the ship's
 * pose keeps the loading pose (the station's swap as before); otherwise the hero stands (or crouches, or is a ball,
 * or keeps a ladder's or a ledge's pose), facing as saved; in the air the next update makes it a fall. FUSION_MUT_MENU
 * _LOADING_POSE (a check's breakage): the loading pose always. */
#define SAVE_SAMUS_POSE 0x61
static u32 resume_pose(u32 saved)
{
    /* The lead, 2026-11-24: "pad swaps skip the jingle": the loading pose (and with it Fusion's save-loading jingle, mf
     * sound_event.c, and about 276 frames of its animation: tools/spikes/swap-anywhere/pad_probe.py) only where the
     * hero needs it: the ship (Main Deck room 0), whose GunshipInit takes a loaded file's hero aboard again unless she
     * is in that pose. A save pad's hero stands on the pad (SavePadInit's loaded-file branch leaves the pad idle after
     * its prompt). FUSION_MUT_PAD_JINGLE (a check's breakage): the loading pose at a pad too, as before. */
#ifndef FUSION_MUT_PAD_JINGLE
    if (saved == 32 && !(gCurrentArea == 0 && gCurrentRoom == 0))     /* on a save pad, not the ship */
        return SPOSE_STANDING;
#endif
    if (saved >= 32 && saved <= 34)                 /* on a save pad, on a recharge or security pad, turning to one */
        return SPOSE_LOADING_SAVE;
    if (saved >= 52 && saved <= 56)                 /* unlocking, saving, a navigation pad, downloading, recharged */
        return SPOSE_LOADING_SAVE;
    if (saved >= 59)                                /* the ship, the loading pose itself, dying, grabbed, the rest */
        return SPOSE_LOADING_SAVE;
    if ((saved >= 12 && saved <= 16) || saved == 18 || saved == 20 || saved == 27 || saved == 50 || saved == 51)
        return SPOSE_MORPH_BALL;
    if (saved >= 7 && saved <= 9)
        return SPOSE_CROUCHING;
    if ((saved >= 24 && saved <= 28) || (saved >= 38 && saved <= 47))
        return saved;                               /* a ledge, a vertical or a horizontal ladder: as it was */
    return SPOSE_STANDING;
}

static void fusion_resume_swap(void)
{
    u32 file = kernel_save_active_file();
    extern volatile u8 fusion_nr_pending;       /* blocks.c (R2 batch 16, lane K) */

    SetLanguage(0);
    if (!kernel_save_live_valid(KERNEL_ENGINE_FUSION) || !fusion_load_live(file))
        kernel_reset_entry();
    fusion_nr_pending = 1;                      /* the copy may hold the swap's kept-block markers: the next ordinary
                                                 * room load tidies the never-reform lists (blocks.c) */
#ifndef FUSION_MUT_MENU_LOADING_POSE
    gSamusData_pose = (u8)resume_pose(((const u8 *)sSaveDataEwramPointers[file])[SAVE_SAMUS_POSE]);
#endif
    /* R2 lane SW: away from a pad the saved position stands in Main Deck room 0 too, where RoomReset's loaded-file
     * branch would put the hero at the ship (hooks.s fusion_hook_roomreset_loading, value 2). FUSION_MUT_ROOM0_SHIP
     * (a check's breakage) leaves it to RoomReset. */
#ifndef FUSION_MUT_ROOM0_SHIP
    if (gSamusData_pose != SPOSE_LOADING_SAVE)
        fusion_xing_resume = 2;
#endif
    /* R2 playtest, lane SW (the lead, 2026-11-23: "If I pause when actively walking, and then use the swap feature, the
     * character continues moving ..."; docs/design/m15-swap-anywhere.md 10): the live copy keeps the outgoing hero's
     * motion (its SamusState: the velocities, the forced movement, the Speed Booster's counter, the turn), and the
     * standing pose above does not stop it: measured, Soma swapped out while walking left at 1/41 left Samus sliding
     * at -48 a frame from the first frame of play, off the platform and down the shaft with no key held
     * (tools/spikes/swap-anywhere/moving_probe.py). A swap's incoming hero starts still. FUSION_MUT_SWAP_KEEPS_MOTION
     * (a check's breakage) leaves the motion as saved. */
#ifndef FUSION_MUT_SWAP_KEEPS_MOTION
    gSamusData_velocity[0] = 0;
    gSamusData_velocity[1] = 0;
    ((volatile u8 *)&gSamusData_pose)[1] = 0;       /* +0x02 turning */
    ((volatile u8 *)&gSamusData_pose)[2] = 0;       /* +0x03 forcedMovement */
    ((volatile u8 *)&gSamusData_pose)[3] = 0;       /* +0x04 walljumpTimer */
    ((volatile u8 *)&gSamusData_pose)[5] = 0;       /* +0x06 speedboostingCounter */
#endif
    gMostRecentSaveFile = (u8)file;
#ifndef FUSION_MUT_SWAP_NO_APPLY
    native_apply();
#endif
    gCurrentCutscene = 0;
    latch_held_keys();
    gSubGameMode1 = 0;
    gSubGameMode2 = 0;
    gMainGameMode = GAME_MODE_IN_GAME;
}

#ifdef AOF_FUSION_MARS
/* R2 playtest batch 14, lane SW (docs/design/m15-swap-anywhere.md 14): the kernel's KERNEL_LOCAL_WARP, a warp to start
 * on the station (Samus's L dialogue, src/fusion/menu_swap.c; Soma's menu, src/soma/swapmenu.c; through fusion_leave
 * and kernel_warp_entry, which has restored the checkpoint: the lead, 2026-11-26, "Warp to start loses anything not
 * done since the last save"). Fusion's live copy, now the committed one, is loaded as fusion_load_live loads it, with
 * MARS's StartingLocation written into it first exactly as MARS's own warp writes it (start-warp.s, @ReloadAtStart:
 * area, room and door; in Main Deck room 0 the backgrounds at 1088, 128 and the hero at 1600, 703, elsewhere the
 * location's x and y; the room's track in music slot 1 and the slot's other fields 0): the hero stands where MARS's
 * warp put Samus, in Fusion's "loading a save" pose as after it. Where the checkpoint holds no copy of Fusion (never
 * saved: New; or saved in the castle before Fusion was ever left), Fusion's new game, which MARS starts at the same
 * StartingLocation (SetSamusExitPos on a game's first room load; FUSION_PLACE_WARP lets it run after her record is
 * taken). MARS's data is reached through its reserved pointer (StartingLocationPointer, MARS address 0x087FF014).
 * FUSION_MUT_WARP_NO_START (a check's breakage): the location is not written, so the hero stands where the
 * checkpoint's copy holds him. */
#define MARS_START_PTR (*(const u8 *const *)0x087FF014)
#define WARP_AREA_LEVELS ((const u8 *const *)0x0879B8BC)   /* sAreaRoomEntryPointers (MARS's AreaLevels), 0x3C a room */
#define FUSION_PLACE_WARP 3

static void put16(u8 *p, u32 v)
{
    p[0] = (u8)v;
    p[1] = (u8)(v >> 8);
}

static void fusion_warp_start(void)
{
    u32 file = kernel_save_active_file();
    u8 *sd;

    SetLanguage(0);
    gMostRecentSaveFile = (u8)file;
    if (!kernel_save_live_valid(KERNEL_ENGINE_FUSION)) {
        const u8 *sl = MARS_START_PTR;

        new_file_state();
        gEventCounter = 0;                          /* as fusion_arrive's fresh start on MARS */
        fusion_xing_place = FUSION_PLACE_WARP;
#if !defined(AOF_NO_NATIVE_RECORD)
        *(volatile u8 *)0x03006FDF = (u8)(kernel_hero_active() == KERNEL_HERO_SAMUS);
#endif
        gCurrentArea = sl[0];
        gCurrentRoom = sl[1];
        gLastDoorUsed = sl[2];
        gDisableDrawingSamusAndScrollingFlag = 0;
        gCurrentCutscene = 0;
        latch_held_keys();
        gSubGameMode1 = 0;
        gSubGameMode2 = 0;
        gMainGameMode = GAME_MODE_IN_GAME;
        return;
    }
    SramWriteUnchecked(sSaveDataSramBackupPointers[file], sSaveDataEwramBackupPointers[file], SAVE_FILE_SIZE);
    if (unk_7fdb0(1) != 0)
        kernel_reset_entry();
    swap_copies(file);
    sd = (u8 *)sSaveDataEwramPointers[file];
#ifndef FUSION_MUT_WARP_NO_START
    {
        const u8 *sl = MARS_START_PTR, *room;
        u32 i, area = sl[0], r = sl[1];

        sd[0x1D] = (u8)area;                        /* SaveData_Area, _Room, _PreviousDoor */
        sd[0x1E] = (u8)r;
        sd[0x1F] = sl[2];
        if (area == 0 && r == 0) {
            for (i = 0; i < 4; i++) {
                put16(sd + 0x40 + 4 * i, 1088);     /* SaveData_BG0XPosition .. BG3 */
                put16(sd + 0x42 + 4 * i, 128);
            }
            put16(sd + 0x60 + 0x16, 1600);          /* SaveData_SamusState + SamusState_PositionX, Y */
            put16(sd + 0x60 + 0x18, 703);
        } else {
            put16(sd + 0x60 + 0x16, sl[4] | sl[5] << 8);
            put16(sd + 0x60 + 0x18, sl[6] | sl[7] << 8);
        }
        room = WARP_AREA_LEVELS[area] + r * 0x3C;
        put16(sd + 0xE8, room[0x3A] | room[0x3B] << 8);   /* SaveData_MusicSlot1 := LevelMeta_Music */
        sd[0xEC] = 0;                               /* _MusicSlotSelect, _MusicUnk1, _MusicUnk2 */
        sd[0xED] = 0;
        put16(sd + 0xEE, 0);
    }
#endif
    gFileInfo_03000B94[file * FILE_INFO_STRIDE] = 1;
    Sram_CheckLoadSaveFile();
    swap_copies(file);
    if (gIsLoadingFile != 1)
        kernel_reset_entry();
    gSamusData_velocity[0] = 0;                     /* stored still (fusion_store_live); to be sure */
    gSamusData_velocity[1] = 0;
    native_apply();
    gCurrentCutscene = 0;
    latch_held_keys();
    gSubGameMode1 = 0;
    gSubGameMode2 = 0;
    gMainGameMode = GAME_MODE_IN_GAME;
}
#endif
#endif

#if AOF_WAY_BACK
/* m7: 1 = the next GunshipInit gives the new game's release (set by a resumed return arrival, cleared by the hook).
 * R2 (lane GF): in every image with the way back (AOF_WAY_BACK), until then the Samus playtest mode's only.
 * Fusion IWRAM, next to MODE_STATE (0x03006370); Fusion's start-up clears it. */
#define FUSION_MODE_RELEASE (*(volatile u8 *)0x03006371)
#endif

/* Called once per start-up, from InitializeGame's epilogue (hooks.s). Takes the pending arrival (the kernel
 * contract asks for exactly one take, after the L+R test at 0x08000824). Entry 0x7FFE (continue) loads the committed
 * copy (fusion_continue). Nothing pending on a front-end image: the kernel's screen. With no arrival record otherwise,
 * return and let vanilla continue to the title. With one, resume the active adventure file's live copy if the kernel
 * says it is valid, otherwise set up Fusion's own new-file state; then make the first main-loop pass load the arrival
 * room as the first room of a game, entered through the arrival door. */
void fusion_arrive(void)
{
    const struct FusionArrival *a;
    const u8 *door;
    u32 file, resumed = 0;
    u32 local = kernel_take_arrival(KERNEL_ENGINE_FUSION);

#if AOF_GOAL_FUSION
    fusion_goal_arrive();           /* R2: go mode's two counts (gomode.c), for every entry kind below */
#endif
    if (local == KERNEL_LOCAL_CONTINUE) {
        fusion_continue();
        return;
    }
#if AOF_HERO_UNITS && AOF_SAVE_LAYER
    if (local == KERNEL_LOCAL_RESUME) {
        fusion_resume_swap();
        return;
    }
#ifdef AOF_FUSION_MARS
    if (local == KERNEL_LOCAL_WARP) {
        fusion_warp_start();                        /* R2 batch 14, lane SW: Soma's warp to start */
        return;
    }
#endif
#endif
#if AOF_FRONT_END
    /* A front-end image never shows Fusion's title: Fusion started with nothing pending (a native reboot such as
     * gRebootGame, or an unknown entry) goes to the kernel's screen. Local 0 (a test probe's "normal boot") still runs
     * the title, where the title backstop (hooks.s, fusion-mode-title) sends it to the screen too. */
    if (local == KERNEL_NO_ARRIVAL || local > fusion_arrival_count)
        kernel_reset_entry();
#endif
    if (local == KERNEL_NO_ARRIVAL || local == 0 || local > fusion_arrival_count)
        return;                     /* cold boot, or a normal boot through a crossing: vanilla title */
    a = &fusion_arrivals[local - 1];
    if (a->area >= AREA_NORMAL_COUNT)
        return;
    door = door_at(a->area, a->door);
    if (door == 0 || door[1] != a->room)
        return;                     /* bad record: a vanilla boot is the safe failure */

    SetLanguage(0);                 /* title step 0: English (USA build) */

    /* The file in use is the kernel's active adventure file (decision D5; 0 after a cold boot). Fusion's file
     * functions, and a later save-station save, work on gMostRecentSaveFile, so it is set to that file. */
    file = kernel_save_active_file();
    if (kernel_save_live_valid(KERNEL_ENGINE_FUSION)) {
        resumed = fusion_load_live(file);
        if (!resumed)
            kernel_save_clear_live(KERNEL_ENGINE_FUSION);   /* flagged but unreadable: say so, start fresh */
    }
    gMostRecentSaveFile = (u8)file;

    if (!resumed) {
        new_file_state();
#ifdef AOF_FUSION_MARS
        /* MARS base: Sram_InitSaveFile is MARS's NewGameInit, which gave MARS's starting state (its StartingItems:
         * energy, ammo, the security levels as a bit mask, the maps; SamusInit copies the same items into
         * gEquipment). MARS has no story counter to set: event 0 is its "no particular event" (null-event.s), and
         * its progress lives in its own flags, which a new game clears. The record's event and security fields are
         * vanilla story state and do not apply. MARS itself keeps gLastDoorUsed through RoomReset's new-game branch;
         * the exit-position hook (hooks.s, 0x08064E38) places Samus at the door and gives her pose and facing. */
        gEventCounter = 0;
        fusion_xing_place = FUSION_PLACE_FRESH;
#if AOF_HERO_UNITS && AOF_SAVE_LAYER && !defined(AOF_NO_NATIVE_RECORD)
        /* Lane S, R1 batch 2: whether Samus is the hero, asked here, during the start-up, so that the room load's
         * exit-position step (fusion_mars_exit_pos) pays no kernel read when Soma is the hero (one there moved his
         * elevator ride by a frame: soma-panel-mars-demo). IWRAM 0x03006FDF, lane S's (src/fusion/swap.c STATE +3). */
        *(volatile u8 *)0x03006FDF = (u8)(kernel_hero_active() == KERNEL_HERO_SAMUS);
#endif
#else
        gEventCounter = a->event;   /* the arrival's story state and (fusion_arrival_pose) security: fresh game only */
        fusion_xing_arrival = (u8)local;
        fusion_xing_keep_door = 1;  /* RoomReset keeps gLastDoorUsed (hooks.s, 0x08064B80) */
#endif
    } else {
        /* Sram_CheckLoadSaveFile cleared the same flags as the new-file branch above. The room load runs as a
         * loaded file's first room, except that RoomReset places Samus at the arrival door (hooks.s, 0x08064D50). */
        fusion_xing_resume = 1;
#ifdef AOF_FUSION_MARS
        fusion_xing_place = FUSION_PLACE_RESUMED;   /* MARS base: the door tail's exit position (hooks.s) */
#endif
#if AOF_WAY_BACK
        /* m7, the way back (docs/design/m7-samus-mode.md 8.4): the return arrival under the ship resumes this live
         * copy, so GunshipInit would see a loaded file and wait idle over her, then take her aboard again after 36
         * frames. Ask it for the release it gives a new game instead (hooks.s fusion_hook_gunship_init).
         * FUSION_MUT_NO_RELEASE (a check's breakage) leaves the request out. */
#ifndef FUSION_MUT_NO_RELEASE
        if (KERNEL_ARRIVAL(KERNEL_ENGINE_FUSION, local) == AOF_MODE_RETURN_ARRIVAL)
            FUSION_MODE_RELEASE = 1;
#endif
#endif
    }

    /* The arrival. A new file starts at the Docking Bay (area 0, door 0) with Samus hidden for the intro's ship
     * sequence (gDisableDrawingSamusAndScrollingFlag = 1); a loaded file where it was saved. The arrival replaces
     * both: the hero's position always comes from the arrival record (D2). */
    gCurrentArea = a->area;
    gCurrentRoom = a->room;
    gLastDoorUsed = a->door;
    gDisableDrawingSamusAndScrollingFlag = 0;
    gCurrentCutscene = 0;

    latch_held_keys();

    /* Music (stage 3, integration): a first room load of a game starts no music unless it loads a save file
     * (CheckUpdateMusicDuringRoomLoad, mf src/sound_event.c), so an arrival was silent. Do what a vanilla area
     * connection does for its destination room (ConnectionCheckAreaConnection, mf src/connection.c): queue that
     * room's track and run the room's music sound events. Vanilla starts the queued track when a door fade-in ends
     * (ColorFadingProcess, mf src/color_fading.c); the arrival's first-room fade is not a door fade, so start it
     * here, during the black. */
    PlayRoomMusicTrack(a->area, a->room);
    CheckPlayNewMusicTrack();

    /* Straight into play: the first main-loop pass runs InGameHandler case 0 (InitAndLoadGenerics, RoomLoad). */
    gSubGameMode1 = 0;
    gSubGameMode2 = 0;
    gMainGameMode = GAME_MODE_IN_GAME;
}

/* Called from RoomReset on the arrival path only (hooks.s, 0x08064B80). SamusInit has just run (InitAndLoadGenerics)
 * and given Samus the new game's equipment and starting pose (SPOSE_FACING_FOREGROUND, the pose she has when she
 * leaves the ship). A walk-in arrival stands and faces into the room, the way the door's exit offset points (vanilla
 * keeps the pose a door was entered with). The arrival's security level is applied here, after SamusInit reset the
 * equipment and before RoomReset copies it to gSecurityHatchLevel (0x08064BA6). */
void fusion_arrival_pose(void)
{
    const u8 *d = door_at(gCurrentArea, gLastDoorUsed);
    u32 local = fusion_xing_arrival;

    if (local >= 1 && local <= fusion_arrival_count)
        gEquipment_securityHatchLevel = fusion_arrivals[local - 1].security;
    fusion_xing_arrival = 0;
    native_apply();                     /* Samus's kit from her record, if she is the hero and it is valid */
    fusion_foreign_drain();             /* m14: the castle's Metroids, and her items Soma took (--one-pool) */
    gSamusData_pose = (u8)arrival_pose_at(d);
    if (d != 0)
        gSamusData_direction = ((s8)d[7] < 0) ? KEY_LEFT : KEY_RIGHT;
}

/* Called from RoomReset on a resumed arrival only (hooks.s, 0x08064D50), at RoomReset's "if (gIsLoadingFile)" test:
 * everything up to here ran as for a loaded file (gPreviousCutscene, gLastDoorUsed and the animated-tileset flags
 * kept, no SetAbilityCount), and the room is the arrival door's source room. A loaded file would now keep the saved
 * position and camera; a crossing places Samus at the arrival door instead. So gIsLoadingFile is cleared for the rest
 * of the room load (RoomReset's door placement and camera reset, RoomLoad's initial scroll), and set again when
 * SpriteLoadAllData starts (hooks.s, 0x0800F6B4) so that the sprite globals the save restored (stabilizers, gerons,
 * gadoras, missile hatch, water level) are kept, as for any loaded file. Samus stands, at rest, facing into the room;
 * everything else about her comes from the save. */
void fusion_resume_place(void)
{
    const u8 *d = door_at(gCurrentArea, gLastDoorUsed);

    fusion_xing_resume = 0;
    gIsLoadingFile = 0;
    fusion_xing_loading_fix = 1;
    native_apply();                     /* Samus's kit from her record, if she is the hero and it is valid */
    fusion_foreign_drain();             /* m14: the castle's Metroids, and her items Soma took (--one-pool) */
    gSamusData_pose = (u8)arrival_pose_at(d);   /* the load path set SPOSE_LOADING_SAVE (on a save pad) */
    gSamusData_velocity[0] = 0;
    gSamusData_velocity[1] = 0;
    gSamusData_anim[0] = 0;             /* as SramLoad_CurrentSave does for a loaded file */
    gSamusData_anim[1] = 0;
    if (d != 0)
        gSamusData_direction = ((s8)d[7] < 0) ? KEY_LEFT : KEY_RIGHT;
}

/* The visitor hero's record (docs/design/m3-soma-in-fusion.md 3): while Soma is the hero, the Soma unit (src/soma,
 * hero.c) puts the address of its record writer in IWRAM 0x03006124 at the start-up; it is 0 otherwise (Samus the
 * hero, no unit built in, or before the first frame), and Fusion's start-up clears it. The units are linked against
 * the kernel only, so this word is the link. Called at an exit after the slot is written and before it is marked,
 * and at a station save before kernel_save_commit_begin (the kernel contract, m3-hero-kernel.md 7). Samus's own
 * record is not written here: that is the native-hero side of the contract, not built in this stage. */
#if AOF_HERO_UNITS
#define FUSION_VISITOR_STORE (*(volatile u32 *)0x03006124)
static void visitor_store(void)
{
    u32 f = FUSION_VISITOR_STORE;

    if (f != 0)
        ((void (*)(void))f)();
}
#else
static void visitor_store(void) {}
#endif

/* Samus's own record (integration, docs/design/m3-heroes.md 3; kernel contract m3-hero-kernel.md 7.1-7.3), so that
 * her kit crosses into the castle and what the castle did to her crosses back. Format as port-hero-records.md and
 * the hero-rec test unit (src/kernel/testhooks/hero-rec/herorec.c, fusion_samus_to_record / _from_record): header
 * 0x10 (hero id 1, version 1, payload 0x20, CRC-16 CCITT, writer 0xF0), payload gEquipment 0x10 (0x03001310), the
 * three bytes at 0x0300003B (MARS: PermanentUpgrades), weaponHighlighted (0x0300124C), the ability count
 * (0x0300001B). RAM is not moved by MARS: the same addresses on the three bases (port-hero-records.md). */
/* AOF_NO_NATIVE_RECORD (test images only, never a shipping build): compiled out, so that the checks that compare the
 * native hero with and without the hero units (soma-native, samus-native-*) keep comparing only the units' own
 * effect; the record's own cost (kernel calls at an arrival, one frame later to light) is by design. */
#if AOF_HERO_UNITS && !defined(AOF_NO_NATIVE_RECORD)
#define NR_EQUIPMENT ((volatile u8 *)0x03001310)
#define NR_PERMANENT ((volatile u8 *)0x0300003B)
#define NR_WEAPON_HL ((volatile u8 *)0x0300124C)
#define NR_ABILITY   ((volatile u8 *)0x0300001B)
#define NR_HDR 0x10
#define NR_PAYLOAD 0x20

static u32 nr_crc16(const u8 *p, u32 n)
{
    u32 c = 0xFFFF, i, b;
    for (i = 0; i < n; i++) {
        c ^= (u32)p[i] << 8;
        for (b = 0; b < 8; b++)
            c = (c & 0x8000) ? ((c << 1) ^ 0x1021) & 0xFFFF : (c << 1) & 0xFFFF;
    }
    return c;
}

/* At an exit (after the live slot is written, before it is marked) and at a station save (before
 * kernel_save_commit_begin): while Samus is the hero (no visitor store word), her record goes to the kernel. */
static void native_store(void)
{
    u32 r[KERNEL_HERO_SAMUS_SIZE / 4];
    u8 *b = (u8 *)r, *p = b + NR_HDR;
    u32 i, c;

    if (FUSION_VISITOR_STORE != 0 || kernel_hero_active() != KERNEL_HERO_SAMUS)
        return;
    for (i = 0; i < 0x10; i++)
        p[i] = NR_EQUIPMENT[i];
    for (i = 0; i < 3; i++)
        p[0x10 + i] = NR_PERMANENT[i];
    p[0x13] = *NR_WEAPON_HL;
    p[0x14] = *NR_ABILITY;
    for (i = 0x15; i < NR_PAYLOAD; i++)
        p[i] = 0;
    c = nr_crc16(p, NR_PAYLOAD);
    b[0] = 1; b[1] = 1; b[2] = NR_PAYLOAD; b[3] = 0; b[4] = (u8)c; b[5] = (u8)(c >> 8); b[6] = 0xF0;
    for (i = 7; i < NR_HDR; i++)
        b[i] = 0;
    kernel_hero_write(KERNEL_ENGINE_FUSION, KERNEL_HERO_SAMUS, b);
}

/* At an arrival, after the slot load and SamusInit (fusion_arrival_pose, fusion_resume_place): if Samus is the hero
 * and her record is valid, her kit comes from it (contract 7.1). Security level (+0x0D) and downloaded maps (+0x0E)
 * are the world's and stay as the slot has them; lowHealth (+0x0F) is recomputed as mf hud.c does. */
static void native_apply(void)
{
    u32 r[KERNEL_HERO_SAMUS_SIZE / 4];
    const u8 *b = (const u8 *)r, *p = b + NR_HDR;
    u32 i;

    if (kernel_hero_active() != KERNEL_HERO_SAMUS || !kernel_hero_read(KERNEL_HERO_SAMUS, r))
        return;
    if (b[0] != 1 || b[1] != 1 || b[2] != NR_PAYLOAD || b[3] != 0
        || (b[4] | (u32)b[5] << 8) != nr_crc16(p, NR_PAYLOAD))
        return;
    for (i = 0; i < 0x0D; i++)
        NR_EQUIPMENT[i] = p[i];
    NR_EQUIPMENT[0x0F] = (u8)((p[0] | (u32)p[1] << 8) < 30);
    for (i = 0; i < 3; i++)
        NR_PERMANENT[i] = p[0x10 + i];
    *NR_WEAPON_HL = p[0x13];
    *NR_ABILITY = p[0x14];
}
#else
static void native_store(void) {}
static void native_apply(void) {}
#endif

/* m14, the one item pool (docs/design/m14-foreign-items.md; --one-pool, MARS bases only): at every start of Fusion
 * on an arrival (after native_apply), the foreign record's station part and, while Samus is the hero, hers.
 *  - Infant Metroids taken in the castle (by either hero) go into MARS's count, PermanentUpgrades +3, whoever is the
 *    hero here: they are the station's, for go mode (m14-randomizer.md 6), and Fusion's slot keeps that byte.
 *  - Samus's tanks and upgrades taken by Soma in the castle go into her kit by MARS's own figures (ObtainUpgrade,
 *    ref/mars-fusion-asm/src/nonlinear/common.s, read): a tank adds TankIncrements[0], [1] or [2] (the seed's,
 *    through MARS's TankIncrementsPointer), the energy tank filling her energy to its new maximum; an upgrade sets its
 *    bit in gEquipment and in PermanentUpgrades (MajorUpgradeInfo's word and bit), Missiles and Power Bombs adding
 *    [3] and [4] as well, and the weapon graphics are reloaded. Her record follows at her next exit or save
 *    (native_store), as for anything she takes here.
 * Then the drained parts are cleared in the kernel's live copy at once: a death before her next save brings back the
 * checkpoint's foreign record and kit together, and her next exit writes the kit before the hand-over. */
#if AOF_HERO_UNITS && AOF_ONE_POOL && !defined(AOF_NO_NATIVE_RECORD)
#include "foreign.h"
#define FR_EQUIP ((volatile u8 *)0x03001310)          /* MARS SamusUpgrades (mf gEquipment) */
#define FR_PERM ((volatile u8 *)0x0300003B)           /* MARS PermanentUpgrades: beams, explosives, suits, Metroids */
#define FR_RELOAD_WGFX (*(volatile u8 *)0x03005731)   /* MARS ReloadWeaponGfxFlag */
#define FR_TANK_INCREMENTS (*(const s16 *const *)0x087FF00C)   /* MARS TankIncrementsPointer (MARS address) */
#define FR_DIAG ((volatile u8 *)0x0300641E)          /* src/soma/pickups.c struct Fg +0x0E, +0x0F (lane F's grant) */
/* MajorUpgradeInfo (common.s, with enums.inc's bits): by MARS upgrade id, the gEquipment byte (+0x0A beams, +0x0B
 * explosives, +0x0C suits) and the bit; 0 for an id that is no upgrade (the security levels are the world's). */
static const u8 FR_UP_WORD[24] = {
    [2] = 0x0B, [3] = 0x0C, [4] = 0x0A, [6] = 0x0B, [7] = 0x0C, [8] = 0x0C, [10] = 0x0B, [11] = 0x0C, [13] = 0x0B,
    [14] = 0x0A, [15] = 0x0B, [16] = 0x0C, [17] = 0x0A, [18] = 0x0C, [20] = 0x0B, [21] = 0x0A, [22] = 0x0C,
    [23] = 0x0A,
};
static const u8 FR_UP_MASK[24] = {
    [2] = 0x01, [3] = 0x40, [4] = 0x01, [6] = 0x10, [7] = 0x01, [8] = 0x02, [10] = 0x02, [11] = 0x10, [13] = 0x04,
    [14] = 0x02, [15] = 0x20, [16] = 0x04, [17] = 0x04, [18] = 0x20, [20] = 0x08, [21] = 0x08, [22] = 0x08,
    [23] = 0x10,
};

static u32 fr_cap(u32 v, s32 n, u32 cap)
{
    s32 r = (s32)v + n;
    return r < 0 ? 0 : (u32)r > cap ? cap : (u32)r;
}

static void fr_missiles(s32 n)
{
    volatile u16 *e = (volatile u16 *)FR_EQUIP;
    e[2] = (u16)fr_cap(e[2], n, 999);
    e[3] = (u16)fr_cap(e[3], n, 999);
}

static void fr_power_bombs(s32 n)
{
    FR_EQUIP[8] = (u8)fr_cap(FR_EQUIP[8], n, 99);
    FR_EQUIP[9] = (u8)fr_cap(FR_EQUIP[9], n, 99);
}

static void fusion_foreign_drain(void)
{
    u32 r32[FR_SIZE / 4];
    u8 *r = (u8 *)r32;
    u32 i, changed = 0, ok;

    ok = kernel_hero_read(KERNEL_HERO_FOREIGN, r);
    FR_DIAG[0]++;                                   /* diagnostic: drains called, and the last read's result */
    FR_DIAG[1] = (u8)ok;
    if (!ok)
        return;
#ifndef FUSION_MUT_FR_NO_METROIDS       /* the foreign-items check's breakage: castle Metroids never counted */
    if (r[FR_METROIDS]) {
        FR_PERM[3] = (u8)fr_cap(FR_PERM[3], r[FR_METROIDS], 255);
        r[FR_METROIDS] = 0;
        fr_inc8(r, FR_N_DRAIN_METROID);
        changed = 1;
    }
#endif
#ifndef FUSION_MUT_FR_NO_LEVELS          /* R2 (lane D): the castle's keycards never reach the station */
    if (r[FR_LEVELS]) {                  /* R2: keycards taken in the castle (either hero): the station's levels, as
                                          * MARS's ObtainUpgrade gives one (its bit in SamusUpgrades +0x0D, and
                                          * SecurityLevelFlash, MARS address 0x0300001C, the same value) */
        FR_EQUIP[0x0D] |= r[FR_LEVELS];
        *(volatile u8 *)0x0300001Cu = FR_EQUIP[0x0D];
        r[FR_LEVELS] = 0;
        fr_inc8(r, FR_N_DRAIN_LEVEL);
        changed = 1;
    }
#endif
#ifndef FUSION_MUT_FR_NO_SAMUS          /* the foreign-items check's breakage: her castle items never reach her */
    if (kernel_hero_active() == KERNEL_HERO_SAMUS && fr_samus_pending(r)) {
        const s16 *ti = FR_TANK_INCREMENTS;
        volatile u16 *e = (volatile u16 *)FR_EQUIP;
        u32 majors = fr_get32(r, FR_MAJORS);
        for (i = 0; i < r[FR_MISSILE_TANKS]; i++)
            fr_missiles(ti[0]);
        for (i = 0; i < r[FR_ENERGY_TANKS]; i++) {
            e[1] = (u16)fr_cap(e[1], ti[1], 9999);
            e[0] = e[1];
        }
        for (i = 0; i < r[FR_PB_TANKS]; i++)
            fr_power_bombs(ti[2]);
        for (i = 0; i < 24; i++)
            if ((majors >> i & 1) && FR_UP_WORD[i]) {
                if (i == FR_U_MISSILES)
                    fr_missiles(ti[3]);
                else if (i == FR_U_POWER_BOMBS)
                    fr_power_bombs(ti[4]);
                FR_EQUIP[FR_UP_WORD[i]] |= FR_UP_MASK[i];
                FR_PERM[FR_UP_WORD[i] - 0x0A] |= FR_UP_MASK[i];
                FR_RELOAD_WGFX = 1;
            }
        FR_EQUIP[0x0F] = (u8)(e[0] < 30);
        r[FR_MISSILE_TANKS] = r[FR_ENERGY_TANKS] = r[FR_PB_TANKS] = 0;
        fr_put32(r, FR_MAJORS, 0);
        fr_inc8(r, FR_N_DRAIN_SAMUS_F);
        changed = 1;
    }
#endif
    if (changed)
        kernel_hero_write(KERNEL_ENGINE_FUSION, KERNEL_HERO_FOREIGN, r);
}
#else
static void fusion_foreign_drain(void) {}
#endif

/* The exit's last step (hooks.s, InGameHandler case 0, the frame after the black fade): write Samus's complete save
 * state to the live copy of the file in use, record it in the kernel directory, then hand over. Never returns.
 * The file in use (decision D5): Fusion's own gMostRecentSaveFile, which an arrival sets to the kernel's active file
 * and Fusion's file select sets to the file the player chose. File A or B (0, 1) becomes the active adventure file;
 * file C (2) has no live copy in the shared layout, so the current active file is kept and becomes the file in use.
 * Order (kernel contract, m1-shared-save.md section 12): clear the flag, write the copy, verify it, mark it. The
 * committed copy (the main slot) is not written: Sram_BackupCurrentFile_Unused writes the backup slot only. */
static void fusion_store_live(void);
#if AOF_HERO_UNITS && AOF_SAVE_LAYER
void fusion_swap_blocks_cleanup(void);  /* blocks.c */
void fusion_swap_keep_blocks(void);
#endif

void fusion_leave(u32 arrival)
{
#if AOF_HERO_UNITS && AOF_SAVE_LAYER
    /* R2 playtest batch 14, lane SW (m15-swap-anywhere.md 14): a warp to start (Samus's L dialogue, Soma's menu) leaves
     * through here too. Nothing is written: the kernel's warp restores the checkpoint (the lead, 2026-11-26: "Warp to
     * start loses anything not done since the last save"), keeps the hero, and enters fusion_warp_start below. */
    if (arrival == KERNEL_ARRIVAL(KERNEL_ENGINE_FUSION, KERNEL_LOCAL_WARP))
        kernel_warp_entry(arrival);
#endif
    fusion_store_live();
#if AOF_HERO_UNITS && AOF_SAVE_LAYER && !defined(FUSION_MUT_SWAP_SAME_HERO)
    /* Round R1, lane S: a swap at a save station (swap.c) leaves through here with the resume entry as its target,
     * which no crossing ever has. The outgoing hero's record and the live copy are written above, as at an exit; then
     * the other hero becomes the active one and Fusion is entered again (fusion_resume_swap). Nothing is committed. */
    if (arrival == KERNEL_ARRIVAL(KERNEL_ENGINE_FUSION, KERNEL_LOCAL_RESUME))
        kernel_hero_set_active(KERNEL_ENGINE_FUSION,
                               kernel_hero_active() == KERNEL_HERO_SOMA ? KERNEL_HERO_SAMUS : KERNEL_HERO_SOMA);
#endif
    kernel_handover(arrival);
}

/* An exit's first half (fusion_leave; m7 splits it so that the ship's departure can store at the boarding and hand
 * over at the end of its cutscene): the live copy of the file in use and the heroes' records, marked live. */
static void fusion_store_live(void)
{
    u32 f = gMostRecentSaveFile;

    if (f < KERNEL_SAVE_FILES)
        kernel_save_set_active_file(f);
    else
        gMostRecentSaveFile = (u8)(f = kernel_save_active_file());
    kernel_save_clear_live(KERNEL_ENGINE_FUSION);
#if AOF_HERO_UNITS && AOF_SAVE_LAYER
    /* R2 playtest batch 14, lane SW (blocks.c): a swap keeps the room's broken blocks; any other way out writes the
     * never-reform list as Fusion's own */
    fusion_swap_blocks_cleanup();
    if ((fusion_xing_exit & 0xFFFF0000u) == 0x10000u
        && (fusion_xing_exit & 0xFFFFu) == KERNEL_ARRIVAL(KERNEL_ENGINE_FUSION, KERNEL_LOCAL_RESUME))
        fusion_swap_keep_blocks();
#endif
    SramWrite_WorldData();              /* as Sram_QuickSave stage 1: the save is built in the EWRAM main copy */
#ifndef FUSION_MUT_STORE_KEEPS_MOTION
    {
        /* R2 playtest batch 14, lane SW (the lead, 2026-11-26: "I had the same momentum bug occur when I warped to
         * start"; m15-swap-anywhere.md 14): the copy built here stays the EWRAM main copy of the file in use, and
         * MARS's warp to start reloads exactly that copy (start-warp.s, @ReloadAtStart), so the motion of the hero who
         * left (a walk into a crossing, a pause-menu swap while walking) came back on the warp: measured, Soma's walk
         * left stored at -48 a frame, Samus swapped in still, then L's Warp: she slid left from the first frame of
         * play, out of the room (tools/spikes/swap-anywhere/warp_probe.py). The copy is built with the hero still (the
         * fields fusion_resume_swap clears); the live state is put back for whatever runs before the hand-over (the
         * ship's departure). FUSION_MUT_STORE_KEEPS_MOTION (a check's breakage) stores the motion as it is. */
        volatile u8 *sd = &gSamusData_pose;            /* gSamusData + 0x01 */
        s16 vx = gSamusData_velocity[0], vy = gSamusData_velocity[1];
        u8 turn = sd[1], forced = sd[2], wall = sd[3], boost = sd[5];

        gSamusData_velocity[0] = 0;
        gSamusData_velocity[1] = 0;
        sd[1] = 0;                                     /* +0x02 turning */
        sd[2] = 0;                                     /* +0x03 forcedMovement */
        sd[3] = 0;                                     /* +0x04 walljumpTimer */
        sd[5] = 0;                                     /* +0x06 speedboostingCounter */
        SramWrite_ToEwram();
        gSamusData_velocity[0] = vx;
        gSamusData_velocity[1] = vy;
        sd[1] = turn;
        sd[2] = forced;
        sd[3] = wall;
        sd[5] = boost;
    }
#else
    SramWrite_ToEwram();
#endif
#ifdef AOF_FUSION_MARS
    {
        /* MARS base: what vanilla's Sram_BackupCurrentFile_Unused does (0x0807FB48, a 16-bit DMA of 0x1200 bytes,
         * then 0x08000D34): copy the EWRAM main copy to the EWRAM backup copy, then write that to the backup slot. */
        const u32 *m = (const u32 *)sSaveDataEwramPointers[f];
        u32 *b = (u32 *)sSaveDataEwramBackupPointers[f];
        u32 i;

        for (i = 0; i < SAVE_FILE_WORDS; i++)
            b[i] = m[i];
        WriteMostRecentFileBackupToSram();  /* EWRAM backup -> SRAM backup slot (through the F1 firewall) */
    }
#else
    Sram_BackupCurrentFile_Unused();    /* EWRAM main -> EWRAM backup -> SRAM backup slot (through the F1 firewall) */
#endif
    visitor_store();                    /* the visitor's record, before the live copy is marked (H1, H2) */
    native_store();                     /* Samus's own record, while she is the hero */
#if AOF_GOAL_FUSION
    fusion_goal_mimic_seen();           /* R2: world flag bit 3 before the hero can be anywhere else (gomode.c 5) */
#endif
    if (SramCheck(sSaveDataEwramBackupPointers[f], sSaveDataSramBackupPointers[f], SAVE_FILE_SIZE) == 0)
        kernel_save_mark_live(KERNEL_ENGINE_FUSION);
}

#if AOF_SHIP_DEPART
/* m7, the ship's departure (docs/design/m7-samus-mode.md 1; the lead, 2026-11-15: "I'd like for Samus to be able
 * to board her ship (if possible, run the animation where the ship leaves the station), then have Samus appear at the
 * start of the Castle", and "Ship-leaving shots only"). In every image with AOF_SHIP_DEPART (the Samus playtest mode,
 * and any image built with --ship-depart: R1 lane S2 took it out of the playtest mode's patch group for the
 * randomizer's images).
 *
 * Boarding is Fusion's own: standing under the gunship its beam locks her and pulls her up (mf gunship.c,
 * GunshipLockingSamus, GunshipPullingSamusUp); its next step, GunshipRefill (0x0801FE78), refills her and asks to
 * save. Since R1 (lane S2; the lead, 2026-11-21: "make the ship a recharge room by default and add a dialogue box with
 * an option to save, swap characters, or return to the castle") the refill is vanilla's and its question is the
 * ship's prompt (swap.c): its third answer, "Return to castle", is the departure (fusion_ship_depart, from
 * swap.c fusion_gunship_save_prompt; until R1 the hook fusion-mode-gunship-refill took the refill's place): the live
 * copy and the records are written, as an exit writes them, and Fusion's own fade of the final escape is started
 * (ColorFadingStartFinalEscape: to black, then gCurrentCutscene 0x80, which takes the main loop to its ending). The
 * ending's first cutscene shows the station falling towards SR388 and the ship leaving it (mf ending_cutscene.c,
 * EndingBslCrashing, stage 2). The lead's sixth play report (2026-11-16): "The cutscene video shows the station
 * crashing when I prefered the beginning when the ship pulls out". The station falls from the scene's first frame and
 * strikes SR388 (sub-stage 2) about 210 frames in, before the close-up ship has even started to move (it waits 240),
 * so no cut of the scene shows the ship pulling out without the station: the station's three sprites (the falling
 * station, its re-entry plasma and its debris, types 1-3 of the scene's sprite table) are ended on every frame as the
 * scene ends a sprite itself (type 0 and the live bit, +0x18 bit 0, clear: measured, with the type alone cleared the
 * station is still drawn and run), and the two ships fly out over the planet alone. The
 * ending's jump-table word (hooks.s fusion_hook_mode_ending) looks first: once neither ship (types 4, 5) is left, the
 * picture is faded to black over 16 frames, the music stopped, and the kernel hands over to the castle's start
 * (AOF_MODE_DEPART_ARRIVAL). Without the falling station the scene never reaches its impact. A crossing writes no save
 * point; neither does this. FUSION_MUT_KEEP_STATION (a check's breakage): the station left in, the hand-over at the
 * impact, as on 2026-11-15.
 *
 * After the Omega (R1, lane S2; the lead, 2026-11-21, option B: "give the player an option to swap characters when
 * they get in the ship after beating the Omega, and treat that moment as a save"). The ship that takes the hero up in
 * the Omega's room is another sprite (PSPRITE_GUNSHIP_END, mf disasm_0x08056140.s GunshipEnd*), with no prompt, whose
 * take-off starts the same final-escape fade into the ending; its graphics and the escape's sheet fill every OBJ slot
 * there, so no banner can be shown (m8-soma-bosses.md 13.3-13.4). So the ending itself is the flight: on its first
 * frame with the Omega defeated (gEventCounter >= EVENT_OMEGA_METROID_DEFEATED, 0x6C) and no departure under way, the
 * live copy and the records are written here (the game's state is still play's: nothing between the take-off and
 * this frame changes it, mf agbmain.c, color_fading.c) and the departure's scene runs as above; it hands over to the
 * landing's arrival (AOF_SHIP_LANDING_ARRIVAL, layout.json ship.landing_arrival), whose record says "commit": the
 * castle asks "Swap characters?" there and the save is made with the hero chosen (src/aria/swap.c). Only the arrival
 * differs from the departure's, so R2 changes only where the landing is (its record, or layout.json). Between the
 * destruct sequence and the Omega's defeat the ship offers nothing (swap.c escape_window).
 *
 * The flight after the Omega shows the station falling (R2, lane GF; the lead, 2026-11-22: "the flight after the Omega
 * also shows the station falling"; docs/design/m14-goal-station.md 5). Only the departure ends the station's sprites;
 * the flight lets the ending's first scene run whole as Fusion's own ending runs it (mf ending_cutscene.c
 * EndingBslCrashingProcess): the station falls and strikes SR388 (sub-stage 2), the flash, the ship's front view
 * flying from the explosion (sub-stages 6-8), then the scene's own fade to black (sub-stage 9, BLDY 16, held 1.5 s).
 * When that scene has ended (EndingHandler's gSubGameMode1 leaves 1 for 2, before the next scene, EndingInShip, has run
 * a frame) the picture is black already: the music is stopped and the kernel hands over to the landing. At the flight's
 * first frame the world flags get bits 1 and 2 (the destruct sequence begun, the ship flown to the castle; images with
 * AOF_GOAL_FUSION), before the landing's commit takes them into the checkpoint.
 * IWRAM 0x03006370 (free on the station: above the Soma unit's 0x0300636F; Fusion's start-up clears it):
 * MODE_STATE bits 0-1: 0 nothing, 1 the ship is leaving, 3 the scene's ships seen, 2 handed over; bit 2 (MODE_OMEGA): the
 * flight after the Omega; bit 3 (MODE_SCENE, R2): the flight's scene (gSubGameMode1 1) has been seen.
 * FUSION_MUT_NO_DEPART (a check's breakage): "Return to castle" lets her go as vanilla's No does.
 * FUSION_MUT_OMEGA_NO_FLIGHT: the ending after the Omega is Fusion's own. FUSION_MUT_FLIGHT_NO_STATION (R2): the flight
 * cut as the departure (the station's sprites ended, the hand-over when the ships have flown out).
 * FUSION_MUT_NO_FLOWN_FLAG (R2): the world flags not written at the flight. */
#define MODE_OMEGA 4
#define MODE_SCENE 8
#define EVENT_OMEGA_DEFEATED 0x6C      /* EVENT_OMEGA_METROID_DEFEATED */
#define GAME_MODE_ENDING 9
#define MODE_STATE        (*(volatile u8 *)0x03006370)
#define CUTSCENE_STAGE    (*(volatile u16 *)(0x03001484 + 0x008))   /* gNonGameplayRam.cutscene.stage */
#define CUTSCENE_SUBSTAGE (*(volatile u8 *)(0x03001484 + 0x214))    /* gNonGameplayRam.cutscene.subStage */
#define CUTSCENE_OAM      ((volatile u8 *)(0x03001484 + 0x21C))      /* .oam[20], 0x24 bytes each: +0x10 type, 0
                                                                      * a free entry (mf structs/cutscene.h) */
#define REG_BLDCNT_M      (*(volatile u16 *)0x04000050)
#define REG_BLDY_M        (*(volatile u16 *)0x04000054)
#define ENDING_BSL_CRASHING 1                         /* EndingHandler's gSubGameMode1 for that cutscene */
extern void ColorFadingStartFinalEscape(void);
extern void StopAllMusicAndSounds(void);

/* The ship's prompt answered "Return to castle" (swap.c fusion_gunship_save_prompt): 1 = the departure has begun (the
 * ship then holds her while the picture fades), 0 = it did not (she is let go). */
u32 fusion_ship_depart(void)
{
#ifdef FUSION_MUT_NO_DEPART
    return 0;
#else
    if (MODE_STATE == 0) {
        fusion_store_live();
        MODE_STATE = 1;
        ColorFadingStartFinalEscape();
    }
    return 1;
#endif
}

/* 1 while a departure's fade and scene run. */
u32 fusion_ship_departing(void)
{
    return MODE_STATE != 0;
}

/* Fusion's own wait (mf agbmain.c): its interrupt handler sets bit 0 of gVBlankRequestFlag at VBlank and never the
 * BIOS's flag, so VBlankIntrWait would wait for ever here (measured: the first version hung at the cut). */
#define F_VBLANK_REQUEST (*(volatile u8 *)0x03000BE6)   /* mf gVBlankRequestFlag */

static void mode_vblank_wait(void)
{
    F_VBLANK_REQUEST &= ~1;
    do
        __asm__ volatile("swi 0x02" ::: "r0", "r1", "r2", "r3", "memory");   /* Halt */
    while (!(F_VBLANK_REQUEST & 1));
}

/* Each frame of the ending while she leaves, before Fusion's own step; never returns once it hands over. */
void fusion_mode_depart_frame(void)
{
    u32 i;

#ifndef FUSION_MUT_OMEGA_NO_FLIGHT
    if (MODE_STATE == 0 && gEventCounter >= EVENT_OMEGA_DEFEATED && gMainGameMode == GAME_MODE_ENDING) {
        fusion_store_live();                           /* the flight after the Omega: as a departure's boarding */
#if AOF_GOAL_FUSION && !defined(FUSION_MUT_NO_FLOWN_FLAG)
        kernel_world_set(KERNEL_ENGINE_FUSION, KERNEL_WORLD_DESTRUCT | KERNEL_WORLD_FLOWN);   /* R2: bits 1, 2 */
#endif
        MODE_STATE = 1 | MODE_OMEGA;
    }
#endif
#ifndef FUSION_MUT_FLIGHT_NO_STATION
    if ((MODE_STATE & (3 | MODE_OMEGA)) == (1 | MODE_OMEGA)) {
        /* R2: the flight's scene runs whole, the station falling; the hand-over once it has ended (see above) */
        if (gSubGameMode1 == ENDING_BSL_CRASHING)
            MODE_STATE |= MODE_SCENE;
        if (!(MODE_STATE & MODE_SCENE) || gSubGameMode1 == ENDING_BSL_CRASHING)
            return;
        StopAllMusicAndSounds();
        MODE_STATE = 2 | MODE_OMEGA | MODE_SCENE;
        kernel_handover(AOF_SHIP_LANDING_ARRIVAL);
    }
#endif
    if (((MODE_STATE & 3) != 1 && (MODE_STATE & 3) != 3) || gSubGameMode1 != ENDING_BSL_CRASHING
        || CUTSCENE_STAGE != 2)
        return;
#ifdef FUSION_MUT_KEEP_STATION
    if (CUTSCENE_SUBSTAGE < 2)
        return;
#else
    {
        u32 ships = 0;
        for (i = 0; i < 20; i++) {
            volatile u8 *o = CUTSCENE_OAM + i * 0x24;
            u32 type = o[0x10];
            if (type >= 1 && type <= 3) {              /* the station, its plasma, its debris */
                o[0x10] = 0;
                o[0x18] &= ~1;                         /* and its live bit, which the scene's loops test */
            } else if (type == 4 || type == 5)         /* the ship, far and close */
                ships++;
        }
        if (ships)
            MODE_STATE = (u8)(3 | (MODE_STATE & MODE_OMEGA));   /* the scene is set up: the ships are in it */
        if (ships || (MODE_STATE & 3) != 3)
            return;                                    /* (on the ending's first frames the scene's RAM still holds
                                                        * what play left there: wait for its own set-up) */
    }
#endif
    for (i = 0; i <= 16; i++) {
        mode_vblank_wait();
        REG_BLDCNT_M = 0x00FF;                         /* every layer and the backdrop: brightness decrease */
        REG_BLDY_M = (u16)i;
    }
    StopAllMusicAndSounds();
    i = MODE_STATE & MODE_OMEGA;
    MODE_STATE = (u8)(2 | i);
    kernel_handover(i ? AOF_SHIP_LANDING_ARRIVAL : AOF_MODE_DEPART_ARRIVAL);
}
#endif

/* Sram_QuickSave(stage) (vanilla 0x0807F3AC, patch fusion-save-commit = F4): the save of a save station, of the ship
 * and of the debug menu. The message banner calls it once per frame with stages 0, 1, 2, 3 (mf src/sprites_AI/
 * message_banner.c) after the player answered YES. The lead's decision of 2026-11-11: a save point records both heroes
 * and both worlds together (one checkpoint), so stage 2 is the kernel commit (docs/design/m1-front-end.md section 13):
 *   0  vanilla: gDisableSoftReset = 1, the byte at 0x03000B90 = 1, then the backup slot := the EWRAM backup copy
 *      (Fusion's second generation). The backup slot is the live copy now (F2) and the kernel keeps its own backup of
 *      the committed copy during the commit, so that write is left out: stage 0 stores nothing to the chip.
 *  1  vanilla: the save is built in the EWRAM main copy (SramWrite_WorldData, SramWrite_ToEwram). No chip store.
 *   2  the file in use (fusion_leave's rule, D5) becomes the active adventure file; kernel_save_commit_begin (after
 *      every store this save makes outside the committed copy: there are none); Fusion's own write of the main slot
 *      (WriteMostRecentFileToSram, through the F1 firewall), verified with Fusion's own SramCheck and rewritten up to
 *      three times as Fusion's SramWriteChecked does; then kernel_save_commit (the other engine's committed copy :=
 *      its live copy, the record), or kernel_save_commit_abort if the slot never verified. Then, as vanilla, the
 *      file's "exists" byte.
 *   3  vanilla: EWRAM main copy -> EWRAM backup copy (a 16-bit DMA in vanilla; a word copy here), gDisableSoftReset 0.
 *   other: vanilla: gDisableSoftReset = 0.
 * Called from the sprite AI in System mode, with interrupts enabled, as the vanilla routine is. */
void fusion_quicksave(u32 stage)
{
    u32 f, tries, i;

    stage &= 0xFF;
    if (stage == 0) {
        gDisableSoftReset = 1;
        fusion_save_flag_3000b90 = 1;
        return;
    }
    if (stage == 1) {
#if AOF_HERO_UNITS && AOF_SAVE_LAYER
        fusion_swap_blocks_cleanup();   /* R2 batch 14, lane SW (blocks.c): a save holds Fusion's own list only */
#endif
        SramWrite_WorldData();
        SramWrite_ToEwram();
        return;
    }
    f = gMostRecentSaveFile;
    if (stage == 2) {
        if (f < KERNEL_SAVE_FILES)
            kernel_save_set_active_file(f);
        else
            gMostRecentSaveFile = (u8)(f = kernel_save_active_file());
        visitor_store();                /* the visitor's record joins this checkpoint (kernel contract rule 3) */
        native_store();                 /* or Samus's own record, while she is the hero */
        kernel_save_commit_begin(KERNEL_ENGINE_FUSION);
        for (tries = 0; tries < 3; tries++) {
            WriteMostRecentFileToSram();
            if (SramCheck(sSaveDataEwramPointers[f], sSaveDataSramPointers[f], SAVE_FILE_SIZE) == 0)
                break;
        }
        if (tries < 3)
            kernel_save_commit(KERNEL_ENGINE_FUSION);
        else
            kernel_save_commit_abort(KERNEL_ENGINE_FUSION);
        gFileInfo_03000B94[f * FILE_INFO_STRIDE] = 1;
        return;
    }
    if (stage == 3) {
        const u32 *m = (const u32 *)sSaveDataEwramPointers[f];
        u32 *b = (u32 *)sSaveDataEwramBackupPointers[f];

        for (i = 0; i < SAVE_FILE_WORDS; i++)
            b[i] = m[i];
    }
    gDisableSoftReset = 0;
}

/* Called at the entry of Sram_CheckLoadSaveFile (hooks.s, 0x08080664). In Fusion's own file select (game mode 7)
 * that call starts or continues the file the player chose (gMostRecentSaveFile): a new adventure for that file, so
 * neither engine's older live copy of it may be resumed (kernel contract, section 12 item 5). File C has no kernel
 * file of its own; its game uses the active file at its first crossing (fusion_leave), so that file is cleared. The
 * game-over "continue" (mode 8) and the arrival's own call (mode 0) are left alone. */
void fusion_file_select_load(void)
{
    u32 f = gMostRecentSaveFile;

    if (gMainGameMode != GAME_MODE_FILE_SELECT_OR_INTRO)
        return;
    kernel_save_invalidate_file(f < KERNEL_SAVE_FILES ? f : kernel_save_active_file());
}

/* Called at the entry of ConnectionCheckAreaConnection(y, x) (hooks.s, 0x0806937C) before any vanilla code.
 * Repeats vanilla's door search (mf src/connection.c) and, if the AREA_CONNECTION door Samus touches is a listed
 * exit with a target, starts the crossing: the engine's own black fade, then (hooks.s, case 0) the hand-over.
 * Returns 1 if it did, 0 to let vanilla run. gCurrentArea is never changed, and gLastDoorUsed only ever holds a
 * door of the current area, so nothing that runs during the fade indexes a table with a foreign value. */
u32 fusion_try_exit(u32 y, u32 x)
{
    const u8 *d;
    u32 i, n, area = gCurrentArea, room = gCurrentRoom;

    y &= 0xFFFF;
    x &= 0xFFFF;
    /* Only real play: the title's attract demos run InGameHandler too (GAME_MODE_DEMO) and must never cross. */
    if (AOF_FUSION_TEST_IGNORE_EXITS || gMainGameMode != GAME_MODE_IN_GAME || gSubGameMode1 != SUB_GAME_MODE_PLAYING
        || area >= AREA_NORMAL_COUNT || fusion_exit_count == 0)
        return 0;

    for (i = 0, d = sAreaDoorPointers[area]; d[0] != DOOR_TYPE_NONE; i++, d += DOOR_STRIDE) {
        if (d[1] != room || (d[0] & DOOR_TYPE_MASK) != DOOR_TYPE_AREA_CONNECTION)
            continue;
        if (d[2] <= x && x <= d[3] && d[4] <= y && y <= d[5])
            break;
    }
    if (d[0] == DOOR_TYPE_NONE)
        return 0;                   /* not on an area connection: vanilla returns FALSE too */

#if AOF_GOAL_FUSION
    {
        /* R2 (lane GF, gomode.c 3): from the destruct sequence on every area connection leads back to its own end. */
        u32 back = fusion_goal_closed_target(area, room, i);
        if (back != CROSSING_NO_ARRIVAL) {
            fusion_xing_exit = 0x10000u | back;     /* as a crossing exit below, to that end's own arrival */
            gLastDoorUsed = (u8)i;
            gSubGameMode1 = SUB_GAME_MODE_LOADING_ROOM;
            ColorFadingStart(COLOR_FADING_BLACK);
            ColorEffectCopyPalramToEwramPal2And1();
            FadeAllSounds(EXIT_SOUND_FADE);
            return 1;
        }
    }
#endif
    for (n = 0; n < fusion_exit_count; n++) {
        const struct FusionExit *e = &fusion_exits[n];
        u32 target = AOF_FUSION_TEST_EXIT_TARGET != CROSSING_NO_ARRIVAL ? AOF_FUSION_TEST_EXIT_TARGET : e->target;

        if (e->area != area || e->room != room || e->door != i || target == CROSSING_NO_ARRIVAL)
            continue;

        fusion_xing_exit = 0x10000u | target;
        gLastDoorUsed = (u8)i;      /* a valid door of this area (vanilla would store the destination door) */
        gSubGameMode1 = SUB_GAME_MODE_LOADING_ROOM;
        ColorFadingStart(COLOR_FADING_BLACK);
        ColorEffectCopyPalramToEwramPal2And1();
        FadeAllSounds(EXIT_SOUND_FADE);
        return 1;
    }
    return 0;                       /* an unlisted area connection: vanilla */
}

#ifdef AOF_FUSION_MARS
/* MARS base only. Called from RoomReset's door tail (hooks.s, 0x08064E38) with the door record RoomReset entered
 * through, where MARS's SetSamusExitPos would put Samus at its StartingLocation on a game's first room load. For an
 * arrival (fusion_xing_place set by fusion_arrive, exactly 1 or 2) Samus is put at the door's exit instead, by the
 * formula of vanilla's door tail (0x08064E38-0x08064E5A; tools/fusion_doors.py: x = xStart*64 + (xExit+8)*4,
 * y = (yEnd+1)*64 + yExit*4 - 1); a fresh arrival also stands and faces into the room (the job vanilla's keep-door
 * hook does through fusion_arrival_pose; a resumed one got it from fusion_resume_place). Returns 1 if it placed
 * her, 0 to let MARS's routine run (every other room load). The arrival's music was started by fusion_arrive. */
u32 fusion_mars_exit_pos(const u8 *door)
{
    u32 how = fusion_xing_place;

#if AOF_HERO_UNITS && AOF_SAVE_LAYER
    if (how == FUSION_PLACE_WARP) {         /* R2 batch 14, lane SW: a warp's new game (fusion_warp_start): her record */
        fusion_xing_place = 0;              /* taken, then MARS's own new-game placement at its StartingLocation */
#if !defined(AOF_NO_NATIVE_RECORD)
        if (*(volatile u8 *)0x03006FDF)
            native_apply();
#endif
        return 0;
    }
#endif
    if (how != FUSION_PLACE_FRESH && how != FUSION_PLACE_RESUMED)
        return 0;
    fusion_xing_place = 0;
    gSamusData_position[0] = (s16)(door[2] * 64 + ((s8)door[7] + 8) * 4);
    gSamusData_position[1] = (s16)((door[5] + 1) * 64 + (s8)door[8] * 4 - 1);
    if (how == FUSION_PLACE_FRESH) {
        gSamusData_pose = (u8)arrival_pose_at(door);
        gSamusData_direction = ((s8)door[7] < 0) ? KEY_LEFT : KEY_RIGHT;
        /* m14: a fresh arrival on MARS reaches neither fusion_arrival_pose (vanilla's keep-door hook) nor
         * fusion_resume_place, so her record is taken here, as fusion_arrival_pose takes it on the vanilla base. Lane
         * F found it for the one-pool images (measured: without it, a Metroid from the castle never reached MARS's
         * count on a first arrival on the station); lane S (R1) takes her record here in every MARS image, since a
         * statue swap makes the case reachable without the one pool: New as Soma, a swap to Samus in the castle, her
         * first crossing onto the station (check swap-first-station-mars). FUSION_MUT_MARS_FIRST_NO_APPLY is that
         * check's breakage (her record taken only in one-pool images, as before). */
#if AOF_ONE_POOL
        native_apply();
#elif AOF_HERO_UNITS && AOF_SAVE_LAYER && !defined(AOF_NO_NATIVE_RECORD) && !defined(FUSION_MUT_MARS_FIRST_NO_APPLY)
        if (*(volatile u8 *)0x03006FDF)         /* Samus is the hero (fusion_arrive, at the start-up) */
            native_apply();
#endif
#if AOF_ONE_POOL
        fusion_foreign_drain();
#endif
    }
    return 1;
}
#endif
