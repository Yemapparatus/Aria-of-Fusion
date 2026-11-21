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

/* Round 6's playtest batch (m8-soma-pickups.md 46; the lead, 2026-11-21: 'Hippogryph description "mid-jump" looks like
 * a typo'): Aria's own string reads "Perform a high jump by pressing / [L] in lid-jump." (the user's ROM, read); the
 * same with "mid-jump", Aria's line break and its button code (0x0D, L on the station) kept. */
#define HIPPOGRYPH 4                                 /* ability soul 4 */
static const u8 HIPPOGRYPH_DESC[] = "Perform a high jump by pressing\x06\x0D in mid-jump.\x06\x0A";

/* The text to show for Aria's string `id`, or 0 for Aria's own. */
const u8 *soma_text_override(u32 id)
{
#ifdef SOMA_MUT_TEXT_GALAMOTH           /* the soma-pickup-box check's breakage: Aria's own text, as before */
    return 0;
#endif
#ifndef SOMA_MUT_TEXT_HIPPOGRYPH        /* the soma-pickups-playtest check's breakage: Aria's own "lid-jump" */
    if (id == DESC_ABILITY + HIPPOGRYPH)
        return HIPPOGRYPH_DESC;
#endif
    return id == DESC_ABILITY + GALAMOTH ? GALAMOTH_DESC : 0;
}
