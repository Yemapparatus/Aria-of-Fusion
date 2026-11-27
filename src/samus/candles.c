/* The Samus unit: her weapons break what Soma's break in the castle (docs/design/m5-samus-castle.md 4 and
 * docs/design/m5-samus-walls.md; the lead's decision of 2026-11-12, "Yes, she breaks them", and the second play
 * report: "Soul canisters and candles can't be broken"). Candles and breakable walls first (2026-11-12 and
 * 2026-11-13), then, on the lead's third and fourth reports of 2026-11-13, the Top Floor's large candles
 * (special object 14), the castle's wall torches (object 15) and soul canisters (a pickup, gated on its own update:
 * sm_canister_hit below).
 * One call from her update after her hit pass (samus.c, after weapons.c sw_hit_pass), after her swap: Aria's RAM is
 * live, hers is in her swap buffer. Built from the draft of the repair pass (tools/spikes/samus-castle/candles_draft.c).
 *
 * How Aria breaks a candle (cvaos asm/code/code_08040A38.s, read; call targets decoded from the vanilla ROM):
 *   - a candle is a room entity whose update is cvaos sub_08045EE0. In its state 0 it tests itself against the
 *     player's attacks with sub_08045F9C, which asks sub_080421AC for overlaps with Soma's weapon entity (EWRAM
 *     0x0201311C) and with his soul projectiles (the list at 0x02013124), never with his body. A candle has HP 0 and
 *     no hit handler (+0x80), which is why the unit's enemy hit step never touched one;
 *   - on a hit sub_08045F9C makes the drop, by the candle's kind (+0x36) and value (+0x32), at its screen position:
 *     kind 0 a heart (sub_08043C10(x, y, value, 0)), but money instead (sub_08043F70(x, y, value + Rand & 1)) when
 *     the MP word equals the max MP word; kind 1 money (sub_08043F70(x, y, value)); kind 2 an item
 *     (sub_08044054(x, y, 2, value, 0)); in Julius mode every kind is a heart of value 0;
 *   - then sub_08045EE0 plays sound 0xA2, hides the candle (+0x58 |= 0x20), sets its timer (+0x0D = 40) and moves it
 *     to state 1, in which its own update draws the flame and removes it after 40 frames.
 * Her weapons cannot be put through sub_080421AC (they are not Aria entities, and a stand-in weapon entity would also
 * reach every enemy's own test), so this file does what sub_08045F9C and sub_08045EE0 do after a hit, with Aria's own
 * routines, for a candle her weapon reaches. Aria's own update then runs the flame, and the drop is Aria's own
 * pickup: a heart raises the MP word, which is her missile count (life.c), money goes into Soma's block, an item into
 * his inventory (the pickup Reading of 2026-11-11).
 *
 * What reaches a candle, as her hit pass decides for an enemy (weapons.c): a beam shot, charged shot, missile or
 * diffusion flake by its point, the flare 16 px each way, a bomb on the frame it goes off 16 px each way, the power
 * bomb's blast box, her body in a damaging pose (Screw Attack, shinespark, Speed Booster). The candle's box is its own
 * hitbox (the entry of Aria's hitbox table 0x03001A58 that its +0x73 names: x, y offsets and width, height at +4,
 * measured -6, -12, 12, 20 on the candle of 00-03). A shot goes on through a candle (Soma's thrown souls do too).
 *
 * RAM (m5): EWRAM 0x0203F7A0-0x0203F7AF (the unit's free area between life.c's block and the Aria unit's hook word;
 * docs/design/m3-heroes.md section 6): +0 u8 test switches (bit0: she breaks no candle, bit1 no wall), +2 u16 the
 * weapon type of the last candle break (0x100 | pose for contact, 0x200 the blast),
 * +4 u32 candles broken, +8 u8 the last candle's slot, +9 u8 the last drop (0 heart, 1 money, 2 item, 3 money for a
 * heart at full MP). Zero at every boot of Aria (its start-up clears EWRAM). */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef signed char s8;
typedef signed short s16;
typedef int s32;

#include "iwram.h"
#define SAMUS_BUF      0x02035800u
#define SB(a)          (SAMUS_BUF + ((a) - 0x03000000u))
#define F8(a)          (*(volatile u8 *)(a))
#define F16(a)         (*(volatile u16 *)(a))
#define CAM_X          (*(volatile u16 *)0x0200A09Au)
#define CAM_Y          (*(volatile u16 *)0x0200A09Eu)
#define X_OFF          64
#define gSamusData     0x03001244u
#define WPN            0x0203DD00u      /* weapons.c: +0 blast phase, +1 axis, +4/+6 blast x, y (room px) */
#define CAN            0x0203F7A0u
#define C8(o)          (*(volatile u8 *)(CAN + (o)))
#define C16(o)         (*(volatile u16 *)(CAN + (o)))
#define C32(o)         (*(volatile u32 *)(CAN + (o)))
/* m5 (2026-11-13, the lead's fourth report): EWRAM 0x0203F7D8-0x0203F7DF, the free run between the water block and
 * the Aria unit's hook word (docs/design/m3-heroes.md section 6): +0 u32 the sources that have already taken HP from
 * the wall whose slot is at +4 (bits 0-15 her projectile slots, 16 the blast, 17 her body), +4 u8 that slot,
 * +5 u8 canisters broken, +6 u8 large candles and torches broken. */
