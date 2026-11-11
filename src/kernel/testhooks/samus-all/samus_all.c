/* TEST ONLY. samus-all (docs/design/port-samus-all.md): one unit with all four Samus-in-Aria prototypes merged.
 *   - samus-hero: Samus is THE player. Since stage 1 of the hero ports: hero byte left at 0 and a selector in the
 *     create table (decision H3), one swap a frame, Soma's OAM place and priority, the enemy's own hit handler,
 *     Fusion's sound gated (docs/design/port-samus-all.md). Text below is samus-hero's original header.
 *   - samus-moves: her projectiles (Fusion's ProjectileUpdate, ProjectileDrawAll_False/_True, beam and missile tile
 *     loaders) inside the same swap; the swap window 0x0000-0x0C00 whole (gSpriteData etc. travel with her).
 *   - samus-slopes: exact ground: SamusCheckCollisionAtPosition and ClipdataProcessForSamus replaced (patches.json) by
 *     the bridge of tools/spikes/samus-collision/aria_clip.c, with the samus-hero X_OFF shift applied in cell().
 *   - fix: gSamusUseYVelocityForX (IWRAM 0x03004810, cleared by Fusion's physics every frame; in Aria that word is
 *     IWRAM code) is in the swap window, so Aria's instruction there is no longer overwritten.
 * Extra control (beyond samus-hero's map): CTL+0x40 u8 projectile flags (bit0 update+draw, bit1 one-shot load of
 *   her shot graphics, bit2 hits against Aria enemies; set to 3 at create); CTL+0x41 bit0 slope height under her
 *   centre, bit1 (test) leave 0x03004810 out of the swap as the earlier units did; CTL+0x42 u16 hits; +0x44 s16 HP after the last hit; +0x46 u8 last return; +0x47 u8 last slot;
 *   +0x48 u16 attack type; +0x50 the 8-byte hit record.
 *
 * samus-hero header: */
/* TEST ONLY. Samus as THE player in Aria (docs/design/port-samus-hero.md). Built from samus-proto (Fusion's own Samus
 * code with a narrowed IWRAM swap) and samus-dummy (a third hero through three-entry create and update tables).
 *
 * (Superseded: the hero byte is no longer set to 2.) The first player create (entry 0 of our create table) runs Soma's create for
 * the default fields of slot 0 (sprite, hitbox, flags); slot 0's update is then sall_update, and Soma's update never
 * runs. sall_update, once a frame, from Aria's entity pass:
 *   - reads slot 0's room position; if the engine moved slot 0 since our last write (a door, a room load), Samus is
 *     put there;
 *   - swaps Fusion's IWRAM ranges in (IME 0), feeds Aria's keys, runs SamusUpdatePhysics, SamusUpdateCollisionData
 *     (clipdata answered from Aria's collision map), SamusCallUpdateGraphics and SamusDraw, swaps back;
 *   - writes her position to slot 0 (+0x40/+0x44 screen 16.16, +0x48/+0x4C velocity), scrolls the camera to her,
 *     moves the entities by the scroll, streams the room, runs Aria's animation step and publishes the hurtbox
 *     (IWRAM 0x03001A50), and hides Soma's sprite (+0x58 |= 0x20).
 * The SoftResetCheck hook (sall_aria_draw) then copies her OAM from her buffer into Aria's OAM, but only on frames
 * where the update ran (so not over the pause menu).
 *
 * Control block CTL (EWRAM 0x0203B000):
 *   +0x00 u8 enable (0 = Samus's update only keeps slot 0 still); the unit sets it to 1 at create
 *   +0x01 u8 flags: bit0 init next update; bit4 keys from +0x18 (test) instead of Aria's
 *   +0x04 u32 updates run   +0x08 u16 cost (scanlines)   +0x0A max cost   +0x0C keys fed
 *   +0x10 u32 resyncs (the engine moved slot 0)   +0x14 u8 oam entries   +0x15 u8 updates since the last draw
 *   +0x16 u8 breadcrumb   +0x18 u16 test keys  +0x1A previous   +0x20 s16 last room x written  +0x22 last room y
 *   +0x28 u32 creates   +0x2C u32 updates skipped (not in play)   +0x34 u16 HP last update   +0x38 u32 hurt poses
 *   +0x3C u32 zero word (DMA fill source) */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef signed short s16;
typedef int s32;
typedef void (*entity_fn)(u8 *e);

#define IWRAM_WIN      0x03000000u
#define ARIA_SAVE      0x02030000u
#define SAMUS_BUF      0x02035800u
#define CTL            ((volatile u8 *)0x0203B000u)
#define CTL16(o)       (*(volatile u16 *)(0x0203B000u + (o)))
#define CTLS16(o)      (*(volatile s16 *)(0x0203B000u + (o)))
#define CTL32(o)       (*(volatile u32 *)(0x0203B000u + (o)))
#define ZERO_CLIP      0x0203B100u
#define ZERO_TABLE     0x0203D200u

#define REG_VCOUNT     (*(volatile u16 *)0x04000006u)
#define REG_IME        (*(volatile u16 *)0x04000208u)
#define REG_DMA3SAD    (*(volatile u32 *)0x040000D4u)
#define REG_DMA3DAD    (*(volatile u32 *)0x040000D8u)
#define REG_DMA3CNT    (*(volatile u32 *)0x040000DCu)

#define ARIA_HELD      (*(volatile u16 *)0x02000014u)
#define ARIA_NEW       (*(volatile u16 *)0x02000016u)
#define ARIA_OAM       0x03000C58u
#define CAM_X          (*(volatile u16 *)0x0200A09Au)
#define CAM_Y          (*(volatile u16 *)0x0200A09Eu)
#define PLAYER         ((u8 *)0x020004E4u)

