/* Lane X2 (the lead, 2026-11-26, "the ship's landing before Julius"; docs/design/m14-ship-garden.md): Samus's ship in
 * the castle. "The ship comes down, lands, lowers the hero, and then remains there as a Save/recharge room,
 * functioning the same way it did on the Station." Lane S of batch 16 (the lead, 2026-11-27: "make the ship full size
 * and park it up higher so that it matches the docking bay? Also can you have the tractor beam underneath function for
 * the save/swap function just as it did in the docking bay?"; m14-ship-garden.md 9).
 *
 * Where: 05-07, the Floating Garden's room before Julius, where the flight after the Omega arrives (crossings/aria.json
 * ship-landing, layout.json ship.landing_arrival). Built into every image with AOF_SHIP_DEPART (and the save layer and
 * the hero units, as the landing's question is). 05-07 is one screen and its camera does not move, so the ship is
 * placed in screen terms.
 *
 * The picture (lane S): Fusion's gunship at rest at full size (192 x 104), drawn as Fusion draws it: its own two
 * frames' parts (the cockpit's 4 over the body's 14, the body's right half its left half mirrored), each part's tiles
 * copied from the image's own Fusion half (the addresses below, the same on vanilla and the MARS bases) into the OBJ
 * tiles granted in R2-ram.md, OBJ slots 8, 9 and 10 (tiles 0x200-0x20F, 0x280-0x28F and 0x300-0x30F with the rows
 * below: columns 0-15 of OBJ tile rows 16-27). Its palette is Fusion's two rows in OBJ rows 12 (Fusion's 8: the
 * glass, the beam) and 13 (Fusion's 9: the body), with Fusion's own flashing of the body's colours 11-15
 * (GunshipUpdatePalette: one row of sGunshipFlashingPal every 8 frames, 0 to 6 and back): those five colours light the
 * underside, and without them it was the static palette's dark grey (lane X2's picture, the lead's "bad reflection").
 * The tractor beam is
 * Fusion's bar (its three widths) every 8 px from the hatch down, sliding down a pixel a frame as Fusion's segments do.
 * Composed again whenever the tiles are not ours (a room load, the pause screen, his shop).
 *   Our tiles, from 0x200 (column c, row r: 0x200 + 32 r + c), as Fusion's 2D blocks: BLOCKS below; the bars at
 *   columns 11-14 of rows 8, 9, 10 (widths 32, 30, 28).
 * The slots are marked in use in Aria's OBJ slot table (0x02012FF0) while the ship is drawn, and only in 05-07.
 * OAM: the shadow's entries 98-127 (granted): the cockpit's 4 (98-101) over the beam's 12 (102-113) over the body's 14
 * (114-127), Fusion's own order (its gunship, then its beam, then its part). Priority 2, the room's sprites' own: the
 * room's foreground layer (BG1, priority 1: the pillar) stands in front of it.
 *
 * Its place: parked high, its top at the top of the screen (the origin, Fusion's point under the hatch where the hero's
 * feet stand in the docking bay, at x 160, y REST_Y), so the ramp, Hammer and the lift's column stay clear of its legs;
 * the beam reaches the hero on the floor from the hatch, 92 px below it here (52 in the docking bay).
 *
 * The landing: on the landing's arrival only (aria_swap_state +5 L_PENDING the first time: the mark not yet set), the
 * ship comes down from above the screen (T_DOWN frames), then its beam lowers the hero (P_LOWER): the hero, held all
 * along, shows from the top down as the beam's front passes him (a window, WIN0, keeps the OBJ layer off below the
 * front, inside the beam's column: one rule for both heroes, whoever draws them). Then the mark is set, the world's
 * "flown" and "landed" bits too, and the landing's question follows (swap.c aria_landing_frame waits for
 * aria_ship_busy): "Save, or swap characters?", Save or Swap. A swap's re-entry (the landing's arrival again, the ship
 * standing) is lowered the same way before the question.
 * The tractor beam (as in the docking bay, mf gunship.c): standing under the hatch (from outside it) for T_STILL
 * frames, the beam coming down to him meanwhile (GunshipIdle's 36 frames), takes the hero: held and locked for T_LOCK
 * frames (GunshipLockingSamus' 30), then taken up (the beam and the hero vanish from the feet up: the window's top
 * rising to the hull), refilled in the ship with the other hero's record (crossing.c aria_ship_refill: the ship is a
 * recharge room) and asked "Save, or swap characters?", Save, Swap or Cancel (Fusion's ship prompt without its flight,
 * src/fusion/swap.c K_SHIP_STAY; the station is gone by then). Save is the kernel's commit (aria_landing_commit), Swap
 * the swap (aria_landing_swap), Cancel (or B) nothing; after Save and Cancel the beam lowers him again, and he must
 * step out from under the hatch before it takes him again (GunshipSamusReleased).
 * Every hold is the scenes' own (gEwramData+0x42C bit 0 and SetPlayerInput), and the pause is kept shut while it holds,
 * as Object20Update keeps it shut while a scene talks (gEwramData+0xA074 bit 1 cleared; set again when the hold ends).
 *
 * RAM (aria_ship_state, 16 B, 0x0203F2A8-0x0203F2B7, R2-ram.md): +0 u16 the mark (LANDED), +2 phase, +3 timer,
 * +4 flags, +5 the frame's key, +6 s16 the ship's origin (screen y), +8 u16 compositions, +A u16 the beam's takes
 * (touches), +C u32 the signature of what was composed.
 * Breakages (tools/emu_checks/ship_garden.py, hammer_hold.py): ARIA_MUT_SHIP_NO_DRAW (nothing drawn),
 * ARIA_MUT_SHIP_NO_LOWER (the hero shown while the ship comes down and the beam lowers him), ARIA_MUT_SHIP_NO_TOUCH
 * (the beam takes nobody), ARIA_MUT_SHIP_NO_FLASH (the body's colours 11-15 static, as before lane S),
 * ARIA_MUT_SHIP_HALF_TILES (only slots 8-9 copied: the third slot's parts not the ship's), ARIA_MUT_SHIP_PAUSE (the
 * pause left open while the ship holds the hero), ARIA_MUT_SHIP_NO_TALK_HOLD (Hammer's box's hold not put back:
 * hammer-hold-door), ARIA_MUT_HAMMER_UNHELD (a test of hammer_hold's own: his lines' hold lifted every frame),
 * ARIA_MUT_HAMMER_MUSIC (00-00's sound left after his shop: hammer-music), ARIA_MUT_HAMMER_REFUSED (his song not
 * asked for again when player 1 holds another: hammer-music), and
 * crossing.c's ARIA_MUT_SHIP_NO_REFILL. */