#define BRK            0x0203F7D8u
#define B8(o)          (*(volatile u8 *)(BRK + (o)))
#define B32(o)         (*(volatile u32 *)(BRK + (o)))
#define SRC_BLAST      16u
#define SRC_BODY       17u
#define WALL_MARGIN    10              /* px a wall gives a shot's point: one frame's flight (her beam is 6 px) */
#define VIS            0x0203F400u
#define VIS8(o)        (*(volatile u8 *)(VIS + 0x1C0 + (o)))
#define PLAYER         ((u8 *)0x020004E4u)
#define ARIA_MP        (*(volatile s16 *)0x0201327Cu)
#define ARIA_MAXMP     (*(volatile u16 *)0x02013280u)
#define ARIA_JULIUS    (*(volatile u8 *)0x02013266u)
#define HITBOXES       0x03001A58u

extern void sm_aria_candle_update(u8 *e);                       /* cvaos sub_08045EE0: a candle's update */
extern void sm_aria_drop_heart(s32 x, s32 y, s32 v, u32 z);     /* cvaos sub_08043C10 */
extern void sm_aria_drop_money(s32 x, s32 y, s32 v);            /* cvaos sub_08043F70 */
extern void sm_aria_drop_item(s32 x, s32 y, u32 k, s32 v, u32 z); /* cvaos sub_08044054 */
extern u32 sm_aria_rand(void);                                  /* cvaos RandomNumberGenerator */
extern void sm_aria_play_song(u32 id);                          /* cvaos PlaySong */
extern void sm_aria_wall_update(u8 *e);                         /* a breakable wall's update (special object 8) */
extern void sm_aria_wall_break_effect(u8 *e, u32 z);            /* 0x0804FA88, from its update's break path */
extern void sm_aria_wall_open(u8 *e);                           /* 0x0804FE20 */
extern s32 sm_aria_entity_x(u8 *e);                             /* 0x08002188 */
extern s32 sm_aria_entity_y(u8 *e);                             /* 0x080021A8 */
extern s32 sm_aria_map_square(s32 x, s32 y, u32 kind);          /* 0x08012154 */
extern void sm_aria_map_mark(s32 square);                       /* 0x08012048 */
extern u32 sm_aria_wall_flags_ptr[];                            /* 0x084F0B14 -> the block holding the bits */
extern void sm_aria_bigcandle_update(u8 *e);                    /* special object 14: a large candle (Top Floor) */
extern void sm_aria_bigcandle_debris(u8 *e);                    /* 0x08050A3C: the pieces it breaks into */
extern const u8 sm_aria_bigcandle_drops[];                      /* 0x08526370: 4 B by its +0x32, kind then value */
extern void sm_aria_torch_update(u8 *e);                        /* special object 15: a wall torch */
extern u8 *sm_aria_drop_soul(s32 x, s32 y, u32 kind, s32 v, u32 z);  /* 0x0804459C: the soul a canister holds */
#ifdef SM_PICKUPS
extern u8 *sm_pk_from_canister(u8 *can);                       /* pickups.c */
#endif
extern u8 *sm_aria_entity_new(u32 first, u32 last, void *update);    /* 0x08000DA0: a free slot of the pool */
extern void sm_aria_load_gfx(void *descriptor);                 /* 0x0803AFB8 */
extern u32 sm_aria_wall_hit_gfx_lit[];                          /* the wall update's pool words, read at run time: */
extern u32 sm_aria_wall_hit_update_lit[];                       /* the debris descriptor, and its own update */
extern void sm_animate(u8 *e);                                  /* cvaos 0x0803F17C: the sprite animation step */
extern void sm_update(u8 *e);                                   /* her player update (samus.c) */

typedef void (*entity_fn)(u8 *e);

/* She is the player: the player slot runs her update and her record has been applied (life.c her_plays). Read from
 * Aria's own entity loop (the canister gate), where her update may not be the one running. */
static int her_plays(void)
{
    return *(entity_fn *)PLAYER == (entity_fn)sm_update && VIS8(4);
}

/* The drop sub_08045F9C makes once something has reached a candle: by the kind and value its caller passes, at the
 * candle's own position with that caller's y offset (0 for a candle and a torch, -20 for a large candle). Returns
 * the drop for the record (0 heart, 1 money, 2 item, 3 money for a heart at full MP). */
static u32 candle_drop(u8 *e, s32 dy, u32 kind, s32 v)
{
    s32 x = *(volatile s16 *)(e + 0x42), y = *(volatile s16 *)(e + 0x46) + dy;
    u32 drop = kind;
    if (ARIA_JULIUS && kind) {
        kind = 0;
        v = 0;
    }
    if (kind == 0) {
        if (ARIA_MP != (s16)ARIA_MAXMP || ARIA_JULIUS)
            sm_aria_drop_heart(x, y, v, 0);
        else {
            sm_aria_drop_money(x, y, v + (s32)(sm_aria_rand() & 1));
            drop = 3;
        }
    } else if (kind == 1)
        sm_aria_drop_money(x, y, v);
    else if (kind == 2)
        sm_aria_drop_item(x, y, 2, v, 0);
    return drop;
}

/* The tail every candle-like break shares (sub_08045EE0 and the updates of objects 14 and 15 do the same four
 * things after the drop): the sound, the body hidden, the flame's timer and state 1, in which its own update runs
 * the flame out and removes it. */
static void candle_like_break(u8 *e, u32 slot, u32 by, u32 drop)
{
    sm_aria_play_song(0xA2);
    e[0x58] |= 0x20;
    e[0x0D] = 0x28;
    e[0x0A]++;
    C16(2) = (u16)by;
    C32(4)++;
    C8(8) = (u8)slot;
    C8(9) = (u8)drop;
}

