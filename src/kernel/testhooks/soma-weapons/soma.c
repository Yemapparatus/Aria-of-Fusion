/* TEST ONLY. soma-weapons: soma-proto (docs/design/port-soma-proto.md) plus three Aria weapon classes, Fusion damage
 * types, a thrown soul as a Fusion missile and blocks and hatches through ClipdataProcess (docs/design/port-soma-weapons.md).
 * Base: SP-07, the first Soma in Fusion. A reduced Soma replaces Samus's
 * per-frame update while the flag byte SOMA_ON is non-zero; with the flag clear every hook falls straight through
 * to Fusion's own routine, so Samus plays as vanilla.
 *
 * Hooks (patches.json): Fusion calls Samus's update steps through a table of function pointers (mf
 * src/data/samus_data.c; vanilla 0x0828FD00...). Four words of that table are pointed here:
 *   +0x00 SamusUpdate                -> sw_soma_update            (movement, jump, gravity, collision, knockback)
 *   +0x04 SamusSetPose               -> sw_soma_set_pose          (a hurt or knockback request becomes Soma's knockback)
 *   +0x08 SamusUpdateVelocityPosition-> sw_soma_velocity_position (Soma moves himself: nothing to do)
 *   +0x0C SamusCheckCollisions       -> sw_soma_check_collisions  (Soma resolves his own collision: nothing to do)
 *   +0x18 SamusUpdateDrawDistance... -> sw_soma_draw_distance     (Soma's 12x28 box as Samus's hit box)
 *
 * Units: Samus's positions are sub-pixels (4 per pixel, 64 per 16 px block). Soma's own state keeps 8 more
 * fraction bits (1/1024 px), so Aria's 16.16 px constants become (value >> 6).
 *
 * State (IWRAM 0x03006000-0x0300603F, ASSUMED free in vanilla Fusion: the soma-in-fusion canary over
 * 0x03005630-0x03007BFF stayed intact; MARS declares this range as its own free pool, so not on a MARS base). */

typedef unsigned char u8;
typedef unsigned short u16;
typedef signed short s16;
typedef int s32;
typedef unsigned u32;

struct SamusData {
    u8 unk_0, pose, turning, forcedMovement, walljumpTimer, invincibilityTimer, speedboostingCounter,
        armCannonDirection, weaponHighlighted, newProjectile, cooldownTimer, unk_B, chargeBeamCounter, diagonalAim,
        armRunningFlag, counter;
    u16 lastWallTouchedMidAir, direction, elevatorOrClimbingDirection, xPosition, yPosition;
    s16 xVelocity, yVelocity;
    u16 slopeType;
    u8 standingStatus, animationDurationCounter, currentAnimationFrame, shooting;
    s16 drawDistanceLeft, drawDistanceTop, drawDistanceRight, drawDistanceBottom;
};

struct SomaState {          /* at 0x03006000 */
    u8 on;                  /* +0 the switch: 0 = Samus, else Soma */
    u8 init;                /* +1 Soma's state was seeded from gSamusData */
    u8 grounded;            /* +2 */
    u8 knock;               /* +3 frames of knockback left */
    s32 x, y;               /* +4 +8 position, sub-pixel << 8 */
    s32 vx, vy;             /* +C +10 velocity, same units per frame */
    u16 lastx, lasty;       /* +14 +16 the position Soma last wrote (detects a room load or door moving Samus) */
    u8 lastReqPose;         /* +18 the last pose Fusion asked for through SamusSetPose */
    u8 hurts;               /* +19 knockbacks taken */
    u8 attack;              /* +1A attack frames left */
    u8 hits;                /* +1B sprites hit by the melee box */
    u16 frames;             /* +1C frames run as Soma */
    u16 lastHitSlot;        /* +1E */
    u8 hatches;             /* +20 hatches the swing opened */
    u8 onSprite;            /* +21 standing on a solid sprite this frame */
};

#define S (*(volatile struct SomaState *)0x03006000)

