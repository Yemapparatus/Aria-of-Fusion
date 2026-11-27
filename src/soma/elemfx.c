/* The Soma unit: Aria's element hit graphics on the station (docs/design/m8-soma-mode.md 63; the lead, 2026-11-19:
 * "Rahab's sword needs its visual ice "puff" when hitting non-resistant enemies. Check this for all elements, each has
 * a unique graphic to go with their sound effect").
 *
 * Aria (cvaos sub_0806B7D8 after its PlaySong, read): sub_0806B658 takes a point from the weapon's box and the
 * enemy's (across, the middle of where they meet; down, the middle of the weapon's box; both kept inside the enemy's
 * box) and EntityCreateInRange(0x49, 0xCF, sub_0806B5DC) makes the effect there, its element index n at +0x14, a random
 * flip (+0x58 bit 6). sub_0806B5DC draws the sprite 0x0820ED60 (Aria's common effects: +4 frames, +12 animations, the
 * weapons' layout, weapons.c) from the common sheet 0x081C15F4 with the animation and the OBJ palette row of entry n of
 * 0x08526D0C (+0 animation, +1 row), and is gone when the animation ends. n by Aria's rule (0x0806B8AA-0x0806BA06,
 * read): on a weakness the highest weak element of the hit (Holy 6, else Dark 5, Thunder 4, Ice 3, Flame 2, Slash 1:
 * Slash's own effect), resisted 0, otherwise the hit's own highest with Slash made 0 (the plain effect). Since round 5
 * the station's enemies have weaknesses and resistances (elements.c, docs/design/m11-soma-elements.md), and the caller
 * passes the n that rule gave (soma_el_n); his souls' hits draw theirs too (combat.c attack_box). Every hit
 * draws its effect (the lead, 2026-11-19: "I do want the plain and slash effects"); only n of 2 or more plays its
 * element's sound (sound.c), plain hits keeping the station's own sounds. Measured in the castle (tools/spikes/soma-mode/elem_fx.py): the parts' cells, places, sizes,
 * flips and each frame's duration are the sprite's, row 8 for Slash and row 6 for Thunder, shown first on the frame
 * of the hit's damage number.
 *
 * The station: at most two at once (a swing that hits two sprites makes two). Each is drawn in front of his parts from
 * the frame of the hit, Aria's frame durations, until its animation ends or the room changes. Their tiles go to
 * columns 8-19 and 20-31 of the two tile rows of the highest sprite graphics slot the room's set leaves free (the
 * LEVEL UP sign's slot, combat.c lv_free_slot; the sign takes its columns 0-4), copied in the VBlank when the frame
 * changes; the colours of Aria's row go to that slot's palette row while one is out. None when no slot is free (but a hit on
 * Yakuza in its room: G_YAKUZA below, lane SX's batch 15); while
 * the LEVEL UP sign shows (it writes Aria's row 6 there) only those of row 6. OAM priority one over his (in front of
 * the station's sprites, as Aria's effect is in front of its enemy). While a broken canister's pictures are out (they
 * take the same slot, pickups.c) the effects end and none begin; likewise while Shadow Knight is out (souls.c, the
 * whole slot and its row; round 4's integration).
 *
 * State: struct Efx at IWRAM 0x030066C8-0x030066E5 (m3-heroes.md 6). */
#include "numbers.h"

typedef unsigned char u8;
typedef unsigned short u16;
typedef signed short s16;
typedef signed char s8;
typedef int s32;
typedef unsigned u32;

