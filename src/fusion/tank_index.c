/* tank_index.c - MARS base only: a tank touched gives its own spot's item (docs/design/m8-soma-pickups.md 12.5; lane P
 * of docs/design/m8-orchestration.md, round 2).
 *
 * MARS's tank touch (randomizer/tank-majors.s, the area at MARS address 0x0806C3CE) takes the minor-location index
 * from the room's tank slot that the touched block's clip value names (RoomTanks, 4 bytes a slot, +2 the index).
 * MARS's per-seed patcher rewrites every tank block's clip value to its slot's (mars_patcher item_patcher.py
 * TANK_CLIP); the bare MARS base (--fusion-base mars) never ran it and keeps vanilla's clip values, which name the
 * vanilla kind of tank, not the slot. So there a tank can give another spot's item, or, when it names an empty slot
 * (0xFF), nothing, and the game then stands in the time stop (measured, m8-soma-pickups.md 5: Sector 4 room 23's
 * Power Bomb Tank). Round 1 fixed it only in images built with --soma-pickups (src/soma/pickups.c spot_index); this
 * fixes every image on a MARS base: patch fusion-mars-tank-index replaces the slot lookup with
 * fusion_mars_tank_index, which asks MARS's own GetItemIndex (optimization/item-check.s, MARS address 0x08060F62:
 * the search by area, room and block that SetTankAsCollected makes when the box closes) for the block in
 * LastTankCollected, and keeps MARS's slot index only when that finds nothing. On the seeded mars-demo base both
 * give the same index (INFERRED: the patcher's clip values name the right slot). */
#include "kernel.h"
#include "crossings.h"                             /* the u8 ... s32 types */

#ifdef AOF_FUSION_MARS

#define ROOM_TANKS ((volatile u8 *)0x030053DC)       /* MARS RoomTanks (inc/structs.inc) */
#define LAST_TANK ((volatile u8 *)0x03004FA4)        /* MARS LastTankCollected: u16 clip value, u8 x, u8 y */

extern int mars_GetItemIndex(u32 x, u32 y);          /* MARS address 0x08060F62; -1 when the block is no location */

/* slot1: MARS's r5 at 0x0806C3CE, the slot named by the clip value, plus one. Returns the index for
 * ObtainMinorLocation. */
u32 fusion_mars_tank_index(u32 slot1)
{
    u32 idx = ROOM_TANKS[((slot1 - 1) & 3) * 4 + 2];
#if !defined(FUSION_MUT_TANK_SLOT) && !defined(SOMA_MUT_PK_SLOT)  /* the checks' breakage: MARS's slot, as before */
    int i = mars_GetItemIndex(LAST_TANK[2], LAST_TANK[3]);
    if (i >= 0)
        idx = (u32)i;
#endif
    return idx;
}

/* Patch fusion-mars-tank-index (MARS address 0x0806C3CE: ldr r1, =RoomTanks; subs r0, r5, #1; lsls r0, r0, #2;
 * adds r1, r1, r0; ldrb r0, [r1, #2]): r0 and r1 are loaded there, lr is not live (the bl ObtainMinorLocation at
 * 0x0806C3D8 that follows replaces it), r2 and r3 are not read after that call's arguments. Returns to 0x0806C3D8
 * with r0 the index. */
__attribute__((naked)) void fusion_hook_mars_tank_index(void)
{
    __asm__ volatile(
        "mov r0, r5\n"
        "ldr r1, =fusion_mars_tank_index\n"
        "bl 9f\n"
        "ldr r1, =fusion_mars_tank_resume\n"
        "bx r1\n"
        "9: bx r1\n"
        ".ltorg\n");
}

#endif