extern volatile struct SamusData sw_gSamusData;
extern volatile u16 sw_gEquipment;   /* first field: currentEnergy */
extern volatile u16 sw_gButtonInput, sw_gChangedInput;
extern u32 sw_ClipdataProcessForSamus(u16 y, u16 x);
extern u32 sw_SamusUpdate(void);
extern void sw_SamusSetPose(u8 pose);
extern void sw_SamusUpdateVelocityPosition(void);
extern void sw_SamusCheckCollisions(void);
extern void sw_SamusUpdateDrawDistance(void);
extern volatile u8 sw_gSpriteData[];
extern u8 sw_ProjecileDealDamage(u8 slot, u16 damage);
extern s32 sw_BgClipCheckProjectileHitHatch(u16 xBlock, u16 yBlock);        /* struct SpriteData[24], 0x38 bytes each (mf include/structs/sprite.h) */

#define KEY_A 1
#define KEY_B 2
#define KEY_RIGHT 0x10
#define KEY_LEFT 0x20
#define SPOSE_STANDING 0
#define SPOSE_MID_AIR 4
#define SPOSE_KNOCKBACK_REQUEST 0xF9   /* mf include/constants/samus.h: explicit sub-frame values */
#define SPOSE_HURT_REQUEST 0xFA
#define SPOSE_NONE 0xFF
#define STANDING_GROUND 0
#define STANDING_ENEMY 1
#define STANDING_MID_AIR 2
#define SOLID (1u << 24)

/* Soma's numbers (tools/spikes/soma-in-fusion/phys_aria.py, VERIFIED there and in the review): walk 1.5 px/f,
 * jump literal -0x4F400 (16.16 px/f), gravity 0x3A00 (16.16 px/f^2), hurt box 12 x 28 px. In our units (>> 6). */
#define WALK      (6 << 8)          /* 1.5 px/f = 6 sub-px/f */
#define JUMP_VY   (-(0x4F400 >> 6))
#define GRAVITY   (0x3A00 >> 6)
#define FALL_MAX  (0x60000 >> 6)    /* 6 px/f: ASSUMED, Aria's terminal speed not measured */
#define CUT_VY    (-(0x10000 >> 6)) /* jump released early: vy clamped to -1 px/f. ASSUMED, not measured */
#define HALF_W    (6 * 4)           /* 12 px wide */
#define HEIGHT    (28 * 4)          /* 28 px tall */
#define KNOCK_VX  (0x18000 >> 6)    /* -1.5 px/f (study's figure) */
#define KNOCK_VY  (-(0x20000 >> 6)) /* -2.0 px/f */
#define STEP      (8 * 4)          /* 8 px step-up and slope-follow height: ASSUMED */
#define IFRAMES   60                /* ASSUMED: Soma's real invincibility time not measured */

static int solid(s32 ysub, s32 xsub)
{
    if (ysub < 0 || xsub < 0)
        return 1;
    return (sw_ClipdataProcessForSamus((u16)ysub, (u16)xsub) & SOLID) != 0;
}

/* The side probes at column xs, from `low` sub-pixels above the feet up to the head. On the ground low is the step
 * height (8 px), so a slope or a step lower than that is climbed rather than treated as a wall. */
static int wall_at(s32 xs, s32 yfeet, s32 low)
{
    return solid(yfeet - low, xs) || solid(yfeet - HEIGHT / 2, xs) || solid(yfeet - HEIGHT + 4, xs);
}

/* A row of the box (feet or head row ys) touches solid clipdata under any of three columns. */
static int row_solid(s32 xc, s32 ys)
{
    return solid(ys, xc - HALF_W + 4) || solid(ys, xc) || solid(ys, xc + HALF_W - 4);
}

/* ---- Weapons (port-soma-weapons.md) ----
 * Extra state after SomaState, at 0x03006040 (ASSUMED free on the same evidence as 0x03006000: the soma-in-fusion
 * canary over 0x03005630-0x03007BFF stayed intact). */