extern const u8 sa_aria_weapons[];          /* 59 x 28 B: +0x10 u16 the elements */
extern const u8 sa_aria_hit_songs[];        /* 0x08526D0C, 4 B by n: +0 animation, +1 OBJ row, +2 u16 song */
extern const u8 sa_aria_fx_sprite[];        /* 0x0820ED60: +4 frames (16 B), +12 animations (pointers) */
extern const u8 sa_aria_common_sheet[];     /* 0x081C15F8: 16 tiles a row, rows 0x200 apart */
extern const u16 sa_aria_effects_palette[]; /* 0x08209A40: Aria's OBJ rows 6, 7, 8 */
extern volatile u8 sa_gSpriteData[];
extern volatile u16 sa_gBg1XPosition, sa_gBg1YPosition;
extern u16 sa_gOamData[];
extern volatile u8 sa_gFrameCounter8Bit;
extern volatile u8 soma_f_current_area;
extern u32 sc_lv_free_slot(void);           /* combat.c */
extern u32 sc_slot_banner(u32 s1);          /* combat.c: round 6's batch, Fusion's location banner holds that slot */

#define W_WEAPON (*(volatile u8 *)0x03006040)       /* soma.c WeapState +0 */
#define LV_N (*(volatile u8 *)0x0300648A)           /* combat.c struct Lv +0: the LEVEL UP sign shows */
#define CANISTER_ON (*(volatile u8 *)0x0201A000)    /* pickups.c struct Cb +0: a broken canister's pictures (slot 7's
                                                     * tiles 0x3C0-0x3FF and row 15; 0 in images without them) */
#define CUR_ROOM (*(volatile u8 *)0x0300002D)       /* mf gCurrentRoom */
/* Round 4's integration (m8-soma-mode.md 65.7): Shadow Knight (souls.c, lane O2) takes the whole of the same slot (64
 * tiles) and its palette row while it is out; the effects stand aside then, as for a broken canister. */
#define G_ON (*(volatile u8 *)0x030061C4)           /* combat.c struct Guard +0: a blue soul out (1) */
#define G_BLUE (*(volatile u8 *)0x030061C5)         /* +1 which */
#define SK_STATE (*(volatile u8 *)0x030065C2)       /* souls.c struct Sk +0 (struct O2 +2): 0 away */
#define SOUL_SHADOW_KNIGHT 13
#define CD_KIND (*(volatile u8 *)0x03006C00)        /* Lane O2, round 5: blues.c struct Cd +0, a companion out (any) */
#ifndef SOMA_MUT_FX_OVER_KNIGHT                     /* the soma-souls-sk check's breakage: the effects draw over it */
#define SLOT_HELD (CANISTER_ON || (G_ON == 1 && G_BLUE == SOUL_SHADOW_KNIGHT && SK_STATE) || CD_KIND)
#else
#define SLOT_HELD (CANISTER_ON)
#endif
#define VRAM_OBJ ((volatile u32 *)0x06010000)
#define PAL_OBJ ((volatile u16 *)0x05000200)
#define FX_MAX 2
#define FX_COLS 12

struct Fx {                 /* 12 B */
    u8 on;                  /* +0 */
    u8 n;                   /* +1 the element index */
    u8 flip;                /* +2 Aria's random flip */
    u8 f;                   /* +3 the sprite frame of this frame */
    s16 x, y;               /* +4 +6 its place, world pixels */
    u8 t;                   /* +8 frames since the hit */
    u8 copied;              /* +9 the frame whose tiles are in VRAM, 0xFF none */
    u8 gslot;               /* +A the sprite graphics slot, plus one */
    u8 room;                /* +B the room it was made in (area << 6 ^ room) */
};
struct Efx {                /* at 0x030066C8 */
    struct Fx e[FX_MAX];    /* +00 */
    u8 made;                /* +18 effects made */
    u8 dropped;             /* +19 hits that found no record or no free slot */
    u8 entries;             /* +1A OAM entries written last frame (for the checks) */
    u8 copies;              /* +1B frames' tiles copied */
    u8 lastN;               /* +1C the last effect's element */
    u8 pad;
};
#define FX (*(volatile struct Efx *)0x030066C8)

static const u8 *rdp(const u8 *p) { return (const u8 *)(p[0] | p[1] << 8 | p[2] << 16 | (u32)p[3] << 24); }

