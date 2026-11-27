/* doppel.c - Lane D, the Doppelganger in the castle (docs/design/m10-doppelganger.md; the lead, 2026-11-19: "Write
 * our own"; a set is his souls, weapon, armour and accessory; SELECT swaps the sets, UP+SELECT opens the map, LEFT and
 * RIGHT on his soul page switch between A and B).
 *
 * Two sets. The set he wears is Aria's own: the six bytes of the player block +0x0C..+0x11 (weapon, red, blue and
 * yellow soul, armour, accessory). The other set is kept here, in struct Dg (EWRAM 0x0203F2F0, zero at every boot),
 * and across boots in his kernel record's status area (payload +0x190..+0x197, until now written as zeros and ignored
 * on load; port-hero-records.md): +0 DG_REC_MAGIC, +1 the set he wears (0 A, 1 B), +2..+7 the other set. So it goes
 * where his record goes: a statue save commits it, a death and a Continue bring back the checkpoint's, a crossing
 * carries it (the record is written at every exit, SLEEP and statue: crossing.c soma_native_store, which takes the
 * status bytes from aria_dg_status), and on the station the Soma unit swaps the same bytes (src/soma/doppel.c).
 *
 * At every boot that creates the player (an arrival, a Continue, a resume; crossing.c aria_player_init, before Aria's
 * own init and mode 4's stats) aria_dg_boot reads his record once: the other set and the set he wears, and the worn
 * set itself, so that a swap made on the station is still a swap here (the castle's own slot holds the worn set as he
 * left the castle). Each byte is checked against what the block owns; one he does not own is left empty.
 *
 * A swap (aria_dg_select, from the in-game SELECT test, doppel.s; aria_dg_soulset_update, LEFT or RIGHT on the soul
 * page's slot column) exchanges the six bytes and then does what Aria's own soul equip does (sub_080499B4, read):
 * the stats from what he wears (sub_0804AD9C), the yellow soul's effects off (sub_080321C4) and the worn yellow soul's
 * on (sub_08031FC4 with force 1, as sub_0804B26C does after an equipment change). An active guardian ends by itself
 * when its byte changes (measured: tools/spikes/doppelganger/castle_probe.py blue).
 *
 * The soul page shows which set he wears: "A" and "B" in BG0's rows 0-1 beside the page's title, the worn one white
 * (BG row 3), the other grey (row 7), drawn with Aria's large font into BG0 tiles 0x1F8-0x1FB (VRAM 0x06007F00),
 * which no page of the menu names and the room leaves unused (tools/spikes/doppelganger/castle_pages.py and
 * castle_restore.py: Aria's menu does not put that VRAM back, and the rooms measured hold zeros there).
 *
 * Test defines (checks' breakages, never shipping builds): ARIA_MUT_DG_NO_STATS (a swap writes the bytes only),
 * ARIA_MUT_DG_NO_KEEP (the record's status bytes written as zeros: set B is lost at a save, a crossing, a death),
 * ARIA_MUT_DG_SELECT_MAP (every SELECT opens the map, as vanilla), ARIA_MUT_DG_NO_PAGE (LEFT and RIGHT do nothing on
 * the soul page), ARIA_MUT_DG_NO_TAKE (a boot takes set B but not the worn set from his record: a swap made on the
 * station is undone in the castle), ARIA_MUT_DG_NO_EQUIP (round 5: LEFT and RIGHT do nothing on the EQUIP page, which
 * shows no mark), ARIA_MUT_DG_NO_HUD (round 5: no mark beside the HUD).
 *
 * Round 5, lane M2 (the lead, 2026-11-20; m10-doppelganger.md 10): the EQUIP page switches the sets as the soul page
 * does and shows the same mark; in play the letter of the set he wears stands beside Aria's HUD (aria_dg_hud). */
#include "kernel.h"
#include "crossings.h"

void aria_equip_stats(void);
void aria_yellow_off(void);
void aria_yellow_on(u32 yellow, u32 force);
s32 aria_soulset_init(void *page);
s32 aria_soulset_update(void *page);
void aria_soulset_names(void *page);
void aria_soulset_list(void *page, s32 slot);
void aria_soulset_desc(void *page);
void aria_soulset_mpbox(void *page);
void aria_soulset_after_clear(void);
void aria_menu_atkdef(s32 x, s32 y);
void aria_menu_stats(s32 x, s32 y);
void aria_menu_status(s32 x, s32 y);
void aria_play_song(u32 id);
s32 aria_equip_init(void *page);
s32 aria_equip_update(void *page);
void aria_equip_names(void);
void aria_equip_desc(volatile u8 *block, void *page);
void aria_equip_icons(volatile u8 *block, void *page);
void aria_equip_list(volatile u8 *block, void *page, s32 slot);
void aria_menu_list_draw(void *page, s32 x);

