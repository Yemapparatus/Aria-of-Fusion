/* TEST ONLY. soma-moves: a copy of soma-proto (SP-07) with crouch, slide, back-dash, double jump, a ceiling test,
 * and a handover to Samus's own code for elevators and scripted pad poses (docs/design/port-soma-moves.md).
 * Original note follows. SP-07, the first Soma in Fusion (docs/design/port-soma-proto.md). A reduced Soma replaces Samus's
 * per-frame update while the flag byte SOMA_ON is non-zero; with the flag clear every hook falls straight through
 * to Fusion's own routine, so Samus plays as vanilla.
 *
 * Hooks (patches.json): Fusion calls Samus's update steps through a table of function pointers (mf
 * src/data/samus_data.c; vanilla 0x0828FD00...). Four words of that table are pointed here:
 *   +0x00 SamusUpdate                -> soma_update            (movement, jump, gravity, collision, knockback)
 *   +0x04 SamusSetPose               -> soma_set_pose          (a hurt or knockback request becomes Soma's knockback)
 *   +0x08 SamusUpdateVelocityPosition-> soma_velocity_position (Soma moves himself: nothing to do)
 *   +0x0C SamusCheckCollisions       -> soma_check_collisions  (Soma resolves his own collision: nothing to do)
 *   +0x18 SamusUpdateDrawDistance... -> soma_draw_distance     (Soma's 12x28 box as Samus's hit box)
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
    u8 abil;                /* +22 ability flags: bit 0 back-dash, bit 1 slide, bit 2 double jump (Aria's order) */
    u8 move;                /* +23 0 normal, 1 crouch, 2 slide, 3 back-dash */
    u8 moveT;               /* +24 frames left in a slide or back-dash */
    u8 djUsed;              /* +25 double jump spent this flight */
    u8 ride;                /* +26 body handed to Samus's code (elevator, pads); 2 = handed over and pose seen */
    u8 rides;               /* +27 handovers started */
    u8 ceil;                /* +28 ceiling hits counted */
    u8 lastRidePose;        /* +29 */
    s32 bdv;                /* +2C back-dash speed, units of vx */
};

#define S (*(volatile struct SomaState *)0x03006000)

extern volatile struct SamusData sm_gSamusData;
extern volatile u16 sm_gEquipment;   /* first field: currentEnergy */
extern volatile u16 sm_gButtonInput, sm_gChangedInput;
extern u32 sm_ClipdataProcessForSamus(u16 y, u16 x);
extern u32 sm_SamusUpdate(void);
extern s32 sm_ClipdataCheckCurrentAffectingAtPosition(u16 y, u16 x);
extern void sm_SamusSetPose(u8 pose);
extern void sm_SamusUpdateVelocityPosition(void);
extern void sm_SamusCheckCollisions(void);
extern void sm_SamusUpdateDrawDistance(void);
extern volatile u8 sm_gSpriteData[];
extern u8 sm_ProjecileDealDamage(u8 slot, u16 damage);
extern s32 sm_BgClipCheckProjectileHitHatch(u16 xBlock, u16 yBlock);        /* struct SpriteData[24], 0x38 bytes each (mf include/structs/sprite.h) */

#define KEY_A 1
#define KEY_B 2
#define KEY_RIGHT 0x10
#define KEY_LEFT 0x20
#define KEY_UP 0x40
#define KEY_DOWN 0x80
#define KEY_L 0x200
#define SPOSE_STANDING 0
#define SPOSE_MID_AIR 4
#define SPOSE_LANDING 6
#define SPOSE_CROUCHING 7
#define SPOSE_USING_ELEVATOR 0x17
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
#define LOW_H     (14 * 4)          /* crouched / sliding terrain and hurt height: hurt box measured 12x14 / 16x12,
                                       terrain height ASSUMED equal (must be < 16 px for 16 px tunnels) */
#define SLIDE_V   3200              /* 3.125 px/f (review C2: 53.62 px) */
#define SLIDE_T   17                /* 17 x 3.125 = 53.1 px; Aria's deceleration not modelled */
#define BD_V      3676              /* back-dash peak 3.59 px/f (study: 43.1 px in about 22 frames) */
#define BD_DEC    159               /* linear slow-down: 22 frames sum to 43.2 px. Curve shape ASSUMED */
#define BD_T      22
#define DJ_VY     (-4198)           /* double jump vy0 -4.1 px/f (study) */
#define KNOCK_VX  (0x18000 >> 6)    /* -1.5 px/f (study's figure) */
#define KNOCK_VY  (-(0x20000 >> 6)) /* -2.0 px/f */
#define STEP      (8 * 4)          /* 8 px step-up and slope-follow height: ASSUMED */
#define IFRAMES   60                /* ASSUMED: Soma's real invincibility time not measured */

