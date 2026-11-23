/* The Samus unit: Fusion's freezing, on Aria's enemies (docs/design/m7-samus-freeze.md; the lead, 2026-11-15: "ice
 * beam, ice missiles, and diffusion missiles don't freeze enemies and make them standable like Fusion does").
 *
 * Fusion's rule (mf, read; the citations are in the design note, section 1):
 *   - a hit that freezes sets the sprite's freezeTimer to 240 (projectile.c ProjectileIceBeamDealDamage,
 *     ProjectileIceMissileDealDamage, ProjectileDiffusionFlakeDealDamage), and the timer counts down by one on every
 *     odd frame (sprite_util.c SpriteUtilUpdateFreezeTimer): 480 frames, eight seconds;
 *   - while it runs the sprite's AI does nothing but count it (each AI returns after SpriteUtilUpdateFreezeTimer),
 *     its animation does not advance (sprite.c SpriteUpdateAnimation), it hurts nobody, and it is a solid block to
 *     Samus (sprite_util.c SpriteUtilSamusAndSpriteCollision: the freezeTimer branch replaces its contact rule);
 *   - it is drawn with the frozen palette row (OBJ row 7, OBJ_PAL_ROW_FROZEN_SPRITE), flickering between that row
 *     and its own on alternate counts for the last 46 (SpriteUtilUpdateFreezeTimer), and a hit's flash alternates
 *     with the frozen row rather than its own (SpriteUtilUpdateStunTimer);
 *   - a hit that kills it kills it: the timer goes to 0 with its health (ProjecileDealDamage and the others);
 *   - a second freezing hit while it is frozen starts the 240 again (the ice beam and the ice missile), a flake
 *     touches only a sprite that is not frozen yet.
 *
 * How it is done in Aria. Aria calls every live entity's update (entity +0) from its loop (cvaos sub_08000B64) and
 * its draw (+4) from the same loop's second pass. A frozen enemy's update is swapped for sm_frozen_update below,
 * which is the whole of what Fusion's AI does while frozen: count the timer, run the hit flash, choose the palette
 * row. Its own update is kept in the unit's record and put back when the timer runs out, when a hit kills it, or as
 * soon as she is not the one playing. Its draw still runs, so it is drawn where it stopped, in the frame it stopped
 * on. Nothing of it moves, attacks or touches her: Aria's contact step (vanilla 0x080421AC) is called from inside
 * each enemy's own update. Measured before building on it (tools/spikes/samus-freeze/aria_stub.py): with its update
 * stubbed an enemy keeps its place and its hitbox-table entry (+0x73) for as long as it lasts, its contact takes
 * nothing from her where it took 1 and 19 unstubbed, and her beam still hurts it -- but its flash counter (+0x2D)
 * stays at the 8 the damage step left, because counting it down is the enemy's own update's job (cvaos
 * sub_0806AE54), so the stub counts it, or a frozen enemy could be hit only once.
 *
 * Which enemies: every enemy her hit pass may hurt (weapons.c enemy_box: Aria's own gate and box; an enemy, not a
 * special object such as a breakable wall: sf_freezable) except a boss, as
 * no Fusion boss can be frozen. A boss is what DSVEdit and the lead's diamondsoul notes say Aria's bosses are --
 * enemy id (+0x36) 0x6A-0x70, or 0x21, 0x36, 0x3C or 0x45 with var A (+0x30) set, the boss forms of four ids that
 * are also common enemies -- and while Aria's own boss-fight bit (0x0200042C bit 1, set by every boss but Chaos for
 * its fight) is set nothing is frozen, which covers the parts of a boss that carry other ids. **Reading.**
 *
 * RAM: EWRAM 0x0203DC90-0x0203DCBF (assigned to this stream, m7-samus-mode.md 6; Aria's start-up zeroes it):
 *   +0x00 u8  test switch (checks only): bit0 nothing is frozen (her hits are as before)
 *   +0x01 u8  records in use
 *   +0x02 u16 freezes made (a refresh counts too)      +0x04 u16 thawed by Fusion's timer
 *   +0x06 u16 killed while frozen                       +0x08 u16 refused: a boss or the fight bit
 *   +0x0A u16 frames a frozen box was in her bridge's answers
 *   +0x0C u8  the first frozen box in her list (samus.c PLATS), +0x0D u8 how many (samus.c plat_top reads them)
 *   +0x0E u8  charged diffusion bursts made by a hit
 *   +0x0F u8  hits kept at 1 HP to freeze (Fusion's ice missile and flake rule)
 *   +0x10 five records of 6 bytes: u16 x 2 the enemy's own update, u8 its slot, u8 its timer (0 = free)
 *   +0x2E u8  refused: no free record                    +0x2F u8 thawed because she was not the one playing
 * OBJ palette row 14 holds Fusion's frozen row while anything is frozen (m3-heroes.md 6). */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef signed short s16;
