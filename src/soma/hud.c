/* Soma unit (copied from the test unit soma-all). Soma's HUD on the station (docs/design/port-soma-hud-proto.md, from port-soma-hud-menu.md section 1).
 *
 * Replaces Fusion's HudDraw (vanilla 0x08072768). Mailbox in IWRAM 0x03006130 in the shipping unit (the test unit used 0x03007FE0, the front-probe bytes; the two units
 * cannot be combined):
 *   [0]    u8  flag: non-zero = Soma's HUD, 0 = Fusion's HUD unchanged
 *   [1]    u8  state, written by this code: 1 while the last frame drew Soma's HUD
 *   [2..3] u16 HP (shown as up to 4 digits in the energy box, clamped at 9999)
 *   [4..5] u16 MP (shown as up to 3 digits in the missile counter, clamped at 999)
 *   [6]    u8  soma-fix: colour indices of the labels, outline | fill << 4 (sampled from Fusion's ENERGY label once;
 *              0 = not yet). Whether Fusion's own label tiles are saved is SomaState +0x3D, not this byte.
 * Soma's HUD is drawn only while BOX[0] and the switch (0x03006000) are both set.
 *
 * Flag clear: Fusion's HudDraw is re-done exactly (mf src/hud.c). On the frame the flag goes from set to clear,
 * Fusion's digit caches are invalidated first, so its own compare-and-copy redraws the energy box and counter.
 * Flag set: HudUpdateGfx (minimap, highlight) runs as before, then Soma's labels and digits are written into the
 * HUD's own OBJ tiles (round 5: the labels from precomputed masks, the HP block only when it may differ from the
 * screen; m8-soma-bosses.md 11), then the HUD OAM is written with the missile counter always on and the
 * power-bomb counter off. Fusion's gEquipment (Samus's record) is never read or written here. */

#ifndef SA_MUTATE
#define SA_MUTATE 0     /* 4: no labels (the old HUD), for the hud check's own failure test */
#endif

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef int s32;

#define BOX ((volatile u8 *)0x03006130)   /* shipping: the HUD mailbox moved into the unit's IWRAM (m3-soma-in-fusion.md 2) */
#define VRAM_OBJ ((volatile u32 *)0x06010000)

extern void sa_HudDrawOam(void);
extern void sa_HudDrawEnergy(void);
extern void sa_HudDrawMissiles(u8 skip);
extern void sa_HudDrawPowerBombs(u8 skip);
extern void sa_HudUpdateGfx(void);
extern const u8 sa_sEnergyDigitsGfx[];
extern const u8 sa_sAmmoDigitsGfx[];
extern volatile u8 sa_gEnergyDigits[4], sa_gMaxEnergyDigits[4], sa_gMissileDigits[4], sa_gPowerBombDigits[4];
extern u32 soma_dg_set(void);           /* doppel.c: the set he wears, 0 A, 1 B */
extern volatile u16 sa_gOamData[];
extern volatile u8 sa_gNextOamSlot, sa_gFrameCounter8Bit;

/* Copy one 32-byte 4bpp tile (or zero it when src is 0) to OBJ tile number t. */
static void put_tile(u32 t, const u8 *src)
{
    volatile u32 *d = VRAM_OBJ + t * 8;
    for (u32 i = 0; i < 8; i++)
        d[i] = src ? ((const u32 *)src)[i] : 0;
}

static void oam(u32 slot, u32 a0, u32 a1, u32 a2)
{
    volatile u16 *o = sa_gOamData + slot * 4;
    o[0] = a0;
    o[1] = a1;
    o[2] = a2;
}

/* Round 5, lane B (m8-soma-bosses.md 11): his HP block was drawn every frame (4.7 scanlines: three divisions and
 * twelve tiles). It is drawn again only when it may differ from what is on screen: his HP changed, Fusion's own HUD
 * drew a frame since (Samus the hero: HP_OK cleared in sa_hud_draw), or the ones digit's tile (0x74, always drawn) no
 * longer holds that digit (anything else that wrote the HUD's tiles, a reload of the HUD's graphics). Kept at IWRAM
 * 0x03006D7A (lane B's round-5 range): +0 u16 the HP last drawn, +2 u8 1 = drawn and not overwritten since. */