/* Current box height: HEIGHT standing, LOW_H crouched or sliding. */
#define H ((S.move == 1 || S.move == 2) ? LOW_H : HEIGHT)

/* Poses that belong to a scripted sequence Samus's own code runs: elevator 0x17, pads 0x20-0x22, 0x34-0x3B
 * (mf include/constants/samus.h, counted from SPOSE_STANDING = 0). */
static int scripted(u32 p)
{
    return p == 0x17 || (p >= 0x20 && p <= 0x22) || (p >= 0x34 && p <= 0x3B);
}

static int solid(s32 ysub, s32 xsub)
{
    if (ysub < 0 || xsub < 0)
        return 1;
    return (sm_ClipdataProcessForSamus((u16)ysub, (u16)xsub) & SOLID) != 0;
}

/* The side probes at column xs, from `low` sub-pixels above the feet up to the head. On the ground low is the step
 * height (8 px), so a slope or a step lower than that is climbed rather than treated as a wall. */
static int wall_at(s32 xs, s32 yfeet, s32 low)
{
    return solid(yfeet - low, xs) || solid(yfeet - HEIGHT / 2, xs) || solid(yfeet - H + 4, xs);
}

/* A row of the box (feet or head row ys) touches solid clipdata under any of three columns. */
static int row_solid(s32 xc, s32 ys)
{
    return solid(ys, xc - HALF_W + 4) || solid(ys, xc) || solid(ys, xc + HALF_W - 4);
}

static void melee(void)
{
    /* A 24 x 20 px box in front of Soma at chest height, tested against each live sprite's hit box (struct
     * SpriteData, 0x38 bytes: +0 status bit 0 exists, +2 y, +4 x, +0x0A..+0x10 hitbox top, bottom, left, right,
     * +0x14 health, +0x2C invincibilityStunFlashTimer, +0x34 properties; mf include/structs/sprite.h). A hit goes
     * through Fusion's own ProjecileDealDamage(slot, 2), so death, drops and the flash are Fusion's. */
    s32 x = S.x >> 8, y = S.y >> 8, l, r, t = y - 96, b = y - 16, i;
    if (sm_gSamusData.direction & KEY_RIGHT) { l = x; r = x + 96; } else { l = x - 96; r = x; }
    for (i = 0; i < 24; i++) {
        volatile u8 *sp = sm_gSpriteData + i * 0x38;
        s32 sy, sx;
        if (!(*(volatile u16 *)sp & 1))
            continue;
        if (*(volatile u16 *)(sp + 0x14) == 0 || (sp[0x34] & ((1 << 3) | (1 << 4) | (1 << 6))) || sp[0x2C])
            continue;
        sy = *(volatile u16 *)(sp + 2);
        sx = *(volatile u16 *)(sp + 4);
        if (sx + *(volatile s16 *)(sp + 0x0E) > r || sx + *(volatile s16 *)(sp + 0x10) < l)
            continue;
        if (sy + *(volatile s16 *)(sp + 0x0A) > b || sy + *(volatile s16 *)(sp + 0x0C) < t)
            continue;
        sm_ProjecileDealDamage((u8)i, 2);
        S.hits++;
        S.lastHitSlot = i;
    }
    /* Hatches: Fusion opens a closed hatch when a beam's block test reaches its column (BgClipCheckProjectileHitHatch,
     * block coordinates, the hatch's top row to top + 3). Soma's swing does the same for the columns it covers. */
    {
        s32 row = (y - 56) >> 6, c0 = l >> 6, c1 = r >> 6, c;
        for (c = c0; c <= c1; c++)
            if (c >= 0 && sm_BgClipCheckProjectileHitHatch((u16)c, (u16)row))
                S.hatches++;
    }
}