struct WeapState {          /* at 0x03006040 */
    u8 weapon;              /* +0  Aria weapon index 0..58, the RAM selector (poked by the test) */
    u8 cls;                 /* +1  class of the current swing, from the ROM record +8 */
    u8 atk;                 /* +2  ATK of the current swing, from the ROM record +0xA */
    u8 t;                   /* +3  frames since the swing started, 0 = idle */
    u32 hitMask;            /* +4  sprite slots already hit this swing (one hit per swing) */
    u8 frac[24];            /* +8  per-slot remainder of ATK / 10 (port-soma-hud-menu.md 3) */
    u8 souls;               /* +20 souls thrown */
    u8 soulSlot;            /* +21 projectile slot of the last soul, 0xFF none */
    u8 blocked;             /* +22 hits refused by the sprite's weakness or properties */
    u8 lastDmg;             /* +23 Fusion damage of the last hit */
    u8 lastSlot;            /* +24 */
    u8 lastWeak;            /* +25 weakness mask of the last sprite tested */
    u16 dealt;              /* +26 Fusion damage dealt in total */
    u8 caaCalls;            /* +28 ClipdataProcess calls made by swings */
    u8 kills;               /* +29 sprites whose health reached 0 from a swing */
};
#define W (*(volatile struct WeapState *)0x03006040)

extern const u8 sw_aria_weapons[];
extern u32 sw_ClipdataProcess(u16 y, u16 x);
extern volatile u8 sw_gCurrentClipdataAffectingAction;
extern u8 sw_ProjectileGetSpriteWeakness(u8 slot);
extern u8 sw_ProjectileInit(u8 type, u16 y, u16 x, u8 part);
extern volatile u8 sw_gProjectileData[];

#define CAA_NONE 0
#define CAA_BEAM 6
#define PROJ_TYPE_NORMAL_MISSILE 10
#define ACD_FORWARD 1
#define WEAK_CHARGE 1
#define WEAK_BEAM 2
#define KEY_UP 0x40
#define CLS_SWORD 0
#define CLS_HEAVY 1
#define CLS_THRUST 2

/* Per-class timing and box, in pixels relative to Soma's feet (x forward, y up). Numbers from the emulator swings
 * in port-soma-combat.md 2.2 (Short Sword, Broadsword, Spear rows): measured behaviour, not ROM bytes. The box moves
 * through `keys` (three key frames, interpolated over the active window). */
struct Key { s16 x0, x1, y0, y1; };
struct Prof { u8 start, end, total; struct Key k[3]; };
static const struct Prof sProf[3] = {
    /* sword: a slash at chest height that reaches out and back */
    { 5, 29, 30, { { 4, 20, 26, 36 }, { 11, 39, 22, 33 }, { 4, 24, 18, 30 } } },
    /* heavy: an overhead arc from behind the head to the ground in front */
    { 3, 23, 34, { { -14, 8, 34, 57 }, { 0, 35, 22, 52 }, { 10, 35, 5, 28 } } },
    /* thrust: a straight stab that extends and pulls back */
    { 9, 36, 36, { { 8, 24, 12, 26 }, { 8, 48, 12, 26 }, { 8, 20, 12, 26 } } },
};

static s32 lerp(s32 a, s32 b, s32 n, s32 d) { return a + (b - a) * n / d; }

/* The swing box at frame t, in Fusion sub-pixels (4 per px): l, r, top, bottom. */
static void swing_box(const struct Prof *p, s32 t, s32 *l, s32 *r, s32 *tp, s32 *bt)
{
    s32 span = p->end - p->start, half = span / 2, i, n, d;
    s32 x0, x1, y0, y1, x = S.x >> 8, y = S.y >> 8;
    if (t - p->start < half) { i = 0; n = t - p->start; d = half; }
    else { i = 1; n = t - p->start - half; d = span - half; }
    if (d <= 0) d = 1;
    x0 = lerp(p->k[i].x0, p->k[i + 1].x0, n, d);
    x1 = lerp(p->k[i].x1, p->k[i + 1].x1, n, d);
    y0 = lerp(p->k[i].y0, p->k[i + 1].y0, n, d);
    y1 = lerp(p->k[i].y1, p->k[i + 1].y1, n, d);
    if (sw_gSamusData.direction & KEY_RIGHT) { *l = x + x0 * 4; *r = x + x1 * 4; }
    else { *l = x - x1 * 4; *r = x - x0 * 4; }
    *tp = y - y1 * 4;
    *bt = y - y0 * 4;
}

