/* texts.c - the lead's own texts in place of Aria's, for Soma's menu and the station's pickup box (lane P, round 4;
 * docs/design/m8-soma-pickups.md 23). Built into every image with the hero units: amenu.c's str() and pickups.c's
 * description both ask here first, so a text changed here changes in both.
 *
 * Aria's string table (soma_aria_strings) holds each text as `01 00`, its characters (ASCII from 0x20; 0x06 a new
 * line; 0x0B-0x0E the button set for an action; 0x0F-0x12 Aria's pad pictures), then 0x0A. An override is the part
 * after `01 00`. */
typedef unsigned char u8;
typedef unsigned u32;

#define DESC_ABILITY 0x257                           /* Aria's ability souls' descriptions: 0x257 + n (cvaos sub_08047330) */
#define GALAMOTH 5                                   /* ability soul 5 */

/* The lead, 2026-11-19: "Change Galamoth description on pickup and menu to "Resist the effects of cold and heat"" (his
 * Varia Suit on the station, m8-soma-mode.md 33). The line break is Aria's way: its other descriptions break at about
 * 30 characters (the menu's field is 22 tiles). */
static const u8 GALAMOTH_DESC[] = "Resist the effects of\x06" "cold and heat\x06\x0A";

/* (Round 6's playtest batch changed Hippogryph's "lid-jump", Aria's own string, to "mid-jump"; the lead, 2026-11-21:
 * "Hippogryph: That's funny. In that case leave it": Aria's own text again, m8-soma-pickups.md 49.) */

/* R2 lane GA, batch 14 (the lead, 2026-11-26: "I had one seed where the book text was fully vanilla, but the spoiler
 * log indicated they had been randomized"; docs/design/m14-goal-castle.md 3.5). The seed's Ancient Book texts
 * (Aria's strings 374-376) reach Aria's own menus through the goal's hook in Aria's string lookup (src/aria/goal.c 1),
 * but his menu on the station (amenu.c ITEM USE: str(0x15C + item)) and the station's pickup box read Aria's string
 * table directly, so a book read as Soma on the station showed Aria's own text. Here they ask the same seed table
 * (castle_goal, the writer tools/rando/patch/castle_goal.py), on the same terms as goal.c: an image with the goal's
 * code, a table of version 1 with its books bit. ARIA_MUT_GOAL_NO_TEXT (Aria's text in every menu) and
 * SOMA_MUT_GOAL_BOOKS_ARIA (the goal-books-station check's breakage: only here, as before) leave Aria's own. */
static const u8 *goal_book(u32 id)
{
#if AOF_GOAL && !defined(ARIA_MUT_GOAL_NO_TEXT) && !defined(SOMA_MUT_GOAL_BOOKS_ARIA)
    const u8 *p;
    if (id - 374u >= 3u || *(const volatile u8 *)AOF_SEED_CASTLE_GOAL_VERSION != 1
        || !(*(const volatile u8 *)AOF_SEED_CASTLE_GOAL_HAS & AOF_SEED_CASTLE_GOAL_HAS_BOOKS))
        return 0;
    p = (const u8 *)AOF_SEED_CASTLE_GOAL_BOOKS + (id - 374u) * AOF_SEED_CASTLE_GOAL_BOOK_SIZE;
    return p[0] == 1 ? p + 2 : p;                    /* the part after `01 00`, as every override here */
#else
    (void)id;
    return 0;
#endif
}

/* The text to show for Aria's string `id`, or 0 for Aria's own. */
const u8 *soma_text_override(u32 id)
{
    const u8 *b = goal_book(id);
    if (b)
        return b;
#ifdef SOMA_MUT_TEXT_GALAMOTH           /* the soma-pickup-box check's breakage: Aria's own text, as before */
    return 0;
#endif
#ifdef SOMA_MUT_TEXT_HIPPOGRYPH_MID     /* the soma-pickups-playtest check's breakage: the batch's "mid-jump" */
    if (id == DESC_ABILITY + 4)
        return (const u8 *)"Perform a high jump by pressing\x06\x0D in mid-jump.\x06\x0A";
#endif
    return id == DESC_ABILITY + GALAMOTH ? GALAMOTH_DESC : 0;
}
