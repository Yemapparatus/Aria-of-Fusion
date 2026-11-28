/* The Soma unit (shipping, docs/design/m3-soma-in-fusion.md): Soma as the visitor hero in Fusion. Copied from the test
 * unit soma-all (docs/design/port-soma-all.md), which stays as it was; the switch is now set by hero.c from the
 * kernel's active hero, and H4's numbers are in numbers.h. The test unit's notes follow.
 *
 * soma-all (docs/design/port-soma-all.md): soma-moves, soma-weapons, soma-hero and soma-hud merged into one
 * unit. Movement from soma-moves (fixed velocities, crouch, slide, back-dash, double jump, ceiling, elevator and pad
 * handover), weapons from soma-weapons (three classes from Aria's table, thrown soul), drawing in soma_all_gfx.c,
 * HP and MP of his own in Fusion's HUD (hud.c). Base note follows: SP-07, the first Soma in Fusion. A reduced Soma replaces Samus's
 * per-frame update while the flag byte SOMA_ON is non-zero; with the flag clear every hook falls straight through
 * to Fusion's own routine, so Samus plays as vanilla.
 *
 * Hooks (patches.json): Fusion calls Samus's update steps through a table of function pointers (mf
 * src/data/samus_data.c; vanilla 0x0828FD00..., the same words on MARS). Six words of that table are pointed here
 * (the sixth, +0x10 SamusUpdateGraphics -> soma_update_graphics, is in soma_all_gfx.c):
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
 * 0x03005630-0x03007BFF stayed intact. MARS declares 0x03005630-0x030079FF its free pool but allocates only about
 * 0x170 bytes from 0x03005630 (MARS inc/structs.inc; INFERRED free on MARS too, and the soma-fix runs read the range
 * as zero before the flag is set). */

#ifndef SA_MUTATE
#define SA_MUTATE 0     /* 3: no floor below the room (the old fall), for the check's own failure test */
#endif

#include "numbers.h"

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
    u8 unstuck;             /* +2A m5: times he was put out of a solid block (a shut hatch) */
    u8 lastFc;              /* +2B m5: Fusion's frame counter at his last update (a pause leaves a gap) */
    s32 bdv;                /* +2C back-dash speed, units of vx */
    u16 hp, mp;             /* +30 +32 soma-all: Soma's own HP and MP, shown by hud.c */
    u16 lastEnergy;         /* +34 Fusion's energy at the start of the frame (restored after a hit) */
    u16 lastDmg;            /* +36 damage of the last hit, Fusion units */
    u8 frozen;              /* +38 soma-fix: frames left frozen (Fusion's SPOSE_FROZEN_REQUEST) */
    u8 dying;               /* +39 soma-fix: 1 from the killing hit until the restore hands him back */
    u8 dropped;             /* +3A soma-fix: requests dropped (F7, F8, FC) */
    u8 lastDropped;         /* +3B soma-fix: the last request dropped */
    u8 forceAnim;           /* +3C soma-fix, test only: animation survey (soma_all_gfx.c S_FORCE) */
    u8 lblSaved;            /* +3D soma-fix-verify: hud.c's marker, Fusion's label tiles are in SAVED */
    u8 kk;                  /* +3E m5: the kind of hit reaction S.knock counts (KK_*; soma_gfx.c draws by it) */
    u8 face;                /* +3F m5: his facing at the end of his last update (Fusion's contact code turns him) */
};
/* m5: hit reactions. FLINCH is Aria's on the ground; AIR_BACK and AIR_FWD are Aria's knockback in mid-air (pushed
 * backwards, animation 17; pushed forwards, 16), LAND its landing (19, then 10); PUSH is Fusion's own knockback
 * request (bosses, the knockback cold), the push this unit always had. While AIR_* waits for its first frame S.knock
 * is KNOCK_START; in the air it is KNOCK_AIR until he lands. */
#define KK_FLINCH 0
#define KK_PUSH 1
#define KK_AIR_BACK 2
#define KK_AIR_FWD 3
#define KK_LAND 4
#define KNOCK_START 0xFF
#define KNOCK_AIR 0xFE

/* soma-all: the HUD mailbox of hud.c (from soma-hud): flag, then HP and MP halfwords. */
#define BOX ((volatile u8 *)0x03006130)   /* shipping: the HUD mailbox moved into the unit's IWRAM (m3-soma-in-fusion.md 2) */
#define SOMA_HP0 SOMA_FRESH_HP     /* numbers.h */
#define SOMA_MP0 SOMA_FRESH_MP
extern void soma_resolve(void);     /* hero.c: once per start-up, sets the switch when the kernel says Soma */
/* life.c (docs/design/m4-soma-life.md): the hit's own damage, the room's damage, Samus's kit, the death's start. */
extern u32 soma_life_in_hit(u32 pose);
extern u32 soma_life_frame(void);
extern void soma_life_death_begin(void);


#define S (*(volatile struct SomaState *)0x03006000)

/* m5: the moves' state (IWRAM 0x03006140-0x03006175: between the HUD mailbox and life.c, inside the range the unit
 * already relies on; ASSUMED free on the same evidence; the map in docs/design/m3-heroes.md section 6). soma_gfx.c
 * draws Aria's afterimages from it. */
struct Moves {              /* at 0x03006140 */
    u8 trail;               /* +0 afterimages: 0 none, 1 back-dash, 2 Hippogryph */
    u8 tframe;              /* +1 frames since the move's press frame (counted by the drawing) */
    u8 hippo;               /* +2 frames left of the Hippogryph rise */
    u8 hippoUsed;           /* +3 used in this flight (ASSUMED once a flight, as the double jump) */
    u16 hist[12][2];        /* +4 his place (Fusion x, y) at each frame of the move, by frame modulo 12 */
    s16 ay;                 /* +34 Aria's second vertical acceleration (the fall, above), units of vy */
};
#define MV (*(volatile struct Moves *)0x03006140)
#define SOMA_SND_BACKDASH 4
#define SOMA_SND_SLIDE 5
#define SOMA_SND_HIPPO 6

extern volatile struct SamusData sa_gSamusData;
extern volatile struct SamusData sa_gSamusDataCopy;   /* Samus's data at the start of her frame (SamusCopyData) */
extern volatile u16 sa_gEquipment;   /* first field: currentEnergy */
extern volatile u16 sa_gButtonInput, sa_gChangedInput;
extern u32 sa_ClipdataProcessForSamus(u16 y, u16 x);
extern u32 sa_SamusUpdate(void);
extern volatile u8 sa_gFrameCounter8Bit;   /* m5: Fusion's frame counter (symbols.txt) */
extern s32 sa_ClipdataCheckCurrentAffectingAtPosition(u16 y, u16 x);
extern void sa_SamusSetPose(u8 pose);
extern void sa_SamusUpdateVelocityPosition(void);
extern void sa_SamusCheckCollisions(void);
extern void sa_SamusUpdateDrawDistance(void);
extern volatile u8 sa_gSpriteData[];
extern volatile u8 sa_gBackgroundsData[];   /* +0x1E u16 clipdataHeight in blocks */
extern volatile u8 sa_gTilemapAndClipPointers[];   /* +8 pClipBehaviors */
extern u8 sa_ProjecileDealDamage(u8 slot, u16 damage);
/* m8 44: every hit of his goes through combat.c's sc_deal_damage, which deals it as Fusion does and then shows the
 * health it took as Aria's damage number (the swing's hit pass included, without touching it). */
extern u8 sc_deal_damage(u8 slot, u16 damage);
#define sa_ProjecileDealDamage(slot, damage) sc_deal_damage((slot), (damage))
extern void soma_hero_kill(u32 slot);
extern u32 boss_k(u32 slot);                                   /* Lane B (boss.c) */
extern u32 boss_attack(volatile u32 *mask, s32 l, s32 r, s32 t, s32 b);   /* Lane B (boss.c) */
extern s32 sa_BgClipCheckProjectileHitHatch(u16 xBlock, u16 yBlock);        /* struct SpriteData[24], 0x38 bytes each (mf include/structs/sprite.h) */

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
#define SPOSE_FROZEN 0x30
#define SPOSE_FROZEN_AND_FALLING 0x31
#define SPOSE_LOADING_SAVE 0x3D
#define SPOSE_DYING 0x3E
#define SPOSE_FROZEN_REQUEST 0xFB
#define SPOSE_LANDING_REQUEST 0xFD
#define SPOSE_MID_AIR_REQUEST 0xFE
#define FROZEN_FRAMES 80            /* mf SAMUS_FROZEN_DURATION: 1 1/3 s */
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
/* Lane O2 (m8-soma-souls.md 10): the dive kick (souls.c). Aria's kick was measured to 6.578 px/f with no cap seen; 8
 * keeps the floor test's step bounded (ASSUMED). */
#define DK_VMAX   (8 * 1024)
#define DK_ON (*(volatile u8 *)0x030065DC)          /* souls.c struct Dk +4, +0xA: read here, not called (the swing's */
#define DK_BOUNCED (*(volatile u8 *)0x030065DD)     /* frame is within a few cycles of Fusion's: m8-soma-souls.md 12) */
#define DK_ANY (*(volatile u16 *)0x030065DC)        /* both at once */
#define DK_MAY (*(volatile u8 *)0x030065E3)         /* +0xB: the kick is allowed (Aria's flag bit 2: a double jump) */
extern u32 souls_dk_on(void);
extern u32 souls_dk_try(u32 in, volatile u16 *dir);
extern void souls_dk_frame(void);
/* Nightmare's gravity (the lead, 2026-11-20: "Slow soma, but not make thrown souls fall"; m8-soma-bosses.md 10.10).
 * Its generator sets gSamusPhysics.slowed to 0x80 under 4/5 of its health and clears it when it dies (mf
 * NightmarePartGenerator, read); Fusion's room load clears it too (SamusInit). For Samus Fusion halves her horizontal
 * caps, takes 2/3 of her gravity and caps her vertical move at 3/8 of her 4 px a frame (mf SamusUpdatePhysics, read;
 * measured in Nightmare's room: her run 3 to 1.5 px a frame, her jump 71 to 54 px, its top at frame 41, not 28).
 * **Reading:** his move is that rule on his own figures: his horizontal move halved, once (as in a liquid), the frame's
 * change of his vertical speed at 2/3, his vertical move at most her 1.5 px a frame, except the Hippogryph's rise, as her
 * shinespark is not capped. His thrown souls are left alone. */
