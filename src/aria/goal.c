/* goal.c - round R2, lane GA: the combined randomizer's goal on the castle side (docs/design/m14-goal-castle.md).
 *
 * Built into images with AOF_GOAL (build_combined.py --goal); its patches name that define. All addresses are VANILLA
 * Aria addresses; every engine symbol is named in symbols.txt. The seed's data is the seed table castle_goal
 * (tools/rando/patch/castle_goal.py), read through the defines AOF_SEED_CASTLE_GOAL_*: a table whose version byte is
 * not 1 (the image's fill byte: no writer ran) or whose bit is clear leaves that part as Aria has it.
 *
 * 1. The text (patch "goal-text"): Aria's string lookup sub_08041434(i) returns the string table's entry i (plus a
 *    language offset, 0 in the USA game: gEwramData+0x4D0 is 0 there). Its last step, the table's read, is replaced
 *    through a long jump (its entry is the Samus unit's gate, samus-pickups-text) by text.c aria_goal_text (since
 *    lane HD, 2026-11-26, it also serves Hammer's lines in 05-07), which asks aria_goal_entry below: the seed's text
 *    for entries 374-376 (the
 *    Ancient Books' descriptions: "Gladiator (Biphron)", the lead, 2026-11-21) and 28 (the scene after Graham beaten
 *    with the souls, with Arikado's last box saying another evil must be defeated before the Chaotic Realm opens: the
 *    lead, 2026-11-21, "Arikado shoud deliver that message after Graham is defeated, not Graham himself"), and 0 (Aria's
 *    own entry) for everything else.
 *
 * 2. Graham's souls (patch "goal-graham-souls"): Aria decides the true ending in the hit handler of Graham's first
 *    form (sub_080D4C98, measured: tools/spikes/goal-castle/graham.py): when that form falls it compares the equipped
 *    souls (gEwramData+0x1325C +0x0D red, +0x0E blue, +0x0F yellow) with Flame Demon (0x2C), Giant Bat (2) and
 *    Succubus (7) and, if all three match, sets bit 3 of +0x16 of his controller (the entity +0x11 names), which
 *    takes the rest of the fight to the true ending's scene (event flag 58 at its end) instead of the bad ending
 *    (room 11-23). A long jump over the comparison (0x080D4CEC) calls aria_goal_graham with the same two things and
 *    goes on at 0x080D4D0E as Aria does after it. The equipped bytes are the active hero's: Samus equips souls in
 *    Soma's soul menu (the lead, 2026-11-21: "just ensure that whatever player is active, has the right souls
 *    equipped"). When they match, world flag KERNEL_WORLD_GRAHAM is set (live; it joins the checkpoint at the next
 *    save, and a death or reset in the rest of the fight drops it with everything else of the fight).
 *
 * 3. The sealed room before Julius and the castle's point of no return (aria_goal_frame, called every frame in play
 *    from the HP display's draw, doppel.s): the finale's rooms (05-07, Julius's 05-06, 05-14 and the Chaotic Realm)
 *    meet the rest of the castle only at 05-07's ceiling, which leads up into the hole in 05-05's floor (read from the
 *    ROM's door lists: tools/spikes/goal-castle/). Both ends are closed for good in a goal image: 05-05's hole is a
 *    floor (the 16 px blocks 38-41 of block row 27, room x 608-671, y 432-447) and 05-07's ceiling band is a wall
 *    (block row 1, x 0-255, y 16-31), through Aria's own block bitmap (gEwramData+0xF0C0, 128 words a column of 32
 *    blocks, read by Aria's collision lookup while gEwramData+0xA074 bits 6-7 are non-zero, sub_08002200's way, and by
 *    the Samus unit's mirror of it). So 05-07 is reached only by the ship's landing after the Omega
 *    (crossings/aria.json ship-landing), and from there no way leads back into the castle or the Garden. Measured
 *    (tools/spikes/goal-castle/): without the blocks both heroes fall through the hole into 05-07 and ride 05-07's
 *    lift up into 05-05; with them neither does.
 *
 * Breakages for the checks (tools/emu_checks/goal_castle.py): ARIA_MUT_GOAL_VANILLA_SOULS (Aria's own three souls
 * are asked), ARIA_MUT_GOAL_NO_WORLD (the world flag is not set), ARIA_MUT_GOAL_NO_TEXT (Aria's own text),
 * ARIA_MUT_GOAL_NO_SEAL (the blocks are not set), ARIA_MUT_GOAL_NO_SMOKE (the seal's smoke, 4 below, is not made). */