#define HP_LAST (*(volatile u16 *)0x03006D7A)
#define HP_OK (*(volatile u8 *)0x03006D7C)

/* HP: energy box bottom row is tiles 0x70-0x77 (2D mapping); Fusion's two digits are 0x71-0x72, tank squares
 * 0x53-0x57 and 0x73-0x77. Soma: tank squares cleared, 4 digits in 0x71-0x74, leading zeros blank. */
static void draw_hp(u32 hp)
{
    u32 dig[4], i, lead = 1;
    if (hp > 9999)
        hp = 9999;
#ifndef SOMA_MUT_HUD_SLOW           /* the soma-lag check's breakage: drawn every frame, as before */
    if (HP_OK && HP_LAST == hp) {
        const u32 *g = (const u32 *)(sa_sEnergyDigitsGfx + hp % 10 * 32);
        volatile u32 *d = VRAM_OBJ + 0x74 * 8;
        for (i = 0; i < 8 && d[i] == g[i]; i++)
            ;
#ifdef SOMA_MUT_HUD_STALE           /* the soma-lag check's second breakage: what is on screen is not looked at */
        i = 8;
#endif
        if (i == 8)
            return;                 /* on screen as drawn */
    }
    HP_LAST = (u16)hp;
    HP_OK = 1;
#endif
    dig[0] = hp / 1000;
    dig[1] = hp / 100 % 10;
    dig[2] = hp / 10 % 10;
    dig[3] = hp % 10;
    for (i = 0x53; i <= 0x57; i++)
        put_tile(i, 0);
    for (i = 0x75; i <= 0x77; i++)
        put_tile(i, 0);
    for (i = 0; i < 4; i++) {
        if (dig[i] || i == 3)
            lead = 0;
        put_tile(0x71 + i, lead ? 0 : sa_sEnergyDigitsGfx + dig[i] * 32);
    }
}

/* MP: the missile counter's bottom cells 0x78 (hundreds | tens) and 0x79 (ones | end piece), built exactly as
 * HudDrawMissiles builds them (4-pixel digits from sAmmoDigitsGfx, 10 = blank, not highlighted). */
static void draw_mp(u32 mp)
{
    u8 buf[64];
    u32 h, t, o, e, i, row;
    if (mp > 999)
        mp = 999;
    h = mp / 100;
    t = mp / 10 % 10;
    o = mp % 10;
    if (h == 0) {
        h = 10;
        if (t == 0)
            t = 10;
    }
    h *= 32;
    t *= 32;
    o *= 32;
    e = 0x160;
    for (row = 0, i = 0; i < 8; i++) {
        buf[row++] = sa_sAmmoDigitsGfx[h++];
        buf[row++] = sa_sAmmoDigitsGfx[h];
        h += 3;
        buf[row++] = sa_sAmmoDigitsGfx[t++];
        buf[row++] = sa_sAmmoDigitsGfx[t];
        t += 3;
    }
    for (row = 32, i = 0; i < 8; i++) {
        buf[row++] = sa_sAmmoDigitsGfx[o++];
        buf[row++] = sa_sAmmoDigitsGfx[o];
        o += 3;
        buf[row++] = sa_sAmmoDigitsGfx[e++];
        buf[row++] = sa_sAmmoDigitsGfx[e];
        e += 3;
    }
    put_tile(0x78, buf);
    put_tile(0x79, buf + 32);
}