typedef int s32;

#define FZ             0x0203DC90u
#define FZ8(o)         (*(volatile u8 *)(FZ + (o)))
#define FZ16(o)        (*(volatile u16 *)(FZ + (o)))
#define FZ_TEST        FZ8(0x00)
#define FZ_LIVE        FZ8(0x01)
#define FZ_MADE        FZ16(0x02)
#define FZ_THAWED      FZ16(0x04)
#define FZ_KILLED      FZ16(0x06)
#define FZ_REFUSED     FZ16(0x08)
#define FZ_STOOD       FZ16(0x0A)
#define FZ_PL_FIRST    FZ8(0x0C)
#define FZ_PL_N        FZ8(0x0D)
#define FZ_BURSTS      FZ8(0x0E)
#define FZ_SAVED       FZ8(0x0F)
/* The lead's freezing notes (2026-11-16): a frozen enemy's parts went on (Triton's trident, a worm's segments), and a
 * whole enemy is frozen now, so the records moved to a larger block of the unit's own: EWRAM 0x0203D300-0x0203D3EF, 40 records,
 * between its clipdata tables and its kept tiles, referenced by nothing else (ASSUMED free as the unit's other blocks
 * of 0x0203B000-0x0203DFFF are). The five of before at FZ+0x10 are unused. */
#define FZ_REC(i)      (0x0203D300u + 6u * (i))
#define FZ_FULL        FZ8(0x2E)
#define FZ_AWAY        FZ8(0x2F)
#define FZ_RECS        40u

#define T_NO_FREEZE    1u

#define ENT0           0x020004E4u
#define ENT_SIZE       0x84u
#define ENT_END        (ENT0 + 0xE0u * ENT_SIZE)
#define F8(a)          (*(volatile u8 *)(a))
#define F16(a)         (*(volatile u16 *)(a))
#define F32(a)         (*(volatile u32 *)(a))
#define CAM_X          (*(volatile u16 *)0x0200A09Au)
#define CAM_Y          (*(volatile u16 *)0x0200A09Eu)
#define ARIA_FRAME     (*(volatile u32 *)0x02000000u)   /* Aria's frame counter (tools/emu_checks/_common.py A_FRAME) */
#define ARIA_FLAGS     (*(volatile u32 *)0x0200042Cu)   /* bit 1: a boss fight is on (diamondsoul room-modifiers.md 1) */
#define HITBOX_TABLE   0x03001A58u

#define FREEZE_TIME    240u             /* mf: freezeTimer = 60 * 4 */
#define FLICKER_BELOW  46u              /* mf SpriteUtilUpdateFreezeTimer: freezeTimer < 46 */
#define SOUND_FREEZE   0x146u           /* mf SOUND_FREEZE_SPRITE */
#define ROW_FROZEN     14u              /* Aria OBJ row the frozen colours are loaded into */
#define ROW_FLASH      4u               /* Aria's own hit-flash row (cvaos sub_0806AE54: +0x5A bits 3-6 = 4) */
#define ARIA_PALBUF    0x020121DCu      /* Aria's OBJ palette buffer (as weapons.c) */

extern const u16 sm_common_pal[];        /* Fusion sCommonSpritesPal: OBJ rows 2-7, so the frozen row 7 is its sixth */
extern void sm_update(u8 *e);           /* samus.c: her update, slot 0's while she is the one playing */
extern void sm_snd_request(u32 id);      /* sound.c */

void sm_frozen_update(volatile u8 *ent);

static u32 rec_update(u32 r)
{
    return F16(r) | (u32)F16(r + 2) << 16;
}

