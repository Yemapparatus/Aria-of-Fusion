/* Lane X2 (the lead, 2026-11-26, "the ship's landing before Julius"; docs/design/m14-ship-garden.md): Samus's ship in
 * the castle. "The ship comes down, lands, lowers the hero, and then remains there as a Save/recharge room,
 * functioning the same way it did on the Station."
 *
 * Where: 05-07, the Floating Garden's room before Julius, where the flight after the Omega arrives (crossings/aria.json
 * ship-landing, layout.json ship.landing_arrival). Built into every image with AOF_SHIP_DEPART (and the save layer and
 * the hero units, as the landing's question is).
 *
 * The picture: Fusion's gunship at rest (its cockpit over its body; the beam that lowers the hero), composed at half
 * size (96 x 52) from the image's own Fusion half (the data stays where Fusion keeps it: the addresses below, the same
 * on vanilla and the MARS bases, VERIFIED by tools/ship_gfx.py, which composes the same picture for the checks) into
 * the OBJ tiles and palette rows granted in R2-ram.md: OBJ slots 8 and 9 (tiles 0x200-0x20F and 0x280-0x28F with the
 * rows below: the left halves of OBJ rows 16-23), palette rows 12 (Fusion's row 8: the cockpit's glass, the beam) and
 * 13 (row 9: the body). The cockpit's glass is a 32 x 32 layer over the body, so every pixel keeps its own colour.
 * Composed again whenever the tiles or the palette are not ours (a room load, the pause screen).
 *   tiles, 2D, from 0x200: the body's 12 x 7 tiles at columns 0-11, rows 0-6; the glass's 4 x 4 at columns 12-15,
 *   rows 0-3 (the body's columns 4-7, rows 1-4); the beam's 2 x 1 at columns 12-13, row 4.
 * The slots are marked in use in Aria's OBJ slot table (0x02012FF0) while the ship is drawn, and only in 05-07.
 *
 * The landing: on the landing's arrival only (aria_swap_state +5 L_PENDING the first time: ship_state's mark not yet
 * set), the ship comes down from above the screen (T_DOWN frames), then its beam goes down to the floor (T_LOWER) and
 * the hero, held all along, shows from the top down as the beam passes him (a window, WIN0, keeps the OBJ layer off
 * around him until then: one rule for both heroes, whoever draws them). Then the mark is set, the world's "flown" bit
 * too (KERNEL_WORLD_FLOWN, lane GF's, set at the flight: set here as well, so a save made here holds it), and the
 * landing's question follows (swap.c aria_landing_frame waits for aria_ship_busy).
 * Afterwards: the ship stands in 05-07 whenever the mark or "flown" is set (a Continue from its save, the way back
 * from Julius's room, a swap's re-entry). Touching it (walking under its hatch, from outside it) refills both heroes
 * (crossing.c aria_ship_refill) and asks the landing's question again: Stay saves there (aria_landing_commit, the
 * kernel's commit), Swap brings the other hero in (aria_landing_swap). No flight: the station is gone by then.
 *
 * RAM (aria_ship_state, 16 B, 0x0203F2A8-0x0203F2B7, R2-ram.md): +0 u16 the mark (LANDED), +2 phase, +3 timer,
 * +4 flags, +5 the frame's key, +6 s16 the ship's feet (screen y), +8 u16 compositions, +A u16 touches,
 * +C u32 the signature of what was composed (a palette word and a tile word read back).
 * Breakages (tools/emu_checks/ship_garden.py): ARIA_MUT_SHIP_NO_DRAW (nothing drawn), ARIA_MUT_SHIP_NO_LOWER (the
 * hero shown while the ship comes down), ARIA_MUT_SHIP_NO_TOUCH (touching it does nothing), and crossing.c's
 * ARIA_MUT_SHIP_NO_REFILL. */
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
enum { P_NONE = 0, P_DOWN = 1, P_LOWER = 2, P_STAND = 3 };
#define F_CLAIMED 0x01                  /* slots 8 and 9 marked in use by this code */
#define F_INROOM  0x02                  /* in 05-07 the frame before */
#define F_INSIDE  0x04                  /* the hero under the hatch the frame before */
#define F_WINDOW  0x08                  /* WIN0 on */
#define F_HAMMER  0x10                  /* batch 15: Hammer made in this visit to the room (hammer()) */
#define L_PENDING 1
/* "The ship has landed in the castle" is kernel.h's KERNEL_WORLD_LANDED, the save's world row bit 4 (granted by the
 * coordinating session, 2026-11-26): it outlasts Aria's boots (a swap's re-entry, a death's restore, a Continue each
 * zero aria_ship_state). Without a world row (an image without --one-pool) only the RAM mark keeps it, for one boot. */