extern volatile u8 aria_player_block[];
extern volatile u16 aria_input_held, aria_input_new, aria_input_repeat;
extern volatile u32 aria_visitor_hook[];
extern const u8 aria_font_large[], aria_font_widths[], aria_font_small[], aria_font_small_widths[];

#define KEY_A      0x0001
#define KEY_B      0x0002
#define KEY_RIGHT  0x0010
#define KEY_LEFT   0x0020
#define KEY_UP     0x0040
#define KEY_DOWN   0x0080
#define DPAD       0x00F0

#define PB aria_player_block
#define PB_EQ 0x0C                  /* weapon, red, blue, yellow, armour, accessory */
#define PB_CHARACTER 0x0A           /* currentCharacter: 0 Soma */
#define NONE 0xFF                   /* no weapon, armour or accessory (Aria's "---") */
#define DG_MAGIC 0xD6               /* struct Dg +0 once this boot has read his record */
#define DG_REC_MAGIC 0xD6           /* his record's status +0: the sets are there */
#define VISITOR_MAGIC 0x56495331u   /* crossing.c: the Samus unit's hook word while she is the hero */
#define SND_SWAP 0xF4               /* Aria's equip sound (m9-soma-menu.md 3) */

struct Dg {                 /* at 0x0203F2F0 (aria_dg), zero at every boot */
    u8 loaded;              /* +0 DG_MAGIC: aria_dg_boot ran in this boot */
    u8 on;                  /* +1 1: Soma is the hero of this boot (the Doppelganger works) */
    u8 set;                 /* +2 the set he wears: 0 A, 1 B */
    u8 other[6];            /* +3 the other set, in the block's order */
    u8 swaps;               /* +9 swaps by SELECT in play */
    u8 maps;                /* +A UP+SELECT left to the map */
    u8 pages;               /* +B swaps on the soul page */
    u8 dropped;             /* +C bytes emptied at a swap or a boot because he does not own them */
    u8 fromRec;             /* +D 1 his record carried the sets at this boot, 2 and the worn set was taken from it */
    u8 equips;              /* +E round 5 (lane M2): swaps on the EQUIP page */
    u8 st8;                 /* +F lane C, round 6: his record's status byte +8 as this boot read it (bit 0 the charged
                             * swing, src/soma/charge.c), written back at every store */
};
extern volatile struct Dg aria_dg;
#define D aria_dg

#if AOF_HERO_UNITS && !defined(AOF_NO_NATIVE_RECORD)
/* port-hero-records.md: CRC-16 CCITT of the payload (as crossing.c and the Soma unit compute it). */
static u32 crc16(const u8 *p, u32 n)
{
    u32 c = 0xFFFF, i, k;
    for (i = 0; i < n; i++) {
        c ^= (u32)p[i] << 8;
        for (k = 0; k < 8; k++)
            c = (c & 0x8000) ? ((c << 1) ^ 0x1021) & 0xFFFF : (c << 1) & 0xFFFF;
    }
    return c;
}
#endif

/* What a slot holds when it is empty. */
static u32 empty(u32 i) { return (i == 0 || i >= 4) ? NONE : 0; }

/* Aria's soul count (SoulInventory_GetSoulTotal 0x080326B8, as amenu.c soul_count): both groups' nibbles at byte - 1. */
static u32 soul_count(u32 kind, u32 b)
{
    static const u16 OWN0[3] = {0xC0, 0xF8, 0x112}, OWN1[3] = {0xDC, 0x105, 0x124};
    u32 i = b - 1, s = (i & 1) ? 4 : 0;
    return ((PB[OWN0[kind] + i / 2] >> s) & 0xF) + ((PB[OWN1[kind] + i / 2] >> s) & 0xF);
}

