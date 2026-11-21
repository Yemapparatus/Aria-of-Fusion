/* The Soma unit: the Hippogryph's head bonk, as Aria shows it (the lead, 2026-11-20: "Hippogryph is missing the head bonk
 * animation and sound"; docs/design/m8-soma-engine-r5.md 11). m8-soma-mode.md 42 built the stop itself (Aria's state 6
 * and animation 37 for 21 frames); this file adds what else Aria does there.
 *
 * Aria, read (cvaos asm code_08014548.s sub_08017CC8, the rise's ceiling test: when the rise is still faster than
 * 0x4F000 up) and measured (tools/spikes/soma-mode/hippo_bonk.py, the castle room of 0x8001): on the stop's frame it
 * plays song 0xB8 (184, player 4), makes five pieces (sub_080331D8) and starts a vertical screen shake of 16 frames (its
 * offset a random 0-7 px a frame, sub_08011FC0(1, 0x10, 0, 7) and sub_08011CD0). Piece i (i - 2 = -2..2, cvaos
 * sub_080330F4): made at his place + (i - 2) / 2 px + a random +-1/2 across and 16 px up + a random +-16 px, at
 * (i - 2) / 2 px a frame + a random +-1/4 across and -1.5 + a random +-1/4 down; not moved on the frame it is made, then
 * each frame it moves and its fall speeds up 1/8 px a frame (sub_080330F4 case 1); gone 32 px off the screen
 * (sub_0806D128(e, 3)). Each is one 8 x 8 OAM entry, the common sheet's cell at row 6 and column 1, Aria's OBJ row 6, a
 * random horizontal flip, its place less (4, 4) (measured once the shake is over: frames 24-33, every piece).
 *
 * The station: on the stop's frame (soma.c, the rise meeting a ceiling) Aria's song (sound.c), Fusion's own vertical
 * screen shake for Aria's 16 frames (ScreenShakeStartVertical(16, 0x81), as Fusion's bosses shake it: its own
 * amplitude, not Aria's random one: a Reading), and the five pieces from a seed (Aria's random figures are its own;
 * the ranges are Aria's), their places in closed form of their age. Their tile goes to column 5 of the first tile row of
 * the LEVEL UP sign's slot (combat.c lv_free_slot; the sign takes columns 0-4, the element hit effects 8-31) and Aria's
 * row 6 to that slot's palette row, which the sign and the row-6 effects also write: none while the slot is held (a
 * broken canister, Shadow Knight: elemfx.c's rule) or an element effect of another row is out, or none is free.
 *
 * State: struct Bonk at IWRAM 0x03006D80-0x03006D8F (lane E's round-5 range, 0x03006D80-0x03006D9F). */
#include "numbers.h"

typedef unsigned char u8;
typedef unsigned short u16;
typedef signed short s16;
typedef int s32;
typedef unsigned u32;

extern const u8 sa_aria_common_sheet[];     /* 0x081C15F8: 16 tiles a row, rows 0x200 apart */
extern const u16 sa_aria_effects_palette[]; /* 0x08209A40: Aria's OBJ rows 6, 7, 8 */
extern const u8 sa_aria_hit_songs[];        /* 0x08526D0C, 4 B by n: +1 the effect's OBJ row */
extern volatile u16 sa_gBg1XPosition, sa_gBg1YPosition;
extern u16 sa_gOamData[];
extern volatile u8 soma_f_current_area;
extern u32 sc_lv_free_slot(void);           /* combat.c */
extern u8 soma_f_screen_shake_v(u8 duration, u8 intensity);   /* mf ScreenShakeStartVertical */
extern void soma_snd(u32 ev);

