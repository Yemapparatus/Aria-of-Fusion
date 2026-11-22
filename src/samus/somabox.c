/* Round R2, lane D (docs/design/m14-drops.md; m14-foreign-items.md 9): while Samus is the hero, what she takes of
 * Aria's own in the castle (a pickup, a soul) is Soma's, and its box names him first: "Soma: <Aria's text>", as
 * Soma's box names her ("Samus: Missile Tank", pickups.c).
 *
 *  - Aria's pickup box (cvaos sub_0800EF98(text id); site 0x0800EF98, replaced whole by sm_item_box): its four
 *    callers are the pickup touch's money, item, weapon and armour cases. It keeps the id at +0x420 (and +0x423 = 1)
 *    for the box's drawing in the next frames (sub_0800E0E8), unless +0x42C & 0x03000200. While she is the hero an
 *    id of Aria's (below SM_PK_TEXT_FIRST) is composed into BUF as "Soma: " + its string and replaced by the id
 *    TEXT_SOMA, which the text gate (pickups_hook.s) answers with BUF.
 *  - A soul's banner (cvaos sub_0800E708(index, type, z), from the soul's touch; site 0x0800E708, sm_soul_banner): it
 *    asks the text gate for the soul's name (id index + 0xE3, 0x11B, 0x133 or 0x156 by its type) while it draws, then
 *    for other texts. While she is the hero, sm_soul_banner marks that id (SOUL_ID) for the call and the gate answers
 *    it with "Soma: " + the name, composed into BUF; the mark is cleared when the routine returns.
 * The text format is Aria's: a two-byte head 0x01 0x00, the letters, then 0x06 0x0A (names) or 0x0A, and a zero.
 *
 * RAM: BUF, EWRAM 0x0203F2B8-0x0203F2E7 (48 B, granted R2 2026-11-22: just below aria_swap_state; zeroed at every
 * boot): +0..+45 the composed string (cut to fit, its zero at +45 at most), +46 u16 SOUL_ID; PK +0x3F u8 strings
 * composed (drops.c's block). */
#if defined(SM_PICKUPS) && AOF_ONE_POOL
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef void (*entity_fn)(u8 *e);

#define PK             0x0203DCC0u
#define PK8(o)         (*(volatile u8 *)(PK + (o)))
#define BUF            ((volatile u8 *)0x0203F2B8u)
#define BUF_TEXT       45u                              /* letters and head, then the zero at most at +45 */
#define SOUL_ID        (*(volatile u16 *)0x0203F2E6u)    /* BUF + 46: the soul name's id while its banner draws */
#define BOX_ID         (*(volatile u16 *)0x02000420u)    /* gEwramData + 0x420: the box's text id */
#define BOX_ON         (*(volatile u8 *)0x02000423u)     /* + 0x423: 1 = draw it */
#define BOX_HOLD       (*(volatile u32 *)0x0200042Cu)    /* + 0x42C: bits 0x03000200 hold every box */
#define PLAYER         ((u8 *)0x020004E4u)
#define TEXT_FIRST     0x7F00u                           /* pickups_hook.s SM_PK_TEXT_FIRST */
#define TEXT_SOMA      (TEXT_FIRST + 64u)                /* pickups_hook.s: answered with BUF */

extern void sm_update(u8 *e);
extern const u8 *sm_aria_text_of(u32 id);               /* sub_08041434, through the text gate */
extern void sm_aria_soul_banner_orig(u32 index, u32 type, u32 z);   /* somabox_hook.s: sub_0800E708 itself */

static int her(void)
{
    return *(entity_fn *)PLAYER == (entity_fn)sm_update;
}

/* "Soma: " + Aria's string s, into BUF (cut to fit, the zero kept). */
static void compose(const u8 *s)
{
    static const char pre[] = "Soma: ";
    u32 n = 0, i;
    if (s[0] == 0x01) {                  /* Aria's head, kept */
        BUF[n++] = s[0];
        BUF[n++] = s[1];
        s += 2;
    }
    for (i = 0; pre[i]; i++)
        BUF[n++] = (u8)pre[i];
    while (*s && n < BUF_TEXT)
        BUF[n++] = *s++;
    BUF[n] = 0;
    if (PK8(0x3F) != 0xFF)
        PK8(0x3F)++;
}

/* sub_0800EF98 replaced (patch soma-box): Aria's own steps, with the id of her take made "Soma: ". */
void sm_item_box(u32 id)
{
    u32 v = id & 0xFFFF;
#ifndef DROPS_MUT_NO_SOMA_BOX            /* a check's breakage: Aria's own box, unnamed, as before R2 */
    if (v < TEXT_FIRST && her()) {
        compose(sm_aria_text_of(v));
        v = TEXT_SOMA;
    }
#endif
    if (!(BOX_HOLD & 0x03000200u)) {
        BOX_ON = 1;
        BOX_ID = (u16)v;
    }
}

/* sub_0800E708 entered (patch soma-soul-banner): while she is the hero, the soul's name id marked for the call. */
void sm_soul_banner(u32 index, u32 type, u32 z)
{
    static const u16 base[4] = {0xE3, 0x11B, 0x133, 0x156};   /* the routine's own name bases, by soul type */
#ifndef DROPS_MUT_NO_SOMA_BOX
    if (type < 4 && her())
        SOUL_ID = (u16)(base[type] + index);
#endif
    sm_aria_soul_banner_orig(index, type, z);
    SOUL_ID = 0;
}

/* The text gate (pickups_hook.s) for an id of Aria's: BUF when it is the marked soul name (composed now), else 0. */
const u8 *sm_soma_text(u32 id)
{
    if (!SOUL_ID || id != SOUL_ID)
        return 0;
    SOUL_ID = 0;                         /* once: its second lookup, if any, is Aria's own */
    compose(sm_aria_text_of(id));
    return (const u8 *)BUF;
}
#endif