u32 somam_update(void)
{
    volatile struct SamusData *d = &sm_gSamusData;
    u16 in = sm_gButtonInput, nw = sm_gChangedInput;
    s32 x, y, nx, ny, edge;

    if (!S.on)
        return sm_SamusUpdate();
    if (S.ride) {
        /* Handed over: Samus's code runs until her pose is an ordinary one again (standing, running, mid-air). */
        u8 p = d->pose;
        S.lastRidePose = p;
        if (S.ride == 1 || scripted(p)) {
            S.ride = 2;
            return sm_SamusUpdate();
        }
        S.ride = 0;
        S.init = 0;
    }

    /* Taking over in the middle of one of Samus's scripted sequences (an elevator arrival rides in): let it finish. */
    if (!S.init && scripted(d->pose)) {
        S.ride = 2;
        return sm_SamusUpdate();
    }
        /* Seed, or re-seed when Fusion moved Samus (room load, door, elevator). */
    if (!S.init || d->xPosition != S.lastx || d->yPosition != S.lasty) {
        S.x = (s32)d->xPosition << 8;
        S.y = (s32)d->yPosition << 8;
        S.vx = 0;
        S.vy = 0;
        S.init = 1;
        /* Arriving under a low ceiling (a one-block passage, where Samus arrives in morph-ball pose): arrive crouched,
         * as an Aria slide chain ends crouched, rather than standing with the head inside the ceiling. */
        S.move = (row_solid(d->xPosition, d->yPosition - HEIGHT + 4) && !row_solid(d->xPosition, d->yPosition - LOW_H))
            ? 1 : 0;
        S.moveT = 0;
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

    /* Elevator: Fusion starts a ride from the standing pose on a newly pressed UP or DOWN over an elevator block
     * (mf SamusStanding). Soma hands the body to Samus's own code for the ride: her standing handler sees the
     * same input this frame and returns SPOSE_USING_ELEVATOR. */
    if (S.grounded && !S.knock && (nw & (KEY_UP | KEY_DOWN))) {
        u32 mv = (u32)sm_ClipdataCheckCurrentAffectingAtPosition((u16)((y >> 8) + 4), (u16)(x >> 8)) >> 16;
        if ((mv == 1 && (nw & KEY_DOWN)) || (mv == 2 && (nw & KEY_UP))) {
            S.ride = 1;
            S.rides++;
            S.move = 0;
            d->pose = SPOSE_STANDING;
            d->standingStatus = STANDING_GROUND;
            return sm_SamusUpdate();
        }
    }

    /* Horizontal intent. */
    if (S.knock) {
        S.knock--;
        S.move = 0;
    } else if (S.move == 2) {                       /* slide: fixed speed, then crouched */
        S.vx = (d->direction & KEY_RIGHT) ? SLIDE_V : -SLIDE_V;
        if (--S.moveT == 0 || !S.grounded) {
            S.move = 1;
            S.vx = 0;
        }
    } else if (S.move == 3) {                       /* back-dash: away from the facing, slowing down */
        S.vx = (d->direction & KEY_RIGHT) ? -S.bdv : S.bdv;
        S.bdv -= BD_DEC;
        if (--S.moveT == 0 || S.bdv <= 0) {
            S.move = 0;
            S.vx = 0;
        }
    } else {
        S.vx = 0;
        if (S.move == 1) {                          /* crouched: stand up when DOWN is let go and there is room */
            if (!(in & KEY_DOWN) && !row_solid(x >> 8, (y >> 8) - HEIGHT))
                S.move = 0;
        } else if ((in & KEY_DOWN) && S.grounded) {
            S.move = 1;
        }
        if (S.move == 1) {
            if (in & KEY_RIGHT) d->direction = KEY_RIGHT;
            else if (in & KEY_LEFT) d->direction = KEY_LEFT;
            if ((nw & KEY_A) && S.grounded && (S.abil & 2)) {   /* DOWN+A: slide, also chained from a crouch */
                S.move = 2;
                S.moveT = SLIDE_T;
                S.vx = (d->direction & KEY_RIGHT) ? SLIDE_V : -SLIDE_V;
            }
        } else {
            if (in & KEY_RIGHT) { S.vx = WALK; d->direction = KEY_RIGHT; }
            else if (in & KEY_LEFT) { S.vx = -WALK; d->direction = KEY_LEFT; }
            if ((nw & KEY_L) && S.grounded && (S.abil & 1)) {
                S.move = 3;
                S.moveT = BD_T;
                S.bdv = BD_V - BD_DEC;   /* this frame moves at the peak; the next one is already slower */
                S.vx = (d->direction & KEY_RIGHT) ? -BD_V : BD_V;
            } else if ((nw & KEY_A) && S.grounded) {
                S.vy = JUMP_VY;
                S.djUsed = 0;
            } else if ((nw & KEY_A) && !S.grounded && (S.abil & 4) && !S.djUsed) {
                S.vy = DJ_VY;
                S.djUsed = 1;
            }
            if (!(in & KEY_A) && S.vy < CUT_VY)
                S.vy = CUT_VY;
        }
        if ((nw & KEY_B) && !S.attack && S.move == 0)
            S.attack = 16;
    }
    if (S.attack) {
        if (S.attack == 12)     /* the active frame: Aria's swing timing not measured, ASSUMED */
            melee();
        S.attack--;
    }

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
            f = (ny >> 8) - H;
            if (row_solid(x >> 8, f)) {
                S.ceil++;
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
    /* soma-moves fix: Fusion's velocities are 1/8 sub-pixel per frame (mf macros.h SUB_PIXEL_TO_VELOCITY = x8), so
     * sub-pixel << 8 becomes >> 5. soma-proto wrote them 8 times too small, which made a jump off a solid sprite
     * read as "on top" (yVelocity <= 24) and snapped him back onto it. */
    d->xVelocity = (s16)(S.vx >> 5);
    d->yVelocity = (s16)(-(S.vy >> 5));
    d->pose = !S.grounded ? SPOSE_MID_AIR : (S.move == 1 || S.move == 2) ? SPOSE_CROUCHING : SPOSE_STANDING;
    d->standingStatus = S.grounded ? STANDING_GROUND : STANDING_MID_AIR;
    d->speedboostingCounter = 0;
    return SPOSE_NONE;
}

void somam_set_pose(u8 pose)
{
    if (!S.on) {
        sm_SamusSetPose(pose);
        return;
    }
    S.lastReqPose = pose;
    if (S.ride) {
        sm_SamusSetPose(pose);
        return;
    }
    /* Scripted poses Fusion's sprites request (save pad 0x20, recharge or security pad 0x21, turn to it 0x22,
     * unlocking security 0x34, saving 0x35, navigation pad 0x36, download 0x37, being recharged 0x38, facing the
     * foreground or background 0x39 0x3A, Habitation Deck 0x3B): hand the body to Samus's code. */
    if (scripted(pose)) {
        S.ride = 1;
        S.rides++;
        S.move = 0;
        sm_SamusSetPose(pose);
        return;
    }
    if (pose == SPOSE_HURT_REQUEST && *(volatile u16 *)&sm_gEquipment == 0) {
        /* Dead: hand the body back to Samus's code so Fusion's own death sequence runs (prototype choice). */
        S.on = 0;
        S.init = 0;
        sm_SamusSetPose(pose);
        return;
    }
    if (pose == SPOSE_HURT_REQUEST || pose == SPOSE_KNOCKBACK_REQUEST) {
        /* The contact code has already set direction to face the sprite; knock him away from it. */
        S.vx = (sm_gSamusData.direction & KEY_RIGHT) ? -KNOCK_VX : KNOCK_VX;
        S.vy = KNOCK_VY;
        S.knock = 16;
        S.hurts++;
        sm_gSamusData.invincibilityTimer = IFRAMES;
    }
}

void somam_velocity_position(void)
{
    if (!S.on || S.ride)
        sm_SamusUpdateVelocityPosition();
}

void somam_check_collisions(void)
{
    if (!S.on || S.ride)
        sm_SamusCheckCollisions();
}

void somam_draw_distance(void)
{
    volatile struct SamusData *d = &sm_gSamusData;
    if (!S.on || S.ride) {
        sm_SamusUpdateDrawDistance();
        return;
    }
    d->drawDistanceLeft = -HALF_W;
    d->drawDistanceTop = (S.move == 1 || S.move == 2) ? -LOW_H : -HEIGHT;
    d->drawDistanceRight = HALF_W;
    d->drawDistanceBottom = 0;
    if (d->standingStatus != STANDING_ENEMY)    /* as Fusion's own routine: a sprite's STANDING_ENEMY is kept */
        d->standingStatus = S.grounded ? STANDING_GROUND : STANDING_MID_AIR;
}