/* One active frame of the swing: sprites in the box, then blocks and hatches at its leading edge. */
static void swing_hit(s32 l, s32 r, s32 t, s32 b)
{
    s32 i;
    u8 need = W.cls == CLS_HEAVY ? (WEAK_CHARGE | WEAK_BEAM) : WEAK_BEAM;  /* heavy = charged beam, else beam */
    for (i = 0; i < 24; i++) {
        volatile u8 *sp = sw_gSpriteData + i * 0x38;
        s32 sy, sx;
        u32 dmg;
        u8 weak;
        if (!(*(volatile u16 *)sp & 1) || (W.hitMask & (1u << i)))
            continue;
        if (*(volatile u16 *)(sp + 0x14) == 0 || sp[0x2C])
            continue;
        sy = *(volatile u16 *)(sp + 2);
        sx = *(volatile u16 *)(sp + 4);
        if (sx + *(volatile s16 *)(sp + 0x0E) > r || sx + *(volatile s16 *)(sp + 0x10) < l)
            continue;
        if (sy + *(volatile s16 *)(sp + 0x0A) > b || sy + *(volatile s16 *)(sp + 0x0C) < t)
            continue;
        W.hitMask |= 1u << i;
        weak = sw_ProjectileGetSpriteWeakness((u8)i);
        W.lastWeak = weak;
        W.lastSlot = (u8)i;
        /* As Fusion's beam handlers: solid-for-projectiles (bit 3) or immune (bit 6) take nothing. */
        if ((sp[0x34] & ((1 << 3) | (1 << 6))) || !(weak & need)) {
            W.blocked++;
            continue;
        }
        dmg = W.atk + W.frac[i];
        W.frac[i] = (u8)(dmg % 10);
        dmg /= 10;
        W.lastDmg = (u8)dmg;
        if (dmg == 0)
            continue;
        sw_ProjecileDealDamage((u8)i, (u16)dmg);
        W.dealt += dmg;
        S.hits++;
        S.lastHitSlot = i;
        if (*(volatile u16 *)(sp + 0x14) == 0)
            W.kills++;
    }
    /* Blocks and hatches: Fusion's own ClipdataProcess with CAA_BEAM, as a beam's collision test does. Three points
     * down the box's leading edge. */
    {
        s32 xe = (sw_gSamusData.direction & KEY_RIGHT) ? r : l, k;
        sw_gCurrentClipdataAffectingAction = CAA_BEAM;
        for (k = 0; k < 3; k++) {
            s32 ye = t + (b - t) * k / 2;
            if (xe >= 0 && ye >= 0) {
                sw_ClipdataProcess((u16)ye, (u16)xe);
                W.caaCalls++;
            }
        }
        sw_gCurrentClipdataAffectingAction = CAA_NONE;
    }
}

static void swing_start(void)
{
    const u8 *rec = sw_aria_weapons + (u32)(W.weapon < 59 ? W.weapon : 0) * 28;
    W.cls = rec[8];
    W.atk = rec[10];
    if (W.cls > CLS_THRUST)
        W.cls = CLS_SWORD;      /* fist, gun and whip borrow the sword profile in this unit */
    W.t = 1;
    W.hitMask = 0;
}

static void swing_step(void)
{
    const struct Prof *p = &sProf[W.cls];
    if (!W.t)
        return;
    if (W.t >= p->start && W.t <= p->end) {
        s32 l, r, t, b;
        swing_box(p, W.t, &l, &r, &t, &b);
        swing_hit(l, r, t, b);
    }
    if (++W.t > p->total)
        W.t = 0;
}