/* Round 5 (the lead, 2026-11-20: "We need an on-screen indicator of which Doppelganger loadout is selected (A or B)";
 * m10-doppelganger.md 10). Neither Aria's data nor Fusion's has such a mark, so it is small and of his HUD's own
 * kind: the letter of the set he wears, in the lettering of his "HP" and "MP" (5 x 7 glyphs drawn for this project,
 * Fusion's label colours with their outline), one 8 x 8 OBJ right of the MP counter, where Samus's power-bomb counter
 * stands (x 0x54, which his HUD keeps off), centred on the counters' height. Its tile is 0x7A, the power-bomb
 * counter's first digit tile: HudDrawPowerBombs writes 0x7A-0x7B again whenever its digit cache differs, so on the
 * way back to Samus the cache is emptied and Fusion redraws her counter itself (sa_hud_draw). */
#define MARK_TILE 0x7A
#define MARK_X 0x55
#define MARK_Y 6
/* The glyph is drawn only when it is not already there: put_glyph costs as much as one of his four label letters,
 * so an ordinary frame reads the tile's eight words instead of drawing a fifth (m10-doppelganger.md 10.1).
 * IWRAM 0x03006E40-0x03006E47 (lane M2's round-5 range, r5-ram.md; Fusion's start-up clears it): +0 the set drawn
 * plus 1 (0 nothing yet), +1 the label colours it was drawn in (mailbox +6), +4 the xor of the tile's eight words as
 * drawn. A tile written over by anything else (a room's reload of the HUD's graphics) no longer has that xor. */
#define MK ((volatile u8 *)0x03006E40)
#define MK_SUM (*(volatile u32 *)0x03006E44)

static u32 tile_xor(u32 t)
{
    volatile u32 *d = VRAM_OBJ + t * 8;
    return d[0] ^ d[1] ^ d[2] ^ d[3] ^ d[4] ^ d[5] ^ d[6] ^ d[7];
}

/* The HUD's OAM as HudDrawOam writes it (mf src/hud.c), missile counter on, power-bomb counter off; then his set's
 * mark (round 5). */
static void draw_oam(void)
{
    oam(0, 2 | 1 << 14, 0 | 2 << 14, 0x50 | 3 << 12);           /* energy box left, 32x16 */
    oam(1, 2 | 1 << 14, 32 | 2 << 14, 0x54 | 3 << 12);          /* energy box right, 32x16 */
    oam(2, 2, 0x44 | 1 << 14, 0x58 | 3 << 12);                  /* MP in the missile counter, 16x16 */
    oam(3, 0xA, 0xDE, ((sa_gFrameCounter8Bit & 8) ? 0xC5 : 0xC6) | 6 << 12);  /* minimap blink */
    oam(4, 0xFA, 0xD6 | 2 << 14, 0xDC | 6 << 12);               /* minimap, 32x32 */
#ifndef SOMA_MUT_DG_NO_HUD          /* the soma-menu-r5 check's breakage: no mark, as before */
    oam(5, MARK_Y, MARK_X, MARK_TILE | 3 << 12);                /* the Doppelganger's set, 8x8 */
    sa_gNextOamSlot = 6;
#else
    sa_gNextOamSlot = 5;
#endif
}

/* soma-fix: his labels. Glyphs drawn for this project (5 x 7 px, one bit per pixel, top row first; not taken from
 * either game). */
#ifdef SOMA_MUT_HUD_SLOW            /* (round 5: drawn only by the mutation; the shipping labels are LBL_OUT/LBL_FILL) */
static const u8 GLYPH_H[7] = { 0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11 };
static const u8 GLYPH_P[7] = { 0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10 };
static const u8 GLYPH_M[7] = { 0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11 };
#endif
#ifndef SOMA_MUT_DG_NO_HUD          /* (round 5, lane M2: the Doppelganger's mark, drawn when it changes) */
static const u8 GLYPH_A[7] = { 0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11 };
static const u8 GLYPH_B[7] = { 0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E };
#endif

/* The two colour indices Fusion's own label uses, read from tile t once, before he writes his label there: the most
 * common non-zero pixel (the outline) and the next (the fill). Kept in mailbox byte 6 as outline | fill << 4. */