#define F8(a)          (*(volatile u8 *)(a))
#define F16(a)         (*(volatile u16 *)(a))
#define F32(a)         (*(volatile u32 *)(a))
#define E32(e, o)      (*(volatile s32 *)((e) + (o)))
#define gBackgroundsData_pClip   0x0300009Cu
#define gBackgroundsData_clipW   0x030000A0u
#define gBackgroundsData_clipH   0x030000A2u
#define gSubGameMode1            0x03000BE0u
#define gOamData                 0x03000DE8u
#define gButtonInput             0x030011E8u
#define gChangedInput            0x030011ECu
#define gNextOamSlot             0x030011EEu
#define gSamusData               0x03001244u
#define gPreventMovementTimer    0x03001348u
#define gTilemapAndClipPointers  0x03004DDCu
#define gClipdataCodePointer     0x03005318u
#define CLIP_SOLID     0x01000001u
#define SALL_MAGIC     0x53414D55u      /* CTL+0xBC while her swap is in: Fusion's sound gates return (hook.s) */

#define SB(a)          (SAMUS_BUF + ((a) - IWRAM_WIN))
#define S_X            (*(volatile u16 *)SB(gSamusData + 0x16))
#define S_Y            (*(volatile u16 *)SB(gSamusData + 0x18))
#define S_DIR          (*(volatile u16 *)SB(gSamusData + 0x12))
/* Samus's feet (sub-pixel y / 4) sit 1 px above the floor; slot 0's y sits 3 px above it (samus-dummy FEET). */
#define Y_OFF          2
/* Her x is Aria's room x + X_OFF (4 Fusion blocks): Fusion's own code kept her 7 px from the room's left edge
 * (measured at 03-21's left door), so the room is shifted right in her coordinates. */
#define X_OFF          64

extern void sall_SamusInit(void);
extern void sall_SamusUpdatePhysics(void);
extern void sall_SamusUpdateCollisionData(void);
extern void sall_SamusCallUpdateGraphics(void);
extern void sall_SamusDraw(void);
extern void sall_SamusSetPose(u32 pose);
#define ARIA_HP        (*(volatile u16 *)0x0201327Au)
#define SPOSE_HURT_REQUEST 0xFA
extern unsigned sall_aria_collision_at(int x, int y);
extern entity_fn const sall_create_orig[2];
extern void sall_soma_update(u8 *e);          /* cvaos sub_0801B0D8: Soma's update (slot 0 in a plain image) */

extern s16 sall_room_x(u8 *e);
extern s16 sall_room_y(u8 *e);
extern void sall_bg_scroll(s32 bg, s32 dx, s32 dy);
extern void sall_entities_scroll(s32 bg);
extern void sall_room_stream(void);
extern void sall_animate(u8 *e);
extern void sall_player_hurtbox(void);
extern void sall_ProjectileUpdate(void);
extern int sall_aria_damage_enemy(u32 enemy, u32 attacker, const u16 *hit);   /* cvaos sub_0806E218 */
extern void sall_ProjectileDrawAll_False(void);
extern void sall_ProjectileDrawAll_True(void);
extern void sall_ProjectileLoadBeamGraphics(void);
extern void sall_ProjectileLoadMissileGraphics(void);
#define PROJ_TILE      0x340u           /* Aria OBJ tiles 0x340-0x37F: ASSUMED free (samus-moves) */
#define PROJ_PAL       7u
#define PROJ_SAVE      0x0203D400u      /* 2 KiB + 32: Aria VRAM/palette saved around Fusion's loaders; ASSUMED free */
#define PROJ_PALBUF    0x0203DC40u      /* her beam palette row (32 bytes) */

struct CollisionData {
    u32 type; int subPixelX; int subPixelY; u32 unk_C; u16 unk_10; u16 unk_12; int actor; u16 tileX; u16 tileY;
};

static void dma32(u32 src, u32 dst, u32 bytes);

/* ---- The bridge (tools/spikes/samus-collision/aria_clip.c, GPL-3.0-or-later, our own code), on the target ---- */
#define ARIA_TOP       0x01
#define ARIA_BOTTOM    0x02
#define ARIA_FLIP_EFF  0x04
#define ARIA_SLOPE_MASK 0xC0
#define ARIA_FULL16    0xFF
#define FCLIP_AIR 0
#define FCLIP_SOLID 1
#define FCLIP_LEFT_STEEP 2
#define FCLIP_RIGHT_STEEP 3
#define FCLIP_LEFT_UPPER_SLIGHT 4
#define FCLIP_LEFT_LOWER_SLIGHT 5
#define FCLIP_RIGHT_LOWER_SLIGHT 6
#define FCLIP_RIGHT_UPPER_SLIGHT 7
#define FCLIP_PASS_THROUGH_BOTTOM 12
#define FCLIP_SOLID_FLAG (1u << 24)
#define FSLOPE_NONE 0
#define FSLOPE_STEEP 1
#define FSLOPE_SLIGHT 2
#define FKEY_RIGHT (1 << 4)
#define FKEY_LEFT (1 << 5)

static unsigned cell(int x, int y)
{
    /* Her x is Aria's room x + X_OFF (samus-hero); left of the room's first column is air. */
    x -= X_OFF;
    if (x < 0)
        return 0;
    return sall_aria_collision_at(x, y) & 0xFF;
}
static int is_slope(unsigned b) { return (b & ARIA_SLOPE_MASK) != 0; }

static int slope_off(unsigned b, int x)
{
    int base = (b & 0x30) >> 3, xx;
    if (!is_slope(b))
        return base;
    xx = (b & ARIA_FLIP_EFF) ? (7 - (x & 7)) : (x & 7);
    return base + (xx >> ((b >> 6) - 1));
}

static int floor_solid_px(int x, int y)
{
    unsigned b = cell(x, y);
    if (!(b & ARIA_TOP))
        return 0;
    if (b == ARIA_FULL16 || !is_slope(b) || (b & ARIA_BOTTOM))
        return 1;
    return (y & 7) >= slope_off(b, x);
}

static u32 fusion_slope_type(unsigned b)
{
    int upper = ((b & 0x30) >> 3) < 4 || (b >> 6) == 1;
    if ((b >> 6) == 1)
        return (b & ARIA_FLIP_EFF) ? FCLIP_RIGHT_STEEP : FCLIP_LEFT_STEEP;
    if (b & ARIA_FLIP_EFF)
        return upper ? FCLIP_RIGHT_UPPER_SLIGHT : FCLIP_RIGHT_LOWER_SLIGHT;
    return upper ? FCLIP_LEFT_UPPER_SLIGHT : FCLIP_LEFT_LOWER_SLIGHT;
}