/* What sub_08045F9C and sub_08045EE0 do once a candle is hit (above). */
static void candle_break(u8 *e, u32 slot, u32 by)
{
    candle_like_break(e, slot, by, candle_drop(e, 0, e[0x36], *(volatile s16 *)(e + 0x32)));
}

/* The Top Floor's large candles (special object 14, update cvaos 0x08050CC0) and the castle's wall torches
 * (object 15, 0x08050E3C), the lead's third and fourth reports ("larger candle types in Top Floor", "flames in
 * merman room by canister still not breakable"). Read from the ROM: in state 0 each asks the same drop routine
 * sub_08045F9C a candle does (the overlap mask 0x1E, so her weapons cannot go through it either), a large candle
 * with the kind and value its +0x32 names in the table at 0x08526370 and the offset -20, a torch with the low byte
 * of its +0x30 and its +0x32 at offset 0; then a large candle breaks into pieces (0x08050A3C) and both end as a
 * candle does. Measured in 09-10 (five large candles in a row, hitbox -8, -48, 16 x 48 px) and in 00-05 (two
 * torches, the lead's room). */
static void big_candle_break(u8 *e, u32 slot, u32 by)
{
    const u8 *d = sm_aria_bigcandle_drops + ((u32)*(volatile s16 *)(e + 0x32) << 2);
    u32 drop = candle_drop(e, -20, d[0], d[1]);
    sm_aria_bigcandle_debris(e);
    candle_like_break(e, slot, by, drop);
    B8(6)++;
}

static void torch_break(u8 *e, u32 slot, u32 by)
{
    candle_like_break(e, slot, by, candle_drop(e, 0, (u8)*(volatile s16 *)(e + 0x30),
                                               *(volatile s16 *)(e + 0x32)));
    B8(6)++;
}

/* Does the box (x0..x1, y0..y1, room px) of anything of hers reach the box given? */
static u32 reaches(s32 cx0, s32 cy0, s32 cx1, s32 cy1, s32 x0, s32 y0, s32 x1, s32 y1)
{
    return !(x1 < cx0 || x0 > cx1 || y1 < cy0 || y0 > cy1);
}

/* Her shots that could break something this frame, one bit each by their slot (a laid power bomb breaks nothing: its
 * blast does). Zero with no blast and no damaging pose means nothing of hers can break anything, and the room's
 * slots are not walked at all (m5, the castle's slow motion, m5-samus-speed.md 8). The mask is also what tells a
 * wall that a shot it has already counted is gone, so the slot may count again (wall_hit). */
static u32 live_shots(void)
{
    u32 i, m = 0;
    for (i = 0; i < 16; i++) {
        volatile u8 *pr = (volatile u8 *)(SAMUS_BUF + 0x960 + i * 0x20);
        if ((pr[0] & 1) && pr[0x0F] != 17)
            m |= 1u << i;
    }
    return m;
}

/* Everything of hers that reaches the box, one bit each by its source (her 16 projectile slots, SRC_BLAST,
 * SRC_BODY), with `margin` px added to each shot's point. A wall takes its HP by this (sm_breakables below): a shot
 * of hers that **stops** at a wall dies there in the frame it arrives (measured 2026-11-13: her shots were inside
 * 00-35's wall's box on 4 frames of 60 while she fired, though every shot reached it), so a wall gives its sources
 * the margin of one frame's flight and counts each of them once while it keeps reaching. */
static u32 sources_reaching(s32 cx0, s32 cy0, s32 cx1, s32 cy1, u32 contact, u32 pose, s32 margin)
{
    u32 i, m = 0;
    for (i = 0; i < 16; i++) {
        volatile u8 *pr = (volatile u8 *)(SAMUS_BUF + 0x960 + i * 0x20);
        u32 t = pr[0x0F];
        s32 px, py, r = margin;
        if (!(pr[0] & 1) || t == 17)
            continue;
        if (t == 16) {
            if (pr[0x12] != 3 || !(pr[0] & 0x10))
                continue;                              /* a bomb: on the frame it goes off */
            r = 16;
        } else if (t == 15)
            r = 16;
        px = *(volatile u16 *)(pr + 0x0A) / 4 - X_OFF;
        py = *(volatile u16 *)(pr + 0x08) / 4;
        if (reaches(cx0, cy0, cx1, cy1, px - r, py - r, px + r, py + r))
            m |= 1u << i;
    }
    if (F8(WPN) && F8(WPN) <= 3) {
        s32 hx = (s32)F8(WPN + 1) * 19 / 10, hy = (s32)F8(WPN + 1) * 19 / 20;
        s32 bx = *(volatile s16 *)(WPN + 4), by = *(volatile s16 *)(WPN + 6);
        if (reaches(cx0, cy0, cx1, cy1, bx - hx, by - hy, bx + hx, by + hy))
            m |= 1u << SRC_BLAST;
    }
    if (contact) {
        s32 sx = F16(SB(gSamusData + 0x16)) / 4 - X_OFF, sy = F16(SB(gSamusData + 0x18)) / 4;
        if (reaches(cx0, cy0, cx1, cy1, sx - 12, sy - 40, sx + 12, sy))
            m |= 1u << SRC_BODY;
    }
    (void)pose;
    return m;
}

/* The weapon code of one source, for the record (the projectile type, 0x200 the blast, 0x100 | pose for contact). */
static u32 source_weapon(u32 src, u32 pose)
{
    u32 t;
    if (src == SRC_BLAST)
        return 0x200;
    if (src == SRC_BODY)
        return 0x100 | pose;
    t = ((volatile u8 *)(SAMUS_BUF + 0x960 + src * 0x20))[0x0F];
    return t ? t : 0x80;
}