#include "kernel.h"

#if AOF_GOAL

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned u32;

/* Engine data (symbols.txt). */
extern volatile u8 aria_cur_sector, aria_cur_room;

#define ARIA_BLOCKS    ((volatile u32 *)0x0200F0C0u)   /* gEwramData+0xF0C0: the 16 px block bitmap */
#define ARIA_A074      (*(volatile u8 *)0x0200A074u)   /* gEwramData+0xA074: bits 6-7 non-zero = the bitmap is read */

/* The seed table (tools/rando/patch/castle_goal.py). */
#define T_VERSION (*(const volatile u8 *)AOF_SEED_CASTLE_GOAL_VERSION)
#define T_HAS     (*(const volatile u8 *)AOF_SEED_CASTLE_GOAL_HAS)
#define T_SOULS   ((const volatile u8 *)AOF_SEED_CASTLE_GOAL_SOULS)
#define T_BOOKS   ((const u8 *)AOF_SEED_CASTLE_GOAL_BOOKS)
#define T_SCENE   ((const u8 *)AOF_SEED_CASTLE_GOAL_SCENE)

static u32 has(u32 bit)
{
#ifdef ARIA_MUT_GOAL_VANILLA_SOULS
    if (bit == AOF_SEED_CASTLE_GOAL_HAS_SOULS)
        return 0;
#endif
#ifdef ARIA_MUT_GOAL_NO_TEXT
    if (bit != AOF_SEED_CASTLE_GOAL_HAS_SOULS)
        return 0;
#endif
    return T_VERSION == 1 && (T_HAS & bit);
}

/* 1. For the end of sub_08041434 (text.c aria_goal_text): the seed's string of entry i (the language's offset added;
 * the USA game's is 0, so the entries named here are only ever asked with it), or 0 for Aria's own. */
const u8 *aria_goal_entry(u32 i)
{
    if (i - 374u < 3u && has(AOF_SEED_CASTLE_GOAL_HAS_BOOKS))
        return T_BOOKS + (i - 374u) * AOF_SEED_CASTLE_GOAL_BOOK_SIZE;
    if (i == 28u && has(AOF_SEED_CASTLE_GOAL_HAS_SCENE))
        return T_SCENE;
    return 0;
}

/* 2. Graham's first form has fallen (goal.s aria_goal_graham_hook): eq = gEwramData+0x1325C, ctl = his controller. */
void aria_goal_graham(const volatile u8 *eq, volatile u8 *ctl)
{
    static const u8 vanilla[3] = {0x2C, 0x02, 0x07};      /* Flame Demon, Giant Bat, Succubus */
    u32 seed = has(AOF_SEED_CASTLE_GOAL_HAS_SOULS), k;
    for (k = 0; k < 3; k++)
        if (eq[0x0D + k] != (seed ? T_SOULS[k] : vanilla[k]))
            return;
    *(volatile u16 *)(ctl + 0x16) |= 8;
#ifndef ARIA_MUT_GOAL_NO_WORLD
    kernel_world_set(KERNEL_ENGINE_ARIA, KERNEL_WORLD_GRAHAM);
#endif
}

/* 3. Every frame in play (doppel.s aria_dg_hud_hook): the two ends of the finale closed. */
#define SEAL_HOLE_WORD   (27u + (38u >> 5) * 128u)        /* 05-05: block row 27, blocks 38-41 (x 608-671) */
#define SEAL_HOLE_BITS   (0xFu << (38u & 31u))
#define SEAL_CEIL_WORD   (1u + (0u >> 5) * 128u)          /* 05-07: block row 1, blocks 0-15 (x 0-255) */
#define SEAL_CEIL_BITS   0xFFFFu