static u32 clip_at(int x, int y)
{
    unsigned b = cell(x, y);
    if (b == ARIA_FULL16)
        return FCLIP_SOLID | FCLIP_SOLID_FLAG;
    if (is_slope(b)) {
        if (b & ARIA_BOTTOM)
            return FCLIP_SOLID | ((y & 7) <= slope_off(b, x) ? FCLIP_SOLID_FLAG : 0);
        if (b & ARIA_TOP)
            return fusion_slope_type(b) | ((y & 7) >= slope_off(b, x) ? FCLIP_SOLID_FLAG : 0);
        return FCLIP_AIR;
    }
    if (b & ARIA_BOTTOM)
        return FCLIP_SOLID | FCLIP_SOLID_FLAG;
    if (b & ARIA_TOP)
        return FCLIP_PASS_THROUGH_BOTTOM;
    return FCLIP_AIR;
}

/* Replaces ClipdataProcessForSamus (Fusion 0x08068B1C). No room bounds: Aria's lookup clamps to the layer. */
u32 sall_clip_for_samus(u16 ySub, u16 xSub)
{
    return clip_at(xSub >> 2, ySub >> 2);
}

/* Replaces SamusCheckCollisionAtPosition (Fusion 0x0800A4E0): same contract, exact on Aria's cells. */
u32 sall_check_collision_at(u16 xSub, u16 ySub, u16 *pNextX, u16 *pNextY, u16 *pKind)
{
    int x = xSub >> 2, y = ySub >> 2;
    unsigned b = cell(x, y);
    u32 clip = clip_at(x, y);
    u32 result = FSLOPE_NONE;

    *pKind = (clip & FCLIP_SOLID_FLAG) ? FCLIP_SOLID : FCLIP_AIR;
    if ((clip & 0xFF) == FCLIP_PASS_THROUGH_BOTTOM)
        *pKind = 16; /* COLLISION_PASS_THROUGH_BOTTOM */

    if (is_slope(b) && (b & ARIA_TOP) && !(b & ARIA_BOTTOM)) {
        int base = (b & 0x30) >> 3, shift = (b >> 6) - 1, xi;
        *pNextY = (u16)(((y & ~7) + slope_off(b, x)) * 4);
        xi = ((y & 7) - base) << shift;
        xi = xi < 0 ? 0 : (xi > 7 ? 7 : xi);
        if (b & ARIA_FLIP_EFF)
            xi = 7 - xi;
        *pNextX = (u16)(((x & ~7) + xi) * 4);
        result = ((b >> 6) == 1 ? FSLOPE_STEEP : FSLOPE_SLIGHT) | ((b & ARIA_FLIP_EFF) ? FKEY_RIGHT : FKEY_LEFT);
        if (CTL[0x41] & 1) {
            /* Option (CTL+0x2A bit0): Fusion probes slopes at a foot edge (x +-30 sub-px, mf sSamusCollisionOffsets),
             * so she stands at the edge's height, up to 7.5 px off the surface under her centre on a 1:1 slope.
             * Answer the surface under her centre instead when the probe is within her half-width of it. */
            int cx = F16(gSamusData + 0x16), d = (int)xSub - cx, k;
            if (d >= -32 && d <= 32) {
                cx >>= 2;
                for (k = -10; k <= 10; k++)
                    if (floor_solid_px(cx, y + k)) {
                        *pNextY = (u16)((y + k) * 4);
                        break;
                    }
            }
        }
    } else {
        /* exact top of the floor-solid run holding the point, but never above the top of Fusion's 16 px block
         * that holds it (Fusion's own answer is that block top; walking further lets her climb walls: measured,
         * 480 px up a wall in castle corridor 00-00 with a 64 px limit). Whole flat cells are skipped in one step. */
        int top = y, lim = y & ~15;
        while (top > lim && floor_solid_px(x, top - 1)) {
            unsigned c = cell(x, top - 1);
            if (!is_slope(c) || (c & ARIA_BOTTOM))
                top = (top - 1) & ~7;
            else
                top--;
        }
        if (!floor_solid_px(x, y)) {
            /* An air point. Fusion answers the top of its 16 px block, and callers that probed 16 px above a solid
             * point add 16 px back to get the solid block's top (mf samus.c: nextY + BLOCK_SIZE - ONE_SUB_PIXEL).
             * Answer (the exact floor top within 16 px below) - 16 px, so that sum is the exact step top (measured:
             * without this she walked into a 13 px step in bound-00-07 and stood inside it). */
            int d = 1, found = 0;
            while (d <= 16) {
                if (!(cell(x, y + d) & ARIA_TOP)) {
                    d += 8 - ((y + d) & 7);            /* a cell with no top: skip to the next cell */
                    continue;
                }
                if (floor_solid_px(x, y + d)) {
                    top = y + d - 16;
                    found = 1;
                    break;
                }
                d++;
            }
            if (!found)
                top = y & ~15;
        }
        *pNextY = (u16)(top * 4);
        *pNextX = (u16)((x & ~7) * 4);
    }
    return result;
}

/* Runs inside the swap. Fusion's loaders DMA to OBJ tiles 0x80-0xBF and OBJ palette row 2; those are Aria's, so they
 * are saved first, the loaded tiles and palette copied to PROJ_TILE and PROJ_PALBUF, and Aria's restored. */
static void load_proj_gfx(void)
{
    dma32(0x06010000u + 0x80 * 32, PROJ_SAVE, 0x800);
    dma32(0x05000200u + 2 * 32, PROJ_SAVE + 0x800, 32);
    sall_ProjectileLoadBeamGraphics();
    sall_ProjectileLoadMissileGraphics();
    dma32(0x06010000u + 0x80 * 32, 0x06010000u + PROJ_TILE * 32, 0x800);
    dma32(0x05000200u + 2 * 32, PROJ_PALBUF, 32);
    dma32(PROJ_SAVE, 0x06010000u + 0x80 * 32, 0x800);
    dma32(PROJ_SAVE + 0x800, 0x05000200u + 2 * 32, 32);
}

