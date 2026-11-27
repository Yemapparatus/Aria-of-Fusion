/* text.c - the tail of Aria's string lookup (patch "goal-text", goal.s aria_goal_text_hook): the strings our code
 * serves in place of Aria's. Built into images with AOF_ARIA_TEXT (the goal, or the ship: tools/build_combined.py).
 *
 * Aria's string lookup sub_08041434(i) returns the string table's entry i (plus a language offset, 0 in the USA game).
 * Its last step, the table's read, is replaced by aria_goal_text below, which answers:
 *  - Hammer's lines in 05-07 (lane HD; the lead, 2026-11-26: "I want to write hammer's dialogue in the Garden
 *    myself"; docs/design/m14-ship-garden.md 8), in images with the ship (AOF_SHIP_DEPART, where ship.c makes him
 *    there): his talk (sub_08065DB8) picks a conversation number by story flags, 0x29-0x2D, which is the string table
 *    entry it shows (sub_08067934 asks this lookup for it; cvaos code_08060B98.s). In 05-07, and only there, every one
 *    of the five is the lead's text, compiled from text/hammer-garden.txt (tools/hammer_text.py: Hammer's portrait
 *    and name, his lines and boxes, then the end, after which his talk opens his shop as Aria's does). Elsewhere (00-00
 *    and his other rooms) he says Aria's own lines;
 *  - the goal's text (goal.c aria_goal_entry, AOF_GOAL): the Ancient Books' descriptions and the scene after Graham;
 *  - Aria's own entry for everything else.
 * Breakages (tools/emu_checks/hammer_text.py): ARIA_MUT_HAMMER_TEXT_ARIA (Aria's own lines in 05-07 too),
 * ARIA_MUT_HAMMER_TEXT_ANYROOM (the lead's text in every room). */
#include "kernel.h"

#if AOF_ARIA_TEXT

typedef unsigned char u8;
typedef unsigned u32;

extern const u8 *const aria_string_table[];          /* ROM: the string table's pointers (symbols.txt) */

#if AOF_SHIP_DEPART
#include "aria_hammer_text.h"                         /* generated: aria_hammer_garden_text */

extern volatile u8 aria_cur_sector, aria_cur_room;

#define HAMMER_FIRST 0x29u                            /* his conversations 0x29-0x2D (sub_08065DB8) */
#define HAMMER_COUNT 5u

static const u8 *hammer(u32 i)
{
    if (i - HAMMER_FIRST >= HAMMER_COUNT)
        return 0;
#ifdef ARIA_MUT_HAMMER_TEXT_ARIA
    return 0;
#endif
#ifndef ARIA_MUT_HAMMER_TEXT_ANYROOM
    if (aria_cur_sector != 5 || aria_cur_room != 7)
        return 0;
#endif
    return aria_hammer_garden_text;
}
#endif

#if AOF_GOAL
const u8 *aria_goal_entry(u32 i);                     /* goal.c */
#endif

/* The end of sub_08041434 (goal.s aria_goal_text_hook): the string of entry i (the language's offset added; the USA
 * game's is 0, so the entries named here are only ever asked with it). */
const u8 *aria_goal_text(u32 i)
{
    const u8 *s = 0;
#if AOF_SHIP_DEPART
    s = hammer(i);
#endif
#if AOF_GOAL
    if (!s)
        s = aria_goal_entry(i);
#endif
    return s ? s : aria_string_table[i];
}

#endif
