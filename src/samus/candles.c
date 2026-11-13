/* The Samus unit: her weapons break Aria's candles and its breakable walls (docs/design/m5-samus-castle.md 4 and
 * docs/design/m5-samus-walls.md; the lead's decision of
 * 2026-11-12, "Yes, she breaks them", and the second play report: "Soul canisters and candles can't be broken").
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

/* What sub_08045F9C and sub_08045EE0 do once a candle is hit (above). */
static void candle_break(u8 *e, u32 slot, u32 by)
{
    s32 x = *(volatile s16 *)(e + 0x42), y = *(volatile s16 *)(e + 0x46), v = *(volatile s16 *)(e + 0x32);
    u32 kind = e[0x36], drop = kind;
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
    sm_aria_play_song(0xA2);
    e[0x58] |= 0x20;
    e[0x0D] = 0x28;
    e[0x0A]++;
    C16(2) = (u16)by;
    C32(4)++;
    C8(8) = (u8)slot;
    C8(9) = (u8)drop;
}

/* Does the box (x0..x1, y0..y1, room px) of anything of hers reach the box given? */
static u32 reaches(s32 cx0, s32 cy0, s32 cx1, s32 cy1, s32 x0, s32 y0, s32 x1, s32 y1)
{
    return !(x1 < cx0 || x0 > cx1 || y1 < cy0 || y0 > cy1);
}

/* True while nothing of hers could break anything this frame (m5, the castle's slow motion, m5-samus-speed.md 8):
 * no shot or bomb alive but a laid power bomb, no blast, and she is in no damaging pose. */
static u32 nothing_of_hers(u32 contact)
{
    u32 i;
    for (i = 0; i < 16 && !contact; i++) {
        volatile u8 *pr = (volatile u8 *)(SAMUS_BUF + 0x960 + i * 0x20);
        contact = (pr[0] & 1) && pr[0x0F] != 17;
    }
    return !contact && !(F8(WPN) && F8(WPN) <= 3);
}

/* What of hers reaches the box (room px): her shots and effects by their point (a bomb only on the frame it goes off,
 * the flare and the bomb 16 px each way), the power bomb's blast box, then her body in a damaging pose. Returns the
 * weapon code for the record (the projectile type, 0x200 the blast, 0x100 | pose for contact), or 0. */
static u32 her_reach(s32 cx0, s32 cy0, s32 cx1, s32 cy1, u32 contact, u32 pose)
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
        if (reaches(cx0, cy0, cx1, cy1, px - r, py - r, px + r, py + r))
            return t ? t : 0x80;
    }
    if (F8(WPN) && F8(WPN) <= 3) {
        s32 hx = (s32)F8(WPN + 1) * 19 / 10, hy = (s32)F8(WPN + 1) * 19 / 20;
        s32 bx = *(volatile s16 *)(WPN + 4), by = *(volatile s16 *)(WPN + 6);
        if (reaches(cx0, cy0, cx1, cy1, bx - hx, by - hy, bx + hx, by + hy))
            return 0x200;
    }
    if (contact) {
        s32 sx = F16(SB(gSamusData + 0x16)) / 4 - X_OFF, sy = F16(SB(gSamusData + 0x18)) / 4;
        if (reaches(cx0, cy0, cx1, cy1, sx - 12, sy - 40, sx + 12, sy))
            return 0x100 | pose;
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
 * reaches, once a frame at most; her shots go on through, as Soma's thrown souls do.
 * Not done here: the per-hit debris entity its update makes (cosmetic; it would need Aria's entity allocator).
 * CAN+0x0A u8 the weapon of the last break, +0x0C u16 walls broken, +0x0E u16 hits (the block ends at
 * +0x0F: life.c's own is at 0x0203F7B0). */
static void wall_hit(u8 *ent, u32 by)
{
    s16 hp = *(volatile s16 *)(ent + 0x34);
    C16(0x0E)++;
    if (hp != 0) {                                     /* its update's own order: the sound, then one HP */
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

/* One pass over the room's 46 entity slots for both breakables (m5: a second pass of its own for the walls cost
 * about 2 % of the frame while she fires, measured by samus-speed-mars-demo). */
void sm_breakables(void)
{
    u32 e, by, pose = F8(SB(gSamusData + 1));
    u32 contact = pose == 30 || pose == 36 || F8(SB(gSamusData + 6));
    u32 candles_off = (C8(0) & 1) != 0, walls_off = (C8(0) & 2) != 0;
#ifdef SM_MUT_NO_CANDLES        /* the samus-candles check's deliberate breakage: her weapons break no candle */
    candles_off = 1;
#endif
#ifdef SM_MUT_NO_WALLS          /* the samus-walls check's deliberate breakage: her weapons break no wall */
    walls_off = 1;
#endif
    if (candles_off && walls_off)
        return;
    if (nothing_of_hers(contact))
        return;                                        /* the 46 slots are not walked (3 scanlines a frame) */
    for (e = 0x1B; e <= 0x48; e++) {
        u8 *ent = (u8 *)(0x020004E4u + e * 0x84);
        void (*fn)(u8 *) = *(void (**)(u8 *))ent;
        s32 cx0, cy0, cx1, cy1;
        if (fn == sm_aria_candle_update) {
            if (candles_off || ent[0x0A] != 0 || (ent[0x58] & 0x20))
                continue;                              /* a candle, standing, on the screen (its update shows it) */
            entity_box(ent, &cx0, &cy0, &cx1, &cy1, -6, -12, 6, 8);
            by = her_reach(cx0, cy0, cx1, cy1, contact, pose);
            if (by)
                candle_break(ent, e, by);
        } else if (fn == sm_aria_wall_update) {
            if (walls_off || ent[0x0A] != 0 || (ent[0x59] & 8))
                continue;                              /* a wall, not already broken (HP 0 is its last hit) */
            entity_box(ent, &cx0, &cy0, &cx1, &cy1, -16, -32, 16, 0);
            by = her_reach(cx0, cy0, cx1, cy1, contact, pose);
            if (by)
                wall_hit(ent, by);
        }
    }
}