/* What of hers reaches the box (room px): her shots and effects by their point (a bomb only on the frame it goes off,
 * the flare and the bomb 16 px each way), the power bomb's blast box, then her body in a damaging pose. Returns the
 * weapon code for the record (the projectile type, 0x200 the blast, 0x100 | pose for contact), or 0, and writes to
 * *src which of hers it was (its slot 0-15, SRC_BLAST or SRC_BODY: what a wall counts its hits by). */
static u32 her_reach(s32 cx0, s32 cy0, s32 cx1, s32 cy1, u32 contact, u32 pose, u32 *src)
{
    u32 i;
    for (i = 0; i < 16; i++) {
        volatile u8 *pr = (volatile u8 *)(SAMUS_BUF + 0x960 + i * 0x20);
        u32 t = pr[0x0F];
        s32 px, py, r = 0;
        if (!(pr[0] & 1) || t == 17)
            continue;
        if (t == 16) {
            if (pr[0x12] != 3 || !(pr[0] & 0x10))
                continue;                              /* a bomb: on the frame it goes off */
            r = 16;
        } else if (t == 15)
            r = 16;
        px = *(volatile u16 *)(pr + 0x0A) / 4 - X_OFF;
        py = *(volatile u16 *)(pr + 0x08) / 4;
        if (reaches(cx0, cy0, cx1, cy1, px - r, py - r, px + r, py + r)) {
            *src = i;
            return t ? t : 0x80;
        }
    }
    if (F8(WPN) && F8(WPN) <= 3) {
        s32 hx = (s32)F8(WPN + 1) * 19 / 10, hy = (s32)F8(WPN + 1) * 19 / 20;
        s32 bx = *(volatile s16 *)(WPN + 4), by = *(volatile s16 *)(WPN + 6);
        if (reaches(cx0, cy0, cx1, cy1, bx - hx, by - hy, bx + hx, by + hy)) {
            *src = SRC_BLAST;
            return 0x200;
        }
    }
    if (contact) {
        s32 sx = F16(SB(gSamusData + 0x16)) / 4 - X_OFF, sy = F16(SB(gSamusData + 0x18)) / 4;
        if (reaches(cx0, cy0, cx1, cy1, sx - 12, sy - 40, sx + 12, sy)) {
            *src = SRC_BODY;
            return 0x100 | pose;
        }
    }
    return 0;
}

/* An entity's box in room px, from its own hitbox (the entry of Aria's hitbox table that its +0x73 names), or the
 * fallback given when it has none. */
static void entity_box(u8 *ent, s32 *x0, s32 *y0, s32 *x1, s32 *y1, s32 fx, s32 fy0, s32 fx1, s32 fy1)
{
    s32 cx = *(volatile s16 *)(ent + 0x42) + CAM_X, cy = *(volatile s16 *)(ent + 0x46) + CAM_Y;
    volatile u8 *hb = (volatile u8 *)(HITBOXES + ent[0x73] * 8u + 4);
    if (hb[2] && hb[3]) {
        *x0 = cx + (s8)hb[0];
        *y0 = cy + (s8)hb[1];
        *x1 = *x0 + hb[2];
        *y1 = *y0 + hb[3];
    } else {
        *x0 = cx + fx; *y0 = cy + fy0; *x1 = cx + fx1; *y1 = cy + fy1;
    }
}

/* Her weapons break Aria's breakable walls (the lead's second play report, "Samus can't break hidden walls in the
 * castle"; docs/design/m5-samus-walls.md). A wall is a room entity whose update is cvaos 0x0805008C (special object
 * 8). That update tests itself against Soma's weapon and his soul projectiles with sub_080421AC, which her weapons
 * cannot go through (candles, above). On a hit, while its HP is not 0, it plays sound 0xD3 and takes one HP (a wall
 * has 3, so the fourth hit is the one that breaks it: measured, Aria's own Soma takes four swings); a hit at zero HP
 * runs its break: the breaking effect (0x0804FA88(wall, 0)), sound 0xAB, the way opened (0x0804FE20(wall), which
 * reads the wall's own entry in the list at 0x08526064 by its +0x30 and clears the solid boxes it had stamped into
 * the box bitmap 0x0200F0C0), the broken-wall bit set (the block at *0x084F0B14 + 0x344, bit +0x32 of it), its map
 * square marked, and +0x59 bit 3, on which Aria's own code removes it. This does the same for a wall her weapon
 * reaches; her shots go on through, as Soma's thrown souls do.
 * The debris of each hit is Aria's own too (2026-11-13, the lead's fourth report: "no sound of them cracking or any
 * indication that the initial hits do anything"): the update's own two pool words, read at run time, name the
 * graphics it loads and the update of the entity it takes from the pool, whose layer, order, position and +0x59
 * bit 1 it then sets. A shot that flies through the wall's box for six frames counted six hits before, so the three
 * cracks and the break all happened within a few frames of the first shot; a hit is now counted once per source
 * (BRK, sm_breakables below), as one swing of Soma's is one hit.
 * CAN+0x0A u8 the weapon of the last break, +0x0C u16 walls broken, +0x0E u16 hits (the block ends at
 * +0x0F: life.c's own is at 0x0203F7B0). */
