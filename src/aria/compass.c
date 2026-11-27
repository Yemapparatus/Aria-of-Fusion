/* The compass in the castle (the playtest batch after R2, lane CP; docs/design/m15-compass.md).
 *
 * The lead (2026-11-22): Fuse's Soul Compass in both worlds, counting what Fuse's counts (soul canisters and books)
 * plus eighteen Samus items and Soma's charged attack. Beside the HUD, for whichever hero is in play, a number: the
 * counted locations of the seed (tools/rando/patch/compass.py, the seed table "compass") in the current castle area
 * (Aria's own currentArea, the room's sector) that are not taken yet. "Taken" is Aria's collected flag of the room
 * pickup (EWRAM 0x02000360, cvaos unk_360, by the entity's +8), which every take sets: Aria's own (sub_080441F8), and
 * Samus's or Soma's take of a Fusion item at a castle-table spot (src/samus/pickups.c). Nothing of Fuse's code is used.
 *
 * Drawn as the Doppelganger's mark is (doppel.c aria_dg_hud, which this follows): in Aria's small menu font, the HUD's
 * palette row 13 (its lightest colour as the digits, its darkest round them), into BG0 tiles 0x39-0x3A of char base 0
 * (VRAM 0x06000720-0x0600075F; Aria's map and play leave 0x38-0x3D unnamed, tools/spikes/soma-menu/castle_bg0.py) at
 * BG0 cells (6, 3) and (7, 3), under the HUD's bars (x 48-63, y 18-25 with BG0 scrolled 6 px up), right of the mark's
 * cell (4, 3) with one cell between. In a room whose affine sky lies over those tiles, BG0 tiles 0x3E1-0x3E2 instead
 * (batch 16, aria_hud_tiles below). Only while the HUD stands as in play (BG0CNT 0x1C00, BG0 on, no text layer on
 * char base 0, the HP display not hidden); otherwise the two cells are emptied if they are the compass's.
 *
 * Called from aria_dg_hud_hook (doppel.s) at every draw of the HP display, for both heroes (Samus's draw calls
 * Aria's own, src/samus/life.c sm_hud_draw). The digits are drawn again only when the number, the row's colours or
 * the tiles' words differ from the last drawing (the pause menu loads its art over char base 0 and leaves it there):
 * EWRAM 0x0203F2B8-0x0203F2BF (struct below; proposed to the coordinating session, see m15-compass.md 6).
 *
 * Test defines (checks' breakage, never shipping): ARIA_MUT_CP_NO_FLAGS (the flags are not read: nothing is ever
 * taken), ARIA_MUT_CP_NO_SPLIT (the Underground Cemetery counted with the Reservoir again), ARIA_MUT_CP_SKY_NONE
 * (batch 16's breakage: a room with an affine layer on char base 0 shows neither the compass nor the mark, as
 * before), ARIA_MUT_CP_SKY_LOW (batch 16's other breakage: there too the first place, over the sky's tiles). */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned u32;
typedef int s32;

extern volatile u8 aria_cur_sector, aria_cur_room;
extern const u8 aria_font_small[], aria_font_small_widths[];

#define T            ((const volatile u8 *)AOF_SEED_COMPASS)
#define FLAGS        ((volatile u32 *)0x02000360u)     /* the collected flags, a bit by the entity's +8 */
#define BG0_MAP      ((volatile u16 *)0x0600E000)
#define TILES_LOW    0x038                            /* the mark's tile; the compass's are the next two */
#define TILES_HIGH   0x3E0                            /* the same three where an affine sky covers the first */
#define ROW          13
#define CELL_X       6
#define CELL_Y       3
#define CELL(i)      (BG0_MAP[CELL_Y * 32 + CELL_X + (i)])
#define ENTRY(at, i) ((u16)(ROW << 12 | ((at) + 1 + (i))))       /* at: the mark's tile of the place */
#define TILE_VRAM(at) ((volatile u32 *)(0x06000000 + ((at) + 1) * 32))
#define REG_DISPCNT  (*(volatile u16 *)0x04000000)
#define REG_BGCNT    ((volatile u16 *)0x04000008)
#define HUD_FLAGS    (*(volatile u32 *)0x0200042C)     /* gEwramData+0x42C: bit 5, the HP display not drawn */