#define FRAME_COUNTER (*(volatile u8 *)0x02000000)
#define IN_PLAY       (*(volatile u8 *)0x02000064)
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

/* Fusion's data (vanilla Fusion addresses; the image's Fusion half keeps them; the same on the MARS bases). */
#define F_GFX           0x082F159Cu     /* the gunship's sprite graphics: 6 rows of the 2D sheet from tile 512 */
#define F_PAL           0x082F459Cu     /* its palette, row 0 drawn as OBJ row 8, row 1 as 9 */
#define F_FRAME_BODY    0x082F465Cu     /* GunshipBody_AI's frame: 14 parts, palette 9 */
#define F_FRAME_COCKPIT 0x082F46B2u     /* Gunship_Init's frame: 4 parts, palettes 8 and 9 */
#define F_FRAME_BEAM    0x082F46CCu     /* GunshipBeam_Init's frame: 1 part, palette 8 */
#define F_TILE0 512
#define F_PAL0  8

#define ROOM_SECTOR 5
#define ROOM_ROOM   7
#define CX     160                      /* the ship's centre, screen x: the landing's own x (its hatch over him) */
#define FLOOR  144                      /* its feet, screen y (the hero's feet stand at 143) */
#define SW     96
#define SH     52
#define T_DOWN  72
#define T_LOWER 24
#define BELLY  (FLOOR - 20)             /* the hull's underside at the hatch: where the beam leaves the ship */
#define T0     0x200                    /* tiles */
#define PAL_GLASS 12
#define PAL_BODY  13
#define OAM_FIRST 124                   /* its four entries in Aria's shadow OAM */
#define TOUCH_DX 10

struct Part { s32 x, y, w, h; u32 hf, vf, tile, row; };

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
        p[i].w = SIZES[shape][size][0];
        p[i].h = SIZES[shape][size][1];
        p[i].hf = (a1 >> 12) & 1;
        p[i].vf = (a1 >> 13) & 1;
        p[i].tile = a2 & 0x3FF;
        p[i].row = (a2 >> 12) - F_PAL0;
    }
    return n;
}

/* The colour index of the first part (in the list's order: Fusion draws a frame's first part on top) covering source
 * point (sx, sy), if that part is of palette row `row`; 0 otherwise (outside every part, transparent, or another
 * row's pixel on top). */
static u32 pick(const struct Part *ps, u32 n, s32 sx, s32 sy, u32 row)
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
        if (!c)
            continue;
        return p->row == row ? c : 0;
    }
    return 0;
}

/* One 8 x 8 tile of the half-size picture: source origin (ox, oy) (the picture's pixel (0, 0) is source (ox, oy)),
 * picture tile (tc, tr), its pixels of palette row `row`, into OBJ tile `dst`; rows at or past `rows` are empty. */
static void tile(const struct Part *ps, u32 n, s32 ox, s32 oy, u32 tc, u32 tr, u32 row, u32 dst, u32 rows)
{
    volatile u32 *out = (volatile u32 *)(OBJ_VRAM + dst * 32);
    u32 y, x;

    for (y = 0; y < 8; y++) {
        u32 w = 0, py = tr * 8 + y;
        if (py < rows)
            for (x = 0; x < 8; x++)
                w |= pick(ps, n, ox + 2 * (s32)(tc * 8 + x), oy + 2 * (s32)py, row) << (4 * x);
        out[y] = w;
    }
}

/* Two words of what was composed (a body tile's, the glass's), read back: they change when Aria has used the tiles. */
static u32 signature(void)
{
    return *(volatile u32 *)(OBJ_VRAM + (T0 + 4 * 32 + 5) * 32 + 12)
        ^ (*(volatile u32 *)(OBJ_VRAM + (T0 + 1 * 32 + 13) * 32 + 16) << 1);
}

/* Its two palette rows, every frame it is drawn, into Aria's base copy (from which Aria makes the frame's rows, faded
 * with the room when it fades) and, for this frame, its made copy and the hardware. Measured: rows written only to
 * the made copy and the hardware were black above the line the hook ran at. */
static void colours(void)
{
    u32 i;

    for (i = 0; i < 16; i++) {
        u16 g = (u16)h16(F_PAL + 2 * i), b = (u16)h16(F_PAL + 32 + 2 * i);
        OBJ_PALBASE[PAL_GLASS * 16 + i] = OBJ_PALBUF[PAL_GLASS * 16 + i] = OBJ_PAL[PAL_GLASS * 16 + i] = g;
        OBJ_PALBASE[PAL_BODY * 16 + i] = OBJ_PALBUF[PAL_BODY * 16 + i] = OBJ_PAL[PAL_BODY * 16 + i] = b;
    }
}