static u32 label_colours(u32 t)
{
    volatile u32 *d = VRAM_OBJ + t * 8;
    u32 count[16], i, k, a = 0, b = 0;
    for (i = 0; i < 16; i++)
        count[i] = 0;
    for (i = 0; i < 8; i++)
        for (k = 0; k < 32; k += 4)
            count[(d[i] >> k) & 15]++;
    for (i = 1; i < 16; i++)
        if (!a || count[i] > count[a])
            a = i;
    for (i = 1; i < 16; i++)
        if (i != a && (!b || count[i] > count[b]))
            b = i;
    if (!count[b])
        b = a;
    return a | b << 4;
}

#if defined(SOMA_MUT_HUD_SLOW) || !defined(SOMA_MUT_DG_NO_HUD)   /* (lane M2's mark uses it too, when it changes) */
/* One glyph into OBJ tile t at pixel column x0, rows 1-7, fill colour f with a one-pixel outline o around it (as
 * Fusion's HUD lettering looks); other pixels cleared. */
static void put_glyph(u32 t, const u8 *g, u32 x0, u32 o, u32 f)
{
    u32 px[8][8], y, x, dy, dx;
    for (y = 0; y < 8; y++)
        for (x = 0; x < 8; x++)
            px[y][x] = 0;
    for (y = 1; y < 8; y++)
        for (x = 0; x < 5; x++)
            if (g[y - 1] & (0x10 >> x))
                for (dy = 0; dy < 3; dy++)
                    for (dx = 0; dx < 3; dx++) {
                        u32 yy = y + dy - 1, xx = x0 + x + dx - 1;
                        if (yy < 8 && xx < 8 && !px[yy][xx])
                            px[yy][xx] = o;
                    }
    for (y = 1; y < 8; y++)
        for (x = 0; x < 5; x++)
            if (g[y - 1] & (0x10 >> x) && x0 + x < 8)
                px[y][x0 + x] = f;
    for (y = 0; y < 8; y++) {
        u32 row = 0;
        for (x = 0; x < 8; x++)
            row |= px[y][x] << (4 * x);
        VRAM_OBJ[t * 8 + y] = row;
    }
}
#endif

/* "HP" over the energy box (Fusion's ENERGY label is in tiles 0x50-0x52) and "MP" over the missile counter's icon
 * (tiles 0x58-0x59, where HudUpdateGfx draws the missile icon and its highlight when the arm is set to missiles).
 * Written after HudUpdateGfx every frame, so the highlight never shows. */
/* Fusion's five label tiles, kept while his labels are shown and put back when Samus is the hero again (IWRAM
 * 0x03006080-0x0300611F, the unit's ASSUMED-free range). */
#define SAVED ((volatile u32 *)0x03006080)
static const u8 LABEL_TILES[5] = { 0x50, 0x51, 0x52, 0x58, 0x59 };
/* soma-fix-verify: the switch (soma.c SomaState +0) and the "Fusion's labels are in SAVED" marker (SomaState +0x3D)
 * live in the same IWRAM range as SAVED, so any clear of the unit's IWRAM (Fusion's own boot after a soft reset)
 * clears all three together. The mailbox at 0x03007FE0 is outside Fusion's IWRAM clear and survives a Fusion-level
 * soft reset: before this fix a stale BOX[1] and BOX[6] then "restored" the zeroed SAVED over Fusion's ENERGY label
 * and missile icon, blanking them (tools/spikes/soma-all/fix.py stalebox). */
#define SOMA_ON (*(volatile u8 *)0x03006000)
#define LBL_SAVED (*(volatile u8 *)0x0300603D)

static void labels_save_restore(int restore)
{
    u32 i, w;
    for (i = 0; i < 5; i++)
        for (w = 0; w < 8; w++) {
            if (restore)
                VRAM_OBJ[LABEL_TILES[i] * 8 + w] = SAVED[i * 8 + w];
            else
                SAVED[i * 8 + w] = VRAM_OBJ[LABEL_TILES[i] * 8 + w];
        }
}

