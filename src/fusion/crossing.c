/* crossing.c - Fusion's side of a crossing: arriving in a room from the kernel's pending-arrival token, and leaving
 * through a listed exit door. Reached from the assembly entry points in hooks.s (one per patched site).
 *
 * All addresses in comments are VANILLA Fusion addresses (Fusion is not moved in the image). Engine names follow
 * the mf decomp. Design, register-safety proofs, measurements and limits: docs/design/m1-fusion-track.md.
 *
 * Prototype scope (2026-11-11): vanilla Fusion without MARS; no shared save, so every arrival starts from Fusion's
 * own new-game state (Sram_InitSaveFile) and nothing is carried across a crossing. */
#include "kernel.h"
#include "crossings.h"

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

static const u8 *door_at(u32 area, u32 index)
{
    const u8 *d = sAreaDoorPointers[area];
    u32 i;

    for (i = 0; i < index; i++, d += DOOR_STRIDE)
        if (d[0] == DOOR_TYPE_NONE)
            return 0;               /* index past the end of the list */
    return d[0] == DOOR_TYPE_NONE ? 0 : d;
}

/* Called once per start-up, from InitializeGame's epilogue (hooks.s). Takes the pending arrival (the kernel
 * contract asks for exactly one take, after the L+R test at 0x08000824). With no arrival record, return and let
 * vanilla continue to the title. With one, set up Fusion's own new-file state, then make the first main-loop pass
 * load the arrival room as the first room of a game, entered through the arrival door. */
void fusion_arrive(void)
{
    const struct FusionArrival *a;
    const u8 *door;
    u32 local = kernel_take_arrival(KERNEL_ENGINE_FUSION);

    if (local == KERNEL_NO_ARRIVAL || local == 0 || local > fusion_arrival_count)
        return;                     /* cold boot, or a normal boot through a crossing: vanilla title */
    a = &fusion_arrivals[local - 1];
    if (a->area >= AREA_NORMAL_COUNT)
        return;
    door = door_at(a->area, a->door);
    if (door == 0 || door[1] != a->room)
        return;                     /* bad record: a vanilla boot is the safe failure */

    /* What the title and file select would have done for "new file" (title step 0, then Sram_CheckLoadSaveFile's
     * new-file branch, 0x08080664-0x080806D8 and 0x080806E0-0x08080716). */
    SetLanguage(0);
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

    /* The arrival. Sram_InitSaveFile set the new game's Docking Bay start (area 0, door 0) and hid Samus for the
     * intro's ship sequence (gDisableDrawingSamusAndScrollingFlag = 1); the arrival replaces both. */
    gEventCounter = a->event;
    gCurrentArea = a->area;
    gCurrentRoom = a->room;
    gLastDoorUsed = a->door;
    fusion_xing_arrival = (u8)local;
    fusion_xing_keep_door = 1;      /* RoomReset keeps gLastDoorUsed (hooks.s, 0x08064B80) */
    gDisableDrawingSamusAndScrollingFlag = 0;
    gCurrentCutscene = 0;

    /* Input latch: keys held through the crossing are not new presses (no pause menu from a held START). */
    gButtonInputCopy = (u16)(KEY_MASK & ~REG_KEYINPUT);
    gChangedInput = 0;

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
    gSamusData_pose = SPOSE_STANDING;
    if (d != 0)
        gSamusData_direction = ((s8)d[7] < 0) ? KEY_LEFT : KEY_RIGHT;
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