#include "kernel.h"

#if AOF_SHIP_DEPART && AOF_SAVE_LAYER && AOF_HERO_UNITS

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned u32;
typedef short s16;
typedef int s32;

extern volatile u8 aria_ship_state[];
extern volatile u8 aria_swap_state[];
extern volatile u8 aria_cur_sector, aria_cur_room, aria_game_mode;
extern volatile u32 aria_scene_flags;
u32 aria_set_player_input(s32 priority, s32 keys);
void aria_ship_refill(void);                        /* crossing.c */

#define MAGIC     (*(volatile u16 *)(aria_ship_state + 0))
#define PHASE     aria_ship_state[2]
#define TIMER     aria_ship_state[3]
#define FLAGS     aria_ship_state[4]
#define KEY       aria_ship_state[5]
#define SHIP_Y    (*(volatile s16 *)(aria_ship_state + 6))
#define COMPOSED  (*(volatile u16 *)(aria_ship_state + 8))
#define TOUCHES   (*(volatile u16 *)(aria_ship_state + 10))
#define SIG       (*(volatile u32 *)(aria_ship_state + 12))
#define LANDING   aria_swap_state[5]
#define LFADE     aria_swap_state[2]

#define LANDED 0x5A17u
/* P_LIFT: the beam takes the hero up; P_ASK: he is in the ship, asked (swap.c); every lowering is P_LOWER. */
enum { P_NONE = 0, P_DOWN = 1, P_LOWER = 2, P_STAND = 3, P_LIFT = 4, P_ASK = 5 };
#define F_CLAIMED 0x01                  /* slots 8-10 marked in use by this code */
#define F_INROOM  0x02                  /* in 05-07 the frame before */
#define F_INSIDE  0x04                  /* the hero under the hatch the frame before (he must step out first) */
#define F_WINDOW  0x08                  /* WIN0 on */
#define F_HAMMER  0x10                  /* batch 15: Hammer made in this visit to the room (hammer()) */
#define F_HELD    0x20                  /* lane S: this code holds the hero (the pause shut) */
#define L_PENDING 1
/* "The ship has landed in the castle" is kernel.h's KERNEL_WORLD_LANDED, the save's world row bit 4 (granted by the
 * coordinating session, 2026-11-26): it outlasts Aria's boots (a swap's re-entry, a death's restore, a Continue each
 * zero aria_ship_state). Without a world row (an image without --one-pool) only the RAM mark keeps it, for one boot. */

#define FRAME_COUNTER (*(volatile u8 *)0x02000000)
#define FRAMES        (*(volatile u32 *)0x02000000)     /* gEwramData->frameCounter, all 32 bits */
#define IN_PLAY       (*(volatile u8 *)0x02000064)
#define EWRAM_A074    (*(volatile u8 *)0x0200A074)      /* gEwramData+0xA074: bit 1, the pause (and the map) may open */
#define PLAYER_X      (*(volatile s16 *)0x02000526)     /* slot 0 +0x42: the hero's screen x (both heroes) */
#define PLAYER_Y      (*(volatile s16 *)0x0200052A)     /* slot 0 +0x46: his feet's screen y */
#define OBJ_TAB       0x02012FF0u                        /* Aria's OBJ slots (samus.c obj_slots) */
#define OBJ_USED(i)   (*(volatile u8 *)(OBJ_TAB + (i) * 8))
#define SHADOW_OAM    ((volatile u16 *)0x03000C58u)     /* Aria's shadow OAM (samus.c) */
#define DISPCNT       (*(volatile u16 *)0x03002CB0u)    /* Aria's copy of DISPCNT (cvaos Unk_03002CB0) */
#define WIN0H         (*(volatile u16 *)0x03002C98u)    /* gDisplayRegisters +0x38 */
#define WIN0V         (*(volatile u16 *)0x03002C9Cu)    /* +0x3C */
#define WININ_L       (*(volatile u8 *)0x03002CA0u)     /* +0x40 */
#define WINOUT_L      (*(volatile u8 *)0x03002CA2u)     /* +0x42 */
#define OBJ_VRAM      0x06010000u
#define OBJ_PAL       ((volatile u16 *)0x05000200u)
#define OBJ_PALBUF    ((volatile u16 *)0x020121DCu)     /* Aria's copy, written to OBJ_PAL every frame (samus.c) */
#define OBJ_PALBASE   ((volatile u16 *)0x02011DDCu)     /* the base it is made from every frame (cvaos sub_0803BE04:
                                                         * a plain copy, or a fade's when one runs) */