/* EWRAM 0x0203F2B8: +0 the number drawn plus 1 (0: none yet), +1 the colours it was drawn in (fill | edge << 4),
 * +2 where (batch 16: 0 tiles 0x39-0x3A, 1 tiles 0x3E1-0x3E2), +4 the xor of the two tiles' 16 words as drawn. */
#define CP           ((volatile u8 *)0x0203F2B8u)
#define CP_SUM       (*(volatile u32 *)0x0203F2BCu)

/* The current castle area: the room's sector, or the table's split area (the Underground Cemetery, 12: the lead,
 * 2026-11-22, "Split the Cemetery") when the room is one of the split's rooms of that sector (the writer's list, from
 * Aria's own banner room 7-13 and the door lists: tools/rando/patch/compass.py). */
static u32 area_now(void)
{
    u32 s = aria_cur_sector, r = aria_cur_room;
#ifndef ARIA_MUT_CP_NO_SPLIT
    if (T[AOF_SEED_COMPASS_SPLIT_AREA] != 0xFF && s == T[AOF_SEED_COMPASS_SPLIT_SECTOR] && r < 64
        && (T[AOF_SEED_COMPASS_SPLIT_ROOMS + (r >> 3)] >> (r & 7)) & 1)
        return T[AOF_SEED_COMPASS_SPLIT_AREA];
#endif
    return s;
}

/* The counted locations of the current castle area not yet taken; -1 when the table is off or names no such area. */
s32 aria_compass_left(void)
{
    u32 s, first, n, i, left = 0;
    if (T[0] != AOF_SEED_COMPASS_TABLE_VERSION || !(T[1] & AOF_SEED_COMPASS_ON))
        return -1;
    s = area_now();
    if (s >= T[2])
        return -1;
    first = T[AOF_SEED_COMPASS_CASTLE_INDEX + 2 * s];
    n = T[AOF_SEED_COMPASS_CASTLE_INDEX + 2 * s + 1];
    for (i = 0; i < n; i++) {
        u32 f = T[AOF_SEED_COMPASS_CASTLE_LIST + first + i];
#ifndef ARIA_MUT_CP_NO_FLAGS
        if ((FLAGS[f >> 5] >> (f & 31)) & 1)
            continue;
#endif
        left++;
    }
    return (s32)left;
}

/* Batch 16, lane C (the lead, 2026-11-27: "I lost my soul compass in Stormy Towers"; m15-compass.md 9): where the
 * mark (doppel.c) and the compass are drawn: 0 nowhere, else the mark's BG0 tile, the compass's being the next two.
 *
 * Measured (tools/spikes/c16-compass: sweep.py over every castle room, tiles.py, free.py): in 23 rooms (04-00 and
 * 04-10, the Stormy Towers; 05-14; 06-04, -05, -10, -12, -13, -14, -21, -22, -25; 07-37; 11-00, -07, -20, -32 to -35,
 * -38 to -40) BG2 is a mode-1 affine layer of 8-bit tiles on char base 0 whose 256 tiles fill VRAM
 * 0x06000000-0x06003FFF, so tiles 0x38-0x3A are the sky's there, and PA's test (batch 14: such a layer, shown or set
 * up, means no drawing) left the HUD without the compass and the mark in all of them, for either hero. An affine
 * layer's tiles (64 bytes each, 256 at most) never reach past 0x06003FFF; BG0's own half above (its tiles 0x200-0x3FF
 * of char base 0: the HUD's 0x208-0x24C, Aria's text boxes and portraits up to 0x3DF) left 0x3E0-0x3FF empty and
 * unnamed in 1,229 samples (every room, the opening scene's text, a statue's question). So with an affine layer on
 * char base 0 the three tiles are BG0 tiles 0x3E0-0x3E2 (VRAM 0x06007C00-0x06007C5F); elsewhere 0x38-0x3A as before.
 * A text layer on char base 0 can name any BG0 tile: nothing then, as before. Nothing outside play (gEwramData+0x64
 * 1) and, PA's rule, a layer set up on char base 0 counts before it is shown. */