#define NM_GRAVITY (*(volatile u8 *)0x03001330 == 0x80)     /* mf gSamusPhysics.slowed (linker.ld) */
#define NM_VCAP (6 << 8)                                     /* 1.5 px/f: SAMUS_Y_VELOCITY_CAP * 0.375 */
extern void souls_dk_after(s32 x, s32 y, u32 right);
#ifdef SOMA_MUT_OLD_CUT       /* the soma-moves check's deliberate breakage: the cut as it was (ASSUMED -1 px/f) */
#define CUT_VY    (-(0x10000 >> 6))
#else
#define CUT_VY    (-(0x4000 >> 6))  /* m5: A let go while rising: up speed cut to 0.25 px/f, measured in vanilla Aria
                                     * (tools/spikes/backdash: -2.234 to -0.023 on the frame A was let go, the cut then
                                     * the frame's gravity); before m5 -1 px/f, ASSUMED */
#endif
#define HALF_W    (6 * 4)           /* 12 px wide */
#define NUDGE_MAX 4                 /* round 5: Fusion's PIXEL_SIZE, a Samus Eater's pull a frame (soma_update) */
#define HEIGHT    (28 * 4)          /* 28 px tall */
#define CORE_REACH (12 * 4)         /* lane PB, batch 14: his reach to a waiting Core-X over his box (soma_draw_distance) */
#define LOW_H     (14 * 4)          /* crouched / sliding terrain and hurt height: hurt box measured 12x14 / 16x12,
                                       terrain height ASSUMED equal (must be < 16 px for 16 px tunnels) */
/* m5: the slide, back-dash and Hippogryph as vanilla Aria does them (measured 2026-11-12, tools/spikes/backdash/
 * moves.py, every ability soul given; docs/design/m3-heroes.md section 5). The speed is set on the press frame and
 * moves him from the next (Aria's order, as the walk). */
#define SLIDE_V   3200              /* 3.125 px/f on the press frame */
#define SLIDE_DEC 96                /* then 0.09375 px/f less a frame: 53.6 px */
#define SLIDE_T   33                /* animation 31's frames: no control, nothing cancels it (A, a direction, L: tried) */
#define BD_V      3680              /* 3.59375 px/f (Aria 0x39800) on the press frame */
#define BD_DEC    160               /* then 0.15625 px/f less a frame, at rest 23 frames on: 43.1 px */
#define BD_T      27                /* animation 21's frames; A cancels it into a jump that keeps the speed */
/* m8-soma-engine-r3 1 (the lead, 2026-11-18: "Backdash doesn't cancel a weapon animation like it should"): the back-dash
 * and the swing as Aria interleaves them. Measured in the castle (tools/spikes/soma-mode/bdcancel.py: L on every frame
 * of a swing of each of the nine swing classes, crouched, in the air, during a throw; B on every frame of a back-dash)
 * and read in cvaos (the player's state 0 at 0x0801BB9A and its attack state 1 at 0x0801C618 make the same test: L newly
 * pressed, UP not held, ability soul 0, and none of the player's flags 0x10008402: in the air, crouched, Aria's
 * back-dash flag). L on any frame of a ground swing after the press frame and before the attack state's last (P+1 ..
 * P+N-1) ends the swing that frame (its blade, its box, the gun's shot) and starts a back-dash whose first move is 3.75
 * px (Aria's 0x3C000: the attack state does not take the back-dash's first 0.15625 off on that frame, as state 0 does).
 * B (UP+B) on any frame of a back-dash starts the swing (the throw) at once, the back-dash's speed sliding to rest under
 * it at 0.25 px a frame, as does B pressed with L. Aria's back-dash flag lasts the back-dash's 26 frames, and to the end
 * of a swing begun in them; while it is set L does nothing (and the afterimages go on). */
#define BD_V_CANCEL 3840            /* 3.75 px/f (Aria 0x3C000) */
struct Bdc {                        /* at 0x030067C0 (lane E's round-3 reserve, 0x030067C0-0x030067FF) */
    u8 flag;                        /* +0 Aria's back-dash flag (its player entity +0x10 bit 28) */
    u8 cancels;                     /* +1 swings cancelled into a back-dash (diagnostic) */
    u8 outs;                        /* +2 swings or throws begun out of a back-dash (diagnostic) */
    u8 lastT;                       /* +3 combat.c's attack clock at the last cancel (diagnostic) */
};
#define BDC (*(volatile struct Bdc *)0x030067C0)
/* m8-soma-engine-r3 5: his holding-up pose (the lead: "Soma doesn't have his 'holding up' pose"). Aria's state 0
 * (cvaos 0x0801C108, read; measured with tools/spikes/soma-mode/hold_up.py) counts, in the player entity's +0x2A, the
 * frames UP is held while he stands on the ground with no direction held and not crouched, up to 4; such a frame
 * without UP, or the frame he rises from a crouch, puts the count back to 0; the walk, the air, a crouch with DOWN
 * held, a swing, a throw and a back-dash's frames before its last two leave it as it is. A standing frame that finds
 * the count already at 4 shows animation 23 (he turns his back, his coat swinging; it plays once and holds its last
 * frame). Nothing else changes: his speed (a walk's slide to rest goes on under it), his box, his keys. soma.c keeps
 * the count and says on which frames he stood with UP held and on which the pose shows; soma_gfx.c draws it. */
struct Up {                         /* at 0x030067E2 (lane E's round-3 reserve) */
    u8 n;                           /* +0 bits 0-2 the count (0..4); bit 6 UP counted this frame; bit 7 the pose */
    u8 stamp;                       /* +1 the low byte of S.frames when +0 was written (soma_gfx.c trusts +0's bits 6
                                     * and 7 only on that frame) */
};
#define UPH (*(volatile struct Up *)0x030067E2)
#define UP_HELD 0x40
#define UP_POSE 0x80
#define HIPPO_VY  (-10240)          /* Hippogryph: 10 px/f up on the press frame, then ordinary gravity */
#define HIPPO_T   45                /* animation 36's frames; releasing A does not cut the rise */
/* m8 42: the Hippogryph at a ceiling and its refresh (vanilla Aria measured, tools/spikes/soma-mode/hippo.py; cvaos
 * sub_08019180, sub_080190E0 and sub_08018B98 read). Its rise meeting a ceiling puts him in Aria's state 6: against
 * the ceiling, still, animation 37, for 20 frames, then one frame more before he falls; nothing is taken meanwhile (A,
 * L, B and a direction tried). The Hippogryph clears the double jump's flag and the double jump the Hippogryph's,
 * and in the air once his fall is faster than 1.125 px/f (0x12000, read; 1.117 not yet, 1.281 cleared) the
 * Hippogryph comes back. */
#define HIPPO_BONK_T 21             /* the stop's frame and the 20 after it hold him at the ceiling (vy 0) */
#define HIPPO_REFRESH_VY 1152       /* 1.125 px/f */
#ifdef SOMA_MUT_OLD_FALL
#define DJ_VY     (-4198)           /* the soma-moves check's breakage: the study's -4.1 px/f */
#else
#define DJ_VY     (-4224)           /* m5: double jump -4.125 px/f, measured in vanilla Aria (tools/spikes/backdash) */
#endif
/* m5: Aria's fall (measured in vanilla Aria, tools/spikes/backdash/fall.py, and its jump code read, cvaos
 * 0x080193A8-0x080193FE). Each frame: gravity 0.2266 px/f^2 while his vertical speed is under 0.125 px/f (falling
 * slowly or rising), 0.1016 once it is above; and once the speed is above -0.25 px/f a second acceleration (Aria's
 * player entity +0x54) is added, then grows by 1/64 a frame up to 0.0625. Letting A go while rising faster than
 * -0.25 sets the speed to -0.25 and that acceleration to -0.125; holding A while the speed is between -1.75 and 0.125
 * lowers it by 1/32 a frame down to -0.125 (the float at the top of a held jump). It is 0 at a jump and -1/16 on the
 * ground and at a knockback (Aria's own figures). The rule reproduces Aria's speeds frame by frame for a held jump,
 * jumps let go after 1, 6 and 12 frames, a double jump's top and the knockback (INFERRED as a whole: the second
 * acceleration's own update was not read, only measured). */
#define GRAVITY_FALL (0x1A00 >> 6)  /* 0.1016 px/f^2 */
#define AY_CUT    (-(0x2000 >> 6))  /* -0.125 */
#define AY_GROUND (-(0x1000 >> 6))  /* -1/16 */
#define AY_STEP   (0x400 >> 6)      /* 1/64 a frame */
#define AY_MAX    (0x1000 >> 6)     /* 0.0625 */
#define AY_FLOAT  (0x800 >> 6)      /* 1/32 a frame while A is held near the top */
#define KNOCK_VX  (0x18000 >> 6)    /* 1.5 px/f away: the study's figure, measured in Aria in mid-air (numbers.h) */
#define KNOCK_VY  (-(0x20000 >> 6)) /* -2.0 px/f: likewise */
#define WET_KNOCK_T 12              /* lane PB, batch 14: Samus's hurt pose in frames, mf CONVERT_SECONDS(.2f) */
#define STEP      (8 * 4)          /* 8 px step-up and slope-follow height: ASSUMED */
#define IFRAMES   60                /* ASSUMED: Soma's real invincibility time not measured */

/* m5: a velocity brought towards rest by dec, never past it. */
static s32 rest(s32 v, s32 dec)
{
    return v > dec ? v - dec : v < -dec ? v + dec : 0;
}

/* Current box height: HEIGHT standing, LOW_H crouched or sliding. */
/* m8 (docs/design/m8-soma-mode.md 17, the Soma mode only): the mid-air slide. 0x03006176 1 while a slide begun in
 * the air runs (it does not end on leaving the ground), 0x03006177 slides begun in the air (diagnostic). */
#define AIR_SLIDE (*(volatile u8 *)0x03006176)
#define AIR_SLIDES (*(volatile u8 *)0x03006177)
/* Round 6's playtest batch (lane E, docs/design/m8-soma-engine-r6.md 9-15): IWRAM 0x03006E80-0x03006E8F (lane E's range
 * 0x03006E80-0x03006E9F, the shared notes' r6-ram.md; m3-heroes.md 6). Fusion's start-up clears it. */
struct E6 {
    s32 landVy;             /* +0 the speed he met the floor with at his last landing (souls.c: the kick's hard landing) */
    u8 batCuts;             /* +4 the kick's hard landings the Giant Bat cut short (diagnostic) */
    u8 ctxSlides;           /* +5 mid-air slides begun before a one-tile opening (diagnostic) */
    u8 ctxNone;             /* +6 DOWN+A in mid-air with no opening ahead (diagnostic) */
    u8 surfRises;           /* +7 frames Undine's surface rose under him and lifted him (diagnostic) */
    u8 gapThrows;           /* +8 Mandragora thrown from a crouch in a one-tile gap (diagnostic) */
    u8 pad[7];
};
#define E6 (*(volatile struct E6 *)0x03006E80)
/* The Buer hop (the lead, 2026-11-18: Samus's bomb jump for him, "Equipped, R"): with Buer the equipped blue soul, R
 * in the slide's one-block body on the ground (crouched or sliding) bounces him up in that body, as a bomb under the
 * Morph Ball bounces Samus (mf samus.c SamusBombBounce and its mid-air pose: from the ground yVelocity
 * SAMUS_BOMB_BOUNCE_Y_VELOCITY x 2 = 4 px/f, xVelocity 1.25 px/f toward a direction held; her gravity takes it 171
 * sub-pixels, 42.75 px: computed from the code, not measured). His own gravity: HOP_VY is the speed that gives him the
 * same rise (checked by soma-buer-hop). He moves 1.25 px/f with a direction held, keeps the low body to the landing, and
 * so goes into a one-block hole at the hop's height (the station's lidded pockets, m8-soma-mode.md 16). Buer's own
 * rule runs too (combat.c guard_step: R brings its wheels, which cost MP; no hop at 0 MP); in water without Skula
 * none, as Samus's bomb does not bounce her there (gSamusPhysics.slowed). struct Hop at 0x030066A0 (lane B's unused
 * reserve, m3-heroes.md 6): +0 on, +1 off the ground since it began, +2 hops begun. */
#define HOP_ON     (*(volatile u8 *)0x030066A0)
#define HOP_AIR    (*(volatile u8 *)0x030066A1)
#define HOP_COUNT  (*(volatile u8 *)0x030066A2)
#define HOP_VY     (-4520)          /* 4.41 px/f: his rise of 43 px under GRAVITY */
#define HOP_VX     1280             /* 1.25 px/f */
#define MVA (*(volatile s16 *)0x03006174)       /* struct Moves +0x34 (the struct is declared further down) */

/* m5: Aria's jump control in the air (the fall, above): the cut when A is let go while rising, the float when A is
 * held near the top. Not during the Hippogryph rise (Aria does not cut it: measured). */
static void air_ctl(u32 in)
{
#ifdef SOMA_MUT_OLD_FALL
    if (!(in & KEY_A) && S.vy < CUT_VY && !(*(volatile u8 *)0x03006142))
        S.vy = CUT_VY;
#else
    if (*(volatile u8 *)0x03006142)             /* MV.hippo */
        return;
    if (DK_BOUNCED)                             /* Lane O2 (souls.c struct Dk +5): after the dive kick's rebound */
        return;
    if (!(in & KEY_A) && S.vy < CUT_VY) {
        S.vy = CUT_VY;
        MVA = AY_CUT;
    }
    if ((in & KEY_A) && S.vy >= -1792 && S.vy <= 128) {
        s32 a = MVA - AY_FLOAT;
        MVA = (s16)(a < AY_CUT ? AY_CUT : a);
    }
#endif
}
#define H ((S.move == 1 || S.move == 2) ? LOW_H : HEIGHT)

/* Poses that belong to a scripted sequence Samus's own code runs: elevator 0x17, pads 0x20-0x22, 0x34-0x3B
 * (mf include/constants/samus.h, counted from SPOSE_STANDING = 0). soma-fix: also loading a save 0x3D and dying
 * 0x3E, so Fusion's own death sequence (move to the screen centre, sound, the counter that ends in game mode 8) and
 * the restore's loading pose run on Samus's code while he stays drawn as himself. */
static int scripted(u32 p)
{
    return p == 0x17 || (p >= 0x20 && p <= 0x22) || (p >= 0x34 && p <= 0x3B) || p == SPOSE_LOADING_SAVE
        || p == SPOSE_DYING;
}

/* soma-fix: Fusion's ClipdataProcessForSamus reads every row outside the room as air, so a Soma who left the room
 * downwards (tester finding b) fell without limit. Above the top stays air, as Fusion has it; the rows below the
 * bottom edge are solid for Soma, so the room's lower edge is a floor. Left of the room is solid as before. */
/* Round 4 (m8-soma-engine-r4.md 8, the lag in Sector 3's room of Novas): his update probed Fusion's
 * ClipdataProcessForSamus a dozen times a frame and cost about twice Samus's own steps (measured in scanlines). A cell
 * whose collision type is air or solid needs none of that routine's work (mf clipdata.c ClipdataConvertToCollision,
 * read: CLIPDATA_TYPE_AIR returns the type, CLIPDATA_TYPE_SOLID the type and the solid flag; ClipdataProcessForSamus has
 * no other effect): its answer is read from the same tables here (gTilemapAndClipPointers +4 pClipCollisions, the
 * tilemap clip values through Fusion's own table); slopes, hatches and the other types still go through Fusion. The
 * same answers, sooner. */
extern const u8 sa_sClipdataTilemapCollisionTypes[];
u32 soma_clip_kind(s32 ysub, s32 xsub)
{
    s32 w = *(volatile u16 *)(sa_gBackgroundsData + 0x1C);
    u32 c;
    if ((xsub >> 6) >= w)
        return 1;                                   /* Fusion: out of the room across, solid */
    c = (*(const u16 *volatile *)(sa_gBackgroundsData + 0x18))[(ysub >> 6) * w + (xsub >> 6)];
#ifndef SOMA_MUT_COST_OLD          /* the soma-cost check's breakage: every probe through Fusion, as before round 4 */
    c = c & 0x8000 ? sa_sClipdataTilemapCollisionTypes[c & 0x7FFF]
                   : (*(const u8 *volatile *)(sa_gTilemapAndClipPointers + 4))[c];
    if (c <= 1)
        return c;                                   /* CLIPDATA_TYPE_AIR, CLIPDATA_TYPE_SOLID */
#endif
    return (sa_ClipdataProcessForSamus((u16)ysub, (u16)xsub) & SOLID) != 0;
}

static int solid(s32 ysub, s32 xsub)
{
    if (xsub < 0)
        return 1;
    if (ysub < 0)
        return 0;
    if (SA_MUTATE != 3 && ysub >= (s32)(*(volatile u16 *)(sa_gBackgroundsData + 0x1E)) * 64)
        return 1;
    return (int)soma_clip_kind(ysub, xsub);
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
/* Lane R, round 6's playtest batch (the lead, 2026-11-21: "Multi hits don't work with weapons (tested with Cutall), do a
 * multihit audit"; m11-soma-elements.md 16). Aria, measured (tools/spikes/soma-elements/multihit.py, every weapon on a
 * held zombie): one swing hits an enemy again once (the weapon's record +0x17) + 1 frames have passed since its last
 * hit, while the box still meets it (the enemy's hit list keeps kind 3 with that wait): Cutall, Vjaya, Onikiri,
 * Kunitsuna, Yasutsuna, Muramasa and the Tallhammer (+0x17 = 6) twice 7 frames apart, Gungner three times, Mach Punch
 * and the Kaiser Knuckle (7) twice 8 apart; a wait of 10 or more outlasts every swing's box (once). So W.hitMask is now
 * "met and still waiting": a slot's bit goes when its wait (here, per slot) has run out. */
#define WWAIT ((volatile u8 *)0x03006FA0)       /* 24 bytes: frames before the swing meets that sprite slot again */
#define WMET (*(volatile u32 *)0x03006FB8)      /* the slots whose wait ran out this swing (met again: see swing_hit) */
/* Round 6's second small batch (the lead, 2026-11-21: "Charged multi hits: Only the first hit"; m11-soma-elements.md
 * 20): set while swing_hit tests a slot it meets again; soma_charged_strike() is then 0, so a re-hit of the charged swing
 * is the swing's ordinary one (its worth and its Fusion weakness, a plain beam: Reading), as her charged shot hits once */
#define WREHIT (*(volatile u8 *)0x03006FBC)

extern const u8 sa_aria_weapons[];
extern u32 sa_ClipdataProcess(u16 y, u16 x);
extern volatile u8 sa_gCurrentClipdataAffectingAction;
extern u8 sa_ProjectileGetSpriteWeakness(u8 slot);
extern u8 sa_ProjectileInit(u8 type, u16 y, u16 x, u8 part);
extern volatile u8 sa_gProjectileData[];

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

/* Lane W, W2 (docs/design/m8-soma-weapons.md 10-14): the swing's box is Aria's own, frame by frame, from the weapon's
 * sprite data (weapons.c sw_box), for every class; the three interpolated profiles of stage 4 (port-soma-combat.md
 * 2.2) are gone. */
extern u32 sw_box(u32 r, s32 x, s32 y, u32 left, u32 crouched, int (*solid)(s32, s32));
extern void sw_gun_hit(void);
#define WS_L (*(volatile s16 *)0x0300658C)      /* weapons.c struct Ws: the live box, Fusion sub-pixels */
#define WS_R (*(volatile s16 *)0x0300658E)
#define WS_T (*(volatile s16 *)0x03006590)
#define WS_B (*(volatile s16 *)0x03006592)
#define SPR_STATUS_EXISTS 1
#define SPR_STATUS_HIDDEN (1 << 13)
#define SPR_STATUS_IGNORE_PROJECTILES (1 << 15)

/* Blocks, hatches and Zazabi's own rule (lane W, W2, m8-soma-weapons.md 12): still stage 4's reach, unchanged. They have
 * no counterpart in the castle, and with Aria's own box the Knife reaches 28 px where this reaches 39 (from where an
 * arrival puts him in front of a hatch he would have to step closer first, measured at Sector 1's save room) and meets
 * Zazabi's falling mouth only as it reaches his head (measured in soma-boss-zazabi: 4 hits in 9,000 frames, not 10).
 * Left for the lead to choose. Per-class timing and box, in pixels relative to Soma's feet (x forward, y up), from the emulator
 * swings in port-soma-combat.md 2.2 (Short Sword, Broadsword, Spear rows): measured behaviour, not ROM bytes, through
 * three key frames interpolated over the active window. */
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

/* The stage-4 box at frame t, in Fusion sub-pixels (4 per px): l, r, top, bottom. */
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
    if (sa_gSamusData.direction & KEY_RIGHT) { *l = x + x0 * 4; *r = x + x1 * 4; }
    else { *l = x - x1 * 4; *r = x - x0 * 4; }
    if (S.move == 1)
        y += 13 * 4;            /* stage 4: a crouched swing is 13 px lower (the blade's measured offset in Aria) */
    *tp = y - y1 * 4;
    *bt = y - y0 * 4;
}

/* The clip value of the block at a point (Fusion sub-pixels; gBackgroundsData +0x18 pClipDecomp, +0x1C width, +0x1E
 * height), 0 outside the room. */
static u32 clip_at(s32 ysub, s32 xsub)
{
    s32 bx = xsub >> 6, by = ysub >> 6, w = *(volatile u16 *)(sa_gBackgroundsData + 0x1C);
    if (xsub < 0 || ysub < 0 || bx >= w || by >= (s32)(*(volatile u16 *)(sa_gBackgroundsData + 0x1E)))
        return 0;
    return (*(volatile u16 *volatile *)(sa_gBackgroundsData + 0x18))[by * w + bx];
}

/* A cell a beam's action can change by its clip: one with a behaviour (a block), or a tilemap clip (a hidden tank's,
 * 0x801C), as mf BlockApplyClipdataAction reads them; a plain wall or floor (behaviour 0) has none. (Hatches are found
 * by position, mf BgClipCheckProjectileHitHatch: the top point's call, made whatever the cell, keeps opening them.) */
static u32 acts_at(s32 ysub, s32 xsub)
{
    u32 c = clip_at(ysub, xsub);
    if (!c)
        return 0;
    if (c & 0x8000)
        return 1;
    return (*(const u16 *volatile *)(sa_gTilemapAndClipPointers + 8))[c] != 0;
}

/* Lane C, round 6 (charge.c struct Chg +4): this frame's press of B is a full charge let go (the charged swing), which
 * swings whatever else is held: UP does not make it the red soul's throw. */
#define CHG_GO (*(volatile u8 *)0x03006E64)
/* boss.c boss_shielded's need: the attack is a swing, so a Mega-X part in front is not one it acts on unless the
 * charged swing's need says so (lane C, 2026-11-21: Mega-X's any-weapon rule ends for swings, not for red souls) */
#ifndef SOMA_CHG_MUT_MEGAX_ANY
#define SH_SWING 0x400
#else
#define SH_SWING 0
#endif

#define BLADE_LAST ((volatile s16 *)0x030066C0)  /* m8 58: the blade's box last gone over (boss.c struct Fx +0xC) */

/* m8-soma-mode.md 58: a cell the blade's own box passes to Fusion: a block or a tank (mf ClipBehavior 16-52,
 * CLIP_BEHAVIOR_BLOCK_START to _END with the tanks inside it), or a tilemap clip of a reforming block (5-13) or a tank
 * (0x1C-0x1E). beh: the room's behaviour table (gTilemapAndClipPointers +8). */
static u32 blade_cell(u32 c, const u16 *beh)
{
    if (c & 0x8000) {
        c &= 0x7FFF;
        return (c >= 5 && c <= 13) || (c >= 0x1C && c <= 0x1E);
    }
    return beh[c] >= 16 && beh[c] <= 52;
}

/* Zazabi, then blocks and hatches (Fusion's own ClipdataProcess with CAA_BEAM, as a beam's collision test does, at three
 * points down the box's leading edge), with the stage-4 box inside its class's window (classes past the thrust as the
 * sword, as before W2). */
static void swing_clip(void)
{
    const struct Prof *p = &sProf[W.cls <= CLS_THRUST ? W.cls : CLS_SWORD];
    s32 l, r, t, b, xe, k, bx0 = 1, bx1 = 0, by0 = 1, by1 = 0;
    /* m8-soma-mode.md 58 (the lead, 2026-11-19: "Sword swipes don't immediately and reliably break beam blocks, there's
     * often a delay"). The points below follow stage 4's box, which is not the blade drawn: measured
     * (tools/spikes/soma-mode/notes_1119c.py swingblock), the drawn blade's own box (Aria's, weapons.c sw_box, the one
     * sprites meet) covered a shot block 2 to 8 frames before a point broke it, or for its whole swing without one
     * breaking it (the Bastard Sword two blocks ahead, the Broadsword at his feet, the Spear in the air). Now every
     * frame the blade's box is live, each cell it covers that a beam's action can change (acts_at) is acted on, with
     * Fusion's ClipdataProcess and CAA_BEAM as below; stage 4's points stay for what they reach beyond it (hatches,
     * whose call is made whatever the cell, and blocks the blade does not reach), not again for a cell done here. */
#ifndef SOMA_MUT_SWING_BLADE_OFF    /* the soma-fixes-1119c check's breakage: stage 4's points only, as before */
    if (*(volatile u8 *)0x03006588 && W.t) {        /* weapons.c struct Ws +0: the box is live this frame */
        /* Only cells with a block or a tank are passed to Fusion (blade_cell): a heavy weapon's box covers up to 25
         * cells, and the MARS demo base has almost no time to spare in his heaviest swings (soma-weapon-gfx-mars-demo,
         * Claimh Solais, measured: a few dozen instructions more a frame cost it a frame). So the room's tables are
         * read once, air is passed over first, and a box the same as the frame before's (the blade's rows last two
         * frames) is not gone over again: what it covers was acted on then. */
        extern void boss_blade_call(void);
        s32 l0 = WS_L, r0 = WS_R, t0 = WS_T, b0 = WS_B;
        bx0 = l0 >> 6;
        bx1 = r0 >> 6;
        by0 = t0 >> 6;
        by1 = b0 >> 6;
        if (W.t == 1 || BLADE_LAST[0] != l0 || BLADE_LAST[1] != r0 || BLADE_LAST[2] != t0 || BLADE_LAST[3] != b0) {
            const u16 *clip = *(const u16 *volatile *)(sa_gBackgroundsData + 0x18);
            const u16 *beh = *(const u16 *volatile *)(sa_gTilemapAndClipPointers + 8);
            s32 cw = *(volatile u16 *)(sa_gBackgroundsData + 0x1C), ch = *(volatile u16 *)(sa_gBackgroundsData + 0x1E);
            s32 cx, cy;
            BLADE_LAST[0] = (s16)l0;
            BLADE_LAST[1] = (s16)r0;
            BLADE_LAST[2] = (s16)t0;
            BLADE_LAST[3] = (s16)b0;
            for (cy = by0 < 0 ? 0 : by0; cy <= by1 && cy < ch; cy++) {
                const u16 *row = clip + cy * cw;
                for (cx = bx0 < 0 ? 0 : bx0; cx <= bx1 && cx < cw; cx++) {
                    u32 c = row[cx];
                    s32 px, py;
                    if (!c || !blade_cell(c, beh))
                        continue;
                    px = cx * 64 + 32;
                    py = cy * 64 + 32;
                    if (px < l0) px = l0;
                    if (px > r0) px = r0;
                    if (py < t0) py = t0;
                    if (py > b0) py = b0;
                    sa_gCurrentClipdataAffectingAction = CAA_BEAM;
                    sa_ClipdataProcess((u16)py, (u16)px);
                    W.caaCalls++;
                    boss_blade_call();
                }
            }
            sa_gCurrentClipdataAffectingAction = CAA_NONE;
        }
    }
#endif
    if (W.t < p->start || W.t > p->end)
        return;
    swing_box(p, W.t, &l, &r, &t, &b);
    {
        extern void soma_el_set_attack(u32 el);
        extern u32 soma_el_weapon(void);
        soma_el_set_attack(soma_el_weapon());  /* Lane R: Zazabi's hit takes the weapon's elements */
    }
    boss_attack(&W.hitMask, l, r, t, b);    /* Lane B (boss.c, m8-soma-bosses.md 5): Zazabi's own damage rule (lane W:
                                             * with stage 4's box, as before W2) */
    xe = (sa_gSamusData.direction & KEY_RIGHT) ? r : l;
    for (k = 0; k < 3; k++) {
        s32 ye = t + (b - t) * k / 2;
        /* Only the calls that can act are made below the top point: a cell with no block (acts_at). The weapon's
         * drawing runs close to the frame (m8-soma-weapons.md 5.2): two extra calls on air cost the MARS demo base a
         * frame (soma-weapon-gfx-mars-demo), and on a plain wall the Hammer's air swing (soma-swing-mars-demo; both
         * measured). */
#ifdef SOMA_MUT_SWING_TOP_ONLY      /* the soma-fixes-1118 check's breakage: standing, only the top point, as before */
        if (k && S.move != 1)
            break;
#endif
        if (k && !acts_at(ye, xe))
            continue;
        if (k && (xe >> 6) >= bx0 && (xe >> 6) <= bx1 && (ye >> 6) >= by0 && (ye >> 6) <= by1
            && blade_cell(clip_at(ye, xe), *(const u16 *volatile *)(sa_gTilemapAndClipPointers + 8)))
            continue;                       /* m8 58: the blade's box acted on this cell this frame */
        if (xe >= 0 && ye >= 0) {
            /* Fusion's ClipdataProcess clears the action each call, so with it set once only the top point ever
             * acted (since stage 4), and a crouched swing never broke a block at floor level (the lead, 2026-11-18:
             * "Swords can't hit floor level blocks while crouching"; tools/spikes/soma-mode/notes_1118.py). Every
             * swing now acts at all three points: crouched since 2026-11-18, standing and in the air since the lead's
             * "the sword should be able to break beam blocks" (2026-11-19: the hidden block of Sector 4's save room
             * lies at his feet on its ledge, below a standing swing's top point; m8-soma-mode.md 56). */
#ifndef SOMA_MUT_SWING_CAA_ONCE     /* the soma-fixes-1118 check's breakage: the action set once, as before */
            if (1)
#else
            if (k == 0)
#endif
                sa_gCurrentClipdataAffectingAction = CAA_BEAM;
            sa_ClipdataProcess((u16)ye, (u16)xe);
            W.caaCalls++;
        }
    }
    sa_gCurrentClipdataAffectingAction = CAA_NONE;
}

/* One live frame of the weapon's box (Aria's, weapons.c): the sprites in it. Returns the sprites it touched (whether
 * they took damage or not). */
/* Lane R, round 5 (elements.c, docs/design/m11-soma-elements.md): the weapon's elements (its record +0x10) against the
 * station's table by Aria's rule, on the swing's worth before the scale; the hit's effect and sound by the index the
 * rule gives. Milican's Sword (the petrify element, Stone 0x100): a sprite weak to freezing is frozen as Fusion's Ice
 * Missile freezes it, as combat.c attack_box's ON_FREEZE does for Catoblepas and Cockatrice (m8-soma-mode.md 61; the
 * lead, 2026-11-19: "Petrify weapons functions as Ice does"). */
#define EL_STONE 0x100
#define WEAK_FREEZE 0x40                /* mf WEAKNESS_CAN_BE_FROZEN */
extern u32 soma_el_weapon(void);
extern u32 soma_el_worth(u32 slot, u32 atk, u32 d);
extern u32 soma_el_bonus(u32 slot);
extern u32 soma_el_n(void);
extern void soma_el_froze(void);
extern void sc_freeze_slot(u32 slot, u32 sound);        /* combat.c: Fusion's Ice Missile freeze (m8 61) */
extern void soma_snd_hit(u32 n);                        /* sound.c: the hit's element song */

/* Lane C, round 6 (charge.c, docs/design/m13-charged-swing.md): his swing running now counts as Fusion's charged beam:
 * the charged swing (a full charge let go) alone. Until 2026-11-21 any swing of a heavy weapon (Aria's class 1,
 * m8-soma-bosses.md 8.3) counted too; the lead then: "No heavy weapon weakness rule for charge beam. Only the charged
 * shot should act as charge damage for charge weak enemies", and for Mega-X and the SA-X's monster "Yes, charged swing
 * only" (m13 5). Lane S's rule for the SA-X's monster asks this. */
u32 soma_charged_strike(void)
{
    extern u32 soma_chg_on(void);
    if (!W.t || WREHIT)                 /* Lane R, round 6's second small batch: a re-hit is not charged (WREHIT) */
        return 0;
#ifdef SOMA_CHG_MUT_HEAVY_CHARGED   /* the soma-charge checks' breakage: a heavy weapon's swing is charged, as before */
    if (W.cls == CLS_HEAVY)
        return 1;
#endif
#ifndef SOMA_CHG_MUT_PLAIN          /* the soma-charge check's breakage: the charged swing is a plain beam */
    return soma_chg_on();
#else
    return 0;
#endif
}

/* Lane C, for lane B (2026-11-21, m13 7; the lead: "BOX and XBOX should be hittable with a charged weapon swing (if
 * it's an overhead swing weapon like Claymore, Broadsword, Joyuse, Claimh, Final Sword, Yatsutsuna, Kunitsuna, Katana
 * etc)"): his swing running is the charged swing of an overhead weapon. Overhead is Aria's class 1, the heavy class:
 * the turned picture from behind his head to the ground in front (weapons.c), every weapon the lead named. */
u32 soma_charged_overhead(void)
{
    return soma_charged_strike() && W.cls == CLS_HEAVY;
}

static u32 swing_hit(s32 l, s32 r, s32 t, s32 b)
{
    s32 i;
    u32 k, touched = 0, landed = 0, any, armour, el = soma_el_weapon(), fz, n, best = 0;
    u8 need = soma_charged_strike() ? (WEAK_CHARGE | WEAK_BEAM) : WEAK_BEAM;   /* charged beam, else beam */
    extern u32 boss_shielded(u32 slot, s32 l, s32 r, s32 t, s32 b, u32 need);
    extern void boss_turned(u32 slot);
    extern u32 boss_any_weapon(u32 slot);
    extern void boss_any_weapon_hit(void);
    extern void boss_not_weak(u32 slot);
    extern u32 sc_gate_behind(volatile u8 *s);
    u32 wait = sa_aria_weapons[(u32)(W.weapon < 59 ? W.weapon : 0) * 28 + 0x17] + 1u;
    extern u32 boss_box_open(u32 slot, s32 l, s32 r, s32 t, s32 b, u32 kind);
    extern void boss_box_hit(u32 kind);
    extern u32 soma_charged_overhead(void);
    extern s32 boss_open_bottom(volatile u8 *s);
    extern void boss_open_hit(u32 slot, s32 t);
    for (i = 0; i < 24; i++) {
        volatile u8 *sp = sa_gSpriteData + i * 0x38;
        s32 sy, sx;
        u32 dmg, open = 0, bxk = 0;
        u8 weak;
        if (W.hitMask & (1u << i))
            continue;
        /* lane W: as Fusion's own projectile tests (mf projectile.c): a sprite that is hidden or ignores projectiles
         * is not there for the swing (the Charge Core-X's closed eye, lane B's note) */
        if ((*(volatile u16 *)sp & (SPR_STATUS_EXISTS | SPR_STATUS_HIDDEN | SPR_STATUS_IGNORE_PROJECTILES))
            != SPR_STATUS_EXISTS)
            continue;
        if (*(volatile u16 *)(sp + 0x14) == 0)
            continue;
        /* Lane R, round 6's batch: a sprite the swing meets again (its wait ran out, WMET) is not held back by the
         * ordinary flash of the swing's own hit (Fusion's ProjecileDealDamage sets 5, 9 or 17; Fusion's projectiles do
         * not wait for it, mf ProjectileCheckHittingSprite, read; as combat.c's Slime); a longer window still holds */
        if (sp[0x2C] && (!(WMET & (1u << i)) || (sp[0x2C] & 0x80) || (sp[0x2C] & 0x7F) > 17))
            continue;
#ifndef SOMA_MUT_CHG_EVERY_HIT      /* the soma-swingscale check's breakage (chargedmulti): every hit charged */
        WREHIT = (u8)((WMET >> i) & 1); /* Lane R, round 6's second small batch: this slot met again (WREHIT, above) */
#endif
        need = soma_charged_strike() ? (WEAK_CHARGE | WEAK_BEAM) : WEAK_BEAM;  /* charged beam, else beam (per slot) */
        sy = *(volatile u16 *)(sp + 2);
        sx = *(volatile u16 *)(sp + 4);
        if ((sp[0x1D] == 0x31 || sp[0x1D] == 0x6C) && (sp[0x34] & 0x80)) {
            /* Lane B, round 6's batch (boss.c boss_box_open, m8-soma-bosses.md 12.3): B.O.X.'s and X-B.O.X.'s centre met
             * through the wider opening from above, or by the charged swing of an overhead weapon from wherever */
            bxk = soma_charged_overhead() ? 2 : 0;
            open = boss_box_open((u32)i, l, r, t, b, bxk);
        }
        if (!open) {
            if (sx + *(volatile s16 *)(sp + 0x0E) > r || sx + *(volatile s16 *)(sp + 0x10) < l)
                continue;
            /* the final batch (boss.c boss_open_bottom, m8-soma-bosses.md 14): the Omega's weak point reaches lower
             * for his attacks (the lead: "open the hitbox a bit") */
            if (sy + *(volatile s16 *)(sp + 0x0A) > b
                || (sp[0x1D] == 0xC3 ? boss_open_bottom(sp) : sy + *(volatile s16 *)(sp + 0x0C)) < t)
                continue;
        }
        if (sp[0x1D] == 0x0F && sc_gate_behind(sp))
            continue;                       /* m8-soma-souls.md 7.4 (combat.c): no swing meets a gate's switch from
                                             * behind its gate (the lead's wave-gate rule) */
        weak = sa_ProjectileGetSpriteWeakness((u8)i);
        {   /* Lane S, round 6 (mirror.c mirror_sax_swing, m12-sax-soma.md 13; the lead, 2026-11-20): the SA-X's monster
             * takes only his charged strikes, its Core-X no swing */
            extern u32 mirror_sax_swing(u32 slot, u32 weak);
            weak = (u8)mirror_sax_swing((u32)i, weak);
        }
        /* m8-soma-mode.md 58 (boss.c): any weapon was a charged beam to Mega-X and its shields (2026-11-19); since
         * 2026-11-21 (the lead: "Yes, charged swing only") only the charged swing hurts them, by its own need */
#ifdef SOMA_CHG_MUT_MEGAX_ANY       /* the soma-fixes-1119c check's breakage: any swing hurts Mega-X, as before */
        any = !(weak & need) && (weak & WEAK_CHARGE) && boss_any_weapon((u32)i);
#else
        any = 0;
#endif
        {   /* lane S (mirror.c, m12-sax-soma.md): every weapon of his hurts the SA-X's Soma on every base (vanilla's SA-X
             * is weak to freezing alone, MARS's to the Charge Beam too) */
            extern u32 mirror_any_weapon(u32 slot);
            if (*(volatile u8 *)0x03006C41 && !(weak & need) && mirror_any_weapon((u32)i))   /* (mirror.c Mh +1) */
                any = 1;
        }
        armour = sp[0x34] & ((1 << 3) | (1 << 6));
#ifdef SOMA_MUT_OMEGA_EARLY         /* soma-boss-omega's breakage (round 5, lane B): the Omega Metroid's immunity before
                                     * its X is absorbed passed, as if his weapons hurt it from the start */
        if (sp[0x1D] == 0xC3 && !(sp[0x34] & 0x80))
            armour = 0;
#endif
        fz = 0;
#ifndef SOMA_EL_MUT_NO_PETRIFY      /* the soma-elements check's breakage: Milican's Sword freezes nothing */
        if ((el & EL_STONE) && !(sp[0x34] & (1 << 6)))
            fz = weak & WEAK_FREEZE;        /* Lane R: what her Ice Missile freezes */
#endif
        {   /* Lane M, batch 16 (mirror.c mirror_freeze_ok, m14-sox.md 15.6): the mirror's freeze lockout, hurt unfrozen */
            extern u32 mirror_freeze_ok(u32 slot);
            if (fz && *(volatile u8 *)0x03006C41 && !mirror_freeze_ok((u32)i))     /* (mirror.c Mh +1) */
                fz = 0;
        }
        /* m8 58 (boss.c): an armoured sprite nearer hides one the swing would hurt or stop (asked only then: the MARS
         * demo base has almost no time to spare in his heaviest swings) */
        /* Lane R, round 5 (boss.c): any sprite the swing cannot act on hides it too, the way taken from him (what the
         * swing acts on: its beam weakness, Mega-X's any-weapon rule, Milican's freeze) */
        if (!armour && !open && ((weak & need) || any || fz || sp[0x1D] == 0x74)
            && boss_shielded((u32)i, l, r, t, b, need | 0x100 | SH_SWING | ((el & EL_STONE) ? WEAK_FREEZE : 0)))
            continue;
        W.hitMask |= 1u << i;
        WWAIT[i] = (u8)wait;                /* Lane R, round 6's batch: Aria's re-hit wait (above, at WWAIT) */
        touched++;
        W.lastWeak = weak;
        W.lastSlot = (u8)i;
        /* As Fusion's beam handlers: solid-for-projectiles (bit 3) or immune (bit 6) take nothing. */
        if (armour || !((weak & need) || any)) {
            if (fz) {
                /* Lane R (combat.c attack_box's ON_FREEZE, mf ProjectileIceMissileHitSprite): solid for projectiles,
                 * frozen and not hurt, no sound; weak to freezing alone (a Ripper), frozen and not hurt */
                if (armour) {
                    if ((sp[0x2C] & 0x7F) < 2)  /* mf ProjectileSetIsftForSolid */
                        sp[0x2C] = (u8)((sp[0x2C] & 0x80) | 2);
                    if (!sp[0x32])
                        sc_freeze_slot((u32)i, 0);
                } else
                    sc_freeze_slot((u32)i, 1);
                soma_el_froze();
                continue;
            }
            W.blocked++;
            boss_turned((u32)i);            /* Lane R, round 5 (boss.c): it answers as to her shot it cannot hurt */
            if (!armour)
                boss_not_weak((u32)i);      /* m8 58 (boss.c): a blue X stops as for Samus's beam */
            continue;
        }
        if (any)
            boss_any_weapon_hit();
        if (open)
            boss_box_hit(bxk);              /* Lane B, round 6's batch: counted (boss.c struct B6) */
        if (sp[0x1D] == 0xC3)
            boss_open_hit((u32)i, t);       /* the final batch (boss.c struct Ob): the Omega's weak point, counted */
        landed++;
        k = boss_k((u32)i);                 /* Lane B (boss.c): a boss's sprites take his damage on their own scale */
        dmg = soma_el_worth((u32)i, el, W.atk);     /* Lane R: Aria's weak and resist, on Aria's figure */
        {
            extern u32 soma_chg_worth(u32 d);
            if (!WREHIT)                    /* Lane R, round 6's second small batch: the first hit alone (WREHIT) */
                dmg = soma_chg_worth(dmg);  /* Lane C, round 6 (charge.c): a charged swing's worth times 3 (the lead) */
        }
        /* Lane R, round 6 (numbers.h SOMA_SWING_NUM, m11-soma-elements.md 13): his weapon's hit scaled up on a sprite
         * that is no boss, before the remainder (which stays in SOMA_DMG_OUT_K's unit, as his souls' hits use it) */
#ifdef SOMA_MUT_SWING_BOSS          /* the soma-swingscale check's breakage: bosses' sprites scaled as well */
        dmg = dmg * SOMA_SWING_NUM / SOMA_SWING_DEN;
#elif !defined(SOMA_MUT_SWING_OLD)  /* the soma-swingscale check's breakage: round 5's swing, x 1 */
        if (k == SOMA_DMG_OUT_K)
            dmg = dmg * SOMA_SWING_NUM / SOMA_SWING_DEN;
#endif
        n = soma_el_n();
        if (n > best)
            best = n;
        {
            extern void soma_efx_hit(u32 slot, u32 n, s32 l, s32 r, s32 t, s32 b);
            soma_efx_hit((u32)i, n, l, r, t, b);    /* m8-soma-mode.md 63 (elemfx.c): Aria's element hit graphic */
        }
        dmg += W.frac[i];
        W.frac[i] = (u8)(dmg % k);
        dmg /= k;
        dmg += soma_el_bonus((u32)i);       /* Lane R: a Curse weakness's quarter of its health */
        if (fz) {
            /* Lane R (combat.c attack_box, m8 61): hurt and frozen; a hit that would kill it unfrozen leaves it 1
             * health, frozen; a frozen one it kills dies */
            u32 hp = *(volatile u16 *)(sp + 0x14);
            if (dmg >= hp && !sp[0x32])
                dmg = hp - 1;
            W.lastDmg = (u8)dmg;
            if (dmg) {
                sa_ProjecileDealDamage((u8)i, (u16)dmg);
                W.dealt += dmg;
                S.hits++;
                S.lastHitSlot = i;
            }
            if (*(volatile u16 *)(sp + 0x14) == 0) {
                W.kills++;
                soma_hero_kill((u32)i);
                continue;
            }
            if ((sp[0x2C] & 0x7F) < 17)
                sp[0x2C] = (u8)((sp[0x2C] & 0x80) | 17);
            sc_freeze_slot((u32)i, 1);
            soma_el_froze();
            continue;
        }
        W.lastDmg = (u8)dmg;
        if (dmg == 0)
            continue;
        sa_ProjecileDealDamage((u8)i, (u16)dmg);
        W.dealt += dmg;
        S.hits++;
        S.lastHitSlot = i;
        if (*(volatile u16 *)(sp + 0x14) == 0) {
            W.kills++;
            soma_hero_kill((u32)i);         /* m8: the kill's experience (hero.c) */
        }
    }
    WREHIT = 0;                             /* Lane R, round 6's second small batch: no slot under test from here */
    if (landed)                             /* the lead, 2026-11-19: the weapon's element sound (sound.c); Lane R:
                                             * the highest index the rule gave this frame's hits */
        soma_snd_hit(best);
    return touched;
}

/* stage 4 (combat.c, docs/design/m4-soma-combat.md): the attack state's clock, the weapon and soul of his record, the
 * red soul and his MP. */
extern u32 sc_tick(void);
extern void sc_cancel(void);
extern u32 sc_busy(void);
extern u32 sc_swing_clock(void);
extern void sc_swing_begin(u32 cls, u32 stance);
extern u32 sc_landed(u32 cls);
extern u32 sc_ground_lock(void);
extern s32 sc_slow(s32 v);
extern u32 sc_fr(u32 set);
extern void sc_mp_regen(void);
extern u32 sc_soul_throw(u32 grounded);
extern void sc_souls_step(void);
extern void sc_souls_clear(void);

/* Independent verification of stage 4 (docs/design/m4-soma-combat.md 10). Samus's code takes his body: an elevator
 * ride, a pad's sequence. soma_update does not run again until her pose is an ordinary one, so whatever attack was
 * in progress would stay as it is, drawn, for the whole time (a swing begun as a navigation pad took him kept the blade
 * out through the briefing and the facing pose after it). The attack state and the spears end here. */
static void carried_begin(void)
{
    *(volatile u8 *)0x030061E0 = 0;     /* m8: a hand-over ends a ladder (struct Ladder, below) */
    {
        extern void sc_bat_end(void);
        sc_bat_end();                   /* m8 29: and a flight (soma_update puts him back as himself after) */
    }
    BDC.flag = 0;                       /* m8-soma-engine-r3 1: and Aria's back-dash flag */
#ifndef SOMA_MUT_RIDE_DRAW      /* the soma-carried check's deliberate breakage */
    W.t = 0;
    S.attack = 0;
    { extern void sw_whip_end(void); sw_whip_end(); }  /* lane W, 2026-11-21: and Valmanway's whip */
    sc_cancel();
    sc_souls_clear();
#endif
}

/* stage 4: the weapon is the one equipped in his record (W.weapon, set by combat.c sc_resolve); the swing lasts as
 * long as the animation Aria plays for the weapon's class and his stance (0 ground, 1 air, 2 crouched). */
static void swing_start(u32 stance)
{
    const u8 *rec = sa_aria_weapons + (u32)(W.weapon < 59 ? W.weapon : 0) * 28;
    W.cls = rec[8];             /* lane W, W2: every class swings as its own (weapons.c); W.cls picks the weakness */
    W.atk = rec[10];
#ifndef SOMA_MUT_WHIP_SWING     /* the soma-swing-reach check's breakage: Valmanway swung as the Knife, as before */
    if (W.cls == 5) {
        /* Lane W, 2026-11-21 (m8-soma-weapons.md 20; the lead: "Valmanway should be in the pool as well and
         * playable"): the whip is no swing. Aria makes its entity and leaves his state, animation and movement alone
         * (weapons.c, the whip's section); a press while it is out does nothing. Its clock runs in swing_step. */
        extern u32 sw_whip_begin(u32 crouched, u32 left);
        extern void sc_whip_worth(void);
        extern void soma_snd(u32 ev);
        extern u32 soma_chg_take(u32 stance);
        if (!sw_whip_begin(stance == 2, !(sa_gSamusData.direction & KEY_RIGHT)))
            return;
        W.hitMask = 0;
        WMET = 0;
        sc_whip_worth();            /* combat.c: the swing's worth (Aria's), as sc_swing_begin sets it */
        soma_snd(soma_chg_take(stance) ? 21u : 0u);    /* the weapon's sound (Aria plays its record +0x18 too) */
        return;
    }
#endif
    W.t = 1;
    W.hitMask = 0;
    WMET = 0;                   /* Lane R, round 6's batch (swing_step) */
    sc_swing_begin(W.cls, stance);
    {
        /* m4 sound (sound.c): the weapon's swing sound and his voice. Lane C, round 6 (charge.c): the charged swing,
         * when a full charge was let go, takes Fusion's charged shot's sound in place of the weapon's */
        extern void soma_snd(u32 ev);
        extern u32 soma_chg_take(u32 stance);
        soma_snd(soma_chg_take(stance) ? 21u : 0u);    /* (sound.c SOMA_SND_CHARGED) */
    }
}

/* m8-soma-engine-r3 5 (above, at struct Up): a frame of Aria's standing path (on the ground, no direction held, not
 * crouched; the caller decides). rose: the frame he rises from a crouch (the count goes back to 0). */
static void up_step(u32 in, u32 rose)
{
    u32 n = UPH.n & 7, f = 0;
#ifdef SOMA_MUT_UP_NONE             /* the soma-uppose check's breakage: no holding-up pose, as before */
    in &= ~KEY_UP;
#endif
    if (rose || !(in & KEY_UP)) {
        n = 0;
    } else {
        f = UP_HELD;
#ifdef SOMA_MUT_UP_NOW              /* the soma-uppose check's breakage: the pose on UP's first frame, no count */
        n = 4;
#endif
        if (n < 4)
            n++;
        else
            f |= UP_POSE;
    }
    UPH.n = (u8)(n | f);
    UPH.stamp = (u8)S.frames;
}

/* m8-soma-engine-r3 1 (above, at BD_V_CANCEL): Aria's back-dash test, the same in its state 0 and its attack state. */
static u32 bd_wanted(u32 in, u32 nw)
{
#ifdef SOMA_MUT_BDC_FLAG            /* the soma-bdcancel check's breakage: no back-dash flag */
    return (nw & KEY_L) && !(in & KEY_UP) && (S.abil & 1);
#else
    return (nw & KEY_L) && !(in & KEY_UP) && (S.abil & 1) && !BDC.flag;
#endif
}

/* A back-dash begins this frame: v its speed now (it moves him from the next frame, Aria's order), next the speed the
 * frame after; its 27 frames, Aria's flag, the afterimages and the sound. */
static void bd_begin(s32 v, s32 next)
{
    S.move = 3;
    S.moveT = BD_T;
    S.bdv = next;
    S.vx = (sa_gSamusData.direction & KEY_RIGHT) ? -v : v;
    BDC.flag = 1;
#ifndef SOMA_MUT_OLD_MOVES
    MV.trail = 1;
    MV.tframe = 0;
    { extern void soma_snd(u32 ev); soma_snd(SOMA_SND_BACKDASH); }
#endif
}

/* L during a ground swing (combat.c sc_bd_cancel says whether the attack state takes it): the swing ends now and the
 * back-dash begins. Returns 1 if it did. */
static u32 bd_cancel(u32 in, u32 nw)
{
#ifdef SOMA_MUT_BDC_NONE            /* the soma-bdcancel check's breakage: L does nothing during a swing, as before */
    (void)in;
    (void)nw;
    return 0;
#else
    extern u32 sc_bd_cancel(void);
    u8 t = *(volatile u8 *)0x03006204;      /* combat.c struct Cmb +4, the attack clock (diagnostic) */
    if (!S.grounded || !bd_wanted(in, nw) || !sc_bd_cancel())
        return 0;
    BDC.cancels++;
    BDC.lastT = t;
    W.t = 0;                        /* the blade, its box and the gun's shot go this frame (swing_step) */
    S.attack = 0;
    sc_fr(0);
#ifdef SOMA_MUT_BDC_SPEED           /* the soma-bdcancel check's breakage: the ordinary back-dash's first speed */
    bd_begin(BD_V, BD_V - BD_DEC);
#else
    bd_begin(BD_V_CANCEL, BD_V);
#endif
    return 1;
#endif
}

/* stage 4: the clock is combat.c's (1 on the press frame to the animation's last frame). Lane W, W2: the box is Aria's
 * weapon entity's at row t - 1 (weapons.c sw_box); the gun's shot stops at the first sprite it touches. */
static void swing_step(void)
{
    extern u32 sw_whip_tick(void);
    extern u32 sw_whip_pose(void);
    u32 pose = 0xFF;
    W.t = (u8)sc_swing_clock();
    if (!W.t) {                 /* lane W, 2026-11-21: Valmanway's whip, its own clock (no attack state) */
        W.t = (u8)sw_whip_tick();
        if (W.t)
            pose = sw_whip_pose();
    }
    if (!W.t) {
        extern void soma_chg_swing_over(void);
        *(volatile u8 *)0x03006588 = 0;     /* weapons.c struct Ws +0: no live box */
        soma_chg_swing_over();              /* lane C (charge.c): a charged swing is over */
        return;
    }
#ifndef SOMA_MUT_WEAPON_ONCE        /* the soma-swingscale check's breakage (multihit): one hit a sprite a swing */
    {   /* Lane R, round 6's batch (WWAIT, above): every frame of the swing, live box or not, as Aria counts its hit
         * lists down each frame; only the slots met this swing (bits 0-23; bit 31 is Zazabi's, boss.c) */
        u32 m = W.hitMask & 0x00FFFFFFu, i = 0;
        while (m) {
            if ((m & 1) && WWAIT[i] && --WWAIT[i] == 0) {
                W.hitMask &= ~(1u << i);
                WMET |= 1u << i;
            }
            m >>= 1;
            i++;
        }
    }
#endif
    if (sw_box(W.t - 1u, S.x >> 8, S.y >> 8, pose != 0xFF ? pose & 1 : !(sa_gSamusData.direction & KEY_RIGHT),
               pose != 0xFF ? pose >> 1 : *(volatile u8 *)0x03006200 == 3, solid)
        && swing_hit(WS_L, WS_R, WS_T, WS_B)) {
        extern void souls_attack_met(void);
        sw_gun_hit();
        souls_attack_met();             /* Lane O2 (souls.c, m8-soma-souls.md 15): Succubus, Aria's flag 0x80000 */
    }
    swing_clip();
}

/* stage 4: the thrown soul is combat.c's (sc_soul_throw): the red soul equipped in his record, Aria's cost, Aria's
 * drawing. Before stage 4 this was one Fusion normal missile (ProjectileInit type 10), which also spent one of Samus's
 * missiles; nothing of Fusion's is fired now. */

/* Samus's own update while her code carries his body. Her weapon keys never reach it: B (fire), R (arm missiles,
 * power bombs) and SELECT. Found by the independent verification of stage 4: on the frame a ride starts her standing
 * handler runs with the frame's input, so UP+B on an elevator platform (the red soul's keys) fired her beam as the
 * ride began. The directions, A and START are hers as before (the facing pose is left with LEFT or RIGHT). The input
 * words are put back after the call: Fusion's other readers of this frame's input see what the player pressed. */
#define KEY_R 0x100
#define KEY_SELECT 4
#define HER_WEAPON_KEYS (KEY_B | KEY_R | KEY_SELECT)
static u32 carried_update(void)
{
    { extern void soma_chg_drop(void); soma_chg_drop(); }  /* lane C (charge.c): Samus's code carries him: no charge */
#ifndef SOMA_MUT_RIDE_KEYS      /* the soma-carried check's deliberate breakage: her code gets every key */
    u16 held = sa_gButtonInput, pressed = sa_gChangedInput;
    u32 req;
    sa_gButtonInput = held & ~HER_WEAPON_KEYS;
    sa_gChangedInput = pressed & ~HER_WEAPON_KEYS;
    req = sa_SamusUpdate();
    sa_gButtonInput = held;
    sa_gChangedInput = pressed;
    return req;
#else
    return sa_SamusUpdate();
#endif
}

/* ---- m8 ladders (docs/design/m8-soma-mode.md 28; the lead: "Ladders: Allow Soma to climb"; decision 6: a borrowed
 * pose of his). Samus's ladder movement (mf samus.c SamusHangingOnVerticalLadder, SamusHangingOnHorizontalLadder,
 * SamusMovingOnHorizontalLadder and the grabs in SamusCheckCollisions, read; measured for her on rungs put in the
 * Main Deck's docking hall, tools/spikes/soma-mode/ladder.py) for his body. The rungs are Fusion's movement clipdata:
 * a wall ladder (behaviour WALL_LADDER, clip values 0x19 and 0x1A, solid) and a ceiling ladder (CEILING_LADDER, 0x18,
 * solid), read through ClipdataCheckCurrentAffectingAtPosition's high half as the elevator's are. Probe points and
 * the snap are Samus's own, in Fusion sub-pixels (4 a pixel, 64 a block).
 * State at IWRAM 0x030061E0 (lane E's reserve, m8-orchestration.md 3; 0x030061EC-0x030061FF left unused). */
struct Ladder {             /* at 0x030061E0 */
    u8 kind;                /* +0 0 none, 1 a wall ladder, 2 a ceiling ladder */
    u8 t;                   /* +1 frames on it (to 255) */
    u8 clock;               /* +2 moving frames in the present cycle */
    u8 wait;                /* +3 still frames left before the next move (the ceiling's turn and cycle gap) */
    u8 grabs;               /* +4 grabs (diagnostic) */
    u8 lets;                /* +5 times he left it */
    u8 why;                 /* +6 how he last left it: 1 jumped away, 2 A, 3 off its foot, 4 landed, 5 pulled up,
                             * 6 DOWN (ceiling), 7 a hit or a hand-over, 8 a shake, 9 Fusion's mid-air request (a
                             * ledge: m8-soma-bosses.md 12.1) */
    u8 anim;                /* +7 moving frames drawn (soma_gfx.c alternates his two hanging frames by it) */
    u16 moved;              /* +8 pixels climbed or moved along (diagnostic) */
    u8 lastDir;             /* +A the direction held on the ceiling ladder last frame */
    u8 pulls;               /* +B pull-ups onto a wall ladder's top */
};
#define LAD (*(volatile struct Ladder *)0x030061E0)
#define LAD_WALL 1
#define LAD_CEIL 2
#define LAD_PULL 3                  /* m8 41: pulling himself up onto a wall ladder's top (and m8 52: onto a ledge) */
#define LAD_LEDGE 4                 /* m8 52: hanging on a ledge (Fusion's SPOSE_HANGING_ON_LEDGE) */
/* m8 41: the pull-up (lane E's round-2 reserve, IWRAM 0x030064C4-0x030064CF): where it began and ends, its step. */
struct Pull {               /* at 0x030064C4 */
    s16 sx, sy, ex, ey;     /* +0 Fusion sub-pixels */
    u8 step;                /* +8 1 .. PULL_STEPS */
    u8 n;                   /* +9 pull-ups made this way (diagnostic) */
    u8 pad[2];
};
#define PL (*(volatile struct Pull *)0x030064C4)
/* m8 42-45 (E6, the faults of m8-soma-mode.md 6; lane E's round-2 reserve, IWRAM 0x030064D0-0x030064DF). */
struct Fault {              /* at 0x030064D0 */
    u8 bonk;                /* +0 frames left of the Hippogryph's stop at a ceiling (Aria's state 6), 0 none */
    u8 bonks;               /* +1 such stops (diagnostic) */
    u8 refreshes;           /* +2 Hippogryphs given back in mid-air (diagnostic) */
    u8 noRed;               /* +3 m8 45: UP+B with no red soul refused (diagnostic) */
    u8 pad[12];             /* +4 NOT free: combat.c's struct Bal (m8 47, 48: his ATK at +4) lives here */
};
#define FT (*(volatile struct Fault *)0x030064D0)
#define PULL_STEPS 24               /* hers: 24 frames (measured, tools/spikes/soma-mode/ladder.py HERO=samus) */
#define MV_WALL_LADDER 3            /* mf CLIPDATA_MOVEMENT_WALL_LADDER */
#define MV_NO_CLIMB 4               /* mf CLIPDATA_MOVEMENT_PREVENTS_CLIMBING_INTO_FROM_LADDER */
#define MV_CEIL_LADDER 5            /* mf CLIPDATA_MOVEMENT_CEILING_LADDER */
#define LAD_GRAB_DX 31              /* SAMUS_LEDGE_GRAB_X_RANGE - 1: the wall grab's hand, in front of his middle */
#define LAD_GRAB_DY 124             /* BLOCK_SIZE * 2 - PIXEL_SIZE: its height above his feet */
#define LAD_HAND_DX 32              /* HALF_BLOCK_SIZE: the hand while he hangs on a wall ladder */
#define LAD_HAND_DY 125             /* BLOCK_SIZE * 2 - PIXEL_SIZE + 1 */
#define LAD_CEIL_GRAB_DY 128        /* BLOCK_SIZE * 2: the ceiling grab's hand */
#define LAD_CEIL_DY 144             /* BLOCK_SIZE * 2 + QUARTER_BLOCK_SIZE: the hand while he moves along it */
#define LAD_STEP 4                  /* 1 px a moving frame on either ladder (measured for her: both) */
#define LAD_WALL_MOVES 24           /* measured: 24 moving frames, then 1 still, while UP or DOWN is held */
#define LAD_CEIL_MOVES 41           /* measured: 41 moving frames, then 2 still, while the direction is held */
#define LAD_CEIL_GAP 2
#define LAD_CEIL_TURN 6             /* measured: 6 still frames from pressing the other way to the first move */
#define LAD_A_MIN 20                /* ONE_THIRD_SECOND: A does nothing on a wall ladder before this */

/* m8 52 (the lead, 2026-11-18: "Samus can grab ledges to traverse higher, and Soma can't"): the ledge grab, Samus's
 * rules (mf samus.c, read): the grab in SamusCheckCollisions, the snap in SamusSetPose, the hang in
 * SamusHangingOnLedge. In Fusion sub-pixels (4 a pixel, 64 a block), from his feet and his middle. */
#define LEDGE_DX 31                 /* SAMUS_LEDGE_GRAB_X_RANGE - 1: the grab's hand, in front of his middle */
#define LEDGE_NEAR_DY 112           /* BLOCK_SIZE * 2 - QUARTER_BLOCK_SIZE: the ledge's block must be there */
#define LEDGE_FAR_DY 128            /* BLOCK_SIZE * 2: free above the ledge */
#define LEDGE_HEAD_DY 160           /* BLOCK_SIZE * 2 + HALF_BLOCK_SIZE: free over him */
#define LEDGE_SNAP 11               /* EIGHTH_BLOCK_SIZE + PIXEL_SIZE - ONE_SUB_PIXEL: his feet 139 under the top */
#define HANG_DX 32                  /* SAMUS_LEDGE_GRAB_X_RANGE: hanging, the probes in front of his middle */
#define HANG_NEAR_DY 144            /* BLOCK_SIZE * 2 + QUARTER_BLOCK_SIZE: the cell over the ledge */
#define HANG_FAR_DY 208             /* BLOCK_SIZE * 3 + QUARTER_BLOCK_SIZE: the cell over that */
#define HANG_HOP_VY (-4096)         /* SUB_PIXEL_TO_VELOCITY(QUARTER_BLOCK_SIZE): A alone, a hop of 4 px a frame */
#define BAT_FLYING (*(volatile u8 *)0x03006380)   /* struct Bat +0 (below): no grab while he is the bat */

static u32 lad_mv(s32 ysub, s32 xsub)
{
    if (ysub < 0 || xsub < 0)
        return 0;
    return (u32)sa_ClipdataCheckCurrentAffectingAtPosition((u16)ysub, (u16)xsub) >> 16;
}

static void lad_let(u32 why)
{
    LAD.kind = 0;
    LAD.lets++;
    LAD.why = (u8)why;
    MV.ay = 0;
}

static void lad_start(u32 kind)
{
    LAD.kind = (u8)kind;
    LAD.t = 0;
    LAD.clock = 0;
    LAD.wait = 0;
    LAD.lastDir = 0;
    LAD.grabs++;
    S.vx = 0;
    S.vy = 0;
    S.djUsed = 0;               /* ASSUMED: holding on gives the double jump back, as the ground does */
    MV.trail = 0;
    MV.hippo = 0;
    W.t = 0;                    /* an air swing ends on the grab (nothing is drawn of it on a ladder) */
    S.attack = 0;
    sc_cancel();
}

/* The grabs, at the end of an ordinary frame in the air, Samus's rules (mf SamusCheckCollisions): a wall ladder
 * while the direction he faces is held, not rising, nothing solid half a block under his feet, Fusion's movement
 * clipdata WALL_LADDER at his hand; a ceiling ladder while UP is held, not rising, CEILING_LADDER two blocks above his
 * feet, and his feet put where Samus's are, 2 1/8 blocks under the rung row's top (34 px under its bottom). */
static void ladder_grab(s32 *px, s32 *py, u32 in)
{
    volatile struct SamusData *d = &sa_gSamusData;
    s32 x = *px >> 8, y = *py >> 8, dx;
    if (LAD.kind || S.grounded || S.vy < 0 || S.knock || S.move || S.frozen)
        return;
    dx = (d->direction & KEY_RIGHT) ? LAD_GRAB_DX : -LAD_GRAB_DX;
    if ((in & d->direction & (KEY_RIGHT | KEY_LEFT)) && !solid(y + 32, x)
        && lad_mv(y - LAD_GRAB_DY, x + dx) == MV_WALL_LADDER) {
        s32 cx = (x + dx) >> 6;
        x = dx > 0 ? (cx << 6) - HALF_W - 1 : ((cx + 1) << 6) + HALF_W;   /* his side against the ladder's wall */
        lad_start(LAD_WALL);
    } else if ((in & KEY_UP) && lad_mv(y - LAD_CEIL_GRAB_DY, x) == MV_CEIL_LADDER) {
        y = (y & ~63) + 64 + 8;
        lad_start(LAD_CEIL);
    } else {
        return;
    }
    *px = x << 8;
    *py = y << 8;
}

/* m8 52: the ledge grab, at the end of an ordinary frame in the air, after the ladders' (Samus's order). Her rule: in
 * the air, not rising, the direction she faces held, nothing solid half a block under her feet, nothing solid two
 * and a half blocks over them, the ledge's block in front of her hand (28 px over her feet) and free above it (32 px
 * over them). Her feet are then put 139 sub-pixels (34.75 px) under the ledge's top, x as it was (against the wall).
 * His body is Aria's (28 px tall), so the ledge's top is at his raised hands. */
static void ledge_grab(s32 *px, s32 *py, u32 in)
{
    volatile struct SamusData *d = &sa_gSamusData;
    s32 x = *px >> 8, y = *py >> 8, dx, y0, yy;
    if (LAD.kind || S.grounded || S.vy < 0 || S.knock || S.move || S.frozen || BAT_FLYING)
        return;
    if (!(in & d->direction & (KEY_RIGHT | KEY_LEFT)))
        return;
    dx = (d->direction & KEY_RIGHT) ? LEDGE_DX : -LEDGE_DX;
    /* Samus falls at most 4 px a frame (mf SAMUS_Y_VELOCITY_CAP, QUARTER_BLOCK_SIZE), the size of the window her test
     * looks through (LEDGE_FAR_DY - LEDGE_NEAR_DY), so no ledge she falls past goes untested. He falls up to 6 px a
     * frame (FALL_MAX), so the test is made at her steps over the stretch his feet crossed this frame, from where
     * they are back towards where they were: the same rule, the same guarantee. */
    y0 = y - (S.vy >> 8);
#ifndef SOMA_MUT_NM_GRAVITY_NONE
    if (NM_GRAVITY && !MV.hippo && S.vy > NM_VCAP)
        y0 = y - (NM_VCAP >> 8);        /* Nightmare's gravity: the stretch his feet crossed is the capped move */
#endif
    for (yy = y; ; yy -= 16) {
        if (yy <= y0 && yy != y)
            return;
        if (!solid(yy + 32, x) && !solid(yy - LEDGE_HEAD_DY, x) && solid(yy - LEDGE_NEAR_DY, x + dx)
            && !solid(yy - LEDGE_FAR_DY, x + dx))
            break;
#ifdef SOMA_MUT_LEDGE_ONE_TEST      /* the soma-ledge check's second breakage: one test a frame, as for Samus */
        return;
#endif
    }
    y = (yy & 63) < 32 ? (yy & ~63) + LEDGE_SNAP : (yy & ~63) + 64 + LEDGE_SNAP;
    lad_start(LAD_LEDGE);           /* (counted in LAD.grabs with the ladders') */
    *py = y << 8;
}

/* m8 52: the pull-up onto the ledge, on lane E's path for the ladder's top (pull_frame, m8 41): from where he hangs to
 * his feet on the ledge's top (139 + 1 sub-pixels up) and his body on it, his side 1 px past its edge. */
static void ledge_pull(s32 x, s32 y, s32 dx)
{
    s32 col = (x + dx) >> 6;
    LAD.kind = LAD_PULL;
    PL.sx = (s16)x;
    PL.sy = (s16)y;
    PL.ex = (s16)(dx > 0 ? (col << 6) + HALF_W + 4 : ((col + 1) << 6) - HALF_W - 5);
    PL.ey = (s16)(y - LEDGE_SNAP - 2 * 64 - 1);
    PL.step = 0;
    PL.n++;                         /* (counted with the ladder's pull-ups) */
}

/* m8 52: a frame hanging on a ledge, Samus's SamusHangingOnLedge: UP pulls up where the cell over the ledge and the
 * one over him are free, and the cell over that too unless he has the slide (Samus: unless she has the Morph Ball;
 * else she stays), and lets go where they are not; A with DOWN lets go; A with the other direction jumps away from
 * the wall (her wall jump; his jump, as from a wall ladder); A with his own direction pulls up where she would; A
 * otherwise is Fusion's hop (4 px a frame up, then the air); DOWN lets go. Holding on gives the double jump back
 * (lad_start). Returns 1 when he is still on the ledge or pulling up. */
static u32 ledge_frame(s32 *px, s32 *py, u32 in, u32 nw)
{
    volatile struct SamusData *d = &sa_gSamusData;
    s32 x = *px >> 8, y = *py >> 8;
    u32 face = d->direction & (KEY_RIGHT | KEY_LEFT), back = face ^ (KEY_RIGHT | KEY_LEFT);
    s32 dx = face == KEY_RIGHT ? HANG_DX : -HANG_DX;
    u32 over = solid(y - HANG_NEAR_DY, x), near = solid(y - HANG_NEAR_DY, x + dx), far = solid(y - HANG_FAR_DY, x + dx);
    u32 low = far && !(S.abil & 2);
    if (nw & KEY_UP) {
        if (!over && !near) {
            if (!low)
                ledge_pull(x, y, dx);
            return 1;
        }
        lad_let(2);
        return 0;
    }
    if (nw & KEY_A) {
        if (in & KEY_DOWN) {
            lad_let(2);
            return 0;
        }
        if (in & back) {
            d->direction = (u16)back;
            S.vy = JUMP_VY;
            lad_let(1);
            { extern void soma_snd(u32 ev); soma_snd(1); }
            return 0;
        }
        if ((in & face) && !over && !near && !low) {
            ledge_pull(x, y, dx);
            return 1;
        }
        if (!(in & face) || (!over && !near))
            S.vy = HANG_HOP_VY;
        lad_let(2);
        return 0;
    }
    if (nw & KEY_DOWN) {
        lad_let(6);
        return 0;
    }
    return 1;
}

/* A frame on a ladder, in place of his ordinary movement. Wall: UP and DOWN climb (1 px a frame, 24 frames and one
 * still); at the top, where his hand finds no rung, he is put on the ledge (crouched, so Aria's stand-up plays),
 * unless the cell is Fusion's PREVENTS_CLIMBING or he does not fit; DOWN past the ladder's foot lets go, onto the
 * floor lands; A lets go, with the other direction held he jumps away (her wall jump), with his own held nothing
 * (as hers). Ceiling: the direction moves him along it (1 px a frame, 41 and two still; turning costs 6 still
 * frames), never past its last rung; A or DOWN lets go. */
/* m8 41: one frame of the pull-up onto a wall ladder's top: Samus's path, measured on the same cells (ladder.py,
 * HERO=samus: her poses 0x19 then 0x1A from her last climbing place (263.5, 95) to (247.5, 63.75)): a still frame,
 * 8 frames up 3 px each, then 4 frames 27 px above her start moving toward the column 2 px and then 1 px a frame,
 * then on its top (her end height) 1 px a frame on to her end; 24 frames. His start and end are his own (x 262 and
 * 247.75 on her column), so the steps across stop at his end. He is drawn in his hanging frames while he rises and
 * crouched from the 10th frame (soma_gfx.c); after the last he is crouched on the top and Aria's stand-up plays. */
static void pull_frame(s32 *px, s32 *py)
{
    u32 st = ++PL.step;
    s32 x = *px, y = *py, dir = PL.ex < PL.sx ? -1 : 1;
    if (st >= 2 && st <= 9) {
        y = PL.sy - 12 * (s32)(st - 1);
        LAD.anim++;
    } else if (st >= 10 && st <= 13) {
        y = PL.sy - 27 * 4;
    } else if (st >= 14) {
        y = PL.ey;
    }
    if (st >= 10) {
        s32 dx = st == 10 ? 8 : 4;
        x += dir * dx;
        if ((dir < 0 && x < PL.ex) || (dir > 0 && x > PL.ex))
            x = PL.ex;
    }
    if (st >= PULL_STEPS) {
        x = PL.ex;
        y = PL.ey;
        S.move = 1;                     /* crouched: Aria's stand-up follows where there is room */
        S.grounded = 1;
        LAD.pulls++;
        lad_let(5);
    }
    *px = x;
    *py = y;
}

/* Round 4 (the lead, 2026-11-18: "Soma can't attack while hanging from a ladder or a ledge, he should be able to, as
 * Samus does"; 2026-11-19: "Add ladder and ledge attacking"; m8-soma-engine-r4.md 9). Samus (mf samus.c, read): on a
 * wall ladder her shot turns her away from the wall (SamusHangingOnVerticalLadder: direction to the opposite, pose
 * SHOOTING_ON_VERTICAL_LADDER) and she stays on it; on a ceiling ladder she shoots in her facing
 * (SamusHangingOnHorizontalLadder); hanging on a ledge she cannot shoot (SamusHangingOnLedge has no test). His: B (or
 * UP+B, the red soul's throw, or the swing when the throw is refused, as in the air) on a ladder or a ledge starts his
 * attack in the air's stance where he holds on: on a wall ladder and **on a ledge (a Reading: Samus has no attack
 * there)** he turns away from the wall for it and back to it after, on a ceiling ladder he keeps his facing. While the
 * attack state runs he holds still (no climb, no letting go), as her shooting poses do. Not during a pull-up.
 * LAD.lastDir (only the ceiling ladder's own use otherwise) keeps the facing to turn back to. Returns 1 while an attack
 * holds him. */
static u32 lad_attack(u32 in, u32 nw)
{
    volatile struct SamusData *d = &sa_gSamusData;
    u32 face = d->direction & (KEY_RIGHT | KEY_LEFT);
    if (LAD.kind == LAD_PULL)
        return 0;
    if (sc_busy()) {
        S.vx = 0;
        S.vy = 0;
        return 1;
    }
    if (LAD.kind != LAD_CEIL && LAD.lastDir) {
        d->direction = LAD.lastDir;             /* the attack is over: back to the wall */
        LAD.lastDir = 0;
    }
    if (!(nw & KEY_B))
        return 0;
    if (LAD.kind != LAD_CEIL) {
        LAD.lastDir = (u8)(d->direction & (KEY_RIGHT | KEY_LEFT));
        d->direction = (u16)(face ^ (KEY_RIGHT | KEY_LEFT));
    }
    if ((in & KEY_UP) && !CHG_GO) {
        if (sc_soul_throw(0) == 2) {
            FT.noRed++;
            swing_start(1);
        }
    } else {
        swing_start(1);
    }
    S.vx = 0;
    S.vy = 0;
    return 1;
}

static void ladder_frame(s32 *px, s32 *py, u32 in, u32 nw)
{
    volatile struct SamusData *d = &sa_gSamusData;
    s32 x = *px >> 8, y = *py >> 8;
    u32 face = d->direction & (KEY_RIGHT | KEY_LEFT), back = face ^ (KEY_RIGHT | KEY_LEFT);
    S.vx = 0;
    S.vy = 0;
    S.grounded = 0;
    if (LAD.t < 255)
        LAD.t++;
    if (LAD.kind == LAD_PULL) {
        pull_frame(&x, &y);
        *px = x << 8;
        *py = y << 8;
        return;
    }
    if (LAD.kind == LAD_LEDGE) {           /* m8 52 */
        ledge_frame(px, py, in, nw);
        if (LAD.kind == LAD_PULL) {
            pull_frame(&x, &y);
            *px = x << 8;
            *py = y << 8;
        }
        return;
    }
    if (LAD.kind == LAD_WALL) {
        s32 dx = face == KEY_RIGHT ? LAD_HAND_DX : -LAD_HAND_DX;
        u32 mv;
        if ((nw & KEY_A) && LAD.t >= LAD_A_MIN) {
            if (in & back) {
                d->direction = (u16)back;
                S.vy = JUMP_VY;
                lad_let(1);
                { extern void soma_snd(u32 ev); soma_snd(1); }
                return;
            }
            if (!(in & face)) {
                lad_let(2);
                return;
            }
        }
        mv = lad_mv(y - LAD_HAND_DY, x + dx);
        if (in & KEY_UP) {
            if (mv == MV_WALL_LADDER) {
                if (LAD.clock < LAD_WALL_MOVES) {
                    LAD.clock++;
                    if (!row_solid(x, y - LAD_STEP - HEIGHT)) {
                        y -= LAD_STEP;
                        LAD.moved++;
                        LAD.anim++;
                    }
                } else {
                    LAD.clock = 0;
                }
            } else if (mv != MV_NO_CLIMB) {
                /* The top: onto the ladder's column, his middle at its middle, his feet on its top (Samus ends there
                 * too, after her 23-frame pull-up: measured x 247, y 95 on a column at 240-255 whose top is 96). */
                s32 col = (x + dx) >> 6, nx = (col << 6) + 31, top = ((y - LAD_HAND_DY) >> 6) + 1, ny = (top << 6) - 1;
                if (!row_solid(nx, ny - LOW_H) && !row_solid(nx, ny - 4)) {
#ifndef SOMA_MUT_NO_PULL        /* the soma-ladder check's breakage: put on the top at once (as before m8 41) */
                    LAD.kind = LAD_PULL;    /* m8 41: her 24-frame pull-up, his body on her path */
                    PL.sx = (s16)x;
                    PL.sy = (s16)y;
                    PL.ex = (s16)nx;
                    PL.ey = (s16)ny;
                    PL.step = 0;
                    PL.n++;
                    pull_frame(&x, &y);
#else
                    x = nx;
                    y = ny;
                    S.move = 1;             /* crouched: Aria's stand-up follows where there is room */
                    S.grounded = 1;
                    LAD.pulls++;
                    lad_let(5);
#endif
                }
            }
        } else if (in & KEY_DOWN) {
            if (LAD.clock < LAD_WALL_MOVES) {
                LAD.clock++;
                y += LAD_STEP;
                LAD.moved++;
                LAD.anim++;
            } else {
                LAD.clock = 0;
            }
            if (row_solid(x, y + 1)) {
                for (; row_solid(x, y) && y > 0; y--)
                    ;
                S.grounded = 1;
                lad_let(4);
            } else if (lad_mv(y - LAD_HAND_DY, x + dx) != MV_WALL_LADDER) {
                lad_let(3);
            }
        } else {
            LAD.clock = 0;
        }
    } else {
        u32 dir = in & (KEY_RIGHT | KEY_LEFT);
        if ((nw & KEY_A) || (in & KEY_DOWN)) {
            lad_let((nw & KEY_A) ? 2 : 6);
            return;
        }
        if (dir == (KEY_RIGHT | KEY_LEFT))
            dir = 0;
        if (!dir) {
            LAD.clock = 0;
            LAD.wait = 0;
        } else {
            if (dir != LAD.lastDir) {
                LAD.clock = 0;
                LAD.wait = dir != face ? LAD_CEIL_TURN : LAD_CEIL_GAP;
                d->direction = (u16)dir;
            }
            if (LAD.wait) {
                LAD.wait--;
            } else {
                s32 sx = dir == KEY_RIGHT ? LAD_STEP : -LAD_STEP;
                s32 edge = x + sx + (sx > 0 ? HALF_W : -HALF_W);
                if (lad_mv(y - LAD_CEIL_DY, x + sx) == MV_CEIL_LADDER) {
                    if (!wall_at(edge, y, 4)) {
                        x += sx;
                        LAD.moved++;
                    }
                } else {
                    x = sx > 0 ? (x | 63) : (x & ~63);          /* as hers: to the last rung's edge, no further */
                }
                LAD.anim++;
                if (++LAD.clock >= LAD_CEIL_MOVES) {
                    LAD.clock = 0;
                    LAD.wait = LAD_CEIL_GAP;
                }
            }
        }
        LAD.lastDir = (u8)dir;
    }
    *px = x << 8;
    *py = y << 8;
}

/* ---- m8 29: the Giant Bat, his flight (docs/design/m8-soma-mode.md 29) ----
 * Measured in Aria with the soul equipped (tools/spikes/soma-mode/bat.py, the castle room of arrival 0x8001, its
 * collision read from Aria's own 8 x 8 cells): R (combat.c guard_step) changes him into the bat, which hovers where he
 * was, no gravity; UP or DOWN held flies 2 px a frame up or down, LEFT or RIGHT 2 px a frame across, each axis on its own
 * (a diagonal is 2 and 2 a frame, not shortened); an axis no longer driven slows by 0.25 px a frame to rest; each
 * frame moves by the velocity of the frame before (Aria's order, as the walk). A does nothing; B does nothing but with
 * Aria's easter-egg sets (the final playtest notes, combat.c sc_bat_throw). Its body is 13 px wide and 16 high: a wall stopped it with its middle 6 px from the
 * wall's face on both sides, a ceiling with its top 15 px above its feet row (two runs: 55 and 55.65 under a ceiling
 * at 40 on screen), the floor at the feet row, as his: so it passes a gap one block high, exactly. While a wall
 * stops it the velocity reads 0 and 2 by turns. 1 MP every 2 frames (combat.c). R again or 0 MP: the frame of the
 * press flies on, the next moves once more by the velocity stored and puts his own body where it fits (under a
 * ceiling Aria put him lower, his top at the ceiling: 16 and 6.25 px in two runs), then 5 frames of Aria's 30 (still,
 * or on across at 2 px a frame with LEFT or RIGHT held: m8-soma-mode.md 57), then he is himself and falls. State at IWRAM 0x03006380-0x03006389 (lane E's reserve, m8-orchestration.md 3). */
struct Bat {                /* at 0x03006380 */
    u8 phase;               /* +0 for the drawing: 0 not a bat, 1 changing (Aria's 29), 2 flying, 3 changing back (30) */
    u8 t;                   /* +1 frames in the phase */
    u8 held;                /* +2 a direction drives the flight this frame (Aria shows 28 then, else 27) */
    u8 starts;              /* +3 flights begun (diagnostic) */
    u8 ends;                /* +4 flights ended */
    u8 fit;                 /* +5 how the last end put him: 0 standing where he was, 1 put lower, 2 crouched */
    u16 frames;             /* +6 frames flown */
    u16 blocked;            /* +8 frames a wall, the floor or a ceiling stopped it */
};
#define BAT (*(volatile struct Bat *)0x03006380)

/* ---- m9 Zazabi's grab (the lead, 2026-11-19: "Only Buer should free him", "He dies without Buer if he gets eaten",
 * "Drawn inside the mouth"; docs/design/m8-soma-mode.md 57.1 and 59) ----
 * Fusion (mf zazabi.c, sprite_util.c, projectile.c, samus.c, read): the falling Zazabi's open mouth asks
 * SPOSE_GRABBED_BY_ZAZABI of the body and holds it in the mouth (it writes Samus's place); landed with her held it eats
 * her, 1 energy every 8 frames (SpriteUtilTakeConstantDamageFromZazabi); a bomb's blast on her while held sets
 * gBossWork0 and it spits her out (SamusBombBounce: forcedMovement 10 right or 12 left, then a mid-air request; 20
 * frames of invincibility). Here the request is honoured: he is held where Fusion puts him, crouched (drawn where the
 * mouth is), Fusion's pose GRABBED kept so Zazabi goes on as with Samus; the energy it takes from her is charged to
 * his HP by life.c's drain rule (m8-soma-mode.md 58) and put back, his death when it runs out; Buer's wheels coming out
 * (R, combat.c guard_step: MP permitting) are the bomb's blast; the spit throws him by Aria's air knockback the way
 * Fusion throws her. Nothing else frees him. State at 0x03006790-0x03006797 (lane W's round-3 reserve, m3-heroes.md 6). */
struct Zaz {                /* at 0x03006790 */
    u8 on;                  /* +0 held */
    u8 grabs;               /* +1 grabs (diagnostic) */
    u8 spits;               /* +2 times spat out */
    u8 drains;              /* +3 unused since the merge with 58 (life.c's drain rule charges the eating) */
    u16 energy;             /* +4 Samus's energy as it was when he was grabbed (diagnostic) */
    u16 frames;             /* +6 frames held */
};
#define ZG (*(volatile struct Zaz *)0x03006790)
#define BOSS_WORK0 (*(volatile u8 *)0x030007F1)     /* mf gBossWork0: Zazabi spits when set */
#define GUARD_ON (*(volatile u8 *)0x030061C4)       /* combat.c struct Guard +0: Buer's wheels out (1) */
#define GUARD_BLUE (*(volatile u8 *)0x030061C5)     /* +1 the blue soul equipped */
#define BLUE_BUER 4
#define SPOSE_GRABBED_BY_ZAZABI 0x3C

/* ---- Round 4: Yakuza's grab (the lead, 2026-11-19: "Hold, wiggle free"; 00-lead-directives.md "round 4's lane
 * questions"; m8-soma-bosses.md 9.10) ----
 * Fusion (mf sprite_util.c SSC_YAKUZA_CAN_GRAB, yakuza.c, samus.c SamusGrabbedByYakuza, read; measured with Samus,
 * m8-soma-bosses.md 9.10): Yakuza's legs meeting the body from below ask SPOSE_GRABBED_BY_YAKUZA; Yakuza then writes
 * her place every frame (its x, 3 blocks under it), lifts her for 200 frames, holds her high for 60, slams her down (150
 * energy and a hurt request when the floor meets her) and lets go; 3 energy every 16 frames all the while. Her way out:
 * each newly pressed LEFT or RIGHT adds 11 to a counter (and turns her that way), each other frame takes 1 off; once
 * it is over 128 she is let go in mid-air with 48 frames of invincibility, and Yakuza, seeing her pose change, lets go.
 * Here the request is honoured and the same rule frees him: held where Yakuza puts him, Fusion's pose kept so Yakuza
 * goes on as with Samus; its drain is charged to his HP by life.c's rule (m8-soma-mode.md 58) and the slam's hurt by
 * his ordinary hurt, which also ends the hold. Before round 4's answer the request was dropped, and Yakuza grabbed and
 * let go every 50 frames or so while he stood under it. State at 0x030066E8-0x030066EF (lane B's reserve;
 * 0x030066C8 on lane B's branch, which elemfx.c's struct Efx takes: moved by round 4's integration, m8-soma-mode.md 65.12;
 * m3-heroes.md 6). */
struct Yg {                 /* at 0x030066E8 */
    u8 on;                  /* +0 held */
    u8 grabs;               /* +1 grabs */
    u8 frees;               /* +2 wiggled free */
    u8 slams;               /* +3 let go by the slam's hurt (or his death) */
    u8 count;               /* +4 Fusion's wiggle counter (gSamusData.counter in SamusGrabbedByYakuza) */
    u8 presses;             /* +5 LEFT or RIGHT presses counted this hold */
    u16 frames;             /* +6 frames held this hold */
};
#define YG (*(volatile struct Yg *)0x030066E8)
#define SPOSE_GRABBED_BY_YAKUZA 0x40
#define PSPRITE_YAKUZA 0x51
#define YAK_FREE 128                /* mf SamusGrabbedByYakuza: CONVERT_SECONDS(2.f + 2.f / 15) */
#define YAK_PRESS 11                /* CONVERT_SECONDS(1.f / 6 + 1.f / 60) a press */
#define YAK_IFRAMES 48              /* TWO_THIRD_SECOND + CONVERT_SECONDS(2.f / 15) */
#define FORCED_BOMB_RIGHT 10
#define FORCED_BOMB_LEFT 12
#define BAT_V 2048                  /* 2 px a frame */
#define BAT_HW (6 * 4)              /* its middle to its side */
#define BAT_TOP (15 * 4)            /* its feet row to its top row: 16 px high */
#define BAT_CHANGE 10               /* Aria's 29 plays 10 frames before 27 or 28 */
#define BAT_BACK 5                  /* frames of the change back (still unless LEFT or RIGHT is held) */
extern u32 sc_bat(void);
extern void sc_bat_end(void);

static int bat_side(s32 xs, s32 yfeet)
{
    return solid(yfeet, xs) || solid(yfeet - BAT_TOP / 2, xs) || solid(yfeet - BAT_TOP, xs);
}

static int bat_row(s32 xc, s32 ys)
{
    return solid(ys, xc - BAT_HW) || solid(ys, xc) || solid(ys, xc + BAT_HW);
}

/* Lane PB, batch 14 (m15-playtest-station.md 10.4; the lead, 2026-11-26: "I had a lot of trouble flying Soma as bat
 * through 1-tile gaps in the Station and would waste lots of MP"). The bat's body is 16 px high (BAT_TOP + 1 rows) and
 * a station gap one block high is 16 px: it passes only with its feet on the gap's lowest pixel row, a window of one
 * pixel, and its flight (2 px a frame, slowing by a quarter pixel a frame when let go) cannot be put there by hand
 * unless a floor or a ceiling outside lines up with the gap's; meanwhile its upkeep runs (combat.c, 1 MP every
 * BAT_DRAIN frames). The corner's help: when the move across meets a wall but the same move up to BAT_NUDGE higher or
 * lower would go on, with neither UP nor DOWN held, the bat is moved that way, BAT_NUDGE_V a frame (its own speed), and
 * goes on across once it lines up; likewise across, with neither LEFT nor RIGHT held, for a move up or down into a
 * shaft. Returns the shift (sub-pixels, signed, the nearest first) that frees it, or 0. across: the move across (xs the
 * probe column past its edge); else the move up or down (ys the row it moves into). xc, yf: its middle and feet. */
#define BAT_NUDGE (8 * 4)
#define BAT_NUDGE_V (2 * 4)
static s32 bat_nudge(u32 across, s32 xc, s32 yf, s32 xs, s32 ys)
{
    s32 k, s;
    for (k = 4; k <= BAT_NUDGE; k += 4)
        for (s = -k; s <= k; s += 2 * k) {
            if (across) {
                if (!bat_side(xs, yf + s) && !bat_row(xc, yf + s) && !bat_row(xc, yf + s - BAT_TOP))
                    return s;
            } else if (!bat_row(xc + s, ys) && !bat_side(xc + s + BAT_HW, yf) && !bat_side(xc + s - BAT_HW, yf)) {
                return s;
            }
        }
    return 0;
}

static s32 bat_step(s32 s)
{
    return s > BAT_NUDGE_V ? BAT_NUDGE_V : s < -BAT_NUDGE_V ? -BAT_NUDGE_V : s;
}

/* Lane PB, batch 15 (m15-playtest-station.md 12; the lead, 2026-11-26: "Logic should count bat, but enlarging the
 * passages or shrinking the bat in those cases would help"; **Reading** (the coordinating session): shrink the bat in
 * one-block passages, no room edit). A move the bat's own body (16 x 12 px) cannot make goes on with a small body,
 * 10 x 10 px about the same middle (BAT_MID over its feet), when the block its leading side moves into is a one-block
 * passage: open, with solid blocks above and below it (a passage across) or left and right of it (a shaft); the bat is
 * then drawn toward the passage's own line (its feet on the passage's lowest row, or its middle on the shaft's), at
 * most BAT_NUDGE_V a frame, so that its own body fits again within a few frames. So it enters a passage with its
 * middle anywhere within 3 px of the passage's while UP or DOWN is held too (the corner's help, bat_nudge, takes 8 px
 * with no such key). Elsewhere its body is Aria's. */
#define BAT_MID (BAT_TOP / 2)
#define BAT_SMALL_HH (5 * 4)
#define BAT_SMALL_HW (5 * 4)
static int bat_passage(s32 xs, s32 ys)
{
    s32 cx = ((xs >> 6) << 6) + 32, cy = ((ys >> 6) << 6) + 32;
    if (solid(cy, cx))
        return 0;
    return (solid(cy - 64, cx) && solid(cy + 64, cx)) || (solid(cy, cx - 64) && solid(cy, cx + 64));
}

static int bat_small_hits(s32 xc, s32 yf)
{
    s32 ym = yf - BAT_MID, t = ym - BAT_SMALL_HH, b = ym + BAT_SMALL_HH, l = xc - BAT_SMALL_HW, r = xc + BAT_SMALL_HW;
    return solid(t, l) || solid(t, xc) || solid(t, r) || solid(ym, l) || solid(ym, r) || solid(b, l) || solid(b, xc)
        || solid(b, r);
}

/* The flight ends: he is himself where the bat was. If his standing body does not fit, as under a ceiling, he is
 * put lower until it does, up to 16 px (Aria's measured moves, 16 and 6.25 px); where nothing lower fits either (a gap one block high) he is
 * crouched, which fits (ASSUMED: Aria's rule in such a gap was not measured; the castle has no such gap seen). */
static void bat_fit(s32 *py, s32 xc)
{
    s32 y = *py >> 8, k;
    BAT.fit = 0;
    S.vx = 0;
    S.vy = 0;
    if (!row_solid(xc, y - HEIGHT))
        return;
    for (k = 4; k <= 16 * 4; k += 4)
        if (!row_solid(xc, y + k) && !row_solid(xc, y + k - HEIGHT) && !row_solid(xc, y + k - HEIGHT / 2)) {
            *py += k << 8;
            BAT.fit = 1;
            return;
        }
    S.move = 1;
    BAT.fit = 2;
}

static void bat_frame(s32 *px, s32 *py, u32 in, u32 on)
{
    volatile struct SamusData *d = &sa_gSamusData;
    s32 x = *px, y = *py, pvx, pvy, nx, ny, e, k;
    u32 v = in & (KEY_UP | KEY_DOWN), h = in & (KEY_LEFT | KEY_RIGHT);
    if (!BAT.phase) {               /* the first frame: whatever he was doing ends; the bat hovers where he was */
        { extern void soma_snd(u32 ev); soma_snd(7); }   /* m8 38: Aria's 0x8F as he changes */
        BAT.phase = 1;
        BAT.t = 0;
        BAT.starts++;
#ifdef SOMA_MUT_BAT_STILL_CHANGE    /* the soma-fixes-1120 check's breakage: the changes hold him still, as before */
        S.vx = 0;
        S.vy = 0;
#endif
        S.move = 0;
        S.moveT = 0;
        AIR_SLIDE = 0;
        LAD.kind = 0;
        MV.hippo = 0;
        MV.trail = 0;
        W.t = 0;
        sc_cancel();
    }
    if (BAT.t < 255)
        BAT.t++;
    if (BAT.phase == 1 && BAT.t >= BAT_CHANGE && on == 1)
        BAT.phase = 2;
    pvx = S.vx;
    pvy = S.vy;
    S.grounded = 0;
    BAT.frames++;
    if (on == 2 && BAT.phase == 3) {    /* changing back: still, then himself */
        S.vx = 0;
        S.vy = 0;
#ifndef SOMA_MUT_BAT_STILL_CHANGE
        /* The lead's fourth notes (2026-11-19): the change back "feels less smooth than the Aria movement". Aria,
         * measured again (tools/spikes/soma-mode/bat.py, room of arrival 0x8001): with LEFT or RIGHT held he goes on
         * across at 2 px a frame through the whole change back (animation 30) and then walks on at 1.5; only with no
         * direction held (or UP or DOWN) is he still. Up and down stop either way. His own body meets the walls. */
        if (h == KEY_RIGHT || h == KEY_LEFT) {
            S.vx = h == KEY_RIGHT ? BAT_V : -BAT_V;
            d->direction = h;
        }
        if (pvx) {
            nx = x + pvx;
            e = (nx >> 8) + (pvx > 0 ? HALF_W : -HALF_W);
            if (wall_at(e, y >> 8, 4)) {
                nx = pvx > 0 ? ((((e >> 6) << 6) - HALF_W - 1) << 8) : (((((e >> 6) + 1) << 6) + HALF_W) << 8);
                S.vx = 0;
            }
            *px = nx;
        }
#endif
        if (BAT.t >= BAT_BACK) {
            sc_bat_end();
            BAT.phase = 0;
            BAT.ends++;
        }
        return;
    }
    /* Each axis on its own: driven at 2 px a frame, or slowing to rest (a diagonal is 2 and 2, measured). */
    if (h == KEY_RIGHT) {
        S.vx = BAT_V;
        d->direction = KEY_RIGHT;
    } else if (h == KEY_LEFT) {
        S.vx = -BAT_V;
        d->direction = KEY_LEFT;
    } else {
        S.vx = sc_slow(S.vx);
    }
    S.vy = v == KEY_UP ? -BAT_V : v == KEY_DOWN ? BAT_V : sc_slow(S.vy);
#ifdef SOMA_MUT_BAT_STOP            /* the soma-bat check's breakage: letting go stops at once (not Aria's slowing) */
    if (!h || h == (KEY_LEFT | KEY_RIGHT))
        S.vx = 0;
    if (!v || v == (KEY_UP | KEY_DOWN))
        S.vy = 0;
#endif
    if (on == 2) {                  /* the first frame of the change back: it moves by the velocity stored, then
                                     * stands still, his own body put where it fits (measured: Aria's 30 from here) */
#ifdef SOMA_MUT_BAT_STILL_CHANGE
        S.vx = 0;
#else
        if (h != KEY_RIGHT && h != KEY_LEFT)
            S.vx = 0;               /* LEFT or RIGHT held: on across at 2 px a frame (above) */
#endif
        S.vy = 0;
    }
#ifndef SOMA_MUT_BAT_STILL_CHANGE
    if (BAT.phase == 1 && BAT.t == 1) {
        /* The first frame (the lead's notes of 2026-11-19, measured as above): it moves by the velocity he had (a
         * walk's 1.5, a jump's rise), then the bat's own: 2 px a frame on an axis held, else 0 (a jump's rise ends
         * there; the bat hovers). With a direction held it flies on through the change (animation 29), as here. */
        if (h != KEY_RIGHT && h != KEY_LEFT)
            S.vx = 0;
        if (v != KEY_UP && v != KEY_DOWN)
            S.vy = 0;
    }
#endif
    BAT.held = on == 1 && (v == KEY_UP || v == KEY_DOWN || h == KEY_LEFT || h == KEY_RIGHT);
    /* Across, then up or down, each stopped at the face it meets. */
    nx = x + pvx;
    if (pvx) {
#ifdef SOMA_MUT_BAT_TALL            /* the soma-bat check's breakage: the bat's body as tall as his standing one */
        e = (nx >> 8) + (pvx > 0 ? BAT_HW : -BAT_HW);
        if (bat_side(e, y >> 8) || solid((y >> 8) - HEIGHT, e)) {
#else
        e = (nx >> 8) + (pvx > 0 ? BAT_HW : -BAT_HW);
        if (bat_side(e, y >> 8)) {
#endif
#ifndef SOMA_MUT_BAT_NO_SHRINK      /* the soma-bat-passage check's breakage: the bat's own body in passages too */
            if (bat_passage(e, (y >> 8) - BAT_MID) && !bat_small_hits(nx >> 8, y >> 8)) {
                s32 line = (((((y >> 8) - BAT_MID) >> 6) << 6) + 63) - (y >> 8);
                y += bat_step(line) << 8;   /* toward the passage's line, its feet on its lowest row */
                pvy = 0;
                S.vy = 0;
                goto across;        /* into or along a one-block passage: the small body goes on */
            }
#endif
#ifndef SOMA_MUT_BAT_NO_NUDGE       /* the soma-bat-gap check's breakage: no corner's help, as before */
            s32 s = (v == KEY_UP || v == KEY_DOWN) ? 0 : bat_nudge(1, x >> 8, y >> 8, e, 0);
            if (s) {
                y += bat_step(s) << 8;
                pvy = 0;
                S.vy = 0;
                if (bat_side(e, y >> 8))    /* not lined up yet: it stays at the wall, its speed kept */
                    nx = pvx > 0 ? ((((e >> 6) << 6) - BAT_HW - 1) << 8) : (((((e >> 6) + 1) << 6) + BAT_HW) << 8);
                goto across;
            }
#endif
            nx = pvx > 0 ? ((((e >> 6) << 6) - BAT_HW - 1) << 8) : (((((e >> 6) + 1) << 6) + BAT_HW) << 8);
            S.vx = 0;
            BAT.blocked++;
        }
    }
#if !defined(SOMA_MUT_BAT_NO_NUDGE) || !defined(SOMA_MUT_BAT_NO_SHRINK)
across:
#endif
    x = nx;
    ny = y + pvy;
    if (pvy < 0) {
        e = (ny >> 8) - BAT_TOP;
        if (bat_row(x >> 8, e)) {
#ifndef SOMA_MUT_BAT_NO_SHRINK
            if (bat_passage(x >> 8, e) && !bat_small_hits(x >> 8, ny >> 8)) {
                x += bat_step((((x >> 8) >> 6) << 6) + 32 - (x >> 8)) << 8;    /* toward the shaft's middle */
                S.vx = 0;
                goto placed;
            }
#endif
#ifndef SOMA_MUT_BAT_NO_NUDGE
            s32 s = (h == KEY_LEFT || h == KEY_RIGHT) ? 0 : bat_nudge(0, x >> 8, y >> 8, 0, e);
            if (s) {
                x += bat_step(s) << 8;
                S.vx = 0;
                if (bat_row(x >> 8, e))     /* not lined up yet: it waits under the mouth, its speed kept */
                    ny = y;
                goto placed;
            }
#endif
            ny = (((e >> 6) + 1) << 6) + BAT_TOP;
            ny <<= 8;
            S.vy = 0;
            BAT.blocked++;
        }
    } else if (pvy > 0) {
        e = ny >> 8;
        if (bat_row(x >> 8, e + 1)) {
#ifndef SOMA_MUT_BAT_NO_SHRINK
            if (bat_passage(x >> 8, e + 1) && !bat_small_hits(x >> 8, ny >> 8)) {
                x += bat_step((((x >> 8) >> 6) << 6) + 32 - (x >> 8)) << 8;
                S.vx = 0;
                goto placed;
            }
#endif
#ifndef SOMA_MUT_BAT_NO_NUDGE
            s32 s = (h == KEY_LEFT || h == KEY_RIGHT) ? 0 : bat_nudge(0, x >> 8, y >> 8, 0, e + 1);
            if (s) {
                x += bat_step(s) << 8;
                S.vx = 0;
                if (bat_row(x >> 8, e + 1)) /* not lined up yet: it waits over the mouth, its speed kept */
                    ny = y;
                goto placed;
            }
#endif
            for (k = 0; k < 64; k++)    /* onto the floor's surface (slopes give any row) */
                if (!bat_row(x >> 8, e - k))
                    break;
            ny = (e - k) << 8;
            S.vy = 0;
            BAT.blocked++;
        }
    }
#if !defined(SOMA_MUT_BAT_NO_NUDGE) || !defined(SOMA_MUT_BAT_NO_SHRINK)
placed:
#endif
    *px = x;
    *py = ny;
    if (on == 2) {
        s32 across = S.vx;
        bat_fit(py, x >> 8);
#ifndef SOMA_MUT_BAT_STILL_CHANGE
        S.vx = across;              /* bat_fit stops him; a direction held goes on across (above) */
#else
        (void)across;
#endif
        BAT.phase = 3;
        BAT.t = 0;
    }
}

/* m8 30: Black Panther, his dash (the lead: "Speed Booster blocks: Black Panther Soul"). Aria, measured
 * (tools/spikes/soma-mode/hold_soul.py, castle room of arrival 0x8001): while the soul is on (R held, combat.c) a
 * direction held sets his speed to 4 px a frame in place of the walk's 1.5, on the ground and in the air alike (a
 * jump keeps it), from the frame after the press, as the walk's; let go of R with the direction held and the next
 * frame walks at 1.5; let go of the direction and the ordinary slide to rest runs (0.25 px a frame less), shown in
 * the walk's stop (25). Aria plays 3 while he dashes, the turn (24) when he turns. While he dashes his body breaks
 * Speed Booster blocks (combat.c sc_panther_blocks), as hers do while she boosts. State at IWRAM 0x0300638C. */
struct Panther {            /* at 0x0300638C */
    u8 dash;                /* +0 the dash's speed was set this frame (the drawing shows Aria's 3) */
    u8 fast;                /* +1 faster than the walk since a dash (the drawing shows the stop, 25, on the ground) */
    u16 frames;             /* +2 frames dashed (diagnostic) */
};
#define PAN (*(volatile struct Panther *)0x0300638C)
#ifdef SOMA_MUT_PANTHER_SLOW        /* the soma-panther check's breakage: the dash at the walk's speed */
#define DASH WALK
#else
#define DASH (16 << 8)              /* 4 px a frame */
#endif

/* Lane O5, round 5 (m8-soma-souls.md 40.29-40.31): the red souls that move HIM: Weretiger (use type 1), Werejaguar
 * (2), Balore (3), Aria's record +4. Aria (cvaos UseSoul sub_08019478 and the player's state 2 at 0x0801C6D8, read;
 * measured, tools/spikes/soma-souls/body_soul.py, castle room of arrival 0x8001): the throw on the ground sets, by the
 * type, his speed (Weretiger -3.5 px a frame up with his fall's second acceleration at -1/16; Werejaguar 3 px a frame
 * forward; Balore a lunge of 4 px a frame forward once his pose reaches its entry 3, with song 0xEB) and a count of
 * frames with no damage (16, 16, 50; Balore 20 in the air, the others none there: Aria's player +0x1E, which its hit
 * routine sub_08021654 tests first: no damage, no hurt, and no blink, measured). In his pose (Aria's state 2) the
 * ground slides his speed to rest at 0.25 px a frame (combat.c sc_slow); in the air a direction held sets the walk's
 * speed (his facing kept); the A cut and float do not touch the pounce (measured with A held); a landing ends the
 * state (measured: Balore thrown in the air). Each frame moves by the speed of the frame before (Aria's order), so the
 * dash's first 3 px and the pounce's first rise are the frame after the press (the pounce is started one frame later
 * here for that: the station's fall moves by the frame's own speed). On the station the no-damage count holds
 * Fusion's invincibility timer at 9 (every sprite's touch skips him while it is not 0, mf sprite_util.c), with his
 * flash not shown while it is the count's, and puts it back to 0 when the count ends. The soul's own picture and box
 * are reds.c's (K_WERE, K_BALORE), placed on him after his move (reds_body_late). struct Body at IWRAM 0x03006DD4
 * (lane O's round-5 range, m3-heroes.md 6). */
struct Body {               /* at 0x03006DD4 */
    u8 kind;                /* +0 the use type while its pose and the frame after run (1 Weretiger, 2 Werejaguar, 3
                             * Balore; Aria's state 0 on that frame: a direction held moves him in the air), 0 none */
    u8 pend;                /* +1 frames to the pounce's start (2 on the throw's frame) */
    u8 lunge;               /* +2 combat.c's attack clock (Cmb +4) on which Balore's lunge comes, 0 none */
    u8 nodmg;               /* +3 frames with no damage left (Aria's player +0x1E) */
    u8 held;                /* +4 Fusion's invincibility timer is the count's (his flash not shown) */
    u8 thrown;              /* +5 body souls thrown (diagnostic) */
    u8 lunges;              /* +6 lunges made (diagnostic) */
    u8 landed;              /* +7 poses a landing ended (diagnostic) */
};
#define BODY (*(volatile struct Body *)0x03006DD4)
#define BODY_POUNCE_VY (-3584)      /* -3.5 px a frame (Aria's 0xFFFC8000) */
#define BODY_DASH_V 3072            /* 3 px a frame (0x30000) */
#define BODY_LUNGE_V 4096           /* 4 px a frame (0x40000) */
#define BODY_LUNGE_ENTRY 3          /* the pose's entry the lunge waits for (Aria's +0x6E == 3) */
#define BODY_HOLD 9                 /* the timer held: 9, so that it is 8 or more after Fusion's count down (SamusUpdateGraphics) */
#define SND_BODY_LUNGE 0xEB
extern const u32 sa_aria_anim_list[];
extern u32 sc_attacking(void);
extern void soma_snd_soul(u32 id, u32 later);

/* combat.c sc_soul_throw: a body soul was thrown on this frame (his pose `anim` set). */
void soma_body_begin(u32 use, u32 grounded, u32 anim)
{
    volatile struct SamusData *d = &sa_gSamusData;
    u32 right = (d->direction & KEY_RIGHT) != 0;
    BODY.kind = (u8)use;
    BODY.pend = 0;
    BODY.lunge = 0;
    BODY.thrown++;
    BODY.nodmg = (u8)(grounded ? (use == 3 ? 50 : 16) : (use == 3 ? 20 : 0));
#ifndef REDS_MUT_BODY_STILL         /* the soma-reds5f check's breakage: his speed is not changed */
    if (!grounded)
        return;
    if (use == 2)
        S.vx = right ? BODY_DASH_V : -BODY_DASH_V;
    else if (use == 1)
        BODY.pend = 2;
    else if (use == 3) {
        const u8 *p = (const u8 *)sa_aria_anim_list[anim];
        u32 n = p[0] | p[1] << 8, i, at = 1;
        for (i = 0; i < BODY_LUNGE_ENTRY && i < n; i++)
            at += p[4 + 4 * i + 1];
        BODY.lunge = (u8)at;
    }
#else
    (void)right;
    (void)anim;
#endif
}

/* The end of his frame (after his place is set): the no-damage count, and the soul's picture and box on him. */
static void body_late(volatile struct SamusData *d)
{
    if (BODY.nodmg) {
#ifndef REDS_MUT_BODY_HURT          /* the soma-reds5f check's breakage: no frames with no damage */
        if (--BODY.nodmg) {
            if (d->invincibilityTimer < BODY_HOLD) {
                d->invincibilityTimer = BODY_HOLD;
                BODY.held = 1;
            }
        } else if (BODY.held) {
            if (d->invincibilityTimer <= BODY_HOLD)
                d->invincibilityTimer = 0;
            BODY.held = 0;
        }
#else
        BODY.nodmg = 0;
#endif
    }
    if (BODY.kind) {
        extern void reds_body_late(void);
        reds_body_late();
    }
}
/* m8 31: Flying Armor, his float (section 3.1: for the gaps). Aria, read (cvaos sub_0801938C, his fall's frame: while
 * the flag the soul's entity sets each frame, 0x13260 bit 8, is up and he falls faster than 0.15625 px a frame, that
 * much is taken off his speed before the frame's gravity, sub_08018020) and measured (tools/spikes/soma-mode/
 * hold_soul.py, castle room of arrival 0x8001, three runs: from a fall 0.656, then 0.633, 0.625, 0.633 and 1/128 px
 * a frame more each frame: 0.15625 off, then the fall's 0.1016 and its second acceleration; the rise of a jump is
 * untouched). It acts from the frame after the soul came on (the entity sets the flag after his physics). Walking in
 * the air is the walk's 1.5. */
#ifdef SOMA_MUT_FLOAT_NONE          /* the soma-float check's breakage: no float */
#define FLOAT_LIFT 0
#else
#define FLOAT_LIFT (0x2800 >> 6)    /* 0.15625 px/f */
#endif
extern u32 sc_float(void);
extern u32 sc_panther(void);
/* m8 32: water (the lead, 2026-11-17: "Let's have Soma sink and move slowly by default (match Aria skula movement),
 * and then after he equips skula on the castle, then he can move in the water unaffected like gravity suit";
 * "Water: Skula and Undine"). Aria with Skula equipped, measured (tools/spikes/soma-mode/water.py, the Underground
 * Reservoir's room 07-04 entered from the transition room 07-38, the room's fish moved away; VERIFIED, m8-soma-mode.md
 * 32): the walk (1.5 px a frame), the jump and its rise are as on land; the frame his body is first in water (Aria's
 * probe 8 px above his feet, 5 px to either side) a fall's speed is quartered and his fall's second acceleration
 * starts again from 0; once his head is under (26 px above his feet) a fall faster than 0.15625 px a frame loses that
 * much before the frame's gravity, as the Flying Armor's float (so it grows by 1/128 px a frame). On the station that
 * is his movement in water, lava and acid (Fusion's own liquids, the ones that slow Samus without the Gravity Suit:
 * mf SamusUpdatePhysics) unless Skula is equipped, which frees him as the Gravity Suit frees her. With Undine he
 * stands and walks on water's surface as in Aria (measured: he lands on it from a fall, walks at 1.5, DOWN crouches
 * and does not sink). Fusion marks its liquids itself (mf ClipdataCheckCurrentAffectingAtPosition: a water block's
 * behaviour, or below the room's effect line); his probes ask it. State at IWRAM 0x03006390 (lane E's reserve). */
struct Water {              /* at 0x03006390 */
    u8 yellow;              /* +0 the yellow soul equipped in his record (combat.c sc_resolve): 1 Undine, 2 Skula */
    u8 galamoth;            /* +1 Galamoth (ability soul 5) owned and switched on in his record (sc_resolve; life.c) */
    u8 wet;                 /* +2 his lower probe was in a liquid at the last ordinary frame */
    u8 sub;                 /* +3 his head probe likewise */
    u8 surf;                /* +4 standing on water's surface this frame (Undine) */
    u8 entries;             /* +5 falls quartered on entering (diagnostic) */
    u16 sinks;              /* +6 frames the water took 0.15625 off his fall (diagnostic) */
};
#define WT (*(volatile struct Water *)0x03006390)
#define YELLOW_UNDINE 1
#define YELLOW_SKULA 2

/* The Buer hop (above, at HOP_ON): R pressed, on the ground, Buer equipped with MP, not in water without Skula.
 * crouched: from a crouch R hops only while the wheels are off; with them on it puts them away (the lead,
 * 2026-11-19: "Hitting R again while crouched with Buer on should turn it off"; combat.c guard_step). */
static u32 hop_wanted(u32 nw, u32 crouched)
{
#if SOMA_OWN_MOVES && !defined(SOMA_MUT_NO_HOP)     /* the soma-buer-hop check's breakage: no hop */
    extern u32 sc_buer_hop(u32 crouched);
    return (nw & KEY_R) && S.grounded && sc_buer_hop(crouched) && !(WT.wet && WT.yellow != YELLOW_SKULA);
#else
    (void)nw;
    (void)crouched;
    return 0;
#endif
}

/* Round 6's playtest batch (lane E, m8-soma-engine-r6.md 10; the lead, 2026-11-21, "Context slide": "DOWN+A in mid-air
 * slides only when an opening one tile tall is right ahead at his height"). **Reading:** "right ahead" is the slide's
 * own reach from his front edge: its travel, 53.6 px (Aria's slide, m5, measured: 3.125 px on the press frame, 0.09375
 * less a frame, 33 frames; the station's SLIDE_V, SLIDE_DEC and SLIDE_T give the same sum). "At his height": the cell
 * row his feet are in. Each block column ahead in his facing, from the one his front edge is in to the one the reach
 * ends in: a solid cell in that row first is a wall with no opening at his height (0); a column whose cell in that row is
 * air with solid cells above and below it is a one-tile opening (1). */
#define SLIDE_REACH (54 * 4)        /* 53.6 px, in Fusion sub-pixels (1/4 px) */
static u32 air_opening(s32 x, s32 y, u32 right)
{
    s32 xs = x >> 8, r = ((y >> 8) - 1) >> 6, front = right ? xs + HALF_W : xs - HALF_W, c, c1;
#ifdef SOMA_MUT_AIR_SLIDE_ANY       /* the soma-souls-dk check's breakage: DOWN+A in mid-air slides anywhere, as before */
    return 1;
#endif
    if (r < 1 || front < 0)
        return 0;
    c1 = (right ? front + SLIDE_REACH : front - SLIDE_REACH) >> 6;
    for (c = front >> 6; c >= 0; c += right ? 1 : -1) {
        s32 cx = c * 64 + 32;
        if (solid(r * 64 + 32, cx))
            break;                                  /* a wall at his height, before any opening */
        if (solid((r - 1) * 64 + 32, cx) && solid((r + 1) * 64 + 32, cx))
            return 1;                               /* a lid and a floor: an opening one tile tall */
        if (c == c1)
            break;
    }
    E6.ctxNone++;
    return 0;
}

/* Round R2, lane X2 (m14-crossings.md 8.8; the lead, 2026-11-22: "allow him to slide out if he gets stuck like that,
 * but not otherwise"). Stuck: crouched under a ceiling he cannot stand up into (the stand-up test's own cell row, as in
 * a one-block passage where a crossing put him), with no slide (his abilities, +0x22 bit 1) and neither Skeleton Blaze
 * nor the Giant Bat in his record (hero.c). Then DOWN+A slides as the soul's slide does; a slide that ends still under
 * the ceiling leaves him crouched and stuck again, so he slides on until he is out and stands. Nothing is kept: from
 * outside a passage he cannot get under its ceiling crouched (crouched he does not walk, and a standing body stops at
 * the wall over the mouth, and the test's three probe columns lie 1 px inside his 12 px width), so this never takes
 * him in.
 * **Reading:** a vanilla door that loads him inside a passage (its other room's half) counts as stuck too. */
static u32 passage_stuck(s32 x, s32 y)
{
    extern u32 soma_hero_passage_soul(void);
#if defined(SOMA_MUT_PASSAGE_STUCK)         /* x-passage-stuck's breakage: no slide out, as before */
    (void)x; (void)y;
    return 0;
#elif defined(SOMA_MUT_PASSAGE_SLIDE_ANY)   /* x-passage-stuck's breakage: the free slide wherever he crouches */
    (void)x; (void)y;
    return !soma_hero_passage_soul();
#else
    return row_solid(x >> 8, (y >> 8) - HEIGHT) && !soma_hero_passage_soul();
#endif
}

static void hop_begin(u32 in, volatile struct SamusData *d)
{
    S.vy = HOP_VY;
    S.move = 2;                         /* the slide's body, one block high, to the landing */
    S.moveT = 0;
    S.bdv = 0;
    S.djUsed = 0;
    MV.ay = 0;                          /* as at a jump */
    AIR_SLIDE = 1;
    HOP_ON = 1;
    HOP_AIR = 0;
    HOP_COUNT++;
    S.vx = (in & KEY_RIGHT) ? HOP_VX : (in & KEY_LEFT) ? -HOP_VX : 0;
    if (S.vx)
        d->direction = S.vx > 0 ? KEY_RIGHT : KEY_LEFT;
}
#define HZ_WATER 1                  /* mf include/constants/clipdata.h HAZARD_* */
#define HZ_LAVA 2
#define HZ_ACID 3
#define WATER_LIFT (0x2800 >> 6)    /* 0.15625 px/f, as the float's */
#define WET_DY (8 * 4)              /* Aria's probes: 8 px above his feet, 5 px to either side */
#define WET_DX (5 * 4)
#define SUB_DY (26 * 4)             /* and 26 px above them (0x1A), his head */

/* A liquid at a point: Fusion's water, lava or acid (its own test), else 0. */
/* Round 4 (m8-soma-engine-r4.md 8): his three liquid probes a frame cost about a scanline through Fusion's
 * ClipdataCheckCurrentAffectingAtPosition (measured). For a cell with no behaviour (mf clipdata.c, read) Fusion's answer
 * is the room's alone: a liquid when the room has a background 0 and its damaging effect is water, lava, heat-and-lava
 * or acid (1 to 4) and the point is at or below the effect line (gEffectYPosition); that is read here. Any other cell
 * (water blocks, ladders, elevators) still goes through Fusion. What that routine also leaves in
 * gCurrentAffectingClipdata is not left by this path: every reader of it in Fusion calls the routine first (mf
 * ClipdataProcess, read). The tables are at the same places on the MARS bases (compared in the images). */
extern const u16 sa_sClipdataTilemapBehaviorTypes[];
static u32 liquid(s32 ysub, s32 xsub)
{
    u32 h;
#ifdef SOMA_PROF_NO_LIQUID          /* (spike only: the probes' cost, measured by leaving them out) */
    return 0;
#endif
    if (ysub < 0 || xsub < 0)
        return 0;
#ifndef SOMA_MUT_COST_OLD
    {
        s32 w = *(volatile u16 *)(sa_gBackgroundsData + 0x1C), hb = *(volatile u16 *)(sa_gBackgroundsData + 0x1E);
        u32 c, e;
        if ((xsub >> 6) >= w || (ysub >> 6) >= hb)
            return 0;                                   /* Fusion: out of the room, no hazard */
        c = (*(const u16 *volatile *)(sa_gBackgroundsData + 0x18))[(ysub >> 6) * w + (xsub >> 6)];
        c = c & 0x8000 ? sa_sClipdataTilemapBehaviorTypes[c & 0x7FFF]
                       : (*(const u16 *volatile *)(sa_gTilemapAndClipPointers + 8))[c];
        if (c == 0) {
            e = *(volatile u8 *)(0x030000A4 + 0x14);    /* gCurrentRoomEntry.damagingEffect */
            if (!*(volatile u8 *)(0x030000A4 + 1) || e == 0 || e > 4)  /* .bg0Prop */
                return 0;
            return *(volatile u16 *)0x03000044 <= (u32)ysub;           /* gEffectYPosition */
        }
    }
#endif
    h = (u32)sa_ClipdataCheckCurrentAffectingAtPosition((u16)ysub, (u16)xsub) & 0xFF;
    return h == HZ_WATER || h == HZ_LAVA || h == HZ_ACID;
}

/* Lane O5 (reds.c, m8-soma-souls.md 40.32): a liquid at the room pixel (x, y), as his own probes ask it (the Killer
 * Fish swims in it). */
u32 soma_liquid_px(s32 x, s32 y)
{
    return liquid(y * 4, x * 4);
}

/* Water (only water) under any of his three columns at row ys: Undine's surface. */
static u32 water_row(s32 xc, s32 ys)
{
    s32 d;
    if (ys < 0)
        return 0;
    for (d = -1; d <= 1; d++) {
        s32 xs = xc + d * (HALF_W - 4);
        if (xs >= 0 && ((u32)sa_ClipdataCheckCurrentAffectingAtPosition((u16)ys, (u16)xs) & 0xFF) == HZ_WATER)
            return 1;
    }
    return 0;
}

extern void sc_panther_blocks(s32 x, s32 y, s32 h, s32 xs, u32 rising, u32 grounded);

/* m8-soma-engine-r3 1: B or UP+B during a back-dash (on the ground): the swing, or the red soul's throw and the swing
 * when the throw is refused, as the ordinary frame's B does (m8 45). */
static void bd_attack(u32 in)
{
    if ((in & KEY_UP) && !CHG_GO) {
        if (sc_soul_throw(1) == 2) {
#ifndef SOMA_MUT_UPB_NONE
            FT.noRed++;
            swing_start(0);
#endif
        }
    } else {
        swing_start(0);
    }
}

/* One frame held by Zazabi (soma_update; the grab's rule above struct Zaz). */
static u32 zaz_held(volatile struct SamusData *d)
{
    extern void sc_souls_step(void);
    ZG.frames++;
    /* (what its eating takes from her energy, SpriteUtilTakeConstantDamageFromZazabi, is charged to him by life.c's
     * drain rule in soma_life_frame before this, and her energy put back: m8-soma-mode.md 58) */
    S.vx = 0;
    S.vy = 0;
    S.grounded = 0;
    S.x = (s32)d->xPosition << 8;   /* where Zazabi put him (its mouth) */
    S.y = (s32)d->yPosition << 8;
    S.lastx = d->xPosition;
    S.lasty = d->yPosition;
    sc_souls_step();                /* R: Buer's wheels (combat.c guard_step), MP permitting */
    if (GUARD_ON == 1 && GUARD_BLUE == BLUE_BUER)
        BOSS_WORK0 = 1;             /* as a bomb's blast on her while held (mf projectile.c): it spits him */
    d->pose = SPOSE_GRABBED_BY_ZAZABI;
    d->xVelocity = 0;
    d->yVelocity = 0;
    d->standingStatus = STANDING_MID_AIR;
    return SPOSE_NONE;
}

/* One frame held by Yakuza (soma_update; the rule above struct Yg): Samus's handler, SamusGrabbedByYakuza, for him.
 * nw: the keys newly pressed this frame (Fusion's gChangedInput). */
static u32 yak_held(volatile struct SamusData *d, u32 nw)
{
    if (YG.count > YAK_FREE) {      /* free: in mid-air where Yakuza held him, falling from the next frame */
        YG.on = 0;
        YG.frees++;
        YG.count = 0;
        d->invincibilityTimer = YAK_IFRAMES;
        S.vx = 0;
        S.vy = 0;
        S.grounded = 0;
        d->pose = SPOSE_MID_AIR;    /* Yakuza sees it and lets go (mf YakuzaUpdateGrabbedSamus) */
        d->standingStatus = STANDING_MID_AIR;
        return SPOSE_NONE;
    }
    YG.frames++;
    if (nw & (KEY_RIGHT | KEY_LEFT)) {
        YG.count = (u8)(YG.count + YAK_PRESS);
        YG.presses++;
        d->direction = (u16)(nw & (KEY_RIGHT | KEY_LEFT));
        S.face = (u8)d->direction;
    } else if (YG.count) {
        YG.count--;
    }
    S.vx = 0;
    S.vy = 0;
    S.grounded = 0;
    S.x = (s32)d->xPosition << 8;   /* where Yakuza put him (its x, 3 blocks under it) */
    S.y = (s32)d->yPosition << 8;
    S.lastx = d->xPosition;
    S.lasty = d->yPosition;
    d->pose = SPOSE_GRABBED_BY_YAKUZA;
    d->xVelocity = 0;
    d->yVelocity = 0;
    d->standingStatus = STANDING_MID_AIR;
    return SPOSE_NONE;
}

/* ---- Round 5, lane B: the Omega Metroid's swipe holds him (m8-soma-bosses.md 10; boss.c boss_omega_swipe) ----
 * Fusion (mf samus.c SamusUpdate, SamusSetLandingPose, SamusHitByOmegaMetroid; sprite_util.c; read; measured with
 * Samus, m8-soma-bosses.md 10.4): after a swipe the contact code sets gPoseLock 0x80, and while it is set SamusUpdate
 * runs none of her poses but SPOSE_HIT_BY_OMEGA_METROID's, so she is thrown back without control; landing puts her in
 * that pose (0x3F). Its handler frees her (gPoseLock 0, standing) once a second counter, which grows each frame by one
 * and by her wiggle counter, passes 180 (3 s); UP newly pressed adds 10 to the wiggle counter, any other frame takes 1
 * off; and it counts only while her energy is 99 or more. Before the SA-X's X is absorbed the swipe leaves her energy at
 * 1, so she kneels there until that X, reaching its target, clears the lock (mf ice_beam_ability.c); the Omega waits
 * for the SA-X only while she kneels in that pose with her energy under 99. His unit replaces SamusUpdate, so none of
 * that reached him. Here the same for him: thrown (his air knockback, boss_omega_swipe) without keys while the lock is
 * set, then kneeling (crouched, Fusion's pose 0x3F) by her handler's rule on Fusion's energy, which boss_omega_swipe
 * leaves at 1 before the event as hers. When the X is absorbed (the event at 0x6B) after such a swipe, his HP and MP go
 * to his maxima, as SpriteUtilHealSamusOfOneTank fills her energy and missiles each frame of its absorption (measured:
 * her energy 1 to her maximum). Returns 1 when the frame is the hold's, 2 when he is thrown (no keys), else 0. */
struct Om {                 /* at 0x03006D60 (lane B's round-5 range; boss.c owns the full description) */
    u8 swipes, lowered, held, holds, frees, healed, count, lastEvent;
    u16 second, frames, hpBefore, hpAfter;
};
#define OM (*(volatile struct Om *)0x03006D60)
#define SPOSE_HIT_BY_OMEGA 0x3F
#define OMEGA_FREE 180              /* mf SamusHitByOmegaMetroid: CONVERT_SECONDS(3.f) */
#define OMEGA_UP 10                 /* CONVERT_SECONDS(1.f / 6) a press of UP */
#define OMEGA_LOW 99                /* her energy under this: the hold does not count (and the Omega waits for the SA-X) */
extern volatile u8 sa_gPoseLock;
extern volatile u8 soma_f_event_counter;
static void omega_release(volatile struct SamusData *d)
{
    OM.held = 0;
    OM.frees++;
    S.move = 0;
    d->pose = SPOSE_STANDING;
}

/* ---- The third playtest batch, lane B (m8-soma-bosses.md 13.1; the lead, 2026-11-21: "Soma does a weird slide to the
 * back of the room after he gets hit by the Omega for all his HP but 1, can you make that look more natural?") ----
 * Measured with Samus (MARS base): the swipe throws her in her hurt pose (0x11) at the contact code's sideways speed
 * (mf sprite_util.c, SSC_OMEGA_METROID_SWIPING: -0x12C, -0xC8 or -0x64 by her place on the screen; -0x64 or -0x46 after
 * the X), 37.5 sub-pixels a frame from the middle of the arena, up 24 px by her hurt's upward speed (HURT_Y_VELOCITY,
 * half in the air), 128 px to the arena's left wall in 14 frames; she lands 34 frames after the swipe, kneeling (0x3F,
 * her velocities zeroed by SamusCopyData), at the wall. His throw was his ordinary air knockback (1.5 px a frame, up 2
 * px a frame): 31 px, then Aria's landing; and the Omega, waiting for the SA-X, pushes the hero 2 px a frame toward the
 * wall until a wall is a quarter block behind (mf OmegaMetroidWaitingForSaX: gSamusData.xPosition -= 8 while
 * SpriteUtilCheckCollisionAtPosition finds nothing): she is there already, so it moves nothing; he was not, so he slid
 * 98 px on his knees to the back of the room (measured), the lead's slide. Now his air knockback (his own hurt picture
 * and fall) starts with her speeds, the contact code's sideways speed and her hurt's upward one, so it carries him to
 * the wall as it carries her; he lands with no skid (as her landing stops her) and kneels there at once (the lead:
 * "Kneel at once"). struct Fin (boss.c) at 0x03006FE0. */
struct Fin {                /* at 0x03006FE0 (lane B's range of the third batch; boss.c owns the full description) */
    u8 throwAsk, air;
    s16 fvx;
    u8 throws, landings;
    u16 landX;
};
#define FIN (*(volatile struct Fin *)0x03006FE0)
#define HURT_VY_FUSION 96           /* mf HURT_Y_VELOCITY (1/8 sub-pixel a frame): 3 px a frame; half in the air */

/* The frame after the swipe (his knockback's KNOCK_START, soma_update below): the contact code has set Fusion's
 * sideways speed since the swipe's routine returned. */
static void omega_throw_begin(volatile struct SamusData *d)
{
    s32 v = d->xVelocity;
    if (FIN.throwAsk != 1)
        return;
    if (v >= 0 || !(sa_gPoseLock & 0x80)) {
        /* the contact code sets both with the swipe (a leftward speed, the hold); without them (his death: no energy
         * left) his own knockback stays */
        FIN.throwAsk = 0;
        return;
    }
    FIN.fvx = (s16)v;
    FIN.throwAsk = 2;
    FIN.throws++;
    S.vx = v * 32;                  /* Fusion: 1/8 sub-pixel a frame; his: 1/256 */
    S.vy = -(s32)(FIN.air ? HURT_VY_FUSION / 2 : HURT_VY_FUSION) * 32;
}

/* The frame his thrown knockback meets the floor (soma_update's landing, below). The lead, 2026-11-21 ("Kneel at
 * once", 00-lead-directives.md "the third batch's questions answered"): as Samus lands straight into her kneel (mf
 * SamusSetLandingPose: SPOSE_HIT_BY_OMEGA_METROID while gPoseLock has 0x80, her speeds zeroed), he kneels the moment he
 * lands: no skid, no landing picture, no rise; his crouch is drawn this frame, and omega_frame holds him in Fusion's
 * pose 0x3F from the next. x: his place (sub-pixel << 8). */
static void omega_throw_landed(s32 x)
{
#ifndef SOMA_MUT_OMEGA_LAND_PICTURE /* soma-boss-omega's breakage (step throw): his landing picture first (3417783) */
    if (FIN.throwAsk != 2)
        return;
    FIN.throwAsk = 0;
    FIN.landings++;
    FIN.landX = (u16)(x >> 8);
    S.knock = 0;
    S.vx = 0;
    S.move = 1;                     /* kneeling: his crouch, as omega_frame's hold */
#endif
}

static u32 omega_frame(volatile struct SamusData *d, u32 nw, u32 in)
{
    if (OM.lowered && !OM.healed && soma_f_event_counter >= 0x6B) {     /* EVENT_ICE_BEAM_ABILITY_RECOVERED */
        extern void soma_refill_samus(u32 energy, u32 missiles, u32 powerBombs);
        OM.healed = 1;
        soma_refill_samus(1000, 1000, 0);   /* life.c: as an X's, capped at his maxima */
    }
    if (FIN.throwAsk == 1 && S.knock != KNOCK_START)
        FIN.throwAsk = 0;           /* the swipe's hurt made no knockback (a guarding soul): nothing to throw */
#ifdef SOMA_MUT_OMEGA_LAND_PICTURE  /* (3417783's landing: no skid, his landing picture, then the kneel without the rise) */
    if (FIN.throwAsk == 2 && S.grounded && S.knock && S.kk == KK_LAND) {
        FIN.throwAsk = 3;
        FIN.landings++;
        FIN.landX = d->xPosition;
        S.vx = 0;
    }
    if (FIN.throwAsk == 3 && (!S.knock || S.kk != KK_LAND || S.knock <= SOMA_KNOCK_RISE_FRAMES + 1)) {
        FIN.throwAsk = 0;
        if (S.kk == KK_LAND)
            S.knock = 0;
    }
#endif
    if (!(sa_gPoseLock & 0x80)) {
        if (OM.held)
            omega_release(d);       /* the X reached its target (mf IceBeamAbilityGoingToTarget clears the lock) */
        return 0;
    }
    if (!OM.held) {
        if (!S.grounded || S.knock)
            return 2;               /* thrown */
        OM.held = 1;
        OM.holds++;
        OM.count = 0;
        OM.second = 0;
        OM.frames = 0;
    }
    OM.frames++;
    if (*(volatile u16 *)&sa_gEquipment >= OMEGA_LOW) {
        OM.second = (u16)(OM.second + OM.count);
        if (OM.second++ >= OMEGA_FREE) {
            sa_gPoseLock = 0;
            omega_release(d);
            return 0;
        }
        if (nw & KEY_UP)
            OM.count = (u8)(OM.count + OMEGA_UP);
        else if (OM.count)
            OM.count--;
    }
    W.t = 0;
    S.attack = 0;
    sc_cancel();
    S.vx = 0;
    S.vy = 0;
    S.move = 1;                     /* kneeling: his crouch */
#ifndef SOMA_MUT_OMEGA_NO_TURN      /* sox-omega's breakage (step turn): his facing held, as before */
    {   /* Lane M, batch 16 (the lead, on batch 16's endgame save: "Can you make it so Soma can change the direction he's
         * facing from crouched right to crouched left - during the SO-X cutscene when he's immobilized"; m14-sox.md
         * 15.8): LEFT or RIGHT alone turns his crouch that way, as Samus held there can aim up and down. Nothing else
         * of the hold changes: no speed, no step, the same pose. */
        u32 h = in & (KEY_RIGHT | KEY_LEFT);
        if ((h == KEY_RIGHT || h == KEY_LEFT) && (d->direction & (KEY_RIGHT | KEY_LEFT)) != h)
            d->direction = (u16)h;
    }
#else
    (void)in;
#endif
    MV.trail = 0;
    d->pose = SPOSE_HIT_BY_OMEGA;
    d->xVelocity = 0;
    d->yVelocity = 0;
    d->standingStatus = STANDING_GROUND;
    return 1;
}

/* ---- Lane B, round 6's batch (m8-soma-bosses.md 12; the lead's notes of 2026-11-21) ----
 * Fusion's hurt pose (mf samus.c SamusSetHurtPose, SamusGettingHurtGfx, read; measured with Samus): a hurt throws her,
 * sets her invincibility timer to 48 (which does not count while the pose lasts) and ends once the pose has lasted 0.2 s
 * and she is falling: from then on she is in mid-air with her control. His knockback in mid-air (Aria's, since m5) lasts
 * until he lands and then 28 + 6 frames on the ground. Two places where the difference matters (12.4, 12.5):
 *  - Yakuza's slam. Measured: her control came back 19 frames after Yakuza let go (she landed later with no lock), her
 *    invincibility 47 then; his 56 frames after (his knockback 22, the landing 34), and Yakuza, able to grab again 53
 *    frames after letting go, grabbed him at 83 (Samus, left alone, at 317). Now the slam's knockback ends as her hurt
 *    pose does: after YAK_SLAM_HURT frames, or when he lands if that is sooner (no landing lock), his invincibility then
 *    at least her 48.
 *  - Ridley's claw. A grab begun during his air knockback held him in the air: he never landed, so the knockback never
 *    ended, the lead's rule that keeps his invincibility up until he lands (2026-11-19) kept it up for ever, and the
 *    claw, which hurts only a hero whose timer is 0, never hurt him; no control, no swing, and Ridley lets go only when
 *    hurt (its scream) or when the hero dies: the softlock (measured: held 1,500 frames, his HP untouched). Under the
 *    claw her hurt pose ended 16 frames after the grab and the claw then hurt her every 30 frames as in a plain grab
 *    (measured). Now his air knockback ends after RIDLEY_HURT frames while the claw holds him.
 * State: struct B6 at 0x03006F80 (boss.c owns the full description). */
struct B6 {                 /* at 0x03006F80 */
    u8 rumbleLets, ridleyEnds, ridleyT, slamT, slams, slamCtl;
    u16 slamCost, slamRaw;
};
#define B6 (*(volatile struct B6 *)0x03006F80)
#define YAK_SLAM_HURT 19            /* measured: Samus's hurt pose after the slam, Yakuza's letting go to her mid-air pose */
#define YAK_SLAM_IFRAMES 48         /* mf SamusSetHurtPose: CONVERT_SECONDS(.8f), not counted while the pose lasts */
#define RIDLEY_HURT 16              /* measured: Samus's hurt pose begun at the claw's grab, to her mid-air pose */
#define SPOSE_HANGING_ON_LEDGE 0x18 /* mf include/constants/samus.h */
#define LEDGE_SHAKE 30              /* mf SamusHangingOnLedge: gScreenShakeX.timer >= CONVERT_SECONDS(.5f) lets go */
extern volatile u8 soma_f_current_area;
extern volatile u8 soma_f_screen_shake_x;      /* mf gScreenShakeX (struct ScreenShake: +0 timer) */

static void knock_bosses(volatile struct SamusData *d)
{
    u32 air = S.knock == KNOCK_START || S.knock == KNOCK_AIR;
#ifndef SOMA_MUT_YAKUZA_SLAM_OLD    /* soma-boss-yakuza's breakage (step slam): the slam's knockback as any air hit's */
    if (B6.slamT) {
        u32 landed = S.knock && S.kk == KK_LAND;
        if (!air && !landed) {
            B6.slamT = 0;           /* something else took him (a ladder, a hand-over): the slam's rule is over */
        } else if (landed || ++B6.slamT > YAK_SLAM_HURT) {
            B6.slamT = 0;
            B6.slamCtl++;
            S.knock = 0;
            if (d->invincibilityTimer < YAK_SLAM_IFRAMES)
                d->invincibilityTimer = YAK_SLAM_IFRAMES;
        }
        return;
    }
#endif
#ifndef SOMA_MUT_RIDLEY_FLINCH_HOLD /* soma-boss-ridley's breakage (step flinch): the claw holds his knockback, as before */
    if (air && soma_f_current_area == 1) {
        extern u32 boss_ridley_holds(void);
        if (!boss_ridley_holds()) {
            B6.ridleyT = 0;
        } else if (++B6.ridleyT >= RIDLEY_HURT) {
            B6.ridleyT = 0;
            B6.ridleyEnds++;
            S.knock = 0;
        }
    }
#endif
}

/* Lane SX, batch 14 (the lead, 2026-11-26: "Ridley let me go after grabbing me (Soma) and I zipped through the wall and
 * out of bounds"; m14-sox.md 13.3). Ridley's claw writes his place under it every frame it holds him (mf ridley.c
 * RidleySamusGrabbed), wherever Ridley flies: in its room (Sector 1 room 27) a one-block pillar near the right wall
 * (column 15, rows 5-9) closes a pocket behind it (column 16, rows 5-8), and the ceiling is five blocks deep, so the
 * claw can carry his body into a wall, or through the pillar into the pocket, and let go there. His body (12 x 28 px
 * about his feet) is now never left in solid tiles in that room while Ridley lives: a place that puts it there is
 * moved to the nearest clear one, 4 sub-pixels at a time up to 3 blocks, at each distance first toward the room's
 * middle across, then down, up and away from the middle. Taken before the re-seed reads the place, so it is applied
 * on every frame of the hold (the pillar stops him at its side: the claw moves him a few sub-pixels a frame) and on
 * the one where the claw lets go. */
static u32 body_solid(s32 x, s32 y)
{
    return solid(y - 1, x - HALF_W + 1) || solid(y - 1, x + HALF_W - 1) || solid(y - HEIGHT / 2, x - HALF_W + 1)
        || solid(y - HEIGHT / 2, x + HALF_W - 1) || solid(y - HEIGHT + 1, x - HALF_W + 1)
        || solid(y - HEIGHT + 1, x + HALF_W - 1) || solid(y - HEIGHT / 2, x);
}

static void ridley_unwall(volatile struct SamusData *d)
{
    s32 x = d->xPosition, y = d->yPosition, k, i;
    s32 mid = (s32)(*(volatile u16 *)(sa_gBackgroundsData + 0x1C)) * 32;   /* the room's middle across (sub-pixels) */
    s32 to = x < mid ? 4 : -4;
    if (!body_solid(x, y))
        return;
    for (k = 1; k <= 48; k++) {
        static const signed char DX[4] = {1, 0, 0, -1}, DY[4] = {0, 1, -1, 0};
        for (i = 0; i < 4; i++) {
            s32 nx = x + DX[i] * to * k, ny = y + DY[i] * 4 * k;
            if (!body_solid(nx, ny)) {
                d->xPosition = (u16)nx;
                d->yPosition = (u16)ny;
                return;
            }
        }
    }
}

/* m8-soma-mode.md 61: Catoblepas (souls.c souls_cato_step) breathes while R is held and this holds: on the ground, not
 * hurt, frozen, carried, held by Zazabi, on a ladder, a bat, at a ceiling, in an attack state, a slide or a back-dash
 * (Aria's player flags 0x1001A2 must read 0x100000, read; measured: not in the air, not during a swing, from a stand, a
 * walk or a crouch). From a crouch he stands: not where a ceiling keeps him down. */
extern u32 sc_busy(void);
u32 soma_breath_ok(void)
{
    /* Round 5 (the lead, 2026-11-20: "Allow use of catoblepas in midair"; m8-soma-engine-r5.md 8): in the air too,
     * which Aria does not allow (m8 61, measured: nothing in the air, the breath begins on landing). **Reading:** in
     * the air the breath holds him as on the ground (no key, and he stops across: soma_update's cato), while he rises
     * or falls as before. */
    return
#ifdef SOMA_MUT_CATO_GROUND         /* the soma-stone check's breakage: on the ground only, as before round 5 */
           S.grounded &&
#endif
           !S.knock && !S.frozen && !S.ride && !ZG.on && !LAD.kind && !BAT.phase && !FT.bonk
           && !sc_busy() && (S.move == 0 || (S.move == 1 && !row_solid(S.x >> 8, (S.y >> 8) - HEIGHT)));
}

#ifdef SOMA_PROF
/* Round 4 (m8-soma-engine-r4.md 8), test images only (the spike tools/spikes/soma-mode/nova_lag.py builds with it): the
 * scanlines (VCOUNT, 1232 cycles each) his update, its swing and its souls' step take, last and most, in lane E's
 * round-3 reserve 0x030067F0-0x030067FB (the canary range of soma-bdcancel and soma-uppose: never in their images). */
#define PROF ((volatile u8 *)0x030067F0)
#define VCOUNT (*(volatile u16 *)0x04000006)
static u32 prof_lines(u32 v0) { u32 v1 = VCOUNT; return (v1 + 228 - v0) % 228; }
u32 soma_update_inner(void);
#define PROF_MARK(i) (PROF[8 + (i)] = (u8)prof_lines(PROF[15]))   /* (+0xF: the update's first line) */
u32 soma_update(void)
{
    u32 v0 = PROF[15] = (u8)VCOUNT, r = soma_update_inner(), n = prof_lines(v0);
#ifdef SOMA_PROF_BURN               /* (spike only: the frame's margin, found by burning N more scanlines here) */
    while (S.on && prof_lines(v0) < n + SOMA_PROF_BURN)
        ;
#endif
    PROF[0] = (u8)n;
    if (n > PROF[1])
        PROF[1] = (u8)n;
    return r;
}
#define soma_update soma_update_inner
#define PROF_SWING() do { u32 pv0 = VCOUNT; swing_step(); PROF[2] = (u8)prof_lines(pv0); \
                          if (PROF[2] > PROF[3]) PROF[3] = PROF[2]; } while (0)
#define PROF_SOULS() do { u32 pv0 = VCOUNT; sc_souls_step(); PROF[4] = (u8)prof_lines(pv0); \
                          if (PROF[4] > PROF[5]) PROF[5] = PROF[4]; } while (0)