static void compose(void)
{
    struct Part ps[20];
    u32 n, i, tc, tr;

    n = parts(F_FRAME_COCKPIT, ps, 20);
    n += parts(F_FRAME_BODY, ps + n, 20 - n);
    for (tr = 0; tr < 7; tr++)
        for (tc = 0; tc < 12; tc++)
            tile(ps, n, -96, -104, tc, tr, 1, T0 + tr * 32 + tc, SH);
    for (tr = 0; tr < 4; tr++)
        for (tc = 0; tc < 4; tc++)
            tile(ps, n, -96, -104, 4 + tc, 1 + tr, 0, T0 + tr * 32 + 12 + tc, SH);
    n = parts(F_FRAME_BEAM, ps, 2);
    for (tc = 0; tc < 2; tc++)
        tile(ps, n, -16, -4, tc, 0, 0, T0 + 4 * 32 + 12 + tc, 4);
    (void)i;
    SIG = signature();
    COMPOSED++;
}

static void oam(u32 k, s32 x, s32 y, u32 shape, u32 size, u32 t, u32 pal)
{
    volatile u16 *e = SHADOW_OAM + 4 * (OAM_FIRST + k);

    e[0] = (u16)(((u32)y & 0xFF) | shape << 14);
    e[1] = (u16)(((u32)x & 0x1FF) | size << 14);
    e[2] = (u16)(t | 1u << 10 | pal << 12);  /* priority 1: in front of the hero (2), so the hull covers him under it */
}

static void hide(u32 k)
{
    volatile u16 *e = SHADOW_OAM + 4 * (OAM_FIRST + k);

    e[0] = 0;
    e[1] = 0x1E0;               /* as Aria leaves an unused entry (samus.c sprites_cleared) */
    e[2] = 0;
}

static void draw(s32 beam)
{
    s32 left = CX - SW / 2, top = SHIP_Y - SH;

#ifdef ARIA_MUT_SHIP_NO_DRAW
    return;
#endif
    if (top < -64 || top >= 160) {
        hide(0); hide(1); hide(2);
    } else {
        oam(0, left + 32, top + 8, 0, 2, T0 + 12, PAL_GLASS);       /* the glass, 32 x 32, over the body */
        oam(1, left, top, 0, 3, T0, PAL_BODY);                       /* the body: 64 x 64 */
        oam(2, left + 64, top, 2, 3, T0 + 8, PAL_BODY);              /* and 32 x 64 */
    }
    if (beam >= 0)
        oam(3, CX - 8, beam, 1, 0, T0 + 4 * 32 + 12, PAL_GLASS);   /* the beam, 16 x 8 (its top 4 rows) */
    else
        hide(3);
}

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
    WIN0H = (u16)((CX - 10) << 8 | (CX + 10));
    WIN0V = (u16)((u32)top << 8 | (FLOOR + 1));
    WININ_L = 0x2F;                         /* inside: the backgrounds and the colour effects, no OBJ */
    WINOUT_L = 0x3F;
    DISPCNT |= 0x2000u;
    FLAGS |= F_WINDOW;
}

static void hold(void)
{
    aria_scene_flags |= 1;
    aria_set_player_input(1, 0);
}

static u32 claim(void)
{
    if (FLAGS & F_CLAIMED)
        return 1;
#ifdef ARIA_TEST_SHIP_NO_CLAIM              /* a measurement's switch (ship_stress.py): the slots not marked */
    return 1;
#endif
    if ((OBJ_USED(8) | OBJ_USED(9)) & 1)
        return 0;                           /* Aria holds them: the ship is not drawn (never seen in 05-07) */
    OBJ_USED(8) |= 1;
    OBJ_USED(9) |= 1;
    FLAGS |= F_CLAIMED;
    return 1;
}

static void unclaim(void)
{
    if (!(FLAGS & F_CLAIMED))
        return;
    OBJ_USED(8) &= (u8)~1u;
    OBJ_USED(9) &= (u8)~1u;
    FLAGS &= (u8)~F_CLAIMED;
}

/* Batch 15 (the lead, 2026-11-26: Hammer in 05-07 "with his normal endgame shop option"; granted by the coordinating
 * session, R2-ram.md). Hammer is Aria's own: special object 0x20, scene 26 (his talk, sub_08065DB8, and his shop). He is
 * made once a visit to the room while the ship stands, from a record of our own (no ROM bytes: these are its values)
 * by Aria's own routine, as a room load makes 00-00's: on the ramp left of the ship, his feet at the ramp's height
 * (x 64, y 175: clear of the ship from x 112, the lift's column x 96-128, the pillar and the barrier at Julius's door,
 * which pushes back from x 36; measured, hammer_probe.py), spawn index 2 (05-07's own records use 0 and 1). Scene 26's
 * create (0x08065CD8) deletes him unless event flags 0x20 (a game's start) and 0x2E (met in 02-05) are set: both are
 * set for that one call and put back at once (only those of them that were clear), so no flag outlives it. His
 * graphics: NPC set 3, by Aria's allocator (slots 6-7 and palette row 11 in 05-07, measured). His stock: pool 2, by
 * the shop's own setup (hammer.s, patch hammer-shop-pool). ARIA_MUT_HAMMER_NONE (hammer-garden's breakage): not made. */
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