/* Round 5, lane B (the lead, 2026-11-20: "Nightmare is super laggy", "Serris is really laggy"; m8-soma-bosses.md 11):
 * drawing the four glyphs with put_glyph every frame took 34.5 of the frame's 228 scanlines (measured: his HUD 41 lines,
 * Samus's 3.4), most of what the bosses' rooms lacked. The labels never change while he is the hero, so their pixels
 * are put_glyph's own output, worked out once (tools/spikes/soma-bosses/hud_labels.py) as two masks a row, the outline's
 * pixels and the fill's (a nibble 0xF each), and coloured with the sampled indices. The same words reach VRAM every
 * frame (HudUpdateGfx overwrites tiles 0x58-0x59 when the missile highlight changes, so they are still written each
 * frame), at a fraction of a scanline. Tiles 0x50, 0x51, 0x58, 0x59 in that order; 0x52 is cleared. */
static const u32 LBL_OUT[4][8] = {
    { 0x0FFF0FFF, 0x0F0F0F0F, 0x0F0F0F0F, 0x0F0FFF0F, 0x0F00000F, 0x0F0FFF0F, 0x0F0F0F0F, 0x0F0F0F0F },   /* H */
    { 0x000FFFFF, 0x00FF0000, 0x00F0FFF0, 0x00F0FFF0, 0x00FF0000, 0x000FFFF0, 0x000000F0, 0x000000F0 },   /* P */
    { 0x0FFF0FFF, 0x0F0FFF0F, 0x0F00F00F, 0x0F0F0F0F, 0x0F0F0F0F, 0x0F0FFF0F, 0x0F0F0F0F, 0x0F0F0F0F },   /* M */
    { 0x000FFFFF, 0x00FF0000, 0x00F0FFF0, 0x00F0FFF0, 0x00FF0000, 0x000FFFF0, 0x000000F0, 0x000000F0 },   /* P */
};
static const u32 LBL_FILL[4][8] = {
    { 0x00000000, 0x00F000F0, 0x00F000F0, 0x00F000F0, 0x00FFFFF0, 0x00F000F0, 0x00F000F0, 0x00F000F0 },
    { 0x00000000, 0x0000FFFF, 0x000F000F, 0x000F000F, 0x0000FFFF, 0x0000000F, 0x0000000F, 0x0000000F },
    { 0x00000000, 0x00F000F0, 0x00FF0FF0, 0x00F0F0F0, 0x00F0F0F0, 0x00F000F0, 0x00F000F0, 0x00F000F0 },
    { 0x00000000, 0x0000FFFF, 0x000F000F, 0x000F000F, 0x0000FFFF, 0x0000000F, 0x0000000F, 0x0000000F },
};
static const u8 LBL_TILE[4] = { 0x50, 0x51, 0x58, 0x59 };

static void draw_labels(void)
{
    u32 o, f;
    o = BOX[6] & 15;
    f = BOX[6] >> 4;
#ifdef SOMA_MUT_HUD_SLOW            /* the soma-lag check's breakage: every glyph drawn pixel by pixel, as before */
    put_glyph(0x50, GLYPH_H, 1, o, f);
    put_glyph(0x51, GLYPH_P, 0, o, f);
    put_tile(0x52, 0);
    put_glyph(0x58, GLYPH_M, 1, o, f);
    put_glyph(0x59, GLYPH_P, 0, o, f);
#else
    {
        u32 i, y, oo = o * 0x11111111u, ff = f * 0x11111111u;  /* (copies: lane M2's mark below takes o and f as
                                                                 * indices; round 5's integration) */
        for (i = 0; i < 4; i++) {
            volatile u32 *d = VRAM_OBJ + LBL_TILE[i] * 8;
            const u32 *mo = LBL_OUT[i], *mf = LBL_FILL[i];
            for (y = 0; y < 8; y++)
                d[y] = (mo[y] & oo) | (mf[y] & ff);
        }
        put_tile(0x52, 0);
    }
#endif
#ifndef SOMA_MUT_DG_NO_HUD
    {
        u32 set = soma_dg_set() + 1;
        if (MK[0] != set || MK[1] != BOX[6] || MK_SUM != tile_xor(MARK_TILE)) {
            put_glyph(MARK_TILE, set == 2 ? GLYPH_B : GLYPH_A, 1, o, f);
            MK[0] = (u8)set;
            MK[1] = BOX[6];
            MK_SUM = tile_xor(MARK_TILE);
        }
    }
#endif
}