/* samus-moves step 3, CTL offsets moved (+0x1F -> +0x40 etc.); original comment: */
/* Step 3 (CTL+0x1F bit2): her live projectiles against Aria's room entities (slots 0x1B-0x48, 0x84 bytes each from
 * 0x020004E4; diamondsoul aos-kb.md section 2). An entity counts when its update pointer is set and HP (+0x34) > 0. Its
 * box is ASSUMED: 16 px wide around its x (+0x42) and 32 px up from its y (+0x46), screen pixels + camera = room
 * pixels. On overlap, and when its white-flash counter (+0x2D) is 0, Aria's own DamageEnemy (vanilla 0x0806E218,
 * cvaos sub_0806E218: GetPlayerDamage(hit[2]), weakness/resistance, flash 8, HP -= damage, returns 1 when HP <= 0)
 * is called with Soma's entity as the attacker and a hit record {elements 0, 0, attack type CTL+0x26} at CTL+0x28; the
 * projectile is then removed. CTL+0x20 u16 hits so far, CTL+0x22 s16 HP after the last hit, CTL+0x24 u8 last
 * return, CTL+0x25 u8 last entity slot. Death handling (the caller's follow-up in Aria's hit pass) is not done. */
static void hit_aria_enemies(void)
{
    u32 i, e, fn;
    volatile u16 *hit = (volatile u16 *)(0x0203B000u + 0x50);   /* CTL+0x28: the hit record */
    for (i = 0; i < 16; i++) {
        volatile u8 *pr = (volatile u8 *)(SAMUS_BUF + 0x960 + i * 0x20);
        int px, py;
        if (!(pr[0] & 1))
            continue;
        px = *(volatile u16 *)(pr + 0xA) / 4 - X_OFF;   /* her x is Aria x + X_OFF */
        py = *(volatile u16 *)(pr + 0x8) / 4;
        for (e = 0x1B; e <= 0x48; e++) {
            u32 ent = 0x020004E4u + e * 0x84;
            int ex, ey;
            if (!*(volatile u32 *)ent || *(volatile s16 *)(ent + 0x34) <= 0)
                continue;
            ex = *(volatile s16 *)(ent + 0x42) + CAM_X;
            ey = *(volatile s16 *)(ent + 0x46) + CAM_Y;
            if (px < ex - 8 || px > ex + 8 || py < ey - 32 || py > ey)
                continue;
            if (*(volatile u8 *)(ent + 0x2D))
                continue;
            hit[0] = 0; hit[1] = 0; hit[2] = CTL16(0x48); hit[3] = 0;
            /* The enemy's own "hit by the player" handler (entity +0x80, installed by sub_0804277C with +0x7C, its
             * contact handler: cvaos asm). Zombie-type handlers (e.g. sub_080C140C) call DamageEnemy and, when it
             * returns 1, run the enemy's death (sub_080683BC, state +0x0A = 2). CTL+0x41 bit7 (test) calls
             * DamageEnemy alone, as before (hits, no death). */
            fn = *(volatile u32 *)(ent + 0x80);
            if (fn && !(CTL[0x41] & 0x80)) {
                ((void (*)(u32, u32, const u16 *))fn)(ent, 0x020004E4u, (const u16 *)hit);
                CTL[0x46] = *(volatile s16 *)(ent + 0x34) <= 0;
                CTL[0x4A]++;                           /* CTL+0x4A u8: hits through the enemy's handler */
            } else
                CTL[0x46] = (u8)sall_aria_damage_enemy(ent, 0x020004E4u, (const u16 *)hit);
            CTL16(0x42)++;
            CTL16(0x44) = *(volatile u16 *)(ent + 0x34);
            CTL[0x47] = (u8)e;
            pr[0] = 0;
            break;
        }
    }
}

static void create0(u8 *e);
static void create1(u8 *e);
static void hero_create(u8 *e);
void sall_update(u8 *e);

/* Decision H3: the hero byte 0x02013266 (Aria's JuliusMode / currentCharacter) stays 0, so every reader of it
 * takes Soma's branch (START opens the menu only when it is 0: cvaos GameModeInGameUpdate). Entry 0 of the create
 * table asks the selector which routine the player slot gets. The selector is CTL+0xBA here (0 = Samus, this unit's
 * default, so a cleared block means Samus; 1 = Soma); the kernel's active-hero byte (decision H1) replaces it. */
#define SELECT_SOMA    (CTL[0xBA] == 1)
entity_fn const sall_create_table[2] = {create0, create1};

static void dma32(u32 src, u32 dst, u32 bytes)
{
    REG_DMA3SAD = src;
    REG_DMA3DAD = dst;
    REG_DMA3CNT = (bytes >> 2) | 0x84000000u;
    (void)REG_DMA3CNT;
}

static void dma16(u32 src, u32 dst, u32 bytes)
{
    REG_DMA3SAD = src;
    REG_DMA3DAD = dst;
    REG_DMA3CNT = (bytes >> 1) | 0x80000000u;
    (void)REG_DMA3CNT;
}

static void dma32_fill0(u32 dst, u32 bytes)
{
    /* Source: a zero word in the control block (a static const here read as 0xFFFF words: measured). */
    CTL32(0x3C) = 0;
    REG_DMA3SAD = 0x0203B03Cu;
    REG_DMA3DAD = dst;
    REG_DMA3CNT = (bytes >> 2) | 0x85000000u;
    (void)REG_DMA3CNT;
}

/* As samus-proto rung 3b: Fusion's clipdata queries answered from Aria's collision map (low bits 0-1 = solid). */
u32 sall_clip_for_samus(u16 ySub, u16 xSub);
u32 sall_clip(struct CollisionData *c)
{
    int x = c->tileX * 16 + (c->subPixelX >> 2), y = c->tileY * 16 + (c->subPixelY >> 2);
    unsigned b;
    /* Left of the room's first column is air (Aria's lookup clamps to the room, which kept her 7 px from the left
     * door of 03-21: measured). Fusion's tile x of a negative position wraps to a large unsigned value. */
    (void)b;
    return sall_clip_for_samus((u16)(y * 4), (u16)(x * 4));   /* bridge (samus-slopes); X_OFF applied in cell() */
}