/* Is byte v of slot i one he owns (or empty)? Equipment counts include what he wears (m9-soma-menu.md 4). */
static u32 owned(u32 i, u32 v)
{
    static const u8 SOULS[3] = {0x38, 0x19, 0x24};     /* red, blue, yellow bytes below these (Aria's list sizes) */
    if (v == empty(i))
        return 1;
    if (i >= 1 && i <= 3)
        return v < SOULS[i - 1] && soul_count(i - 1, v) != 0;
    if (i == 0)
        return v < 59 && PB[0x58 + v] != 0;
    return v < 0x19 ? PB[0x93 + v] != 0 : v < 45 ? PB[0xAC + v - 0x19] != 0 : 0;
}

static u32 checked(u32 i, u32 v)
{
    if (owned(i, v))
        return v;
    D.dropped++;
    return empty(i);
}

/* Aria's own steps after an equip (sub_080499B4 and sub_0804B26C, read). */
static void apply(void)
{
#ifndef ARIA_MUT_DG_NO_STATS
    aria_equip_stats();
    aria_yellow_off();
    aria_yellow_on(PB[PB_EQ + 3], 1);
#endif
}

static u32 eligible(void)
{
    return D.loaded == DG_MAGIC && D.on && aria_visitor_hook[0] != VISITOR_MAGIC && PB[PB_CHARACTER] == 0;
}

static void swap(void)
{
    u32 i, w;
    for (i = 0; i < 6; i++) {
        w = PB[PB_EQ + i];
        PB[PB_EQ + i] = (u8)checked(i, D.other[i]);
        D.other[i] = (u8)w;
    }
    D.set ^= 1;
    apply();
}

/* Once per boot, from crossing.c aria_player_init (before Aria's own player init; mode 4 computes his stats after it,
 * 0x0800C6C8). Takes the sets from his record when it carries them. */
void aria_dg_boot(void)
{
#if AOF_HERO_UNITS                  /* without the hero units nothing here runs: Aria's own path (aria-vanilla-path) */
    u32 i;
    if (D.loaded == DG_MAGIC)
        return;
    D.loaded = DG_MAGIC;
    D.set = 0;
    D.st8 = 0;
    for (i = 0; i < 6; i++)
        D.other[i] = (u8)empty(i);
#ifndef AOF_NO_NATIVE_RECORD
    if (kernel_hero_active() != KERNEL_HERO_SOMA || PB[PB_CHARACTER] != 0)
        return;
    D.on = 1;
    {
        u32 r[KERNEL_HERO_SOMA_SIZE / 4];
        const u8 *b = (const u8 *)r, *st = b + 0x10 + 0x190;
        if (!kernel_hero_read(KERNEL_HERO_SOMA, r) || b[0] != 2 || b[1] != 1 || (b[2] | (u32)b[3] << 8) != 0x1A0
            || (b[4] | (u32)b[5] << 8) != crc16(b + 0x10, 0x1A0))
            return;
#ifndef ARIA_MUT_CHG_NO_KEEP        /* the soma-charge-keep check's breakage: the castle forgets the charged swing */
        D.st8 = st[8];              /* lane C, round 6: whatever the sets say (the record carries it without them) */
#endif
        if (st[0] != DG_REC_MAGIC)
            return;
        D.fromRec = 1;
        D.set = (u8)(st[1] & 1);
        for (i = 0; i < 6; i++)
            D.other[i] = (u8)checked(i, st[2 + i]);
#ifndef ARIA_MUT_DG_NO_TAKE
        for (i = 0; i < 6; i++) {
            u32 v = checked(i, b[0x10 + PB_EQ + i]);
            if (PB[PB_EQ + i] != v) {
                PB[PB_EQ + i] = (u8)v;
                D.fromRec = 2;
            }
        }
#endif
    }
#endif
#endif
}

/* The record's status bytes (crossing.c soma_native_store fills payload +0x190 with these 16). */
void aria_dg_status(u8 *st)
{
    u32 i;
    for (i = 0; i < 16; i++)
        st[i] = 0;
#ifndef ARIA_MUT_DG_NO_KEEP
    if (D.loaded != DG_MAGIC)
        aria_dg_boot();
    st[0] = DG_REC_MAGIC;
    st[1] = D.set;
    for (i = 0; i < 6; i++)
        st[2 + i] = D.other[i];
    st[8] = D.st8;                  /* lane C, round 6: the charged swing (src/soma/charge.c), as the record had it */
#endif
}