/* The compass on the station (the playtest batch after R2, lane CP; docs/design/m15-compass.md), for either hero: the
 * counted locations of the seed (tools/rando/patch/compass.py, the seed table "compass") in the current sector
 * (Fusion's gCurrentArea) not yet taken. "Taken" is MARS's own record, which every take sets whoever the hero is: a
 * minor location's bit of TanksCollected (MARS address 0x02037200, SetTankAsCollected through FinishCollectingTank),
 * a major location's bit of MiscProgress's MajorLocations word (MARS address 0x030006B4, ObtainMajorLocation; the
 * station table's spots run MARS's own call too, pickups.c). Two 4-pixel digits from Fusion's own ammo digits
 * (sAmmoDigitsGfx, as the counters' bottom cells are built) in one 8 x 8 OBJ tile, palette row 3 as the HUD's, at
 * x 100, y 10: right of the power-bomb counter, on the counters' digit row. The tile: 0x7B while Soma is the hero (the
 * power-bomb counter's second digit tile, which his HUD never shows, as the mark's 0x7A; the cache is emptied on the
 * way back to Samus, below), 0x3F while Samus is (Fusion's legs-bottom columns 28-31 of row 1: Samus's frames copy at
 * most 8 tiles from column 20, and no in-game OAM table of Fusion names it; m15-compass.md 6). Its OAM entry is the
 * next after the HUD's. Written every frame (32 bytes); proposed to the coordinating session (m15-compass.md 6).
 * Test define: SOMA_MUT_CP_NO_FLAGS (MARS's records are not read: nothing is ever taken). */
#define CP_T          ((const volatile u8 *)AOF_SEED_COMPASS)
#define CP_TANKS      ((volatile u8 *)0x02037200)       /* MARS TanksCollected: a bit by minor location */
#define CP_MAJORS     (*(volatile u32 *)0x030006B4)     /* MARS MiscProgress +8: MajorLocations, a bit by number */
#define CP_TILE_SOMA  0x7B
#define CP_TILE_SAMUS 0x3F
#define CP_X          100
#define CP_Y          10
extern volatile u8 soma_f_current_area;

s32 soma_compass_left(void)
{
    u32 a = soma_f_current_area, first, n, i, left = 0;
    if (CP_T[0] != AOF_SEED_COMPASS_TABLE_VERSION || !(CP_T[1] & AOF_SEED_COMPASS_ON) || a >= CP_T[3])
        return -1;
    first = CP_T[AOF_SEED_COMPASS_STATION_INDEX + 2 * a];
    n = CP_T[AOF_SEED_COMPASS_STATION_INDEX + 2 * a + 1];
    for (i = 0; i < n; i++) {
#ifndef SOMA_MUT_CP_NO_FLAGS
        u32 e = CP_T[AOF_SEED_COMPASS_STATION_LIST + first + i];
        if ((e & AOF_SEED_COMPASS_MAJOR) ? (CP_MAJORS >> (e & 31)) & 1 : (CP_TANKS[e >> 3] >> (e & 7)) & 1)
            continue;
#endif
        left++;
    }
    return (s32)left;
}