#define VRAM_OBJ ((volatile u32 *)0x06010000)
#define PAL_OBJ ((volatile u16 *)0x05000200)
#define CUR_ROOM (*(volatile u8 *)0x0300002D)       /* mf gCurrentRoom */
#define CANISTER_ON (*(volatile u8 *)0x0201A000)    /* pickups.c struct Cb +0 (elemfx.c's SLOT_HELD) */
#define G_ON (*(volatile u8 *)0x030061C4)           /* combat.c struct Guard +0 */
#define G_BLUE (*(volatile u8 *)0x030061C5)
#define SK_STATE (*(volatile u8 *)0x030065C2)       /* souls.c struct Sk +0 */
#define SOUL_SHADOW_KNIGHT 13
#define CD_KIND (*(volatile u8 *)0x03006C00)        /* blues.c struct Cd +0: a blue soul's companion out (any) */
/* (elemfx.c's SLOT_HELD, as the blue souls' lane widened it: a companion takes the whole slot; round 5's integration) */
#define SLOT_HELD (CANISTER_ON || (G_ON == 1 && G_BLUE == SOUL_SHADOW_KNIGHT && SK_STATE) || CD_KIND)
#define FX_ON(k) (*(volatile u8 *)(0x030066C8 + 12 * (k)))     /* elemfx.c struct Fx +0 */
#define FX_N(k) (*(volatile u8 *)(0x030066C9 + 12 * (k)))      /* +1 its element index */
#define SOMA_SND_BONK 20u                   /* sound.c */

#define BONK_N 5
#define BONK_COL 5                          /* the slot's column for the pieces' tile */
#define BONK_SHEET_ROW 6                    /* the common sheet's cell (measured: Aria's tile 0xC1 is it) */
#define BONK_SHEET_COL 1
#define BONK_MARGIN 32                      /* Aria's sub_0806D128(e, 3): 32 px off the screen */
#define BONK_LIFE 160                       /* a stop to the pieces' frames regardless */
#define BONK_SHAKE_T 16
#define BONK_SHAKE_I 0x81

struct Bonk {               /* at 0x03006D80 */
    u8 on;                  /* +0 the pieces are out */
    u8 age;                 /* +1 frames since the bonk (0: its frame, made and not moved) */
    u8 gone;                /* +2 bit i: piece i gone off the screen */
    u8 gslot;               /* +3 the sprite graphics slot of their tile, plus one (0: not drawn) */
    s16 x, y;               /* +4 +6 his place at the bonk, world pixels (his feet) */
    u16 seed;               /* +8 the pieces' random figures */
    u8 room;                /* +A the room they were made in (area << 6 ^ room) */
    u8 copied;              /* +B their tile is in the slot */
    u8 made;                /* +C bonks shown */
    u8 entries;             /* +D OAM entries written last frame (for the checks) */
    u8 shakes;              /* +E screen shakes started */
    u8 pad;
};
#define BK (*(volatile struct Bonk *)0x03006D80)

/* A tiny LCG for piece i's k-th figure: Aria's ranges, the seed's own values. */
static s32 rnd(u32 i, u32 k, s32 range)
{
    u32 r = (u32)BK.seed * 0x41C64E6Du + (i * 4 + k + 1) * 0x3039u;
    r = r * 0x41C64E6Du + 0x3039u;
    return (s32)((r >> 8) % (u32)(2 * range + 1)) - range;
}

/* Piece i at age a: its place, 16.16 world pixels. */
static void piece(u32 i, u32 a, s32 *px, s32 *py)
{
    s32 v = (s32)i - 2;
    s32 x0 = ((s32)BK.x << 16) + v * 0x8000 + rnd(i, 0, 0x8000);
    s32 y0 = ((s32)BK.y << 16) - 0x100000 + (rnd(i, 1, 0x1000) << 8);
    s32 vx = v * 0x8000 + rnd(i, 2, 0x4000), vy = rnd(i, 3, 0x4000) - 0x18000;
    *px = x0 + vx * (s32)a;
    *py = y0 + vy * (s32)a + 0x2000 * (s32)(a * (a ? a - 1 : 0) / 2);
}

static u32 flip(u32 i)
{
    return (BK.seed >> (8 + i)) & 1;
}