/* doppel.s: SELECT in play. 0 = vanilla's own path (the map), 1 = the sets were swapped. */
u32 aria_dg_select(void)
{
    if (!eligible())
        return 0;
#ifndef ARIA_MUT_DG_SELECT_MAP
    if ((aria_input_held & DPAD) == KEY_UP) {
#else
    if (1) {
#endif
        D.maps++;
        return 0;
    }
    swap();
    D.swaps++;
    aria_play_song(SND_SWAP);
    return 1;
}

/* ---- the soul page's mark ---- */
#define MARK_TILE 0x1F8             /* BG0 tiles (char base 0x06004000) */
#define MARK_VRAM ((volatile u16 *)(0x06004000 + MARK_TILE * 32))
#define BG0_MAP ((volatile u16 *)0x0600E000)
#define MARK_X 16                   /* cells: "A" at (16, 0..1), "B" at (18, 0..1): the title band's plain part */
#define ROW_ON 3                    /* white */
#define ROW_OFF 7                   /* grey */

/* One glyph of Aria's large font, as Aria draws it (colour index 1 where a bit is set), into two 8 x 8 tiles. */
static void glyph(volatile u16 *t, u32 ch)
{
    const u8 *g = aria_font_large + 14 * (ch - 0x20), *w = aria_font_widths + 4 * (ch - 0x20);
    u32 r, c, x0 = (8 - w[1]) / 2;
    for (r = 0; r < 32; r++)
        t[r] = 0;
    for (r = 0; r < 12; r++) {
        u32 bits = (u32)g[r] << w[0], y = r + 2;
        for (c = 0; c < w[1] && x0 + c < 8; c++)
            if (bits & (0x80u >> c)) {
                u32 x = x0 + c, i = (y >> 3) * 16 + (y & 7) * 2 + (x >> 2);
                t[i] |= (u16)(1u << ((x & 3) * 4));
            }
    }
}

static void mark(void)
{
    u32 k;
    if (!eligible())
        return;
    glyph(MARK_VRAM, 'A');
    glyph(MARK_VRAM + 32, 'B');
    for (k = 0; k < 2; k++) {
        u32 row = (D.set == k) ? ROW_ON : ROW_OFF, x = MARK_X + 2 * k, t = MARK_TILE + 2 * k;
        BG0_MAP[x] = (u16)(row << 12 | t);
        BG0_MAP[32 + x] = (u16)(row << 12 | (t + 1));
    }
}

/* The menu's init table, entry 0 (patch doppel-soulset-init). */
s32 aria_dg_soulset_init(void *page)
{
    s32 r = aria_soulset_init(page);
    mark();
    return r;
}

/* The menu's update table, entry 0 (patch doppel-soulset-update). On the slot column (state 1) LEFT or RIGHT, with
 * nothing that column takes (A, B, UP or DOWN), swaps the sets, then the page is redrawn as its UP and DOWN redraw it
 * (sub_08048EA4, read: the names, the slot's list, the description, the MP box) with the stats panel as its equip
 * redraws it (sub_080499B4), and Aria's own update runs, for which the press is nothing. */
s32 aria_dg_soulset_update(void *page)
{
    volatile u8 *p = (volatile u8 *)page;
#ifndef ARIA_MUT_DG_NO_PAGE
    if (eligible() && p[0xB] == 1 && (aria_input_new & (KEY_LEFT | KEY_RIGHT))
        && !(aria_input_new & (KEY_A | KEY_B)) && !(aria_input_repeat & (KEY_UP | KEY_DOWN))) {
        swap();
        D.pages++;
        aria_soulset_names(page);
        aria_soulset_list(page, (s8)p[0x15]);
        aria_soulset_desc(page);
        aria_soulset_mpbox(page);
        aria_menu_atkdef(0x16, 2);          /* the stats panel, as the page's own equip redraws it (sub_080499B4) */
        aria_menu_stats(0x16, 4);
        aria_menu_status(0x15, 8);
        aria_soulset_after_clear();
        mark();
        aria_play_song(SND_SWAP);
    }
#endif
    return aria_soulset_update(page);
}

/* ---- round 5 (lane M2; the lead, 2026-11-20; m10-doppelganger.md 10) ---- */

/* The menu's init table, entry 1 (patch doppel-equip-init): EQUIP shows the mark too. */
s32 aria_dg_equip_init(void *page)
{
    s32 r = aria_equip_init(page);
#ifndef ARIA_MUT_DG_NO_EQUIP
    mark();
#endif
    return r;
}

/* The menu's update table, entry 1 (patch doppel-equip-update): "doppelganger should be switchable from the equip menu
 * as well as the soul menu". On the slot column (page +0xA 2; 0xA is the list) LEFT or RIGHT, with nothing that column
 * takes (A, B, UP or DOWN: sub_0804AAF0 reads only those there, read), swaps the sets; the page is then redrawn as
 * its own equip redraws it on leaving the list (sub_0804AFD4, read: the slots' names, the description, the slots'
 * icons, ATT DEF and STR CON INT LCK), with the slot's list as its UP and DOWN rebuild it (the list's cursor and top
 * cleared, sub_0804A2A4 and sub_080462F0); then Aria's update runs, for which the press is nothing. */
s32 aria_dg_equip_update(void *page)
{
    volatile u8 *p = (volatile u8 *)page;
#ifndef ARIA_MUT_DG_NO_EQUIP
    if (eligible() && p[0xA] == 2 && (aria_input_new & (KEY_LEFT | KEY_RIGHT))
        && !(aria_input_new & (KEY_A | KEY_B)) && !(aria_input_repeat & (KEY_UP | KEY_DOWN))) {
        swap();
        D.equips++;
        p[0x16] = 0;
        p[0x15] = 0;
        p[0x17] = NONE;
        p[0x39] = 0;
        aria_equip_names();
        aria_equip_desc(PB, page);
        aria_equip_icons(PB, page);
        aria_menu_atkdef(0x16, 2);
        aria_menu_stats(0x16, 5);
        aria_equip_list(PB, page, (s8)p[0xB]);
        aria_menu_list_draw(page, 0);
        mark();
        aria_play_song(SND_SWAP);
    }
#endif
    return aria_equip_update(page);
}

/* The mark beside the HUD: "We need an on-screen indicator of which Doppelganger loadout is selected (A or B)".
 * Neither Aria's data nor Fusion's has one (Aria has no sets), so it is small and Aria's own kind of lettering: the
 * letter of the set he wears in Aria's small menu font (its "A" and "B" are 5 x 7), in the HUD palette row (13) with
 * the row's lightest colour as the letter and its darkest round it, in one BG0 cell under the left end of the HUD's
 * bars: cell (4, 3), shown at x 32-39, y 18-25 (BG0 is scrolled 6 px up). The HUD frame is cells 0-12 (more as the
 * bars grow, to the right) of rows 0-3; row 3 holds only the HP box's tassel (columns 0-3) and the frame's right end,
 * so this cell stays clear whatever the bars' length (tools/spikes/soma-menu/castle_bg0.py, ten rooms).
 *
 * Its tile is BG0 tile 0x38 of char base 0 (VRAM 0x06000700). Measured (castle_bg0.py, the same ten rooms): in play
 * BG0CNT is 0x1C00 and the room's layers use char base 2, BG0 names only the HUD's tiles 0x208-0x24C and char base 0
 * holds no other pixel; Aria's map (BG0CNT 0x1C40) names tiles 1-0x37 and 0x3E-0x27F of it, not 0x38-0x3D; the pause
 * menu's BG1 (char base 0) loads its art over 0x00-0xFE and leaves it there on closing. So the mark is drawn only while
 * BG0CNT is 0x1C00, BG0 is on, no other layer shown uses char base 0 (03-23's mode-1 BG2 does) and the HUD is not
 * hidden (gEwramData+0x42C bit 5, which sub_08042E98 itself tests), and the tile is written again whenever it differs
 * (after the menu). Otherwise, and for anyone but Soma, the cell is emptied if it is the mark's. Called from
 * aria_dg_hud_hook (doppel.s) at every draw of the HP display. No RAM of its own. */
#define HUD_TILE 0x038
#define HUD_TILE_VRAM ((volatile u32 *)(0x06000000 + HUD_TILE * 32))
#define HUD_ROW 13
#define HUD_CELL (BG0_MAP[3 * 32 + 4])
#define HUD_ENTRY ((u16)(HUD_ROW << 12 | HUD_TILE))
#define REG_DISPCNT (*(volatile u16 *)0x04000000)
#define REG_BGCNT ((volatile u16 *)0x04000008)
#define HUD_FLAGS (*(volatile u32 *)0x0200042C)     /* gEwramData+0x42C: bit 5, the HP display not drawn */

static u32 hud_place_ok(void)
{
    u32 d = REG_DISPCNT, i;
    if (REG_BGCNT[0] != 0x1C00 || !(d & 0x0100) || (HUD_FLAGS & 0x20))
        return 0;
#ifndef ARIA_MUT_DG_MARK_SHOWN_ONLY
    /* Lane PA, batch 14 (the lead, 2026-11-26: "In the Stormy Towers section of Quarters, there's a few broken
     * graphics in the background sky"; m15-playtest-castle.md 12). 04-00's sky is a mode-1 affine BG2 on char base 0,
     * 8 bits a pixel, so VRAM 0x06000700 is one of its tiles. While the room comes in, BG2 is set up before it is
     * shown, and the test below (shown layers only) let the mark be written over the sky's tile: measured as Soma, the
     * tile held the mark's glyph and the sky a broken cell; as Samus (no mark) the sky's own. So a layer set up on
     * char base 0 (its BGxCNT set) counts whether or not it is shown yet, and nothing is written outside play
     * (gEwramData+0x64 1).
     * ARIA_MUT_DG_MARK_SHOWN_ONLY is the check's breakage (the test of before). */
    if (*(volatile u8 *)0x02000064 != 1)
        return 0;
    for (i = 1; i < 4; i++)
        if (((d & (0x100u << i)) || REG_BGCNT[i]) && ((REG_BGCNT[i] >> 2) & 3) == 0)
            return 0;                                  /* (a layer never set up holds 0: not counted) */
#else
    for (i = 1; i < 4; i++)
        if ((d & (0x100u << i)) && ((REG_BGCNT[i] >> 2) & 3) == 0)
            return 0;
#endif
    return 1;
}

/* The glyph of ch in Aria's small font, rows 0-6 at the tile's rows 1-7, columns as the font has them (its column 0
 * is the glyph's left spacing), in the row's lightest colour with a one-pixel edge of its darkest. */
static void hud_glyph(u32 ch, u32 out[8])
{
    const u8 *g = aria_font_small + 10 * (ch - 0x20), *w = aria_font_small_widths + 4 * (ch - 0x20);
    volatile u16 *pal = (volatile u16 *)(0x05000000 + HUD_ROW * 32);
    u32 rows[8], r, k, x, fill = 1, edge = 1, hi = 0, lo = ~0u, mask = (0xFF00u >> w[1]) & 0xFF;
    for (k = 1; k < 16; k++) {
        u32 c = pal[k], l = (c & 31) + (c >> 5 & 31) + (c >> 10 & 31);
        if (l > hi) {
            hi = l;
            fill = k;
        }
        if (l < lo) {
            lo = l;
            edge = k;
        }
    }
    rows[0] = 0;
    for (r = 0; r < 7; r++)
        rows[r + 1] = ((u32)g[r] << w[0]) & mask;
    for (r = 0; r < 8; r++) {
        u32 ink = rows[r], near = 0, word = 0;
        for (k = r ? r - 1 : 0; k <= (r < 7 ? r + 1 : 7); k++)
            near |= rows[k] | rows[k] << 1 | rows[k] >> 1;
        near &= 0xFFu & ~ink;
        for (x = 0; x < 8; x++) {
            u32 bit = 0x80u >> x;
            if (ink & bit)
                word |= fill << (4 * x);
            else if (near & bit)
                word |= edge << (4 * x);
        }
        out[r] = word;
    }
}

void aria_dg_hud(void)
{
#ifndef ARIA_MUT_SOX_NO_LOCK
    /* Lane SX, round R2 (m14-sox.md 5.2, the lead's question 2 as recommended): his souls taken by the core X at the
     * mimic fight's end (bit 1 of his record's status byte +8, read at this boot into D.st8): in the castle, Aria's own
     * Chaos rule (its statues' spell drains his MP): his MP held at 0, so that no red or blue soul can be used. */
    if (D.on && (D.st8 & 2))
        *(volatile unsigned short *)(PB + 0x20) = 0;    /* the block's current MP (0x0201327C) */
#endif
#ifndef ARIA_MUT_DG_NO_HUD
    if (eligible() && hud_place_ok()) {
        u32 g[8], i;
        hud_glyph(D.set ? 'B' : 'A', g);
        for (i = 0; i < 8; i++)
            if (HUD_TILE_VRAM[i] != g[i])
                HUD_TILE_VRAM[i] = g[i];
        if (HUD_CELL != HUD_ENTRY)
            HUD_CELL = HUD_ENTRY;
        return;
    }
#endif
    if (HUD_CELL == HUD_ENTRY)
        HUD_CELL = 0;
}