static void wall_hit(u8 *ent, u32 by)
{
    s16 hp = *(volatile s16 *)(ent + 0x34);
    C16(0x0E)++;
    if (hp != 0) {                                     /* its update's own order: the debris, the sound, one HP */
        u8 *d;
        sm_aria_load_gfx((void *)sm_aria_wall_hit_gfx_lit[0]);
        d = sm_aria_entity_new(0x49, 0xCF, (void *)sm_aria_wall_hit_update_lit[0]);
        if (d) {
            d[0x14] = ent[0x14];
            d[0x5C] = (u8)(ent[0x5C] - 1);
            *(volatile u16 *)(d + 0x42) = *(volatile u16 *)(ent + 0x42);
            *(volatile u16 *)(d + 0x46) = *(volatile u16 *)(ent + 0x46);
            d[0x59] |= 2;
        }
        sm_aria_play_song(0xD3);
        *(volatile s16 *)(ent + 0x34) = (s16)(hp - 1);
        return;
    }
    sm_aria_wall_break_effect(ent, 0);
    sm_aria_play_song(0xAB);
    sm_aria_wall_open(ent);
    {
        s32 id = *(volatile s16 *)(ent + 0x32);
        volatile u32 *w = (volatile u32 *)(*(volatile u32 *)sm_aria_wall_flags_ptr + 0x344 + ((id >> 5) << 2));
        s32 sq;
        *w |= 1u << (id & 31);
        sq = sm_aria_map_square(sm_aria_entity_x(ent), sm_aria_entity_y(ent), ent[0x14]);
        if (sq >= 0)
            sm_aria_map_mark(sq);
    }
    ent[0x59] |= 8;
    C8(0x0A) = (u8)by;
    C16(0x0C)++;
}

/* A soul canister, from the gate on its own update (hook.s sm_aria_canister_gate, patches.json samus-aria-canister;
 * the lead's third report, "Samus still can't break canisters", and the room they named: "there's always a grey soul
 * canister for Gravekeeper located in the merman room with the water", 00-05). It is a room entity of type 4, a
 * pickup, so Aria keeps it in the pool of slots 0x49-0xCF and not in the room-entity slots the pass below walks.
 * Read from the ROM: in its state 0 the update asks sub_080421AC for overlaps with Soma's weapon and his soul
 * projectiles (the mask 0x1E, the same test a candle makes, which her weapons cannot go through) and on a hit
 * creates the soul it holds (0x0804459C(x, y, kind +0x36, value +0x32, 0)), plays sound 0xA2, copies its +0x30 to
 * the soul, sets its state +0x0A to 1 and its timer +0x0D to 16, hides itself (+0x58 bit 5) and removes the glow it
 * links at +0x18 (that entity's +0x59 bit 3); then, hit or not, it runs the animation step and returns. It has no
 * HP: one hit breaks it (measured with Aria's own Soma in 00-05, state 0 -> 1 on the first swing that reached it;
 * its hitbox there is -8, -32, 16 x 32 px). Returns non-zero when the break was done here, on which the gate leaves
 * the rest of the update alone this frame. Test switch CAN+0 bit 2 leaves canisters to Aria. */
u32 sm_canister_hit(u8 *ent)
{
    u32 pose, contact, by, src = 0;
    s32 cx0, cy0, cx1, cy1;
    u8 *soul;
#if defined(SM_PICKUPS) && AOF_ONE_POOL && !defined(SM_PK_MUT_CAN_LOOK)
    /* Lane D, 2026-11-23 (the lead: "the vanilla canisters in the castle shouldn't always look like canisters. They
     * should outwardly reflect whatever item they've become"): a canister the castle table names (a Samus item, a
     * keycard, a Metroid, the Charged Swing) is that item from its first update, whoever plays: the item stands where
     * the canister stood, drawn and taken by touch as every Fusion item of the castle (sm_pk_from_canister makes it,
     * with the canister's flag, kind and value), and the canister and its glow go, as Aria removes an entity. One of
     * Aria's things there is Aria's own pickup already (lane P writes the room entity's subtype), and a soul keeps its
     * canister, a soul's own look. The breakage SM_PK_MUT_CAN_LOOK: the canister stands until broken, as before. */
    if (ent[0x0A] == 0 && !(ent[0x58] & 0x20) && !(ent[0x59] & 8) && (soul = sm_pk_from_canister(ent)) != 0) {
        ent[0x59] |= 8;
        if (*(volatile u32 *)(ent + 0x18))
            ((volatile u8 *)(*(volatile u32 *)(ent + 0x18)))[0x59] |= 8;
        return 1;
    }
#endif
#ifdef SM_MUT_NO_CANISTERS      /* the check's deliberate breakage: her weapons break no canister */
    return 0;
#endif
    if ((C8(0) & 4) || ent[0x0A] != 0 || (ent[0x58] & 0x20) || !her_plays())
        return 0;
    pose = F8(SB(gSamusData + 1));
    contact = pose == 30 || pose == 36 || F8(SB(gSamusData + 6));
    if (!live_shots() && !contact && !(F8(WPN) && F8(WPN) <= 3))
        return 0;
    entity_box(ent, &cx0, &cy0, &cx1, &cy1, -8, -32, 8, 0);
    by = her_reach(cx0, cy0, cx1, cy1, contact, pose, &src);
    if (!by)
        return 0;
#ifdef SM_PICKUPS
    /* The playtest mode's pickups (pickups.c): the Fusion item the table gives this canister comes out of it instead
     * of the soul (or the soul, when the table names none). */
    soul = sm_pk_from_canister(ent);
    if (!soul)
#endif
    soul = sm_aria_drop_soul(*(volatile u16 *)(ent + 0x42), *(volatile u16 *)(ent + 0x46), ent[0x36],
                            *(volatile s16 *)(ent + 0x32), 0);
    if (soul) {                                        /* its update does nothing more when the pool is full */
        sm_aria_play_song(0xA2);
        *(volatile u16 *)(soul + 0x30) = *(volatile u16 *)(ent + 0x30);
        ent[0x0A] = 1;
        ent[0x0D] = 16;
        ent[0x58] |= 0x20;
        if (*(volatile u32 *)(ent + 0x18))
            ((volatile u8 *)(*(volatile u32 *)(ent + 0x18)))[0x59] |= 8;
        C8(0x0A) = (u8)by;
        B8(5)++;
    }
    sm_animate(ent);
    return 1;
}