static u32 rec_ent(u32 r)
{
    return ENT0 + F8(r + 4) * ENT_SIZE;
}

/* The record of a frozen entity, or 0. An entity is frozen only while its update is the stub: anything that wrote
 * another update over it (its own death, Aria deleting it, a room change) ends the freeze, and the record is let go
 * when it is next looked at. */
static u32 rec_of(u32 ent)
{
    u32 i;
    if (!FZ_LIVE)
        return 0;
    for (i = 0; i < FZ_RECS; i++) {
        u32 r = FZ_REC(i);
        if (F8(r + 5) && rec_ent(r) == ent)
            return F32(ent) == (u32)sm_frozen_update ? r : 0;
    }
    return 0;
}

static void rec_free(u32 r)
{
    F8(r + 5) = 0;
    if (FZ_LIVE)
        FZ_LIVE--;
}

static void row_set(volatile u8 *ent, u32 row)
{
    ent[0x5A] = (u8)((ent[0x5A] & ~0x78u) | (row << 3));
}

static void thaw_rec(u32 r)
{
    volatile u8 *ent = (volatile u8 *)rec_ent(r);
    if (F32(ent) == (u32)sm_frozen_update) {
        F32(ent) = rec_update(r);
        row_set(ent, ent[0x2C] & 15u);                 /* its own row, as Aria's flash step puts it back */
    }
    rec_free(r);
}

static u32 boss_id(volatile const u8 *ent)
{
    u32 id = ent[0x36], var_a = F16(ent + 0x30);
    if (id >= 0x6A && id <= 0x70)
        return 1;
    return var_a && (id == 0x21 || id == 0x36 || id == 0x3C || id == 0x45);
}

/* May this enemy be frozen at all (Fusion's WEAKNESS_CAN_BE_FROZEN, as read for Aria above)?
 *
 * First, is it an enemy? Fusion freezes sprites, never a block or a door, and her hit pass reaches more than Aria's
 * enemies: anything in the room slots with HP and a box, such as 00-35's breakable wall (special object 8, HP 3),
 * which the samus-walls check showed frozen -- its own update, which breaks it, then never ran. Aria keeps no type
 * in the entity, but an enemy is spawned with its enemy-table entry's update (Load_Entity, vanilla 0x0800F2F0) and
 * a special object with another table's: so an enemy is an entity whose update (its own one, if it is frozen now) is
 * its table entry's. Measured on every enemy of 00-02, 00-03, 00-05, 00-06, 00-09, 00-10, 00-12 and 00-13 (all
 * match) and on the wall and 00-06's three id-0 entities beside its skeleton (none do). An enemy whose own code has
 * moved it to another update is not frozen then. */
extern const u8 sm_aria_enemy_table[];

static u32 aria_enemy(u32 ent)
{
    u32 r = rec_of(ent), upd = r ? rec_update(r) : F32(ent), id = F8(ent + 0x36);
    const u8 *e = sm_aria_enemy_table + id * 36u;
    return upd == (e[4] | (u32)e[5] << 8 | (u32)e[6] << 16 | (u32)e[7] << 24);
}

/* The lead (2026-11-16): "Ice doesn't seem to freeze fish head". Fish Head (enemy 0x41) is a pillar of heads, each its
 * own entity with the id, HP (280) and a hit handler, but with an update of its own (cvaos 0x080B3AEC) that is not its
 * table entry's (0x080B3F40, the pillar's base's) -- so no head was an enemy by the rule above (measured in 07-14).
 * An entity with HP and a hit handler is a part of an enemy too (a breakable wall has HP but no handler). */
static u32 enemy_part(u32 ent)
{
    return F32(ent) && *(volatile s16 *)(ent + 0x34) > 0 && F32(ent + 0x80) != 0;
}

u32 sf_enemy(u32 ent)                                  /* weapons.c: an object with no HP is not an enemy */
{
    return aria_enemy(ent);
}

