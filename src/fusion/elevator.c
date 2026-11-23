/* elevator.c - Fusion's elevators as crossing ends (docs/design/m2-boundaries-elevators.md).
 *
 * Leaving needs nothing here: an elevator end is an AREA_CONNECTION door whose trigger lies across the shaft
 * (3 blocks wide, 1 high). Samus rides through it in SPOSE_USING_ELEVATOR, BgClipCheckTouchingTransitionOnElevator
 * calls ConnectionCheckAreaConnection (vanilla 0x0806937C), and the exit hook there (crossing.c, fusion_try_exit) takes
 * a listed elevator door like any other area connection.
 *
 * Arriving is done here. An arrival is always the first room load of a game (gUnk_3000be3 == 0), so SamusInit has
 * reset Samus and the arrival code made her stand at the door's exit: for an elevator door that is the middle of the
 * shaft's end, in mid-air. Vanilla instead keeps the riding pose across the area load and moves her three blocks
 * further back along the ride (RoomLoad, mf src/room.c: "Adjust spawn position if using an elevator"; it is skipped
 * on a game's first room load). fusion_elevator_arrive() does the same for an arrival: Samus rides in from beyond
 * the door and Fusion's own SamusUsingElevator stops her on the platform, after which her own animation ends in
 * SPOSE_FACING_FOREGROUND, controllable, as after any vanilla ride.
 *
 * Where the move happens (lane PC, 2026-11-22, docs/design/m15-playtest-seed.md 3; the lead's playtest: "When a castle
 * door leads to a sector elevator heading up, the player starts on the elevator pad phasing into the top of the
 * elevator station ... the elevator cutscene is all messed up"): vanilla moves her at the end of RoomLoad, after
 * ScrollProcessGeneral has set the camera from her place at the door's exit (mf src/room.c RoomLoad). The move used to
 * be made in RoomReset's tail, before the camera, so the camera was worked out for a place three blocks beyond the
 * door, outside the room's scrolls: it stayed at the room's top left (0, 0). Riding down that is nearly right (the
 * ride starts at the top; only the camera's x was wrong, and it panned during the ride); riding up the hero was 400 px
 * below the camera, drawn wrapped at the pad's place at the top of the station, and rose out of sight while the camera
 * stayed at the top (measured, m15-playtest-seed.md 3). Now RoomReset's tail only gives her the riding pose
 * (fusion_elevator_arrive), and the move is made when SpriteLoadAllData starts (fusion_elevator_ride_in, from the
 * existing hook at 0x0800F6B4: InitAndLoadGenerics calls it after RoomLoad), so the camera is the one a vanilla ride
 * has: set with her at the door's exit.
 *
 * All addresses are VANILLA Fusion addresses; the hook site's bytes are the same in the MARS 0.14.1 base. */
#include "kernel.h"
#include "crossings.h"              /* the u8 ... s32 types */

#define DOOR_STRIDE 12
#define DOOR_TYPE_NONE 0
#define DOOR_TYPE_MASK 0x0F
#define DOOR_TYPE_AREA_CONNECTION 1
#define AREA_NORMAL_COUNT 7

#define GAME_MODE_IN_GAME 1
#define SPOSE_USING_ELEVATOR 23     /* mf include/constants/samus.h; RoomReset compares with 23 at 0x08064F08 */
#define KEY_UP 0x0040
#define KEY_DOWN 0x0080
#define PIXEL_SIZE 4                /* sub-pixels per pixel; SamusSetPose's elevator speed (mf src/samus.c) */
#define BLOCK_SIZE 64
#define RIDE_IN_BLOCKS 3            /* vanilla RoomLoad's offset for a rider arriving through an area load */
#define ELEVATOR_ANIM_RIDING 3      /* SamusUsingElevatorGfx holds frame 3 while riding (frame 4 is the stop) */

/* Test images only: leave elevator arrivals as they were before this file (Samus stands in mid-shaft at the door's
 * exit), to show what the hook changes (tools/emu_checks/fusion_elevator.py). Not set in normal builds. */
#ifndef AOF_FUSION_TEST_NO_ELEVATOR_ARRIVAL
#define AOF_FUSION_TEST_NO_ELEVATOR_ARRIVAL 0
#endif
/* Test images only (x-elevators' mutation elev-early): the move made in RoomReset's tail again, before the camera is
 * set, as before 2026-11-22. Not set in normal builds. */
#ifndef AOF_FUSION_TEST_ELEVATOR_EARLY_MOVE
#define AOF_FUSION_TEST_ELEVATOR_EARLY_MOVE 0
#endif

/* struct SamusData (mf include/structs/samus.h) at gSamusData 0x03001244, as fields. */
struct ElevSamus {
    u8 unk_0, pose, turning, forcedMovement, walljumpTimer, invincibilityTimer, speedboostingCounter;
    u8 armCannonDirection, weaponHighlighted, newProjectile, cooldownTimer, unk_B, chargeBeamCounter, diagonalAim;
    u8 armRunningFlag, counter;
    u16 lastWallTouchedMidAir, direction, elevatorOrClimbingDirection, xPosition, yPosition;
    s16 xVelocity, yVelocity;
    u16 slopeType;
    u8 standingStatus, animationDurationCounter, currentAnimationFrame, shooting;
};