/* Fusion's data (vanilla Fusion addresses; the image's Fusion half keeps them; the same on the MARS bases; VERIFIED by
 * tools/ship_gfx.py and the literal of GunshipUpdatePalette at 0x08020258). */
#define F_GFX           0x082F159Cu     /* sGunshipGfx: 12 rows of 32 tiles, Fusion's OBJ tile 512 first */
#define F_PAL           0x082F459Cu     /* sGunshipPal: row 0 drawn as OBJ row 8, row 1 as 9 */
#define F_FLASH         0x082F4738u     /* sGunshipFlashingPal: 7 rows; 11-15 of one into row 9 every 8 frames */
#define F_FRAME_BODY    0x082F465Cu     /* sGunshipPartOam_Idle's frame: 14 parts, palette 9 */
#define F_FRAME_COCKPIT 0x082F46B2u     /* sGunshipOam_Idle's frame: 4 parts, palettes 8 and 9 */
#define F_FRAME_BEAM    0x082F46CCu     /* sGunshipBeamOam_Idle's frames 0, 1, 2 (one 32 x 8 part; two 16 x 8 each) */
#define F_FRAME_BEAM1   0x082F46D4u
#define F_FRAME_BEAM2   0x082F46E2u
#define F_TILE0 512
#define F_PAL0  8

#define ROOM_SECTOR 5
#define ROOM_ROOM   7
#define CX      160                     /* the ship's origin x: its hatch over the landing's x */
#define REST_Y  104                     /* its origin y at rest (its top at the screen's top) */
#define FLOOR   144                     /* the hero's feet stand at 143 */
#define HATCH   52                      /* the beam starts this far above the origin (GunshipCheckSpawnBeam's first) */
#define BELLY   16                      /* the hull's lowest pixel at the hatch's column is 17 above the origin */
#define HALF    16                      /* the beam's half width; the window's too */
#define T_DOWN  72
#define T_STILL 36                      /* GunshipIdle: standing under it that long, the beam takes him */
#define T_LOCK  30                      /* GunshipLockingSamus */
#define SPEED   1                       /* px a frame, the beam's front and the hero (Fusion's pull and release) */
#define T0      0x200                   /* tiles */
#define TB      (T0 + 8 * 32 + 11)      /* the beam's bars: three rows of 4 tiles */
#define PAL_GLASS 12
#define PAL_BODY  13
#define PRIO      2
#define OAM_FIRST 98                    /* its 30 entries in Aria's shadow OAM */
#define OAM_COCKPIT 98
#define OAM_BEAM    102
#define N_BARS      12
#define OAM_BODY    114
#define TOUCH_DX 10

#define T(c, r) (T0 + (r) * 32u + (c))
/* Fusion's tile blocks (its frames' parts' tiles, 2D, 32 to a row) and where each goes. */
static const struct Block { u16 src, dst; u8 w, h; } BLOCKS[] = {
    {520, T(0, 0), 8, 8}, {720, T(8, 0), 4, 4}, {512, T(12, 0), 4, 4}, {776, T(8, 4), 4, 4}, {780, T(12, 4), 4, 2},
    {528, T(12, 6), 4, 2}, {641, T(0, 8), 4, 2}, {736, T(0, 10), 4, 1}, {646, T(4, 8), 2, 4}, {774, T(6, 8), 2, 4},
    {516, T(8, 8), 2, 4}, {849, T(10, 8), 1, 1},
};
#define N_BLOCKS (sizeof BLOCKS / sizeof BLOCKS[0])

struct Part { s32 x, y, w, h; u32 shape, size, hf, vf, tile, row; };

static u32 h16(u32 a) { return *(const volatile u16 *)a; }

static const u8 SIZES[3][4][2] = {
    {{8, 8}, {16, 16}, {32, 32}, {64, 64}}, {{16, 8}, {32, 8}, {32, 16}, {64, 32}}, {{8, 16}, {8, 32}, {16, 32}, {32, 64}},
};

/* A frame's parts as Fusion's OAM data holds them (count, then attr0-2 a part; offsets around the sprite). */
static u32 parts(u32 frame, struct Part *p, u32 max)
{
    u32 n = h16(frame), i;

    if (n > max)
        n = max;
    for (i = 0; i < n; i++) {
        u32 a0 = h16(frame + 2 + 6 * i), a1 = h16(frame + 4 + 6 * i), a2 = h16(frame + 6 + 6 * i);
        u32 shape = a0 >> 14, size = a1 >> 14;
        s32 y = (s32)(a0 & 0xFF), x = (s32)(a1 & 0x1FF);
        if (shape > 2)
            shape = 0;
        p[i].y = y >= 128 ? y - 256 : y;
        p[i].x = x >= 256 ? x - 512 : x;
        p[i].shape = shape;
        p[i].size = size;
        p[i].w = SIZES[shape][size][0];
        p[i].h = SIZES[shape][size][1];
        p[i].hf = (a1 >> 12) & 1;
        p[i].vf = (a1 >> 13) & 1;
        p[i].tile = a2 & 0x3FF;
        p[i].row = (a2 >> 12) - F_PAL0;
    }
    return n;
}