/* Lane SX, batch 15 (the lead, 2026-11-26: Yakuza "stays weak to fire ... and its fire hit effect is drawn"; m14-sox.md
 * 14.2; granted by the coordinating session, R2-ram.md). In Main Deck room 86 Yakuza's sheet fills every sprite graphics
 * slot, so no effect had a place there. A hit on Yakuza (its owner, a part's through its primary) now draws its effect
 * in columns 8-31 of OBJ tile rows 10-11 (tiles 0x148-0x15F and 0x168-0x17F, two effects' places as in a slot) with OBJ
 * palette row 13: nothing drew from them during the fight (measured, tools/spikes/sx14/yakuza_free.py). The tiles hold
 * Fusion's common sprites (sCommonSpritesGfx, mf hud_data.c: copied to OBJ tile 0x40 on when the game is entered, not
 * at a room load), so each of an effect's 24 is put back from that copy in ROM when the effect ends or the room
 * changes (every way it ends goes through fx_end). Row 13 is the next room's set's to load. */
#define G_YAKUZA 9                  /* struct Fx +0xA: the Yakuza room's place (graphics slots are 1-8) */
#define YK_AREA 0
#define YK_ROOM 86
#define YK_TILE0 0x140              /* column 0 of tile row 10: the place's tiles from column 8 */
#define YK_ROW 13
#define PSPRITE_YAKUZA 0x51
extern const u8 sa_sCommonSpritesGfx[];     /* mf sCommonSpritesGfx: OBJ tiles 0x40-0x1FF as the game loads them */

static u32 fx_tile0(u32 g)
{
    return g == G_YAKUZA ? YK_TILE0 : 0x200 + 0x40 * (g - 1u);
}

static u32 fx_row(u32 g)
{
    return g == G_YAKUZA ? YK_ROW : 7u + g;
}

/* A hit on Yakuza in its room, with no graphics slot free: the Yakuza room's place. */
static u32 yakuza_place(volatile u8 *s)
{
#ifdef SOMA_MUT_YAKUZA_FX_NONE      /* the soma-yakuza-fx check's breakage: no place there, as before */
    return 0;
#endif
    if (soma_f_current_area != YK_AREA || CUR_ROOM != YK_ROOM)
        return 0;
    if (s[0x34] & 0x80)                         /* SP_SECONDARY: its primary (SpriteData +0x23) */
        s = sa_gSpriteData + (u32)s[0x23] * 0x38;
    return s[0x1D] == PSPRITE_YAKUZA;
}

/* Effect k ends; drawn in the Yakuza room's place, its 24 tiles are Fusion's common sprites again. */
static void fx_end(u32 k)
{
    volatile struct Fx *e = &FX.e[k];
    if (e->on && e->gslot == G_YAKUZA) {
#ifndef SOMA_MUT_YAKUZA_FX_NO_RESTORE   /* the soma-yakuza-fx check's breakage: the tiles are left as the effect wrote */
        u32 rr, c, w;
        for (rr = 0; rr < 2; rr++)
            for (c = 0; c < FX_COLS; c++) {
                u32 tile = YK_TILE0 + 32 * rr + 8 + FX_COLS * k + c;
                const u32 *src = (const u32 *)(sa_sCommonSpritesGfx + (tile - 0x40) * 32);
                volatile u32 *dst = VRAM_OBJ + tile * 8;
                for (w = 0; w < 8; w++)
                    dst[w] = src[w];
            }
#endif
    }
    e->on = 0;
}

/* soma.c swing_hit, a sprite his blade hit, and (Lane R, round 5) combat.c attack_box, a sprite his soul hit (l, r, t,
 * b: the attack's box, Fusion sub-pixels); n the effect index Aria's rule gave the hit on the station's table
 * (elements.c soma_el_n: m11-soma-elements.md; before round 5 it was the weapon's own elements, the station's
 * enemies having none). */