u32 sf_freezable(u32 ent)
{
    u32 parent;
    if (FZ_TEST & T_NO_FREEZE)
        return 0;
#ifndef SM_MUT_FREEZE_ANYTHING                         /* check breakage: whatever she hits freezes (the wall) */
    if (!aria_enemy(ent) && !enemy_part(ent))
        return 0;
#endif
#ifdef SM_MUT_FREEZE_BOSSES                            /* check breakage: bosses freeze too */
    (void)parent;
    return 1;
#endif
    if ((ARIA_FLAGS & 2) || boss_id((volatile const u8 *)ent)) {
        FZ_REFUSED++;
        return 0;
    }
    parent = F32(ent + 0x1C);                          /* DSVEdit: a part's parent (when it is an entity at all) */
    if (parent >= ENT0 && parent < ENT_END && !((parent - ENT0) % ENT_SIZE) && boss_id((volatile const u8 *)parent)) {
        FZ_REFUSED++;
        return 0;
    }
    return 1;
}

u32 sf_frozen(u32 ent)
{
    return rec_of(ent) != 0;
}

/* Freeze it, or start its 240 again (Fusion: freezeTimer = 240 on every freezing hit; the caller has asked
 * sf_freezable). */
static u32 freeze_one(u32 ent);

/* The lead (2026-11-16): "Poison worm (and I assume giant worm) still move while frozen", "Frozen Triton still has a
 * hitbox on his trident". An enemy is often several entities, each with its own update: Triton's trident is a child
 * whose +0x1C is Triton (measured in 07-14: it attacks through its own call of Aria's collision step), a worm's body
 * is segments of its id 12-14 px apart (07-20: Poison Worm's head and four segments), Fish Head's pillar is heads of
 * its id 22 px apart. Freezing one freezes the enemy: its parent (a +0x1C that is a live entity), what names it or
 * any of the group as its parent, and the entities of its id within 24 px of one of the group, as far as that chain
 * goes. Each part's own update is held as the struck one's is, so nothing of the enemy moves or attacks; each keeps
 * its own timer from the same 240. SM_MUT_FREEZE_ALONE is the check's breakage: only the struck entity. */
/* The lead, 2026-11-16: "Red minotaur (and I assume regular ones too) axes aren't frozen when frozen with ice". The
 * Minotaur's axe is three entities (id 0, 200 HP each; updates cvaos sub_080B02E0, sub_080B0064, sub_080B0244) hung
 * from him by +0x14, not +0x1C: the first's +0x14 is the Minotaur, the next's the first (measured in 02-07 and 08-07).
 * +0x14 is followed as +0x1C is, both ways, but never to the hero or a slot below 0x1B. SM_MUT_FREEZE_NO_OWNER is the
 * check's breakage. */
#ifndef SM_MUT_FREEZE_NO_OWNER
#define OWNER_LINK     1
#else
#define OWNER_LINK     0
#endif
#define GROUP_MAX      40u
#define GROUP_REACH    24
static u32 is_entity(u32 a)
{
    return a >= ENT0 && a < ENT_END && !((a - ENT0) % ENT_SIZE) && F32(a);
}

static void freeze_group(u32 ent)
{
#ifndef SM_MUT_FREEZE_ALONE
    u32 g[GROUP_MAX], n = 0, k, e;
    g[n++] = ent;
    for (k = 0; k < n; k++) {
        u32 m = g[k], par = F32(m + 0x1C), own = OWNER_LINK ? F32(m + 0x14) : 0;
        s32 mx = *(volatile s16 *)(m + 0x42), my = *(volatile s16 *)(m + 0x46);
        if (is_entity(par) && !rec_of(par) && n < GROUP_MAX && !boss_id((volatile const u8 *)par) && freeze_one(par))
            g[n++] = par;
        if (is_entity(own) && own >= ENT0 + 0x1B * ENT_SIZE && !rec_of(own) && n < GROUP_MAX
            && !boss_id((volatile const u8 *)own) && freeze_one(own))
            g[n++] = own;
        for (e = 0x1B; e < 0xD0 && n < GROUP_MAX; e++) {
            u32 c = ENT0 + e * ENT_SIZE;
            s32 dx, dy;
            if (!F32(c) || rec_of(c) || c == m)
                continue;
            dx = *(volatile s16 *)(c + 0x42) - mx;
            dy = *(volatile s16 *)(c + 0x46) - my;
            if (F32(c + 0x1C) == m || (OWNER_LINK && F32(c + 0x14) == m)
                || (F8(c + 0x36) == F8(m + 0x36) && F8(m + 0x36) && dx >= -GROUP_REACH
                                        && dx <= GROUP_REACH && dy >= -GROUP_REACH && dy <= GROUP_REACH)) {
                if (freeze_one(c))
                    g[n++] = c;
            }
        }
    }
#else
    (void)ent;
#endif
}