/* The thrown soul: one Fusion normal missile from Soma's chest, flying the way he faces. Fusion's own missile code
 * moves it, stops it at walls (CAA_MISSILE on the block it reaches) and damages sprites with the missile handler. */
static void soul_throw(void)
{
    s32 x = S.x >> 8, y = S.y >> 8;
    sw_gSamusData.armCannonDirection = ACD_FORWARD;
    x += (sw_gSamusData.direction & KEY_RIGHT) ? 12 * 4 : -12 * 4;
    W.soulSlot = sw_ProjectileInit(PROJ_TYPE_NORMAL_MISSILE, (u16)(y - 20 * 4), (u16)x, 0);
    if (W.soulSlot != 0xFF)
        W.souls++;
}

u32 sw_soma_update(void)
{
    volatile struct SamusData *d = &sw_gSamusData;
    u16 in = sw_gButtonInput, nw = sw_gChangedInput;
    s32 x, y, nx, ny, edge;

    if (!S.on)
        return sw_SamusUpdate();

    /* Seed, or re-seed when Fusion moved Samus (room load, door, elevator). */
    if (!S.init || d->xPosition != S.lastx || d->yPosition != S.lasty) {
        S.x = (s32)d->xPosition << 8;
        S.y = (s32)d->yPosition << 8;
        S.vx = 0;
        S.vy = 0;
        S.init = 1;
    }
    S.frames++;
    /* Standing on a solid sprite (save pad, platform, frozen enemy): Fusion's sprite contact code put the feet on
     * the sprite's top and set STANDING_ENEMY (mf SpriteUtilSamusAndSpriteCollision). Honour it as ground. */
    S.onSprite = d->standingStatus == STANDING_ENEMY && S.vy >= 0;
    if (S.onSprite) {
        S.vy = 0;
        S.grounded = 1;
    }
    if (d->invincibilityTimer)
        d->invincibilityTimer--;

    x = S.x;
    y = S.y;

    /* Horizontal intent. */
    if (S.knock) {
        S.knock--;
    } else {
        S.vx = 0;
        if (in & KEY_RIGHT) { S.vx = WALK; d->direction = KEY_RIGHT; }
        else if (in & KEY_LEFT) { S.vx = -WALK; d->direction = KEY_LEFT; }
        if ((nw & KEY_A) && S.grounded)
            S.vy = JUMP_VY;
        if (!(in & KEY_A) && S.vy < CUT_VY)
            S.vy = CUT_VY;
        if ((nw & KEY_B) && !W.t) {
            if (in & KEY_UP)
                soul_throw();   /* UP+B throws the soul, as Aria's bullet souls (ASSUMED binding) */
            else
                swing_start();
        }
    }
    swing_step();
    S.attack = W.t;

    /* Horizontal move, then the side probes. */
    {
        s32 low = S.grounded ? STEP : 4, k;
        nx = x + S.vx;
        if (S.vx > 0) {
            edge = (nx >> 8) + HALF_W;
            if (wall_at(edge, y >> 8, low)) {
                nx = (((edge >> 6) << 6) - HALF_W - 1) << 8;
                S.vx = 0;
            }
        } else if (S.vx < 0) {
            edge = (nx >> 8) - HALF_W;
            if (wall_at(edge, y >> 8, low)) {
                nx = ((((edge >> 6) + 1) << 6) + HALF_W) << 8;
                S.vx = 0;
            }
        }
        x = nx;
        /* Walking into a slope or a low step: lift the feet out of it (at most the step height). */
        if (S.grounded && row_solid(x >> 8, y >> 8)) {
            for (k = 1; k <= STEP; k++)
                if (!row_solid(x >> 8, (y >> 8) - k))
                    break;
            y -= k << 8;
        }
    }

    /* Vertical: gravity, then floor or ceiling. y is the lowest air sub-pixel row of the feet; the floor is y + 1. */
    {
        s32 was = S.grounded, k, f;
        if (!S.onSprite || S.vy < 0)
            S.vy += GRAVITY;
        if (S.vy > FALL_MAX)
            S.vy = FALL_MAX;
        ny = y + S.vy;
        S.grounded = 0;
        if (S.onSprite && S.vy >= 0 && !row_solid(x >> 8, (y >> 8) + 1)) {
            ny = y;                             /* stays on the sprite; Fusion re-checks contact this frame */
            S.vy = 0;
            S.grounded = 1;
        } else if (S.vy >= 0) {
            f = ny >> 8;
            if (row_solid(x >> 8, f + 1)) {
                for (k = 0; k < 64; k++)        /* landed: rise to the surface (slopes give any row) */
                    if (!row_solid(x >> 8, f - k))
                        break;
                ny = (f - k) << 8;
                S.vy = 0;
                S.grounded = 1;
            } else if (was) {
                for (k = 1; k <= STEP; k++)     /* walking down a slope: follow it */
                    if (row_solid(x >> 8, f + 1 + k))
                        break;
                if (k <= STEP) {
                    ny = (f + k) << 8;
                    S.vy = 0;
                    S.grounded = 1;
                }
            }
        } else {
            f = (ny >> 8) - HEIGHT;
            if (row_solid(x >> 8, f)) {
                for (k = 1; k < 64; k++)
                    if (!row_solid(x >> 8, f + k))
                        break;
                ny += k << 8;
                S.vy = 0;
            }
        }
        y = ny;
    }

    S.x = x;
    S.y = y;
    d->xPosition = (u16)(x >> 8);
    d->yPosition = (u16)(y >> 8);
    S.lastx = d->xPosition;
    S.lasty = d->yPosition;
    /* Truthful velocities for readers (sprite AI, camera), in Samus's units (sub-px per frame). */
    d->xVelocity = (s16)(S.vx >> 8);
    d->yVelocity = (s16)(-(S.vy >> 8));
    d->pose = S.grounded ? SPOSE_STANDING : SPOSE_MID_AIR;
    d->standingStatus = S.grounded ? STANDING_GROUND : STANDING_MID_AIR;
    d->speedboostingCounter = 0;
    return SPOSE_NONE;
}