/* Fusion's tile number -> ours (0 when it is in no block). */
static u32 ours(u32 src)
{
    u32 i;

    for (i = 0; i < N_BLOCKS; i++) {
        u32 d = src - BLOCKS[i].src;
        if (src >= BLOCKS[i].src && (d & 31) < BLOCKS[i].w && (d >> 5) < BLOCKS[i].h)
            return BLOCKS[i].dst + d;
    }
    return 0;
}

/* The colour index of the first part (in the list's order: Fusion draws a frame's first part on top) covering source
 * point (sx, sy), or 0 (outside every part, or transparent). */
static u32 pick(const struct Part *ps, u32 n, s32 sx, s32 sy)
{
    u32 i;

    for (i = 0; i < n; i++) {
        const struct Part *p = &ps[i];
        s32 px = sx - p->x, py = sy - p->y;
        u32 t, b, c;
        if (px < 0 || py < 0 || px >= p->w || py >= p->h)
            continue;
        if (p->hf)
            px = p->w - 1 - px;
        if (p->vf)
            py = p->h - 1 - py;
        t = p->tile - F_TILE0 + (u32)(py >> 3) * 32 + (u32)(px >> 3);
        b = *(const volatile u8 *)(F_GFX + t * 32 + (u32)(py & 7) * 4 + (u32)((px & 7) >> 1));
        c = (px & 1) ? b >> 4 : b & 15;
        if (c)
            return c;
    }
    return 0;
}

/* One word from each of the three slots' tiles, read back: it changes when Aria has used the tiles. */
static u32 signature(void)
{
    const volatile u32 *v = (const volatile u32 *)OBJ_VRAM;

    return v[(T(5, 2) * 32 + 12) / 4] ^ (v[(T(9, 5) * 32 + 16) / 4] << 1) ^ (v[(T(1, 8) * 32 + 20) / 4] << 2)
        ^ (v[(T(12, 8) * 32 + 16) / 4] << 3);
}

/* Its two palette rows, every frame it is drawn, into Aria's base copy (from which Aria makes the frame's rows, faded
 * with the room when it fades) and, for this frame, its made copy and the hardware. Measured (lane X2): rows written
 * only to the made copy and the hardware were black above the line the hook ran at. The body's colours 11-15 are
 * Fusion's flashing ones: GunshipUpdatePalette's step k (0, 1, ... 6, 5, ... 1, 0, ...: 12 steps of 8 frames). */
static void colours(void)
{
    u32 step = (FRAMES >> 3) % 12, k = step <= 6 ? step : 12 - step, i;

    for (i = 0; i < 16; i++) {
        u16 g = (u16)h16(F_PAL + 2 * i), b = (u16)h16(F_PAL + 32 + 2 * i);
#ifndef ARIA_MUT_SHIP_NO_FLASH
        if (i >= 11)
            b = (u16)h16(F_FLASH + 32 * k + 2 * i);
#endif
        OBJ_PALBASE[PAL_GLASS * 16 + i] = OBJ_PALBUF[PAL_GLASS * 16 + i] = OBJ_PAL[PAL_GLASS * 16 + i] = g;
        OBJ_PALBASE[PAL_BODY * 16 + i] = OBJ_PALBUF[PAL_BODY * 16 + i] = OBJ_PAL[PAL_BODY * 16 + i] = b;
    }
}

static void compose(void)
{
    struct Part ps[2];
    u32 i, r, c, k, y, x, n;
    const volatile u32 *src;
    volatile u32 *dst;

    for (i = 0; i < N_BLOCKS; i++) {
#ifdef ARIA_MUT_SHIP_HALF_TILES
        if (BLOCKS[i].dst >= T(0, 8))
            continue;
#endif
        for (r = 0; r < BLOCKS[i].h; r++)
            for (c = 0; c < BLOCKS[i].w; c++) {
                src = (const volatile u32 *)(F_GFX + (BLOCKS[i].src - F_TILE0 + r * 32 + c) * 32);
                dst = (volatile u32 *)(OBJ_VRAM + (BLOCKS[i].dst + r * 32 + c) * 32);
                for (k = 0; k < 8; k++)
                    dst[k] = src[k];
            }
    }
    /* The bar at its three widths (Fusion's beam frames 0, 1 and 2), each 32 x 8 around x 0, y 0 of the frame. */
    for (i = 0; i < 3; i++) {
        n = parts(i == 0 ? F_FRAME_BEAM : i == 1 ? F_FRAME_BEAM1 : F_FRAME_BEAM2, ps, 2);
        for (c = 0; c < 4; c++) {
            dst = (volatile u32 *)(OBJ_VRAM + (TB + i * 32 + c) * 32);
            for (y = 0; y < 8; y++) {
                u32 w = 0;
                for (x = 0; x < 8; x++)
                    w |= pick(ps, n, (s32)(c * 8 + x) - 16, (s32)y - 4) << (4 * x);
                dst[y] = w;
            }
        }
    }
    SIG = signature();
    COMPOSED++;
}