void sf_freeze(u32 ent)
{
    if (!freeze_one(ent))
        return;
    freeze_group(ent);
    FZ_MADE++;
    sm_snd_request(SOUND_FREEZE);                      /* mf SoundPlayNotAlreadyPlaying(SOUND_FREEZE_SPRITE) */
}

/* Freeze one entity, or start its 240 again; 0 when no record was free. */
static u32 freeze_one(u32 ent)
{
    u32 i, r = rec_of(ent), free_r = 0;
    if (!r) {
        for (i = 0; i < FZ_RECS; i++) {
            u32 q = FZ_REC(i);
            if (F8(q + 5) && F32(rec_ent(q)) != (u32)sm_frozen_update)
                rec_free(q);                           /* a stale one: its entity went away */
            if (!F8(q + 5) && !free_r)
                free_r = q;
        }
        if (!free_r) {
            FZ_FULL++;
            return 0;
        }
        r = free_r;
        F16(r) = (u16)F32(ent);
        F16(r + 2) = (u16)(F32(ent) >> 16);
        F8(r + 4) = (u8)((ent - ENT0) / ENT_SIZE);
        F32(ent) = (u32)sm_frozen_update;
        FZ_LIVE++;
    }
    F8(r + 5) = FREEZE_TIME;
    row_set((volatile u8 *)ent, ROW_FROZEN);
    return 1;
}

/* A hit has killed it (Fusion: its freezeTimer goes to 0 with its health): its own update runs its death. */
void sf_killed(u32 ent)
{
    u32 r = rec_of(ent);
    if (r) {
        thaw_rec(r);
        FZ_KILLED++;
    }
}

void sf_saved(void)
{
    FZ_SAVED++;
}

void sf_burst(void)
{
    FZ_BURSTS++;
}

/* The frozen enemy's update: Fusion's frozen AI, in Aria's terms. */
void sm_frozen_update(volatile u8 *ent)
{
    u32 r = 0, i, t, row, f;
    for (i = 0; i < FZ_RECS && !r; i++)
        if (F8(FZ_REC(i) + 5) && rec_ent(FZ_REC(i)) == (u32)ent)
            r = FZ_REC(i);
    if (!r) {
        /* Never left so by the unit (a record is freed only after its update is put back); a slot copied whole
         * by something else would land here. It cannot be given back an update it does not have, so Aria deletes
         * it the way it deletes any entity: its delete bit (+0x59 bit 3), which the loop acts on after this call. */
        ent[0x59] |= 8;
        return;
    }
    if (F32(ENT0) != (u32)sm_update) {                 /* she is not the one playing: nothing of hers stays */
        thaw_rec(r);
        FZ_AWAY++;
        return;
    }
    t = F8(r + 5);
    if (ARIA_FRAME & 1)                                /* mf: if (MOD_AND(gFrameCounter8Bit, 2)) freezeTimer-- */
        t--;
    if (!t) {
        thaw_rec(r);
        FZ_THAWED++;
        return;
    }
    F8(r + 5) = (u8)t;
    /* Aria's hit flash, as its own step runs it (cvaos sub_0806AE54): the counter down by one a frame, row 4 on
     * the frames bit 1 of it is set; between them the frozen row, not its own (mf SpriteUtilUpdateStunTimer). */
    row = ROW_FROZEN;
    f = ent[0x2D];
    if (f) {
        ent[0x2D] = (u8)--f;
        if (f & 2)
            row = ROW_FLASH;
    }
    if (t < FLICKER_BELOW)                             /* mf: the last 46 counts, its own row on the even ones */
        row = (t & 1) ? ROW_FROZEN : (ent[0x2C] & 15u);
    row_set(ent, row);
#ifndef SM_MUT_FROZEN_ON_SCREEN
    /* The lead, 2026-11-16: "Frozen flame demon wings move with screen". Aria keeps a position on the screen
     * (+0x40/+0x44, 16.16) and moves it with the camera only for an entity whose +0x59 bit 1 is set (cvaos
     * sub_08000F60, every frame: the position less the background's movement, bgInfo[1].xVel/yVel). A part placed
     * from its parent by its own update has the bit clear (measured: Flame Demon's body +0x59 = 0x03, his eight
     * wing parts 0x10 and 0x00), and frozen nothing placed it: it stayed where it was on the screen (measured in
     * 07-13: the camera 3 px left, the body still, the wings 3 px with it). Now the stub moves such a part as
     * Aria moves the others. SM_MUT_FROZEN_ON_SCREEN is the check's breakage. */
    if (!(ent[0x59] & 2)) {
        *(volatile s32 *)(ent + 0x40) -= *(volatile s32 *)0x0200A0A0u;
        *(volatile s32 *)(ent + 0x44) -= *(volatile s32 *)0x0200A0A4u;
    }
#endif
}