static u32 landed(void)
{
    return MAGIC == LANDED || (kernel_world_flags() & KERNEL_WORLD_LANDED);
}

static u32 inside(void)
{
    s32 dx = PLAYER_X - CX;
    return dx >= -TOUCH_DX && dx <= TOUCH_DX && PLAYER_Y >= FLOOR - 5;
}

/* swap.c: the landing's question waits while the ship comes down and lowers the hero. */
u32 aria_ship_busy(void)
{
    return PHASE == P_DOWN || PHASE == P_LOWER;
}

/* Every frame of the HP display's draw (doppel.s aria_dg_hud_hook), both heroes. */
void aria_ship_frame(void)
{
    u32 here = aria_cur_sector == ROOM_SECTOR && aria_cur_room == ROOM_ROOM && aria_game_mode == 4;
    u32 standing;

    if (KEY == FRAME_COUNTER)               /* once a frame: Samus's HUD draw comes here more than once */
        return;
    KEY = FRAME_COUNTER;
    if (!here) {
        if (FLAGS & (F_INROOM | F_CLAIMED | F_WINDOW)) {
            window(-1);
            unclaim();
            FLAGS &= (u8)~(F_INROOM | F_INSIDE | F_HAMMER);
            if (PHASE != P_STAND)
                PHASE = MAGIC == LANDED ? P_STAND : P_NONE;
        }
        return;
    }
    if (PHASE == P_NONE && LANDING == L_PENDING && !landed()) {
        PHASE = P_DOWN;                     /* the landing's arrival: the ship comes down */
        TIMER = 0;
    }
    standing = landed();
    if (PHASE == P_NONE && standing)
        PHASE = P_STAND;
    if (PHASE == P_NONE || !claim())
        return;
    if (SIG == 0 || SIG != signature())     /* never composed, or the tiles are not ours any more */
        compose();
    colours();
    if (!(FLAGS & F_INROOM)) {              /* just in: a hero who arrives under the hatch has not touched it */
        FLAGS |= F_INROOM;
        FLAGS = inside() ? FLAGS | F_INSIDE : FLAGS & (u8)~F_INSIDE;
    }
    if (PHASE == P_DOWN) {
        s32 t = TIMER++;
        SHIP_Y = (s16)(-4 + (FLOOR + 4) * (t * (2 * T_DOWN - t)) / (T_DOWN * T_DOWN));
        hold();
        window(SHIP_Y - 20 > FLOOR - 36 ? SHIP_Y - 20 : FLOOR - 36);  /* the hero, below the hull once it is over him */
        draw(-1);
        if (TIMER >= T_DOWN) {
            SHIP_Y = FLOOR;
            PHASE = P_LOWER;
            TIMER = 0;
        }
        return;
    }
    SHIP_Y = FLOOR;
    if (PHASE == P_LOWER) {
        s32 front = BELLY + (FLOOR - BELLY) * TIMER / T_LOWER;
        TIMER++;
        hold();
        window(front);
        draw(front - 4);
        if (TIMER >= T_LOWER) {
            window(-1);
            draw(-1);
            PHASE = P_STAND;
            FLAGS |= F_INSIDE;
            aria_scene_flags &= ~1u;        /* the landing's question holds him again when it opens */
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
    draw(-1);
    hammer();                               /* batch 15: Hammer beside the standing ship, once a visit */
    /* Standing: touching it (under the hatch, from outside) refills both heroes and asks the landing's question. */
    if (LANDING != 0) {
        if (LANDING == L_PENDING)
            hold();                         /* until the question opens (swap.c, L_WAIT frames) */
        return;
    }
    if (IN_PLAY != 1 || (aria_scene_flags & 1))
        return;
    if (!inside()) {
        FLAGS &= (u8)~F_INSIDE;
        return;
    }
    if (FLAGS & F_INSIDE)
        return;
    FLAGS |= F_INSIDE;
#ifdef ARIA_MUT_SHIP_NO_TOUCH
    return;
#endif
    TOUCHES++;
    aria_ship_refill();
    LFADE = 0;
    LANDING = L_PENDING;
    hold();
}

#endif