static void entry(u32 k, s32 x, s32 y, u32 shape, u32 size, u32 hf, u32 t, u32 pal, u32 prio)
{
    volatile u16 *e = SHADOW_OAM + 4 * k;

    e[0] = (u16)(((u32)y & 0xFF) | shape << 14);
    e[1] = (u16)(((u32)x & 0x1FF) | hf << 12 | size << 14);
    e[2] = (u16)(t | prio << 10 | pal << 12);
}

static void hide(u32 k)
{
    volatile u16 *e = SHADOW_OAM + 4 * k;

    e[0] = 0;
    e[1] = 0x1E0;               /* as Aria leaves an unused entry (samus.c sprites_cleared) */
    e[2] = 0;
}

/* A frame's parts at origin (ox, oy), into entries k.. (each one off the screen hidden). */
static void put(u32 frame, u32 k, u32 max, s32 ox, s32 oy)
{
    struct Part ps[14];
    u32 n = parts(frame, ps, max), i;

    for (i = 0; i < max; i++) {
        const struct Part *p = &ps[i];
        s32 x = ox + (i < n ? p->x : 0), y = oy + (i < n ? p->y : 0);
        if (i >= n || x + p->w <= 0 || x >= 240 || y + p->h <= 0 || y >= 160)
            hide(k + i);
        else
            entry(k + i, x, y, p->shape, p->size, p->hf, ours(p->tile), p->row ? PAL_BODY : PAL_GLASS, PRIO);
    }
}

/* The ship at origin (CX, SHIP_Y), and its beam's bars from the hatch down to `front` (none when front <= the
 * hatch): a bar every 8 px, sliding down a pixel a frame (Fusion's segments move down 8 px and jump back), each bar's
 * width stepping through Fusion's frames 0, 1, 2, 1 (3 frames each). */
static void draw(s32 front)
{
    s32 hatch = SHIP_Y - HATCH, slide = (s32)(FRAMES & 7), y;
    u32 k;

#ifdef ARIA_MUT_SHIP_NO_DRAW
    return;
#endif
    put(F_FRAME_COCKPIT, OAM_COCKPIT, 4, CX, SHIP_Y);
    for (k = 0; k < N_BARS; k++) {
        static const u8 WIDTH[4] = {0, 1, 2, 1};
        y = hatch + slide + 8 * (s32)k;                  /* the bar's rows are the entry's 3-5 */
        if (y + 6 > front || y + 6 > FLOOR || y + 8 <= 0)
            hide(OAM_BEAM + k);
        else
            entry(OAM_BEAM + k, CX - 16, y, 1, 1, 0, TB + 32 * WIDTH[((FRAMES / 3) + k) & 3], PAL_GLASS, PRIO);
    }
    put(F_FRAME_BODY, OAM_BODY, 14, CX, SHIP_Y);
}

static void undraw(void)
{
    u32 k;

    for (k = OAM_FIRST; k < 128; k++)
        hide(k);
}

/* WIN0: the OBJ layer off in the beam's column from `top` to the floor (the hero hidden there); off when top < 0. */
static void window(s32 top)
{
    if (top < 0) {
        if (FLAGS & F_WINDOW) {
            DISPCNT &= (u16)~0x2000u;
            FLAGS &= (u8)~F_WINDOW;
        }
        return;
    }
#ifdef ARIA_MUT_SHIP_NO_LOWER
    return;
#endif
    WIN0H = (u16)((CX - HALF) << 8 | (CX + HALF));
    WIN0V = (u16)((u32)top << 8 | (FLOOR + 1));
    WININ_L = 0x2F;                         /* inside: the backgrounds and the colour effects, no OBJ */
    WINOUT_L = 0x3F;
    DISPCNT |= 0x2000u;
    FLAGS |= F_WINDOW;
}

/* The scenes' hold (Object20Update's way): the player's keys taken, and the pause shut while it lasts. */
static void hold(void)
{
    aria_scene_flags |= 1;
    aria_set_player_input(1, 0);
#ifndef ARIA_MUT_SHIP_PAUSE
    EWRAM_A074 &= (u8)~2u;
#endif
    FLAGS |= F_HELD;
}

static void release(void)
{
    if (!(FLAGS & F_HELD))
        return;
    aria_scene_flags &= ~1u;
    EWRAM_A074 |= 2;                        /* Object20Update's sub_0800C5A8(1): the pause may open again */
    FLAGS &= (u8)~F_HELD;
}

static u32 claim(void)
{
    if (FLAGS & F_CLAIMED)
        return 1;
#ifdef ARIA_TEST_SHIP_NO_CLAIM              /* a measurement's switch (ship_stress.py): the slots not marked */
    return 1;
#endif
    if ((OBJ_USED(8) | OBJ_USED(9) | OBJ_USED(10)) & 1)
        return 0;                           /* Aria holds them: the ship is not drawn (never seen in 05-07) */
    OBJ_USED(8) |= 1;
    OBJ_USED(9) |= 1;
    OBJ_USED(10) |= 1;
    FLAGS |= F_CLAIMED;
    return 1;
}