/* 4. The seal's smoke (the lead, 2026-11-22, question 7 of that day: "Yes", Aria's own barrier over the seal, so the
 * player sees why the way holds). Aria's barrier (object 0x06, Object06Update state 0: the one at 05-07's door to
 * Julius until Graham falls) is a column of 3 solid blocks and a smoke that its update makes every frame: an effect
 * particle (sub_08045CEC(x, y, 0x10, 5), every other frame) and a drifting one (sub_08045B44(x, y, vx 0x1000 +- 0x200,
 * vy +- 0x200, 7, 5), every frame, its +0x5C set to 0x0E), at its place plus Aria's random offsets: x +-4 px, y up to
 * 48 px above it (cvaos code_08040A38.s, Object06Update). Entities are placed in screen pixels (16.16): the barrier
 * adds Aria's camera (gEwramData+0xA09A, +0xA09E) to its own place before it sets its blocks. Here the same two
 * particles with the same arguments are made over 05-05's hole (x 608-671, up from its floor's bottom at y 448), spread
 * over its 64 px width and 24 px of height instead of the barrier's 8 x 48, and drifting either way at the barrier's
 * speed (the barrier's drifts away from its wall, rightwards: over the hole that carried the band 26 px past its right
 * edge, measured). Only while the hole is on screen. 05-07's end of the seal (block row 1, y 16-31) gets none: 05-07's
 * camera stays at y 48, so it is never on screen (measured: tools/spikes/goal-castle/smoke.py). The offsets come from
 * Aria's frame counter, not from Aria's random numbers, so that the castle's enemies roll as they did. No knockback
 * (the barrier's push of a hero that touches it): the seal is a floor, which the blocks already hold.
 * ARIA_MUT_GOAL_NO_SMOKE is the goal-seal check's breakage. */
#define ARIA_FRAME     (*(volatile u32 *)0x02000000u)  /* gEwramData+0: Aria's frame counter */
#define ARIA_CAM_X     (*(volatile u16 *)0x0200A09Au)  /* gEwramData+0xA09A: the camera, room pixels */
#define ARIA_CAM_Y     (*(volatile u16 *)0x0200A09Eu)

extern void *aria_fx_puff(int x, int y, int anim, int pal);
extern volatile u8 *aria_fx_wisp(int x, int y, int vx, int vy, int kind, int pal);

static u32 mix(u32 v)
{
    v ^= v >> 16;
    v *= 0x7FEB352Du;
    v ^= v >> 15;
    v *= 0x846CA68Bu;
    return v ^ (v >> 16);
}

static void seal_smoke(int x0, int y1)
{
    int sx = x0 - (int)ARIA_CAM_X, sy = y1 - (int)ARIA_CAM_Y;   /* the band's left edge and bottom, on screen */
    u32 f = ARIA_FRAME, r;
    int vx, vy;
    volatile u8 *w;
    if (sx < -64 || sx > 240 || sy < 0 || sy > 160 + 24)
        return;
    r = mix(f);
    if (f & 1)
        aria_fx_puff((sx + (int)(r & 63u)) << 16, (sy - 1 - (int)((r >> 6) % 24u)) << 16, 0x10, 5);
    r = mix(f ^ 0x9E3779B9u);
    vx = 0x1000 + (int)(r & 0x3FFu) - 0x200;                     /* the barrier's: 0x1000 +- 0x200, vy +- 0x200 */
    if (r & 0x400u)
        vx = -vx;
    vy = (int)((r >> 11) & 0x3FFu) - 0x200;
    r = mix(f ^ 0x632BE5ABu);
    w = aria_fx_wisp((sx + (int)(r & 63u)) << 16, (sy - 1 - (int)((r >> 6) % 24u)) << 16, vx, vy, 7, 5);
    if (w)
        w[0x5C] = 0x0E;
}

void aria_goal_frame(void)
{
    u32 w, bits;
    if (aria_cur_sector != 5)
        return;
    if (aria_cur_room == 5) {
        w = SEAL_HOLE_WORD;
        bits = SEAL_HOLE_BITS;
    } else if (aria_cur_room == 7) {
        w = SEAL_CEIL_WORD;
        bits = SEAL_CEIL_BITS;
    } else
        return;
#ifndef ARIA_MUT_GOAL_NO_SEAL
    ARIA_BLOCKS[w] |= bits;
    if (!(ARIA_A074 & 0xC0))
        ARIA_A074 |= 0x40;
#endif
#ifndef ARIA_MUT_GOAL_NO_SMOKE
    if (aria_cur_room == 5)
        seal_smoke(608, 448);
#endif
}

#endif