/* One pass over the room's 46 entity slots for every breakable of the castle that is a room entity: candles, large
 * candles, wall torches and breakable walls (m5: a second pass of its own for the walls cost about 2 % of the frame
 * while she fires, measured by samus-speed-mars-demo, so there is one walk and each slot is dispatched on its update
 * routine). Soul canisters are not here: they are pickups, and their own update is gated (above). */
/* m5 48 (the slowdown pass, m5-samus-speed.md 10): the slots of the room's entities whose update is one of four
 * (Aria's candle, large candle, torch and wall), in slot order; from IWRAM as ARM code when the image is in place
 * (iwram.h), from the cartridge otherwise, one body for both. The pass below reads each listed slot's update again
 * before it uses it, as it did when it walked all 46 itself; breaking one never makes another slot one of the four. */
IW_BODY u32 kinds_body(u8 *out, u32 a, u32 b, u32 c, u32 d)
{
    u32 e, n = 0, f;
    const volatile u8 *ent = (const volatile u8 *)(0x020004E4u + 0x1B * 0x84);
    for (e = 0x1B; e <= 0x48; e++, ent += 0x84) {
        f = *(const volatile u32 *)ent;
        if (f == a || f == b || f == c || f == d)
            out[n++] = (u8)e;
    }
    return n;
}
IW_FN u32 kinds_iw(u8 *out, u32 a, u32 b, u32 c, u32 d) { return kinds_body(out, a, b, c, d); }
static u32 kinds_rom(u8 *out, u32 a, u32 b, u32 c, u32 d) { return kinds_body(out, a, b, c, d); }

/* The lead's sixth play report (2026-11-16): "The wrecking balls that break walls are intangible, like in Top Floor and
 * Arena", then "build it". A wrecking ball (special object 0x13 in 09-18 and 08-09) is a chain of child entities
 * and a ball (update cvaos sub_0805170C, read; slot 0x49 on, no hit handler) whose parent holds the swing: +0x48 the
 * angle, +0x50 its speed. While the hero is within 80 px across and 128 up or down of it, the ball asks Aria's
 * collision step (sub_080421AC) whether the player's attack reached it; on a hit, with the hero not above it (his y
 * at least its y), it makes a spark at itself (sub_0806E664, at its position give or take sub_0802D5EC(16) each way),
 * plays sound 0x69 and pushes the swing: the angle is cut to 16 bits, and the speed gains 0x300 when the ball is
 * swinging back towards the hero who strikes it from the side it comes from, facing it (the three cases of its code,
 * below as they are), and loses 0x60 otherwise. Her shots are not Aria's attack, so this does the same for a ball
 * one of hers reaches, once per source while it stays in the box (the walls' rule), with her as the hero (slot 0
 * follows her, her facing included). BALL_SEEN holds the sources already counted. SM_MUT_NO_BALLS is the check's
 * breakage. */
#define BALL_SEEN      (*(volatile u32 *)0x0203F68Cu)
/* Lane PA (the lead, 2026-11-23: "Samus wave beam should allow breaking the top floor dead end wrecking ball from
 * behind"; m15-playtest-castle.md 4a): the window is Aria's 80 px each way across for Soma, whose weapon is in his hand;
 * her Wave Beam goes through the wall of 09-18, behind which she stands 84 px from the ball (lane D, m14-drops.md 0),
 * so for her shots it is 96 px. SM_MUT_BALL_WINDOW_80 (the samus-balls-behind check's breakage) is Aria's 80. */
#ifndef SM_MUT_BALL_WINDOW_80
#define BALL_WIN       0x60
#else
#define BALL_WIN       0x50
#endif
extern void sm_aria_ball_update(u8 *e);
extern void sm_aria_spark(s32 x, s32 y, u32 z);                   /* cvaos sub_0806E664 */
extern s32 sm_aria_rand_spread(u32 n);                           /* cvaos sub_0802D5EC */

static void ball_hit(u8 *ball)
{
    volatile u8 *pl = (volatile u8 *)0x020004E4u;
    volatile u8 *par = (volatile u8 *)(0x020004E4u + ball[0x2D] * 0x84u);
    s32 px = *(volatile s16 *)(pl + 0x42), py = *(volatile s16 *)(pl + 0x46);
    s32 bx = *(volatile s16 *)(ball + 0x42), byy = *(volatile s16 *)(ball + 0x46);
    u32 angle, side, facing_left = (pl[0x58] >> 6) & 1;
    s32 speed;
    if (py < byy)
        return;
    {
        s32 dx = sm_aria_rand_spread(16), dy;
        dy = sm_aria_rand_spread(16);
        sm_aria_spark(bx + dx, byy + dy, 0);
    }
    sm_aria_play_song(0x69);
    angle = *(volatile u32 *)(par + 0x48) & 0xFFFF;
    *(volatile u32 *)(par + 0x48) = angle;
    speed = *(volatile s32 *)(par + 0x50);
    side = (angle - 0x4001u) <= 0x7FFEu ? 1 : speed ? 2 : 0;
    if (side == 0) {
        if (px < bx)
            *(volatile u32 *)(par + 0x48) = 0x8000;
        *(volatile s32 *)(par + 0x50) = speed + 0x300;
    } else if ((side == 1 && px < bx && !facing_left) || (side == 2 && px > bx && facing_left))
        *(volatile s32 *)(par + 0x50) = speed + 0x300;
    else
        *(volatile s32 *)(par + 0x50) = speed - 0x60;
}