/* The narrowed IWRAM window of samus-proto (CTL+0x1E = 1 there), about 3 KiB. */
static const u16 narrow[][2] = {
    {0x0000, 0x0C00}, {0x0DE8, 0x1500}, {0x4810, 0x4814}, {0x4D00, 0x4E00}, {0x5300, 0x5400},
};

static void swap(int in)
{
    u32 i, a, n;
    for (i = 0; i < sizeof narrow / sizeof narrow[0]; i++) {
        if (i == 2 && (CTL[0x41] & 2))
            continue;                                  /* test switch: leave 0x03004810 out (the old defect) */
        a = narrow[i][0];
        n = narrow[i][1] - a;
        if (in) {
            dma32(IWRAM_WIN + a, ARIA_SAVE + a, n);
            dma32(SAMUS_BUF + a, IWRAM_WIN + a, n);
        } else {
            dma32(IWRAM_WIN + a, SAMUS_BUF + a, n);
            dma32(ARIA_SAVE + a, IWRAM_WIN + a, n);
        }
    }
}

static void create0(u8 *e)
{
    if (SELECT_SOMA) {
        sall_create_orig[0](e);
        return;
    }
    *(entity_fn *)e = (entity_fn)sall_update;   /* EntityCreateInRange gave slot 0 Soma's update; hers replaces it */
    hero_create(e);
}

static void create1(u8 *e)
{
    sall_create_orig[1](e);
}

static void hero_create(u8 *e)
{
    entity_fn upd = *(entity_fn *)e;
    sall_create_orig[0](e);   /* Soma's defaults (entry 0 may be the Aria unit's arrival wrapper) */
    *(entity_fn *)e = upd;
    E32(e, 0x48) = 0;
    E32(e, 0x4C) = 0;
    CTL32(0x28)++;
    CTL[0] = 1;
    CTL[1] |= 1;
    CTL[0x40] = 1 | 2;                                 /* projectiles on; load their graphics once */
    CTL[0xB4] = 2;                                     /* her priority until Soma's entries are seen */
}

/* Per-segment cost (CTL+0x60.. u8 last scanlines, CTL+0x98.. u8 max), segments: 0 swap in, 1 physics, 2 collision,
 * 3 SamusCallUpdateGraphics, 7 ProjectileUpdate + draw-false, 8 SamusDraw + draw-true, 4 swap out,
 * 5 Aria's camera, streaming, animation, hurtbox, 6 hit pass. */
#define seg_v CTL16(0x5C)
static void seg(int i)
{
    u16 v = REG_VCOUNT, p = seg_v, d = (u16)(v >= p ? v - p : v + 228 - p);
    CTL[0x60 + i] = (u8)d;
    if (d > CTL[0x98 + i])
        CTL[0x98 + i] = (u8)d;
    seg_v = v;
}

