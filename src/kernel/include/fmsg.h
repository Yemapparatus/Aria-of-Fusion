/* The castle's two-line box for a Samus item (batch 16, lane C; docs/design/m14-foreign-items.md 14). The lead
 * (2026-11-27): "Samus item descriptions shouid match vanilla when Soma picks them up"; the Reading: the message vanilla
 * Fusion shows for that item, in either world; the lead's choice for the castle: a two-line box in Aria's dialogue
 * style, the game waiting for A, and the same box for Samus's own castle takes ("Yes, same box").
 *
 * Images with the one item pool only (AOF_ONE_POOL). The Samus unit asks for the box when either hero takes one of her
 * items in the castle (src/samus/pickups.c); the Aria unit shows it from the HP display's draw (src/aria/fmsg.c).
 * Keycards, the infant Metroids and the Charged Swing keep their own boxes (they have no index here).
 *
 * State, Aria EWRAM 0x0203F200-0x0203F26F (granted, R2-ram.md 2026-11-27; zero at every boot as Aria clears EWRAM):
 *  +0x00 u8  phase: 0 none, 1 asked (the Samus unit), 2 up
 *  +0x01 u8  frames since it opened
 *  +0x02 u8  the frame counter's low byte of the last frame taken (the HP display's draw runs up to three times)
 *  +0x03 u8  the upgrade asked for (MARS's id)
 *  +0x04 u8  boxes opened   +0x05 u8 boxes closed (diagnostic)
 *  +0x06 u8  gEwramData+0xA074 as it was at the opening (bit 0: the entities' updates stopped, Aria's world stop;
 *            bit 1: START and SELECT open the pause menu and the map); both put back at the close
 *  +0x07 u8  the box's first map column   +0x08 u8 its columns
 *  +0x09 u8  the message's entry in the image's English table   +0x0A u8 1 = the table is vanilla Fusion's
 *  +0x0B u8  frames it waited before opening (diagnostic)
 *  +0x0C u8  the next upgrade asked while one is asked or up (a take while the hero is held: an item falling onto
 *            him), shown when that one closes   +0x0D..+0x0F spare
 *  +0x10     the first line in Aria's text format (0x01 0x00, the letters, 0x0A 0x00), 48 bytes
 *  +0x40     the second line, likewise */
#ifndef AOF_FMSG_H
#define AOF_FMSG_H

#define FMSG_STATE      0x0203F200u
#define FMSG_LINE1      0x10u
#define FMSG_LINE2      0x40u
#define FMSG_LINE_BYTES 48u
#define FMSG_ASKED      1u
#define FMSG_UP         2u

/* MARS's English message table entry of MARS's upgrade `up` (its enums.inc ids 1-26), or 0 when the item keeps its
 * own box. Entries 1-22 and 50-52 of MARS's table are vanilla Fusion's entries 0-21 and 39-41, their texts the
 * vanilla ROM's (m14-foreign-items.md 13.1). Indices only: no text of the game is here. */
static inline unsigned fmsg_entry(unsigned up)
{
    static const unsigned char e[27] = {
        [2] = 5,  [3] = 11, [4] = 18, [6] = 7,  [7] = 12, [8] = 15, [10] = 6, [11] = 16, [13] = 9, [14] = 19,
        [15] = 8, [16] = 14, [17] = 21, [18] = 17, [20] = 10, [21] = 20, [22] = 13, [23] = 22, [24] = 51,
        [25] = 50, [26] = 52,
    };
    return up < 27 ? e[up] : 0;
}

/* From the Samus unit: ask for the box of `up` (the Aria unit opens it once nothing else holds the screen). */
static inline void fmsg_ask(unsigned up)
{
    volatile unsigned char *s = (volatile unsigned char *)FMSG_STATE;
    if (s[0]) {
        s[0x0C] = (unsigned char)up;             /* one waits for the box before it */
        return;
    }
    s[3] = (unsigned char)up;
    s[0x0B] = 0;
    s[0] = FMSG_ASKED;
}

#endif