u32 aria_hud_tiles(void)
{
    u32 d = REG_DISPCNT, i, at = TILES_LOW;
    if (REG_BGCNT[0] != 0x1C00 || !(d & 0x0100) || (HUD_FLAGS & 0x20))
        return 0;
#ifndef ARIA_MUT_DG_MARK_SHOWN_ONLY
    if (*(volatile u8 *)0x02000064 != 1)
        return 0;
    for (i = 1; i < 4; i++)
        if (((d & (0x100u << i)) || REG_BGCNT[i]) && ((REG_BGCNT[i] >> 2) & 3) == 0) {
#ifndef ARIA_MUT_CP_SKY_NONE
            if (((d & 7) == 1 && i == 2) || ((d & 7) == 2 && i >= 2)) {
#ifndef ARIA_MUT_CP_SKY_LOW
                at = TILES_HIGH;                       /* an affine layer: its tiles end at 0x06003FFF */
#endif
                continue;
            }
#endif
            return 0;
        }
#else
    /* Lane PA's breakage (ARIA_MUT_DG_MARK_SHOWN_ONLY, soma-stormy-sky): the test of before batch 14, shown layers
     * only, the first place always. */
    for (i = 1; i < 4; i++)
        if ((d & (0x100u << i)) && ((REG_BGCNT[i] >> 2) & 3) == 0)
            return 0;
#endif
    return at;
}

/* The row's lightest and darkest colours (indices 1-15), as the mark takes them: fill | edge << 4. */
static u32 colours(void)
{
    volatile u16 *pal = (volatile u16 *)(0x05000000 + ROW * 32);
    u32 k, hi = 0, lo = ~0u, fill = 1, edge = 1;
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
    return fill | edge << 4;
}

/* v (0-99) in the small font across 16 pixels (two tiles), from the left, each glyph with its own spacing columns as
 * the font has them; the digits in the fill colour with a one-pixel edge round them. out[0..7] the first tile's rows,
 * out[8..15] the second's. */
static void render(u32 v, u32 col, u32 out[16])
{
    u32 rows[8], d[2], n = 0, x = 0, r, k, i, fill = col & 15, edge = col >> 4;
    if (v > 99)
        v = 99;
    if (v >= 10)
        d[n++] = v / 10;
    d[n++] = v % 10;
    for (r = 0; r < 8; r++)
        rows[r] = 0;
    for (i = 0; i < n; i++) {
        u32 c = '0' + d[i] - 0x20;
        const u8 *g = aria_font_small + 10 * c, *w = aria_font_small_widths + 4 * c;
        u32 mask = (0xFF00u >> w[1]) & 0xFF;
        for (r = 0; r < 7; r++)
            rows[r + 1] |= ((((u32)g[r] << w[0]) & mask) << 8) >> x;
        x += w[1];
    }
    for (r = 0; r < 16; r++)
        out[r] = 0;
    for (r = 0; r < 8; r++) {
        u32 ink = rows[r], near = 0;
        for (k = r ? r - 1 : 0; k <= (r < 7 ? r + 1 : 7); k++)
            near |= rows[k] | rows[k] << 1 | rows[k] >> 1;
        near &= 0xFFFFu & ~ink;
        for (x = 0; x < 16; x++) {
            u32 bit = 0x8000u >> x, p = (ink & bit) ? fill : (near & bit) ? edge : 0;
            out[(x >> 3) * 8 + r] |= p << (4 * (x & 7));
        }
    }
}

static u32 tiles_xor(volatile u32 *tv)
{
    u32 i, s = 0;
    for (i = 0; i < 16; i++)
        s ^= tv[i];
    return s;
}

void aria_compass_hud(void)
{
    s32 v = aria_compass_left();
    u32 at = v >= 0 ? aria_hud_tiles() : 0, i;
    if (at) {
        volatile u32 *tv = TILE_VRAM(at);
        u32 col = colours(), where = at == TILES_HIGH;
        if (CP[0] != (u8)(v + 1) || CP[1] != (u8)col || CP[2] != where || CP_SUM != tiles_xor(tv)) {
            u32 g[16];
            render((u32)v, col, g);
            for (i = 0; i < 16; i++)
                tv[i] = g[i];
            CP[0] = (u8)(v + 1);
            CP[1] = (u8)col;
            CP[2] = (u8)where;
            CP_SUM = tiles_xor(tv);
        }
        for (i = 0; i < 2; i++)
            if (CELL(i) != ENTRY(at, i))
                CELL(i) = ENTRY(at, i);
        return;
    }
    for (i = 0; i < 2; i++)
        if (CELL(i) == ENTRY(TILES_LOW, i) || CELL(i) == ENTRY(TILES_HIGH, i))
            CELL(i) = 0;
}