#define KINDS          (*(volatile u8 *)0x0203DC28u)   /* samus.c kinds_scan: bit 4 a wrecking ball, bit 5 a chest */

static void balls(u32 contact, u32 pose)
{
#ifndef SM_MUT_NO_BALLS
    u32 e, now, fresh;
    if (!(KINDS & 0x10))
        return;
    s32 px = *(volatile s16 *)(0x020004E4u + 0x42), py = *(volatile s16 *)(0x020004E4u + 0x46);
    for (e = 0x49; e < 0x80; e++) {
        u8 *ent = (u8 *)(0x020004E4u + e * 0x84);
        s32 cx0, cy0, cx1, cy1, bx, by;
        if (*(void (**)(u8 *))ent != sm_aria_ball_update || ent[0x0A] != 1)
            continue;
        bx = *(volatile s16 *)(ent + 0x42);
        by = *(volatile s16 *)(ent + 0x46);
        if (bx < px - BALL_WIN || bx >= px + BALL_WIN || by < py - 0x80 || by >= py - 0x80 + 0x100) {
            BALL_SEEN = 0;
            continue;                                  /* the ball's own window about the hero */
        }
        entity_box(ent, &cx0, &cy0, &cx1, &cy1, -8, -8, 8, 8);
        now = sources_reaching(cx0, cy0, cx1, cy1, contact, pose, 0);
        fresh = now & ~BALL_SEEN;
        BALL_SEEN = now;
        if (fresh)
            ball_hit(ent);
    }
#else
    (void)contact;
    (void)pose;
#endif
}

/* The lead's sixth play report (2026-11-16): "The chests containing treasure and rippers are intangible", "In the
 * bottom of Forbidden Area. There's a long hallway with treasure chests, then in the next room there's a chest
 * containing a bunch of Rippers": special object 0x18 (two in 10-10, one in 10-11). Its update (cvaos
 * Object18Update, read) asks Aria's collision step (sub_080421AC) about itself and opens on a player's attack
 * (the answer's bits 1-4): with its +0x30 set it lets out its Rippers (sub_0805379C), else it spills its treasure.
 * The collision step tests the player's attack rectangle (IWRAM 0x03001A48, x0 y0 x1 y1 on the screen, which Soma's
 * swing fills) against the entity's own box, gated by the player's attack kind at slot 0 +0x70 (more than 1) and
 * +0x72 bit 1, and remembers the kind at the entity's +0x74 so that one swing opens it once (sub_08041BDC).
 * Her shots are not Aria's attack. So when one of her sources reaches a chest (once per source, the walls' rule),
 * the chest is marked, and its update -- wrapped while she plays -- runs with a stand-in attack for its own length:
 * the rectangle laid over the chest's own box, the kind 2 (no counter of Aria's is kept for it), bit 1 clear; then
 * everything is put back. The chest opens by its own code: its coins, its Rippers, its sound.
 * CHEST+0 u8 the slot marked, +2 u16 chests opened for her, +4 u32 the sources already counted.
 * SM_MUT_CHEST_SHUT is the check's breakage. */
#define CHEST          0x0203DC20u
#define CHEST_MARK     (*(volatile u8 *)CHEST)
#define CHEST_OPENED   (*(volatile u16 *)(CHEST + 2))
#define CHEST_SEEN     (*(volatile u32 *)(CHEST + 4))
#define ATTACK_RECT    ((volatile s16 *)0x03001A48u)
extern void sm_aria_chest_update(u8 *e);

void sm_chest_wrap(u8 *e)
{
    volatile u8 *pl = (volatile u8 *)0x020004E4u;
    u32 slot = ((u32)e - 0x020004E4u) / 0x84u;
    if (CHEST_MARK == slot && slot) {
        volatile u8 *hb = (volatile u8 *)(HITBOXES + e[0x73] * 8u + 4);
        s16 keep[4], cx = *(volatile s16 *)(e + 0x42), cy = *(volatile s16 *)(e + 0x46);
        u8 k70 = pl[0x70], k72 = pl[0x72];
        u32 i;
        for (i = 0; i < 4; i++)
            keep[i] = ATTACK_RECT[i];
        ATTACK_RECT[0] = (s16)(cx + (s8)hb[0]);
        ATTACK_RECT[1] = (s16)(cy + (s8)hb[1]);
        ATTACK_RECT[2] = (s16)(ATTACK_RECT[0] + hb[2]);
        ATTACK_RECT[3] = (s16)(ATTACK_RECT[1] + hb[3]);
        pl[0x70] = 2;
        pl[0x72] = (u8)(k72 & ~2);
        e[0x74] = e[0x75] = e[0x76] = 0;
        sm_aria_chest_update(e);
        pl[0x70] = k70;
        pl[0x72] = k72;
        for (i = 0; i < 4; i++)
            ATTACK_RECT[i] = keep[i];
        CHEST_MARK = 0;
        if (e[0x0A] != 0)
            CHEST_OPENED++;
        return;
    }
    sm_aria_chest_update(e);
}

