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
 * station is undone in the castle). */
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

extern volatile u8 aria_player_block[];
extern volatile u16 aria_input_held, aria_input_new, aria_input_repeat;
extern volatile u32 aria_visitor_hook[];
extern const u8 aria_font_large[], aria_font_widths[];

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
    u8 pad[2];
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
            || (b[4] | (u32)b[5] << 8) != crc16(b + 0x10, 0x1A0) || st[0] != DG_REC_MAGIC)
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