/* The draw hook, every frame she is drawn: Fusion's frozen row into Aria's row 14 while anything is frozen. */
void sf_palette(void)
{
    u32 k;
    const volatile u16 *src = sm_common_pal + 5 * 16;
    if (!FZ_LIVE)
        return;
    for (k = 0; k < 16; k++) {
        u16 c = src[k];
        F16(ARIA_PALBUF + ROW_FROZEN * 32 + 2 * k) = c;
        F16(0x05000200u + ROW_FROZEN * 32 + 2 * k) = c;
    }
}

/* Her bridge (samus.c plats_snapshot): the frozen enemies' boxes join the standable boxes, up to `max`, the nearest
 * to her first. A box is the enemy's own (the hitbox entry her shots meet, weapons.c enemy_box) in Aria room
 * pixels; left, top, right, bottom, inclusive. Not while she is in one of the poses Fusion lets pass through a
 * frozen sprite (sprite_util.c SpriteUtilCheckSamusPassThroughSprite: a spin with the beam charged, the ledge
 * poses, the Screw Attack, the shinespark, or the Speed Booster running): those are answered as nothing. */
u32 sf_plats(volatile s16 *plats, u32 k, u32 max, int hx, int hy, u32 pose, u32 charge, u32 boost)
{
    u32 i, n = 0, used = 0;
    FZ_PL_FIRST = (u8)k;
    FZ_PL_N = 0;
    for (i = 0; i < FZ_RECS && FZ_LIVE; i++)          /* records whose entity went away (a room change, a delete) */
        if (F8(FZ_REC(i) + 5) && F32(rec_ent(FZ_REC(i))) != (u32)sm_frozen_update)
            rec_free(FZ_REC(i));
    if (!FZ_LIVE || k >= max)
        return k;
    if (pose == 0x18 || pose == 0x19 || pose == 0x1A || pose == 0x1B || pose == 0x1E || pose == 0x24)
        return k;
    if ((pose == 0x0A || pose == 0x0B || pose == 0x15 || pose == 0x16 || pose == 0x1D) ? charge >= 64 : boost != 0)
        return k;
#ifndef SM_MUT_SF_PLATS_OLD
    /* Lane PA (m15-playtest-castle.md 4): one walk of the records instead of one for each box taken. The nearest
     * (max - k) are kept in order as they are met, a nearer one before a farther and, at the same distance, the
     * earlier record first: the order the walk of each box gave (its strict "nearer than the best so far"). Measured
     * with four frozen enemies in 08-09 this function cost 5.1 scanlines a frame. SM_MUT_SF_PLATS_OLD is the walk of
     * before (for the speed measurement). */
    {
        int bd[4], bb[4][4];
        u32 m = max - k, nb = 0, j;
        if (m > 4)
            m = 4;
        for (i = 0; i < FZ_RECS; i++) {
            u32 r = FZ_REC(i), ent;
            volatile const u8 *b;
            int ex, ey, x0, y0, x1, y1, w, h, d;
            if (!F8(r + 5))
                continue;
            ent = rec_ent(r);
            if (F32(ent) != (u32)sm_frozen_update)
                continue;
            b = (volatile const u8 *)(HITBOX_TABLE + 8u * F8(ent + 0x73) + 4u);
            w = b[2];
            h = b[3];
            if (w <= 1 || h <= 1)
                continue;
            ex = *(volatile s16 *)(ent + 0x42) + CAM_X;
            ey = *(volatile s16 *)(ent + 0x46) + CAM_Y;
            if (F8(ent + 0x58) & 0x40) {
                x1 = ex - (int)(signed char)b[0];
                x0 = x1 - w + 1;
            } else {
                x0 = ex + (int)(signed char)b[0];
                x1 = x0 + w - 1;
            }
            if (F8(ent + 0x58) & 0x80) {
                y1 = ey - (int)(signed char)b[1];
                y0 = y1 - h + 1;
            } else {
                y0 = ey + (int)(signed char)b[1];
                y1 = y0 + h - 1;
            }
            d = (hx < x0 ? x0 - hx : hx > x1 ? hx - x1 : 0) + (hy < y0 ? y0 - hy : hy > y1 ? hy - y1 : 0);
            if (d >= 0x7FFF)
                continue;                              /* never nearer than the walk's starting best */
            for (j = 0; j < nb && bd[j] <= d; j++)
                ;
            if (j >= m)
                continue;
            if (nb < m)
                nb++;
            for (u32 q = nb - 1; q > j; q--) {
                bd[q] = bd[q - 1];
                bb[q][0] = bb[q - 1][0]; bb[q][1] = bb[q - 1][1]; bb[q][2] = bb[q - 1][2]; bb[q][3] = bb[q - 1][3];
            }
            bd[j] = d;
            bb[j][0] = x0; bb[j][1] = y0; bb[j][2] = x1; bb[j][3] = y1;
        }
        for (j = 0; j < nb; j++, k++, n++) {
            plats[k * 4] = (s16)bb[j][0];
            plats[k * 4 + 1] = (s16)bb[j][1];
            plats[k * 4 + 2] = (s16)bb[j][2];
            plats[k * 4 + 3] = (s16)bb[j][3];
        }
        (void)used;
    }
#else
    while (k < max) {
        int best = 0x7FFF, bx0 = 0, by0 = 0, bx1 = 0, by1 = 0;
        u32 bi = FZ_RECS;
        for (i = 0; i < FZ_RECS; i++) {
            u32 r = FZ_REC(i), ent;
            volatile const u8 *b;
            int ex, ey, x0, y0, x1, y1, w, h, d;
            if (!F8(r + 5) || (used >> i) & 1)
                continue;
            ent = rec_ent(r);
            if (F32(ent) != (u32)sm_frozen_update)
                continue;
            b = (volatile const u8 *)(HITBOX_TABLE + 8u * F8(ent + 0x73) + 4u);
            w = b[2];
            h = b[3];
            if (w <= 1 || h <= 1)
                continue;
            ex = *(volatile s16 *)(ent + 0x42) + CAM_X;
            ey = *(volatile s16 *)(ent + 0x46) + CAM_Y;
            if (F8(ent + 0x58) & 0x40) {
                x1 = ex - (int)(signed char)b[0];
                x0 = x1 - w + 1;
            } else {
                x0 = ex + (int)(signed char)b[0];
                x1 = x0 + w - 1;
            }
            if (F8(ent + 0x58) & 0x80) {
                y1 = ey - (int)(signed char)b[1];
                y0 = y1 - h + 1;
            } else {
                y0 = ey + (int)(signed char)b[1];
                y1 = y0 + h - 1;
            }
            d = (hx < x0 ? x0 - hx : hx > x1 ? hx - x1 : 0) + (hy < y0 ? y0 - hy : hy > y1 ? hy - y1 : 0);
            if (d < best) {
                best = d; bi = i; bx0 = x0; by0 = y0; bx1 = x1; by1 = y1;
            }
        }
        if (bi == FZ_RECS)
            break;
        used |= 1u << bi;
        plats[k * 4] = (s16)bx0;
        plats[k * 4 + 1] = (s16)by0;
        plats[k * 4 + 2] = (s16)bx1;
        plats[k * 4 + 3] = (s16)by1;
        k++;
        n++;
    }
#endif
    FZ_PL_N = (u8)n;
    if (n)
        FZ_STOOD++;
    return k;
}