static void compass_draw(u32 tile)
{
    s32 v = soma_compass_left();
    u8 buf[32];
    u32 t, o, i, row, slot;
    if (v < 0)
        return;
    if (v > 99)
        v = 99;
    t = v >= 10 ? (u32)v / 10 : 10;                     /* 10: the blank digit */
    o = (u32)v % 10;
    t *= 32;
    o *= 32;
    for (row = 0, i = 0; i < 8; i++) {
        buf[row++] = sa_sAmmoDigitsGfx[t++];
        buf[row++] = sa_sAmmoDigitsGfx[t];
        t += 3;
        buf[row++] = sa_sAmmoDigitsGfx[o++];
        buf[row++] = sa_sAmmoDigitsGfx[o];
        o += 3;
    }
    put_tile(tile, buf);
    slot = sa_gNextOamSlot;
    if (slot < 128) {
        oam(slot, CP_Y, CP_X, tile | 3 << 12);
        sa_gNextOamSlot = (u8)(slot + 1);
    }
}

extern void soma_lr_frame(void);   /* swapmenu.c (R2 playtest, lane SW): L and R held ask for a swap */
void sa_hud_draw(void)
{
    u32 i;
    soma_lr_frame();
#ifdef SOMA_PROF                    /* round 5, lane B, test images only: the line Fusion's HudDraw begins on (life.c) */
    ((volatile u8 *)0x03006D70)[2] = (u8)*(volatile u16 *)0x04000006;
#endif
    if (BOX[0] && SOMA_ON) {
        BOX[1] = 1;
        if (!LBL_SAVED) {       /* first frame of his HUD: keep Fusion's label tiles before anything is redrawn */
            labels_save_restore(0);
            BOX[6] = (u8)label_colours(0x50);
            LBL_SAVED = 1;
        }
        sa_HudUpdateGfx();
#ifdef SOMA_PROF
        ((volatile u8 *)0x03006D70)[5] = (u8)*(volatile u16 *)0x04000006;
#endif
#if SA_MUTATE != 4
        draw_labels();
#endif
#ifdef SOMA_PROF
        ((volatile u8 *)0x03006D70)[6] = (u8)*(volatile u16 *)0x04000006;
#endif
        draw_hp(BOX[2] | BOX[3] << 8);
#ifdef SOMA_PROF
        ((volatile u8 *)0x03006D70)[7] = (u8)*(volatile u16 *)0x04000006;
#endif
        draw_mp(BOX[4] | BOX[5] << 8);
        draw_oam();
        compass_draw(CP_TILE_SOMA);                     /* lane CP: after his HUD's entries */
#ifdef SOMA_PROF
        ((volatile u8 *)0x03006D70)[8] = (u8)*(volatile u16 *)0x04000006;
#endif
        return;
    }
    HP_OK = 0;              /* round 5: Fusion's HUD draws this frame; his HP block is drawn again when he is back */
    if (BOX[1]) {           /* back to Samus: force Fusion's own full redraw */
        BOX[1] = 0;
        if (LBL_SAVED) {
            labels_save_restore(1);
            LBL_SAVED = 0;
        }
        BOX[6] = 0;
        for (i = 0; i < 4; i++) {
            sa_gEnergyDigits[i] = 0xFF;
            sa_gMaxEnergyDigits[i] = 0xFF;
            sa_gMissileDigits[i] = 0xFF;
            sa_gPowerBombDigits[i] = 0xFF;  /* round 5: tile 0x7A held his set's mark (a guard: no swap back to
                                               Samus within a boot exists yet, m3-heroes.md; INFERRED from mf hud.c) */
        }
    }
    sa_HudDrawEnergy();
    sa_HudDrawMissiles(0);
    sa_HudDrawPowerBombs(0);
    sa_HudUpdateGfx();
    sa_HudDrawOam();
    compass_draw(CP_TILE_SAMUS);                        /* lane CP: after Fusion's HUD entries */
#ifdef SOMA_PROF
    ((volatile u8 *)0x03006D70)[8] = (u8)*(volatile u16 *)0x04000006;
#endif
}