static void unclaim(void)
{
    if (!(FLAGS & F_CLAIMED))
        return;
    OBJ_USED(8) &= (u8)~1u;
    OBJ_USED(9) &= (u8)~1u;
    OBJ_USED(10) &= (u8)~1u;
    FLAGS &= (u8)~F_CLAIMED;
}

/* Batch 15 (the lead, 2026-11-26: Hammer in 05-07 "with his normal endgame shop option"; granted by the coordinating
 * session, R2-ram.md). Hammer is Aria's own: special object 0x20, scene 26 (his talk, sub_08065DB8, and his shop). He is
 * made once a visit to the room while the ship stands, from a record of our own (no ROM bytes: these are its values)
 * by Aria's own routine, as a room load makes 00-00's: on the ramp left of the ship, his feet at the ramp's height
 * (x 64, y 175: clear of the lift's column x 96-128, the pillar and the barrier at Julius's door, which pushes back
 * from x 36; measured, hammer_probe.py), spawn index 2 (05-07's own records use 0 and 1). Scene 26's create
 * (0x08065CD8) deletes him unless event flags 0x20 (a game's start) and 0x2E (met in 02-05) are set: both are set for
 * that one call and put back at once (only those of them that were clear), so no flag outlives it. His graphics: NPC
 * set 3, by Aria's allocator (slots 6-7 and palette row 11 in 05-07, measured). His stock: pool 2, by the shop's own
 * setup (hammer.s, patch hammer-shop-pool). His talk holds the hero and shuts the pause as Aria's scenes do (his
 * Object20Update: while gEwramData+0x42C bit 0 is set, SetPlayerInput and gEwramData+0xA074 bit 1 cleared).
 * ARIA_MUT_HAMMER_NONE (hammer-garden's breakage): not made. */
struct Record { s16 x, y; u8 index, type, object, flags; u16 var, var2; };
static const struct Record HAMMER = {64, 175, 2, 2, 0x20, 1, 26, 0};
#define EVENT_FLAGS_20_3F (*(volatile u32 *)0x02000340)   /* gEwramData+0x33C, word 1: event flags 0x20-0x3F */
s32 aria_room_record_spawn(const void *record);         /* sub_0800F1FC (symbols.txt) */

static void hammer(void)
{
    u32 set;

    if (FLAGS & F_HAMMER)
        return;
    FLAGS |= F_HAMMER;
#ifdef ARIA_MUT_HAMMER_NONE
    return;
#endif
    set = (1u | 1u << 14) & ~EVENT_FLAGS_20_3F;          /* flags 0x20 and 0x2E, those not set */
    EVENT_FLAGS_20_3F |= set;
    aria_room_record_spawn(&HAMMER);
    EVENT_FLAGS_20_3F &= ~set;
}

/* Lane H of batch 17 (the lead, 2026-11-27: "my first time talking to him killed the garden music and didn't start
 * the Hammer music, the second time talking to him did work though"; m14-ship-garden.md 10). His music is Aria's own:
 * his talk's start (sub_08065DB8, state 1) stops gEwramData+0x254C4's song 0x26 and the room's song (currentSong,
 * gEwramData+0x90) and starts song 0x1E on music player 1; his shop's end (state 3) fades player 1 out
 * (PlaySong(0x1041)) and starts song 0x26 again with currentSong 0: 00-00's own sound (its wind, gEwramData+0x254CC),
 * written into his code for the room he stands in in vanilla. In 05-07 that left the wind where the Floating Garden's
 * music had been, for as long as the hero stayed (VERIFIED, the lead's image: song 9 before his first talk, song 0x26
 * after every talk). So here, once his state 3 has done so (gEwramData+0x254CC = 0x26 and currentSong 0, which nothing
 * else in 05-07 makes), 00-00's sound is stopped (sub_08013F38) and the room's music is chosen again by Aria's own rule
 * (sub_08013960, as a room load and his own meeting scene in 02-05 choose it): vanilla's "the room's sound again after
 * him" for this room. His fade-out on player 1 is left as it is. ARIA_MUT_HAMMER_MUSIC (hammer-music's breakage): not.
 *
 * And his song must hold player 1 (the coordinating session, 2026-11-27: "his song must still start"). Aria's StartSong
 * refuses a song when its player is busy with a header of higher priority, and his song's is 50. In 05-07 Samus's
 * two-track sounds use player 1 at 55-100 on Aria's scale (src/samus/sound.c): VERIFIED, her Screw Attack (Fusion
 * 0x70, 56) still sounding when UP in a spin jump beside him begins his talk: his talk began, the Garden's music
 * stopped, and 0x1E never played (the lead's words exactly); and her bomb's blast (Fusion 0xDE, 66) during his talk
 * took the player from his song for good. So while currentSong is his (his talk and his shop: sub_08013CF0(0x1E) sets
 * it, his state 3 clears it), player 1 is made to hold it: if it holds another song, or his is stopped, the player is
 * stopped (PlaySong(0x1031), MUSIC_PLAYER_STOP(1)) and his song asked for again; on the frame his talk begins (this
 * runs after his update) or the frame a sound took it. Only in 05-07, only for his song. ARIA_MUT_HAMMER_REFUSED
 * (hammer-music's breakage): not. */