void sw_soma_set_pose(u8 pose)
{
    if (!S.on) {
        sw_SamusSetPose(pose);
        return;
    }
    S.lastReqPose = pose;
    if (pose == SPOSE_HURT_REQUEST && *(volatile u16 *)&sw_gEquipment == 0) {
        /* Dead: hand the body back to Samus's code so Fusion's own death sequence runs (prototype choice). */
        S.on = 0;
        S.init = 0;
        sw_SamusSetPose(pose);
        return;
    }
    if (pose == SPOSE_HURT_REQUEST || pose == SPOSE_KNOCKBACK_REQUEST) {
        /* The contact code has already set direction to face the sprite; knock him away from it. */
        S.vx = (sw_gSamusData.direction & KEY_RIGHT) ? -KNOCK_VX : KNOCK_VX;
        S.vy = KNOCK_VY;
        S.knock = 16;
        S.hurts++;
        sw_gSamusData.invincibilityTimer = IFRAMES;
    }
}

void sw_soma_velocity_position(void)
{
    if (!S.on)
        sw_SamusUpdateVelocityPosition();
}

void sw_soma_check_collisions(void)
{
    if (!S.on)
        sw_SamusCheckCollisions();
}

void sw_soma_draw_distance(void)
{
    volatile struct SamusData *d = &sw_gSamusData;
    if (!S.on) {
        sw_SamusUpdateDrawDistance();
        return;
    }
    d->drawDistanceLeft = -HALF_W;
    d->drawDistanceTop = -HEIGHT;
    d->drawDistanceRight = HALF_W;
    d->drawDistanceBottom = 0;
    if (d->standingStatus != STANDING_ENEMY)    /* as Fusion's own routine: a sprite's STANDING_ENEMY is kept */
        d->standingStatus = S.grounded ? STANDING_GROUND : STANDING_MID_AIR;
}