/* soma.c: the Hippogryph's rise met a ceiling (the stop's frame); x, y his place (Fusion sub-pixels). */
void soma_bonk(s32 x, s32 y)
{
#ifdef SOMA_MUT_BONK_NONE           /* the soma-hippo check's breakage: the stop alone, as before round 5 */
    (void)x;
    (void)y;
    return;
#else
    extern volatile u8 sa_gFrameCounter8Bit;
    soma_snd(SOMA_SND_BONK);
    soma_f_screen_shake_v(BONK_SHAKE_T, BONK_SHAKE_I);
    BK.shakes++;
    BK.x = (s16)(x >> 2);
    BK.y = (s16)(y >> 2);
    BK.seed = (u16)(sa_gFrameCounter8Bit * 0x9E37u + (u32)(x ^ y));
    BK.age = 0;
    BK.gone = 0;
    BK.copied = 0;
    BK.room = (u8)(soma_f_current_area << 6 ^ CUR_ROOM);
    BK.gslot = (u8)sc_lv_free_slot();
    BK.on = 1;
    BK.made++;
#endif
}

/* Whether the pieces may be drawn this frame (their slot and colours free of the others' that share it). */
static u32 drawable(void)
{
    u32 k;
    extern u32 sc_slot_banner(u32 s1);  /* combat.c: round 6's batch, Fusion's location banner holds that slot */
    if (!BK.gslot || SLOT_HELD || sc_slot_banner(BK.gslot))
        return 0;
    for (k = 0; k < 2; k++)
        if (FX_ON(k) && sa_aria_hit_songs[4 * FX_N(k) + 1] != 6)
            return 0;
    return 1;
}

/* soma_gfx.c sa_hero_draw, with his parts: the pieces' entries from OAM slot `slot`; returns the next slot. Their clock
 * steps here, once a frame. */
u32 soma_bonk_draw(u32 slot, u32 prio)
{
    u32 i, ok;
    s32 cx, cy;
    if (!BK.on)
        return slot;
    if (BK.room != (u8)(soma_f_current_area << 6 ^ CUR_ROOM) || BK.age >= BONK_LIFE) {
        BK.on = 0;
        return slot;
    }
    ok = drawable();
    BK.entries = 0;
    cx = sa_gBg1XPosition >> 2;
    cy = sa_gBg1YPosition >> 2;
    for (i = 0; i < BONK_N; i++) {
        s32 px, py, sx, sy;
        u16 *o;
        if (BK.gone >> i & 1)
            continue;
        piece(i, BK.age, &px, &py);
        sx = (px >> 16) - cx;
        sy = (py >> 16) - cy;
        if (sx < -BONK_MARGIN || sx > 240 + BONK_MARGIN || sy < -BONK_MARGIN || sy > 160 + BONK_MARGIN) {
            BK.gone |= (u8)(1u << i);
            continue;
        }
        if (!ok || sx - 4 <= -8 || sx - 4 >= 240 || sy - 4 <= -8 || sy - 4 >= 160 || slot >= 126)
            continue;
        o = sa_gOamData + 4 * slot;
        o[0] = (u16)((sy - 4) & 0xFF);
        o[1] = (u16)(((sx - 4) & 0x1FF) | flip(i) << 12);
        o[2] = (u16)((0x200 + 0x40 * (BK.gslot - 1u) + BONK_COL) | prio << 10 | (7u + BK.gslot) << 12);
        slot++;
        BK.entries++;
    }
    if (BK.gone == (1u << BONK_N) - 1)
        BK.on = 0;
    BK.age++;
    return slot;
}

/* soma_gfx.c sa_hero_transfer (the VBlank): their tile once, and Aria's row 6 into the slot's row while they show. */
void soma_bonk_transfer(void)
{
    u32 w;
    if (!BK.on || !drawable())
        return;
    for (w = 0; w < 16; w++)
        PAL_OBJ[16 * (7u + BK.gslot) + w] = sa_aria_effects_palette[w];
    if (!BK.copied) {
        const u32 *src = (const u32 *)(sa_aria_common_sheet + BONK_SHEET_ROW * 0x200 + BONK_SHEET_COL * 32);
        volatile u32 *dst = VRAM_OBJ + (0x200 + 0x40 * (BK.gslot - 1u) + BONK_COL) * 8;
        for (w = 0; w < 8; w++)
            dst[w] = src[w];
        BK.copied = 1;
    }
}