#define CUR_SONG     (*(volatile u16 *)0x02000090)  /* gEwramData+0x90: currentSong, the room's music */
#define ROOM_SOUND   (*(volatile u16 *)0x020254CC)  /* gEwramData+0x254CC: a room's own sound in place of music */
#define SOUND_00_00  0x26u                           /* the song his state 3 starts there (00-00's wind) */
#define HIS_SONG     0x1Eu                           /* cvaos MUS_30, his, on music player 1 */
#define PAUSED       0x80000000u                     /* m4a MUSICPLAYER_STATUS_PAUSE: stopped */
void aria_room_sound_stop(void);                     /* sub_08013F38 (symbols.txt) */
s32 aria_room_music(volatile void *unk60);           /* sub_08013960 (symbols.txt) */
void aria_play_song(u32 song);                       /* PlaySong */
extern const u32 aria_mplay_table[];                 /* gMPlayTable: 8 x 12 B, +0 the player's info in RAM */
extern const u32 aria_song_table[];                  /* gSongTable: 8 B a song, +0 its header */

static void hammer_music(void)
{
#ifndef ARIA_MUT_HAMMER_REFUSED
    if (CUR_SONG == HIS_SONG) {
        volatile const u32 *info = (volatile const u32 *)aria_mplay_table[1 * 3];
        if (info[0] != aria_song_table[HIS_SONG * 2] || (info[1] & PAUSED)) {
            aria_play_song(0x1031);
            aria_play_song(HIS_SONG);
        }
    }
#endif
#ifndef ARIA_MUT_HAMMER_MUSIC
    if (ROOM_SOUND == SOUND_00_00 && CUR_SONG == 0) {
        aria_room_sound_stop();
        aria_room_music((volatile void *)0x02000060);  /* &gEwramData->unk_60, as its callers pass it */
    }
#endif
}

static u32 landed(void)
{
    return MAGIC == LANDED || (kernel_world_flags() & KERNEL_WORLD_LANDED);
}

static u32 inside(void)
{
    s32 dx = PLAYER_X - CX;
    return dx >= -TOUCH_DX && dx <= TOUCH_DX && PLAYER_Y >= FLOOR - 5;
}

/* swap.c: the landing's question waits while the ship comes down, lowers the hero or takes him up. */
u32 aria_ship_busy(void)
{
    return PHASE == P_DOWN || PHASE == P_LOWER || PHASE == P_LIFT;
}

/* swap.c: the question is the beam's (the hero in the ship, taken from under it): Cancel is an answer, and the answer
 * does not lift the hold (the beam lowers him first). */
u32 aria_ship_asking(void)
{
    return PHASE == P_ASK;
}

/* The beam's front going down from the hull to the floor: t frames in. */
static s32 lowering(u32 t)
{
    s32 f = SHIP_Y - BELLY + (s32)(t * SPEED);
    return f > FLOOR ? FLOOR : f;
}