void soma_efx_hit(u32 slot, u32 n, s32 l, s32 r, s32 t, s32 b)
{
    volatile u8 *s = sa_gSpriteData + slot * 0x38;
    s32 sy = *(volatile u16 *)(s + 2), sx = *(volatile u16 *)(s + 4);
    s32 el = sx + *(volatile s16 *)(s + 0x0E), er = sx + *(volatile s16 *)(s + 0x10);
    s32 et = sy + *(volatile s16 *)(s + 0x0A), eb = sy + *(volatile s16 *)(s + 0x0C);
    s32 x, y;
    u32 k, g;
#ifdef SOMA_MUT_NO_ELEMENT_FX       /* the soma-fixes-1119f check's breakage: no hit graphic, as before */
    return;
#endif
    if (n > 6)
        n = 0;
#ifdef SOMA_MUT_NO_PLAIN_FX         /* the soma-fixes-1119f check's breakage: element hits only, as before */
    if (n < 2)
        return;
#endif
    if (SLOT_HELD)
        return;
    for (k = 0; k < FX_MAX && FX.e[k].on; k++)
        ;
    g = k < FX_MAX ? sc_lv_free_slot() : 0;
    if (!g && k < FX_MAX && yakuza_place(s))
        g = G_YAKUZA;                           /* (batch 15: Yakuza's room) */
    if (!g) {
        FX.dropped++;
        return;
    }
    /* cvaos sub_0806B658 */
    x = l < el ? r - (r - el) / 2 : l + (er - l) / 2;
    y = t + (b - t) / 2;
    if (x < el)
        x = el;
    if (x > er)
        x = er;
    if (y < et)
        y = et;
    if (y > eb)
        y = eb;
    FX.e[k].n = (u8)n;
    FX.e[k].flip = (u8)(sa_gFrameCounter8Bit & 1);
    FX.e[k].x = (s16)(x >> 2);
    FX.e[k].y = (s16)(y >> 2);
    FX.e[k].t = 0;
    FX.e[k].copied = 0xFF;
    FX.e[k].gslot = (u8)g;
    FX.e[k].room = (u8)(soma_f_current_area << 6 ^ CUR_ROOM);
    FX.e[k].on = 1;
    FX.made++;
    FX.lastN = (u8)n;
}

/* The frame of effect e at its clock, or -1 once its animation has ended. */
static s32 frame_at(volatile struct Fx *e)
{
    const u8 *an = rdp(rdp(sa_aria_fx_sprite + 12) + 4 * sa_aria_hit_songs[4 * e->n]);
    u32 cnt = an[0] | an[1] << 8, i, acc = 0;
    for (i = 0; i < cnt; i++) {
        acc += an[4 + 4 * i + 1];
        if (e->t < acc)
            return an[4 + 4 * i];
    }
    return -1;
}

/* soma_gfx.c sa_hero_draw, in front of his parts: each effect's entries from OAM slot `slot`, leaving room for his
 * body's two; returns the next slot. Its clock steps here. */