#else
#define PROF_SWING() swing_step()
#define PROF_SOULS() sc_souls_step()
#define PROF_MARK(i) ((void)0)
#endif
u32 soma_update(void)
{
    volatile struct SamusData *d = &sa_gSamusData;
    u16 in = sa_gButtonInput, nw = sa_gChangedInput;
    s32 x, y, nx, ny, edge;
    s32 pv;                 /* stage 4: the velocity the frame before stored; this frame moves by it (Aria's order) */
    u32 locked;             /* stage 4: the attack state withholds control this frame */
    u32 dash = 0;           /* m8 30: Black Panther's dash set his speed this frame */
    u32 fl;                 /* m8 31: Flying Armor's float lightens this frame's fall */
    u32 pan_was;            /* m8 38: he dashed the frame before */
    u32 bd_now = 0;         /* m8-soma-engine-r3 1: a back-dash began this frame */
    u32 cato;               /* m8 61: Catoblepas's breath holds him this frame */

    soma_resolve();
    if (!S.on) {
        BOX[0] = 0;         /* soma-fix: Samus is the hero again: Fusion's own HUD (hud.c restores the labels) */
        /* lane C (charge.c): his charge is not hers. Lane PA (docs/design/m15-playtest-castle.md 2): on the station
         * only. In the castle the Samus unit runs this update inside its IWRAM swap with the interrupts off (as
         * pickups.c on_station says), where charge.c's 0x03006E60-0x03006E7F is the Samus unit's own IWRAM code:
         * the drop wrote five bytes into its OAM split (sw_oam_iw), whose tile search then never ended once a frame
         * of hers took that path, and the castle froze (the lead's Screw Attack crashes). VERIFIED (the tracer's
         * watch: soma_chg_drop's stores at 0x03006E60-0x03006E68 the frame after her create). SOMA_MUT_CHG_DROP_CASTLE
         * is the check's breakage (the drop in the castle too). */
#ifndef SOMA_MUT_CHG_DROP_CASTLE
        if (*(volatile u16 *)0x04000208)                   /* REG_IME: the station's main loop */
#endif
        { extern void soma_chg_drop(void); soma_chg_drop(); }
#if defined(SOMA_PICKUPS) && AOF_ONE_POOL
        { extern void soma_pk_step_her(void); soma_pk_step_her(); }  /* lane D (pickups.c): her hit on a canister */
#endif
        return sa_SamusUpdate();
    }
    if (nw & 0x0004) {      /* m9 his menu (amenu.c): SELECT pauses on the station's map, as START does for Samus */
        extern void soma_dg_select(u32 held);
        soma_dg_select(in); /* Lane D (doppel.c): UP+SELECT the map, SELECT swaps his two sets */
    }
#ifndef SOMA_MUT_NO_DATA_COPY       /* the soma-fixes-1119b check's breakage: Fusion's copy stays stale */
    /* The lead's fourth notes (2026-11-19): a jump from a Zoro cocoon in Sector 2 room 46 gained no height. Fusion's
     * SpriteUtilSamusStandingOnSprite (mf sprite_util.c) puts the body back on a sprite's top unless it rose since
     * the frame began, which it reads from gSamusDataCopy; Samus's SamusCopyData fills that at the start of her
     * update and nothing filled it for him, so a stale copy from higher up the room cancelled every jump. As hers. */
    {
        /* (round 4, m8-soma-engine-r4.md 8: a word at a time, the same bytes; both structs are word-aligned and
         * sizeof(struct SamusData) is 0x2C) */
        u32 i;
#ifndef SOMA_MUT_COST_OLD
        for (i = 0; i < sizeof(struct SamusData) / 4; i++)
            ((volatile u32 *)&sa_gSamusDataCopy)[i] = ((volatile u32 *)d)[i];
#else
        for (i = 0; i < sizeof(struct SamusData); i++)
            ((volatile u8 *)&sa_gSamusDataCopy)[i] = ((volatile u8 *)d)[i];
#endif
    }
#endif
    { extern void soma_snd_frame(void); soma_snd_frame(); }   /* m4 sound (sound.c): delayed voices, his death sounds */
    /* soma-ship-verify: his HUD also while Samus's code carries the body (an elevator ride-in and the facing pose
     * after it, pads, the loading-save pose). Before this the mailbox was first set below the ride branch, so an
     * elevator arrival showed Samus's ENERGY box until the player pressed a direction. SOMA_MUT_HUD_LATE (a build
     * define used only by the soma-elevator check's deliberate breakage) leaves it out. */
#ifndef SOMA_MUT_HUD_LATE
    BOX[0] = 1;
    BOX[2] = (u8)S.hp; BOX[3] = (u8)(S.hp >> 8);
    BOX[4] = (u8)S.mp; BOX[5] = (u8)(S.mp >> 8);
#endif
    if (S.ride) {
        /* Handed over: Samus's code runs until her pose is an ordinary one again (standing, running, mid-air). */
        u8 p = d->pose;
        S.lastRidePose = p;
        if (S.ride == 1 || scripted(p)) {
            S.ride = 2;
            return carried_update();
        }
        S.ride = 0;
        S.init = 0;
        if (S.dying) {
            /* Back from Fusion's death and the kernel's restore. Stand-in for the restore of his record from the
             * checkpoint (the kernel's hero record, a later stage): full HP and MP. ASSUMED acceptable for a test. */
            S.dying = 0;
            S.hp = SOMA_HP0;
            S.mp = SOMA_MP0;
            S.knock = 0;
            S.frozen = 0;
        }
    }

    /* Taking over in the middle of one of Samus's scripted sequences (an elevator arrival rides in): let it finish. */
    if (!S.init && scripted(d->pose)) {
        S.ride = 2;
        return carried_update();
    }
    {
        /* m5: the first frame back from Fusion's pause reads no key, as Aria's first frame after its menu does
         * (measured in vanilla Aria: walking, paused, a direction held or let go at the return: he slides one frame
         * at 0.25 px/frame less, then the key is read). A pause is a gap in Fusion's frame counter between his
         * updates without Fusion having moved him (a door or a room load moves him: not a pause). */
        u8 fc = sa_gFrameCounter8Bit;
#ifndef SOMA_MUT_UNPAUSE_KEYS   /* the soma-moves check's breakage: keys read at once, as before */
        if (S.init && fc != (u8)(S.lastFc + 1) && d->xPosition == S.lastx && d->yPosition == S.lasty) {
            in = 0;
            nw = 0;
        }
#endif
        S.lastFc = fc;
    }
#ifndef SOMA_MUT_EATER_PIN          /* the soma-eater check's breakage: a nudge re-seeds him at rest, as before round 5 */
    /* Round 5 (m8-soma-bosses.md 9.4; m8-soma-engine-r5.md 1). A Samus Eater pulls the body one pixel a frame towards
     * its middle (mf SamusEaterEatingSamus: xPosition += PIXEL_SIZE, nothing of her velocities; measured: Samus walks
     * against it to the pit's wall at 2 units a frame, and jumps out). The re-seed below took that as a room load and
     * stopped him every frame: his walk moved half its speed, his jump one frame's rise, and he stayed in the pit. A
     * move of at most a pixel across and none up or down, in the room he was last placed in, now moves his place by it
     * and keeps everything else (speed, move, ladder, afterimages, souls), as Fusion keeps Samus's. */
    if (S.init && d->yPosition == S.lasty && d->xPosition != S.lastx
        && (u32)((s32)d->xPosition - (s32)S.lastx + NUDGE_MAX) <= 2 * NUDGE_MAX
        && *(volatile u8 *)0x0300002C == *(volatile u8 *)0x030067C4
        && *(volatile u8 *)0x0300002D == *(volatile u8 *)0x030067C5) {
        S.x += ((s32)d->xPosition - (s32)S.lastx) << 8;    /* his fraction of a sub-pixel kept */
        S.lastx = d->xPosition;
    }
#endif
#ifndef SOMA_MUT_RIDLEY_WALL        /* soma-ridley-wall's breakage: left wherever the claw put him, as before */
    if (soma_f_current_area == 1) {     /* (Ridley's room is Sector 1's; one byte tested elsewhere) */
        extern u32 boss_ridley_lives(void);
        if (boss_ridley_lives())
            ridley_unwall(d);           /* m14-sox.md 13.3: his body never left in Ridley's room's walls */
    }
#endif
        /* Seed, or re-seed when Fusion moved Samus (room load, door, elevator). */
    if (!S.init || d->xPosition != S.lastx || d->yPosition != S.lasty) {
        s32 ox = S.x, oy = S.y;         /* m8-soma-engine-r3 2: his place before, for his souls (sc_room_moved) */
        /* Round 4 (the lead, 2026-11-19: "Soma's position seems to reset when going through vertical room transitions,
         * this is making it hard to make some jumps"; m8-soma-engine-r4.md 4). Fusion's door puts the body at the door's
         * own arrival point (mf RoomReset: x the door's, y the door's less the offset kept at a hatch) and keeps its
         * speed (nothing of the door's path writes gSamusData's velocities; measured: Samus falls through Sector 1 room
         * 21's pit into room 51 at -156 and goes on at -162). This re-seed zeroed his: arriving at rest in a vertical
         * door's row, Fusion sent him straight back through the door (as it does Samus put there at rest, measured),
         * so a jump up through one fell back and a fall restarted from rest. At a door (the room changed under him, his
         * state already seeded) his speed, his fall's second acceleration and the Hippogryph's rise go on, as Aria's
         * player entity keeps its own across a room's edge. */
        u32 door = S.init && (*(volatile u8 *)0x0300002C != *(volatile u8 *)0x030067C4
                              || *(volatile u8 *)0x0300002D != *(volatile u8 *)0x030067C5);
        /* (mf gCurrentArea, gCurrentRoom against combat.c struct Door +0, +1: the room he was last placed in) */
#ifdef SOMA_MUT_VDOOR_RESET         /* the soma-vdoor check's breakage: a door stops him, as before round 4 */
        door = 0;
#endif
        S.x = (s32)d->xPosition << 8;
        /* soma-fix: a position above the room (an elevator rides in from y < 0) is a small negative number. */
        S.y = (s32)(d->yPosition >= 0xC000 ? (s32)d->yPosition - 0x10000 : (s32)d->yPosition) << 8;
        if (!door) {
            S.vx = 0;
            S.vy = 0;
            MV.hippo = 0;
            MV.hippoUsed = 0;
        } else {
            extern void soma_chg_door(void);
            soma_chg_door();        /* lane C (charge.c): a charge of 16 or more is full past a door, as Fusion's */
        }
        S.init = 1;
        MV.trail = 0;               /* m5: a room load ends a move's afterimages and the Hippogryph rise */
        BDC.flag = 0;               /* m8-soma-engine-r3 1: and Aria's back-dash flag */
        LAD.kind = 0;               /* m8: a room load ends a ladder */
        {
            extern void sc_room_moved(s32 ox, s32 oy);
            sc_room_moved(ox, oy);  /* m8-soma-engine-r3 2: a new room ends or moves his thrown souls as Aria's */
        }
        /* Arriving under a low ceiling (a one-block passage, where Samus arrives in morph-ball pose): arrive crouched,
         * as an Aria slide chain ends crouched, rather than standing with the head inside the ceiling. */
#ifdef SOMA_MUT_ARRIVE_STANDING      /* x-passages-soma's breakage (m14-crossings.md 8): he arrives standing */
        S.move = 0;
#else
        S.move = (row_solid(d->xPosition, d->yPosition - HEIGHT + 4) && !row_solid(d->xPosition, d->yPosition - LOW_H))
            ? 1 : 0;
#endif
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
    /* soma-all fix: no countdown of invincibilityTimer here. Fusion counts it down itself, outside SamusUpdate, so
     * soma-proto's extra decrement made it run at double speed (port-soma-hero.md). */
    if (!S.hp && !S.mp) { S.hp = SOMA_HP0; S.mp = SOMA_MP0; }
    S.lastEnergy = *(volatile u16 *)&sa_gEquipment;
    BOX[0] = 1;
    BOX[2] = (u8)S.hp; BOX[3] = (u8)(S.hp >> 8);
    BOX[4] = (u8)S.mp; BOX[5] = (u8)(S.mp >> 8);
    {
        /* soma-life: Samus's kit at the arrival and the room's own damage (heat, cold, lava, acid). A pose request
         * goes back to Fusion as SamusUpdate's would (mf SamusUpdatePhysics makes it through the pointer table). */
        PROF_MARK(0);
        u32 req = soma_life_frame();
        if (req != SPOSE_NONE) {
            extern void soma_chg_drop(void);
            soma_chg_drop();        /* lane C (charge.c): a pose Fusion runs (his death) keeps no charge */
            return req;
        }
    }
#ifndef SOMA_MUT_NO_ZAZABI_GRAB
    if (ZG.on) {
        extern void soma_chg_drop(void);
        soma_chg_drop();            /* lane C (charge.c): as Fusion's GRABBED_BY_ZAZABI pose, no charge */
        return zaz_held(d);
    }
#endif
#ifndef SOMA_MUT_YAKUZA_GRAB_DROP
    if (YG.on && d->pose != SPOSE_GRABBED_BY_YAKUZA)
        YG.on = 0;                  /* Samus's code ran the body in between (a swap) and the hold ended there */
    if (YG.on) {
        extern void soma_chg_drop(void);
        soma_chg_drop();            /* lane C (charge.c): held by Yakuza, no charge (Fusion's grabbed pose) */
        return yak_held(d, nw);
    }
#endif
    if (*(volatile u8 *)0x03006C58) {   /* Lane S, round 6 (mirror.c struct Stone +0, m12-sax-soma.md 14.1): petrified by
                                         * the SA-X's Soma's Catoblepas, Aria's stone: no control until the presses free
                                         * him (keys withheld; his fall and his hit's knockback go on) */
        extern u32 mirror_stone_frame(u32 nw);
        if (mirror_stone_frame(nw)) {
            extern void soma_chg_drop(void);
            soma_chg_drop();
            in = 0;
            nw = 0;
        }
    }
    if (*(volatile u8 *)0x03006FC0) {   /* Lane S, round 6's third batch (mirror.c struct Mx +0, m12-sax-soma.md 16.5):
                                         * slowed by the SA-X's Soma's Chronomage, his time at half: this update runs on
                                         * one frame of two (nothing of his moves on the other), a key newly pressed on
                                         * a skipped frame given to the next */
        extern u32 mirror_slow_frame(u32 nw);
        u32 sl = mirror_slow_frame(nw);
        if (sl & 0x10000)
            return SPOSE_NONE;
        nw = (u16)sl;
    }
#ifndef SOMA_MUT_OMEGA_SWIPE        /* soma-boss-omega's breakage: no hold, as before round 5 */
    if ((sa_gPoseLock & 0x80) || OM.held || (OM.lowered && !OM.healed)) {
        u32 om = omega_frame(d, nw, in);    /* round 5, lane B: the Omega Metroid's swipe (above, at struct Om) */
        if (om == 1) {
            extern void soma_chg_drop(void);
            soma_chg_drop();        /* lane C (charge.c): the Omega's hold is Fusion's pose lock, which clears hers */
            return SPOSE_NONE;
        }
        if (om == 2) {
            in = 0;
            nw = 0;
        }
    }
#endif
    /* Lane B, round 6's batch (m8-soma-bosses.md 12.4, 12.5): Yakuza's slam and Ridley's claw end his air knockback
     * where Samus's hurt pose would end (below, at struct B6's notes). */
    if (S.knock)
        knock_bosses(d);

    PROF_MARK(1);
    x = S.x;
    y = S.y;
#ifndef SOMA_MUT_HATCH_LIFT     /* the soma-hatch check's deliberate breakage: the old lift through a shut hatch */
    {
        /* m5 (the lead's play report of 2026-11-12: "trapped between and softlocked" after a hatch). The hatch he
         * came through closes over about 12 frames after he arrives, and its blocks are passable until it is shut,
         * so he can stand in it. Once shut, the landing code below lifted him out of it upwards, up to 16 px a frame,
         * on through the wall above: he ended inside the room's walls. Fusion never lifts Samus there; she leaves by
         * the nearer side of the block at her own height (measured: put at x 975 she walks out left, at 1000 she is
         * pushed out right). So: his body's middle inside a solid block puts him just outside it on the nearer side
         * (the other side if that is solid too), at the same height. Never true in ordinary play: his own collision
         * keeps his middle out of solid blocks. */
        s32 xc = x >> 8, bx = xc & ~63, mid = (y >> 8) - H / 2;
        if (solid(mid, xc)) {
            s32 l = bx - HALF_W - 1, r = bx + 64 + HALF_W;
            s32 to = (xc - bx) >= 32 ? r : l;
            if (solid(mid, to))
                to = to == r ? l : r;
            if (!solid(mid, to)) {
                x = to << 8;
                S.vx = 0;
                S.unstuck++;
            }
        }
    }
#endif
    pv = S.vx;
    fl = sc_float();        /* m8 31: as the soul stood after last frame (Aria's float acts the frame after) */
#ifdef SOMA_PICKUPS
    {
        extern void soma_pk_step(void);
        soma_pk_step();     /* lane P, round 5 (pickups.c): a canister struck last frame is taken (by a hit, not a touch) */
    }
#endif
    locked = sc_tick();
    if (BODY.kind && !sc_busy()) {
        BODY.kind = 0;                  /* Lane O5: his pose and the frame after it ended (a cancel, a hit: at once) */
        BODY.pend = 0;
        BODY.lunge = 0;
    }
    {
        /* m8-soma-engine-r3 1: a swing (a throw) begun in a back-dash has ended: Aria clears its back-dash flag, and
         * the afterimages end with it (they go on through the swing: measured) */
        extern u32 sc_attacking(void);
        if (BDC.flag && S.move != 3 && !sc_attacking()) {
            BDC.flag = 0;
            if (MV.trail == 1)
                MV.trail = 0;
        }
    }
    sc_mp_regen();

    /* m8-soma-mode.md 61: Catoblepas's breath (souls.c, set by the souls' step of a frame before): Aria's state 10
     * takes no key (no walk, turn, jump, crouch, swing or throw: measured) and stands him up from a crouch; this frame
     * still moves by the velocity stored before, as Aria (one more step on the frame after R while walking, measured),
     * and stores none (below). */
    cato = *(volatile u8 *)0x03006700;      /* souls.c struct Breath +0 */
    if (cato) {
        in = 0;
        nw = 0;
        if (S.move == 1)
            S.move = 0;
    }

    /* Elevator: Fusion starts a ride from the standing pose on a newly pressed UP or DOWN over an elevator block
     * (mf SamusStanding). Soma hands the body to Samus's own code for the ride: her standing handler sees the
     * same input this frame and returns SPOSE_USING_ELEVATOR. */
    if (S.grounded && !S.knock && !locked && (nw & (KEY_UP | KEY_DOWN))) {
        u32 mv = (u32)sa_ClipdataCheckCurrentAffectingAtPosition((u16)((y >> 8) + 4), (u16)(x >> 8)) >> 16;
        if ((mv == 1 && (nw & KEY_DOWN)) || (mv == 2 && (nw & KEY_UP))) {
            S.ride = 1;
            S.rides++;
            S.move = 0;
            carried_begin();
            d->pose = SPOSE_STANDING;
            d->standingStatus = STANDING_GROUND;
            return carried_update();
        }
    }

    /* soma-fix: frozen (a Fusion freeze request): no input, no swing, gravity only, for Fusion's own 80 frames. */
    if (S.frozen) {
        S.frozen--;
        in = 0;
        nw = 0;
        { extern void soma_chg_drop(void); soma_chg_drop(); }  /* lane C (charge.c): Fusion's frozen pose, no charge */
        S.move = 0;
        BDC.flag = 0;               /* m8-soma-engine-r3 1 */
        W.t = 0;
        sc_cancel();
        locked = 0;
    }

    pan_was = PAN.dash;             /* m8 38: a dash that begins this frame plays its sound */
    PAN.dash = 0;                   /* m8 30: set again below by an ordinary frame that dashes */
    {
        /* m8 29: the Giant Bat. A hit or a freeze ends the flight (ASSUMED: Aria's own test, the player flags
         * 0x010001A0 in SkillGiantBatUse, was not decoded); however it ended, he is himself again where it was. */
        u32 bat = sc_bat();
#ifndef SOMA_MUT_DK_BAT_NONE        /* the soma-souls-dk check's breakage: the hard landing ends the bat, as before */
        if (bat && S.knock && S.kk == 5) {      /* (souls.c KK_KICK_LAND: the kick's hard landing) */
            /* Round 6's batch (m8-soma-engine-r6.md 9; the lead, 2026-11-21: "using giant bat should instantly cancel
             * any end-lag from a hard fall"). Aria, measured (tools/spikes/soma-mode/dive_land.py BAT=1): R on any
             * frame of the kick's hard landing after its landing frame starts the bat at once (state 4 to 8 on the
             * press frame; R on the landing frame itself is lost). Here R starts the bat (combat.c) and the landing's
             * count ends with it, so that it does not end the bat as a hit would. */
            S.knock = 0;
            S.vx = 0;
            E6.batCuts++;
        }
#endif
        if (bat && (S.knock || S.frozen
#ifndef SOMA_MUT_WET_SOULS      /* the soma-fixes-1118 check's breakage: the bat flies in water, as before */
                    || (liquid((y >> 8) - WET_DY, x >> 8)   /* the lead, 2026-11-19: "Bat shouldn't work underwater" */
#ifndef SOMA_MUT_BAT_WET_SKULA      /* the soma-water check's breakage: no bat in water even with Skula, as before */
                        && WT.yellow != YELLOW_SKULA    /* round 6's batch: "Giant Bat doesn't work underwater even
                                                         * with skula equipped - it should" (m8-soma-engine-r6.md 13) */
#endif
                        )
#endif
                    )) {
            sc_bat_end();
            bat = 0;
        }
        if (!bat && BAT.phase) {        /* ended from outside (a hit, a hand-over, the soul unequipped) */
            if (BAT.phase != 3)
                bat_fit(&y, x >> 8);
            BAT.phase = 0;
            BAT.ends++;
        }
        if (bat) {
            { extern void soma_chg_drop(void); soma_chg_drop(); }  /* lane C (charge.c): a bat swings nothing */
            bat_frame(&x, &y, in, bat);
#ifndef SOMA_MUT_EGG_LAG            /* the soma-bat-egg check's breakage: the souls see his place of the frame before */
            /* The final playtest notes (m8-soma-souls.md 52): while he is the bat his souls step from his place of
             * this frame, as Aria's soul entities update after him (measured, tools/spikes/soma-souls/bat_egg.py: a
             * Bat thrown from the flight stands at his whole pixel after the frame's move, the Blue Crow circles his
             * place of the same frame). The bat is all that moves him here, so his place is final. */
            S.x = x;
            S.y = y;
#endif
            /* The final playtest notes (the lead, 2026-11-21: "Implement the Giant Bat form easter egg abilities"):
             * B newly pressed while he flies (Aria's state 8 with +0x0B 1: from the change's first frame to the R that
             * ends it; not while he changes back) throws the red soul as UP+B would, with no pose, when Aria's set is
             * equipped (combat.c sc_bat_throw); otherwise B does nothing, as before. */
            if ((nw & KEY_B) && bat == 1) {
                extern u32 sc_bat_throw(void);
                sc_bat_throw();
            }
            swing_step();
            sc_souls_step();
            S.attack = W.t;
            goto placed;
        }
    }

    /* m8 42: held against the ceiling after the Hippogryph met it (Aria's state 6); a hit or a freeze ends it. */
    if (FT.bonk && (S.knock || S.frozen))
        FT.bonk = 0;
    if (FT.bonk == 1) {
        FT.bonk = 0;                /* the first frame he falls again: Aria shows 36 once more, then 12 */
        MV.hippo = 2;
    }
    if (FT.bonk) {
        FT.bonk--;
        S.vx = 0;
        S.vy = 0;
        swing_step();
        sc_souls_step();
        S.attack = W.t;
        goto placed;
    }

    {
        /* Lane C, round 6 (charge.c, docs/design/m13-charged-swing.md): the charge, every frame he moves himself from
         * here (on a ladder, in a knockback, a slide, a back-dash, a swing, standing, in the air, crouched). A full
         * charge let go is a press of B for this frame's attack tests (CHG_GO: whatever else is held). Keys withheld
         * this frame (a pause's first frame, Catoblepas's breath, the Omega's hold) neither count nor let go. */
        extern u32 soma_chg_frame(u32 in, u32 nw, u32 keys);
        extern void soma_chg_drop(void);
        if (S.dying)
            soma_chg_drop();
        else if (soma_chg_frame(in, nw, in == sa_gButtonInput))
            nw |= KEY_B;
    }

#ifndef SOMA_MUT_NO_LADDER        /* the soma-ladder check's deliberate breakage: no ladders */
#ifndef SOMA_MUT_LEDGE_RUMBLE_OLD   /* soma-ledge-rumble's breakage: the shake leaves him hanging, as before */
    /* Lane B, round 6's batch (m8-soma-bosses.md 12.1; the lead, 2026-11-21: "When Arachnus rolls into the wall, the
     * rumble should knock Soma off the ledge grab"). Samus's SamusHangingOnLedge (mf samus.c, read) first asks Fusion's
     * horizontal screen shake: half a second or more left (gScreenShakeX.timer >= 30) and she lets go (her mid-air
     * request). Arachnus's bonk starts one of 40 (mf arachnus.c ArachnusRolling: ScreenShakeStartHorizontal(40, 0x81)),
     * and so do a power bomb's (120) and a super missile's explosion (40). Measured with Samus in Arachnus's arena:
     * hanging in the notch of its left wall, Arachnus rolls (it rolls at a hero hanging on a ledge) and bonks; she lets
     * go the frame after and falls. His the same, before his attack on the ledge (lad_attack) could keep him there. */
    if (LAD.kind == LAD_LEDGE && soma_f_screen_shake_x >= LEDGE_SHAKE) {
        lad_let(8);
        B6.rumbleLets++;
    }
#endif
    /* m8: on a ladder his frame is the ladder's (ladder_frame); the attack state and the thrown souls run on. */
    if (LAD.kind && !S.knock && !S.frozen) {
#ifndef SOMA_MUT_LADDER_NO_ATTACK   /* the soma-ladder check's breakage (part B): B does nothing on a ladder, as before */
        if (!lad_attack(in, nw))
#endif
            ladder_frame(&x, &y, in, nw);
        swing_step();
        sc_souls_step();
        S.attack = W.t;
        goto placed;
    }
    LAD.kind = 0;
#endif

    PROF_MARK(2);
    /* Horizontal intent. */
    if (S.knock) {
        S.move = 0;
        MV.trail = 0;               /* m5: a hit ends a back-dash or Hippogryph, and its afterimages */
        BDC.flag = 0;               /* m8-soma-engine-r3 1: and Aria's back-dash flag */
        MV.hippo = 0;
        sc_fr(0);
        sc_cancel();            /* stage 4: a hit ends the attack state */
        if (S.knock == KNOCK_START) {
            /* m5: the frame after a hit in mid-air (Aria's order: this frame still moves by the velocity stored
             * before). Away from the enemy: backwards against his facing for AIR_BACK, forwards for AIR_FWD. */
            s32 v = (d->direction & KEY_RIGHT) ? KNOCK_VX : -KNOCK_VX;
            S.vx = S.kk == KK_AIR_BACK ? -v : v;
            S.vy = KNOCK_VY;
            S.knock = KNOCK_AIR;
            MV.ay = AY_GROUND;          /* m5: Aria's knockback starts its second acceleration at -1/16 (measured) */
            omega_throw_begin(d);       /* lane B, third batch (m8-soma-bosses.md 13.1): the Omega's swipe, her speeds */
        } else if (S.knock != KNOCK_AIR) {
            S.knock--;
            if (S.kk == KK_FLINCH)
                S.vx = rest(S.vx, SOMA_FLINCH_DEC);    /* m5: on the ground the walk runs out (numbers.h) */
        }
        if (S.knock == KNOCK_AIR && (nw & KEY_A)) {
            /* Lane O2 (m8-soma-souls.md 8): Zombie Officer. A newly pressed in the air knockback ends it, as Aria's
             * knockback state does (souls.c): vertical speed and its second acceleration 0, this frame's knockback
             * slowing, the jump's sound; this frame's A is spent (no double jump on it). */
            extern u32 souls_zombie_officer(void);
            extern void soma_snd(u32 ev);
            if (souls_zombie_officer()) {
                S.knock = 0;
                S.vy = 0;
                MV.ay = 0;
                S.vx = rest(S.vx, SOMA_KNOCK_AIR_DEC);
                nw &= (u16)~KEY_A;
                DK_MAY = 1;             /* Aria's recovery sets flag bit 2 (|= 6): the dive kick is allowed after it */
                soma_snd(1);            /* his jump's sound: Aria's 0xB9 (sound.c SONG_JUMP) */
            }
        }
    } else if (DK_ON) {
        /* Lane O2 (souls.c, m8-soma-souls.md 10): the dive kick, as Aria's state 7: no control, no attack, no jump.
         * Round 5 (m8-soma-souls.md 18): the same byte is 2 while Final Guard guards and 3 while Medusa Head holds him
         * in mid-air (no control either; souls_dk_frame keeps him still), so that an ordinary frame tests nothing more */
        souls_dk_frame();
        nw &= (u16)~(KEY_A | KEY_B | KEY_L);
#ifndef SC_MUT_WALK_ON      /* the soma-combat check's deliberate breakage: he keeps walking through a swing (the old fault) */
    } else if (locked && sc_ground_lock()) {
        /* stage 4: the attack state on the ground. Aria does not continue the walk: the stored velocity slides to rest
         * (0.25 px/frame less each frame), and nothing else is taken: no turn, jump, crouch or stand. m8-soma-engine-r3
         * 1: except L, which ends a swing (not a throw, not a crouched swing) and starts a back-dash, as Aria's attack
         * state does (bd_cancel). */
        if (!bd_cancel(in, nw)) {
            extern u32 souls_dead_warrior(void);
            if (BODY.kind && !S.grounded && (in & (KEY_LEFT | KEY_RIGHT)))
                S.vx = (in & KEY_RIGHT) ? WALK : -WALK;     /* Lane O5: Aria's state 2 in the air (his facing kept) */
            else {
                if (BODY.lunge && *(volatile u8 *)0x03006204 == BODY.lunge) {
                    /* Lane O5: Balore's lunge as his pose reaches its entry 3 (combat.c Cmb +4, the attack clock) */
                    S.vx = (d->direction & KEY_RIGHT) ? BODY_LUNGE_V : -BODY_LUNGE_V;
                    BODY.lunge = 0;
                    BODY.lunges++;
                    soma_snd_soul(SND_BODY_LUNGE, 0);
                }
                S.vx = sc_slow(S.vx);
            }
            /* Lane O2 (souls.c, m8-soma-souls.md 15): Dead Warrior: UP+B in a ground swing throws the red soul now
             * (Lane O5: after the frame's slide, so that a body soul's speed set by the throw is its own this frame) */
            if ((nw & KEY_B) && (in & KEY_UP) && !CHG_GO && souls_dead_warrior()) {
                W.t = 0;                    /* the blade, its box and the gun's shot go this frame (swing_step) */
                S.attack = 0;
            }
            sc_fr(1);
        }
#endif
    } else if (S.move == 2 && (HOP_ON || hop_wanted(nw, 0))) {     /* the Buer hop (above, at HOP_ON) */
        sc_fr(0);
        if (!HOP_ON)
            hop_begin(in, d);
        S.vx = (in & KEY_RIGHT) ? HOP_VX : (in & KEY_LEFT) ? -HOP_VX : 0;
        if (S.vx)
            d->direction = S.vx > 0 ? KEY_RIGHT : KEY_LEFT;
        if (!S.grounded)
            HOP_AIR = 1;
        else if (HOP_AIR) {                         /* landed: crouched where a ceiling keeps him down or DOWN held */
            S.move = ((in & KEY_DOWN) || row_solid(x >> 8, (y >> 8) - HEIGHT)) ? 1 : 0;
            S.vx = 0;
            AIR_SLIDE = 0;
            HOP_ON = 0;
        }
    } else if (S.move == 2) {                       /* slide: Aria's slowing speed, then crouched */
        sc_fr(0);
#ifdef SOMA_MUT_OLD_MOVES   /* the soma-moves check's deliberate breakage: the moves as they were before m5 */
        S.vx = (d->direction & KEY_RIGHT) ? SLIDE_V : -SLIDE_V;
        if (S.moveT > 17)
            S.moveT = 17;
#else
        S.vx = (d->direction & KEY_RIGHT) ? S.bdv : -S.bdv;
        S.bdv = S.bdv > SLIDE_DEC ? S.bdv - SLIDE_DEC : 0;
#endif
#if !defined(SOMA_MUT_SLIDE_GAP_THROW_NONE) && !defined(SC_MUT_MISSILE)
        /* Lane PB, batch 15 (m15-playtest-station.md 11; the lead, 2026-11-26: Mandragora failed while crouched in
         * "Sector 2 behind the power bomb block in the big main upper room"). There (Sector 2 room 0, the one-block
         * tunnel from its right door over the Power Bomb block) he moves by sliding, and a slide lasts its 33 frames
         * even after the tunnel's end has stopped it (Aria: nothing cancels it), so UP+B while he lay at the end
         * looking still did nothing. Now a new UP+B on the ground under a one-block ceiling, with Mandragora or Bomber
         * Armor equipped, ends the slide (crouched, still) and is the crouch's UP+B: the soul thrown from the crouch,
         * or the crouched swing where it is refused. Any other soul, and in the open, the slide goes on as Aria's. */
        if ((nw & KEY_B) && (in & KEY_UP) && !CHG_GO && !locked && !sc_busy() && S.grounded && !AIR_SLIDE
            && row_solid(x >> 8, (y >> 8) - HEIGHT)) {
            extern u32 sc_crouch_soul(void);
            extern u32 sc_crouch_throw(void);
            if (sc_crouch_soul()) {
                S.move = 1;
                S.moveT = 0;
                S.vx = 0;
                S.bdv = 0;
                if (sc_crouch_throw() == 1)
                    E6.gapThrows++;
                else
                    swing_start(2);
            }
        }
        if (S.move == 2 && (--S.moveT == 0 || (!S.grounded && !AIR_SLIDE))) {
#else
        if (--S.moveT == 0 || (!S.grounded && !AIR_SLIDE)) {
#endif
            /* m5: he ends crouched with DOWN held, else stands up at once (Aria: 31, then 10, not a crouch frame
             * between), unless a ceiling keeps him down (a one-block passage). */
            S.move = ((in & KEY_DOWN) || row_solid(x >> 8, (y >> 8) - HEIGHT)) ? 1 : 0;
            S.vx = 0;
            AIR_SLIDE = 0;
        }
    } else if (S.move == 3) {                       /* back-dash: away from the facing, slowing down */
        sc_fr(0);
        S.vx = (d->direction & KEY_RIGHT) ? -S.bdv : S.bdv;
#ifdef SOMA_MUT_OLD_MOVES
        S.bdv -= 159;
        if (--S.moveT <= 5 || S.bdv <= 0) {
            S.move = 0;
            S.vx = 0;
            MV.trail = 0;
            BDC.flag = 0;
        }
#else
        S.bdv = S.bdv > BD_DEC ? S.bdv - BD_DEC : 0;
        if ((nw & KEY_A) && S.grounded) {
            /* m5: A cancels it into a jump on the frame pressed, keeping the back-dash's speed, which then runs out
             * at 0.25 px/frame in the air (the ordinary slide to rest: this frame counts as an ordinary one). */
            S.vy = JUMP_VY;
            S.djUsed = 0;
            S.move = 0;
            S.moveT = 0;
            MV.trail = 0;
            MV.ay = 0;
            BDC.flag = 0;           /* m8-soma-engine-r3 1 */
            sc_fr(1);
            { extern void soma_snd(u32 ev); soma_snd(1); }
#ifndef SOMA_MUT_BDC_NONE           /* the soma-bdcancel check's breakage: B does nothing during a back-dash, as before */
        } else if ((nw & KEY_B) && S.grounded && !sc_busy()) {
            /* m8-soma-engine-r3 1: B (UP+B) on any frame of a back-dash starts the swing (the throw) now, with the speed
             * this frame already has, which then slides to rest under it (the attack state's 0.25 px a frame). Aria's
             * flag stays to the swing's end unless the back-dash is ending (measured: B on its frame 25 keeps it, on
             * frame 26, the last of its animation, not; S.moveT is 28 - k on its frame k before the count below). */
            BDC.flag = (u8)(S.moveT > 2);
            if (!BDC.flag)
                MV.trail = 0;
            S.move = 0;
            S.moveT = 0;
            BDC.outs++;
            bd_attack(in);
#endif
        } else {
            /* m8-soma-engine-r3 5: its last two frames (26 and 27; Aria's flag is clear from 26) are Aria's standing
             * path already: UP held through a back-dash shows the pose from its frame 30, as measured */
            if (S.moveT <= 2 && S.grounded && !(in & (KEY_LEFT | KEY_RIGHT)))
                up_step(in, 0);
            if (--S.moveT == 0) {
                S.move = 0;
                S.vx = 0;
                MV.trail = 0;
                BDC.flag = 0;       /* m8-soma-engine-r3 1: the back-dash's end clears Aria's flag */
            }
        }
#endif
    } else {
        /* stage 4: letting go of the direction slides to rest as in Aria (0.25 px/frame less each frame; measured on
         * the ground and in the air) when the frame before was an ordinary or attack frame; after a knockback, slide
         * or back-dash the old rule (rest at once) stands. In the air during an attack he keeps his motion and his
         * facing (locked): the direction held still moves him. */
        s32 was = S.vx;
        u32 slide = sc_fr(1);
        u32 rose = 0;               /* m8-soma-engine-r3 5: he rises from a crouch this frame */
        S.vx = 0;
        if (locked) {
            if (in & KEY_RIGHT) S.vx = WALK;
            else if (in & KEY_LEFT) S.vx = -WALK;
#ifdef SC_MUT_WALK_ON
            if (S.vx) d->direction = S.vx > 0 ? KEY_RIGHT : KEY_LEFT;
#endif
        } else if (S.move == 1) {                   /* crouched: stand up when DOWN is let go and there is room */
            if (!(in & KEY_DOWN) && !row_solid(x >> 8, (y >> 8) - HEIGHT)) {
                S.move = 0;
                rose = 1;
            }
        } else if ((in & KEY_DOWN) && S.grounded) {
            S.move = 1;
        }
        /* m8-soma-engine-r3 5: Aria's standing path counts UP (struct Up) before its jump and its throw are taken */
        if (!locked && S.grounded && S.move == 0 && !(in & (KEY_LEFT | KEY_RIGHT)))
            up_step(in, rose);
        if (locked) {
            if (!S.grounded)
                air_ctl(in);
        } else if (S.move == 1) {
            if (in & KEY_RIGHT) d->direction = KEY_RIGHT;
            else if (in & KEY_LEFT) d->direction = KEY_LEFT;
            if ((nw & KEY_A) && S.grounded && ((S.abil & 2) || passage_stuck(x, y))) {   /* DOWN+A: slide, also
                                                                    * chained from a crouch; stuck in a passage (X2) */
                AIR_SLIDE = 0;
                S.move = 2;
                S.moveT = SLIDE_T;
                S.bdv = SLIDE_V - SLIDE_DEC;
                S.vx = (d->direction & KEY_RIGHT) ? SLIDE_V : -SLIDE_V;
                { extern void soma_snd(u32 ev); soma_snd(SOMA_SND_SLIDE); }
            } else if (hop_wanted(nw, 1)) {
                hop_begin(in, d);
            }
        } else {
            s32 wv = sc_panther() ? DASH : WALK;     /* m8 30: Black Panther's dash */
            if (in & KEY_RIGHT) { S.vx = wv; d->direction = KEY_RIGHT; }
            else if (in & KEY_LEFT) { S.vx = -wv; d->direction = KEY_LEFT; }
            if (S.vx && wv == DASH && sc_panther())
                dash = 1;
#ifndef SOMA_MUT_OLD_MOVES
            if ((nw & KEY_L) && (S.abil & 0x10) && !MV.hippoUsed && (!S.grounded || (in & KEY_UP))
#ifndef SOMA_MUT_HIPPO_WET          /* the soma-water check's breakage: the Hippogryph rises in water, as before */
                /* round 6's batch (m8-soma-engine-r6.md 12; the lead, 2026-11-21: "You shouldn't be able to hippogryph
                 * underwater without Skula equipped"): not with his lower probe in a liquid, unless Skula is worn */
                && !(WT.wet && WT.yellow != YELLOW_SKULA)
#endif
                ) {
                /* m5: Hippogryph (ability soul 4, from his record): L in the air, or UP+L on the ground (Aria's own
                 * test, cvaos sub_08032AB8(4) in the player code). */
                S.vy = HIPPO_VY;
                MV.hippo = HIPPO_T + 1;         /* counted down from this frame on: 45 frames of 36 */
                MV.hippoUsed = 1;
#ifndef SOMA_MUT_HIPPO_OLD          /* the soma-hippo check's breakage: the Hippogryph as before m8 42 */
                S.djUsed = 0;                   /* m8 42: the double jump comes back (Aria's mask 0xFFEFFBFB) */
                DK_MAY = 0;                     /* Lane O2: that mask clears bit 2 too: no dive kick until a double jump */
                MV.ay = 0;                      /* m8 42: Aria sets its second acceleration (+0x54) to 0, read */
#endif
                MV.trail = 2;
                MV.tframe = 0;
                { extern void soma_snd(u32 ev); soma_snd(SOMA_SND_HIPPO); }
            } else
#endif
            if (S.grounded && bd_wanted(in, nw)) {
                /* this frame moves at the peak; the next one is already slower. m8-soma-engine-r3 1: Aria's own test
                 * (bd_wanted): UP+L without the Hippogryph is not a back-dash, as before it was */
                bd_begin(BD_V, BD_V - BD_DEC);
                bd_now = 1;
            } else if ((nw & KEY_A) && S.grounded) {
                S.vy = JUMP_VY;
                S.djUsed = 0;
                MV.ay = 0;                  /* m5: Aria's second acceleration is 0 at a jump */
                { extern void soma_snd(u32 ev); soma_snd(1); }   /* m4 sound (sound.c): his jump */
#if SOMA_OWN_MOVES && !defined(SOMA_MUT_NO_AIR_SLIDE)  /* the soma-mode check's breakage: no mid-air slide */
            } else if ((nw & KEY_A) && (in & KEY_DOWN) && !S.grounded && (S.abil & 2)
                       && air_opening(x, y, (d->direction & KEY_RIGHT) != 0)) {
                /* m8 (the lead, 2026-11-17: the raised one-block holes, m8-soma-mode.md 4.1 idea A): DOWN+A in the air
                 * with the slide's soul is his slide begun in the air: its body (one block high), its speed and
                 * sound, its length; it runs on in the air and lands as a slide, so at a jump's height he goes into a
                 * hole whose mouth is open above (Samus's mid-air morph does that for her). Round 6's batch (the
                 * lead, 2026-11-21, "Context slide"; m8-soma-engine-r6.md 10): only before a one-tile opening right
                 * ahead at his height (air_opening), its only use; everywhere else DOWN+A is the dive kick (below). */
                S.move = 2;
                S.moveT = SLIDE_T;
                S.bdv = SLIDE_V - SLIDE_DEC;
                S.vx = (d->direction & KEY_RIGHT) ? SLIDE_V : -SLIDE_V;
                AIR_SLIDE = 1;
                AIR_SLIDES++;
                E6.ctxSlides++;
                { extern void soma_snd(u32 ev); soma_snd(SOMA_SND_SLIDE); }
#endif
            } else if ((nw & KEY_A) && (in & KEY_DOWN) && !S.grounded && souls_dk_try(in, &d->direction)) {
                /* Lane O2 (souls.c, m8-soma-souls.md 10): the dive kick (Kicker Skeleton switched on). Round 6's batch:
                 * wherever DOWN+A is not the air slide, after any jump and after a rebound (souls_dk_try) */
            } else if ((nw & KEY_A) && !S.grounded && (S.abil & 4) && !S.djUsed) {
                S.vy = DJ_VY;
                S.djUsed = 1;
                DK_MAY = 1;                 /* Lane O2: the dive kick from here on (Aria's sub_080190E0 sets bit 2) */
                MV.ay = 0;                  /* m5: as at a jump (ASSUMED; the double jump's top fits it) */
#ifndef SOMA_MUT_HIPPO_OLD
                MV.hippoUsed = 0;           /* m8 42: and the Hippogryph comes back (cvaos sub_080190E0) */
#endif
            }
            if (!S.grounded || S.vy < 0)
                air_ctl(in);
        }
        if (S.vx == 0 && slide && S.move != 2)
            S.vx = sc_slow(was);
        if (cato)
            S.vx = 0;                   /* m8 61: breathing, he does not slide to rest: he stops (Aria, measured) */
        /* stage 4: B swings standing, in the air or crouched (the stance picks Aria's animation); UP+B throws the red
         * soul of his record, or swings when Aria would (m8 45). Not while an attack state runs. */
#ifndef SOMA_MUT_BDC_NONE
        if (bd_now && (nw & KEY_B) && !locked && !sc_busy()) {
            /* m8-soma-engine-r3 1: B with L on the same frame: Aria swings, keeping the back-dash's first speed, which
             * slides to rest under the swing; its flag (and afterimages) last to the swing's end */
            S.move = 0;
            S.moveT = 0;
            BDC.outs++;
        }
#endif
        if ((nw & KEY_B) && !locked && !sc_busy() && S.move <= 1) {
            u32 ground = S.grounded && S.vy >= 0;
            if ((in & KEY_UP) && !CHG_GO) {
#ifdef SC_MUT_MISSILE      /* the check's deliberate breakage: the old thrown soul, Fusion's missile for 5 MP */
                if (S.mp >= 5) {
                    S.mp -= 5;
                    sa_gSamusData.armCannonDirection = ACD_FORWARD;
                    sa_ProjectileInit(PROJ_TYPE_NORMAL_MISSILE, (u16)((y >> 8) - 20 * 4),
                                      (u16)((x >> 8) + ((d->direction & KEY_RIGHT) ? 12 * 4 : -12 * 4)), 0);
                }
#else
                if (S.move == 1) {
#ifdef SOMA_MUT_CROUCH_THROW         /* the soma-mandragora check's breakage: any red soul thrown from the crouch */
                    if (sc_soul_throw(1) == 2)
                        swing_start(2);
#elif !defined(SOMA_MUT_CROUCH_UPB_NONE)    /* its other breakage: nothing, as before round 6 */
                    /* Round 6 (m8-soma-engine-r6.md 2 and 11). Still crouched here with UP held: a ceiling one tile over
                     * the floor keeps him down (a one-tile gap: the crouch branch above stood him up otherwise, and
                     * UP+B then throws standing, as Aria); UP and DOWN together are no input (the lead, 2026-11-21:
                     * "UP + Down is impossible, so never consider that a valid input"), so DOWN is not looked at here.
                     * Aria throws no red soul from a crouch (its throw test needs the crouch flag clear, cvaos
                     * 0x0801C298; all 55 measured, tools/spikes/soma-mode/crouch_throw_all.py): B is the crouched
                     * swing, except Mandragora in the gap, thrown from the crouch (the lead, 2026-11-21: "this ability
                     * is specific to when Soma is stuck in 1 tile tall gaps"; combat.c sc_crouch_throw). */
                    extern u32 sc_crouch_throw(void);
                    if (!row_solid(x >> 8, (y >> 8) - HEIGHT) || sc_crouch_throw() != 1)
                        swing_start(2);
                    else
                        E6.gapThrows++;
#endif
                } else if (sc_soul_throw(ground) == 2) {
#ifndef SOMA_MUT_UPB_NONE   /* the soma-faults check's breakage: UP+B that throws nothing does nothing, as before */
                    /* m8 45: Aria swings the weapon when the throw is refused (no red soul, no MP, too many out) */
                    FT.noRed++;
                    swing_start(!ground ? 1 : 0);
#endif
                }
#endif
            } else {
                swing_start(!ground ? 1 : S.move == 1 ? 2 : 0);
            }
        }
    }
    PROF_SWING();
    PROF_SOULS();
    S.attack = W.t;
    PAN.dash = (u8)dash;
    if (dash && !pan_was) { extern void soma_snd(u32 ev); soma_snd(8); }  /* m8 38: Aria's 0x9A as his dash begins */
    if (dash) {
        PAN.fast = 1;
        PAN.frames++;
    } else if ((in & (KEY_LEFT | KEY_RIGHT)) || (S.vx < WALK && S.vx > -WALK)) {
        PAN.fast = 0;                   /* a walk, or slower than one: the run-out's 25 plays to its end */
    }

    PROF_MARK(3);
    /* Horizontal move, then the side probes. stage 4: the move is by the velocity the frame before stored (pv), as
     * Aria moves (measured: the first frame of a walk sets the velocity and moves nothing); the velocity stored now
     * is put to rest when a wall is right ahead of it, so that walking into a wall reads as standing, as before. */
    {
        s32 low = S.grounded ? STEP : 4, k;
        nx = x + pv;
#if !defined(SOMA_MUT_WATER_NONE) && !defined(SOMA_MUT_WATER_FAST)
        /* Round 4 (the lead, 2026-11-18: "Soma doesn't seem to slow down in water"; 2026-11-19: "Fix water slowdown";
         * m8-soma-engine-r4.md 7). Aria's rule with Skula (m8 32: the walk as on land, only the sinking slowed) left his
         * walk in water his walk on land. **Reading:** his body in a liquid without Skula (his lower probe, as at the
         * last ordinary frame) moves across at half his speed, as Fusion's water halves Samus's without the Gravity
         * Suit (mf SamusUpdatePhysics: xVelocityCap, xAcceleration and the mid-air caps halved, read); the sinking stays
         * Aria's; with Skula nothing changes. The stored speed is his own (Aria's figures); only the move is halved. */
        if (WT.wet && WT.yellow != YELLOW_SKULA)
            nx = x + (pv >> 1);
#endif
#ifndef SOMA_MUT_NM_GRAVITY_NONE
        if (NM_GRAVITY && nx == x + pv)     /* Nightmare's gravity: half, once (not again in a liquid; NM_GRAVITY) */
            nx = x + (pv >> 1);
#endif
        if (dash) {
            /* m8 30: what his dashing body meets this frame breaks first, so the dash runs on through it (Fusion
             * breaks her blocks at her moved body's edges before her collision pushes her out) */
            /* the lead, 2026-11-19: "Panther isn't consistently breaking speed booster blocks". The probe is a
             * frame's dash ahead of his edge: the look-ahead below puts his speed to rest when the next frame's move
             * meets a wall, so a probe only 1 px past the edge stopped short of a block 1-4 px ahead and never broke
             * it (measured, tools/spikes/soma-mode/notes_1119.py: Main Deck room 8, a column 3 blocks ahead). */
#ifndef SOMA_MUT_PANTHER_SHORT      /* the soma-fixes-1118 check's breakage: the probe 1 px past his edge, as before */
            s32 ahead = HALF_W + 4 + (DASH >> 8);
#else
            s32 ahead = HALF_W + 4;
#endif
            s32 xs = (nx >> 8) + ((d->direction & KEY_RIGHT) ? ahead : -ahead);
            sc_panther_blocks(nx >> 8, y >> 8, H, xs, S.vy < 0, S.grounded);
        }
        {   /* Lane R, round 6's playtest batch (combat.c sc_ghost_side; the lead, 2026-11-21: "Giant Ghost also isn't
             * reliably breaking blocks on contact"): while the ghost is out, the Screw Attack's action a frame's move
             * ahead of his edge (the frame's new speed, before the look-ahead below can put it to rest), so a block the
             * look-ahead stops him short of breaks */
            extern u32 sc_ghost_out(void);
            extern void sc_ghost_side(s32 xs, s32 y, s32 h);
            s32 v = S.vx ? S.vx : pv;
            if (v && sc_ghost_out()) {
                s32 ahead = HALF_W + 4 + ((v < 0 ? -v : v) >> 8);
                sc_ghost_side((nx >> 8) + (v > 0 ? ahead : -ahead), y >> 8, H);
            }
        }
        if (S.move == 2 && !HOP_ON && pv) {
            /* Round 5 (the lead, 2026-11-20: "Make slide break beam-breakable blocks"; m8-soma-engine-r5.md 10): the
             * beam blocks a frame's slide ahead of his edge break first, so the slide runs on through them (as the
             * dash's speed blocks, above) */
            extern void sc_slide_blocks(s32 xs, s32 y, s32 h);
            s32 ahead = HALF_W + 4 + ((pv < 0 ? -pv : pv) >> 8);
            sc_slide_blocks((nx >> 8) + (pv > 0 ? ahead : -ahead), y >> 8, LOW_H);
        }
        if (pv > 0) {
            edge = (nx >> 8) + HALF_W;
            if (wall_at(edge, y >> 8, low)) {
                nx = (((edge >> 6) << 6) - HALF_W - 1) << 8;
                if (S.vx > 0)
                    S.vx = 0;
            }
        } else if (pv < 0) {
            edge = (nx >> 8) - HALF_W;
            if (wall_at(edge, y >> 8, low)) {
                nx = ((((edge >> 6) + 1) << 6) + HALF_W) << 8;
                if (S.vx < 0)
                    S.vx = 0;
            }
        }
        if (S.vx > 0 && wall_at(((nx + S.vx) >> 8) + HALF_W, y >> 8, low))
            S.vx = 0;
        else if (S.vx < 0 && wall_at(((nx + S.vx) >> 8) - HALF_W, y >> 8, low))
            S.vx = 0;
        x = nx;
        /* Walking into a slope or a low step: lift the feet out of it (at most the step height). */
        if (S.grounded && row_solid(x >> 8, y >> 8)) {
            for (k = 1; k <= STEP; k++)
                if (!row_solid(x >> 8, (y >> 8) - k))
                    break;
            y -= k << 8;
        }
    }

    PROF_MARK(4);
    /* Vertical: gravity, then floor or ceiling. y is the lowest air sub-pixel row of the feet; the floor is y + 1. */
    {
        s32 was = S.grounded, k, f;
        u32 was_surf = WT.surf;         /* round 6's batch: he stood on Undine's surface last frame */
        WT.surf = 0;
        if (BODY.pend && --BODY.pend == 0 && BODY.kind == 1) {
            S.vy = BODY_POUNCE_VY;      /* Lane O5: the Weretiger's pounce, moving from the frame after the press */
            MV.ay = AY_GROUND;          /* (Aria's UseSoul: +0x54 = -0x1000) */
        }
        if (!S.onSprite || S.vy < 0) {
#ifdef SOMA_MUT_OLD_FALL
            S.vy += GRAVITY;
#else
            s32 v0;
            u32 wet, sub, skula = WT.yellow == YELLOW_SKULA;
            /* m8 32: water, as Aria moves him in it with Skula (above): his probes where this frame's fall starts */
            wet = liquid((y >> 8) - WET_DY, (x >> 8) - WET_DX) || liquid((y >> 8) - WET_DY, (x >> 8) + WET_DX);
            sub = liquid((y >> 8) - SUB_DY, x >> 8);
#ifdef SOMA_MUT_WATER_NONE          /* the soma-water check's breakage: water does nothing to him */
            skula = 1;
#endif
            if (!skula && wet && !WT.wet && S.vy > 0) {
                S.vy >>= 2;                                 /* a fall entering the water: a quarter */
                MV.ay = 0;
                WT.entries++;
            }
            WT.wet = (u8)wet;
            WT.sub = (u8)sub;
            if (fl && S.vy > FLOAT_LIFT) {
                S.vy -= FLOAT_LIFT;                         /* m8 31: Flying Armor, before the gravity (Aria's) */
            } else if (!skula && sub && S.vy > WATER_LIFT) {
                S.vy -= WATER_LIFT;                         /* m8 32: under water, the same rule (one, not both) */
                WT.sinks++;
            }
            v0 = S.vy;
            S.vy += v0 < 128 ? GRAVITY : GRAVITY_FALL;     /* m5: Aria's fall (above) */
            if (v0 > -256) {
                s32 a = MV.ay;
                S.vy += a;
                MV.ay = (s16)(a + AY_STEP > AY_MAX ? AY_MAX : a + AY_STEP);
            }
#ifndef SOMA_MUT_NM_GRAVITY_NONE
            if (NM_GRAVITY)
                S.vy = v0 + (S.vy - v0) * 2 / 3;            /* Nightmare's gravity: the frame's change at 2/3 (above) */
#endif
#endif
        }
        if (S.vy > FALL_MAX && (!DK_ON || S.vy > DK_VMAX))  /* Lane O2: Aria's kick passes 6 px/f (souls.c) */
            S.vy = DK_ON ? DK_VMAX : FALL_MAX;
        ny = y + S.vy;
#ifndef SOMA_MUT_NM_GRAVITY_NONE
        if (NM_GRAVITY && !MV.hippo)                        /* and the move at most NM_VCAP either way (above) */
            ny = y + (S.vy > NM_VCAP ? NM_VCAP : S.vy < -NM_VCAP ? -NM_VCAP : S.vy);
#endif
        S.grounded = 0;
        if (S.onSprite && S.vy >= 0 && !row_solid(x >> 8, (y >> 8) + 1)) {
            ny = y;                             /* stays on the sprite; Fusion re-checks contact this frame */
            if (!was)
                E6.landVy = S.vy;               /* round 6's batch: the speed he met it with (souls.c) */
            S.vy = 0;
            S.grounded = 1;
        } else if (S.vy >= 0) {
            u32 surf = 0;
            f = ny >> 8;
#ifndef SOMA_MUT_UNDINE_NONE        /* the soma-water check's breakage: Undine's surface is not a floor */
            /* m8 32: Undine: water's surface is a floor for a body that was above it (his feet's row out of water).
             * Round 6's batch (m8-soma-engine-r6.md 12; the lead, 2026-11-21: "Soma fell through the surface of the
             * water with Undine equipped"): Fusion's water line moves (mf ScrollProcessGeneral: gEffectYPosition is the
             * room's line plus gWaterMovement's offset, which steps through sWaterLoopCounterArray in a room with
             * moving water), so a line that rose under him put his feet's row in water and he sank. A body that stood on
             * the surface last frame stays on it: the rise below lifts him to its new top (16 px at most a frame). */
            if (WT.yellow == YELLOW_UNDINE && !row_solid(x >> 8, f + 1) && water_row(x >> 8, f + 1)
                && (!water_row(x >> 8, y >> 8)
#ifndef SOMA_MUT_UNDINE_SINK        /* the soma-water check's breakage: a surface that rises under him lets him sink */
                    || (was_surf && (E6.surfRises++, 1))
#endif
                    ))
                surf = 1;
#endif
            WT.surf = (u8)surf;
            if (surf || row_solid(x >> 8, f + 1)) {
                for (k = 0; k < 64; k++)        /* landed: rise to the surface (slopes give any row) */
                    if (surf ? !water_row(x >> 8, f - k) : !row_solid(x >> 8, f - k))
                        break;
                ny = (f - k) << 8;
                if (!was && S.vy > GRAVITY) { extern void soma_snd(u32 ev); soma_snd(2); }   /* m4 sound: his landing */
                if (!was)
                    E6.landVy = S.vy;           /* round 6's batch: the speed he met the floor with (souls.c) */
                S.vy = 0;
                S.grounded = 1;
                if (!was) {
#ifndef REDS_MUT_BODY_LAND_ON       /* the soma-reds5f check's breakage: his pose goes on after a landing */
                    if (BODY.kind && sc_attacking()) {
                        sc_cancel();        /* Lane O5: a landing ends a body soul's pose (Aria's state 2, measured) */
                        BODY.landed++;
                    }
#endif
                    /* stage 4: a sword-class swing in the air ends on landing; round 6: any throw does
                     * (m8-soma-engine-r6.md 1), and that landing frame is then Aria's standing path as an ordinary
                     * one is (measured: UP held through the landing of a throw shows the stand, not 13) */
                    u32 thrown = sc_landed(W.cls);
                    W.t = (u8)sc_swing_clock();
                    S.attack = W.t;
                    /* m8-soma-engine-r3 5: Aria's landing frame is already its standing path (the pose on the landing
                     * frame when the count stood at 4, measured); his input was read in the air this frame */
                    if ((!locked || thrown) && !S.knock && S.move == 0 && !(in & (KEY_LEFT | KEY_RIGHT)))
                        up_step(in, 0);
                }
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
#ifndef SOMA_MUT_HIPPO_NO_BLOCKS    /* the soma-hippo check's breakage (part S): the rise breaks nothing, as before */
            if (MV.hippo) {
                /* round 4 (m8-soma-engine-r4.md 5): the Hippogryph's rise breaks the Speed Booster blocks it meets
                 * from below (combat.c sc_hippo_blocks), before the ceiling test, so it rises on through them */
                extern void sc_hippo_blocks(s32 xc, s32 ys);
                sc_hippo_blocks(x >> 8, f);
            }
#endif
            if (row_solid(x >> 8, f)) {
                S.ceil++;
                for (k = 1; k < 64; k++)
                    if (!row_solid(x >> 8, f + k))
                        break;
                ny += k << 8;
                S.vy = 0;
#ifndef SOMA_MUT_HIPPO_OLD
                if (MV.hippo) {
                    /* m8 42: the Hippogryph's rise stops at the ceiling and holds him there (Aria's state 6) */
                    FT.bonk = HIPPO_BONK_T;
                    FT.bonks++;
                    {
                        extern void soma_bonk(s32 x, s32 y);
                        soma_bonk(x >> 8, ny >> 8);     /* round 5 (bonk.c): Aria's sound, shake and pieces */
                    }
                    MV.hippo = 0;
                    if (MV.trail == 2)
                        MV.trail = 0;   /* ASSUMED: its afterimages end with the rise */
                    S.vx = 0;
                }
#endif
            }
        }
        y = ny;
    }

#ifndef SOMA_MUT_NO_LADDER
    ladder_grab(&x, &y, in);        /* m8: a ladder caught at the end of an ordinary frame in the air */
#ifndef SOMA_MUT_NO_LEDGE           /* the soma-ledge check's breakage: no ledge grab */
    ledge_grab(&x, &y, in);         /* m8 52: then a ledge, as Samus's order has it */
#endif
#endif
placed:
    PROF_MARK(5);
    /* m5: Aria's knockback in mid-air slows by 1/128 px a frame; from the landing frame on by 0.1875 px a frame, with
     * the landing's 28 + 6 frames without control (numbers.h). */
    if (S.knock == KNOCK_AIR) {
#ifndef SOMA_MUT_WET_KNOCK_ARIA     /* the soma-water-hurt check's breakage: Aria's knockback in water too, as before */
        /* Lane PB, batch 14 (m15-playtest-station.md 10.5; the lead, 2026-11-26: "When Soma is hit in water in the station,
         * he falls really slowly and doesn't regain movement until he hits the ground. Match his 'taking damage in the
         * water on the station' to Samus behavior instead"). Aria's air knockback lasts until he lands, then 28 + 6
         * frames; in a liquid without Skula his fall is the slow sinking (WATER_LIFT), so control came back only at the
         * bottom. Fusion's hurt pose (mf samus.c SamusGettingHurtGfx, read) gives Samus her mid-air control back 0.2 s
         * (12 frames) after the hit, on the first frame after that she is falling, with no landing's wait. So in a liquid
         * (his lower probe, WT.wet; **Reading:** with Skula too, as for her with or without the Gravity Suit) his
         * knockback ends that way: from WET_KNOCK_T frames after the hit (Fusion's invincibility timer, SOMA_IFRAMES at
         * the hit, counts them) on the first frame he falls or stands; then he sinks or stands under his own control. */
        if (WT.wet) {
            if (d->invincibilityTimer + WET_KNOCK_T <= SOMA_IFRAMES && (S.vy > 0 || S.grounded))
                S.knock = 0;
        } else
#endif
        if (S.grounded) {
            S.kk = KK_LAND;
            S.knock = SOMA_KNOCK_LAND_FRAMES + SOMA_KNOCK_RISE_FRAMES;
            omega_throw_landed(x);      /* lane B (m8-soma-bosses.md 13.1): the Omega's throw ends kneeling */
        }
        S.vx = rest(S.vx, S.grounded ? SOMA_KNOCK_LAND_DEC : SOMA_KNOCK_AIR_DEC);
    } else if (S.knock && S.kk == KK_LAND) {
        S.vx = rest(S.vx, SOMA_KNOCK_LAND_DEC);
    }
#ifndef SOMA_MUT_AIR_IFRAMES_OFF    /* the soma-fixes-1120 check's breakage: SOMA_IFRAMES only, as before */
    /* The lead's fourth notes (2026-11-19): "Give Soma i-frames until he touches the ground and regains movement" (hit
     * once, he fell down a long shaft and two more enemies on the way killed him before control came back). An air
     * hit's knockback lasts until he lands, then 28 + 6 frames on the ground (Aria's); Fusion's invincibility timer is
     * kept from running out before those end. Fusion counts it down by one a frame outside his update. */
    if ((S.knock == KNOCK_START || S.knock == KNOCK_AIR || (S.knock && S.kk == KK_LAND)) && d->invincibilityTimer < 2)
        d->invincibilityTimer = 2;
#endif
    S.face = (u8)d->direction;
    if (DK_ANY || (S.knock && S.kk == 5))   /* Lane O2: the dive kick's landing, box, rebound (souls.c KK_KICK_LAND) */
        souls_dk_after(x >> 10, y >> 10, (d->direction & KEY_RIGHT) != 0);
    if (S.grounded) {
        MV.ay = AY_GROUND;              /* m5: Aria keeps -1/16 on the ground (cvaos sub_08018020) */
        S.djUsed = 0;                   /* m5: the double jump comes back on the ground, not only at a jump */
        DK_MAY = 0;                     /* Lane O2: and the dive kick goes (a landing clears Aria's bit 2) */
    }
    /* m5: the Hippogryph rise lasts its animation; landing ends it and gives it back. */
    if (MV.hippo && --MV.hippo == 0 && MV.trail == 2)
        MV.trail = 0;
#ifdef SOMA_MUT_HIPPO_OLD
    if (S.grounded && MV.hippoUsed) {
#else
    if (!S.grounded && !MV.hippo && !FT.bonk && MV.hippoUsed && S.vy > HIPPO_REFRESH_VY) {
        MV.hippoUsed = 0;               /* m8 42: falling faster than 1.125 px/f gives it back (Aria) */
        FT.refreshes++;
    }
    if (S.grounded && (MV.hippoUsed || MV.hippo)) {
#endif
        MV.hippo = 0;
        MV.hippoUsed = 0;
        if (MV.trail == 2)
            MV.trail = 0;
    }

    S.x = x;
    S.y = y;
    d->xPosition = (u16)(x >> 8);
    d->yPosition = (u16)(y >> 8);
    S.lastx = d->xPosition;
    S.lasty = d->yPosition;
    /* Lane PT (combat.c sc_ghost_late, m8-soma-souls.md 43.3-43.4): the Giant Ghost's touch and its repelled shots at his
     * place of this frame, the one Fusion's touch with the sprites uses after his update, and its bolts' flight. Only
     * while the ghost is out (combat.c struct Guard +0 1, +1 the Giant Ghost: one halfword) or a bolt of its flies
     * (blues.c struct Gr +0), so the frame without them costs no call (soma-cost's standing budget). */
    if (*(volatile u16 *)0x030061C4 == (1 | 6 << 8) || *(volatile u8 *)0x03006E48) {
        extern void sc_ghost_late(void);
        sc_ghost_late();
    }
    /* Truthful velocities for readers (sprite AI, camera), in Samus's units (sub-px per frame). */
    /* soma-moves fix: Fusion's velocities are 1/8 sub-pixel per frame (mf macros.h SUB_PIXEL_TO_VELOCITY = x8), so
     * sub-pixel << 8 becomes >> 5. soma-proto wrote them 8 times too small, which made a jump off a solid sprite
     * read as "on top" (yVelocity <= 24) and snapped him back onto it. */
    d->xVelocity = (s16)(S.vx >> 5);
    d->yVelocity = (s16)(-(S.vy >> 5));
    d->pose = !S.grounded ? SPOSE_MID_AIR : (S.move == 1 || S.move == 2) ? SPOSE_CROUCHING : SPOSE_STANDING;
    if (LAD.kind == LAD_LEDGE && !sc_busy())
        d->pose = SPOSE_HANGING_ON_LEDGE;   /* Lane B, round 6's batch (m8-soma-bosses.md 12.1): as Samus's for the sprites
                                             * that ask it (Arachnus rolls at a hero on a ledge: mf
                                             * SpriteUtilCheckSamusHangingOnLedge, read; measured, it never rolled at him).
                                             * Not while his attack on the ledge runs (a Reading: Samus has none there): he
                                             * faces away from the wall then, and Fusion's hand test (mf
                                             * BgClipCheckGrabbingCrumbleBlock, by her direction) would find no wall */
    if (S.frozen)
        d->pose = S.grounded ? SPOSE_FROZEN : SPOSE_FROZEN_AND_FALLING;   /* as Fusion's pose for readers */
    d->standingStatus = S.grounded ? STANDING_GROUND : STANDING_MID_AIR;
    d->speedboostingCounter = 0;
    if (BODY.nodmg | BODY.kind)
        body_late(d);               /* Lane O5: a body soul's no-damage count, its picture and box on him (moved) */
    /* m8-soma-mode.md 61: Catoblepas the blue soul (struct Guard +1) and no breath yet: it may begin now that he has
     * moved (landed), as Aria's soul update follows the player's (combat.c sc_cato_late) */
    if (*(volatile u8 *)0x030061C5 == 9 && !*(volatile u8 *)0x030061C4) {
        extern void sc_cato_late(void);
        sc_cato_late();
    }
    return SPOSE_NONE;
}

extern u32 mirror_knock(void);      /* Lane S, round 6's third batch (mirror.c, m12-sax-soma.md 16.1) */
void soma_set_pose(u8 pose)
{
    if (!S.on) {
        sa_SamusSetPose(pose);
        return;
    }
    S.lastReqPose = pose;
#ifndef SOMA_MUT_NO_ZAZABI_GRAB     /* the soma-fixes-1119d check's breakage: the grab is dropped, as before */
    if (pose == SPOSE_GRABBED_BY_ZAZABI && !S.dying) {
        extern void sc_bat_end(void);
        ZG.on = 1;
        ZG.grabs++;
        ZG.frames = 0;
        ZG.energy = *(volatile u16 *)&sa_gEquipment;
        if (BAT.phase) {
            sc_bat_end();
            BAT.phase = 0;
        }
        sc_cancel();
        S.vx = 0;
        S.vy = 0;
        S.knock = 0;
        S.frozen = 0;
        S.move = 1;                 /* crouched in the mouth */
        S.moveT = 0;
        LAD.kind = 0;
        MV.hippo = 0;
        sa_gSamusData.pose = SPOSE_GRABBED_BY_ZAZABI;
        return;
    }
    if (ZG.on) {
        volatile struct SamusData *dz = &sa_gSamusData;
        u32 f = dz->forcedMovement;
        if (pose == SPOSE_MID_AIR_REQUEST && (f == FORCED_BOMB_RIGHT || f == FORCED_BOMB_LEFT)) {
            /* the spit (SamusBombBounce): Aria's air knockback forwards, the way Fusion throws her */
            ZG.on = 0;
            ZG.spits++;
            dz->forcedMovement = 0;
            dz->direction = f == FORCED_BOMB_RIGHT ? KEY_RIGHT : KEY_LEFT;
            S.face = (u8)dz->direction;
            S.move = 0;
            S.grounded = 0;
            S.kk = KK_AIR_FWD;
            S.knock = KNOCK_START;
            dz->pose = SPOSE_MID_AIR;
            return;
        }
        if (!(pose == SPOSE_HURT_REQUEST && *(volatile u16 *)&sa_gEquipment == 0))
            return;                 /* nothing else moves him while it holds him */
        ZG.on = 0;                  /* eaten: his death goes on below */
    }
#endif
#ifndef SOMA_MUT_YAKUZA_GRAB_DROP   /* soma-boss-yakuza's breakage (step grab): the grab is dropped, as before */
    if (pose == SPOSE_GRABBED_BY_YAKUZA && !S.dying && !ZG.on) {
        extern void sc_bat_end(void);
        YG.on = 1;
        YG.grabs++;
        YG.count = 0;
        YG.presses = 0;
        YG.frames = 0;
        if (BAT.phase) {
            sc_bat_end();
            BAT.phase = 0;
        }
        sc_cancel();
        S.vx = 0;
        S.vy = 0;
        S.knock = 0;
        S.frozen = 0;
        S.move = 0;
        S.moveT = 0;
        LAD.kind = 0;
        MV.hippo = 0;
        sa_gSamusData.pose = SPOSE_GRABBED_BY_YAKUZA;
        return;
    }
    if (YG.on) {
        if (pose != SPOSE_HURT_REQUEST)
            return;                 /* nothing else moves him while it holds him */
        YG.on = 0;                  /* the slam (or the drain's last HP): his hurt or his death goes on below */
        YG.slams++;
        sa_gSamusData.pose = SPOSE_MID_AIR;
#ifndef SOMA_MUT_YAKUZA_SLAM_OLD    /* soma-boss-yakuza's breakage (step slam): the slam charged on the drain's rule */
        {
            /* Lane B, round 6's batch (m8-soma-bosses.md 12.4; the lead, 2026-11-21: "The Yakuza slam didn't seem to do
             * damage"). Fusion's slam (mf SpriteUtilTakeDamageFromYakuzaSlamming: 5 x Yakuza's damage, 150, then a hurt
             * request) went into life.c's drain sum on the area's scale with the hold's drain: 48 HP, where Yakuza's touch
             * costs 49 by the boss rule and its legs' 119 (measured). It is Yakuza's hit, so it takes the boss rule as
             * Yakuza's other hits (2 x 150 - DEF), the drain before it staying on the drain's rule; then his hurt (below,
             * Aria's air knockback), whose end knock_bosses makes Samus's. */
            extern u32 soma_damage_boss(u32 raw);
            extern u32 boss_yakuza_slamming(void);
            extern const u16 soma_f_primary_stats[];
            volatile u16 *en = (volatile u16 *)&sa_gEquipment;
            /* the slam's own figure, whatever her energy was (it may have been less) */
            u16 raw = (u16)(soma_f_primary_stats[PSPRITE_YAKUZA * 7 + 1] * 5);
            if (!S.dying && S.lastEnergy > *en && boss_yakuza_slamming()) {
                u32 c = soma_damage_boss(raw);
                B6.slams++;
                B6.slamRaw = raw;
                B6.slamCost = (u16)c;
                if (S.hp > c) {
                    S.hp -= (u16)c;
                    *en = S.lastEnergy;     /* (her energy back: the measure below then finds nothing more) */
                    B6.slamT = 1;
                } else {
                    S.hp = 0;
                    *en = 0;                /* Fusion's rule: a hurt request with no energy is the death (below) */
                }
                BOX[2] = (u8)S.hp; BOX[3] = (u8)(S.hp >> 8);
            }
        }
#endif
    }
#endif
    /* soma-life: a request made by Fusion's damage routine while life.c measures the hit; it is made again after. */
    if ((pose == SPOSE_HURT_REQUEST || pose == SPOSE_FROZEN_REQUEST) && soma_life_in_hit(pose))
        return;
    if (S.ride) {
        sa_SamusSetPose(pose);
        if (sa_gSamusData.pose == SPOSE_DYING && !S.dying) {    /* soma-life: killed while Samus's code carried him */
            S.dying = 1;
#ifndef SOMA_MUT_DEATH_BLADE
            S.attack = 0;       /* integration: no blade and no attack state left over in the dying pose */
            sc_cancel();
#endif
            soma_life_death_begin();
        }
        return;
    }
    /* Scripted poses Fusion's sprites request (save pad 0x20, recharge or security pad 0x21, turn to it 0x22,
     * unlocking security 0x34, saving 0x35, navigation pad 0x36, download 0x37, being recharged 0x38, facing the
     * foreground or background 0x39 0x3A, Habitation Deck 0x3B): hand the body to Samus's code. */
    if (scripted(pose)) {
        S.ride = 1;
        S.rides++;
        S.move = 0;
        carried_begin();
        sa_SamusSetPose(pose);
        return;
    }
    if ((pose == SPOSE_HURT_REQUEST || pose == SPOSE_FROZEN_REQUEST || pose == SPOSE_KNOCKBACK_REQUEST) && LAD.kind) {
        LAD.kind = 0;           /* m8: a hit or a freeze knocks him off a ladder, as Samus's hurt pose does */
        LAD.lets++;
        LAD.why = 7;
    }
    if (pose == SPOSE_HURT_REQUEST || pose == SPOSE_FROZEN_REQUEST) {
        /* soma-all: the hit is taken from Soma's HP; Fusion's energy is put back (kept untouched). soma-fix: a
         * freezing hit (SpriteUtilTakeDamageFromSprite asks FROZEN instead of HURT) costs HP the same way. Fusion's
         * own rule: a hit that would kill her asks HURT with energy 0. */
        volatile u16 *en = (volatile u16 *)&sa_gEquipment;
        u16 dmg = S.lastEnergy > *en ? S.lastEnergy - *en : 0;
        S.lastDmg = dmg;
        if (dmg) {
            /* H4 (numbers.h): Fusion's damage read as an Aria ATK, Aria's rule 2 x c x ATK - DEF, at least 1; m8 47:
             * his own DEF (combat.c). m8-soma-mode.md 58: through life.c's drain sum (a routine that writes her energy
             * itself: the blue X's last frame joins what its drain took before), on the areas' scale; her energy is
             * put back even when this part costs nothing more */
            extern u32 soma_drain_cost(u32 raw);
            u16 c = (u16)soma_drain_cost(dmg);
            if (S.hp > c) { S.hp -= c; *en = S.lastEnergy; }
            else { S.hp = 0; *en = 0; }
        }
        BOX[2] = (u8)S.hp; BOX[3] = (u8)(S.hp >> 8);
    }
    if ((pose == SPOSE_HURT_REQUEST || pose == SPOSE_FROZEN_REQUEST) && *(volatile u16 *)&sa_gEquipment == 0) {
        /* soma-fix: dead. Fusion's own death runs on Samus's code (SamusSetHurtPose with energy 0 sets the dying pose;
         * SamusDying moves the body to the screen centre; SamusUpdateGraphics counts to game mode 8, where the kernel's
         * restore takes over), but the flag stays set, so he is drawn as himself with a dying fade
         * (soma_all_gfx.c), never Samus's dying frames over his tiles. */
        S.dying = 1;
        S.ride = 1;
        S.rides++;
        S.move = 0;
        S.knock = 0;
        S.frozen = 0;
        W.t = 0;
#ifndef SOMA_MUT_DEATH_BLADE    /* the soma-life check's deliberate breakage: a swing in progress stays (death-blade) */
        S.attack = 0;           /* integration (soma-combat with soma-life): soma_update no longer runs once he is dying,
                                 * so a swing in progress would leave its blade drawn through the death */
        sc_cancel();
#endif
        sa_SamusSetPose(SPOSE_HURT_REQUEST);
        soma_life_death_begin();        /* soma-life: no piece of Samus's dying graphics, and he falls where he is */
        return;
    }
    if (pose == SPOSE_FROZEN_REQUEST) {
        S.frozen = FROZEN_FRAMES;
        S.vx = 0;
        S.knock = 0;
        return;
    }
    if (pose == SPOSE_LANDING_REQUEST) {
        /* soma-fix: a solid sprite (a save pad, a platform) caught him from the air and set STANDING_ENEMY. Land now,
         * so the sprite sees a standing body this frame as it would Samus's landing pose. */
        if (S.vy > 0)
            S.vy = 0;
        S.grounded = 1;
        S.onSprite = 1;
        sa_gSamusData.pose = (S.move == 1 || S.move == 2) ? SPOSE_CROUCHING : SPOSE_STANDING;
        return;
    }
    if (pose == SPOSE_MID_AIR_REQUEST) {
        /* soma-fix: the sprite he stood on is gone or he walked off its edge (Fusion's standing check). */
#ifndef SOMA_MUT_LEDGE_RUMBLE_OLD
        if (LAD.kind == LAD_LEDGE) {
            /* Lane B, round 6's batch (m8-soma-bosses.md 12.1): with Fusion's pose 0x18 while he hangs, Fusion's own
             * BgClipCheckGrabbingCrumbleBlock (mf bg_clip.c, every frame outside SamusUpdate) breaks a crumble block he
             * hangs from, or finds no solid block at the hand, and asks her mid-air pose: she lets go, and so does he */
            lad_let(9);
            B6.rumbleLets++;
        }
#endif
        S.grounded = 0;
        S.onSprite = 0;
        sa_gSamusData.standingStatus = STANDING_MID_AIR;
        sa_gSamusData.pose = SPOSE_MID_AIR;
        return;
    }
    if (pose != SPOSE_HURT_REQUEST && pose != SPOSE_KNOCKBACK_REQUEST) {
        /* soma-fix: requests with no meaning for Soma (0xF7, 0xF8 the suit-recovery scene, 0xFC) and plain poses
         * are recorded and dropped, not silently lost. */
        S.dropped++;
        S.lastDropped = pose;
        return;
    }
    if (pose == SPOSE_HURT_REQUEST || pose == SPOSE_KNOCKBACK_REQUEST) {
        /* soma-life: a hit is Aria's own flinch, as measured in the castle (numbers.h): SOMA_FLINCH_FRAMES without
         * control and without a push, the hurt animation running (soma_gfx.c plays it while S.knock counts), then
         * SOMA_IFRAMES of invincibility in all. Fusion's own knockback request (a push with no damage: bosses, the
         * knockback cold) keeps the push this unit had: the contact code has already set direction to face the
         * sprite; knock him away from it.
         * m5 (the lead's rule of 2026-11-12: the station copies the castle; m5-station.md): in mid-air a hit is Aria's
         * knockback instead. Fusion's contact code turned him to face the enemy; he keeps his own facing, as in Aria,
         * and is pushed away from it from the next frame on (soma_update). On the ground the flinch no longer stops
         * him at once: the walk runs out under it, as in Aria. SOMA_MUT_AIR_FLINCH (the soma-knock check's deliberate
         * breakage) gives back the old flinch everywhere. */
        {
            /* Lane O2 (m8-soma-souls.md 8): Iron Golem. An ordinary hit (not Fusion's push without damage) takes his HP
             * (above) and leaves him in his state, with Aria's 30 frames of invincibility; not while he is the Giant
             * Bat (Aria tests the bat's flag with it). Fusion's contact code turned him to face the sprite: he keeps
             * his own facing, as in Aria. */
            extern u32 souls_iron_golem(void);
            extern u32 souls_guarding(void);
            if (pose == SPOSE_HURT_REQUEST && souls_guarding()) {
                /* Lane O2 (m8-soma-souls.md 18): Final Guard: the hit cost nothing (life.c) and has no flinch */
                sa_gSamusData.direction = S.face;
                sa_gSamusData.invincibilityTimer = SOMA_IG_IFRAMES;
                return;
            }
            if (pose == SPOSE_HURT_REQUEST && !BAT.phase && souls_iron_golem()) {
                sa_gSamusData.direction = S.face;
                S.hurts++;
                { extern void soma_snd(u32 ev); soma_snd(3); }
                sa_gSamusData.invincibilityTimer = SOMA_IG_IFRAMES;
                return;
            }
        }
        if (pose == SPOSE_KNOCKBACK_REQUEST || SOMA_HURT_PUSH) {
            S.vx = (sa_gSamusData.direction & KEY_RIGHT) ? -KNOCK_VX : KNOCK_VX;
            S.vy = KNOCK_VY;
            S.knock = 16;
            S.kk = KK_PUSH;
#ifndef SOMA_MUT_AIR_FLINCH
        } else if (!S.grounded
                   || (*(volatile u8 *)0x03006C44 && mirror_knock())) {    /* Lane S, round 6's third batch (mirror.c,
                                         * m12-sax-soma.md 16.1): a hit of the SA-X's Soma's (struct Mh +4) that cost
                                         * more than a quarter of his most HP throws him from the ground too (Aria's
                                         * rule, cvaos sub_08021654) */
            u16 toward = sa_gSamusData.direction & (KEY_RIGHT | KEY_LEFT);
            S.kk = (toward & S.face) ? KK_AIR_BACK : KK_AIR_FWD;
            sa_gSamusData.direction = S.face;
            S.knock = KNOCK_START;
#endif
        } else {
#ifdef SOMA_MUT_AIR_FLINCH
            S.vx = 0;
#endif
            S.knock = SOMA_FLINCH_FRAMES;
            S.kk = KK_FLINCH;
        }
        S.hurts++;
        { extern void soma_snd(u32 ev); soma_snd(3); }  /* m4 sound (sound.c): the hit and his voice */
        sa_gSamusData.invincibilityTimer = SOMA_IFRAMES;
    }
}

void soma_velocity_position(void)
{
#ifdef SOMA_PROF                    /* round 4, test images only: Samus's own step's scanlines (+8) while she is the hero */
    u32 v0 = VCOUNT;
#endif
    if (!S.on || S.ride)
        sa_SamusUpdateVelocityPosition();
#ifdef SOMA_PROF
    if (!S.on)
        PROF[8] = (u8)prof_lines(v0);
#endif
}

void soma_check_collisions(void)
{
#ifdef SOMA_PROF                    /* and her collision step's (+9) */
    u32 v0 = VCOUNT;
#endif
    if (!S.on || S.ride)
        sa_SamusCheckCollisions();
#ifdef SOMA_PROF
    if (!S.on)
        PROF[9] = (u8)prof_lines(v0);
#endif
}

void soma_draw_distance(void)
{
    volatile struct SamusData *d = &sa_gSamusData;
    if (!S.on || S.ride) {
        sa_SamusUpdateDrawDistance();
        return;
    }
    d->drawDistanceLeft = -HALF_W;
    d->drawDistanceTop = BAT.phase ? -(BAT_TOP + 4) : (S.move == 1 || S.move == 2) ? -LOW_H : -HEIGHT;   /* m8 29 */
#ifndef SOMA_MUT_YAKUZA_REACH_OWN   /* soma-boss-yakuza's breakage (step slam): his own 28 px box for its grab, as before */
    /* Lane B, round 6's second small batch (m8-soma-bosses.md 12.9; the lead, 2026-11-21: "Yakuza grab: Match to
     * Fusion"). Yakuza grabs a hero whose box's top is under its middle (mf SpriteUtilSamusAndSpriteCollision,
     * SSC_YAKUZA_CAN_GRAB: SPRITE_COLLISION_FLAG_ON_BOTTOM), so its sweep after the slam passed over Samus (her standing
     * top 126 sub-pixels over her feet) and caught his 28 px (112): measured, left alone, she was grabbed again 317
     * frames after the slam and he 83. While Yakuza can grab, his box's top is hers for the pose he is in (standing 126,
     * in the air 120, crouched 94: mf sSamusDrawDistanceOffsets by sSamusCollisionData's hitbox type), so its reach and
     * timing are Fusion's own. **Reading:** in those frames every sprite meets that taller box (Yakuza's legs too, as
     * they meet hers). */
    if (soma_f_current_area == 0 && !BAT.phase) {
        extern u32 boss_yakuza_can_grab(void);
        if (boss_yakuza_can_grab())
            d->drawDistanceTop = (S.move == 1 || S.move == 2) ? -94 : S.grounded ? -126 : -120;
    }
#endif
#ifndef SOMA_MUT_CORE_REACH_NONE    /* soma-core-reach's breakage: his own box for a waiting Core-X, as before */
    /* Lane PB, batch 14 (m15-playtest-station.md 10; the lead, 2026-11-26: "Several Core-X become grabbable at a point
     * slightly too high in the air for Soma to reach without any height upgrades. Make the grab point a little lower").
     * A freed Core-X waits where the room's target puts it (mf target.c TargetCoreX), 96 px over the floor under it in
     * six of the station's rooms (Arachnus's, Yakuza's, Nettori's among them; core_rest.py), and bobs 0 to 18 sub-pixels
     * under its place; his plain jump's top left his head 2.5 to 7 px under its box (Arachnus, measured). While a core
     * waits to be absorbed (boss.c), his box reaches CORE_REACH higher, so the grab comes that much lower: a plain jump
     * from the floor under such a core takes it at every point of its bob. **Reading:** the core is not moved (Fusion's
     * own place, for Samus too); only the height at which he takes it. */
    if (!BAT.phase) {
        extern u32 boss_core_x_waiting(void);
        if (boss_core_x_waiting())
            d->drawDistanceTop -= CORE_REACH;
    }
#endif
    d->drawDistanceRight = HALF_W;
    d->drawDistanceBottom = 0;
    if (d->standingStatus != STANDING_ENEMY)    /* as Fusion's own routine: a sprite's STANDING_ENEMY is kept */
        d->standingStatus = S.grounded ? STANDING_GROUND : STANDING_MID_AIR;
}