void sall_update(u8 *e)
{
    u16 ime, v0, v1, cost, keys, newk;
    s32 rx, ry, nx, ny, sx, sy, ox, oy;

    if (CTL[0] != 1)
        return;
    /* Only in play (Aria's menu/state byte 0x02000064 == 1): not during the arrival's room load. */
    if (*(volatile u8 *)0x02000064u != 1) {
        CTL32(0x2C)++;
        return;
    }
    v0 = REG_VCOUNT;
    seg_v = v0;
    keys = ARIA_HELD;
    newk = ARIA_NEW;
    if (CTL[1] & 0x10) {
        keys = CTL16(0x18);
        newk = keys & ~CTL16(0x1A);
        CTL16(0x1A) = keys;
    }
    /* CTL+0xBB bit2 (test, off by default): at HP 0 slot 0 is handed to Soma's own update (vanilla 0x0801B0D8, the
     * update a plain image has in slot 0), which runs Aria's death (state 0x10), game over and the kernel's restore.
     * Measured (verifier, 2026-11-11): without it she stands at HP 0 and play goes on; with it Aria's game over
     * follows and the restore brings her back with full HP, but the death drawn is Soma's (his death frames, blood).
     * CTL+0xC0 u32 counts the hand-overs. */
    if ((CTL[0xBB] & 4) && ARIA_HP == 0) {
        *(entity_fn *)e = sall_soma_update;
        CTL32(0xC0)++;
        return;
    }
    rx = sall_room_x(e);
    ry = sall_room_y(e);

    if (CTL[1] & 1) {
        /* Her buffers are cleared here, in play, not at create: the arrival's room load uses this EWRAM as scratch
         * (measured: her buffer held 0xFFFF words after the create of a cold-boot arrival). */
        dma32_fill0(SAMUS_BUF, 0x5630);
        dma32_fill0(ZERO_CLIP, 0x2200);
    }
    ime = REG_IME;
    REG_IME = 0;
    swap(1);
    if (!(CTL[0x41] & 0x40))                           /* CTL+0x41 bit6 (test): leave the gates open */
        CTL32(0xBC) = SALL_MAGIC;                      /* Fusion's sound gates return at once (hook.s) */
    seg(0);
    if (CTL[1] & 1) {
        CTL[1] &= ~1;
        F32(gBackgroundsData_pClip) = ZERO_CLIP;
        F16(gBackgroundsData_clipW) = 64;
        F16(gBackgroundsData_clipH) = 64;
        F32(gTilemapAndClipPointers + 0) = ZERO_CLIP;
        F32(gTilemapAndClipPointers + 4) = ZERO_TABLE;
        F32(gTilemapAndClipPointers + 8) = ZERO_TABLE;
        F32(gClipdataCodePointer) = (u32)sall_clip;
        F16(gSubGameMode1) = 2;
        F16(gPreventMovementTimer) = 0;
        sall_SamusInit();
        F8(gSamusData + 1) = 0;
        F16(gSamusData + 0x12) = (PLAYER[0x58] & 0x40) ? 0x20 : 0x10;
        CTLS16(0x20) = (s16)(rx + 100);   /* force the resync below */
    }
    if (rx != CTLS16(0x20) || ry != CTLS16(0x22)) {
        /* The engine moved slot 0 (door, room load, or the first frame): Samus goes where slot 0 is. */
        F16(gSamusData + 0x16) = (u16)((rx + X_OFF) * 4);
        F16(gSamusData + 0x18) = (u16)((ry + Y_OFF) * 4);
        CTL32(0x10)++;
    }
    ox = (F16(gSamusData + 0x16) >> 2) - X_OFF;
    oy = F16(gSamusData + 0x18) >> 2;
    F16(gButtonInput) = keys;
    F16(gChangedInput) = newk;
    CTL16(0x0C) = keys;
    /* Rung 3, HP-word proxy: her energy is Aria's HP word (0x0201327A), which Aria's enemy hit code lowers against the
     * hurtbox we publish. A drop since the last update gives her Fusion's own hurt pose (knockback, and the
     * invincibility timer Fusion's hurt pose sets). */
    if (ARIA_HP < CTL16(0x34)) {
        sall_SamusSetPose(SPOSE_HURT_REQUEST);
        CTL32(0x38)++;
    }
    CTL16(0x34) = ARIA_HP;
    /* Aria's invulnerability counter of the player (slot 0 +0x1E, u8), as Soma's update keeps it (cvaos sub_0801B0D8
     * at 0x0801CCC0-0x0801CD00): down by one a frame; when it reaches 0 the six hit-record bytes +0x74..+0x76 and
     * +0x78..+0x7A are cleared; while bit0 of the EWRAM word 0x0200042C is set it is held at 2. Nothing counted it
     * down under her update, so the 1 left by the room's arrival made her untouchable for good (verifier, 2026-11-11:
     * no enemy hit her in 1500 frames among zombies; with this, a zombie hit). CTL+0xBB bit1 (test) leaves it out. */
    if (!(CTL[0xBB] & 2)) {
        u8 inv = e[0x1E];
        if (inv) {
            e[0x1E] = --inv;
            if (!inv) {
                e[0x74] = 0; e[0x75] = 0; e[0x76] = 0;
                e[0x78] = 0; e[0x79] = 0; e[0x7A] = 0;
            }
        }
        if (F32(0x0200042Cu) & 1)
            e[0x1E] = 2;
    }
    CTL[0x16] = 1;
    sall_SamusUpdatePhysics();
    seg(1);
    CTL[0x16] = 2;
    sall_SamusUpdateCollisionData();
    seg(2);
    nx = (F16(gSamusData + 0x16) >> 2) - X_OFF;
    ny = (F16(gSamusData + 0x18) >> 2) - Y_OFF;

    /* Her OAM, built in the same swap against the camera as it is now (before this frame's scroll); sall_aria_draw
     * moves the entries by the scroll that follows (CTL+0x58/+0x5A hold the camera drawn against). One swap a frame
     * instead of two (the second swap cost as much as the first: measured, docs/design/port-samus-all.md). */
    CTL[0x16] = 3;
    F8(gNextOamSlot) = 0;
    CTL16(0x58) = CAM_X;
    CTL16(0x5A) = CAM_Y;
    F16(0x03001228u) = (u16)((CAM_X + X_OFF) * 4);
    F16(0x0300122Au) = (u16)(CAM_Y * 4);
    if (CTL[0x40] & 2) {
        CTL[0x40] &= ~2;
        load_proj_gfx();
    }
    sall_SamusCallUpdateGraphics();
    seg(3);
    /* Fusion's order (mf src/in_game.c): graphics, ProjectileUpdate, draw-false, SamusDraw, draw-true.
     * Skipped while nothing is asked of it: no projectile alive, none requested (gSamusData.newProjectile, +0x09) and
     * no charge (+0x0C). Measured: ProjectileUpdate + draw-false cost 20 scanlines a frame with no projectile alive.
     * CTL+0x41 bit3 (test) runs them every frame as before. Not covered: the charged-missile particle and power bombs
     * (neither is reachable in this unit: no charge or power bomb equipment is given). */
    if ((CTL[0x40] & 1) && !(CTL[0x41] & 8)) {
        u32 k, alive = F8(gSamusData + 0x09) | F8(gSamusData + 0x0C);
        for (k = 0; k < 16 && !alive; k++)
            alive = F8(0x03000960u + k * 0x20) & 1;
        if (!alive)
            CTL[0x40] |= 0x80;
        else
            CTL[0x40] &= ~0x80;
    } else
        CTL[0x40] &= ~0x80;
    if ((CTL[0x40] & 0x81) == 1) {
        CTL[0x16] = 5;
        sall_ProjectileUpdate();
        sall_ProjectileDrawAll_False();
    }
    seg(7);
    CTL[0x16] = 4;
    sall_SamusDraw();
    if ((CTL[0x40] & 0x81) == 1)
        sall_ProjectileDrawAll_True();
    seg(8);
    CTL[0x16] = 0;
    CTL32(0xBC) = 0;
    swap(0);
    REG_IME = ime;
    seg(4);

    /* Slot 0 follows her; the camera follows slot 0 as Soma's update would scroll it (samus-dummy). */
    sx = nx - CAM_X;
    sy = ny - CAM_Y;
    E32(e, 0x40) = sx << 16;
    E32(e, 0x44) = sy << 16;
    E32(e, 0x48) = (nx - ox) << 16;
    E32(e, 0x4C) = (ny - oy + Y_OFF) << 16;
    if (S_DIR & 0x20)
        e[0x58] |= 0x40;
    else
        e[0x58] &= ~0x40;
    sall_bg_scroll(1, (sx - 120) << 16, (sy - 112) << 16);
    sall_entities_scroll(1);
    sall_room_stream();
    /* Soma's animation step uploads his frame's tiles into slot F (tiles 0x390..), which is half of her tile window:
     * measured, her strips 0-1 differed from their source on frames where his animation advanced. It runs only with
     * CTL+0x41 bit4 (test). */
    if (CTL[0x41] & 0x10)
        sall_animate(e);
    sall_player_hurtbox();
    /* Soma's entries are emitted by Aria's sprite pass and replaced by hers in sall_aria_draw (his place in OAM and
     * his priority); CTL+0x41 bit5 (test) hides them as before. */
    if (CTL[0x41] & 0x20)
        e[0x58] |= 0x20;
    else
        e[0x58] &= ~0x20;
    CTLS16(0x20) = (s16)sall_room_x(e);
    CTLS16(0x22) = (s16)sall_room_y(e);
    seg(5);

    if (CTL[0x40] & 4)
        hit_aria_enemies();
    seg(6);
    CTL[0x15]++;

    v1 = REG_VCOUNT;
    cost = (u16)(v1 >= v0 ? v1 - v0 : v1 + 228 - v0);
    CTL16(0x08) = cost;
    if (cost > CTL16(0x0A))
        CTL16(0x0A) = cost;
    CTL32(0x04)++;
}