u32 soma_efx_draw(u32 slot, u32 prio)
{
    u32 k, i;
    if (!FX.e[0].on && !FX.e[1].on)
        return slot;
    if (SLOT_HELD) {
        fx_end(0);
        fx_end(1);
        return slot;
    }
    FX.entries = 0;
    prio = prio ? prio - 1 : 0;
    for (k = 0; k < FX_MAX; k++) {
        volatile struct Fx *e = &FX.e[k];
        const u8 *fr, *parts;
        u32 np, row, col = 8 + FX_COLS * k, tile0;
        s32 f, ex, ey;
        if (!e->on)
            continue;
        if (e->room != (u8)(soma_f_current_area << 6 ^ CUR_ROOM) || (f = frame_at(e)) < 0
            || sc_slot_banner(e->gslot)) {      /* (round 6's batch: Fusion's location banner holds its slot) */
            fx_end(k);                          /* (batch 15: the room changed or it ended: its tiles put back) */
            continue;
        }
        e->f = (u8)f;
        e->t++;
        row = sa_aria_hit_songs[4 * e->n + 1];
        if (LV_N && row != 6)
            continue;
        fr = rdp(sa_aria_fx_sprite + 4) + 16 * (u32)f;
        np = fr[5];
        parts = rdp(fr + 12);
        tile0 = fx_tile0(e->gslot);
        ex = e->x - (sa_gBg1XPosition >> 2);
        ey = e->y - (sa_gBg1YPosition >> 2);
        for (i = 0; i < np && slot + 2 < 128; i++) {
            const u8 *p = parts + 12 * i;
            u32 w8 = p[6] >> 3, h8 = p[7] >> 3, fl = p[10];
            u32 hf = e->flip ^ ((fl >> 1) & 1), vf = fl & 1, shape, size;
            s32 x = e->flip ? -(s8)p[0] - (s32)(w8 * 8) : (s8)p[0], y = (s8)p[1];
            u16 *o;
            if (col + w8 > 8 + FX_COLS * (k + 1u))
                break;
            shape = w8 == h8 ? 0 : w8 > h8 ? 1 : 2;
            size = w8 == 2 && h8 == 2 ? 1 : 0;
            x += ex;
            y += ey;
            if (x > -16 && x < 240 && y > -16 && y < 160) {
                o = sa_gOamData + 4 * slot;
                o[0] = (u16)((y & 0xFF) | shape << 14);
                o[1] = (u16)((x & 0x1FF) | hf << 12 | vf << 13 | size << 14);
                o[2] = (u16)((tile0 + col) | prio << 10 | fx_row(e->gslot) << 12);
                slot++;
                FX.entries++;
            }
            col += w8;
        }
    }
    return slot;
}

/* soma_gfx.c sa_hero_transfer (the VBlank): each effect's tiles when its frame changed, and its colours. */
void soma_efx_transfer(void)
{
    u32 k, i, w, rr, cc;
    if ((!FX.e[0].on && !FX.e[1].on) || SLOT_HELD)
        return;
    for (k = 0; k < FX_MAX; k++) {
        volatile struct Fx *e = &FX.e[k];
        const u8 *fr, *parts;
        u32 np, col = 8 + FX_COLS * k, tile0, row;
        if (!e->on || sc_slot_banner(e->gslot))
            continue;
        row = sa_aria_hit_songs[4 * e->n + 1];
        if (LV_N && row != 6)
            continue;
        tile0 = fx_tile0(e->gslot);
        for (w = 0; w < 16; w++)
            PAL_OBJ[16 * fx_row(e->gslot) + w] = sa_aria_effects_palette[16 * (row - 6) + w];
        if (e->copied == e->f)
            continue;
        fr = rdp(sa_aria_fx_sprite + 4) + 16 * (u32)e->f;
        np = fr[5];
        parts = rdp(fr + 12);
        for (i = 0; i < np; i++) {
            const u8 *p = parts + 12 * i;
            u32 w8 = p[6] >> 3, h8 = p[7] >> 3, tx = p[4] >> 3, ty = p[5] >> 3;
            if (col + w8 > 8 + FX_COLS * (k + 1u))
                break;
            for (rr = 0; rr < h8 && rr < 2; rr++)
                for (cc = 0; cc < w8; cc++) {
                    const u32 *src = (const u32 *)(sa_aria_common_sheet + (ty + rr) * 0x200 + (tx + cc) * 32);
                    volatile u32 *dst = VRAM_OBJ + (tile0 + 32 * rr + col + cc) * 8;
                    for (w = 0; w < 8; w++)
                        dst[w] = src[w];
                }
            col += w8;
        }
        e->copied = e->f;
        FX.copies++;
    }
}