/* Every frame of the HP display's draw (doppel.s aria_dg_hud_hook), both heroes. */
void aria_ship_frame(void)
{
    u32 here = aria_cur_sector == ROOM_SECTOR && aria_cur_room == ROOM_ROOM && aria_game_mode == 4;
    s32 front;

    if (KEY == FRAME_COUNTER)               /* once a frame: Samus's HUD draw comes here more than once */
        return;
    KEY = FRAME_COUNTER;
    if (!here) {
        if (FLAGS & (F_INROOM | F_CLAIMED | F_WINDOW | F_HELD)) {
            window(-1);
            unclaim();
            release();
            FLAGS &= (u8)~(F_INROOM | F_INSIDE | F_HAMMER);
            if (PHASE != P_STAND)
                PHASE = MAGIC == LANDED ? P_STAND : P_NONE;
        }
        return;
    }
#ifdef ARIA_MUT_HAMMER_UNHELD
    if (IN_PLAY == 1 && (aria_scene_flags & 1) && LANDING == 0 && !(FLAGS & F_HELD)) {
        aria_scene_flags &= ~1u;            /* hammer_hold's breakage: whatever holds the hero (his lines) let go */
        EWRAM_A074 |= 2;
    }
#endif
    if (FLAGS & F_HAMMER)
        hammer_music();                     /* lane H: the room's music again after his shop */
    if (PHASE == P_NONE && LANDING == L_PENDING && !landed()) {
        PHASE = P_DOWN;                     /* the landing's arrival: the ship comes down */
        TIMER = 0;
        SHIP_Y = 0;
    }
    if (PHASE == P_NONE && landed())
        PHASE = P_STAND;
    if (PHASE == P_NONE || !claim())
        return;
    if (SIG == 0 || SIG != signature())     /* never composed, or the tiles are not ours any more */
        compose();
    colours();
    if (!(FLAGS & F_INROOM)) {              /* just in: a hero who arrives under the hatch has not stood in the beam */
        FLAGS |= F_INROOM;
        FLAGS = inside() ? FLAGS | F_INSIDE : FLAGS & (u8)~F_INSIDE;
        if (PHASE == P_STAND && LANDING == L_PENDING) {
            PHASE = P_LOWER;                /* a swap's re-entry at the ship: the beam lowers the incoming hero */
            TIMER = 0;
        }
    }
    if (PHASE != P_DOWN && landed())
        hammer();                           /* batch 15: Hammer beside the standing ship, once a visit */
    if (PHASE == P_DOWN) {
        s32 t = TIMER++;
        SHIP_Y = (s16)((REST_Y * (t * (2 * T_DOWN - t))) / (T_DOWN * T_DOWN));
        hold();
        window(SHIP_Y - BELLY > FLOOR - 56 ? SHIP_Y - BELLY : FLOOR - 56);  /* the hero hidden, under the hull */
        draw(-1);
        if (TIMER >= T_DOWN) {
            PHASE = P_LOWER;
            TIMER = 0;
        }
        return;
    }
    SHIP_Y = REST_Y;
    if (PHASE == P_LOWER) {
        front = lowering(TIMER);
        TIMER++;
        hold();
        window(front);
        draw(front);
        if (front >= FLOOR) {
            window(-1);
            draw(-1);
            PHASE = P_STAND;
            TIMER = 0;
            FLAGS |= F_INSIDE;
            release();                      /* the landing's question holds him again when it opens */
#ifndef ARIA_MUT_SHIP_FORGET                /* ship-swap's breakage: nothing kept, so a swap's re-entry lands again */
            MAGIC = LANDED;                 /* (last: the world row's write goes to the save chip) */
#ifndef ARIA_MUT_SHIP_NO_BIT                /* ship-save's and ship-swap's breakage: the RAM mark only, never the bit */
            if ((kernel_world_flags() & (KERNEL_WORLD_FLOWN | KERNEL_WORLD_LANDED)) != (KERNEL_WORLD_FLOWN | KERNEL_WORLD_LANDED))
                kernel_world_set(KERNEL_ENGINE_ARIA, KERNEL_WORLD_FLOWN | KERNEL_WORLD_LANDED);
#endif
#endif
        }
        return;
    }
    if (PHASE == P_LIFT) {
        u32 t = TIMER++;
        hold();
        if (t < T_LOCK) {                   /* locked in the beam */
            draw(FLOOR);
            return;
        }
        front = FLOOR - (s32)((t - T_LOCK) * SPEED);    /* taken up: the beam and the hero gone below this line */
        if (front <= SHIP_Y - BELLY) {
            window(SHIP_Y - BELLY);
            draw(-1);
            aria_ship_refill();             /* in the ship: both heroes refilled, then asked */
            LFADE = 0;
            LANDING = L_PENDING;
            PHASE = P_ASK;
            return;
        }
        window(front);
        draw(FLOOR);
        return;
    }
    if (PHASE == P_ASK) {                   /* in the ship, asked (swap.c); Save and Cancel end it: lowered again */
        hold();
        window(SHIP_Y - BELLY);
        draw(-1);
        if (LANDING == 0) {
            PHASE = P_LOWER;
            TIMER = 0;
        }
        return;
    }
    /* Standing. The beam takes whoever stands under the hatch (from outside it) for T_STILL frames, coming down to him
     * meanwhile (GunshipIdle spawns its segments as he stands). */
    if (LANDING != 0) {
        draw(-1);
        if (LANDING == L_PENDING)
            hold();                         /* until the question opens (swap.c, L_WAIT frames) */
        return;
    }
#ifndef ARIA_MUT_SHIP_NO_TALK_HOLD
    /* Hammer's box (the lead, 2026-11-27, twice: "Soma needs to be locked and uncontrollable during this dialogue
     * interaction"). His talk holds the hero as every talking scene does: it sets gEwramData+0x42C bit 0 once, at its
     * start, and Object20Update holds while that bit stays set (SetPlayerInput, the pause shut). But once Graham's flag
     * opens Julius's door (event flag 0x210, gEwramData+0x37E bit 0: a seed's 05-07 after Graham), Aria's barrier there
     * (object 0x06, Object06Update's state 2) clears bits 0 and 8 on every frame after its own 48 (VERIFIED, the
     * tracer's store watch on the lead's image: vanilla 0x0804EFBC every frame), so his hold lasted one frame: the hero
     * walked and attacked under his box and START paused. So while his box is up (bit 5, which his box's opening sets
     * with bit 0 and its close clears with it, sub_08067934 and sub_08067898) the hold is put back here every frame, as
     * Object20Update would make it. ARIA_MUT_SHIP_NO_TALK_HOLD (hammer_hold's breakage): not. */
    if (IN_PLAY == 1 && (aria_scene_flags & 0x20)) {
        hold();
        draw(-1);
        return;
    }
#endif
    release();                              /* the question answered (or his box closed): this code's hold ends */
    if (IN_PLAY != 1 || (aria_scene_flags & 1) || !inside()) {
        if (!inside())
            FLAGS &= (u8)~F_INSIDE;
        TIMER = 0;
        draw(-1);
        return;
    }
    if (FLAGS & F_INSIDE) {
        draw(-1);
        return;
    }
#ifdef ARIA_MUT_SHIP_NO_TOUCH
    draw(-1);
    return;
#endif
    TIMER++;
    draw(SHIP_Y - HATCH + (FLOOR - SHIP_Y + HATCH) * (s32)TIMER / T_STILL);
    if (TIMER >= T_STILL) {
        TOUCHES++;
        TIMER = 0;
        PHASE = P_LIFT;
        hold();
    }
}

#endif