/* As samus-proto draw_into_aria: her tiles to OBJ tile 0x380 + n, palette to OBJ row 6, OAM in the last entries. */
#define DRAW_TILE      0x380u
#define DRAW_PAL       6u
#define GFX            SB(0x0300129Cu)

/* Her tiles are copied every frame (in VBlank, after Aria's own transfers). With CTL+0x41 bit2 (test) they are
 * copied only when the source changes or at a resync; measured: something of Aria's then rewrites her strips 0-1
 * (tiles 0x380-0x3BF, slot F's half included) between copies, so that mode garbles her (port-samus-all.md). CTL+0x78.. holds the last source of each of the six parts;
 * CTL+0xA8.. u16 its length; CTL+0x1C u32 counts parts copied. */
static void gfx_part(int k, u32 ptr_off, u32 len_off, u32 fusion_tile)
{
    u32 src = *(volatile u32 *)(GFX + ptr_off);
    u32 len = *(volatile u16 *)(GFX + len_off);
    if (!src || !len || len > 0x400)
        return;
    if (!CTL[0x17] && CTL32(0x78 + 4 * k) == src)
        return;
    CTL32(0x78 + 4 * k) = src;
    CTL16(0xA8 + 2 * k) = (u16)len;
    CTL32(0x1C)++;
    /* 16-bit DMA, as Fusion's own VBlank copy (mf src/in_game.c DMA3_COPY_16): her graphics in ROM are only halfword
     * aligned (measured: body parts at 0x082B75B6 / 0x082B7636 standing), and a 32-bit DMA rounds the source down to
     * a word, which shifted her upper body by 2 bytes (garbled head and arm; verifier, 2026-11-11). CTL+0x41 bit2 is
     * taken; the old 32-bit copy comes back with CTL+0xBB bit0 (test). */
    if (CTL[0xBB] & 1)
        dma32(src, 0x06010000u + (DRAW_TILE + fusion_tile) * 32, len);
    else
        dma16(src, 0x06010000u + (DRAW_TILE + fusion_tile) * 32, len);
}

/* One of her OAM entries in Aria's terms: moved by the scroll since it was built, tiles mapped (body 0-0x7F ->
 * 0x380+, projectiles 0x80-0xBF -> PROJ_TILE+), her palette rows, the given priority. */
static void her_entry(volatile u16 *src, s32 dx, s32 dy, u32 prio, u16 *o0, u16 *o1, u16 *o2)
{
    u16 t = src[2] & 0x3FF, pal = src[2] >> 12;
    u16 a0 = src[0], a1 = src[1];
    *o0 = (u16)((a0 & 0xFF00) | ((a0 + dy) & 0xFF));
    *o1 = (u16)((a1 & 0xFE00) | ((a1 + dx) & 0x1FF));
    t = t < 0x80 ? (u16)(t + DRAW_TILE) : (u16)((t - 0x80 + PROJ_TILE) & 0x3FF);
    *o2 = (u16)(t | (prio << 10) | ((pal ? PROJ_PAL : DRAW_PAL) << 12));
}

/* Soma's own entries, as Aria's sprite pass emitted them for slot 0 this frame: tiles in slot F (0x390-0x39F and the
 * rows below, i.e. tile >= 0x380 with bit 4 set; slot table 0x02012FF0 entry 15, base 0x390: measured) and not
 * hidden. Their place in OAM and their priority are where Aria puts the player in this room (measured: priority 1 in
 * castle corridor 00-00, 2 in dance hall 03-20, OAM indices 3-4 in both). She takes that place and that priority;
 * Soma's entries are dropped; every other Aria entry keeps its order (attr0-2 move, attr3 = the affine parameters stay
 * put). When no Soma entry is found (off screen) she goes first, at the last priority seen. CTL+0xB4 u8 priority
 * used, +0xB5 u8 index, +0xB6 u8 Soma entries found, +0xB7 u8 Aria entries dropped off the end, +0xB8 u8 cost
 * of this placement in scanlines, +0xB9 its maximum. */
static int soma_entry(u16 a0, u16 a2)
{
    u16 t = a2 & 0x3FF;
    return (a0 & 0x300) != 0x200 && t >= 0x380 && (t & 0x10);
}

/* Aria's unused OAM entries are attr0 0, attr1 0x1E0 (x 480), from the end of its list to 127: measured in castle
 * corridor 00-00. In place: Aria's entries after Soma's move by (n - Soma's count), attr0-1 as one word and attr2;
 * then the shadow goes to OAM by one DMA (attr3 is the shadow's own). Measured: a first version that copied all 128
 * entries through a buffer with volatile accesses cost 44 scanlines in VBlank and halved Aria's frame rate. */
