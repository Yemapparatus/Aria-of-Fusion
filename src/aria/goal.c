/* goal.c - round R2, lane GA: the combined randomizer's goal on the castle side (docs/design/m14-goal-castle.md).
 *
 * Built into images with AOF_GOAL (build_combined.py --goal); its patches name that define. All addresses are VANILLA
 * Aria addresses; every engine symbol is named in symbols.txt. The seed's data is the seed table castle_goal
 * (tools/rando/patch/castle_goal.py), read through the defines AOF_SEED_CASTLE_GOAL_*: a table whose version byte is
 * not 1 (the image's fill byte: no writer ran) or whose bit is clear leaves that part as Aria has it.
 *
 * 1. The text (patch "goal-text"): Aria's string lookup sub_08041434(i) returns the string table's entry i (plus a
 *    language offset, 0 in the USA game: gEwramData+0x4D0 is 0 there). Its last step, the table's read, is replaced
 *    through a long jump (its entry is the Samus unit's gate, samus-pickups-text) by aria_goal_text below, which
 *    answers the seed's text for entries 374-376 (the
 *    Ancient Books' descriptions: "Gladiator (Biphron)", the lead, 2026-11-21) and 28 (the scene after Graham beaten
 *    with the souls, with Arikado's last box saying another evil must be defeated before the Chaotic Realm opens: the
 *    lead, 2026-11-21, "Arikado shoud deliver that message after Graham is defeated, not Graham himself"), and Aria's
 *    own entry for everything else.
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
 * ARIA_MUT_GOAL_NO_SEAL (the blocks are not set). */
#include "kernel.h"

#if AOF_GOAL

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned u32;

/* Engine data (symbols.txt). */
extern const u8 *const aria_string_table[];          /* ROM: the string table's pointers */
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

/* 1. The end of sub_08041434 (goal.s aria_goal_text_hook): the string of entry i (the language's offset added; the
 * USA game's is 0, so the entries named here are only ever asked with it). */
const u8 *aria_goal_text(u32 i)
{
    if (i - 374u < 3u && has(AOF_SEED_CASTLE_GOAL_HAS_BOOKS))
        return T_BOOKS + (i - 374u) * AOF_SEED_CASTLE_GOAL_BOOK_SIZE;
    if (i == 28u && has(AOF_SEED_CASTLE_GOAL_HAS_SCENE))
        return T_SCENE;
    return aria_string_table[i];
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

void aria_goal_frame(void)
{
#ifndef ARIA_MUT_GOAL_NO_SEAL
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
    ARIA_BLOCKS[w] |= bits;
    if (!(ARIA_A074 & 0xC0))
        ARIA_A074 |= 0x40;
#endif
}

#endif