extern const u8 *const sAreaDoorPointers[];
extern volatile struct ElevSamus fusion_elev_samus;     /* gSamusData */
extern volatile u16 fusion_elev_prev_y;                 /* gPreviousYPosition */
extern volatile u8 gCurrentArea, gLastDoorUsed, gUnk_3000be3, gPauseScreenFlag, gIsLoadingFile;
extern volatile s16 gMainGameMode;

/* The door record if (area, door) is an elevator end: an AREA_CONNECTION whose trigger is one block high and three
 * wide (the shape of all 14 elevator ends, docs/design/m2-boundaries-elevators.md); else 0. */
static const u8 *elevator_door(u32 area, u32 index)
{
    const u8 *d;
    u32 i;

    if (area >= AREA_NORMAL_COUNT)
        return 0;
    d = sAreaDoorPointers[area];
    for (i = 0; i < index; i++, d += DOOR_STRIDE)
        if (d[0] == DOOR_TYPE_NONE)
            return 0;
    if ((d[0] & DOOR_TYPE_MASK) != DOOR_TYPE_AREA_CONNECTION)
        return 0;
    if (d[4] != d[5] || d[3] != d[2] + 2)
        return 0;
    return d;
}

/* Called from RoomReset's tail (elevator_hooks.s, 0x08064F04), after Samus was placed and the camera set, before
 * RoomReset tests for the riding pose (0x08064F06, which then sets gDisableDoorsAndTanks = 0x80, as for a vanilla
 * ride). Acts only on a game's first room load in play (an arrival) that placed Samus exactly at an elevator door's
 * exit; every other room load is untouched. A door in the top half of the room is ridden down into, one in the
 * bottom half up into (top ends are at block y 2, bottom ends at 21 in every elevator room). */
/* The elevator door whose exit Samus stands exactly at, on a game's first room load in play (an arrival); else 0. */
static const u8 *arrival_at_elevator(void)
{
    volatile struct ElevSamus *s = &fusion_elev_samus;
    const u8 *d;
    u32 x, y;

    if (AOF_FUSION_TEST_NO_ELEVATOR_ARRIVAL || gMainGameMode != GAME_MODE_IN_GAME || gUnk_3000be3 != 0 || gPauseScreenFlag != 0)
        return 0;
    d = elevator_door(gCurrentArea, gLastDoorUsed);
    if (d == 0)
        return 0;
    x = (u32)(d[2] * BLOCK_SIZE + ((s8)d[7] + 8) * 4) & 0xFFFF;
    y = (u32)((d[5] + 1) * BLOCK_SIZE + (s8)d[8] * 4 - 1) & 0xFFFF;
    if (s->xPosition != x || s->yPosition != y)
        return 0;                       /* not placed at this door (e.g. a start location of the base's own) */
    return d;
}

/* Three blocks back along the ride, as vanilla RoomLoad moves a rider (BLOCK_TO_SUB_PIXEL(3) against the ride). */
static void ride_in_move(void)
{
    volatile struct ElevSamus *s = &fusion_elev_samus;

    if (s->elevatorOrClimbingDirection == KEY_UP)
        s->yPosition = (u16)(s->yPosition + RIDE_IN_BLOCKS * BLOCK_SIZE);
    else
        s->yPosition = (u16)(s->yPosition - RIDE_IN_BLOCKS * BLOCK_SIZE);
    fusion_elev_prev_y = s->yPosition;
}

void fusion_elevator_arrive(void)
{
    volatile struct ElevSamus *s = &fusion_elev_samus;
    const u8 *d;

    if (gIsLoadingFile != 0 || (d = arrival_at_elevator()) == 0)
        return;
    s->pose = SPOSE_USING_ELEVATOR;
    s->xVelocity = 0;
    s->chargeBeamCounter = 0;
    s->animationDurationCounter = 0;
    s->currentAnimationFrame = ELEVATOR_ANIM_RIDING;
    if (d[4] < 8) {                     /* top end: ride down into the room from above */
        s->elevatorOrClimbingDirection = KEY_DOWN;
        s->yVelocity = -PIXEL_SIZE;
    } else {                            /* bottom end: ride up into the room from below */
        s->elevatorOrClimbingDirection = KEY_UP;
        s->yVelocity = PIXEL_SIZE;
    }
    if (AOF_FUSION_TEST_ELEVATOR_EARLY_MOVE)
        ride_in_move();
}

/* Called when SpriteLoadAllData starts (hooks.s fusion_hook_spriteload, 0x0800F6B4; InitAndLoadGenerics calls it after
 * RoomLoad, whose ScrollProcessGeneral has set the camera): an arrival that fusion_elevator_arrive gave the riding
 * pose, still at the door's exit, is moved three blocks back along the ride, where vanilla's RoomLoad tail puts a
 * rider. A first room load's SamusInit never leaves the riding pose, so it is this file's arrival or nothing. */
void fusion_elevator_ride_in(void)
{
    if (AOF_FUSION_TEST_ELEVATOR_EARLY_MOVE || fusion_elev_samus.pose != SPOSE_USING_ELEVATOR)
        return;
    if (arrival_at_elevator() != 0)
        ride_in_move();
}