static void place_in_soma_order(volatile u16 *src, u32 n, s32 dx, s32 dy)
{
    u16 *sh = (u16 *)ARIA_OAM;
    u32 i, end, i0 = 128, ns = 0, prio = CTL[0xB4], drop = 0;
    s32 shift, k;
    for (i = 0; i < 128; i++) {
        u16 a0 = sh[i * 4], a2 = sh[i * 4 + 2];
        if (a0 == 0 && sh[i * 4 + 1] == 0x1E0)
            break;
        if (i0 == 128 && soma_entry(a0, a2)) {
            i0 = i;
            prio = (a2 >> 10) & 3;
        }
        if (i0 != 128 && i == i0 + ns && soma_entry(a0, a2))
            ns++;
    }
    end = i;
    if (i0 == 128)
        i0 = CTL[0xB5] < end ? CTL[0xB5] : end;
    shift = (s32)n - (s32)ns;
    if (shift > 0) {
        for (k = (s32)end - 1; k >= (s32)(i0 + ns); k--) {
            s32 d = k + shift;
            if (d >= 128) {
                drop++;
                continue;
            }
            *(u32 *)(sh + d * 4) = *(u32 *)(sh + k * 4);
            sh[d * 4 + 2] = sh[k * 4 + 2];
        }
    } else if (shift < 0) {
        for (k = (s32)(i0 + ns); k < (s32)end; k++) {
            *(u32 *)(sh + (k + shift) * 4) = *(u32 *)(sh + k * 4);
            sh[(k + shift) * 4 + 2] = sh[k * 4 + 2];
        }
        for (k = (s32)end + shift; k < (s32)end; k++) {
            sh[k * 4] = 0;
            sh[k * 4 + 1] = 0x1E0;
        }
    }
    for (i = 0; i < n && i0 + i < 128; i++) {
        u16 a0, a1, a2;
        her_entry(src + i * 4, dx, dy, prio, &a0, &a1, &a2);
        sh[(i0 + i) * 4] = a0;
        sh[(i0 + i) * 4 + 1] = a1;
        sh[(i0 + i) * 4 + 2] = a2;
    }
    dma32(ARIA_OAM, 0x07000000u, 0x400);
    CTL[0xB4] = (u8)prio;
    CTL[0xB5] = (u8)i0;
    CTL[0xB6] = (u8)ns;
    CTL[0xB7] = (u8)drop;
    CTL[0x14] = (u8)n;
}

void sall_aria_draw(void)
{
    u32 n, i, len;
    s32 dx, dy;
    volatile u16 *src, *shadow, *oam;
    if (CTL[0] != 1 || *(entity_fn *)PLAYER != (entity_fn)sall_update || CTL[0x15] == 0)
        return;
    CTL[0x15] = 0;
    if (CTL[0x41] & 0x20)
        PLAYER[0x58] |= 0x20;                          /* test (old placement): Soma's entries not emitted */
    /* As samus-gfx: claim Aria's OBJ slot B (tiles 0x380, slot table 0x02012FF0 + 0xB * 8) when it is free, so
     * enemies loaded later do not stream their tiles over hers. */
    if (*(volatile u8 *)(0x02012FF0u + 0xB * 8) == 0) {
        *(volatile u8 *)(0x02012FF0u + 0xB * 8) = 1;
        *(volatile u8 *)(0x02012FF0u + 0xB * 8 + 1) = 1;
        *(volatile u8 *)(0x02012FF0u + 0xB * 8 + 2) = 1;
    }
    if (CTL32(0x10) != CTL32(0x90)) {
        CTL32(0x90) = CTL32(0x10);
        CTL[0x17] = 1;                                 /* resync since the last draw: copy every part */
    }
    if (!(CTL[0x41] & 4))
        CTL[0x17] = 1;                                 /* copy every frame unless CTL+0x41 bit2 (test) */
    gfx_part(0, 0x04, 0x08, 0);
    gfx_part(1, 0x0C, 0x10, 32);
    gfx_part(2, 0x14, 0x18, 20);
    gfx_part(3, 0x1C, 0x20, 52);
    gfx_part(4, 0x30, 0x34, 64);
    gfx_part(5, 0x38, 0x3C, 96);
    CTL[0x17] = 0;
    len = *(volatile u16 *)SB(0x03004D88u);
    if (len > 32)
        len = 32;
    if (len) {
        dma32(SB(0x03004D28u), 0x020121DCu + DRAW_PAL * 32, len & ~3u);
        dma32(SB(0x03004D28u), 0x05000200u + DRAW_PAL * 32, len & ~3u);
    }
    dma32(PROJ_PALBUF, 0x020121DCu + PROJ_PAL * 32, 32);
    dma32(PROJ_PALBUF, 0x05000200u + PROJ_PAL * 32, 32);
    n = *(volatile u8 *)SB(gNextOamSlot);
    if (n > 32)
        n = 32;
    src = (volatile u16 *)SB(gOamData);
    dx = (s32)CTL16(0x58) - (s32)CAM_X;               /* the scroll since her OAM was built */
    dy = (s32)CTL16(0x5A) - (s32)CAM_Y;
    if (CTL[0x41] & 0x20) {
        /* Test (the old placement): the last n entries, Fusion's own priority bits. */
        (void)0;
        shadow = (volatile u16 *)(ARIA_OAM + (128 - n) * 8);
        oam = (volatile u16 *)(0x07000000u + (128 - n) * 8);
        for (i = 0; i < n * 4; i += 4) {
            u16 a0, a1, a2;
            her_entry(src + i, dx, dy, (src[i + 2] >> 10) & 3, &a0, &a1, &a2);
            shadow[i] = oam[i] = a0;
            shadow[i + 1] = oam[i + 1] = a1;
            shadow[i + 2] = oam[i + 2] = a2;
        }
        CTL[0x14] = (u8)n;
        return;
    }
    {
        u16 v0 = REG_VCOUNT, v1;
        place_in_soma_order(src, n, dx, dy);
        v1 = REG_VCOUNT;
        CTL[0xB8] = (u8)(v1 >= v0 ? v1 - v0 : v1 + 228 - v0);   /* its cost in scanlines (CTL+0xB9 max) */
        if (CTL[0xB8] > CTL[0xB9])
            CTL[0xB9] = CTL[0xB8];
    }
    CTL[0x14] = (u8)n;
}