static void chests(u32 contact, u32 pose)
{
#ifndef SM_MUT_CHEST_SHUT
    u32 e, now = 0;
    if (!(KINDS & 0x20))
        return;
    for (e = 0x1B; e <= 0x48; e++) {
        u8 *ent = (u8 *)(0x020004E4u + e * 0x84);
        void (*fn)(u8 *) = *(void (**)(u8 *))ent;
        s32 cx0, cy0, cx1, cy1;
        if (fn == sm_aria_chest_update)
            *(void (**)(u8 *))ent = fn = sm_chest_wrap;
        if (fn != sm_chest_wrap || ent[0x0A] != 0)
            continue;                                  /* a chest, shut */
        entity_box(ent, &cx0, &cy0, &cx1, &cy1, -12, -24, 12, 0);
        now = sources_reaching(cx0, cy0, cx1, cy1, contact, pose, 0);
        if (now & ~CHEST_SEEN)
            CHEST_MARK = (u8)e;
        CHEST_SEEN = now;
        if (now)
            break;
    }
    if (!now)
        CHEST_SEEN = 0;
#else
    (void)contact;
    (void)pose;
#endif
}

void sm_breakables(void)
{
    u32 e, k, nk, by, src = 0, live, pose = F8(SB(gSamusData + 1));
    u8 kind[0x48 - 0x1B + 1];
    u32 contact = pose == 30 || pose == 36 || F8(SB(gSamusData + 6));
    u32 blast = F8(WPN) && F8(WPN) <= 3;
    u32 candles_off = (C8(0) & 1) != 0, walls_off = (C8(0) & 2) != 0;
#ifdef SM_MUT_NO_CANDLES        /* the samus-candles check's deliberate breakage: her weapons break no candle */
    candles_off = 1;
#endif
#ifdef SM_MUT_NO_WALLS          /* the samus-walls check's deliberate breakage: her weapons break no wall */
    walls_off = 1;
#endif
    if (candles_off && walls_off)
        return;
    live = live_shots();
    if (!live && !blast && !contact)
        return;                                        /* the 46 slots are not walked (3 scanlines a frame) */
    balls(contact, pose);
    chests(contact, pose);
    /* A wall counts a hit once per source: a shot that has already taken one of its HP takes no more while it is
     * alive, the blast and her body none while they keep reaching it (the record is kept for one wall, the last
     * one reached: a room holds one). */
    B32(0) &= live | (blast ? 1u << SRC_BLAST : 0) | (contact ? 1u << SRC_BODY : 0);
    nk = IW_PICK(sm_iw_ok(), kinds_iw, kinds_rom)(kind, (u32)sm_aria_candle_update, (u32)sm_aria_bigcandle_update,
                                                   (u32)sm_aria_torch_update, (u32)sm_aria_wall_update);
    for (k = 0; k < nk; k++) {
        u8 *ent = (u8 *)(0x020004E4u + (e = kind[k]) * 0x84);
        void (*fn)(u8 *) = *(void (**)(u8 *))ent;
        s32 cx0, cy0, cx1, cy1;
        if (fn == sm_aria_candle_update) {
            if (candles_off || ent[0x0A] != 0 || (ent[0x58] & 0x20))
                continue;                              /* a candle, standing, on the screen (its update shows it) */
            entity_box(ent, &cx0, &cy0, &cx1, &cy1, -6, -12, 6, 8);
            by = her_reach(cx0, cy0, cx1, cy1, contact, pose, &src);
            if (by)
                candle_break(ent, e, by);
        } else if (fn == sm_aria_bigcandle_update || fn == sm_aria_torch_update) {
            if (candles_off || ent[0x0A] != 0 || (ent[0x58] & 0x20))
                continue;                              /* the same: its update hides it while it is off the screen */
            entity_box(ent, &cx0, &cy0, &cx1, &cy1, -8, -48, 8, 0);
            by = her_reach(cx0, cy0, cx1, cy1, contact, pose, &src);
            if (by) {
                if (fn == sm_aria_torch_update)
                    torch_break(ent, e, by);
                else
                    big_candle_break(ent, e, by);
            }
        } else if (fn == sm_aria_wall_update) {
            u32 now, fresh;
            if (walls_off || ent[0x0A] != 0 || (ent[0x59] & 8))
                continue;                              /* a wall, not already broken (HP 0 is its last hit) */
            entity_box(ent, &cx0, &cy0, &cx1, &cy1, -16, -32, 16, 0);
            now = sources_reaching(cx0, cy0, cx1, cy1, contact, pose, WALL_MARGIN);
            if (B8(4) != (u8)e) {                      /* another wall: its own record (a room holds one) */
                B8(4) = (u8)e;
                B32(0) = 0;
            }
            fresh = now & ~B32(0);                     /* a source counts once while it keeps reaching the wall */
#ifdef SM_MUT_WALL_EVERY_FRAME  /* the samus-walls check's second breakage: a hit a frame, as before 2026-11-13 */
            fresh = now;
#endif
            B32(0) = now;
            if (fresh) {                               /* one hit a frame, as one swing of Soma's is one hit */
                for (src = 0; src <= SRC_BODY; src++)
                    if (fresh & (1u << src))
                        break;
                wall_hit(ent, source_weapon(src, pose));
            }
        }
    }
}

