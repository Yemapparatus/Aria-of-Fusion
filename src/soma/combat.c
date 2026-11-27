/* The Soma unit, stage 4: his fighting on the station as Aria has it (docs/design/m4-soma-combat.md).
 *
 * Everything here was measured in Aria itself, with Soma in the castle on the same image (tools/spikes/soma-combat/,
 * check tools/emu_checks/soma_combat.py): numbers below are measured behaviour, never ROM bytes; what Aria keeps as
 * data (animation lengths, weapon class, soul cost and multiplier, graphics) is read from the Aria half at run time.
 *
 *  - The attack state. B (a swing) or UP+B (the red soul) starts it on frame P. It lasts as many frames as the
 *    animation Aria plays for it (the sum of that animation's own durations, N): P .. P+N-1. Frame P+N is one more
 *    frame without control (Aria shows the recovery animation's first frame there, or keeps the throw's last); control
 *    and the next swing come back on P+N+1. On the ground the walk is not continued: the stored velocity falls by
 *    0.25 px/frame to rest, the same slide as letting go of the direction. No turn, no jump, no crouch change. In the
 *    air he keeps his motion; a sword-class swing ends when he lands.
 *  - The weapon is the one equipped in his record (Aria's player block +0x0C), the red soul likewise (+0x0D).
 *  - The red soul. The Winged Skeleton's spear (Aria's red soul 1, the one a new Soma has) and the Slime (m8 23, the
 *    gate soul for missile blocks) are built: Aria's own cost and limit from its soul table, its own graphics and
 *    palette from the Aria half, its measured or read flight. A soul that is not built does nothing and costs nothing. Nothing of Fusion's is fired: Samus's ammunition is not read
 *    or written.
 *  - MP comes back as in Aria: 1 MP every 64 frames, up to his maximum.
 *
 * State: IWRAM 0x03006200-0x030062BF (ASSUMED free on the evidence the unit already relies on for 0x03006000-0x0300613F:
 * Fusion clears it at every start-up and the canary of the soma-in-fusion study stayed intact; MARS allocates from
 * 0x03005630 upwards about 0x170 bytes). */

#include "numbers.h"

typedef unsigned char u8;
typedef unsigned short u16;
typedef signed short s16;
typedef int s32;
typedef unsigned u32;

struct Spear {              /* 0x18 bytes */
    u8 on;                  /* +0 0 free, 1 flying, 2 stopped in the ground or a wall */
    u8 right;               /* +1 thrown to the right */
    u8 age;                 /* +2 frames since it stopped */
    u8 drawn;               /* +3 it has a position to draw (not on the frame it is thrown, as in Aria) */
    s32 x, y, vy;           /* +4 +8 +C centre, Fusion sub-pixels << 8 (as soma.c's S.x); vertical velocity */
    s32 dx, dy;             /* +10 +14 the position drawn this frame (Aria draws the position of the frame before) */
};

struct Cmb {                /* at 0x03006200 */
    u8 kind;                /* +0 0 none; a swing 1 on the ground, 2 in the air, 3 crouched; the red soul's throw 4 on
                             * the ground, 5 in the air */
    u8 anim;                /* +1 Aria animation of the attack state */
    u8 endAnim;             /* +2 animation of frame P+N: 0xFF keep the last frame, 0xFE none (the ordinary chooser) */
    u8 n;                   /* +3 N: frames of the attack state */
    u8 t;                   /* +4 1 on frame P ... N; N + 1 on the frame after; 0 idle */
    u8 soul;                /* +5 red soul equipped in his record (Aria's index, 0 none) */
    u8 loaded;              /* +6 1 = weapon and soul were taken from the record in this start-up */
    u8 start;               /* +7 lane W, W2: 1 = the next frame drawn changes to C.anim keeping its entry and tick (a
                             * landing that goes on, sc_landed), 0 = from its first entry */
    u8 fr;                  /* +8 the frame before was an ordinary or attack frame: letting go slides, as in Aria */
    u8 thrown;              /* +9 souls thrown (diagnostic) */
    u8 refused;             /* +A UP+B presses that threw nothing (no soul, a soul not built, no MP, too many out) */
    u8 gfx;                 /* +B the weapon's graphics index (Aria weapon record +0x12): the blade is drawn for 4 */
    u16 lastCost;           /* +C MP the last throw cost */
    u16 soulDealt;          /* +E Fusion damage dealt by souls in total */
    u32 hitMask[6];         /* +10 per spear: sprite slots it has hit */
    struct Spear sp[6];     /* +28 .. +B7 */
    signed char ang[6];     /* +B8 per spear: its angle, 1/256 turns, 0 level, positive point down */
};
#define C (*(volatile struct Cmb *)0x03006200)

/* soma.c's state and weapon state, hero.c's record facts. */
#define S_X (*(volatile s32 *)0x03006004)
#define S_Y (*(volatile s32 *)0x03006008)
#define S_FRAMES (*(volatile u16 *)0x0300601C)
#define S_MP (*(volatile u16 *)0x03006032)
#define W_WEAPON (*(volatile u8 *)0x03006040)
#define W_FRAC ((volatile u8 *)0x03006048)
#define W_ATK (*(volatile u8 *)0x03006042)           /* soma.c WeapState +2: the swing's ATK */
#define SH_RECVALID (*(volatile u8 *)0x03006122)
#define SH_MAXMP (*(volatile u16 *)0x0300612A)
#define REC ((volatile u8 *)0x0203E800)          /* hero.c's record buffer, valid inside soma_resolve */
#define R_WEAPON (0x10 + 0x0C)                   /* player block +0x0C equipped weapon (cvaos ewram.h, MIT) */
#define R_RED_SOUL (0x10 + 0x0D)                 /* +0x0D equipped red soul, 0 none */

extern const u32 sa_aria_anim_list[];
extern const u8 sa_aria_weapons[];
extern const u8 sa_aria_red_souls[];             /* 0x38 x 16 bytes: +6 u16 MP cost, +8 u8 most at once, +0xA u16 multiplier */
extern volatile u8 sa_gSamusData[];
extern volatile u8 sa_gSpriteData[];
extern volatile u8 sa_gBackgroundsData[];
extern volatile u8 sa_gCurrentClipdataAffectingAction;
extern u32 sa_ClipdataProcessForSamus(u16 y, u16 x);
extern u32 sa_ClipdataProcess(u16 y, u16 x);
extern u8 sa_ProjectileGetSpriteWeakness(u8 slot);
extern u8 sa_ProjecileDealDamage(u8 slot, u16 damage);
extern void soma_hero_kill(u32 slot);
extern u32 boss_k(u32 slot);                                   /* Lane B (boss.c) */
extern u32 boss_attack(volatile u32 *mask, s32 l, s32 r, s32 t, s32 b);   /* Lane B (boss.c) */
extern volatile u16 sa_gBg1XPosition, sa_gBg1YPosition;    /* Fusion's camera, sub-pixels (round 4, E14) */

#define DIR (*(volatile u16 *)(sa_gSamusData + 0x12))
#define KEY_RIGHT 0x10
#define SOLID (1u << 24)
#define CAA_NONE 0
#define CAA_MISSILE 8                   /* mf include/constants/clipdata.h */
#define WEAK_MISSILE 8                  /* Fusion's weakness bit the missile handlers test */
#define WEAK_SUPER 4                    /* mf WEAKNESS_SUPER_MISSILES */
#define SOUL_WINGED_SKELETON 1
#define SOUL_SLIME 32                   /* m8 23: Aria's red soul 31 (string 0xE3 + 31 "Slime"), its equipped byte */
#define SOUL_MANDRAGORA 38              /* m8 25: Aria's red soul 37 */
#define SOUL_BOMBER_ARMOR 47            /* lane B, round 6's batch: Aria's red soul 46, a power bomb's analog (12.2) */
#define MD_PB_DAMAGE 50                 /* mf ProjectilePowerBombDealDamage: 0x32 a blast */
#define AN_THROW 22                     /* Aria's animation while a red soul is thrown (measured) */
#define AN_CROUCHED 2                   /* his crouch (Aria's 2) */
#define AN_THROW_AIR 49                 /* round 6 (m8-soma-engine-r6.md 3): and in the air (measured, tools/spikes/
                                         * soma-mode/air_throw_land.py; Aria's table soma_a_soul_pose, use type 0) */

/* The spear as Aria flies it (tools/spikes/soma-combat/spear.py): thrown 12 px in front and 27 px above the feet,
 * 4 px/frame, upward 1 px/frame, 0.125 px/frame^2 down; it stops where its centre comes within 5 px of solid ground
 * and stays about 34 frames, blinking, before it goes. Units: 1/1024 px. */
#define PX(n) ((s32)((n) * 1024))
#define SP_FRONT PX(12)
#define SP_UP PX(27)
#define SP_VX PX(4)
#define SP_VY0 (-PX(1))
#define SP_G 128
#define SP_STOP_BELOW 5
#define SP_TIP 14
#define SP_STUCK 34
#define SP_MAX_FLIGHT 180
#define SP_ANGLE0 (-7)                  /* its angle when first seen, 1/256 turns (it points 7 units up) */
#define SP_HALF_W 14                    /* hit box half-width, px (ASSUMED from the drawing) */
#define SP_HALF_H 4

/* m8 23: the Slime as Aria flies it (SkillSlimeUse 0x0802CFC4 and its step sub_0802CE20, cvaos asm code_080211F0.s,
 * read; tools/spikes/soma-mode/slime.py measured it in two rooms): made 12 px in front of him and 26 px above his feet
 * (sub_08031EA4(e, 12, -26)), it moves 3 px a frame at an angle of 0x1000 plus a random 0 to 0x3FF (1/65536 turns,
 * 22.5 to 28.1 degrees below level; 0x8000 - that when thrown to the left). Each frame it moves, then tests 4 px below
 * (or above, when rising) and 4 px ahead: a floor or ceiling turns the angle to -angle, a wall to 0x8000 - angle.
 * Aria also turns it by its slope's figure on a sloped floor (not built: Fusion's slopes are treated as flat). It
 * lives 256 frames and goes when it leaves the room. Its state in struct Spear: on 3, vy = life << 16 | angle. */
#define SL_FRONT PX(12)
#define SL_UP PX(26)
#define SL_HALF 4                       /* px: Aria's +0x52 and +0x56 */
#define SL_LIFE 256
#define SL_SPEED 12                     /* 3 px a frame: 1024 x 3 / 256 per unit of the 8.8 sine */
#define SL_ON 3
/* Round 4, E14 (m8-soma-engine-r3.md 2.2, 2.6; m8-soma-engine-r4.md 1): Aria's Slime is deleted in its own update, after
 * its move, when sub_0806D128(e, 6) finds it outside the screen by more than entry 6 of the table 0x08118D08, 64 px each
 * way (read, the table read from the user's ROM: its x under -64 or over 240 + 64, its y under -64 or over 160 + 64,
 * the screen place of its middle); measured: alive at a screen x of -63, gone at the next step. The station's screen is
 * Fusion's camera (gBg1XPosition, gBg1YPosition). The room's edge (as before) also ends it. */
#define SL_OFF 64

/* m8 25: Mandragora as Aria runs it (SkillMandragoraUse 0x0802AD78, read; tools/spikes/soma-mode/mandragora.py
 * measured it): made 16 px in front of him and 26 px above his feet (sub_08031EA4(e, 16, -26)), it does not move; its
 * box is 128 x 128 px about it (sub_08042884(e, 0x7F7FC0C0)); it screams through its animation (its state 1: frames
 * 0-27 measured), then waits 32 frames (state 2: to frame 60) and 8 more (state 3) and goes (gone at frame 70). On
 * the station, the lead's decision 5: what a power bomb breaks, it breaks in its box while it screams: every fourth
 * frame of the 28 each cell of the box that holds a block goes through Fusion's ClipdataProcess with the power
 * bomb's action (CAA_POWER_BOMB), which breaks Power Bomb blocks and bomb blocks and starts bomb chains (mf block.c
 * BlockCheckClipdataAction, read), as Fusion's power bomb treats the cells its blast covers. Its picture, Aria's
 * white flash and its harm to enemies are not built. In struct Spear: on 4, age its frame. */
#define MD_ON 4
#define MD_FRONT PX(16)
#define MD_UP PX(26)
#define MD_UP_CROUCH PX(26 - 14)        /* round 6's batch (m8-soma-engine-r6.md 11): thrown from a crouch in a one-tile
                                         * gap: **Reading:** lowered by his crouch (28 px tall standing, 14 crouched), so
                                         * that its picture stays in the gap's opening (Aria has no crouched throw) */
#define MD_HALF 64
#define MD_SCREAM 28
#define MD_LIFE 71                      /* m8 36: Aria's picture is last on screen 70 frames after the press */
#define CAA_POWER_BOMB 9
/* Lane O3, round 5 (m8-soma-souls.md 40.1; the lead, 2026-11-20: "Mandragora should have the power bomb explosion
 * animation to finish it, and it should hit the entire screen", "make it cost 50MP instead"). Its cost is 50 MP (its
 * record says 110). As its picture goes (frame 70) Fusion's own Power Bomb explosion starts at its place
 * (PowerBombExplosionStart, mf power_bomb_explosion.c, read): Fusion's picture (the haze, the tint, the white backdrop),
 * its sound 0xE0, its screen shake and its blocks (CAA_POWER_BOMB along the growing box's edges, as Samus's). Its hits
 * are his, by Fusion's Power Bomb rule (mf projectile.c ProjectileCheckHittingSprite and ProjectilePowerBombHitSprite,
 * read; a Reading of "hit the entire screen"): every sprite a projectile could meet whose box touches the blast's box
 * (gCurrentPowerBomb's hitbox, about the Mandragora; it grows to 302 x 151 px each way, more than the screen), once
 * (the throw's mask, shared with the scream's, so one hit a sprite a Mandragora), with the scream's worth (Fusion's 50
 * to a sprite weak to a power bomb); each one met stunned (its flash timer's bit 7, so that Fusion's own blast check,
 * which runs while Samus's kit has power bombs, does not hit it again), the bit cleared on every sprite as the blast
 * begins (ProjectilePowerBombInit) and ends (his attacks wait out any flash: attack_box); pillars it touches extend.
 * The slot stays (kind MD_BLAST, nothing drawn) until Fusion's explosion has ended, so one Mandragora and its blast
 * at a time, as Fusion has one power bomb explosion at a time. */
#define MD_COST 50
/* Lane PB, batch 14 (the lead, 2026-11-26: "Make Bomber Armor cost 50MP"): its record says 80. **Reading:** on the
 * station, as Mandragora's 50 is (the castle keeps Aria's 80). */
#define BA_COST 50
#define CROUCH_LOW PX(14)               /* his height crouched below standing (28 and 14 px): a soul thrown from the crouch
                                         * is made this much lower (MD_UP_CROUCH's rule, for Bomber Armor's bomb too) */
#define MD_BLAST 5
extern volatile u8 sa_gCurrentPowerBomb[];      /* mf struct PowerBomb: +0 animationState, +4 x, +6 y (sub-pixels),
                                                 * +8 +A +C +E hitbox left, right, top, bottom (s16) */
extern void sa_PowerBombExplosionStart(u16 x, u16 y, u8 owner);
extern volatile s16 sa_gSubGameMode1;
extern volatile u8 sa_gTilemapAndClipPointers[];         /* +8 the clip values' behaviours (soma.c's, reds.c's) */

/* m8 24: Buer (blue soul 4) as Aria runs it (SkillBuerUse 0x0802FF40, its wheels sub_0802FDE4 and the blue souls'
 * upkeep sub_0802DF2C, cvaos asm code_080211F0.s, read; tools/spikes/soma-mode/buer.py measured it): R switches it on
 * and off (its record's flag +5 bit 1: a toggle). Two wheels on opposite sides of a centre at his x and 16 px above his
 * feet, which moves 0.25 px a frame to 20 px above (8 px above while he crouches); the radius grows 1 px a frame to
 * 28; the wheels turn 0x200 a frame (1/65536 turns: a turn in 128 frames), the angle rising when he faced right at
 * the start, falling when left; each is drawn where it was before this frame's turn. 1 MP every 12 frames (measured,
 * Aria's ordinary MP return going on beside it); at 0 MP, or R again, the radius shrinks 2 px a frame and the
 * wheels go. A wheel's box is 20 x 20 px (sub_08042884(e, 0x1414F6F6)). State at IWRAM 0x030061C4-0x030061DF. */
#define SOUL_BUER 4
#define SOUL_GIANT_GHOST 6              /* m8 26 */
/* m8 29: the Giant Bat (blue soul 2), his flight. Its record has the toggle flag as Buer's (+5 = 2), and its +4 is 30
 * where Buer's and the Giant Ghost's are 5: the upkeep takes 1 MP every 2 frames (measured: 80 to 60 in 40 frames,
 * tools/spikes/soma-mode/bat.py), so +4 reads as MP a second (60 / 5 = 12 frames for Buer: INFERRED). R switches it
 * on and off here; the flight itself, its end and its drawing are soma.c's (bat_frame) and soma_gfx.c's. */
#define SOUL_GIANT_BAT 2
#define BAT_DRAIN 2
/* m8 30: Black Panther (blue soul 3), his dash. Its record has no toggle flag (+5 = 1), so Aria's upkeep keeps it
 * only while R is held (sub_0802DE5C: the R binding at 0x1339E tested each frame), and its +4 is 2: 1 MP every 30
 * frames held (measured, tools/spikes/soma-mode/hold_soul.py: 80 to 79 on the 30th frame). At 0 MP it ends, and it
 * is back on the first frame MP returns while R is still held (measured). The dash itself is soma.c's. */
#define SOUL_BLACK_PANTHER 3
#define PANTHER_DRAIN 30
/* m8 31: Flying Armor (blue soul 1), his float. A held soul as Black Panther (+5 = 1), its +4 is 5: 1 MP every 12
 * frames held, on the ground too (measured, tools/spikes/soma-mode/hold_soul.py). The float itself is soma.c's. */
#define SOUL_FLYING_ARMOR 1
/* m8 61: Catoblepas (blue soul 9), the station's Ice Missiles with Cockatrice (souls.c) */
#define SOUL_CATOBLEPAS 9
/* Lane O2 (m8-soma-souls.md 9): Shadow Knight (blue soul 13), R as Buer's (its record +5 = 2), 1 MP every 12 frames
 * (+4 = 5); souls.c draws it and puts its sword to the sprites */
#define SOUL_SHADOW_KNIGHT 13
/* Lane O2, round 5 (m8-soma-souls.md 17): Great Armor (blue soul 8) and Alura Une (17), held souls as Black Panther
 * (their records +5 = 1), +4 = 60: 1 MP a frame held (measured: from the press frame); souls.c does what they do */
#define SOUL_GREAT_ARMOR 8
#define SOUL_ALURA_UNE 17
/* Lane O2, round 5 (m8-soma-souls.md 18): Final Guard (blue 7, +4 = 60: 1 MP a frame) and Medusa Head (15, +4 = 10: 1
 * every 6 frames), held souls as these; souls.c and soma.c do what they do */
#define SOUL_FINAL_GUARD 7
#define SOUL_MEDUSA_HEAD 15
/* Lane O2, round 5 (blues.c, m8-soma-souls.md 20 on): the blue souls whose companions blues.c runs, bit n for Aria's
 * equipped byte n (blues.c BLUES_BUILT says the same): Witch (5), Bone Pillar (10), Cagnazzo (11), Big Golem (12) */
#define BLUES_BUILT (1u << 5 | 1u << 10 | 1u << 11 | 1u << 12 | 1u << 14 | 1u << 16 /* 14, 16: lane O2c's */ \
                     | 1u << 22 | 1u << 23 | 1u << 24 /* Imp, Alastor, Death: lane O2d's */ \
                     | 1u << 21 | 1u << 18 | 1u << 19 | 1u << 20 /* Sky Fish, Devil's kind: lane O2, round 6 */)
/* guard_step's own souls, the same bits: those it runs, and of them the held ones */
#define HELD_SOULS (1u << SOUL_BLACK_PANTHER | 1u << SOUL_FLYING_ARMOR | 1u << SOUL_GREAT_ARMOR | 1u << SOUL_ALURA_UNE \
                    | 1u << SOUL_FINAL_GUARD | 1u << SOUL_MEDUSA_HEAD)
#define GUARD_SOULS (HELD_SOULS | 1u << SOUL_BUER | 1u << SOUL_GIANT_GHOST | 1u << SOUL_GIANT_BAT | 1u << SOUL_SHADOW_KNIGHT)
#define CAA_SPEED_BOOST 10
#define CAA_SPEED_BOOST_GROUND 11
#define CAA_SCREW_ATTACK 12
#define R_BLUE_SOUL (0x10 + 0x0E)
#define R_YELLOW_SOUL (0x10 + 0x0F)             /* m8 32: player block +0x0F, the yellow soul equipped */
#define R_ABIL_OWN (0x10 + 0x136)               /* abilitySoulInventory, a nibble per ability soul, soul 0 low */
#define R_ABIL_ON (0x10 + 0x13A)                /* ability souls switched on, bit n = soul n */
#define WTR ((volatile u8 *)0x03006390)         /* soma.c struct Water: +0 yellow, +1 Galamoth */
#define BU_RAD 28
#define BU_TURN 0x200
#define BU_DRAIN 12
#define BU_HALF 10
#define KEY_R 0x100
struct Guard {              /* at 0x030061C4 */
    u8 on;                  /* +0 0 off, 1 out, 2 going */
    u8 blue;                /* +1 the blue soul equipped in his record (Aria's byte) */
    u8 rad;                 /* +2 radius, px */
    u8 drain;               /* +3 frames toward the next MP */
    u16 ang;                /* +4 the first wheel's angle; the second's is 0x8000 on */
    s16 cy;                 /* +6 the centre above his feet, 1/256 px (negative) */
    u8 right;               /* +8 turning with the angle rising */
    u8 starts;              /* +9 times switched on (diagnostic) */
    u16 bombs;              /* +A ClipdataProcess calls with the bomb's action (diagnostic) */
    s32 wx[2], wy[2];       /* +C +14 the wheels' centres drawn, Fusion sub-pixels */
};
#define G (*(volatile struct Guard *)0x030061C4)
/* m8 35, 36 (lane E, round 2): the pictures' state, in lane E's reserve (0x030061EC-0x030061F3; soma-ladder's canary
 * keeps 0x030061F4-0x030061FF). */
struct Pic {                /* at 0x030061EC */
    u8 gage;                /* +0 frames the Giant Ghost has been out (1 on the frame R puts it out; stops at 255) */
    u8 gleave;              /* +1 frames of its leaving still to show (GH_LEAVE .. 1), 0 none */
    u16 gdrawn;             /* +2 frames the ghost was drawn (diagnostic) */
    u16 mdrawn;             /* +4 frames a Mandragora was drawn (diagnostic) */
    u8 mleaf;               /* +6 the Mandragora leaf cell drawn this frame (MD_PIC kind, 0 none): the VBlank's copy */
    u8 mright;              /* +7 that Mandragora was made facing right */
};
#define PIC (*(volatile struct Pic *)0x030061EC)
/* m8 39: the Slime's trail, in lane E's reserve (0x03006398-0x030063DB; soma-panther's canary keeps the rest): for at
 * most two Slimes (Aria's limit) the places drawn on the 8 frames before, newest first. */
struct Trail {              /* at 0x03006398 */
    u8 slot[2];             /* +0 the spear (index + 1) each trail belongs to, 0 none */
    u8 pad[2];
    u16 x[2][8];            /* +4 world px */
    u16 y[2][8];            /* +0x24 */
};
#define TR (*(volatile struct Trail *)0x03006398)
/* m8 40: Buer's wheels' animation and flames, in lane E's reserve (0x03006490-0x030064C3). */
struct Flames {             /* at 0x03006490 */
    u8 map[16];             /* +0 the flame cells' colours (Aria's OBJ row 7) as the nearest of Buer's (row 2) */
    u8 age;                 /* +0x10 frames the wheels have been out (1 on the frame R puts them out) */
    u8 made;                /* +0x11 flames made (diagnostic) */
    u8 pad[2];
    struct { s16 x, y; u8 age, on, pad[2]; } f[4];   /* +0x14 world px of the top-left where it began, frames */
};
#define FL (*(volatile struct Flames *)0x03006490)
#define GH_LEAVE 8
#define S_MOVE (*(volatile u8 *)0x03006023)
#define WT_WET (*(volatile u8 *)0x03006392)    /* soma.c struct Water +2: his lower probe in a liquid */
#define WT_SKULA 2                              /* soma.c YELLOW_SKULA, as WTR[0] holds it (sc_resolve) */
extern volatile u16 sa_gChangedInput, sa_gButtonInput;
#define CAA_BOMB 7

/* The animations Aria plays for a swing and its recovery: lane W's weapons.c (sw_anim, sw_end_anim) reads Aria's own
 * table by class and record +0x16 (m8-soma-weapons.md 10); stage 4's three-class table (Knife and Short Sword, Broadsword,
 * Spear, measured) was the part of it those weapons use. */

void sc_bal(void);                      /* m8 47, below */
static u32 weapon_worth(void);

/* N: the animation's own length, the sum of its entries' durations, read from Aria's data. */
static u32 anim_len(u32 n)
{
    const u8 *p = (const u8 *)sa_aria_anim_list[n];
    u32 cnt = p[0] | p[1] << 8, i, sum = 0;
    for (i = 0; i < cnt; i++)
        sum += p[4 + 4 * i + 1];
    return sum > 250 ? 250 : sum;
}

#ifdef SOMA_PICKUPS
/* Lane P, round 5 (m8-soma-pickups.md 33; the lead, 2026-11-20: "Galamoth needed to be unequipped and re-equipped
 * after getting it to get it to work"): Galamoth's flag (struct Water +1) as sc_resolve reads it, from pickups.c when
 * a pickup gives an ability soul, so it works from the frame it is got. Only this flag: the rest of sc_resolve is what
 * he wears, which a pickup does not change. */
void sc_galamoth(void)
{
    WTR[1] = (u8)(SH_RECVALID && (REC[R_ABIL_OWN + 2] >> 4 & 0x0F) && (REC[R_ABIL_ON] >> 5 & 1));
}
#endif

/* hero.c calls this at the end of soma_resolve while the record buffer still holds his record. Without a valid record
 * he has the Knife (Aria's weapon 0) and no soul: the unit cannot know more. */
void sc_resolve(void)
{
    u32 w = 0, s = 0;
    if (SH_RECVALID) {
        w = REC[R_WEAPON];
        s = REC[R_RED_SOUL];
    }
    W_WEAPON = (u8)(w < 59 ? w : 0);
    C.soul = (u8)(s < 0x38 ? s : 0);
    G.blue = SH_RECVALID ? REC[R_BLUE_SOUL] : 0;      /* m8 24 */
    /* m8 32, 33: the yellow soul (Undine, Skula: soma.c's water) and Galamoth, ability soul 5, owned and switched on
     * as hero.c reads the others (life.c's room damage). */
    WTR[0] = SH_RECVALID ? REC[R_YELLOW_SOUL] : 0;
    WTR[1] = (u8)(SH_RECVALID && (REC[R_ABIL_OWN + 2] >> 4 & 0x0F) && (REC[R_ABIL_ON] >> 5 & 1));
    /* Lane SX, round R2 (sox.c, m14-sox.md 5.2; granted 2026-11-22): his souls taken by the core X at the mimic fight's
     * end, until they fly back at the Omega (bit 1 of his record's status byte +8): his red, blue and yellow souls as
     * none; his record keeps what he wears, and his ability souls (Galamoth's flag above) stay. */
#ifndef SOX_MUT_NO_LOCK
    if (SH_RECVALID && (REC[0x10 + 0x190 + 8] & 2)) {
        C.soul = 0;
        G.blue = 0;
        WTR[0] = 0;
    }
#endif
    C.gfx = sa_aria_weapons[(u32)W_WEAPON * 28 + 0x12];
    C.loaded = 1;
    sc_bal();                       /* m8 47: his figures from his stats and what he wears */
}

/* hero.c: a kill raised his level (his stats in REC changed): his figures again, and Aria's LEVEL UP sign
 * (m8-soma-engine-r3 8, lv_begin below). */
static void lv_begin(void);
void sc_level_up(u32 levels)
{
    sc_bal();
    if (levels)
        lv_begin();
}

/* Start of every frame of soma_update: advance the attack state. Non-zero while control is withheld (P+1 .. P+N). */
u32 sc_tick(void)
{
    if (*(volatile u8 *)0x030065F2) {   /* Lane O2 (souls.c struct O2 +0x32, m8-soma-souls.md 15): Succubus's heal */
        extern void souls_succubus(void);
        souls_succubus();
    }
    if (C.t && ++C.t > (u32)C.n + 1) {
        C.t = 0;
        C.kind = 0;
    }
    return C.t != 0;
}

u32 sc_busy(void) { return C.t != 0; }

/* m8-soma-engine-r3 1: the attack state itself runs (frames P .. P+N-1; not the frame after, P+N). */
u32 sc_attacking(void) { return C.t && C.t <= C.n; }

/* m8-soma-engine-r3 1 (soma.c bd_cancel): L during the attack state. Aria's attack state takes it on a ground swing
 * (state 1 without its in-air and crouched flags, cvaos 0x0801C618), from the frame after the press to the state's
 * last (P+1 .. P+N-1; on P+N the state is ending and L is lost), whatever the weapon: measured on all nine swing classes,
 * and on a swing begun in the air once it has landed and gone on. Not a throw (Aria's state 2) or a crouched swing. The
 * swing ends here; its blade, box and shot go with it. Returns 1 if it ended. */
u32 sc_bd_cancel(void)
{
    /* Round 6 (the lead, 2026-11-20: "In Aria, red souls can't be backdash cancelled, however, if a red soul is used
     * in-mid air, the player can cancel the landing lag by backdashing upon landing. Implement this as in Aria";
     * m8-soma-engine-r6.md 1): a throw takes no L, as Aria (measured in round 5, tools/spikes/soma-mode/upb_again.py
     * CANCEL=3,41 ABIL=1: the spear's, Mandragora's, the Merman's and the bone's state 2 run their 23 frames, every L
     * lost). Round 5's rule (the ground throw, kind 4, cancelled on the swing's frames) is gone; an air throw ends at
     * its landing instead (sc_landed). */
    if ((C.kind != 1
#ifdef SOMA_MUT_BDC_THROW_ON        /* the soma-bdcancel check's breakage: round 5's rule, the ground throw cancelled */
         && C.kind != 4
#endif
        ) || !C.t || C.t > C.n)
        return 0;
    C.t = 0;
    C.kind = 0;
    return 1;
}

void sc_cancel(void)
{
    C.t = 0;
    C.kind = 0;
}

/* The swing clock for the hit window and the blade: 1 on P ... N, else 0. */
u32 sc_swing_clock(void)
{
    return (C.kind >= 1 && C.kind <= 3 && C.t <= C.n) ? C.t : 0;     /* (a throw has no blade and no swing box) */
}

/* Lane W, 2026-11-21 (a marked lane-W hook; m8-soma-weapons.md 20): Valmanway's whip begins (soma.c swing_start). It is
 * no swing (no attack state, his animation left alone, as Aria's), but its hits are worth what a swing's are. */
void sc_whip_worth(void)
{
    u32 w = weapon_worth();
    W_ATK = (u8)(w > 255 ? 255 : w);
}

/* A swing starts (soma.c swing_start): cls is the weapon's class as the unit knows it (0..2), stance 0 ground, 1 air,
 * 2 crouched. */
void sc_swing_begin(u32 cls, u32 stance)
{
    /* lane W, W2 (weapons.c, m8-soma-weapons.md 10): Aria's own table by class and record +0x16, not SWING_ANIM */
    extern u32 sw_anim(u32 stance);
    extern u32 sw_end_anim(u32 crouched);
    /* m8 47: the swing's worth is Aria's (his ATK, kind 3), in place of the weapon's own ATK that soma.c swing_start
     * put in WeapState +2 just before (swing_hit divides it by the scale) */
    u32 w = weapon_worth();
    (void)cls;
    W_ATK = (u8)(w > 255 ? 255 : w);
    C.kind = (u8)(1 + stance);
    C.anim = (u8)sw_anim(stance);
    C.endAnim = stance == 1 ? 0xFE : (u8)sw_end_anim(stance == 2);
    C.n = (u8)anim_len(C.anim);
    C.start = 0;
    C.t = 1;
}

/* He landed (soma.c, the frame the feet reach ground). Sword class: the swing is over, as measured. The other
 * classes go on as a ground swing (Aria changes to the ground animation part-way; that change is not built). */
u32 sc_landed(u32 cls)
{
#ifdef SOMA_MUT_THROW_LAND_ON       /* the soma-bdcancel check's breakage: the air throw goes on, as before round 6 */
    if (C.kind == 5) {
        C.kind = 4;
        C.endAnim = 0xFF;
        return 0;
    }
#else
    if ((C.kind == 4 || C.kind == 5) && C.t
        && !*(volatile u8 *)0x03006DD4) {   /* (soma.c struct Body +0: a body soul's pose has its own landing rule,
                                             * lane O5's, which runs first) */
        /* Round 6 (m8-soma-engine-r6.md 1 and 3): Aria ends a throw (its state 2) on the frame he lands, whatever the
         * soul: the landing (13) shows from that frame and takes his keys as any landing does: L back-dashes, B swings,
         * A jumps, a direction walks (measured, tools/spikes/soma-mode/air_throw_land.py: the spear, the Skeleton's
         * bone and Mandragora, thrown 2 to 20 frames before the landing; lane O5 measured the same for Balore).
         * Before, the throw went on as a ground throw for the rest of its frames (ASSUMED then, not measured). The
         * soul thrown flies on. Returns 1: soma.c's landing frame is then an ordinary one for his pose. */
        C.t = 0;
        C.kind = 0;
        return 1;
    }
#endif
    if (C.kind != 2)
        return 0;
    {
        /* lane W, W2 (weapons.c, m8-soma-weapons.md 12): Aria goes on with the ground animation at the same entry and
         * tick when the weapon's record says so (+0x10 bit 0x2000), whatever its class; otherwise the swing ends */
        extern u32 sw_lands_on(void);
        extern u32 sw_anim(u32 stance);
        extern u32 sw_end_anim(u32 crouched);
        extern u32 sw_land_n(u32 anim, u32 t, u32 entry, u32 tick);
        (void)cls;
        if (!sw_lands_on()) {
            C.t = 0;
            C.kind = 0;
        } else {
            volatile u8 *an = (volatile u8 *)0x03006070;    /* soma_gfx.c struct Anim: anim, entry, timer */
            C.kind = 1;
            C.endAnim = (u8)sw_end_anim(0);
            C.anim = (u8)sw_anim(0);
            C.n = (u8)sw_land_n(C.anim, C.t, an[1], an[2]);
            C.start = 1;            /* soma_gfx.c: change to it keeping the entry and tick */
        }
    }
    return 0;
}

/* True while the attack state holds him on the ground (no walk, turn, jump or crouch change). */
u32 sc_ground_lock(void) { return C.t && C.kind != 2 && C.kind != 5; }

/* Aria's slide to rest: 0.25 px/frame off the stored velocity. */
s32 sc_slow(s32 v)
{
    if (v > 256)
        return v - 256;
    if (v < -256)
        return v + 256;
    return 0;
}

u32 sc_fr(u32 set)
{
    u32 was = C.fr;
    C.fr = (u8)set;
    return was;
}

/* MP comes back 1 every 64 frames up to his maximum (measured in Aria with a new Soma: 68 to 80 in 12 x 64 frames).
 * Round 5 (the lead, 2026-11-20: "Is rune ring working? IT didn't seem to grant increased MP regeneration speed"; it
 * was not: m9-soma-menu.md 9.4): with the Rune Ring worn (accessory byte 0x29, player block +0x11) 1 every 16 frames,
 * as Aria's (vanilla 0x08021BDC-0x08021C10, read: the accessory against 0x29, then the frame count & 0x0F, else &
 * 0x3F; measured with tools/spikes/soma-menu/rune_ring.py: 1 MP every 16 frames with the ring, every 64 without,
 * the same whether the byte is written or Aria's menu equips it, so Aria reads the worn byte every frame). */
#define RUNE_RING 0x29
/* Round 6's third batch (the lead, 2026-11-21: "Add the Hard Mode and Boss Rush items and Chaos Ring to the 100% file
 * and to the rando pool"; m8-soma-pickups.md 50): with the Chaos Ring worn (accessory byte 0x2C) his MP is set to his
 * maximum every frame, after the regeneration, as Aria's (vanilla 0x08021C12-0x08021C2A, read: the accessory against
 * 0x2C, then MP = maximum MP, whatever the branch before it did; measured with tools/spikes/soma-menu/chaos_ring.py:
 * MP 0 and MP 7 both back at 200 of 200 by the next frame, the store at 0x08021C2A, the regeneration again with the
 * ring off). */
#define CHAOS_RING 0x2C
void sc_mp_regen(void)
{
    u32 max = SH_MAXMP ? SH_MAXMP : SOMA_FRESH_MP, every = 63;
#ifndef SC_MUT_NO_RUNE      /* the soma-menu-r5 check's breakage: the Rune Ring does nothing, as before */
    if (SH_RECVALID && REC[0x10 + 0x11] == RUNE_RING)
        every = 15;
#endif
#ifndef SC_MUT_NO_REGEN     /* the soma-combat check's deliberate breakage: no MP comes back (as before stage 4) */
    if ((S_FRAMES & every) == 0 && S_MP < max)
        S_MP++;
#endif
#ifndef SC_MUT_NO_CHAOS     /* the soma-menu-r5 check's breakage: the Chaos Ring does nothing, as before */
    if (SH_RECVALID && REC[0x10 + 0x11] == CHAOS_RING)
        S_MP = max;
#endif
    if (*(volatile u8 *)0x030065E4) {
        /* Lane O2 (souls.c, m8-soma-souls.md 11): Wooden Golem's MP, Giant Worm's HP, only while the yellow soul is
         * one of the two (struct O2 +0x24, set by sc_resolve): an ordinary frame costs one byte test */
        extern void souls_regen(void);
        souls_regen();
    }
}

static int solid(s32 ysub, s32 xsub)
{
    extern u32 soma_clip_kind(s32 ysub, s32 xsub);  /* soma.c (round 4): Fusion's answer, air and solid read directly */
    if (xsub < 0 || ysub < 0)
        return xsub < 0;
    if (ysub >= (s32)(*(volatile u16 *)(sa_gBackgroundsData + 0x1E)) * 64)
        return 1;
    return (int)soma_clip_kind(ysub, xsub);
}

#define SPRITE_STATUS_HIDDEN (1u << 13)              /* mf include/constants/sprite.h */
#define SPRITE_STATUS_IGNORE_PROJECTILES (1u << 15)

/* ---- m8 44: Aria's damage numbers over what he hits ----
 * Aria (tools/spikes/soma-mode/dmgnum.py, Soma's swing at a zombie of 00-03; cvaos sub_08042B8C makes the number,
 * sub_08042DE8 moves it, read): its digits are the 8 x 8 tiles of Aria's common sheet at vanilla 0x081C1DF8 + 0x20 x d
 * (two colours, 0xC an outline and 0xF white, Aria's OBJ row 6), drawn one entry a digit, 5 px apart; it rises 0.5 px
 * a frame, is hidden on every other frame from its 22nd and is gone after its 27th. On the station the figure is the
 * health his hit took from the sprite (Fusion's units: a Reading for the lead, section 46 of m8-soma-mode.md). Its
 * digits are put together into two tiles a number (up to three digits of 5 px), at most three numbers at once in lane
 * E's free tiles (0x9D-0x9E, 0xBD-0xBE, 0x9F with 0xBF), coloured with the nearest of Fusion's OBJ row 3 (the HUD's;
 * it does not flash with him), and drawn centred on the middle of the sprite's hitbox (ASSUMED: Aria's own place,
 * its entity's position, was not related to the enemy's picture). */
extern const u8 sa_aria_digit_tiles[];
struct Num {                /* 8 bytes */
    s16 x;                  /* +0 middle, pixels in the room */
    s16 y2;                 /* +2 top, half pixels in the room */
    u16 val;                /* +4 the figure */
    u8 age;                 /* +6 1 on the frame it is made, 0 none */
    u8 pad;
};
struct Nums {               /* at 0x030064E0 (lane E's round-2 reserve) */
    struct Num n[3];        /* +0 */
    u8 cOut, cIn;           /* +18 row-3 colours for Aria's 0xC and 0xF */
    u8 made;                /* +1A numbers made (diagnostic) */
    u8 next;                /* +1B the one to replace when all three are out */
};
#define NUM (*(volatile struct Nums *)0x030064E0)
#define NUM_LIFE 27
#define NUM_BLINK 22
static const u8 NUM_TILE[3][2] = { { 0x9D, 0x9E }, { 0xBD, 0xBE }, { 0x9F, 0xBF } };
#define PAL_ROW3 ((volatile u16 *)(0x05000200 + 0x60))

static u32 nearest3(u16 c)
{
    u32 i, best = 1, bd = 0xFFFFFFFF;
    for (i = 1; i < 16; i++) {
        u16 p = PAL_ROW3[i];
        s32 dr = (s32)(p & 31) - (s32)(c & 31), dg = (s32)((p >> 5) & 31) - (s32)((c >> 5) & 31);
        s32 db = (s32)((p >> 10) & 31) - (s32)((c >> 10) & 31);
        u32 d = (u32)(dr * dr + dg * dg + db * db);
        if (d < bd) {
            bd = d;
            best = i;
        }
    }
    return best;
}

/* Round 4 (the lead, 2026-11-19: "Remove visible damage numbers"; m8-soma-engine-r4.md 3): no number is made on the
 * station. The numbers of m8 46 are kept only behind SOMA_MUT_NUMBERS, the soma-faults check's breakage (part N), so
 * that nothing of them runs on an ordinary frame (their step, copy and drawing are left out with them); Aria's own
 * numbers in the castle are Aria's and stay. */
static void num_spawn(volatile u8 *s, u32 val)
{
    u32 k;
    volatile struct Num *n;
#ifndef SOMA_MUT_NUMBERS        /* the soma-faults check's breakage: the numbers of m8 46, as before round 4 */
    (void)s;
    (void)val;
    (void)k;
    (void)n;
    return;
#else
    for (k = 0; k < 3 && NUM.n[k].age; k++)
        ;
    if (k == 3) {
        k = NUM.next;
        NUM.next = (u8)((k + 1) % 3);
    }
    n = &NUM.n[k];
    n->x = (s16)((*(volatile u16 *)(s + 4) + ((*(volatile s16 *)(s + 0x0E) + *(volatile s16 *)(s + 0x10)) >> 1)) >> 2);
    n->y2 = (s16)(((*(volatile u16 *)(s + 2) + ((*(volatile s16 *)(s + 0x0A) + *(volatile s16 *)(s + 0x0C)) >> 1)) >> 2) * 2);
    n->val = (u16)(val > 999 ? 999 : val);
    n->age = 1;
    NUM.cOut = (u8)nearest3(0x14C9);    /* Aria's row 6, colour 0xC (read from its OBJ palette in the castle) */
    NUM.cIn = (u8)nearest3(0x7FFF);     /* colour 0xF */
    NUM.made++;
#endif
}

u8 sc_deal_damage(u8 slot, u16 damage)
{
    volatile u8 *s = sa_gSpriteData + (u32)slot * 0x38;
    u16 before = *(volatile u16 *)(s + 0x14), after;
    u8 r = sa_ProjecileDealDamage(slot, damage);
    after = *(volatile u16 *)(s + 0x14);
    if (after < before)
        num_spawn(s, before - after);
    return r;
}

static void nums_step(void)
{
    u32 k;
#ifndef SOMA_MUT_NUMBERS
    return;
#endif
    for (k = 0; k < 3; k++)
        if (NUM.n[k].age && ++NUM.n[k].age > NUM_LIFE + 1)
            NUM.n[k].age = 0;
}

/* ---- m8 47: his attack and defence from what he wears, and what each attack of his is worth, as Aria computes them
 * (docs/design/m8-soma-mode.md 47; tools/spikes/soma-mode/balance.py measured every rule below in the castle).
 *  - His figures (cvaos sub_0804AD9C and sub_0804ACD4, read): for the weapon (player block +0x0C, Aria's weapon table,
 *    28 bytes a record), the armour (+0x10) and the accessory (+0x11; armour and accessories are one table, 20 bytes a
 *    record), 0xFF none: their +0xA (ATK) and +0xB (DEF) are summed and their signed +0xC to +0xF added to STR, CON,
 *    INT and LCK; then (sub_08021C44, sub_08021F64, sub_08021F84) ATK = STR + the ATK summed and DEF = CON / 2 + the
 *    DEF summed, never under 0. A new Soma: ATK 15, DEF 11 (the constant this replaces).
 *  - What an attack is worth before the enemy's own DEF and weaknesses (sub_08021530, read): the weapon ATK x Aria's
 *    attack-kind table [3] / 16 (the table is read from the image; [3] is 16); a red soul (STR x its multiplier / 10 +
 *    INT / 4 + 6 x its multiplier) / 16, the multiplier at its record's +0xA; a blue soul or the dash B + (B / 8) x
 *    (INT / 2), B set by the soul's own code (measured: Buer 12, Black Panther 8).
 * Not as Aria: the yellow soul's changes to his figures (sub_08031FC4) and the curse's quartering are not applied (no
 * yellow soul of the station changes them yet: ASSUMED; the station gives no curse); Aria's x 0.8 of its flag
 * +0x60+0xA1 bit 4 is not applied (ASSUMED the hard mode). On the station the Aria figure goes through the unit's scale
 * (numbers.h SOMA_DMG_OUT_K, boss.c's for bosses) into Fusion health, with the remainder kept per sprite; a red soul's
 * is first scaled to Samus's missile (red_worth, m8-soma-engine-r3 4). */
extern const u8 soma_a_armour[];                /* Aria's armour and accessory records, 45 x 20 B */
extern const u16 sa_aria_attack_kinds[];        /* Aria's attack-kind multipliers, 16ths (sub_08021530's table) */
struct Bal {                /* at 0x030064D4 (soma.c struct Fault +4..+F, lane E's) */
    u16 atk, def;           /* +0 +2 his ATK and DEF */
    u16 str, intl;          /* +4 +6 his STR and INT with what he wears */
    u16 blueDealt;          /* +8 Fusion damage dealt by Buer's wheels, the dash and Mandragora (diagnostic) */
    u8 blueHits;            /* +A their hits (diagnostic) */
    u8 computed;            /* +B times computed (diagnostic) */
};
#define BAL (*(volatile struct Bal *)0x030064D4)
#define CD ((volatile u8 *)0x030063DC)  /* 24 bytes: frames before a blue soul's touch hurts that sprite slot again */
/* Lane O2, round 6 (blues.c Persephone, m8-soma-souls.md 50.1; the lead, 2026-11-20: "Persephone: Only sprites with
 * health"): the sprites with health the souls' attacks have hit (attack_box, one a sprite a hit; wraps). */
#define BLUE_MET (*(volatile u8 *)0x03006EE1)
/* Lane O2, round 6 (blues.c Sky Fish, m8-soma-souls.md 50.3): his STR raised by its prayer, while the rise lasts (0 none);
 * Aria adds it to his STR each frame (SkillSkyFishUse), so his red souls' and the kick's STR take it too. */
#define SF_STR (*(volatile u8 *)0x03006EE2)
/* m8-soma-engine-r3 3: the red souls' own wait per sprite slot, as Aria's enemies keep one per attack kind (kind 5, the
 * red souls; kind 6, the blue, is CD above) in their hit lists; in lane E's round-3 reserve. Counted down only while
 * one runs (RW_LEFT), so that an ordinary frame costs one test (lane W's heaviest swing is within a few cycles of
 * Fusion's frame: m8-soma-engine-r3 2.3). */
#define RW ((volatile u8 *)0x030067C8)          /* 24 bytes: frames before a red soul meets that sprite slot again */
#define RW_LEFT (*(volatile u8 *)0x030067E0)    /* frames before every wait of RW has run out */
#define RW_HITS (*(volatile u8 *)0x030067E1)    /* the Slime's hits (diagnostic) */
/* Aria: an enemy a red soul meets is not met by a red soul again for EwramData +0x1307D + 1 frames (sub_08041864 puts
 * the kind in its hit list with that wait; sub_08042088 skips a kind in the list; sub_080426B0 counts it down after the
 * enemy's every update; cvaos asm code_08040A38.s, read), and the Slime's throw sets +0x1307D to 15 (SkillSlimeUse:
 * sub_08042A54(1, 0xF), read). Measured (tools/spikes/soma-mode/soul_door.py MODE=hit): a Slime held on a zombie hits it
 * every 16 frames for as long as it is held; a bounce changes nothing. */
#define SL_REHIT 16
/* Round 4, E15 (m8-soma-engine-r4.md 2): the spear's hit entity (cvaos sub_08025F70, made by SkillWingedSkeletonUse) sets
 * the wait to 20 (sub_08042A54(1, 0x14), read); measured (tools/spikes/soma-mode/rehit.py, a zombie of 00-03 kept in its
 * box): a hit every 21 frames, in flight and as long as the spear stands stuck in the ground. Mandragora sets 60
 * (sub_08042A54(1, 0x3C), read) and its box gives hits only while it screams (28 frames, measured: its +0x72 bit 1 set
 * from its state 2), so it meets an enemy once a throw, as the station's mask has it; and only one is out at a time. */
#define SP_REHIT 21
#define SL_FLASH_MAX 17                 /* the longest flash Fusion's ProjecileDealDamage gives a hit sprite */
#define BLUE_TOUCH_COOL 25              /* m8 48: Buer's wheels hurt one zombie every 25 frames (measured twice) */
#define BUER_BASE 12                    /* m8 48: Aria's +0x131C2 while Buer is out (measured) */
#define PANTHER_BASE 8                  /* m8 48: and while Black Panther is held */
/* Lane O2, round 6's playtest batch (m8-soma-souls.md 51.4, the multi-hit audit): Black Panther's own wait, Aria's 60
 * (SkillBlackPantherUse 0x0802E3DC: sub_08042A54(2, 0x3C), read; measured, a zombie held in its box hit on frames 1
 * and 62 of one dash), not Buer's 25 */
#ifndef SC_MUT_PANTHER_25           /* the soma-souls-dv check's breakage: Buer's wait, as before */
#define PANTHER_COOL 61
#else
#define PANTHER_COOL BLUE_TOUCH_COOL
#endif
#define WEAK_BEAM_BOMBS 2               /* mf WEAKNESS_BEAM_BOMBS */
#define WEAK_POWER_BOMB 0x10            /* mf WEAKNESS_POWER_BOMB */
#define WEAK_SPEED_SCREW 0x20           /* mf WEAKNESS_SPEEDBOOSTER_SCREW_ATTACK */
#define ON_MISSILE 0x100                /* E10: with `weak` to attack_box, a red soul's worth (red_worth), which takes the
                                         * same Fusion figure from a boss's sprite as from any other */
/* m8-soma-mode.md 61 (the lead, 2026-11-19: Catoblepas and Cockatrice, "the ice missile equivalent", with "Fusion's
 * freezing effect"): with `weak` to attack_box, a sprite weak to freezing is frozen as Fusion's Ice Missile freezes it
 * (mf projectile.c ProjectileIceMissileHitSprite and ProjectileIceMissileDealDamage, read): a sprite solid for
 * projectiles is frozen and not hurt (no sound); one weak to freezing alone (a Ripper) is frozen and not hurt; one the
 * soul hurts is hurt and frozen, and a hit that would kill it while it is not frozen leaves it 1 health and frozen; a
 * frozen one it would kill dies. Frozen: freezeTimer 60 x 4, standingOnSprite 0, paletteRow 15 - (spritesetGfxSlot +
 * frozenPaletteRowOffset), SOUND_FREEZE_SPRITE (0x146) not already playing, the flash 17 after a hit. Fusion's own
 * sprite code counts the timer down, thaws it and makes it standable meanwhile (mf sprite_util.c). */
#define ON_FREEZE 0x200
#define WEAK_FREEZE 0x40                /* mf WEAKNESS_CAN_BE_FROZEN */
/* The lead, 2026-11-19 (00-lead-directives.md, "the souls that are his logical Wave Beam; any soul hits a wave gate",
 * b380b82: "Allow any soul to hit it, from any angle, just no weapons from through the gate"; m8-soma-souls.md 7.4): a
 * gate's switch (mf sprites_AI/gate.c: SSPRITE_GATE_SWITCH, weak to beams and bombs) is met by any soul of his from
 * either side of its gate, as a beam (attack_box: every path through it is a soul's); his weapons (soma.c swing_hit)
 * never meet it from the gate's far side. His logical Wave Beam is a list of twelve souls in the logic's records
 * (m8-soma-mode.md 4, port-hero-gates.md 4), not a rule of play. ON_WAVE is the rule this replaced (red souls through
 * walls only), kept only for the soma-wave check's mutation `old`. */
#define ON_WAVE 0x400
#define ON_SCREW 0x800                  /* Lane R, round 5: with `weak` to attack_box, his Screw Attack (the Giant Ghost's
                                         * body): it alone hurts a sprite only Fusion's screw attack hurts (a Ripper) */
#define SSPRITE_GATE_SWITCH 0x0F        /* mf include/constants/sprite.h */
#define SP_SECONDARY 0x80               /* mf SP_SECONDARY_SPRITE */
#define SP_SOLID_PROJ (1 << 3)          /* mf SP_SOLID_FOR_PROJECTILES */
#define SP_IMMUNE_PROJ (1 << 6)         /* mf SP_IMMUNE_TO_PROJECTILES */
#define FREEZE_TIME (60 * 4)
#define SOUND_FREEZE_SPRITE 0x146
#define STONE_FREEZES (*(volatile u16 *)0x03006708)     /* souls.c struct Breath +8: sprites frozen (diagnostic) */

static u32 rd16r(u32 off) { return REC[off] | (u32)REC[off + 1] << 8; }

void sc_bal(void)
{
    s32 st[4] = { 10, 12, 11, 9 }, a = 0, d = 0, i, j;      /* a new game's (cvaos sub_08033CAC, measured) */
    u32 eq[3] = { 0, 0, 0xFF };                             /* the Knife, Casual Clothes, no accessory */
    if (SH_RECVALID) {
        for (i = 0; i < 4; i++)
            st[i] = (s32)rd16r(0x10 + 0x26 + 2 * i);
        eq[0] = REC[R_WEAPON];
        eq[1] = REC[0x10 + 0x10];
        eq[2] = REC[0x10 + 0x11];
    }
#ifndef SOMA_MUT_BAL_CONST      /* the soma-balance check's breakage: the constants of before (ATK = the weapon's, DEF 11) */
    for (i = 0; i < 3; i++) {
        const u8 *r;
        if (eq[i] == 0xFF || eq[i] >= (i ? 45u : 59u))
            continue;
        r = i ? soma_a_armour + eq[i] * 20 : sa_aria_weapons + eq[i] * 28;
        /* m8-soma-engine-r3 6 (E12): +0xA and +0xB are two bytes, ATK and DEF, for weapons too (cvaos sub_0804ACD4:
         * ldrb +0xA, ldrb +0xB; measured: Burtgang's 50 and 1 make a new Soma's ATK 60 and DEF 13), not one halfword
         * (306 for Burtgang) */
#ifndef SOMA_MUT_BAL_HALFWORD   /* the soma-balance check's third breakage: the weapon's +0xA read as a halfword */
        a += r[0xA];
        d += r[0xB];
#else
        a += i ? r[0xA] : (r[0xA] | r[0xB] << 8);
        d += i ? r[0xB] : 0;
#endif
        for (j = 0; j < 4; j++)
            st[j] += (signed char)r[0xC + j];
    }
    a += st[0];
    d += (s16)st[1] >> 1;
#else
    a = eq[0] < 59 ? sa_aria_weapons[eq[0] * 28 + 0xA] : 0;
    d = SOMA_DEF;
#endif
    BAL.atk = (u16)(a < 0 ? 0 : a);
    BAL.def = (u16)(d < 0 ? 0 : d);
    BAL.str = (u16)(st[0] < 0 ? 0 : st[0]);
    BAL.intl = (u16)(st[2] < 0 ? 0 : st[2]);
    BAL.computed++;
    {                               /* Lane O2 (souls.c, m8-soma-souls.md 11, 13): the yellow soul's figures, once here */
        extern void souls_bal(s32 con, u32 souls);
        souls_bal(st[1], SH_RECVALID ? rd16r(0x10 + 8) : 0);
    }
}

/* Integration of round 2: lane O's yellow stat souls (souls.c souls_def: CON + n gives DEF + n / 2, Aria's rule) on top
 * of his DEF from what he wears; life.c and soma.c take damage through this. */
extern u32 souls_def(u32 def);
extern u32 souls_swing_atk(u32 atk);
u32 sc_def(void) { return souls_def(BAL.def); }

/* The weapon's worth (kind 3). */
static u32 weapon_worth(void)
{
#ifdef SOMA_MUT_BAL_CONST
    return BAL.atk;
#endif
    /* integration of round 2: lane O's yellow stat souls (souls.c: STR + n gives ATK + n, Aria's ATK = STR + ...) */
    return souls_swing_atk(BAL.atk) * sa_aria_attack_kinds[3] / 16;
}

/* A red soul's worth (kind 5), its multiplier m, on the swing's scale (what SOMA_DMG_OUT_K turns into Fusion health).
 * m8-soma-engine-r3 4 (E10; the lead, 2026-11-18: "Make winged skeleton the strength of a single regular missile and
 * scale the other red soul strength from there"): Aria's own figure for the soul (sub_08021530, read: STR x m / 10 +
 * INT / 4 + 4m + 2m, in sixteenths; here before Aria's / 16, so that nothing is lost) over that figure for the Winged
 * Skeleton's spear of a new Soma (numbers.h SOMA_RED_AT_STR, SOMA_RED_AT_INT; the spear's multiplier read from the
 * image: 317), times what Samus's normal missile takes (numbers.h SOMA_RED_MISSILE). So a new Soma's spear is one
 * missile, every other red soul Aria's own proportion to the spear, and they grow with his STR and INT as in Aria.
 * attack_box takes it, with ON_MISSILE, as the same Fusion figure from a boss's sprite (a missile takes 10 from it too). */
static u32 red_worth(u32 m)
{
    u32 ms, ref;
#ifdef SOMA_MUT_BAL_CONST
    return m;
#endif
#ifdef SOMA_MUT_RED_OLD         /* the soma-redsouls check's breakage: Aria's figure / 16 through K, as before E10 */
    return ((u32)BAL.str * m / 10 + (BAL.intl >> 2) + m * 4 + m * 2) / 16;
#endif
    ms = sa_aria_red_souls[SOUL_WINGED_SKELETON * 16 + 10] | sa_aria_red_souls[SOUL_WINGED_SKELETON * 16 + 11] << 8;
    ref = SOMA_RED_AT_STR * ms / 10 + (SOMA_RED_AT_INT >> 2) + ms * 6;
    extern u32 souls_int(u32 intl);
    return ((u32)(BAL.str + SF_STR) * m / 10 + (souls_int(BAL.intl) >> 2) + m * 4 + m * 2) * (SOMA_RED_MISSILE * SOMA_DMG_OUT_K)
           / ref;                                   /* (Lane O2, round 6: + Sky Fish's rise) */
}

/* The lead, 2026-11-19 ("Give advanced red souls the ability to break Super Missile Gerons. This will be part of the
 * logic"): these red souls' hits carry Fusion's super-missile weakness besides the missile's, so they hurt a Super
 * Missile Geron (mf sPrimarySpriteStats: weak to super missiles, power bombs, the speed booster; not to missiles) as
 * Samus's super missile does. Aria's equipped bytes (name string 0xE2 + byte): Disc Armor, Nightmare, Werejaguar,
 * Weretiger, Beam Skeleton, Skull Millione, Giant Skeleton, Gladiator, Demon Lord, Flame Demon, Lightning Doll,
 * Valkyrie, Bomber Armor, Red Minotaur, Legion, Balore, Killer Mantle. Their worth stays their own (red_worth). None of
 * the 17 throws anything on the station yet (m8-soma-souls.md: each a piece to build); the rule is in the one path
 * every red soul's hit takes, so each has it when it is built. The blue Shadow Knight is the lead's 18th: built in
 * round 4 (lane O2, souls.c), its hits through blue_touch, whose WEAK_ANY holds the super missile's weakness. */
static const u8 SUPER_SOULS[17] = {30, 31, 35, 36, 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 53};

#ifdef SOMA_MUT_WAVE_OLD            /* the soma-wave check's breakage: the replaced rule, only red souls that pass walls */
static const u8 WAVE_SOULS[] = {3, 4, 5, 6, 7, 8, 11, 13, 22, 41};
#endif

static u32 red_weak(void)
{
    u32 i, w = WEAK_MISSILE | ON_MISSILE;
#ifndef SOMA_MUT_NO_SUPER_SOULS     /* the soma-fixes-1119d check's breakage: no red soul hurts a Super Missile Geron */
    for (i = 0; i < sizeof(SUPER_SOULS); i++)
        if (C.soul == SUPER_SOULS[i])
            w |= WEAK_SUPER;
#endif
#ifdef SOMA_MUT_WAVE_OLD
    for (i = 0; i < sizeof(WAVE_SOULS); i++)
        if (C.soul == WAVE_SOULS[i])
            w |= ON_WAVE;
#endif
    (void)i;
    return w;
}

/* m8-soma-souls.md 7.4: sprite s is a gate's switch and he stands on its gate's far side from it (the gate is the
 * switch's x; roomSlot 1 and 3 put the switch left of it, 2 and 4 right: mf GateSwitchInit, read). No weapon of his
 * meets it from there (soma.c swing_hit: the swing and a thrown weapon's shot); a soul does, from either side. */
u32 sc_gate_behind(volatile u8 *s)
{
    s32 hx, gx;
    if (s[0x1D] != SSPRITE_GATE_SWITCH || !(s[0x34] & SP_SECONDARY))
        return 0;
#ifdef SOMA_MUT_WAVE_BEHIND         /* the soma-wave check's breakage: hits from behind count, as before */
    return 0;
#endif
    hx = S_X >> 8;                  /* Fusion sub-pixels */
    gx = *(volatile u16 *)(s + 4);
    return (s[0x1E] & 1) ? hx > gx : hx < gx;
}

/* A blue soul's worth (kind 6), its base b. */
extern u32 souls_int(u32 intl);   /* Lane O2, round 6's batch (souls.c, m8-soma-souls.md 51.5): + the yellow soul's INT */
static u32 blue_worth(u32 b)
{
    return b + (b >> 3) * (souls_int(BAL.intl) >> 1);
}

/* One attack's frame against Fusion's sprites in the box l..r, t..b (Fusion sub-pixels): each sprite it meets that a
 * projectile could meet, once per bit of *mask (when given) or once per `cool` frames of wait[slot] (when not), is hurt by
 * `worth` through the unit's scale if its weakness has a bit of `weak` and it is not immune, as Fusion's projectiles
 * do (with ON_MISSILE in `weak`, a red soul's worth: the same Fusion figure from a boss's sprite, E10). Its experience on
 * a kill (hero.c). Returns the Fusion damage dealt. */
extern u32 boss_shielded(u32 slot, s32 l, s32 r, s32 t, s32 b, u32 need);  /* boss.c, m8-soma-mode.md 58 */
extern u32 boss_box_open(u32 slot, s32 l, s32 r, s32 t, s32 b, u32 kind);  /* boss.c, lane B round 6's batch (12.3) */
extern u32 boss_box_kick(u32 slot);
extern void boss_box_hit(u32 kind);
extern s32 boss_open_bottom(volatile u8 *s);    /* boss.c, lane B the final batch (m8-soma-bosses.md 14) */
extern void boss_open_hit(u32 slot, s32 t);
#define B6_ATTACK (*(volatile u8 *)0x03006F92)      /* boss.c struct B6 +0x12: the attack attack_box tests (BX_KICK) */
#define BX_KICK 1
extern void boss_turned(u32 slot);     /* boss.c, lane R round 5 */
extern void boss_not_weak(u32 slot);
extern u32 boss_any_weapon(u32 slot);
extern u32 sight_mantle_kills(u32 slot);               /* Lane O, round 6 (sight.c): Killer Mantle's list */
extern void sight_mantle_counted(u32 slot);
#define SOUL_KILLER_MANTLE 53                          /* Aria's equipped byte (string 0xE2 + 53 "Killer Mantle") */
extern void sa_SoundPlayNotAlreadyPlaying(u16 sound);   /* mf audio_wrappers.c (boss.c's) */

/* m8 61: sprite s frozen as Fusion's Ice Missile freezes it (ON_FREEZE above). */
static void sc_freeze(volatile u8 *s, u32 sound)
{
    s[0x33] = 0;                                    /* standingOnSprite */
    s[0x32] = FREEZE_TIME;                          /* freezeTimer */
    s[0x20] = (u8)(15 - (s[0x1F] + s[0x35]));       /* paletteRow: spritesetGfxSlot, frozenPaletteRowOffset */
    if (sound)
        sa_SoundPlayNotAlreadyPlaying(SOUND_FREEZE_SPRITE);
    STONE_FREEZES++;
}

/* Lane R, round 5 (soma.c swing_hit, Milican's Sword): sc_freeze for a sprite slot. */
void sc_freeze_slot(u32 slot, u32 sound)
{
    sc_freeze(sa_gSpriteData + slot * 0x38, sound);
}

/* Lane R, round 5 (elements.c, docs/design/m11-soma-elements.md): Aria's weak and resist on the station's table. Every
 * hit of a soul goes through attack_box with the attack's elements (`el`): a red soul's record +0x0C (spear_hits,
 * sc_red_hits, sc_stone_hits, Mandragora's and Bomber Armor's blasts), a blue soul's as its own code sets them
 * (blue_touch: Buer, Black Panther, Catoblepas, sc_blue_box's guardians), none for the dive kick (sc_kick_box: Aria's
 * kick is no weapon or soul hit, cvaos sub_0806B7D8 gives it no element: INFERRED). The rule changes the worth before
 * the scale; a Curse weakness adds a quarter of the sprite's health; each hit draws its effect (elemfx.c) by the index
 * the rule gives, and the call's highest index plays its song (sound.c), as Aria does for every hit. */
extern u32 soma_el_red(void);
extern void soma_el_set_attack(u32 el);
extern u32 soma_el_blue(u32 blue);
extern u32 soma_el_worth(u32 slot, u32 atk, u32 d);
extern u32 soma_el_bonus(u32 slot);
extern u32 soma_el_n(void);
extern void soma_efx_hit(u32 slot, u32 n, s32 l, s32 r, s32 t, s32 b);
extern void soma_snd_hit(u32 n);

static u32 attack_box(s32 l, s32 r, s32 t, s32 b, u32 worth, u32 weak, volatile u32 *mask, volatile u8 *wait,
                      u32 cool, u32 el)
{
    u32 i, kk, dmg, all = 0, sw, fz, gate, n, best = 0, hit = 0, wk, mk, open;
    /* Lane R, round 5 (boss.c boss_shielded): what this attack acts on, for the shields: its weakness bits, freezing,
     * Mega-X's any-weapon rule for a red soul, his Screw Attack */
    u32 need = (weak & 0x3F) | ((weak & ON_FREEZE) ? WEAK_FREEZE : 0) | ((weak & ON_MISSILE) ? 0x100 : 0)
               | ((weak & ON_SCREW) ? 0x200 : 0);
#ifdef SOMA_PICKUPS
    {   /* Lane P, round 6's playtest batch (pickups.c soma_pk_box): every soul's box breaks a standing canister */
        extern void soma_pk_box(s32 l, s32 r, s32 t, s32 b, u32 by);
        soma_pk_box(l, r, t, b, 3);
    }
#endif
    for (i = 0; i < 24; i++) {
        volatile u8 *s = sa_gSpriteData + i * 0x38;
        s32 sy, sx;
        if (!(*(volatile u16 *)s & 1) || (mask && (*mask & (1u << i))) || (!mask && wait[i]))
            continue;
#ifndef SOMA_MUT_SPEAR_ALL      /* the soma-faults check's breakage: the soul meets every sprite, as before */
        /* m8 44: as Fusion's projectiles (mf ProjectileCheckHittingSprite: (status & (EXISTS | HIDDEN |
         * IGNORE_PROJECTILES)) == EXISTS): a hidden sprite, or one that ignores projectiles (the Charge Core-X's closed
         * eye), is passed through */
        if (*(volatile u16 *)s & (SPRITE_STATUS_HIDDEN | SPRITE_STATUS_IGNORE_PROJECTILES))
            continue;
#endif
        if (*(volatile u16 *)(s + 0x14) == 0)
            continue;
        /* His attacks have waited out a sprite's flash since stage 4 (its invincibilityStunFlashTimer). Fusion's own
         * projectiles do not (mf ProjectileCheckHittingSprite: only its power-bomb stun, bit 7, read), and Aria's wait
         * alone times the Slime's next hit (m8-soma-engine-r3 3): the flash of an ordinary hit (Fusion's
         * ProjecileDealDamage sets 5, 9 or 17, read) does not hold it back, a longer window (lane B's bosses) does. */
#ifndef SC_MUT_SLIME_FLASH         /* the soma-slimehits check's second breakage: the flash holds the Slime back too */
        /* Lane O2, round 6's playtest batch (m8-soma-souls.md 51.4, the blue souls' multi-hit audit): a blue soul's
         * guardian wait (CD) is Aria's per-enemy wait alone too (cvaos sub_08041864 / sub_080421AC: the kind's own
         * slot in the enemy's hit list, no flash), so an ordinary flash does not hold it back either */
#ifndef SC_MUT_BLUE_FLASH           /* the soma-souls-dv check's breakage: the flash holds the blue souls back, as before */
        if (s[0x2C] && ((wait != RW && wait != CD) || (s[0x2C] & 0x80) || (s[0x2C] & 0x7F) > SL_FLASH_MAX))
#else
        if (s[0x2C] && (wait != RW || (s[0x2C] & 0x80) || (s[0x2C] & 0x7F) > SL_FLASH_MAX))
#endif
#else
        if (s[0x2C])
#endif
            continue;
        sy = *(volatile u16 *)(s + 2);
        sx = *(volatile u16 *)(s + 4);
        open = 0;
        if ((s[0x1D] == 0x31 || s[0x1D] == 0x6C) && (s[0x34] & 0x80))
            open = boss_box_open(i, l, r, t, b, B6_ATTACK);    /* Lane B, round 6's batch (boss.c, m8-soma-bosses.md
                                                                 * 12.3): B.O.X.'s centre through its wider opening */
        if (!open) {
            if (sx + *(volatile s16 *)(s + 0x0E) > r || sx + *(volatile s16 *)(s + 0x10) < l)
                continue;
            /* the final batch (boss.c boss_open_bottom, m8-soma-bosses.md 14): the Omega's weak point reaches lower for
             * his attacks */
            if (sy + *(volatile s16 *)(s + 0x0A) > b
                || (s[0x1D] == 0xC3 ? boss_open_bottom(s) : sy + *(volatile s16 *)(s + 0x0C)) < t)
                continue;
        }
        gate = 0;
        if (s[0x1D] == SSPRITE_GATE_SWITCH && (s[0x34] & SP_SECONDARY)) {
#ifndef SOMA_MUT_WAVE_OLD
            gate = WEAK_BEAM_BOMBS;         /* m8-soma-souls.md 7.4: any soul meets it as a beam, from either side */
#ifndef SOMA_MUT_PB_GATE            /* the soma-pt check's breakage: his Power Bombs open a gate, as before */
            /* Lane PT (the lead, 2026-11-21: "Power bombs are not supposed to activate wave gates"; m8-soma-souls.md
             * 43.5): his Power Bombs (Mandragora's and Bomber Armor's blasts, md_hit: Fusion's power bomb's weakness)
             * meet a switch as Fusion's own Power Bomb does: weak to beams and bombs alone (mf sSecondarySpriteStats),
             * it is not weak to WEAKNESS_POWER_BOMB, so ProjectilePowerBombHitSprite leaves it (read; measured with
             * Samus's Power Bomb on the station, tools/spikes/pt-notes/survey.py pbgate) */
            if (weak & WEAK_POWER_BOMB)
                gate = 0;
#endif
#else
            if (weak & ON_WAVE)
                gate = WEAK_BEAM_BOMBS;
            else if (sc_gate_behind(s))
                continue;
#endif
        }
        /* (the weakness read only when it is used: an armoured sprite needs it for a freeze alone; every cycle counts in
         * the station's heaviest frames, m11-soma-elements.md 12) */
        wk = (!(s[0x34] & ((1 << 3) | (1 << 6))) || (weak & ON_FREEZE)) ? sa_ProjectileGetSpriteWeakness((u8)i) : 0;
        sw = (s[0x34] & ((1 << 3) | (1 << 6))) ? 0 : wk & (weak | gate) & 0xFF;
#ifndef SOMA_MUT_RIPPER_ANY         /* the soma-shells check's breakage (ripper): any soul hurts it, as before */
        /* Lane R, round 5 (the lead, 2026-11-20: "Rippers are supposed to be immune to everything except Screw
         * Attack"): a sprite whose only damage weakness is Fusion's speed booster and screw attack (the Ripper, mf
         * sprite_data.c) is hurt by his Screw Attack alone (ON_SCREW: the Giant Ghost's body, Reading) and not by the
         * other souls that take "any weakness" (m8-soma-mode.md 60) */
        if (sw && (wk & 0x3F) == WEAK_SPEED_SCREW && !(weak & ON_SCREW))
            sw = 0;
#endif
#ifdef SOMA_CHG_MUT_MEGAX_SOULS     /* the soma-fixes-1119c check's breakage: his red souls hurt Mega-X, as before */
        /* the lead, 2026-11-19 ("Allow red souls to damage Mega Core X as well"): a red soul hurt Mega-X and its
         * shields (boss.c boss_any_weapon), charge-beam-only to Fusion, by its own figure on the boss scale; ended
         * 2026-11-21 ("Mega X: No, lets go only with charged weapon shots actually"; lane C, m13-charged-swing.md 13):
         * they take only his charged swing (soma.c swing_hit) */
        if (!sw && (weak & ON_MISSILE) && !(s[0x34] & ((1 << 3) | (1 << 6))) && boss_any_weapon(i))
            sw = 1;
#endif
        {   /* lane S (mirror.c, m12-sax-soma.md): every soul of his hurts the SA-X's Soma, on every base */
            extern u32 mirror_any_weapon(u32 slot);
            if (!sw && *(volatile u8 *)0x03006C41 && !(s[0x34] & ((1 << 3) | (1 << 6))) && mirror_any_weapon(i))
                sw = 1;
        }
#ifndef SOMA_MUT_OMEGA_SOULS_OLD    /* the sox-omega-souls check's breakage: the Omega's own weakness alone, as before */
        /* Lane SX (the lead, 2026-11-22: "Make the Omega Metroid weak to all soul abilities, so that the Mimic using
         * Lightning Doll is consistent"; m14-sox.md 12.3): after the X the Omega's weakness is the beam's alone (boss.c,
         * round 5), which his swing carries and no soul's attack does (a red soul's is the missile's). Now every attack
         * of his souls that comes here (red, blue, yellow, the dive kick) hurts it as his swing does, from the same
         * moment: its immune bit gone (before, nothing of his or hers hurts it). */
        if (!sw && s[0x1D] == 0xC3 && !(s[0x34] & (SP_SECONDARY | SP_SOLID_PROJ | SP_IMMUNE_PROJ)))
            sw = 1;
#endif
        /* Lane O, round 6 (the lead, 2026-11-20: "Killer Mantle: One-shot kill on: Gold Space Pirates, Kagos, Rippers,
         * Namihe, Fune, Gerubus, Powamp ... Regular damage on other enemies and bosses"; sight.c's list): Killer
         * Mantle's cape kills a sprite of the list at once, whatever its weakness (a Ripper's Screw Attack rule above
         * included); every other sprite takes its ordinary damage */
        mk = C.soul == SOUL_KILLER_MANTLE && (weak & ON_MISSILE) && sight_mantle_kills(i);
        if (mk)
            sw = 1;
        {   /* Lane S, round 6 (mirror.c mirror_sax_soul, m12-sax-soma.md 13; the lead, 2026-11-20): no soul of his hurts
             * the SA-X's monster, and only a red soul its Core-X */
            extern u32 mirror_sax_soul(u32 slot, u32 red);
            if (sw && !mirror_sax_soul(i, weak & ON_MISSILE))
                sw = mk = 0;
        }
        {   /* Lane B, round 6's batch (boss.c boss_core_x_soul, m8-soma-bosses.md 12.2; the lead, 2026-11-21: "Buer and
             * Mandragora (as bomb analogs) should not be able to damage Core-X. Only red souls"): a Core-X's shell or eye
             * takes a red soul's hit (the missiles' weakness), not Mandragora's or Bomber Armor's blast nor any blue
             * soul's or the kick's */
            extern u32 boss_core_x_soul(u32 slot, u32 red);
            if (sw && !boss_core_x_soul(i, (weak & ON_MISSILE) && (weak & WEAK_MISSILE) && C.soul != SOUL_BOMBER_ARMOR))
                sw = mk = 0;
        }
        fz = 0;
#ifndef STONE_MUT_NO_FREEZE         /* the soma-stone check's breakage: the two souls hurt as before, freeze nothing */
        if ((weak & ON_FREEZE) && !(s[0x34] & SP_IMMUNE_PROJ))
            fz = wk & WEAK_FREEZE;          /* m8 61: Fusion's Ice Missile's freeze */
#endif
        {   /* Lane M, batch 16 (mirror.c mirror_freeze_ok, m14-sox.md 15.6): the mirror's freeze lockout, hurt unfrozen */
            extern u32 mirror_freeze_ok(u32 slot);
            if (fz && *(volatile u8 *)0x03006C41 && !mirror_freeze_ok(i))   /* (mirror.c Mh +1) */
                fz = 0;
        }
        if (!open && (sw || fz || s[0x1D] == 0x74) && boss_shielded(i, l, r, t, b, need))
            continue;                       /* m8-soma-mode.md 58 (boss.c): a sprite nearer it cannot act on hides it */
        if (mask)
            *mask |= 1u << i;
        else {
            wait[i] = (u8)cool;
            if (wait == RW) {
                if (RW_LEFT < cool)
                    RW_LEFT = (u8)cool;     /* round 4: the longest wait running (the spear's 21, the Slime's 16) */
                RW_HITS++;
            }
        }
        if (fz && (s[0x34] & SP_SOLID_PROJ)) {
            if ((s[0x2C] & 0x7F) < 2)       /* mf ProjectileSetIsftForSolid */
                s[0x2C] = (u8)((s[0x2C] & 0x80) | 2);
            if (!s[0x32])
                sc_freeze(s, 0);            /* frozen, not hurt, no sound */
            continue;
        }
        if (!sw) {
            if (fz) {
                sc_freeze(s, 1);            /* weak to freezing alone (a Ripper): frozen, not hurt */
                continue;
            }
            boss_turned(i);                 /* Lane R, round 5 (boss.c): it answers as to her shot it cannot hurt */
            if (!(s[0x34] & ((1 << 3) | (1 << 6))))
                boss_not_weak(i);           /* m8 58 (boss.c): a blue X stops as for Samus's beam */
            continue;
        }
        if (open) {
            boss_box_hit(B6_ATTACK);        /* Lane B, round 6's batch: counted (boss.c struct B6) */
            if (B6_ATTACK == BX_KICK) {
                /* the lead: "10 Divekicks kill them": a tenth of the centre's health, nothing else of his figures */
                dmg = boss_box_kick(i);
                hit = 1;
                BLUE_MET++;
                sc_deal_damage((u8)i, (u16)dmg);
                all += dmg;
                if (*(volatile u16 *)(s + 0x14) == 0)
                    soma_hero_kill(i);
                continue;
            }
        }
        if (s[0x1D] == 0xC3)
            boss_open_hit(i, t);            /* the final batch (boss.c struct Ob): the Omega's weak point, counted */
        kk = boss_k(i);                     /* Lane B (boss.c): a boss's sprites take his damage on their own scale */
        dmg = soma_el_worth(i, el, worth);  /* Lane R: Aria's weak and resist, before the scale */
        n = soma_el_n();
        if (n > best)
            best = n;
        hit = 1;
        BLUE_MET++;                         /* Lane O2, round 6: a sprite with health hit (whatever the damage) */
#ifndef SOMA_EL_MUT_SOUL_NO_FX      /* the soma-elements check's breakage: his souls' hits draw nothing, as before */
        soma_efx_hit(i, n, l, r, t, b);
#endif
#ifndef SOMA_MUT_RED_OLD
        /* E10: a red soul takes its missile's figure from a boss's sprite too (Fusion's missile takes 10 from any
         * sprite weak to it, mf ProjectileNormalMissileHitSprite): its worth is put on the boss's scale first, so
         * that the remainder kept for the slot stays in that slot's own unit */
        if ((weak & ON_MISSILE) && kk != SOMA_DMG_OUT_K)
            dmg = dmg * kk / SOMA_DMG_OUT_K;
#endif
        dmg += W_FRAC[i];
        W_FRAC[i] = (u8)(dmg % kk);
        dmg /= kk;
        dmg += soma_el_bonus(i);            /* Lane R: a Curse weakness's quarter of its health */
        if (mk) {
            dmg = *(volatile u16 *)(s + 0x14);  /* Lane O, round 6: its whole health */
            sight_mantle_counted(i);
        }
        if (fz) {
            /* m8 61: hurt and frozen; a hit that would kill it unfrozen leaves it 1 health, frozen */
            u32 hp = *(volatile u16 *)(s + 0x14);
            if (dmg >= hp && !s[0x32])
                dmg = hp - 1;
            if (dmg) {
                sc_deal_damage((u8)i, (u16)dmg);
                all += dmg;
            }
            if (*(volatile u16 *)(s + 0x14) == 0) {
                soma_hero_kill(i);          /* a frozen one it kills dies, as from an Ice Missile */
                continue;
            }
            if ((s[0x2C] & 0x7F) < 17)
                s[0x2C] = (u8)((s[0x2C] & 0x80) | 17);
            sc_freeze(s, 1);
            continue;
        }
        if (dmg == 0)
            continue;
        sc_deal_damage((u8)i, (u16)dmg);   /* m8 44: and its damage number */
        all += dmg;
        if (*(volatile u16 *)(s + 0x14) == 0)
            soma_hero_kill(i);              /* m8: the kill's experience (hero.c) */
    }
    if (hit)
        soma_snd_hit(best);                 /* Lane R: the hits' element song (sound.c) */
    return all;
}

/* A blue soul's touch (Buer's wheels, the dash): counted for the checks. m8-soma-mode.md 60 (the lead, 2026-11-19:
 * "Make Blue souls valid damage options for enemies and bosses"): it hurts every sprite some weapon of Samus's can
 * hurt (any weakness of mf WEAKNESS_CHARGE_BEAM to WEAKNESS_SPEEDBOOSTER_SCREW_ATTACK), bosses on their own scale
 * (boss.c boss_k), no longer only those weak to the gate the soul opens (48); a sprite with no weakness (the blue X,
 * Zazabi's body) or immune takes nothing, as from Samus. */
/* Lane R, round 6's playtest batch (the lead, 2026-11-21: "Buer damages Super Missile Gerons and it shouldn't";
 * m11-soma-elements.md 17). "Some weapon of Samus's" is her ordinary ones: the beam, the charged beam and the missile
 * (mf WEAKNESS_CHARGE_BEAM, _BEAM_BOMBS, _MISSILES). Her super missile, power bomb and speed booster or screw attack are
 * the gates the logic counts, each his own soul's: a sprite that only they hurt (Fusion's Super Missile and Power Bomb
 * Gerons, the Ripper, Kago, Zoro cocoon, Powamp; sprite_data.c, read) is hurt only by an attack that carries that
 * weakness itself (the 17 super-missile red souls and Shadow Knight, red_weak and sc_blue_box; Mandragora's power bomb;
 * the Giant Ghost's and Black Panther's touch, screw_touch). A sprite her ordinary weapons hurt is hurt as before. */
#ifndef SOMA_MUT_GERON_ANY          /* the soma-swingscale check's breakage (geron): every weakness, as before */
#define WEAK_ANY 0x0B
#else
#define WEAK_ANY 0x3F
#endif
static void blue_touch(s32 l, s32 r, s32 t, s32 b, u32 base, u32 weak, u32 cool, u32 el)
{
    u32 d;
#ifdef SOMA_MUT_SOULS_HARMLESS  /* the soma-balance check's breakage: the souls hurt nothing, as before */
    return;
#endif
#ifndef SOMA_MUT_BLUE_GATE_ONLY     /* the soma-fixes-1119e check's breakage: the gate's weakness only, as before */
    weak = WEAK_ANY | (weak & (ON_FREEZE | WEAK_SUPER));   /* (Shadow Knight's super missile: sc_blue_box) */
#endif
    d = attack_box(l, r, t, b, blue_worth(base), weak, 0, CD, cool, el);
    if (d) {
        BAL.blueDealt += (u16)d;
        BAL.blueHits++;
    }
}

/* Lane O2 (souls.c, Shadow Knight): a guardian's box (Fusion sub-pixels), Aria's guardian worth for base `base`, a sprite
 * once every `cool` frames. */
void sc_blue_box(s32 l, s32 r, s32 t, s32 b, u32 base, u32 cool)
{
    /* Lane R: the blue soul out's elements; round 6's batch: Shadow Knight, the lead's 18th Super Missile Geron soul
     * (2026-11-19), carries the super missile's weakness */
    blue_touch(l, r, t, b, base, WEAK_ANY | (G.blue == SOUL_SHADOW_KNIGHT ? WEAK_SUPER : 0), cool, soma_el_blue(G.blue));
}

/* Lane O2 (souls.c, the dive kick, m8-soma-souls.md 10): his kick's box (Fusion sub-pixels) with Aria's attack kind 2
 * (sub_08021530: STR x 8 / 16, the yellow soul's STR in), every sprite a weapon of Samus's hurts (as the blue souls,
 * the lead's 2026-11-19 rule), each once a kick (mask); returns the sprites it newly met (hurt or not: the rebound). */
u32 sc_kick_box(s32 l, s32 r, s32 t, s32 b, volatile u32 *mask)
{
    extern u32 souls_yellow_stat(u32 e, u32 stat);
    u32 before = *mask, str = BAL.str + SF_STR + souls_yellow_stat(WTR[0], 0);   /* (round 6: + Sky Fish's rise) */
#ifdef SOMA_PICKUPS
    {   /* Lane P, round 6's playtest batch (pickups.c soma_pk_box): the dive kick breaks a standing canister */
        extern void soma_pk_box(s32 l, s32 r, s32 t, s32 b, u32 by);
        soma_pk_box(l, r, t, b, 4);
    }
#endif
    B6_ATTACK = BX_KICK;                /* Lane B, round 6's batch: B.O.X.'s centre takes a tenth a kick (boss.c) */
    attack_box(l, r, t, b, str * sa_aria_attack_kinds[2] / 16, WEAK_ANY, mask, 0, 0, 0);
    B6_ATTACK = 0;
    return *mask & ~before;
}

/* m8 61: a Catoblepas cloud's 20 x 20 box (souls.c), Fusion sub-pixels: Aria's blue-soul touch (SkillCatoblepasUse
 * sets its base +0x131C2 to 10 and the blue souls' wait to 30, read; Buer's 24 measured as a hit every 25 frames, so
 * 31 here, INFERRED) with Fusion's Ice Missile freeze. */
#define CATO_BASE 10
#define CATO_COOL 31
void sc_cloud_touch(s32 l, s32 r, s32 t, s32 b)
{
    blue_touch(l, r, t, b, CATO_BASE, WEAK_ANY | ON_FREEZE, CATO_COOL, soma_el_blue(SOUL_CATOBLEPAS));
}

static u32 num_digits(u32 v, u8 *d)
{
    u32 n = v >= 100 ? 3 : v >= 10 ? 2 : 1, i;
    for (i = n; i > 0; i--) {
        d[i - 1] = (u8)(v % 10);
        v /= 10;
    }
    return n;
}

/* Round 5 (m8-soma-engine-r5.md 3.3): Aria refuses a throw when its count of red soul entities (EwramData +0x131BE)
 * has reached the record's "most at once" (cvaos sub_08034624, read), and one throw can make more than one such entity
 * (measured, tools/spikes/soma-mode/upb_again.py, one throw each: its largest count). The station keeps a throw in one
 * slot, so it counts each slot as the entities Aria counts for it. */
#define CNT_AXE 0x14                    /* reds.c K_AXE: the axe and its two trail copies (3; its record allows 3) */
#define CNT_ARCHER 0x15                 /* reds.c K_ARCHER: the archer, and its arrow from frame 53 */
#define CNT_ARCHER_LIFE 64              /* the archer's animation (measured: the count 2 on frames 53-63, 1 from 64) */
#define CNT_THROW 0x18                  /* reds.c K_THROW: the shared thrower's variants but the Skeleton's */
#define CNT_BOMBER 2                    /* Bomber Armor's variant (its record's +0xE): 2 to 4 on frames 4-52, then 1 */
#define CNT_BOMB_FROM 4
#define CNT_BOMB_TO 52
static u32 aria_count(volatile struct Spear *sp, u32 variant)
{
#ifdef SOMA_MUT_COUNT_THROWS            /* the soma-faults check's breakage (part F): a throw counts one, as before */
    (void)sp;
    (void)variant;
    return 1;
#else
    u32 on = sp->on, arrow;
    if (on == 1 || on == 2)
        return 2;                       /* the spear and its hit entity (to the spear's last frame but one) */
    if (on == CNT_AXE)
        return 3;
    if (on == CNT_ARCHER) {             /* reds.c archer_step: vy's low byte the arrow (1 flying, 2 stuck), age frames */
        arrow = (u32)sp->vy & 0xFF;
        return (arrow == 1 || arrow == 2) && sp->age < CNT_ARCHER_LIFE ? 2 : 1;
    }
    if (on == CNT_THROW && variant == CNT_BOMBER)   /* (only 2 or more matters: its record allows 2) */
        return sp->age >= CNT_BOMB_FROM && sp->age <= CNT_BOMB_TO ? 2 : 1;
    return 1;
#endif
}

/* Lane O3 (m8-soma-souls.md 40.4; the lead, 2026-11-20: "bullet souls in midair despawn if the loadout changes, the
 * bullet itself should persist"): the red soul (Aria's equipped byte) each of his six slots was thrown with, in lane
 * O's round-5 IWRAM (0x03006DC4 + k). Each slot steps as its own soul (sc_souls_step puts it in C.soul for the slot's
 * step: its hits' worth, element and Super Missile weakness, its variant, souls.c's kind test), and his pictures, tiles
 * and row 2 are the soul that is out (out_soul: sc_draw, sc_transfer, sc_soul_palette), so a soul thrown before the
 * Doppelganger changes his set flies, hits and looks as itself to its end. OBJ space allows one soul's pictures at a
 * time (the red souls' tiles 0x80-0x9C and 0xA0-0xBC, row 2; no other row or tiles free: m3-heroes.md 6), so, **a
 * Reading**, the new set's soul cannot be thrown while the old one is out (UP+B is the swing, as at a soul's limit). */
#define SLOT_SOUL ((volatile u8 *)0x03006DC4)
/* the soul out when it is not the one he wears (0 when they are the same or none is out): kept by sc_souls_step, which
 * looks at every slot anyway (soma-boss-charge's bot tipped with a look at the slots in each of the three calls a frame
 * that read it) */
#define OUT_DIFF (*(volatile u8 *)0x03006DCA)
static u32 out_soul(void)
{
    u32 k;
    for (k = 0; k < 6; k++)
        if (C.sp[k].on && C.sp[k].on != MD_BLAST)
            return SLOT_SOUL[k];
    return 0;
}

/* Lane O3 (m8-soma-souls.md 40.1): a red soul's MP cost (Aria's equipped byte): its record's +6, Mandragora's 50 (the
 * lead, 2026-11-20), Bomber Armor's 50 (lane PB, the lead, 2026-11-26). The throw and his menu's MP box (amenu.c) both
 * take it here. */
u32 sc_red_cost(u32 soul)
{
#ifndef SC_MUT_MD_COST                  /* the soma-mandragora check's breakage: its record's 110, as before */
    if (soul == SOUL_MANDRAGORA)
        return MD_COST;
#endif
#ifndef SC_MUT_BA_COST                  /* the soma-reds-thrower check's breakage: its record's 80, as before */
    if (soul == SOUL_BOMBER_ARMOR)
        return BA_COST;
#endif
    return sa_aria_red_souls[soul * 16 + 6] | sa_aria_red_souls[soul * 16 + 7] << 8;
}

/* UP+B. Returns 1 when a soul was thrown (the attack state has started); 2 when nothing is thrown for a reason Aria
 * also refuses (no red soul, too little MP, as many out as the soul allows), where Aria swings the weapon instead
 * (m8 45: measured, tools/spikes/soma-mode/upb.py; cvaos src/code_08033CAC.c, the throw's tests, read: each returns to
 * the ordinary attack); 0 for a soul the unit does not have (Aria would throw it). grounded: 0 in the air, 1 on the
 * ground, 2 on the ground crouched (round 6's batch, sc_crouch_throw below), 3 from the Giant Bat's flight with no
 * pose (the final playtest notes, sc_bat_throw below). */
u32 sc_soul_throw(u32 grounded)
{
    const u8 *rec = sa_aria_red_souls + (u32)C.soul * 16;
    u32 cost, most, i, out = 0, slot = 6, free = 0, crouched = grounded == 2, bat = grounded == 3;
    volatile struct Spear *sp;
    extern u32 souls_red_kind(u32 soul);            /* Lane O (souls.c, m8-soma-souls.md 5): the other red souls */
    grounded = grounded != 0;
    if (C.soul != SOUL_WINGED_SKELETON && C.soul != SOUL_SLIME && C.soul != SOUL_MANDRAGORA
        && !souls_red_kind(C.soul)) {               /* none, or not built */
        C.refused++;
        return C.soul == 0 ? 2 : 0;
    }
#ifndef REDS_MUT_SWAP_ENDS
    if (out_soul() && out_soul() != C.soul) {       /* Lane O3 (40.4): another set's soul is still out */
        C.refused++;
        return 2;
    }
#endif
    cost = sc_red_cost(C.soul);                     /* Lane O3: Mandragora's 50 */
    most = rec[8];
    if (most > 6)
        most = 6;
    for (i = 0; i < 6; i++) {
        if (C.sp[i].on)
            out += aria_count(&C.sp[i], rec[0xE] | rec[0xF] << 8);     /* (round 5, lane E; lane O3: every slot out
                                                                         * holds his soul now, so its record's variant) */
        else {
            free |= 1u << i;
            if (slot == 6)
                slot = i;
        }
    }
#ifdef SOMA_MUT_UPB_FULL_NONE      /* the soma-faults check's breakage (part F): at the soul's limit UP+B does nothing */
    if (S_MP >= cost && out >= most) {
        C.refused++;
        return 0;
    }
#endif
    /* Round 5 (m8-soma-engine-r5.md 3.2): Aria measured again: at the soul's limit (the Merman's drops, Mandragora, the
     * Skeleton's three bones, the Axe Armor's axe out) the press is the ordinary swing, as with too little MP; round 3's
     * "neither throws nor swings" (m8-soma-souls.md 6) was not what its own spike shows. */
    if (S_MP < cost || out >= most || slot == 6) {
        C.refused++;
        return 2;
    }
    S_MP -= cost;
    C.lastCost = (u16)cost;
    C.thrown++;
    sp = &C.sp[slot];
    SLOT_SOUL[slot] = C.soul;                       /* Lane O3 (40.4) */
    sp->right = (DIR & KEY_RIGHT) != 0;
    /* from the whole pixel he stands on, as Aria (measured: his x 172.25, the spear's 160.0) */
    sp->x = ((S_X >> 10) << 10) + (sp->right ? SP_FRONT : -SP_FRONT);
    sp->y = ((S_Y >> 10) << 10) - SP_UP;
    sp->vy = SP_VY0;
    sp->age = 0;
    sp->drawn = 0;
    sp->on = 1;
    if (C.soul == SOUL_SLIME) {
        u32 a = 0x1000 + ((S_FRAMES * 0x9E37u) >> 6 & 0x3FF);     /* Aria: 0x1000 + RandomNumberGenerator() & 0x3FF */
        sp->x = ((S_X >> 10) << 10) + (sp->right ? SL_FRONT : -SL_FRONT);
        sp->y = ((S_Y >> 10) << 10) - SL_UP;
        sp->vy = (s32)((u32)SL_LIFE << 16 | (sp->right ? a : 0x8000 - a));
        sp->on = SL_ON;
    } else if (C.soul == SOUL_MANDRAGORA) {
        extern void soma_snd(u32 ev);
        sp->x = ((S_X >> 10) << 10) + (sp->right ? MD_FRONT : -MD_FRONT);
        sp->y = ((S_Y >> 10) << 10) - (crouched ? MD_UP_CROUCH : MD_UP);
        sp->on = MD_ON;
        soma_snd(10);                   /* m8-soma-engine-r3 7: Aria's 0xDF (sound.c SOMA_SND_MANDRAGORA) */
    } else if (souls_red_kind(C.soul)) {            /* Lane O (souls.c): its place and kind */
        extern void souls_red_begin(volatile struct Spear *sp, u32 soul, s32 hx, s32 hy);
        souls_red_begin(sp, C.soul, (S_X >> 10) << 10, ((S_Y >> 10) << 10) + (crouched ? CROUCH_LOW : 0));
        for (i = 0; i < 6; i++)                     /* Lane O3: the other slots it took (the Ghost's second spirit, */
            if ((free >> i & 1) && C.sp[i].on)      /* the Tiny Devil's blades) are its soul's too */
                SLOT_SOUL[i] = C.soul;
    }
    C.hitMask[slot] = 0;
#ifndef SC_MUT_EGG_POSE             /* the soma-bat-egg check's breakage: the throw's pose from the bat, as UP+B's */
    if (bat)
        return 1;                   /* sc_bat_throw: no pose, his state and picture the bat's (Aria's sub_08019478 with
                                     * its second argument 1 returns here) */
#else
    (void)bat;
#endif
    C.kind = grounded ? 4 : 5;
#ifdef SOMA_MUT_THROW_AIR_22        /* the soma-bdcancel check's breakage: the ground throw's pose in the air, as before */
    C.anim = AN_THROW;
#else
    C.anim = grounded ? AN_THROW : AN_THROW_AIR;    /* round 6 (m8-soma-engine-r6.md 3): Aria's 49 in the air */
#endif
    C.endAnim = grounded ? 0xFF : 0xFE;
    C.n = (u8)anim_len(C.anim);
    if (crouched)
        C.anim = AN_CROUCHED;       /* round 6's batch: **Reading:** he holds his crouch for the throw's 23 frames (Aria
                                     * has no crouched throw animation); after them he is simply crouched */
    C.t = 1;
#ifndef REDS_MUT_BODY_NONE          /* the soma-reds5f check's breakage: these souls do not move him (the throw's pose) */
    {
        /* Lane O5 (m8-soma-souls.md 40.29): a red soul whose record's use type (+4) is not 0 moves HIM (Aria's UseSoul,
         * cvaos sub_08019478, read): his pose is Aria's table 0x080E1918 by that type and the stance (Werejaguar 79,
         * Weretiger 78, Balore 80, in the air as on the ground), and soma.c gives him its speed and its time with no
         * damage. The Weretiger's pounce from the ground ends in the air: the frame after its pose is the ordinary
         * one (Aria shows 12 there, measured). */
        u32 use = rec[4] | rec[5] << 8;
        if (use && use < 4) {
            extern const u8 soma_a_soul_pose[];
            extern void soma_body_begin(u32 use, u32 grounded, u32 anim);
            C.anim = soma_a_soul_pose[2 * use + !grounded];
            C.n = (u8)anim_len(C.anim);
            if (use == 1 && grounded)
                C.endAnim = 0xFE;
            soma_body_begin(use, grounded, C.anim);
        }
    }
#endif
    return 1;
}

/* Round 6's playtest batch (m8-soma-engine-r6.md 11; the lead, 2026-11-21: "I still wasn't able to deploy Mandragora
 * when crouched with Up + B (down was not needed to hold because this ability is specific to when Soma is stuck in 1
 * tile tall gaps)"; his option 4 of 2026-11-20). soma.c calls this for UP+B, DOWN not held, while a ceiling one tile
 * over the floor keeps him crouched: Mandragora is thrown from the crouch (the ordinary ground throw: its cost, limit
 * and 23 frames; MD_UP_CROUCH). Lane PB, batch 14 (the lead, 2026-11-26: "Bomber Armor needs to be useable while
 * crouched"): Bomber Armor too, its bomb made CROUCH_LOW lower than standing (8 px ahead, 12 up). Any other red soul
 * returns 2: Aria's crouched swing, as the lead answered for them on 2026-11-20 ("Only the red souls that Aria allows to
 * throw from a crouch": none, 2.4). With room to stand, UP+B from a crouch stands him and throws on that frame, as
 * Aria (soma.c). 1 thrown, 2 not (the swing). */
u32 sc_crouch_soul(void)
{
    return C.soul == SOUL_MANDRAGORA
#ifndef SOMA_MUT_CROUCH_BA_SWING    /* the soma-mandragora check's breakage: Bomber Armor swings there, as before */
        || C.soul == SOUL_BOMBER_ARMOR
#endif
        ;
}

u32 sc_crouch_throw(void)
{
#ifdef SOMA_MUT_CROUCH_MD_SWING     /* the soma-mandragora check's breakage: Mandragora swings there, as any soul */
    return 2;
#else
    if (!sc_crouch_soul())
        return 2;
    return sc_soul_throw(2) == 1 ? 1 : 2;
#endif
}

/* The final playtest notes (the lead, 2026-11-21, 00-lead-directives.md "final playtest notes": "Implement the Giant
 * Bat form easter egg abilities"; m8-soma-souls.md 52). Aria's flight (cvaos sub_08019EF8, the player's state 8 with
 * +0x0B 1, read): a new press of the attack binding (EwramData +0x13398, B) calls the red soul's use with no pose
 * (sub_08019478(player, 1): the same tests, cost and entity as UP+B; his state and animation untouched) when the red
 * soul equipped is the Bat (byte 2), or the red and yellow bytes (the word at +0x13268 & 0xFF00FF00) are Blue Crow and
 * Red Crow (0x1E000800) or Flame Demon and Succubus (0x07002C00). The Giant Bat is not tested: state 8 is its flight.
 * Measured in the castle (tools/spikes/soma-souls/bat_egg.py, VERIFIED): each set throws its soul as UP+B does, its
 * cost, its limit at once and its song; any other set throws nothing. soma.c calls this for B while he flies (struct
 * Guard on 1). 1 if a soul was thrown. */
#define EGG_BAT 2                       /* Aria's equipped red byte of the Bat */
#define EGG_CROW 8                      /* Blue Crow (red), with Red Crow (yellow byte 0x1E) */
#define EGG_CROW_YELLOW 0x1E
#define EGG_FD 0x2C                     /* Flame Demon (red), with Succubus (yellow byte 7) */
#define EGG_FD_YELLOW 7
u32 sc_bat_throw(void)
{
    u32 s = C.soul, y = WTR[0];
#ifdef SC_MUT_EGG_ANY               /* the soma-bat-egg check's breakage: any red soul from the bat */
    (void)y;
    return sc_soul_throw(3) == 1;
#endif
    if (!(
#ifndef SC_MUT_EGG_BAT              /* the soma-bat-egg check's breakage: the Bat's set throws nothing */
          s == EGG_BAT ||
#endif
#ifndef SC_MUT_EGG_CROW             /* the soma-bat-egg check's breakage: Blue Crow's set throws nothing */
          (s == EGG_CROW && y == EGG_CROW_YELLOW) ||
#endif
#ifndef SC_MUT_EGG_FD               /* the soma-bat-egg check's breakage: Flame Demon's set throws nothing */
          (s == EGG_FD && y == EGG_FD_YELLOW) ||
#endif
          0))
        return 0;
    return sc_soul_throw(3) == 1;
}

/* Lane O2 (souls.c, m8-soma-souls.md 15): Dead Warrior: a ground swing (kind 1, its clock running; not the air swing,
 * the crouched one or a throw: Aria's mask 0x540) becomes the red soul's throw when the throw is allowed. 1 if it did. */
u32 sc_dw_throw(void)
{
#ifdef SOULS_MUT_DW_NONE        /* the soma-souls-yflags check's breakage: Dead Warrior throws nothing */
    return 0;
#endif
    if (C.kind != 1 || !C.t || C.t > C.n)
        return 0;
    return sc_soul_throw(1) == 1;
}

u8 sc_deal_damage(u8 slot, u16 damage);

/* One flying frame against Fusion's sprites: the soul counts as a missile (port-soma-weapons.md), its strength is
 * Aria's rule for a red soul (m8 47: STR, INT and the soul's multiplier) scaled so that a new Soma's spear takes what
 * Samus's normal missile takes, from bosses too (red_worth, ON_MISSILE: m8-soma-engine-r3 4; the remainder kept per
 * sprite slot with the swings'). It flies on. The Slime may meet a sprite again
 * once Aria's wait for the red souls has run out (m8-soma-engine-r3 3: SL_REHIT frames, the wait kept per sprite slot
 * for every Slime out, as Aria keeps it in the enemy); round 4 (E15): the spear likewise after SP_REHIT frames, in
 * flight and stuck; Mandragora meets a sprite once a throw (Aria's own result, mandragora_step). */
static void spear_hits(u32 k, volatile struct Spear *sp)
{
    const u8 *rec = sa_aria_red_souls + (u32)C.soul * 16;
    s32 cx = sp->x >> 8, cy = sp->y >> 8, hw = sp->on == SL_ON ? SL_HALF : SP_HALF_W;
    s32 hh = sp->on == SL_ON ? SL_HALF : SP_HALF_H;
    s32 l = cx - hw * 4, r = cx + hw * 4, t = cy - hh * 4, b = cy + hh * 4;
    soma_el_set_attack(soma_el_red());             /* Lane R: Zazabi's hit takes the soul's elements */
    boss_attack(&C.hitMask[k], l, r, t, b);     /* Lane B (boss.c, m8-soma-bosses.md 5): Zazabi's own damage rule */
#ifndef SC_MUT_SLIME_ONCE         /* the soma-slimehits check's breakage: one hit a sprite a throw, as before */
    if (sp->on == SL_ON) {
        C.soulDealt += (u16)attack_box(l, r, t, b, red_worth(rec[10] | rec[11] << 8), red_weak(), 0,
                                       RW, SL_REHIT, soma_el_red());
        return;
    }
#endif
#ifndef SC_MUT_SPEAR_ONCE         /* the soma-slimehits check's breakage (part P): one hit a sprite a throw, as before */
    if (sp->on != SL_ON) {
        C.soulDealt += (u16)attack_box(l, r, t, b, red_worth(rec[10] | rec[11] << 8), red_weak(), 0, RW, SP_REHIT,
                                       soma_el_red());
        return;
    }
#endif
    C.soulDealt += (u16)attack_box(l, r, t, b, red_worth(rec[10] | rec[11] << 8), red_weak(),
                                   &C.hitMask[k], 0, 0, soma_el_red());
}

/* Lane O (souls.c, m8-soma-souls.md 5): slot k's box l..r, t..b (Fusion sub-pixels) against Fusion's sprites by the
 * spear's rule (spear_hits: the two are kept alike). Returns the Fusion damage dealt. Round 3's integration: as the
 * spear's since lane E's E10 (m8-soma-engine-r3 4), ON_MISSILE (the red soul's figure from a boss's sprite as from any
 * other) and E9's attack_box arguments (no wait array: once a throw by the mask). */
/* Lane O, round 6's playtest batch (the lead, 2026-11-21: "Skeleton doesn't seem to multihit (you may want to do an
 * Audit on multi-hit properties of souls ...)", "Nightmare was another soul that seemed to be missing multi-hits";
 * m8-soma-souls.md 42.7): Aria's red souls do not hit once a throw. Each soul's routine sets the red souls' hit wait
 * (cvaos sub_08042A54(1, N): gEwramData + 0x1307D, read in every Skill*Use routine of code_080211F0.s), and an enemy
 * met by a red soul is met again by a red soul N + 1 frames later while a box still meets it (measured: Nightmare's 88
 * every 21 frames on a Minotaur, N 20; the Biphron's every 13, N 12; the spear's every 21, N 20; the Slime's every 16, N
 * 15). So sc_red_hits meets a sprite through the red souls' wait (RW, as the spear and the Slime) with the soul's N + 1,
 * by Aria's equipped byte (the main object's N; 0: once a throw, the slot's mask, as before). Once a throw stays for
 * Skull Millione (the lead, 2026-11-20: "Skull Millione hits once per throw"), the souls with no box (Killer Doll,
 * Nemesis, Kyoma Demon, Chronomage), and Mandragora's and Bomber Armor's Power Bomb (Fusion's one hit, their own
 * paths). The spear, the Slime and the Biphron have their own calls with the same figures. */
u32 sc_red_waiting(void);
static const u8 RED_WAIT[56] = {
    0,  20, 15, 30, 30, 15, 10, 30, 30, 30,     /* 0 none, Winged Skeleton, Bat, Skeleton, Merman, Axe Armor, Skull
                                                 * Archer, Killer Fish, Blue Crow, Zombie Soldier */
    15, 10, 20, 30, 30, 10, 30, 20, 10, 40,     /* Ghost, Siren, Tiny Devil, Durga, Rock Armor, Student Witch, Arachne,
                                                 * Fleaman, Evil Butcher, Waiter Skeleton (its resting dish's 40) */
    30, 30, 60, 12, 20, 20, 15, 20, 20, 20,     /* Altair, Mudman, Cockatrice, Werewolf, Harpy, Une, Needles, Man-Eater,
                                                 * Ukoback, Fish Head */
    10, 20, 15, 20, 20, 15, 15, 12, 60, 16,     /* Disc Armor, Nightmare, Slime, Dryad, Ripper (the routine's second
                                                 * figure: its knife stabs again every 21 frames, measured), Werejaguar,
                                                 * Weretiger,
                                                 * Biphron, Mandragora, Beam Skeleton */
    0,  30, 30, 15,  4, 10, 60, 30, 60, 15,     /* Skull Millione (once: the lead), Giant Skeleton, Gladiator, Demon Lord,
                                                 * Flame Demon, Lightning Doll, Valkyrie, Bomber Armor, Red Minotaur,
                                                 * Legion */
    60,  0,  0, 20,  0,  0,                     /* Balore, Killer Doll, Nemesis, Killer Mantle, Kyoma Demon, Chronomage */
};
u32 sc_red_hits(u32 k, s32 l, s32 r, s32 t, s32 b)
{
    const u8 *rec = sa_aria_red_souls + (u32)C.soul * 16;
    u32 d, n = C.soul < 56 ? RED_WAIT[C.soul] : 0;
    extern u32 reds_owned(void), reds_owner_hit(u32 k, s32 l, s32 r, s32 t, s32 b, u32 freeze);
    if (reds_owned())                               /* Lane O, round 5 (reds.c reds_owner): another owner's soul */
        return reds_owner_hit(k, l, r, t, b, 0);
    soma_el_set_attack(soma_el_red());             /* Lane R: Zazabi's hit takes the soul's elements */
    boss_attack(&C.hitMask[k], l, r, t, b);
#ifdef REDS_MUT_ONCE_A_THROW        /* the soma-reds6 check's breakage: one hit a sprite a throw, as before */
    n = 0;
#endif
    if (n) {
        u32 i, before = sc_red_waiting();
        d = attack_box(l, r, t, b, red_worth(rec[10] | rec[11] << 8), red_weak(), 0, RW, n + 1, soma_el_red());
        for (i = 0; i < 24; i++)                    /* what it met now: in the slot's mask too, which the souls read as
                                                     * "it has hit" (it no longer holds a hit back) */
            if (RW[i] == n + 1 && !(before >> i & 1))
                C.hitMask[k] |= 1u << i;
    } else
        d = attack_box(l, r, t, b, red_worth(rec[10] | rec[11] << 8), red_weak(), &C.hitMask[k], 0, 0, soma_el_red());
    C.soulDealt += (u16)d;
    return d;
}

/* reds.c (any_sprite's cost rule): the sprites slot k's next hit cannot meet this frame: its mask when the soul hits
 * once a throw, else those whose red souls' wait runs. */
u32 sc_red_skip(u32 k)
{
    u32 n = C.soul < 56 ? RED_WAIT[C.soul] : 0, i, m = 0;
#ifdef REDS_MUT_ONCE_A_THROW
    n = 0;
#endif
    if (!n || k >= 6)
        return k < 6 ? C.hitMask[k] : 0;
    if (!RW_LEFT)
        return 0;
    for (i = 0; i < 24; i++)
        if (RW[i])
            m |= 1u << i;
    return m;
}

/* Lane O, round 6 (m8-soma-souls.md 41.5): slot k's box by the red souls' wait (RW, as the Slime's and the spear's), not
 * once a throw: a sprite met is met again `cool` frames later while the box still meets it. The Biphron's fires (reds.c
 * biph_step; Aria measured: a hit every 13 frames, 41.5). Zazabi's own rule (boss_attack) stays once a throw. */
u32 sc_red_hits_wait(u32 k, s32 l, s32 r, s32 t, s32 b, u32 cool)
{
    const u8 *rec = sa_aria_red_souls + (u32)C.soul * 16;
    u32 d;
    extern u32 reds_owned(void), reds_owner_hit(u32 k, s32 l, s32 r, s32 t, s32 b, u32 freeze);
    if (reds_owned())
        return reds_owner_hit(k, l, r, t, b, 0);
    soma_el_set_attack(soma_el_red());
    boss_attack(&C.hitMask[k], l, r, t, b);
    d = attack_box(l, r, t, b, red_worth(rec[10] | rec[11] << 8), red_weak(), 0, RW, cool, soma_el_red());
    C.soulDealt += (u16)d;
    return d;
}

/* reds.c (the Biphron's cost): the sprite slots whose red souls' wait runs (they are passed by before attack_box). */
u32 sc_red_waiting(void)
{
    u32 i, m = 0;
    if (!RW_LEFT)
        return 0;
    for (i = 0; i < 24; i++)
        if (RW[i])
            m |= 1u << i;
    return m;
}

/* m8 61: soma.c, at the end of his frame while Catoblepas is the blue soul and he does not breathe: Aria's soul update
 * runs after the player's, so a breath begins on the frame he lands with R held (measured); the souls' step of the
 * station runs before his move, so it is tried again here (souls.c: it only begins one). */
void sc_cato_late(void)
{
    extern u32 souls_cato_step(u32 again);
    G.on = (u8)souls_cato_step(1);
}

/* m8 61 (souls.c, Cockatrice's beam): sc_red_hits with Fusion's Ice Missile freeze. */
u32 sc_stone_hits(u32 k, s32 l, s32 r, s32 t, s32 b)
{
    const u8 *rec = sa_aria_red_souls + (u32)C.soul * 16;
    u32 d;
    extern u32 reds_owned(void), reds_owner_hit(u32 k, s32 l, s32 r, s32 t, s32 b, u32 freeze);
    if (reds_owned())                               /* Lane O, round 5 (reds.c reds_owner): the stone freezes */
        return reds_owner_hit(k, l, r, t, b, 1);
    soma_el_set_attack(soma_el_red());             /* Lane R: Zazabi's hit takes the soul's elements */
    boss_attack(&C.hitMask[k], l, r, t, b);
    d = attack_box(l, r, t, b, red_worth(rec[10] | rec[11] << 8), red_weak() | ON_FREEZE, &C.hitMask[k], 0, 0,
                   soma_el_red());
    C.soulDealt += (u16)d;
    return d;
}

/* Lane O, round 5 (reds.c, m8-soma-souls.md 14): Fusion sprite slot i is one a seeking red soul may choose (the lead,
 * 2026-11-19: "Target any and all enemies and bosses"): it exists on the screen (Fusion's own ONSCREEN bit: Aria's
 * tracked enemies are those it is drawing, INFERRED), is not hidden and does not ignore projectiles, has health, is
 * not immune, and the equipped red soul hurts it by attack_box's rule (its weakness to the soul, or a boss part every
 * weapon of his hurts). A gate's switch is not an enemy. */
#define SPRITE_STATUS_ONSCREEN 2u
u32 sc_red_target(u32 i)
{
    volatile u8 *s = sa_gSpriteData + i * 0x38;
    u16 st = *(volatile u16 *)s;
    if (i >= 24 || !(st & 1) || !(st & SPRITE_STATUS_ONSCREEN)
        || (st & (SPRITE_STATUS_HIDDEN | SPRITE_STATUS_IGNORE_PROJECTILES)) || *(volatile u16 *)(s + 0x14) == 0
        || (s[0x34] & ((1 << 3) | (1 << 6))))
        return 0;
    if (s[0x1D] == SSPRITE_GATE_SWITCH && (s[0x34] & SP_SECONDARY))
        return 0;
    {   /* Lane S, round 6 (mirror.c, m12-sax-soma.md 13): no red soul hurts the SA-X's monster */
        extern u32 mirror_sax_rule(u32 slot);
        if (mirror_sax_rule(i) == 1)
            return 0;
    }
    return (sa_ProjectileGetSpriteWeakness((u8)i) & red_weak() & 0xFF) || boss_any_weapon(i);
}

/* Lane O2d, round 5 (blues.c: Imp, Alastor and Death's sickles, m8-soma-souls.md 32-34): Fusion sprite slot i is one a
 * blue soul's familiar may choose (Aria's four tracked enemies, cvaos sub_0802D484): sc_red_target's test with the
 * blue souls' rule (blue_touch: any weakness to a weapon of Samus's, a boss part on its own scale). */
u32 sc_blue_target(u32 i)
{
    volatile u8 *s = sa_gSpriteData + i * 0x38;
    u16 st = *(volatile u16 *)s;
    if (i >= 24 || !(st & 1) || !(st & SPRITE_STATUS_ONSCREEN)
        || (st & (SPRITE_STATUS_HIDDEN | SPRITE_STATUS_IGNORE_PROJECTILES)) || *(volatile u16 *)(s + 0x14) == 0
        || (s[0x34] & ((1 << 3) | (1 << 6))))
        return 0;
    if (s[0x1D] == SSPRITE_GATE_SWITCH && (s[0x34] & SP_SECONDARY))
        return 0;
    {   /* Lane S, round 6 (mirror.c, m12-sax-soma.md 13): no blue soul hurts the SA-X's monster or its Core-X */
        extern u32 mirror_sax_rule(u32 slot);
        if (mirror_sax_rule(i))
            return 0;
    }
    return (sa_ProjectileGetSpriteWeakness((u8)i) & WEAK_ANY) || boss_any_weapon(i);
}

/* Samus's code takes his body (an elevator, a pad: soma.c carried_begin): the spears in flight go. sc_souls_step does
 * not run while he is carried, so a spear thrown just before would hang in the air, drawn, for the whole ride. m8 61:
 * and Catoblepas's breath with its clouds. */
extern void souls_cato_off(void);
#define BR_ON (*(volatile u8 *)0x03006700)      /* souls.c struct Breath +0 */
static void md_stun_clear(void);
void sc_souls_clear(void)
{
    u32 k;
    for (k = 0; k < 6; k++) {
        if (C.sp[k].on == MD_BLAST)
            md_stun_clear();            /* Lane O3: the stun its blast put on the sprites */
        C.sp[k].on = 0;
    }
    OUT_DIFF = 0;                       /* Lane O3 (40.4) */
    if (BR_ON)
        souls_cato_off();
}

/* The 8.8 sine of a 1/65536-turn angle, the quarter table interpolated (SIN is below, with the spear's drawing). */
static const u16 SIN[65];
static s32 sin16(u32 a)
{
    u32 i = (a >> 8) & 0xFF, f = a & 0xFF, q, s0, s1;
    q = i & 63;
    if ((i & 64) == 0) {
        s0 = SIN[q];
        s1 = SIN[q + 1];
    } else {
        s0 = SIN[64 - q];
        s1 = SIN[63 - q];
    }
    s0 = (s0 * (256 - f) + s1 * f) >> 8;
    return i & 128 ? -(s32)s0 : (s32)s0;
}

/* Blocks and hatches at a point, as Fusion's missile would treat them (a missile block it touches breaks). */
static void missile_at(s32 ysub, s32 xsub)
{
    if (xsub < 0 || ysub < 0)
        return;
#ifndef SC_MUT_SLIME_NO_BLOCKS      /* the soma-slime check's breakage: the Slime breaks nothing */
    sa_gCurrentClipdataAffectingAction = CAA_MISSILE;
    sa_ClipdataProcess((u16)ysub, (u16)xsub);
    sa_gCurrentClipdataAffectingAction = CAA_NONE;
#endif
}

/* One frame of a Slime (m8 23): Aria's move, its surface tests (after a missile block at the test point has had its
 * chance to break), the turn, the life. */
/* m8 39: the trail of spear k, or -1. */
static s32 trail_of(u32 k)
{
    u32 i;
    for (i = 0; i < 2; i++)
        if (TR.slot[i] == k + 1)
            return (s32)i;
    return -1;
}

static void trail_begin(u32 k, volatile struct Spear *sp)
{
    u32 i, j;
    for (i = 0; i < 2; i++) {
        u32 o = TR.slot[i];
        if (!o || o == k + 1 || C.sp[o - 1].on != SL_ON)
            break;
    }
    if (i == 2)
        return;
    TR.slot[i] = (u8)(k + 1);
    for (j = 0; j < 8; j++) {
        TR.x[i][j] = (u16)((sp->dx >> 8) >> 2);
        TR.y[i][j] = (u16)((sp->dy >> 8) >> 2);
    }
}

static void trail_push(u32 k, volatile struct Spear *sp)
{
    s32 i = trail_of(k);
    u32 j;
    if (i < 0)
        return;
    for (j = 7; j > 0; j--) {
        TR.x[i][j] = TR.x[i][j - 1];
        TR.y[i][j] = TR.y[i][j - 1];
    }
    TR.x[i][0] = (u16)((sp->dx >> 8) >> 2);
    TR.y[i][0] = (u16)((sp->dy >> 8) >> 2);
}

static void slime_step(u32 k, volatile struct Spear *sp)
{
    u32 a = (u32)sp->vy & 0xFFFF, life = (u32)sp->vy >> 16, hit = 0;
    s32 vx = SL_SPEED * sin16(a + 0x4000), vy = SL_SPEED * sin16(a), cx, cy, py, px;

    if (!sp->drawn) {
        sp->drawn = 1;
        sp->dx = sp->x;
        sp->dy = sp->y;
        trail_begin(k, sp);             /* m8 39 */
        return;
    }
    trail_push(k, sp);                  /* m8 39: the place drawn last frame joins the trail */
    sp->x += vx;
    sp->y += vy;
    cx = sp->x >> 8;
    cy = sp->y >> 8;
    if (--life == 0 || cx < 0 || cy < 0 || cx >= (s32)(*(volatile u16 *)(sa_gBackgroundsData + 0x1C)) * 64
        || cy >= (s32)(*(volatile u16 *)(sa_gBackgroundsData + 0x1E)) * 64) {
        sp->on = 0;
        return;
    }
#ifndef SC_MUT_SLIME_ROOM_EDGE    /* the soma-slimehits check's breakage (part E): only the room's edge, as before */
    {
        s32 sx = (cx >> 2) - (sa_gBg1XPosition >> 2), sy = (cy >> 2) - (sa_gBg1YPosition >> 2);
        if (sx < -SL_OFF || sx > 240 + SL_OFF || sy < -SL_OFF || sy > 160 + SL_OFF) {
            sp->on = 0;
            return;
        }
    }
#endif
    py = vy >= 0 ? cy + SL_HALF * 4 : cy - SL_HALF * 4;
    missile_at(py, cx);
    if (solid(py, cx)) {
        sp->y -= vy;
        hit = 2;
    }
    if (vx) {
        px = vx < 0 ? cx - SL_HALF * 4 : cx + SL_HALF * 4;
        missile_at(cy, px);
        if (solid(cy, px)) {
            sp->x -= vx;
            if (!hit)
                hit = 1;
        }
    }
    if (hit)
        a = (hit == 1 ? 0x8000 - a : 0x10000 - a) & 0xFFFF;
    sp->vy = (s32)(life << 16 | a);
    spear_hits(k, sp);
    sp->dx = sp->x;
    sp->dy = sp->y;
}

/* Blocks at a point as a bomb's blast treats them (a bomb block or a bomb chain there breaks). */
static void bomb_at(s32 ysub, s32 xsub)
{
    if (xsub < 0 || ysub < 0)
        return;
#ifndef SC_MUT_BUER_NO_BLOCKS       /* the soma-buer check's breakage: the wheels break nothing */
    sa_gCurrentClipdataAffectingAction = CAA_BOMB;
    sa_ClipdataProcess((u16)ysub, (u16)xsub);
    sa_gCurrentClipdataAffectingAction = CAA_NONE;
    G.bombs++;
#endif
}

/* m8 26: Giant Ghost (blue soul 6), the gate for Screw Attack blocks (the lead's decision 4: "his body breaks Screw
 * Attack blocks while the ghost is out"). Aria's record has the toggle flag, and the upkeep is the blue souls' own
 * (1 MP every 12 frames, measured with tools/spikes/soma-mode/ghost.py), so it switches as Buer does. While it is
 * out, the points just outside his box (12 x 28 px standing, 14 px high crouched or sliding: soma.c) go through
 * Fusion's ClipdataProcess with the Screw Attack's action, as her spinning body's edges do: three on each side, three
 * above his head and three under his feet. The ghost itself (Aria's companion, drawn 16 px above his feet) is not
 * built. */
static void screw_at(s32 ysub, s32 xsub)
{
    if (xsub < 0 || ysub < 0)
        return;
#ifndef SC_MUT_GHOST_NO_BLOCKS      /* the soma-ghost check's breakage: his body breaks nothing */
    sa_gCurrentClipdataAffectingAction = CAA_SCREW_ATTACK;
    sa_ClipdataProcess((u16)ysub, (u16)xsub);
    sa_gCurrentClipdataAffectingAction = CAA_NONE;
    G.bombs++;
#endif
}

/* Lane R, round 5 (the lead, 2026-11-20: "Buer killed a Ripper, Rippers are supposed to be immune to everything except
 * Screw Attack"; Reading: his Screw Attack is the Giant Ghost's body, the soul that breaks Screw Attack blocks). Her
 * screw attack kills on touch a sprite weak to it (mf ProjectileContactDamageHitSprite: health to 0, the sprite's own
 * death; one solid for projectiles, or immune, takes nothing). While the ghost is out his body does that to a sprite
 * that only her speed booster and screw attack hurt (its damage weakness that bit alone: the Ripper); any other sprite
 * keeps what his weapons and souls do to it (attack_box refuses a Ripper to every attack without ON_SCREW).
 * Round 6 (the lead, 2026-11-20: "Panther can kill a Ripper"): her speed booster does the same through the same bit
 * (mf SpriteUtilCheckSamusDamagingPose: screw attacking, shinesparking or speed boosting), so Black Panther's dashing
 * body, his speed booster, does it too (sc_panther_blocks). `count` is the counter the kill adds to (for the checks). */
#define EL_SCREWS (*(volatile u8 *)0x03006D5A)      /* elements.c struct El +0x1A: sprites his Screw Attack killed */
#define EL_DASHED (*(volatile u8 *)0x03006D5B)      /* elements.c struct El +0x1B: sprites Black Panther's dash killed */
/* Round 6's playtest batch (the lead, 2026-11-21: "Giant Ghost should insta kill any enemy that Soma touches while
 * it's on"; m11-soma-elements.md 18): `any` is her screw attack's own rule (mf projectile.c, read: the contact loop of
 * ProjectileUpdate takes a sprite that exists, is not hidden, does not ignore projectiles, has health and is not
 * turning into an X, pose under 0x5B; ProjectileContactDamageHitSprite skips one solid for projectiles, and one immune
 * to them but the SA-X and the Gold Zebesian, and kills one weak to WEAKNESS_SPEEDBOOSTER_SCREW_ATTACK). Black Panther's
 * dash keeps round 6's: only a sprite that bit alone hurts (the Ripper; the lead named Rippers alone). The kill goes
 * through Fusion's ProjecileDealDamage, whose kill is the screw attack's own (health 0, destroyed, the freeze and the
 * palette row cleared, the dying pose: read). */
#define PSPRITE_GOLD_ZEBESIAN 0xA2      /* mf include/constants/sprite.h */
static void screw_touch(s32 l, s32 r, s32 t, s32 b, volatile u8 *count, u32 any)
{
    u32 i, wk;
#ifdef SOMA_PICKUPS
    {   /* Lane P, round 6's playtest batch (pickups.c soma_pk_box): the Giant Ghost's body and Black Panther's dash */
        extern void soma_pk_box(s32 l, s32 r, s32 t, s32 b, u32 by);
        soma_pk_box(l, r, t, b, 6);
    }
#endif
    for (i = 0; i < 24; i++) {
        volatile u8 *s = sa_gSpriteData + i * 0x38;
        s32 sy, sx;
        u16 hp = *(volatile u16 *)(s + 0x14);
        if (!(*(volatile u16 *)s & 1) || (*(volatile u16 *)s & (SPRITE_STATUS_HIDDEN | SPRITE_STATUS_IGNORE_PROJECTILES))
            || !hp || (s[0x34] & (1 << 3)))
            continue;
        if ((s[0x34] & (1 << 6)) && (!any || s[0x1D] != PSPRITE_GOLD_ZEBESIAN))
            continue;                   /* (Fusion's SA-X exception gives it 10 and hurts her: not built, lane S's) */
        if (any && s[0x24] >= 0x5B)     /* mf SPRITE_POSE_TURNING_INTO_X and after */
            continue;
        sy = *(volatile u16 *)(s + 2);
        sx = *(volatile u16 *)(s + 4);
        if (sx + *(volatile s16 *)(s + 0x0E) > r || sx + *(volatile s16 *)(s + 0x10) < l
            || sy + *(volatile s16 *)(s + 0x0A) > b || sy + *(volatile s16 *)(s + 0x0C) < t)
            continue;
        wk = sa_ProjectileGetSpriteWeakness((u8)i);
#ifdef SOMA_MUT_GHOST_RIPPER_ONLY   /* the soma-swingscale check's breakage (ghostkill): the ghost kills Rippers alone */
        any = 0;
#endif
        if (any ? !(wk & WEAK_SPEED_SCREW) : (wk & 0x3F) != WEAK_SPEED_SCREW)
            continue;
        sc_deal_damage((u8)i, hp);
        if (*(volatile u16 *)(s + 0x14) == 0) {
            (*count)++;
            soma_hero_kill(i);
        }
    }
}

/* Round 6's playtest batch (the lead, 2026-11-21: "Giant Ghost also isn't reliably breaking blocks on contact";
 * m11-soma-elements.md 18). soma.c's look-ahead puts his speed to rest when the next frame's move meets a wall, so he
 * stops up to a frame's move short of it (5 sub-pixels at a walk, measured: tools/spikes/soma-elements/ghost_blocks.py)
 * and ghost_body's side points, 1 px past his edge, can stay in the air in front of a Screw Attack block for as long as
 * he walks into it. soma.c calls this while the ghost is out with the side his frame's speed goes to (xs: his edge plus
 * 1 px plus that speed, the look-ahead's own reach, as the slide's and the dash's blocks): its three heights go to
 * ClipdataProcess with the Screw Attack's action. */
u32 sc_ghost_out(void)
{
    return G.blue == SOUL_GIANT_GHOST && G.on == 1;
}

/* Lane PT (the lead, 2026-11-21: "I hippogryphed into two Space Pirates while using Giant Ghost, the first pirate died
 * on contact as it should, but the second one traded a hit with Soma as it died", "Giant Ghost doesn't seem to reflect
 * projectiles like pirate lasers and Scizer balls, he took damage when he should be immune"; m8-soma-souls.md 43.3,
 * 43.4). soma.c calls this at the end of his update, once his place of the frame is Fusion's (gSamusData x, y): the
 * ghost's touch ran in sc_souls_step, before his move, at his place of the frame before, and Fusion's touch
 * (SpriteUtilSamusAndSpriteCollision, at the start of SpriteUpdate, after his update) at the new one, so a sprite his
 * move reached that frame (a Hippogryph rises 10 px a frame) hurt him before the ghost met it, and died the frame after
 * (measured: tools/spikes/pt-notes/survey.py ghost). Now the touch is at the place Fusion's own test uses, and a sprite
 * it kills is passed by that test the same frame (ProjecileDealDamage's kill sets ignoreSamusCollisionTimer, read).
 * Then, once the ghost has grown (its 9th frame, as the Witch's shield: Aria's state 2), the shots meeting its box are
 * repelled (blues.c blues_ghost_repel): Fusion's touch, later in the frame, finds them gone. soma.c calls it only
 * while the ghost is out or a bolt of its flies (a frame without them costs no call: soma-cost's budget). */
#define GHOST_GROWN 8                   /* PIC.gage: frames 1-8 it grows (ghost_draw), its box live from the 9th */
void sc_ghost_late(void)
{
    s32 x, y, h;
    if (*(volatile u8 *)0x03006E48) {   /* blues.c struct Gr +0: its bolts fly (on after the ghost has gone, as Aria's
                                         * bolt is its own entity) */
        extern void blues_ghost_bolts(void);
        blues_ghost_bolts();
    }
    if (G.blue != SOUL_GIANT_GHOST || G.on != 1)
        return;
    x = S_X >> 8;
    y = S_Y >> 8;
    h = (S_MOVE == 1 || S_MOVE == 2) ? 14 * 4 : 28 * 4;
#if !defined(SOMA_MUT_GHOST_NO_SCREW) && !defined(SC_MUT_GHOST_EARLY)
    screw_touch(x - 7 * 4, x + 7 * 4, y - h, y, &EL_SCREWS, 1);    /* Lane R: his Screw Attack's touch */
#else
    (void)h;
#endif
    if (PIC.gage > GHOST_GROWN) {
        extern void blues_ghost_repel(s32 x, s32 y);
        blues_ghost_repel(x, y);
    }
}

void sc_ghost_side(s32 xs, s32 y, s32 h)
{
    s32 d;
#ifdef SOMA_MUT_GHOST_SHORT         /* the soma-swingscale check's breakage (ghostwall): the side points 1 px out only */
    return;
#endif
    for (d = 0; d < 3; d++)
        screw_at(y - (d == 0 ? 4 * 4 : d == 1 ? h / 2 : h - 4 * 4), xs);
}

static void ghost_body(void)
{
    s32 x = S_X >> 8, y = S_Y >> 8, h = (S_MOVE == 1 || S_MOVE == 2) ? 14 * 4 : 28 * 4, d;
#if !defined(SOMA_MUT_GHOST_NO_SCREW) && defined(SC_MUT_GHOST_EARLY)
    /* (the soma-pt check's breakage: the touch here, at his place of the frame before, as before lane PT) */
    screw_touch(x - 7 * 4, x + 7 * 4, y - h, y, &EL_SCREWS, 1);    /* Lane R: his Screw Attack's touch */
#endif
    for (d = 0; d < 3; d++) {
        s32 yy = y - (d == 0 ? 4 * 4 : d == 1 ? h / 2 : h - 4 * 4), xx = x + (d - 1) * 4 * 4;
        screw_at(yy, x - 7 * 4);
        screw_at(yy, x + 7 * 4);
        screw_at(y - h - 4, xx);
        screw_at(y + 4, xx);
    }
}

/* m8 40: Buer's flames as Aria makes them (sub_0802FDE4, read; tools/spikes/soma-mode/buer_frames.py, measured): every
 * fourth frame each wheel makes one 8 x 8 flame at its drawn top-left plus 3 to 5 px across, which rises 0, 1, 2, 3, 4
 * and 6 px over its 6 frames, the common sheet's cells 0xA3 (3 frames), 0xA2 (2), 0xA1 (1), in Aria's OBJ row 7;
 * on the station their colours are put on the nearest of Buer's own (row 2), computed when the wheels come out. */
extern const u8 sa_aria_flame_tile[];           /* the three cells: 0xA1, 0xA2, 0xA3 of Aria's common sheet */
extern const u16 sa_aria_flame_palette[];       /* Aria's OBJ row 7 */
extern const u16 sa_aria_buer_palette[];
static const u8 FL_RISE[6] = { 0, 1, 2, 3, 4, 6 };

static u32 rgb_d(u16 a, u16 b)
{
    s32 r = (s32)(a & 31) - (s32)(b & 31), g = (s32)(a >> 5 & 31) - (s32)(b >> 5 & 31);
    s32 c = (s32)(a >> 10 & 31) - (s32)(b >> 10 & 31);
    return (u32)(r * r + g * g + c * c);
}

static void flames_begin(void)
{
    u32 i, j, best, d, bd;
    FL.age = 0;
    for (i = 0; i < 4; i++)
        FL.f[i].on = 0;
    FL.map[0] = 0;
    for (i = 1; i < 16; i++) {
        best = 1;
        bd = 0xFFFFFFFF;
        for (j = 1; j < 16; j++) {
            d = rgb_d(sa_aria_flame_palette[i], sa_aria_buer_palette[j]);
            if (d < bd) {
                bd = d;
                best = j;
            }
        }
        FL.map[i] = (u8)best;
    }
}

static void flames_step(void)
{
    u32 i, k, n = 0;
    for (i = 0; i < 4; i++)
        if (FL.f[i].on && ++FL.f[i].age >= 6)
            FL.f[i].on = 0;
    if (FL.age < 255)
        FL.age++;
#ifdef SC_MUT_BUER_NO_FLAMES    /* the soma-pictures check's breakage: no flames (as before m8 40) */
    return;
#endif
    if (FL.age & 3)
        return;
    for (k = 0; k < 2; k++) {
        for (i = 0; i < 4 && FL.f[i].on; i++)
            ;
        if (i == 4)
            return;
        n = (S_FRAMES * 0x9E37u + k * 0x51u) >> 7;     /* Aria: a random 0 to 2 px (sub_0802D5EC) */
        FL.f[i].x = (s16)((G.wx[k] >> 2) - 8 + 3 + (s32)(n % 3));
        FL.f[i].y = (s16)((G.wy[k] >> 2) - 8);
        FL.f[i].age = 0;
        FL.f[i].on = 1;
        FL.made++;
    }
}

/* One frame of Buer (m8 24): the switch, the upkeep, the radius and centre, the wheels and what they touch. */
static void pillar_touch(s32 l, s32 r, s32 t, s32 b);    /* below, at mandragora_step */

extern void souls_sk_step(void);        /* Lane O2 (souls.c): Shadow Knight */
extern void souls_sk_off(void);
static void guard_step(void)
{
    u32 k, b, m;
    s32 cx, cy;

    if (PIC.gleave)
        PIC.gleave--;                   /* m8 35: the ghost's leaving, one frame of it a frame */
    if ((G.blue != SOUL_GIANT_GHOST && G.blue != SOUL_FLYING_ARMOR) || !G.on)
        PIC.gage = 0;                   /* (m8 37: the armour's picture counts its frames here too) */

    if (G.blue == SOUL_CATOBLEPAS) {
        /* m8 61: Catoblepas, held on the ground (souls.c souls_cato_step: the breath, its upkeep and its clouds) */
        extern u32 souls_cato_step(u32 again);
        G.on = (u8)souls_cato_step(0);
        return;
    }
    if (BR_ON)
        souls_cato_off();               /* another blue soul chosen on his page while he breathed */
    /* Lane O2, round 5: the souls of this routine as one mask (bit n for Aria's byte n), read once: the frame with no
     * blue soul costs fewer instructions than the ten compares it replaced (soma-boss-charge's bot is sensitive to this
     * frame's time, m8-soma-souls.md 12) */
    b = G.blue;
    m = b < 32 ? 1u << b : 0;
    if (!(m & GUARD_SOULS)) {
        if (m & BLUES_BUILT) {
            /* the companions built since round 5 (blues.c, m8-soma-souls.md 20 on): their R, MP and end */
            extern u32 blues_step(u32 blue, u32 on);
            G.on = (u8)blues_step(b, G.on);
            return;
        }
        G.on = 0;
        if (*(volatile u8 *)0x030065C2)
            souls_sk_off();             /* Lane O2: another blue soul chosen on his page while the knight was out */
        if (*(volatile u8 *)0x03006C16) {   /* blues.c's companion still out (its state): another soul worn */
            extern void blues_off(void);
            blues_off();
        }
        return;
    }
    if (*(volatile u8 *)0x03006C16) {   /* blues.c's companion still out (its state): one of these worn */
        extern void blues_off(void);
        blues_off();
    }
    if (m & HELD_SOULS) {
        /* m8 30, 31: a held soul: on while R is held and he has MP; 1 MP every 30 (Black Panther) or 12 (Flying
         * Armor) frames held, from the frame it came on; Lane O2: every frame for Great Armor and Alura Une, which
         * Aria does not keep out while his HP is full (SkillAluraUneUse deletes itself: no MP taken, measured) */
        extern u32 souls_held_off(u32 blue);
        if (!(sa_gButtonInput & KEY_R) || S_MP == 0 || souls_held_off(G.blue)
#ifndef SOMA_MUT_WET_SOULS      /* the soma-fixes-1118 check's breakage: the panther dashes in water, as before */
            || (G.blue == SOUL_BLACK_PANTHER && WT_WET  /* the lead, 2026-11-19: "Panther shouldn't work underwater" */
#ifndef SOMA_MUT_PANTHER_NO_SKULA   /* the soma-fixes-1118 check's breakage (round 5): Skula does not free it */
                && WTR[0] != WT_SKULA       /* the lead, 2026-11-20: "Skula needs to allow underwater Panter use" */
#endif
                )
#endif
            ) {
            G.on = 0;
            return;
        }
        if (!G.on) {
            extern void blues_held_begin(u32 blue);
            G.on = 1;
            G.drain = 0;
            G.starts++;
            blues_held_begin(b);        /* Lane O2, round 5 (blues.c): Aria's song as the held soul comes out */
        }
        if (G.blue == SOUL_FLYING_ARMOR && PIC.gage < 255)
            PIC.gage++;                 /* m8 37: the armour's picture */
        if (++G.drain >= (G.blue == SOUL_BLACK_PANTHER ? PANTHER_DRAIN : G.blue == SOUL_FLYING_ARMOR ? BU_DRAIN
                          : G.blue == SOUL_MEDUSA_HEAD ? 6 : 1)) {
            G.drain = 0;
            if (S_MP <= 1) {
                S_MP = 0;
                G.on = 0;
            } else {
                S_MP--;
            }
        }
        if (G.on && G.blue != SOUL_BLACK_PANTHER && G.blue != SOUL_FLYING_ARMOR) {
            extern void souls_held_step(u32 blue);
            souls_held_step(G.blue);    /* Lane O2 (souls.c, m8-soma-souls.md 17, 18): Alura Une's HP, Medusa Head */
        }
        return;
    }
    if (sa_gChangedInput & KEY_R) {
        if (!G.on && S_MP > 0
#ifndef SOMA_MUT_WET_SOULS
            && !(G.blue == SOUL_GIANT_BAT && WT_WET      /* no bat in water (soma.c ends one that flies into it) */
#ifndef SOMA_MUT_BAT_WET_SKULA      /* the soma-water check's breakage: no bat in water even with Skula, as before */
                 && WTR[0] != WT_SKULA      /* round 6's batch (the lead, 2026-11-21): with Skula it flies in water */
#endif
                 )
#endif
#ifndef SOMA_MUT_GHOST_WET      /* soma-ghost-water's breakage: the Giant Ghost comes out in water, as before */
            /* lane PB (the lead, 2026-11-24: "Giant Ghost shouldn't work underwater in the station without Skula"):
             * no Giant Ghost with his lower probe in a liquid unless Skula is worn; one out goes when he is (below) */
            && !(G.blue == SOUL_GIANT_GHOST && WT_WET && WTR[0] != WT_SKULA)
#endif
            ) {
            PIC.gage = 0;               /* m8 35: the ghost's picture starts again (a leaving one is replaced) */
            PIC.gleave = 0;
            G.on = 1;
            G.rad = 0;
            G.drain = 0;
            G.ang = 0;
            G.cy = -16 * 256;
            G.right = (DIR & KEY_RIGHT) != 0;
            G.starts++;
            if (G.blue == SOUL_BUER) {
                extern void soma_snd(u32 ev);
                flames_begin();         /* m8 40 */
                soma_snd(12);           /* sound.c SOMA_SND_BUER: Aria's 0x1A5 and 0x92 (the lead, 2026-11-18) */
            }
            if (G.blue == SOUL_GIANT_GHOST) {
                extern void soma_snd(u32 ev);
                soma_snd(9);            /* m8-soma-engine-r3 7: Aria's 0x8D as it comes out (sound.c SOMA_SND_GHOST) */
            }
        } else if (G.on == 1 && !(G.blue == SOUL_BUER && (S_MOVE == 2
#ifdef SOMA_MUT_BUER_R_OFF
                                                             || S_MOVE == 1
#endif
                                                             ))) {
            G.on = 2;                   /* (R in the slide's body with Buer is the hop: the wheels stay, soma.c; R in a
                                         * crouch puts them away, the lead 2026-11-19) */
        }
    }
    if (!G.on)
        return;
    if (G.blue == SOUL_GIANT_BAT) {     /* m8 29: the upkeep while he flies; at 0 MP he changes back (soma.c) */
        if (G.on == 1 && ++G.drain >= BAT_DRAIN) {
            G.drain = 0;
            if (S_MP <= 1) {
                S_MP = 0;
                G.on = 2;
            } else {
                S_MP--;
            }
        }
        return;
    }
#ifndef SOMA_MUT_GHOST_WET
    if (G.blue == SOUL_GIANT_GHOST && G.on == 1 && WT_WET && WTR[0] != WT_SKULA)
        G.on = 2;                       /* lane PB: in water without Skula it goes, as R again would put it away */
#endif
    if (G.blue == SOUL_GIANT_GHOST && G.on == 2) {
        G.on = 0;                       /* its body stops breaking at once (m8 26); its picture shrinks away (m8 35) */
        PIC.gleave = GH_LEAVE;
        PIC.gage = 0;
    }
    if (G.blue == SOUL_SHADOW_KNIGHT && G.on == 2)
        G.on = 0;                       /* Lane O2: Aria deletes the knight at once (SkillShadowKnightUse) */
    if (!G.on) {
        souls_sk_off();
        return;
    }
    if (G.on == 1) {
        if (++G.drain >= BU_DRAIN) {
            G.drain = 0;
            if (S_MP <= 1) {
                S_MP = 0;
                G.on = 2;
            } else {
                S_MP--;
            }
        }
        if (G.blue == SOUL_GIANT_GHOST) {
            if (PIC.gage < 255)
                PIC.gage++;
            ghost_body();
            return;
        }
        if (G.blue == SOUL_SHADOW_KNIGHT) {
            if (G.on == 1)
                souls_sk_step();        /* Lane O2 (souls.c, m8-soma-souls.md 9) */
            else
                souls_sk_off();
            return;
        }
        if (G.rad < BU_RAD)
            G.rad++;
        if (S_MOVE == 1) {
            if (G.cy < -8 * 256)
                G.cy += 64;
        } else if (G.cy > -20 * 256) {
            G.cy -= 64;
        }
    } else {
        if (G.rad <= 2) {
            G.on = 0;
            return;
        }
        G.rad -= 2;
    }
    cx = (S_X >> 10) << 2;                       /* his whole pixel, in Fusion sub-pixels */
    cy = ((S_Y >> 10) << 2) + (G.cy >> 6);
    for (k = 0; k < 2; k++) {
        u32 a = (u32)G.ang + k * 0x8000u;
        s32 wx = cx + ((s32)G.rad * 4 * sin16(a + 0x4000) >> 8), wy = cy + ((s32)G.rad * 4 * sin16(a) >> 8);
        G.wx[k] = wx;
        G.wy[k] = wy;
        bomb_at(wy, wx);
        bomb_at(wy + BU_HALF * 4, wx);
        bomb_at(wy - BU_HALF * 4, wx);
        bomb_at(wy, wx + BU_HALF * 4);
        bomb_at(wy, wx - BU_HALF * 4);
        /* m8 48: and a sprite it touches, as a bomb's blast (Aria: 12 + 1 x INT / 2 a touch, every 25 frames a zombie) */
        blue_touch(wx - BU_HALF * 4, wx + BU_HALF * 4, wy - BU_HALF * 4, wy + BU_HALF * 4, BUER_BASE, WEAK_BEAM_BOMBS,
                   BLUE_TOUCH_COOL, soma_el_blue(SOUL_BUER));
        pillar_touch(wx - BU_HALF * 4, wx + BU_HALF * 4, wy - BU_HALF * 4, wy + BU_HALF * 4);
    }
    flames_step();                      /* m8 40 */
    G.ang = (u16)(G.ang + (G.right ? BU_TURN : -BU_TURN));
}

/* 2026-11-19, the lead: "Buer doesn't activate bomb pillars like bombs do". Fusion's pillar (sprite 0xA7, mf
 * sprites_AI/pillar.c, read) waits hidden in its pose 1 until a bomb, a wave beam or a power bomb touches its box
 * (PillarProjectileCollision), then PillarIdle makes it a solid platform that extends. A wheel of Buer's, the
 * station's bomb, does the same: what PillarIdle does on that touch is done here (its fields, its sound 0x1C2). */
#define PSPRITE_PILLAR 0xA7
extern void sa_SoundPlayNotAlreadyPlaying(u16 sound);   /* mf audio_wrappers.c (boss.c's) */
#define SOUND_PILLAR_EXTENDING 0x1C2
static void pillar_touch(s32 l, s32 r, s32 t, s32 b)
{
    u32 i;
#ifdef SOMA_MUT_BUER_NO_PILLAR      /* the soma-fixes-1118 check's breakage: the wheels leave pillars as before */
    return;
#endif
    for (i = 0; i < 24; i++) {
        volatile u8 *s = sa_gSpriteData + i * 0x38;
        s32 y, x;
        if (!(s[0] & 1) || s[0x1D] != PSPRITE_PILLAR || (s[0x34] & 0x80) || s[0x24] != 1)
            continue;
        y = *(volatile u16 *)(s + 2);
        x = *(volatile u16 *)(s + 4);
        if (y + *(volatile s16 *)(s + 0xA) > b || y + *(volatile s16 *)(s + 0xC) < t
            || x + *(volatile s16 *)(s + 0xE) > r || x + *(volatile s16 *)(s + 0x10) < l)
            continue;
        *(volatile u16 *)(s + 0x14) = 1;                /* health */
        s[0x26] = 0;                                    /* ignoreSamusCollisionTimer */
        s[0x2C] = 0;                                    /* invincibilityStunFlashTimer */
        s[0x25] = 1;                                    /* samusCollision = SSC_SOLID */
        s[0x24] = 2;                                    /* pose: extending */
        *(volatile u16 *)s &= (u16)~(4u | 0x8000u);     /* not NOT_DRAWN, not IGNORE_PROJECTILES */
        s[0x2E] = 16;                                   /* work1 */
        s[0x34] |= 8;                                   /* SP_SOLID_FOR_PROJECTILES */
        sa_SoundPlayNotAlreadyPlaying(SOUND_PILLAR_EXTENDING);
    }
}

/* A Mandragora's hit over the box l..r, t..b (Fusion sub-pixels), once a sprite a throw (its mask): its scream's box,
 * then its blast's (Lane O3). */
static void md_hit(u32 k, s32 l, s32 r, s32 t, s32 b)
{
#ifndef SOMA_MUT_SOULS_HARMLESS     /* the soma-balance check's breakage: the souls hurt nothing, as before */
    /* m8 48: its scream hurts every sprite in its box once, as a power bomb's blast (Aria: the red soul's rule with
     * its multiplier 400; 174 to a zombie on the throw's first frame, measured); E10: on the red souls' missile
     * scale, 88.4 for a new Soma (m8-soma-engine-r3 4). The lead, 2026-11-19 ("give Mandragora the same damage power
     * as a power bomb"): Fusion's power bomb's 50 to a sprite weak to it (mf ProjectilePowerBombDealDamage, read),
     * from a boss's sprite too (ON_MISSILE puts it on the boss's scale first). */
#ifndef SOMA_MUT_MANDRAGORA_RED     /* the soma-fixes-1119d check's breakage: its red-soul worth, as before */
    C.soulDealt += (u16)attack_box(l, r, t, b, MD_PB_DAMAGE * SOMA_DMG_OUT_K, WEAK_POWER_BOMB | ON_MISSILE,
                                   &C.hitMask[k], 0, 0, soma_el_red());
#else
    C.soulDealt += (u16)attack_box(l, r, t, b, red_worth(sa_aria_red_souls[SOUL_MANDRAGORA * 16 + 10]
                                                         | sa_aria_red_souls[SOUL_MANDRAGORA * 16 + 11] << 8),
                                   WEAK_POWER_BOMB | ON_MISSILE, &C.hitMask[k], 0, 0, soma_el_red());
#endif
#else
    (void)k; (void)l; (void)r; (void)t; (void)b;
#endif
}

/* Lane O3: bit 7 of the flash timer (Fusion's power-bomb stun) of every sprite in `mask` set (on) or cleared. */
static void md_stun_mask(u32 mask, u32 on)
{
    u32 i;
    for (i = 0; mask; i++, mask >>= 1) {
        volatile u8 *s = sa_gSpriteData + i * 0x38;
        if ((mask & 1) && (s[0] & 1))
            s[0x2C] = (u8)(on ? s[0x2C] | 0x80 : s[0x2C] & 0x7F);
    }
}

/* Lane O3: the stun cleared on every sprite. */
static void md_stun_clear(void)
{
    md_stun_mask(0xFFFFFF, 0);
}

/* Lane O3: sc_draw, after Fusion's ProjectileUpdate: the stun md_blast_step put on what a Mandragora has hit is taken
 * off again, so that only Fusion's own blast check (which runs between) sees it, and his attacks (which wait out any
 * flash, attack_box) meet those sprites as before. */
static void md_stun_off(void)
{
    u32 k;
    for (k = 0; k < 6; k++)
        if (C.sp[k].on == MD_BLAST)
            md_stun_mask(C.hitMask[k], 0);
}

/* Lane O3: its picture has gone; Fusion's Power Bomb explosion starts at its place, unless one is already going
 * (Fusion's own rule, PowerBombExplosionStart) or the station is not in play. */
static void md_blast_step(u32 k, volatile struct Spear *sp);
static void md_blast_begin(u32 k, volatile struct Spear *sp)
{
    sp->on = 0;
#ifndef SC_MUT_MD_NO_BLAST          /* the soma-mandragora check's breakage: it ends with no blast, as before */
    if (sa_gCurrentPowerBomb[0] || sa_gSubGameMode1 != 2)
        return;
    md_stun_clear();
    sa_PowerBombExplosionStart((u16)(sp->x >> 8), (u16)(sp->y >> 8), 0);
    if (sa_gCurrentPowerBomb[0]) {
        sp->on = MD_BLAST;
        sp->drawn = 0;
        sp->age = 0;
        md_blast_step(k, sp);       /* its first frame now: Fusion's check runs on it later this frame */
    }
#endif
}

/* Lane O3: one frame of its blast: Fusion's explosion's box as it was left last frame (RoomUpdate sets it after the
 * sprites' turn, as Fusion's own check reads it), his hit over it, the stun on what it met, pillars. It ends when
 * Fusion's explosion has (a room load clears it too: mf RoomReset). */
static void md_blast_step(u32 k, volatile struct Spear *sp)
{
    volatile u8 *pb = sa_gCurrentPowerBomb;
    s32 x, y, l, r, t, b;
    if (!pb[0]) {
        md_stun_clear();
        sp->on = 0;
        return;
    }
    if (sp->age < 255)
        sp->age++;
    x = *(volatile u16 *)(pb + 4);
    y = *(volatile u16 *)(pb + 6);
    l = x + *(volatile s16 *)(pb + 8);
    r = x + *(volatile s16 *)(pb + 0xA);
    t = y + *(volatile s16 *)(pb + 0xC);
    b = y + *(volatile s16 *)(pb + 0xE);
    md_hit(k, l, r, t, b);
#ifndef SC_MUT_MD_NO_STUN           /* the soma-reds5b check's breakage: what it has hit is not stunned */
    md_stun_mask(C.hitMask[k], 1);  /* what its scream or blast has hit: Fusion's own check passes it by (taken off in
                                     * sc_draw, md_stun_off) */
#endif
    pillar_touch(l, r, t, b);
}

/* Lane O, round 6's playtest batch (the lead, 2026-11-21: "Add Bomber Armor as an alternate Mandragora ... make the
 * bomb animation match the Power Bomb animation, screen wipe, damage, destroy all blocks etc."; m8-soma-souls.md 42.2):
 * reds.c th_step, as Bomber Armor's bomb goes off (frame 80): Fusion's own Power Bomb explosion at the bomb's place,
 * the slot its blast (MD_BLAST: md_blast_step's hit once a sprite over the explosion's box, the stun, pillars; Fusion's
 * picture, haze, sound, shake and blocks), as Mandragora's end (md_blast_begin). 0, the slot as it was, when Fusion's
 * explosion does not start (one is going, or the station is not in play): the bomb's own blast then. */
u32 sc_pb_blast(u32 k)
{
    volatile struct Spear *sp = &C.sp[k];
    if (k >= 6 || sa_gCurrentPowerBomb[0] || sa_gSubGameMode1 != 2)
        return 0;
    md_stun_clear();
    sa_PowerBombExplosionStart((u16)(sp->x >> 8), (u16)(sp->y >> 8), 0);
    if (!sa_gCurrentPowerBomb[0])
        return 0;
    C.hitMask[k] = 0;
    sp->on = MD_BLAST;
    sp->drawn = 0;
    sp->age = 0;
    md_blast_step(k, sp);
    return 1;
}

/* One frame of a Mandragora (m8 25): its scream's power bomb action over its box, its life. */
static void mandragora_step(u32 k, volatile struct Spear *sp)
{
    s32 cx = sp->x >> 8, cy = sp->y >> 8, bx, by, w = *(volatile u16 *)(sa_gBackgroundsData + 0x1C);
    s32 h = *(volatile u16 *)(sa_gBackgroundsData + 0x1E);
    volatile u16 *clip = *(volatile u16 *volatile *)(sa_gBackgroundsData + 0x18);

    if (++sp->age >= MD_LIFE) {
        md_blast_begin(k, sp);          /* Lane O3: Fusion's Power Bomb explosion (sp->on 0 without one) */
        return;
    }
    sp->drawn = 1;
    sp->dx = sp->x;
    sp->dy = sp->y;
    if (sp->age > MD_SCREAM)
        return;
    /* Lane O, round 6's playtest batch (the lead, 2026-11-21: "Mandragora breaks blocks twice, once on the initial Flash
     * and again on the Power Bomb animation. Have only the single Power Bomb animation do damage, as it does in
     * Fusion"; m8-soma-souls.md 42.1): the scream hurts nothing and breaks nothing; its Power Bomb explosion
     * (md_blast_step: Fusion's own blast breaks the blocks, his hit over its box once a sprite) does both. */
#ifndef SC_MUT_MD_SCREAM_HITS       /* the soma-mandragora check's breakage: the scream hurts and breaks, as before */
    (void)cx; (void)cy; (void)bx; (void)by; (void)w; (void)h; (void)clip;
    return;
#endif
    md_hit(k, cx - MD_HALF * 4, cx + MD_HALF * 4, cy - MD_HALF * 4, cy + MD_HALF * 4);
    if ((sp->age - 1) % 4)
        return;
#ifndef SC_MUT_MANDRAGORA_NO_BLOCKS     /* the soma-mandragora check's breakage: it breaks nothing */
    /* Lane O3 (m8-soma-souls.md 40.1): only the cells an action can change go through ClipdataProcess: a clip value
     * with a behaviour (the room's table, gTilemapAndClipPointers + 8: every breakable or hidden block) or a tilemap
     * value (bit 15: a hatch, water); a plain solid cell (behaviour 0: mf BlockApplyClipdataAction's
     * BlockCheckClipdataAction finds no weakness, and no hatch is one) is passed by. In room 21 the 64 cells' calls
     * lost a frame of Fusion's after every fourth frame of the scream (VERIFIED: soma-reds5b P, 7 frames lost). */
    const u16 *beh = *(const u16 *volatile *)(sa_gTilemapAndClipPointers + 8);
    for (by = (cy - MD_HALF * 4) >> 6; by <= (cy + MD_HALF * 4 - 1) >> 6; by++)
        for (bx = (cx - MD_HALF * 4) >> 6; bx <= (cx + MD_HALF * 4 - 1) >> 6; bx++)
            if (bx >= 0 && by >= 0 && bx < w && by < h && clip[by * w + bx]
#ifndef SC_MUT_MD_ALL_CELLS         /* the soma-reds5b check's breakage: every cell, as before (frames lost) */
                && ((clip[by * w + bx] & 0x8000) || beh[clip[by * w + bx]])
#endif
                ) {
                sa_gCurrentClipdataAffectingAction = CAA_POWER_BOMB;    /* (ClipdataProcess clears it each call) */
                sa_ClipdataProcess((u16)(by * 64 + 32), (u16)(bx * 64 + 32));
                /* a red soul breaks missile blocks too (the lead, 2026-11-18: "let's make it so all red souls can break
                 * missile blocks"), as every other red soul's touch does (missile_at, souls.c missile_box) */
                if (clip[by * w + bx]) {
                    sa_gCurrentClipdataAffectingAction = CAA_MISSILE;
                    sa_ClipdataProcess((u16)(by * 64 + 32), (u16)(bx * 64 + 32));
                }
            }
    sa_gCurrentClipdataAffectingAction = CAA_NONE;
#endif
}

/* m8 29: the Giant Bat's switch for soma.c: 0 off, 1 flying, 2 changing back (R again or 0 MP). */
/* The Buer hop (soma.c hop_wanted): Buer is the blue soul equipped and he has MP for its wheels. */
u32 sc_buer_hop(u32 crouched)
{
#ifndef SOMA_MUT_BUER_R_OFF     /* the soma-fixes-1118 check's breakage: R in a crouch hops with the wheels on */
    if (crouched && G.on)
        return 0;
#else
    (void)crouched;
#endif
    return G.blue == SOUL_BUER && S_MP > 0;
}

u32 sc_bat(void)
{
    return G.blue == SOUL_GIANT_BAT ? G.on : 0;
}

/* soma.c: the flight is over (its end ran out, a hit, a hand-over to Samus's code). */
void sc_bat_end(void)
{
    if (G.blue == SOUL_GIANT_BAT)
        G.on = 0;
}

/* m8 30: Black Panther is on (R held, MP left): soma.c dashes while a direction is held. */
u32 sc_panther(void)
{
    return G.blue == SOUL_BLACK_PANTHER && G.on;
}

/* m8 31: Flying Armor is on (R held, MP left): soma.c lightens his fall. */
u32 sc_float(void)
{
    return G.blue == SOUL_FLYING_ARMOR && G.on;
}

/* m8 30: the blocks his dashing body meets go through Fusion's ClipdataProcess with the speed booster's action, as
 * Samus's boosting body treats them (mf SamusCheckScrewSpeedboosterAffectingEnvironment, read): the side he moves
 * to (three points just outside his box, xs, at his head, middle and knees), the row over his head while he rises,
 * and the row under his feet, with the ground's action there while he stands (CAA_SPEED_BOOST_GROUND: only speed
 * booster blocks break under him, as under her). x, y his middle and feet, h his height, Fusion sub-pixels. */
static void speed_at(s32 ysub, s32 xsub, u32 caa)
{
    if (xsub < 0 || ysub < 0)
        return;
#ifndef SOMA_MUT_PANTHER_NO_BLOCKS  /* the soma-panther check's breakage: his dash breaks nothing */
    sa_gCurrentClipdataAffectingAction = (u8)caa;   /* (ClipdataProcess clears it each call) */
    sa_ClipdataProcess((u16)ysub, (u16)xsub);
    sa_gCurrentClipdataAffectingAction = CAA_NONE;
    G.bombs++;
#endif
}

void sc_panther_blocks(s32 x, s32 y, s32 h, s32 xs, u32 rising, u32 grounded)
{
    s32 d;
    /* m8 48: his dashing body hurts a sprite it meets, as her boosting body does (Aria: 8 + 1 x INT / 2, measured) */
    /* Lane O2, round 6's second batch (the lead: "Panther: Match hitbox to Aria"; m8-soma-souls.md 51.7): Aria's 48 x
     * 48 box (SkillBlackPantherUse, read and measured by the audit, 51.4): 12 px behind him to 36 in front, 40 px up to
     * 8 below his feet, in place of his body (x, y: his place in Fusion sub-pixels; xs is ahead of him) */
#ifndef SC_MUT_PANTHER_BODY         /* the soma-souls-dv check's breakage: his body's box, as before */
    if (xs >= x)
        blue_touch(x - 12 * 4, x + 36 * 4, y - 40 * 4, y + 8 * 4, PANTHER_BASE, WEAK_SPEED_SCREW, PANTHER_COOL,
                   soma_el_blue(SOUL_BLACK_PANTHER));
    else
        blue_touch(x - 36 * 4, x + 12 * 4, y - 40 * 4, y + 8 * 4, PANTHER_BASE, WEAK_SPEED_SCREW, PANTHER_COOL,
                   soma_el_blue(SOUL_BLACK_PANTHER));
#else
    blue_touch(x - 6 * 4, x + 6 * 4, y - h, y, PANTHER_BASE, WEAK_SPEED_SCREW, PANTHER_COOL,
               soma_el_blue(SOUL_BLACK_PANTHER));
#endif
#ifndef SOMA_MUT_PANTHER_NO_RIPPER  /* the soma-swingscale check's breakage (panther): the dash kills no Ripper */
    /* Lane R, round 6 (the lead, 2026-11-20: "Panther can kill a Ripper"; m11-soma-elements.md 14): his dashing body
     * kills a Ripper on touch as her boosting body does (screw_touch, above); every other sprite keeps the touch above */
    /* (the lead, 2026-11-21: "Black Panther: Not kill Gerons": the dash keeps the Ripper's rule, not the ghost's) */
#ifndef SOMA_MUT_PANTHER_ANY        /* the soma-swingscale check's breakage (panthergeron): the ghost's rule for the dash */
    screw_touch(x - 6 * 4, x + 6 * 4, y - h, y, &EL_DASHED, 0);
#else
    screw_touch(x - 6 * 4, x + 6 * 4, y - h, y, &EL_DASHED, 1);
#endif
#endif
    for (d = 0; d < 3; d++) {
        s32 xx = x + (d - 1) * 4 * 4;
        speed_at(y - (d == 0 ? 4 * 4 : d == 1 ? h / 2 : h - 4 * 4), xs, CAA_SPEED_BOOST);
        if (rising)
            speed_at(y - h - 4, xx, CAA_SPEED_BOOST);
        speed_at(y + 4, xx, grounded ? CAA_SPEED_BOOST_GROUND : CAA_SPEED_BOOST);
    }
}

/* Round 4 (the lead, 2026-11-19: "Shinespark blocks that are hit from straight below ... Instead have Hippogryph break
 * those shinespark blocks and add that to the logic"; m8-soma-engine-r4.md 5): soma.c calls this on every frame of the
 * Hippogryph's rise, with the row his head moves into this frame, before his ceiling test. Each of his three columns
 * (as soma.c's row_solid tests them) whose cell holds anything gets Fusion's ClipdataProcess with the speed booster's
 * action (CAA_SPEED_BOOST: what Samus's shinespark puts on the cells she meets; mf block.c and block_data.c, read: it
 * breaks the Speed Booster blocks, reforming or not, and the crumble blocks), so a block above him breaks and the rise
 * goes on through it, as a shinespark up goes through. Black Panther's dash keeps the horizontal ones
 * (sc_panther_blocks). */
void sc_hippo_blocks(s32 xc, s32 ys)
{
    s32 d, w = *(volatile u16 *)(sa_gBackgroundsData + 0x1C), h = *(volatile u16 *)(sa_gBackgroundsData + 0x1E);
    const u16 *clip = *(const u16 *volatile *)(sa_gBackgroundsData + 0x18);
    if (ys < 0 || (ys >> 6) >= h)
        return;
    for (d = -1; d <= 1; d++) {
        s32 xs = xc + d * (6 * 4 - 4);
        if (xs < 0 || (xs >> 6) >= w || !clip[(ys >> 6) * w + (xs >> 6)])
            continue;
        sa_gCurrentClipdataAffectingAction = CAA_SPEED_BOOST;  /* (ClipdataProcess clears it each call) */
        sa_ClipdataProcess((u16)ys, (u16)xs);
    }
    sa_gCurrentClipdataAffectingAction = CAA_NONE;
}

/* Round 5 (the lead, 2026-11-20: "Make slide break beam-breakable blocks"; m8-soma-engine-r5.md 10): soma.c calls this
 * on every frame of his slide with the column a frame's slide ahead of his front edge and his feet; the beam blocks
 * there (a shot block of any kind: mf ClipBehavior 16-21 and 27-31, as lane O2's dive kick takes them, souls.c
 * dk_blocks) at his low body's two heights get Fusion's ClipdataProcess with the beam's action, as his swing's blade
 * does, so he slides on through. Only beam blocks: bomb, missile, Power Bomb, speed, Screw Attack and crumble blocks
 * are walls to the slide. */
extern volatile u8 sa_gTilemapAndClipPointers[];
#define CAA_BEAM 6
void sc_slide_blocks(s32 xs, s32 y, s32 h)
{
#ifdef SOMA_PICKUPS
    {   /* Lane P, round 6's playtest batch (pickups.c soma_pk_box): the slide's front at his feet breaks a canister */
        extern void soma_pk_box(s32 l, s32 r, s32 t, s32 b, u32 by);
        soma_pk_box(xs - 4, xs + 4, y - h, y, 5);
    }
#endif
#ifndef SOMA_MUT_SLIDE_NO_BLOCKS        /* the soma-fixes-1118 check's breakage: the slide breaks nothing, as before */
    volatile u16 *clip = *(volatile u16 *volatile *)(sa_gBackgroundsData + 0x18);
    const u16 *beh = *(const u16 *volatile *)(sa_gTilemapAndClipPointers + 8);
    s32 w = *(volatile u16 *)(sa_gBackgroundsData + 0x1C), hh = *(volatile u16 *)(sa_gBackgroundsData + 0x1E), k;
    for (k = 0; k < 2; k++) {
        s32 ys = y - (k ? h - 4 * 4 : 4 * 4);
        u32 c, b;
        if (xs < 0 || ys < 0 || (xs >> 6) >= w || (ys >> 6) >= hh)
            continue;
        c = clip[(ys >> 6) * w + (xs >> 6)];
        if (!c || (c & 0x8000))
            continue;
        b = beh[c];
        if (!((b >= 16 && b <= 21) || (b >= 27 && b <= 31)))
            continue;
        sa_gCurrentClipdataAffectingAction = CAA_BEAM;   /* (ClipdataProcess clears it each call) */
        sa_ClipdataProcess((u16)ys, (u16)xs);
    }
    sa_gCurrentClipdataAffectingAction = CAA_NONE;
#else
    (void)xs;
    (void)y;
    (void)h;
#endif
}

/* ---- m8-soma-engine-r3 2: a room change (a door) as Aria treats its souls (tools/spikes/soma-mode/soul_door.py,
 * measured in the castle through 03-23's left door; cvaos read). Aria shifts every entity it keeps by the screen's
 * shift, so a kept soul keeps its place relative to him; it deletes the effects (entity slots 0x49 on: the Slime's
 * trail, Buer's flames, the damage numbers, all made by EntityCreateInRange(0x49, 0xCF)) at the transition's start;
 * no soul is drawn while the room changes (each one's drawn flag, +0x59 bit 2, is clear through the transition); and
 * the Slime and Mandragora delete themselves at their first update in the new room because that flag is clear
 * (SkillSlimeUse's end, read), while the Winged Skeleton's spear, Buer's wheels and the Giant Ghost carry on. So on the
 * station: while Fusion is out of play (a door's fade and load, sub-modes 3, 0 and 1) nothing of a soul is drawn;
 * when soma.c finds him moved by Fusion into another room (its re-seed, which runs during the load or the fade-in) the
 * Slime (and its trail) and Mandragora end, a spear keeps its offset from him, the flames and the numbers end, and the
 * sprite slots' waits are cleared (the new room's sprites are new, as Aria's enemies, whose hit lists hold the waits,
 * are). Nothing of this runs on an ordinary frame: lane W's heaviest swings are within a few cycles of Fusion's frame
 * (a check of an earlier version, with a test on every frame, saw one frame lost there). State in lane E's round-3
 * reserve. */
struct Door {               /* at 0x030067C4 */
    u8 area, room;          /* +0 +1 the room he was last placed in by Fusion (mf gCurrentArea, gCurrentRoom) */
    u8 changes;             /* +2 room changes seen (diagnostic) */
    u8 ended;               /* +3 souls ended by a room change (diagnostic) */
};
#define DR (*(volatile struct Door *)0x030067C4)
#define CUR_AREA (*(volatile u8 *)0x0300002C)   /* mf gCurrentArea, gCurrentRoom (linker.ld; MARS's CurrArea and */
#define CUR_ROOM (*(volatile u8 *)0x0300002D)   /* CurrRoom are the same bytes: pickups.c) */
extern volatile s16 sa_gSubGameMode1;

/* Round 5 (m8-soma-engine-r5.md 3.1): which of his thrown red souls end at a room change, as Aria ends them (measured,
 * tools/spikes/soma-mode/soul_door.py: each soul's entities alive on the last frame of play before 03-23's left door and
 * looked for at their first update in 03-13). Aria keeps every entity with its offset from him and each then follows its
 * own rules: the Slime and Mandragora (round 3), the shared thrower's objects (the Skeleton's bone and every other
 * variant: Zombie Soldier, Rock Armor, Waiter Skeleton, Bomber Armor, Giant Skeleton) and the Skull Archer (its archer
 * and arrow) end wherever they are; the spear, the Axe Armor's axe, the Killer Fish, the Blue Crow and Siren go on; the
 * Merman's drops go on near him and end more than 32 px off the new screen (their own rule, as souls.c's); effects (the
 * axe's and fish's trails, the drops' splashes) end. The Bat, Cockatrice and Durga were never out at a door. The kinds
 * are souls.c's and reds.c's (struct Spear +0); a kind added later goes on unless it is named here. */
#define DOOR_BONE 0x11                  /* souls.c SO_BONE */
#define DOOR_ARCHER 0x15                /* reds.c K_ARCHER */
#define DOOR_THROW 0x18                 /* reds.c K_THROW (the thrower's other variants) */
static u32 door_ends(u32 on)
{
    if (on == SL_ON || on == MD_ON)
        return 1;
#ifdef SOMA_MUT_SOULS_DOOR_ON           /* the soma-souldoor check's breakage (round 5): the other red souls go on */
    return 0;
#else
    return on == DOOR_BONE || on == DOOR_ARCHER || on == DOOR_THROW;
#endif
}

static void souls_room_change(s32 dx, s32 dy)
{
    u32 k;
    DR.changes++;
    for (k = 0; k < 6; k++) {
        volatile struct Spear *sp = &C.sp[k];
        if (!sp->on)
            continue;
        if (door_ends(sp->on)) {
            sp->on = 0;
            DR.ended++;
            continue;
        }
        sp->x += dx;
        sp->y += dy;
        sp->dx += dx;
        sp->dy += dy;
        C.hitMask[k] = 0;
    }
    TR.slot[0] = 0;
    TR.slot[1] = 0;
    for (k = 0; k < 4; k++)
        FL.f[k].on = 0;
#ifdef SOMA_MUT_NUMBERS
    for (k = 0; k < 3; k++)
        NUM.n[k].age = 0;
#endif
    for (k = 0; k < 24; k++) {
        CD[k] = 0;
        RW[k] = 0;                      /* m8-soma-engine-r3 3 */
    }
    RW_LEFT = 0;
    if (BR_ON)
        souls_cato_off();               /* m8 61: the breath's clouds end (R held breathes again in the new room) */
}

/* soma.c, when Fusion has moved him (its re-seed: a room load, a door, an elevator, a sprite he stands on); ox, oy his
 * place before, as S_X and S_Y. */
void sc_room_moved(s32 ox, s32 oy)
{
#ifndef SOMA_MUT_SOULS_DOOR     /* the soma-souldoor check's breakage: the souls go on in the new room, as before */
    if (CUR_AREA != DR.area || CUR_ROOM != DR.room)
        souls_room_change(S_X - ox, S_Y - oy);
#endif
    DR.area = CUR_AREA;
    DR.room = CUR_ROOM;
}

/* Nothing of a soul is drawn this frame (soma_gfx.c draws him while a door changes the room). */
#ifdef SOMA_MUT_SOULS_DOOR      /* the soma-souldoor check's breakage: the souls drawn through a door, as before */
#define souls_hidden() 0
#else
#define souls_hidden() (sa_gSubGameMode1 != 2)
#endif

/* Lane O, round 6's playtest batch (m8-soma-souls.md 42.2): whenever Fusion's Power Bomb explosion ends, the stun
 * (bit 7 of the flash timer) is taken off every sprite, whether or not a blast slot of his still runs. With power bombs
 * in her kit Fusion's own blast check stuns every sprite it touches, and only a new power bomb clears that in Fusion;
 * his attacks pass a stunned sprite by (attack_box), so a slot gone before the explosion ended (measured: soma-elements-c
 * on the MARS demo base, Bomber Armor's blast, then Nightmare met by no swing) left its sprites out of his reach. */
#define PB_WAS (*(volatile u8 *)0x03006F40)     /* (lane O's playtest batch RAM, r6-ram.md) the explosion ran last frame */

/* Every frame of soma_update: fly the spears. */
void sc_souls_step(void)
{
    u32 k, worn, diff;
    {
        u32 on = sa_gCurrentPowerBomb[0] != 0;
#ifndef SC_MUT_PB_STUN_STAYS    /* the soma-reds-thrower check's breakage: the stun stays when the slot went first */
        if (PB_WAS && !on)
            md_stun_clear();
#endif
        PB_WAS = (u8)on;
    }
    nums_step();                    /* m8 44: the damage numbers' clock */
    /* m8 48: the blue souls' touch, per sprite slot. The integration of round 3: tested four slots a word (CD is
     * word-aligned), so that a frame with no wait running costs six tests, not 24: with every lane's per-frame work
     * merged, lane W's crouched Claimh Solais swing on the MARS demo base lost a frame (soma-weapon-gfx-mars-demo; the
     * swing is within a few cycles of Fusion's frame, m8-soma-engine-r3 2.3). The same waits, counted the same way. */
    for (k = 0; k < 6; k++)
        if (((volatile u32 *)CD)[k]) {
            u32 j;
            for (j = 4 * k; j < 4 * k + 4; j++)
                if (CD[j])
                    CD[j]--;
        }
    if (RW_LEFT) {                  /* m8-soma-engine-r3 3: the red souls' wait (Aria's counts down after the enemy's
                                     * update; the station's before the souls meet anything: the same 16 frames) */
        RW_LEFT--;
        for (k = 0; k < 24; k++)
            if (RW[k])
                RW[k]--;
    }
    guard_step();
    worn = C.soul;
    diff = 0;
    for (k = 0; k < 6; k++) {
        volatile struct Spear *sp = &C.sp[k];
        s32 cx, cy, tip;
        if (!sp->on)
            continue;
#ifndef REDS_MUT_SWAP_ENDS          /* the soma-reds5b check's breakage: a set's change ends its souls, as before */
        if (sp->on != MD_BLAST) {   /* Lane O3 (40.4): each slot steps as the soul it was thrown with (a blast reads */
            u32 s = SLOT_SOUL[k];   /* none: C.soul stays a soul that is out, for the V-blank's sc_transfer) */
            C.soul = (u8)s;
            if (s != worn)
                diff = s;
        }
#endif
        if (sp->on == SL_ON) {
            slime_step(k, sp);
            continue;
        }
        if (sp->on == MD_ON) {
            mandragora_step(k, sp);
            continue;
        }
        if (sp->on == MD_BLAST) {                   /* Lane O3: its Power Bomb explosion */
            md_blast_step(k, sp);
            continue;
        }
        if (sp->on >= 0x10) {                       /* Lane O (souls.c): the other red souls */
            extern void souls_red_step(u32 k, volatile struct Spear *sp);
            souls_red_step(k, sp);
            continue;
        }
        /* What is drawn this frame is where it was before this frame's move. That is Aria's own order on screen (its
         * OAM shows the entity's place of the frame before), and Fusion shows the OAM written now one frame later:
         * so on the throw frame the first place is written (seen one frame after the press, as in Aria), and from
         * then on the place after this frame's move. */
        if (sp->on == 2) {
            if (++sp->age > SP_STUCK)
                sp->on = 0;
#ifndef SC_MUT_SPEAR_ONCE
            else if (sp->age < SP_STUCK)
                spear_hits(k, sp);      /* round 4, E15: Aria's spear hurts while it stands stuck (its hit entity
                                         * lives to the frame before the spear goes, measured) */
#endif
            continue;
        }
        if (!sp->drawn) {               /* the frame it is thrown: it has its first position */
            sp->drawn = 1;
            sp->dx = sp->x;
            sp->dy = sp->y;
            C.ang[k] = SP_ANGLE0;
            continue;
        }
        sp->vy += SP_G;
        sp->y += sp->vy;
        sp->x += sp->right ? SP_VX : -SP_VX;
        cx = sp->x >> 8;
        cy = sp->y >> 8;
        tip = cx + (sp->right ? SP_TIP * 4 : -SP_TIP * 4);
        if (++sp->age > SP_MAX_FLIGHT || cx < 0 || cx >= (s32)(*(volatile u16 *)(sa_gBackgroundsData + 0x1C)) * 64
            || cy < 0) {
            sp->on = 0;
            continue;
        }
        spear_hits(k, sp);
        /* Blocks and hatches at its point, as Fusion's missile would treat them. */
        if (tip >= 0) {
            sa_gCurrentClipdataAffectingAction = CAA_MISSILE;
            sa_ClipdataProcess((u16)cy, (u16)tip);
            sa_gCurrentClipdataAffectingAction = CAA_NONE;
        }
        sp->dx = sp->x;
        sp->dy = sp->y;
        if (C.ang[k] < 64)
            C.ang[k]++;                 /* it turns one unit a frame as it flies (past straight down: ASSUMED kept) */
        if (solid(cy + SP_STOP_BELOW * 4, cx) || solid(cy, tip)) {
            sp->on = 2;
            sp->age = 0;
        }
    }
    C.soul = (u8)worn;              /* Lane O3: the soul he wears again */
    OUT_DIFF = (u8)diff;
    /* Lane O, round 6 (sight.c, m8-soma-souls.md 41): the bits this frame's souls set (the dish, the doll, Nemesis,
     * Chronomage) take effect for Fusion's SpriteUpdate, which runs after his update; read as two halfwords (struct
     * Sight +0 mode and next, +6 neg and held) so that a frame with none costs two loads */
    if (*(volatile u16 *)0x03006EA0 | *(volatile u16 *)0x03006EA6) {
        extern void sight_update(void);
        sight_update();
    }
}

/* ---- drawing (called from soma_gfx.c) ----
 * The spear is the 32 x 32 cell at column 12 of the Winged Skeleton soul's 16 x 4 tile sheet in the Aria half; only the
 * cell's two middle rows hold pixels (measured: the first and last rows of the cell are empty in Aria's VRAM), so it is
 * drawn as one 32 x 16 OAM entry from OBJ tiles 0x80-0x83 and 0xA0-0xA3. Those are the first columns of the two tile
 * rows Fusion keeps Samus's beam graphics in (mf projectile.c, VRAM_OBJ_ADDR_COORDS(0, 4) and (0, 5)); nothing of hers
 * is fired while he is the hero. The sheet's palette goes to OBJ row 2 through Fusion's own Samus palette buffer
 * (soma_gfx.c), so Fusion's fades reach it. */
extern const u8 sa_aria_wskel_sheet[];
extern const u8 sa_aria_slime_tile[];           /* m8 23: its two 8 x 8 tiles, the second 0x200 after the first */
extern const u16 sa_aria_wskel_palette[], sa_aria_slime_palette[], sa_aria_buer_palette[];
extern const u8 sa_aria_buer_tile[];            /* m8 24: a wheel's 16 x 16 cell: two tiles, two more 0x200 on */
#define BU_TILE 0x86                            /* 0x86-0x87 and 0xA6-0xA7 */
/* m8 35: the Giant Ghost's 32 x 32 cell (sa_aria_ghost_tile: four tiles a row, rows 0x200 apart) drawn as two
 * 32 x 16 entries, its top half from OBJ tiles 0x88-0x8B and 0xA8-0xAB, its bottom half from 0x8C-0x8F and
 * 0xAC-0xAF (the rest of Samus's beam rows, lane E's: m8-orchestration.md 8). */
extern const u8 sa_aria_ghost_tile[];
extern const u16 sa_aria_ghost_palette[];
/* m8 37: Flying Armor's sheet (rows 0x200 apart): its two 32 x 32 cells at columns 0-3 and 4-7, drawn as the ghost's
 * are, from the same OBJ tiles (one blue soul at a time). */
extern const u8 sa_aria_armor_sheet[];
extern const u16 sa_aria_armor_palette[];
#define GH_TILE 0x88
#define GH_MATRIX 25                            /* OAM matrix while it grows and shrinks (the spears have 26-31) */
/* m8 36: Mandragora's sheet (16 x 4 tiles, rows 0x200 apart, sa_aria_mandragora_sheet): the leaf cell of the frame in
 * OBJ tiles 0x90-0x97 and 0xB0-0xB7 (a 32 x 32 leaf as two 32 x 16 halves, its top half at 0x90, its bottom at
 * 0x94; a 16 x 16 leaf at 0x90), the stalk's two 8 x 16 cells at 0x98/0xB8 and 0x99/0xB9. */
extern const u8 sa_aria_mandragora_sheet[];
extern const u16 sa_aria_mandragora_palette[];
#define MDP_LEAF 0x90
#define MDP_STALK 0x98
#define SL_TILE 0x84                            /* and 0xA4: beside the spear's, in Samus's beam rows */
#define SLT_TILE 0x9A                           /* m8 39: and 0xBA, the trail's smallest two cells; its head's
                                                 * second cell at 0x85, the trail's two larger at 0xA4 and 0xA5 */
#define FLM_TILE 0x9B                           /* m8 40: Buer's flames' cells 0xA3 at 0x9B, 0xA2 at 0xBB, 0xA1 at
                                                 * 0xBC */
extern const u8 sa_aria_buer_sheet[];           /* m8 40: the wheel's 8 cells, 0x40 apart (two tiles, two more
                                                 * 0x200 on) */
extern u16 sa_gOamData[];
extern volatile u16 sa_gBg1XPosition, sa_gBg1YPosition;
#define VRAM_OBJ ((volatile u32 *)0x06010000)
#define SP_TILE 0x80
#define SP_PAL_ROW 2

u32 sc_spear_active(void)
{
    u32 k;
    for (k = 0; k < 6; k++)
        if (C.sp[k].on && C.sp[k].on != MD_BLAST)  /* Lane O3: a Mandragora's blast draws nothing of his */
            return 1;
    if (PIC.gleave)
        return 1;                                   /* m8 35: the ghost shrinking away */
    return G.on != 0 && G.blue != SOUL_GIANT_BAT    /* m8 24: or Buer's wheels (row 2's colours, the tiles); the */
        && G.blue != SOUL_SHADOW_KNIGHT             /* bat (m8 29) is drawn from his own frames; Lane O2: the knight
                                                     * from its own slot and row (souls.c) */
        && !(G.blue < 32 && ((BLUES_BUILT | 1u << SOUL_ALURA_UNE) >> G.blue & 1));   /* and round 5's companions
                                                     * (blues.c's drawer; Alura Une's flower since round 6's batch) */
}

/* m8 35: the Giant Ghost's picture is out (growing, out, or shrinking away). */
static u32 ghost_shown(void)
{
    return (G.on == 1 && G.blue == SOUL_GIANT_GHOST) || PIC.gleave;
}

/* m8 37: Flying Armor's picture is out (R held, MP left: its float is on). */
static u32 armor_shown(void)
{
    return G.on == 1 && G.blue == SOUL_FLYING_ARMOR && !PIC.gleave;
}

/* The colours of the soul that is out (soma_gfx.c puts them in OBJ row 2). */
static u32 red_out(void)
{
    u32 k;
    for (k = 0; k < 6; k++)
        if (C.sp[k].on && C.sp[k].on != MD_BLAST)  /* Lane O3: nor holds row 2 */
            return 1;
    return 0;
}

/* m8 61: Catoblepas's clouds are drawn (he breathes and no red soul is out: the clouds take the souls' rows' tiles and
 * row 2, which a red soul out holds). */
static u32 clouds_shown(void)
{
    return G.on && G.blue == SOUL_CATOBLEPAS && !red_out();
}

/* Lane O2, round 6's playtest batch (blues.c cd_draw, m8-soma-souls.md 51.1): the red souls' tiles (0x80-0xBC) and row 2
 * are free for a blue companion with no free sprite graphics slot: no red soul out, no ghost leaving, not the SA-X's
 * Soma's soul (lane S's Mh +3). */
u32 sc_red_tiles_free(void)
{
    extern u32 mirror_soul_out(void);
    return !red_out() && !PIC.gleave && !(*(volatile u8 *)0x03006C43 && mirror_soul_out());
}

static const u16 *soul_palette(void)
{
    extern const u16 *cd_row2(void);
    if (!red_out() && cd_row2())
        return cd_row2();                       /* Lane O2 (51.1): a companion drawn in the red souls' tiles */
    if (clouds_shown()) {
        extern const u16 *souls_cato_palette(void);
        return souls_cato_palette();
    }
    if (!red_out() && G.on && G.blue == SOUL_BUER)
        return sa_aria_buer_palette;            /* m8 24: the wheels' (they share row 2 with a thrown soul's) */
    if (!red_out() && ghost_shown())
        return sa_aria_ghost_palette;           /* m8 35: the ghost's, the same way */
    if (!red_out() && armor_shown())
        return sa_aria_armor_palette;           /* m8 37: the armour's */
    {                                           /* Lane O (souls.c): the other red souls' */
        extern const u16 *souls_red_palette(u32 soul);
        const u16 *p = souls_red_palette(C.soul);
        if (p)
            return p;
    }
    if (C.soul == SOUL_MANDRAGORA)
        return sa_aria_mandragora_palette;      /* m8 36 */
    return C.soul == SOUL_SLIME ? sa_aria_slime_palette : sa_aria_wskel_palette;
}

/* m8 36: Mandragora's picture, frame by frame as Aria showed it on screen (tools/spikes/soma-mode/mandragora_frames.py,
 * thrown left, counted from the UP+B press): bit 0 the stalk's phase (its two cells 1 px apart or together), bits 1-3
 * the leaf cell (MDL_*), 0x80 nothing shown (the press frame and the blinking of its last state). After the table:
 * nothing. */
enum { MDL_NONE, MDL_BUD, MDL_SMALL1, MDL_SMALL2, MDL_BIG1, MDL_BIG2, MDL_DIAG_A, MDL_DIAG_B };
static const u8 MD_PIC[72] = {
    0x80, 0x00, 0x00, 0x00, 0x01, 0x01, 0x01, 0x00, 0x00, 0x00, 0x03, 0x03, 0x03, 0x04, 0x04, 0x04, 0x07, 0x07,
    0x07, 0x08, 0x08, 0x07, 0x07, 0x08, 0x08, 0x04, 0x04, 0x0B, 0x0B, 0x08, 0x08, 0x0B, 0x0B, 0x0D, 0x0D, 0x0E,
    0x0E, 0x0B, 0x0B, 0x08, 0x08, 0x0B, 0x0B, 0x0D, 0x0D, 0x0E, 0x0E, 0x0B, 0x0B, 0x08, 0x08, 0x0B, 0x0B, 0x0D,
    0x0D, 0x0E, 0x0E, 0x0B, 0x0B, 0x08, 0x08, 0x0B, 0x0B, 0x80, 0x0D, 0x80, 0x0E, 0x80, 0x0B, 0x80, 0x08, 0x80,
};
/* Each leaf cell: its sheet row and column (Aria's VRAM tile 0x300 + 32 row + 16 + column), 32 x 32 or 16 x 16. */
static const u8 MD_LEAF_RC[8][3] = {
    {0, 0, 0}, {2, 10, 16}, {0, 10, 16}, {0, 8, 16}, {0, 4, 32}, {0, 0, 32}, {0, 12, 32}, {0, 12, 32},
};
#define MD_PIC_LAG 0                            /* table frame = the Spear's age + this (measured by soma-pictures) */

static u32 md_code(volatile struct Spear *sp)
{
    u32 f = (u32)sp->age + MD_PIC_LAG;
    return f < sizeof MD_PIC ? MD_PIC[f] : 0x80;
}

static void md_transfer(void)
{
    u32 r, w, k = PIC.mleaf, rows = MD_LEAF_RC[k][2] / 8, cols = MD_LEAF_RC[k][2] / 8;
    for (r = 0; r < rows; r++) {
        const u32 *src = (const u32 *)(sa_aria_mandragora_sheet + (MD_LEAF_RC[k][0] + r) * 0x200
                                       + MD_LEAF_RC[k][1] * 0x20);
        volatile u32 *d = VRAM_OBJ + (MDP_LEAF + (r & 2) * 2 + 32 * (r & 1)) * 8;
        for (w = 0; w < cols * 8; w++)
            d[w] = src[w];
    }
    for (r = 0; r < 2; r++)                     /* the stalk: sheet (2 + r, 9) and (2 + r, 8) */
        for (w = 0; w < 8; w++) {
            VRAM_OBJ[(MDP_STALK + 32 * r) * 8 + w] = ((const u32 *)(sa_aria_mandragora_sheet + (2 + r) * 0x200
                                                                       + 9 * 0x20))[w];
            VRAM_OBJ[(MDP_STALK + 1 + 32 * r) * 8 + w] = ((const u32 *)(sa_aria_mandragora_sheet + (2 + r) * 0x200
                                                                           + 8 * 0x20))[w];
        }
}

/* One OAM entry; returns the next slot. shape/size as the hardware's; flips 1 h, 2 v. */
static u32 put(u32 slot, s32 x, s32 y, u32 shape, u32 size, u32 tile, u32 flips, u32 prio)
{
    u16 *o;
    if (slot >= 128 || x <= -64 || x >= 240 || y <= -64 || y >= 160)
        return slot;
    o = sa_gOamData + 4 * slot;
    o[0] = (u16)((y & 0xFF) | (shape << 14));
    o[1] = (u16)((x & 0x1FF) | ((flips & 3) << 12) | (size << 14));
    o[2] = (u16)(tile | (prio << 10) | (SP_PAL_ROW << 12));
    return slot + 1;
}

/* A 32 x 32 cell held as two 32 x 16 halves (top at `tile`, bottom at tile + 4), drawn at (x, y) with flips. */
static u32 put32(u32 slot, s32 x, s32 y, u32 tile, u32 flips, u32 prio)
{
    u32 v = (flips & 2) != 0;
    slot = put(slot, x, y + (v ? 16 : 0), 1, 2, tile, flips, prio);
    return put(slot, x, y + (v ? 0 : 16), 1, 2, tile + 4, flips, prio);
}

/* m8 36: one Mandragora as Aria draws it (behind him): a 16 px stalk (two 8 x 16 cells, mirrored) at its centre in
 * front of its leaf cell
 * four times, mirrored about the centre (the two diagonal frames twice); mirrored whole when made facing right
 * (measured both ways). Drawn opaque: Aria's entries are semi-transparent (OBJ mode 1), which on the station would
 * blend by whatever the room's BLDCNT holds. */
static u32 md_draw(volatile struct Spear *sp, u32 slot, u32 prio)
{
    u32 c = md_code(sp), k, ph, n, big;
    s32 ex, ey;
    static const signed char Q[4][3] = { {-1, -1, 0}, {0, -1, 1}, {-1, 0, 2}, {0, 0, 3} };  /* quadrant x, y, flips */
#ifdef SC_MUT_NO_MD_PIC        /* the soma-pictures check's breakage: Mandragora is not drawn (as before m8 36) */
    c = 0x80;
#endif
    if (c & 0x80)
        return slot;
    k = (c >> 1) & 7;
    ph = c & 1;
    PIC.mleaf = (u8)(k ? k : MDL_BUD);          /* (the copy also brings the stalk; MDL_BUD's cell is harmless) */
    PIC.mright = sp->right;
    PIC.mdrawn++;
    ex = ((sp->dx >> 8) >> 2) - (sa_gBg1XPosition >> 2);
    ey = ((sp->dy >> 8) >> 2) - (sa_gBg1YPosition >> 2);
    slot = put(slot, ex - 8, ey - 16 + (s32)ph, 2, 0, MDP_STALK, 1, prio);     /* the stalk, in front of the leaves */
    slot = put(slot, ex, ey - 16 + (s32)ph, 2, 0, MDP_STALK, 0, prio);
    slot = put(slot, ex - 8, ey - (s32)ph, 2, 0, MDP_STALK + 1, 1, prio);
    slot = put(slot, ex, ey - (s32)ph, 2, 0, MDP_STALK + 1, 0, prio);
    if (k) {
        big = MD_LEAF_RC[k][2] == 32;
        u32 kk = k;
        if (sp->right && (k == MDL_DIAG_A || k == MDL_DIAG_B))
            kk = MDL_DIAG_A + MDL_DIAG_B - k;   /* mirrored: the other diagonal */
        for (n = 0; n < 4; n++) {
            u32 q = n, fl;
            if (kk == MDL_DIAG_A && n != 1 && n != 2)
                continue;
            if (kk == MDL_DIAG_B && n != 0 && n != 3)
                continue;
            fl = (u32)Q[q][2];
            if (big)
                slot = put32(slot, ex + 32 * Q[q][0], ey + 32 * Q[q][1], MDP_LEAF, fl, prio);
            else
                slot = put(slot, ex + 16 * Q[q][0], ey + 16 * Q[q][1], 0, 1, MDP_LEAF, fl, prio);
        }
    }
    return slot;
}

/* m8 35: the Giant Ghost as Aria draws it (tools/spikes/soma-mode/ghost_frames.py, both facings): one 32 x 32 picture
 * in front of him, its bottom at his feet; on the screen frame after R nothing, then 8 frames growing from 1/8 to its
 * size (an affine entry, mirrored by his facing, its place by the table below), then plain, flipped against his
 * facing every 3 frames with the 1 px step Aria's frame gives it; after R again (or 0 MP) 8 frames shrinking the same
 * way. Places from his body's top-left part (soma_gfx.c's x and y). */
static const u8 GH_AFF_DY[9] = { 0, 29, 27, 26, 24, 22, 21, 19, 18 };
#define GH_LAG 0                                /* the screen frame of Aria's table = PIC.gage - this */

static u32 ghost_draw(u32 slot, s32 bx, s32 by, u32 left, u32 prio)
{
    u32 k = 0, plain = 0, m = 0, v;
    s32 x, y;
    u16 *o;
#ifdef SC_MUT_NO_GHOST_PIC     /* the soma-pictures check's breakage: the ghost is not drawn (as before m8 35) */
    return slot;
#endif
    if (G.on == 1 && G.blue == SOUL_GIANT_GHOST) {
        u32 f = PIC.gage > GH_LAG ? PIC.gage - GH_LAG : 0;
        if (f == 0)
            return slot;
        if (f <= 8) {
            k = f;
        } else {
            plain = 1;
            m = ((f - 7) / 3) & 1;
        }
    } else if (PIC.gleave) {
        k = PIC.gleave - 1;                     /* 7 .. 1, then none */
        if (k == 0)
            return slot;
    } else {
        return slot;
    }
    if (slot + 2 > 128)
        return slot;
    PIC.gdrawn++;
    if (plain) {
        x = bx + 16 + (m ? (left ? -1 : 1) : 0);
        return put32(slot, x, by + 15, GH_TILE, (left ^ m) & 1, prio);
    }
    /* growing or shrinking: Aria's one 32 x 32 affine entry scaled by k/8 about its centre; here its two halves with
     * one matrix, each centred where that half of the scaled picture lies */
    v = 2048 / k;
    sa_gOamData[(GH_MATRIX * 4 + 0) * 4 + 3] = (u16)(left ? -(s32)v : (s32)v);
    sa_gOamData[(GH_MATRIX * 4 + 1) * 4 + 3] = 0;
    sa_gOamData[(GH_MATRIX * 4 + 2) * 4 + 3] = 0;
    sa_gOamData[(GH_MATRIX * 4 + 3) * 4 + 3] = (u16)v;
    x = bx + (k < 4 ? (left ? 15 : 16) : (left ? 14 : 17));
    y = by + GH_AFF_DY[k];
    for (m = 0; m < 2; m++) {
        s32 yy = y + 8 + (m ? (s32)k : -(s32)k);
        if (x <= -32 || x >= 240 || yy <= -16 || yy >= 160)
            continue;
        o = sa_gOamData + 4 * slot;
        o[0] = (u16)((yy & 0xFF) | 0x100 | (1u << 14));          /* affine, wide */
        o[1] = (u16)((x & 0x1FF) | (GH_MATRIX << 9) | (2u << 14)); /* 32 x 16 */
        o[2] = (u16)((GH_TILE + 4 * m) | (prio << 10) | (SP_PAL_ROW << 12));
        slot++;
    }
    return slot;
}

/* m8 37: Flying Armor as Aria draws it (tools/spikes/soma-mode/armor_frames.py, both facings): one 32 x 32 picture
 * in front of him, from the screen frame after R is pressed to the one it is let go on: its first cell for 10 frames,
 * its second for 10, and so on; the first 1 px lower than the second. Its top-left from his body's: 28 px on and
 * mirrored when he faces left, 4 px on when right; 1 (2) px above. */
#define FA_LAG 0                                /* the screen frame of Aria's = PIC.gage - this */
static u32 armor_cell(void)
{
    u32 f = PIC.gage > FA_LAG ? PIC.gage - FA_LAG : 0;
    return f ? ((f - 1) / 10) & 1 : 0;
}

static u32 armor_draw(u32 slot, s32 bx, s32 by, u32 left, u32 prio)
{
#ifdef SC_MUT_NO_ARMOR_PIC      /* the soma-pictures check's breakage: the armour is not drawn (as before m8 37) */
    return slot;
#endif
    if (!armor_shown() || PIC.gage <= FA_LAG || slot + 2 > 128)
        return slot;
    PIC.gdrawn++;
    return put32(slot, bx + (left ? 28 : 4), by - 1 - (s32)armor_cell(), GH_TILE, left, prio);
}

/* ---- m8-soma-engine-r3 8 (E13): Aria's LEVEL UP sign on the station ----
 * Aria (cvaos sub_080455BC, sub_08045454 and sub_08045270, read; tools/spikes/soma-mode/levelup.py, measured): the
 * frame a kill raises his level makes the sign (its count n is 1 at the end of that frame) and starts song 0xBC. On its
 * n = 2 the game stops (sub_0800C5A8(0), EwramData +0xA074 bit 0: every entity but the sign and its sparkles stands still,
 * him included, and the menu is refused) until n passes its life, 60; the world runs again on the frame after. The word
 * (one 32 x 16 OAM entry, Aria's common sheet cells (8, 12..15) and (9, 12..15), OBJ row 6) is drawn from n = 3 centred
 * 32 px over his feet, through a matrix that opens it out sideways, then upwards (the measured matrices below), and
 * from n = 53 on every other frame; a sparkle (sheet cell (5, 3), the same row) is made on every odd n from 3 to 39 at
 * his feet less 6 px, flying out at 1.5 px a frame at a random angle (one of 256), slowed by a 64th of that every frame
 * and pulled up by 1/16 px a frame more every frame, 21 frames of it, drawn for those frames. Everything below is that, frame for frame, as the hardware OAM shows it
 * (both worlds show a frame's OAM on the next).
 * On the station: the game stands still by Fusion's own rule, gPreventMovementTimer (mf in_game.c: SamusUpdate, so his
 * whole update, is not run; SpriteUpdate stops the sprites; the pause is refused, mf ProcessPauseButtonPress), set on
 * n = 2 and put back to 0 on the sign's last frame; soma_gfx.c keeps his animation still meanwhile. The word and the
 * sparkle take the first five tiles of the highest sprite graphics slot the room's set leaves free (lv_free_slot: slot 7,
 * the unused debug sprite's, in most rooms) and that slot's palette row, written each VBlank while the sign shows; OAM
 * matrix 24 (Fusion's sprites take the matrix of their slot, 0-23, and 28-31 for the rest: mf sprite.c). */
struct Lv {                 /* at 0x0300648A (lane E's reserve; 0x0300648F still free) */
    u8 n;                   /* +0 the sign's frame count, as Aria's +0x0D: 1 on the frame of the kill, 0 none */
    u8 seed;                /* +1 the sparkles' angles */
    u8 shown;               /* +2 signs begun */
    u8 stops;               /* +3 frames the station stood still for a sign */
    u8 slot;                /* +4 the sprite graphics slot its pictures take, plus one; 0 none free (no picture) */
};
#define LV (*(volatile struct Lv *)0x0300648A)
#define LV_STOP 2                       /* the n the game stops on (Aria's sub_08045454: n == 2) */
#define LV_LIFE 60                      /* its +0x19 (table 0x085251F4[0] +1, measured 60) */
#define LV_BLINK 52                     /* from 53 on, drawn on even n only */
#define LV_SPARKS 19                    /* odd n 3 .. 39 */
#define LV_TILE (0x200 + 0x40 * (LV.slot - 1u))    /* the slot's first tiles: columns 0-3 of its two rows */
#define LV_SPARK_TILE (LV_TILE + 4)
#define LV_ROW (8 + LV.slot - 1u)                   /* the slot's palette row (mf SpriteLoadPal: row 8 + slot) */
#define SET_IDS ((volatile u8 *)0x03000680)         /* mf gSpritesetSpriteIds[15] */
#define SET_SLOTS ((volatile u8 *)0x0300068F)       /* mf gSpritesetSpriteGfxSlots[15] */
#define DEBUG_SPRITE 0x10                           /* mf PSPRITE_UNUSED_16: an empty entry of the set */
extern const u32 sa_f_sSpritesGraphicsLength[];     /* by sprite id - 0x10, bytes (0x800 a slot) */
#define LV_MATRIX 24
#define LV_BEGUN 0x80                   /* LV.n: made in this frame's update, not yet counted */
#define LV_RISE 0x1000                  /* a sparkle's upward pull, 1/16 px a frame each frame (sub_080451F4: +0x4C less
                                         * 0x1000 an update when +0x1A is 0, as sub_08045270 leaves it) */
extern volatile u16 sa_gPreventMovementTimer;
extern volatile u8 sa_gFrameCounter8Bit;
extern const u8 sa_aria_levelup_tile[];           /* the word's cells: four tiles a row, the second row 0x200 on */
extern const u16 sa_aria_effects_palette[];       /* Aria's OBJ row 6 */
extern const u16 sa_aria_sine[];

/* The word's matrix (pa, pd; pb and pc are 0) on the frames 3 to 16 it shows, Aria's (measured: the hardware OAM's
 * matrix 10 in the castle, frame by frame); from 17 on the identity. */
static const u16 LV_MAT[14][2] = {
    {16384, 2048}, {5957, 2048}, {3449, 2048}, {2184, 2048}, {1524, 2048}, {1129, 2048}, {885, 32767},
    {704, 16384}, {579, 3449}, {485, 1524}, {414, 885}, {362, 579}, {318, 414}, {284, 318},
};

/* cvaos sub_080009E4: the sine of a (0x10000 a turn) in 16.16, from Aria's own quarter table (as weapons.c's). */
static s32 lv_sine(s32 a)
{
    u32 v, neg;
    a = (a + 8) & 0xFFFF;
    neg = a & 0x8000;
    if (neg)
        a -= 0x8000;
    if (a & 0x4000)
        v = (a & 0xFFFFBFF0) ? sa_aria_sine[(0x800F - a) >> 4] : 0x10000;
    else
        v = sa_aria_sine[a >> 4];
    return neg ? -(s32)v : (s32)v;
}

/* The highest of Fusion's eight sprite graphics slots that no sprite of the room's set takes (mf SpriteLoadSpriteset: a
 * sprite's graphics fill its slot and, when longer, the slots after it), plus one; 0 when none is free. Slot 7 holds the
 * unused debug sprite unless the set gives it a sprite or a long graphics reaches it: 17 of Fusion's 130 sets do
 * (counted from mf's tables), so the slot is chosen at the sign's start. */
static u32 gs_set_free(void)
{
    u32 s, i, used = 0;
    for (i = 0; i < 15; i++) {
        u32 id = SET_IDS[i], first = SET_SLOTS[i] & 7, n;
        if (id == DEBUG_SPRITE || id < 0x10)
            continue;
        n = (sa_f_sSpritesGraphicsLength[id - 0x10] + 0x7FF) >> 11;
        for (s = first; s < first + n && s < 8; s++)
            used |= 1u << s;
    }
    {
        /* Lane B, third playtest batch (m8-soma-bosses.md 13.3): Fusion's escape holds slot 7 (its timer, the
         * gunship's beam) while it is on (boss.c) */
        extern u32 boss_fusion_slots(void);
        used |= boss_fusion_slots();
    }
#ifndef SOMA_MUT_SHEET_SLOTS_OLD    /* the sox-monster-head check's breakage: the room's set alone, as before */
    /* Lane SX (the lead, 2026-11-22: "The second phase monster gets some odd graphics at the top of its head when hit";
     * m14-sox.md 12.2): a sprite Fusion makes outside the room's set has its own sheet from its graphics slot
     * (SpriteData +0x1F), which the set does not count. The SA-X's monster (0xC1, not in the Operations Deck's set) has
     * 0x4000 bytes from slot 0, every slot (measured: tiles 0x212-0x3FE drawn), so the element hit effects took slot 7
     * and wrote their frame over tiles of its head, which stay so (Fusion copies a sheet once). Every live primary
     * whose id the set does not hold now counts its sheet as the set's entries do. */
    for (i = 0; i < 24; i++) {
        volatile u8 *q = sa_gSpriteData + i * 0x38;
        u32 id = q[0x1D], first = q[0x1F] & 7, n, j;
        if (!(*(volatile u16 *)q & 1) || (q[0x34] & SP_SECONDARY) || id == DEBUG_SPRITE || id < 0x10)
            continue;
        for (j = 0; j < 15 && SET_IDS[j] != id; j++)
            ;
        if (j < 15)
            continue;
        n = (sa_f_sSpritesGraphicsLength[id - 0x10] + 0x7FF) >> 11;
        for (s = first; s < first + n && s < 8; s++)
            used |= 1u << s;
    }
#endif
    return ~used & 0xFF;
}

/* Lane O, round 6 (m8-soma-souls.md 41.8, agreed with the coordinating session): the Red Minotaur's axe may hold one
 * of these slots while it is out (reds.c struct Mino +0, the slot plus one), so every user that asks here for the
 * highest free slot (the LEVEL UP sign, the element effects, the bonk pieces, the blue companions and Shadow Knight)
 * is given the highest one the axe does not hold. */
#define GS_AXE (*(volatile u8 *)0x03006EC0)
#define K_MINO 0x3C                                 /* reds.c's kind of the axe */
static u32 gs_axe(void)                             /* the axe's slot plus one while an axe of his is out (else cleared) */
{
    u32 k;
    if (!GS_AXE)
        return 0;
    for (k = 0; k < 6; k++)
        if (C.sp[k].on == K_MINO)
            return GS_AXE;
    GS_AXE = 0;
    return 0;
}
/* Round 6's playtest batch (lane E, m8-soma-engine-r6.md 14; the lead, 2026-11-21: "Main Deck banner colors messed up
 * when I killed a zombie with it still on screen", "The Auxillary Power station banner turned a weird color when I did a
 * Hippogryph bonk while it was on screen"). Fusion's location banner (a room's or an area's name) is sprite slot 0 with
 * PSPRITE_AREA_BANNER (mf SpriteUtilInitLocationText); when the room's sprite set has no banner, LocationTextLoadGfx
 * copies its tiles and colours into graphics slot 7 (tiles 0x3C0, OBJ palette row 15, read), which the set leaves free,
 * so the free-slot users (the element hit effects, the LEVEL UP sign, the bonk pieces) wrote over it. s1: a slot plus
 * one. 1 while the banner shows from that slot. */
#define PSPRITE_AREA_BANNER 0x1D
u32 sc_slot_banner(u32 s1)
{
    volatile u8 *q = sa_gSpriteData;                /* (always sprite slot 0) */
#ifdef SOMA_MUT_BANNER_SLOT         /* the soma-fixes-1118 check's breakage: the banner's slot is free, as before */
    return 0;
#endif
    return s1 && (*(volatile u16 *)q & 1) && q[0x1D] == PSPRITE_AREA_BANNER && !(q[0x34] & SP_SECONDARY)
           && q[0x1F] + 1u == s1;
}

static u32 lv_free_slot(void)
{
    u32 s, f = gs_set_free(), axe = gs_axe();
    for (s = 8; s-- > 0;)
        if ((f & (1u << s)) && axe != s + 1 && !sc_slot_banner(s + 1))     /* (round 6's batch: nor the banner's) */
            return s + 1;
    return 0;
}

/* Round 6 (lanes O and O2; m8-soma-souls.md 41.8): the one owner test of Fusion's sprite graphics slots that his
 * pictures borrow. s1: a slot plus one. Returns who holds it now, 0 nobody: 1 the Red Minotaur's axe (reds.c struct
 * Mino +0), 2 a blue companion or Shadow Knight (blues.c struct Cd +0 kind, +2 slot), 3 the LEVEL UP sign (struct Lv
 * +0, +4), 4 the bonk pieces (bonk.c struct Bonk +0, +3), 5 a broken canister (pickups.c struct Cb +0 on, +0xBC its two
 * slots; only in images with SOMA_PICKUPS, the EWRAM otherwise 0), 6 the SA-X's mirror and its monster (lane S's
 * tiles 0x200-0x33C and 0x240-0x3FF, rows 8-12, in the SA-X's room: every slot while lane S's struct Mh +1 is set, or
 * while Fusion's SA-X or its monster is in the room), 7 Fusion's location banner (round 6's batch, sc_slot_banner). The
 * element effects take no slot of their own (they draw in the free slot lv_free_slot gives while no one holds it). */
#define GS_CD_KIND (*(volatile u8 *)0x03006C00)
#define GS_CD_SLOT (*(volatile u8 *)0x03006C02)
#define GS_BK_ON (*(volatile u8 *)0x03006D80)
#define GS_BK_SLOT (*(volatile u8 *)0x03006D83)
#define GS_CB_ON (*(volatile u8 *)0x0201A000)
#define GS_CB_SLOTS (*(volatile u8 *)0x0201A0BC)
#define GS_MH_ON (*(volatile u8 *)0x03006C41)
u32 sc_gfx_slot_held(u32 s1)
{
    u32 i;
    if (!s1 || s1 > 8)
        return 0;
    if (gs_axe() == s1)
        return 1;
    if (GS_CD_KIND && GS_CD_SLOT == s1)
        return 2;
    if (LV.n && LV.slot == s1)
        return 3;
    if (GS_BK_ON && GS_BK_SLOT == s1)
        return 4;
    if (GS_CB_ON && ((GS_CB_SLOTS & 15u) + 1 == s1 || (GS_CB_SLOTS >> 4) + 1 == s1))
        return 5;
    if (GS_MH_ON)
        return 6;
    if (sc_slot_banner(s1))
        return 7;
    for (i = 0; i < 24; i++) {                      /* (PSPRITE_SA_X_BOSS 0xC0, PSPRITE_SA_X_MONSTER 0xC1) */
        volatile u8 *q = sa_gSpriteData + i * 0x38;
        if ((*(volatile u16 *)q & 1) && !(q[0x34] & SP_SECONDARY) && (q[0x1D] == 0xC0 || q[0x1D] == 0xC1))
            return 6;
    }
    return 0;
}

/* The slot the Red Minotaur's axe takes (reds.c, at the throw and at a room change), plus one; 0: none (drawn partly
 * from the red souls' tiles): the second-highest slot the room's set leaves free when it leaves two or more, else the
 * highest, each only while nobody holds it (sc_gfx_slot_held). */
u32 sc_axe_slot(void)
{
    u32 s, f = gs_set_free(), n = 0, pick[2] = {0, 0};
#ifdef REDS_MUT_MINO_NO_SLOT    /* the soma-reds6 check's breakage: never a slot (always drawn partly) */
    return 0;
#endif
    for (s = 8; s-- > 0 && n < 2;)
        if (f & (1u << s))
            pick[n++] = s + 1;
    if (n == 2 && (!sc_gfx_slot_held(pick[1]) || GS_AXE == pick[1]))
        return pick[1];
    if (n && (!sc_gfx_slot_held(pick[0]) || GS_AXE == pick[0]))
        return pick[0];
    return 0;
}

/* Lane B, third playtest batch (m8-soma-bosses.md 13.3): 1 while Fusion's own graphics hold slot s1 - 1 beyond the
 * room's set (the escape's slot 7 while an escape is on, boss.c boss_fusion_slots): a picture that took it before the
 * escape began in the room (a companion, blues.c) chooses again. */
u32 sc_slot_fusion(u32 s1)
{
    extern u32 boss_fusion_slots(void);
    return s1 && s1 <= 8 && (boss_fusion_slots() >> (s1 - 1) & 1);
}

/* m8-soma-mode.md 63: elemfx.c's effects take the same slot (its columns 8-31). */
u32 sc_lv_free_slot(void)
{
    return lv_free_slot();
}

/* Lane O2 (souls.c, Shadow Knight): the same free slot, plus one; 0 none. While the knight is out the element
 * effects stand aside (elemfx.c; round 4's integration, m8-soma-mode.md 65.7). */
u32 sc_free_gfx_slot(void)
{
    return lv_free_slot();
}

/* Round 5 (the lead, 2026-11-19: "Stand aside the level up sign in those rooms"; m8-soma-pickups.md 28): where a
 * standing canister holds the slot the sign would take (the rooms whose set leaves one slot: Main Deck room 35, Sector
 * 3 room 19), the sign has no picture (LV.slot 0, as when no slot is free); its song and the stop are kept
 * (**Reading**). Tested at its start and on every frame it would draw (the canister's slot is chosen on its first
 * drawn frame). Shadow Knight and the element hit graphics keep the slot as built (the lead, "Correct to all"). */
#ifdef SOMA_PICKUPS
static void lv_aside(void)
{
    extern u32 soma_pk_can_slot(void);  /* pickups.c: a standing canister's slot, plus one; 0 none */
    if (LV.slot && soma_pk_can_slot() == LV.slot)
        LV.slot = 0;
}
#endif

/* hero.c, a kill that raised his level (sc_level_up): the sign begins on this frame. */
static void lv_begin(void)
{
#ifndef SOMA_MUT_LV_NONE            /* the soma-levelup check's breakage: no sign, as before */
    extern void soma_snd(u32 ev);
    LV.seed = (u8)(sa_gFrameCounter8Bit * 0x6B + 0x35);
    LV.shown++;
    LV.stops = 0;
    LV.slot = (u8)lv_free_slot();
#ifdef SOMA_PICKUPS
    lv_aside();
#endif
    LV.n = LV_BEGUN;                /* counted to 1 by sc_lv_frame in this frame's drawing */
    soma_snd(11);                   /* sound.c SOMA_SND_LEVELUP: Aria's 0xBC, on the sign's first frame */
#endif
}

/* The sign is over or cut short: the stop it set, if still its own, is lifted. */
static void lv_end(void)
{
    if (LV.n >= LV_STOP && LV.n != LV_BEGUN && sa_gPreventMovementTimer <= LV_LIFE)
        sa_gPreventMovementTimer = 0;
    LV.n = 0;
}

/* soma_gfx.c sa_hero_draw, first thing every frame he is drawn: the sign's clock. Returns 1 while the game stands still
 * for it (his animation is not stepped). */
u32 sc_lv_frame(void)
{
    u32 n = LV.n;
    if (!n)
        return 0;
    if (sa_gSubGameMode1 != 2) {    /* a door or a death on the sign's first frames: no sign */
        lv_end();
        return 0;
    }
    n = n == LV_BEGUN ? 1 : n + 1;
    if (n > LV_LIFE + 1) {
        lv_end();
        return 0;
    }
    LV.n = (u8)n;
#ifndef SOMA_MUT_LV_NOSTOP          /* the soma-levelup check's second breakage: the sign, but nothing stops */
    if (n == LV_STOP)
        sa_gPreventMovementTimer = LV_LIFE;     /* frames 2 .. 60 stand still; cleared on 60 (n 61) */
    if (n == LV_LIFE + 1) {
        if (sa_gPreventMovementTimer <= LV_LIFE)
            sa_gPreventMovementTimer = 0;       /* the world runs again on the next frame, as Aria's */
        LV.n = 0;
    }
    if (n > LV_STOP) {
        LV.stops++;
        return 1;
    }
#else
    if (n == LV_LIFE + 1)
        LV.n = 0;
#endif
    return 0;
}

static void lv_transfer(void);

/* soma_gfx.c sa_hero_draw, on the frames the game stands still for the sign (n 3 to 60, where it is drawn: nothing on
 * an ordinary frame, the lag GOTCHA of r3 2.7): the word and the sparkles, in front of all of his, and their tiles and
 * colours (written here, while the screen draws: the slot is nobody else's and the word first shows on the next frame).
 * bx, by: his body cell's top-left on screen. */
u32 sc_lv_draw(u32 slot, s32 bx, s32 by, u32 prio)
{
    u32 n = LV.n, j;
    u16 *o;
    if (!n || n == LV_BEGUN || !LV.slot)
        return slot;
    if (sc_slot_banner(LV.slot)) {
        LV.slot = 0;                /* round 6's batch: a location banner came into its slot: no picture from here, the
                                     * song and the stop kept (as for a canister, lv_aside) */
        return slot;
    }
#ifdef SOMA_PICKUPS
    lv_aside();
    if (!LV.slot)
        return slot;
#endif
    lv_transfer();
    if (n >= 3 && n <= LV_LIFE && (n <= LV_BLINK || !(n & 1)) && slot + 1 + 4 <= 128) {
        s32 x = bx + 16, y = by + 7;    /* (measured: 16 right of his cell and 7 down, the word centred 32 px over his
                                         * feet) */
        const u16 *m = n <= 16 ? LV_MAT[n - 3] : 0;
        sa_gOamData[(LV_MATRIX * 4 + 0) * 4 + 3] = m ? m[0] : 256;
        sa_gOamData[(LV_MATRIX * 4 + 1) * 4 + 3] = 0;
        sa_gOamData[(LV_MATRIX * 4 + 2) * 4 + 3] = 0;
        sa_gOamData[(LV_MATRIX * 4 + 3) * 4 + 3] = m ? m[1] : 256;
        o = sa_gOamData + 4 * slot;
        o[0] = (u16)((y & 0xFF) | (1u << 8) | (1u << 14));                     /* affine, wide */
        o[1] = (u16)((x & 0x1FF) | (LV_MATRIX << 9) | (2u << 14));             /* 32 x 16 */
        o[2] = (u16)(LV_TILE | (prio << 10) | (LV_ROW << 12));
        slot++;
    }
    for (j = 0; j < LV_SPARKS; j++) {
        u32 c = 2 + 2 * j, k, a;
        s32 vx, vy, ax, ay, x, y;
        if (n < c + 2 || n > c + 22 || slot + 1 + 4 > 128)
            continue;
        k = n - 1 - c;
        if (k > 21)
            k = 21;
        a = (u32)(u8)(LV.seed + j * 0x9D) << 8;         /* Aria: (RandomNumberGenerator() & 0xFF) << 8 */
        vx = lv_sine((s32)a + 0x4000) * 24;
        vy = lv_sine((s32)a) * 24;
        vx = (vx < 0 ? vx + 15 : vx) >> 4;              /* 1.5 px a frame, as Aria rounds it */
        vy = (vy < 0 ? vy + 15 : vy) >> 4;
        ax = -vx;
        ay = -vy;
        ax = (ax < 0 ? ax + 63 : ax) >> 6;              /* a 64th of it less every frame */
        ay = (ay < 0 ? ay + 63 : ay) >> 6;
        x = (S_X << 6) + (s32)k * vx + ax * (s32)(k * (k - 1) / 2);     /* 16.16, the world */
        y = (S_Y << 6) - (6 << 16) + (s32)k * vy + (ay - LV_RISE) * (s32)(k * (k - 1) / 2);
        x = (x >> 16) - (sa_gBg1XPosition >> 2) - 4;
        y = (y >> 16) - (sa_gBg1YPosition >> 2) - 4;
        if (x < -8 || x >= 240 || y < -8 || y >= 160)
            continue;
        o = sa_gOamData + 4 * slot;
        o[0] = (u16)(y & 0xFF);
        o[1] = (u16)(x & 0x1FF);
        o[2] = (u16)(LV_SPARK_TILE | (prio << 10) | (LV_ROW << 12));
        slot++;
    }
    return slot;
}

/* The word's 8 tiles, the sparkle's and the row's colours, every frame the sign is drawn. */
static void lv_transfer(void)
{
    u32 r, w;
    if (!LV.n || !LV.slot)
        return;
    for (r = 0; r < 2; r++)
        for (w = 0; w < 32; w++)
            VRAM_OBJ[(LV_TILE + 32 * r) * 8 + w] = ((const u32 *)(sa_aria_levelup_tile + r * 0x200))[w];
    for (w = 0; w < 8; w++)
        VRAM_OBJ[LV_SPARK_TILE * 8 + w] = ((const u32 *)(sa_aria_flame_tile + 2 * 0x20))[w];   /* cell (5, 3) */
    for (w = 0; w < 16; w++)
        ((volatile u16 *)0x05000200)[16 * LV_ROW + w] = sa_aria_effects_palette[w];
}


/* soma_gfx.c, before his body (Aria draws the ghost and the armour in front of him): bx, by his body's top-left part
 * on screen. */
u32 sc_draw_front(u32 slot, s32 bx, s32 by, u32 left, u32 prio)
{
    /* m8-soma-engine-r3 8: nothing to draw unless a blue soul is on or the ghost is leaving (the armour and the ghost
     * test the same first), without two calls: the frame time the LEVEL UP sign's test in soma_gfx.c takes is given
     * back here (the lag-sensitive swing of r3 2.7) */
    if (G.on != 1 && !PIC.gleave)
        return slot;
    if (souls_hidden())
        return slot;                    /* m8-soma-engine-r3 2: none while a door changes the room */
    slot = armor_draw(slot, bx, by, left, prio);
    return ghost_draw(slot, bx, by, left, prio);
}

/* VBlank (soma_gfx.c sa_hero_transfer): the spear's 8 tiles, while one is out; the Slime's 2. */
/* VBlank: each number's two tiles, its digits' columns 2-6 side by side (5 px a digit, as Aria's entries stand). */
static void nums_transfer(void)
{
    u32 k, row, i, c;
#ifndef SOMA_MUT_NUMBERS
    return;
#endif
    for (k = 0; k < 3; k++) {
        u8 d[3];
        u32 n, px[16];
        if (!NUM.n[k].age)
            continue;
        n = num_digits(NUM.n[k].val, d);
        for (row = 0; row < 8; row++) {
            u32 lo = 0, hi = 0;
            for (c = 0; c < 16; c++)
                px[c] = 0;
            for (i = 0; i < n; i++)
                for (c = 2; c <= 6; c++) {
                    u32 b = sa_aria_digit_tiles[d[i] * 32 + row * 4 + (c >> 1)], v = (c & 1) ? b >> 4 : b & 15;
                    if (v == 0xC)
                        px[5 * i + c - 2] = NUM.cOut;
                    else if (v == 0xF)
                        px[5 * i + c - 2] = NUM.cIn;
                    else if (v)
                        px[5 * i + c - 2] = NUM.cIn;
                }
            for (c = 0; c < 8; c++) {
                lo |= px[c] << (4 * c);
                hi |= px[8 + c] << (4 * c);
            }
            VRAM_OBJ[NUM_TILE[k][0] * 8 + row] = lo;
            VRAM_OBJ[NUM_TILE[k][1] * 8 + row] = hi;
        }
    }
}

static u32 nums_draw(u32 slot, u32 prio)
{
    u32 k, p;
#ifndef SOMA_MUT_NUMBERS
    return slot;
#endif
    for (k = 0; k < 3; k++) {
        volatile struct Num *nn = &NUM.n[k];
        u8 d[3];
        s32 x, y, w;
        if (!nn->age || (nn->age >= NUM_BLINK && !(nn->age & 1)))
            continue;
        w = 5 * (s32)num_digits(nn->val, d) - 1;
        x = nn->x - w / 2 - (sa_gBg1XPosition >> 2);
        y = ((nn->y2 - (nn->age - 1)) >> 1) - (sa_gBg1YPosition >> 2) - 4;
        if (x <= -16 || x >= 240 || y <= -8 || y >= 160)
            continue;
        for (p = 0; p < 2 && slot < 128; p++) {
            u16 *o = sa_gOamData + 4 * slot;
            o[0] = (u16)(y & 0xFF);
            o[1] = (u16)((x + 8 * p) & 0x1FF);
            o[2] = (u16)(NUM_TILE[k][p] | (prio << 10) | (3u << 12));
            slot++;
        }
    }
    return slot;
}

static void transfer_souls(void)
{
    u32 r, w;
    nums_transfer();                /* m8 44 */
    if (*(volatile u8 *)0x03006C03) {   /* Lane O2, round 5 (blues.c struct Cd +3, .shown): a blue soul's companion's
                                         * parts and colours (Shadow Knight's since round 4) */
        extern void cd_transfer(void);
        cd_transfer();
    }
    if (!sc_spear_active())
        return;
    if (ghost_shown())                          /* m8 35: the ghost's 16 tiles, every frame it shows */
        for (r = 0; r < 4; r++)
            for (w = 0; w < 32; w++)
                VRAM_OBJ[(GH_TILE + (r & 2) * 2 + 32 * (r & 1)) * 8 + w]
                    = ((const u32 *)(sa_aria_ghost_tile + r * 0x200))[w];
    if (armor_shown()) {                        /* m8 37: the armour's cell of the frame, in the ghost's tiles */
        const u8 *src = sa_aria_armor_sheet + armor_cell() * 0x80;
        for (r = 0; r < 4; r++)
            for (w = 0; w < 32; w++)
                VRAM_OBJ[(GH_TILE + (r & 2) * 2 + 32 * (r & 1)) * 8 + w] = ((const u32 *)(src + r * 0x200))[w];
    }
    if (PIC.mleaf)
        md_transfer();
    if (clouds_shown()) {                       /* m8 61: Catoblepas's clouds' cells of the frame */
        extern void souls_cato_transfer(void);
        souls_cato_transfer();
    }
    if (G.on && G.blue == SOUL_BUER) {
        /* m8 40: the wheel's cell of the frame (its animation: the sheet's 8 cells, 4 frames each) and the flames' */
        const u8 *cell = sa_aria_buer_sheet + 0x40 * ((FL.age ? FL.age - 1u : 0u) / 4 & 7);
#ifdef SC_MUT_BUER_NO_FLAMES
        cell = sa_aria_buer_tile;
#endif
        for (r = 0; r < 2; r++)
            for (w = 0; w < 16; w++)
                VRAM_OBJ[(BU_TILE + 32 * r) * 8 + w] = ((const u32 *)(cell + r * 0x200))[w];
        for (r = 0; r < 3; r++) {
            static const u16 FL_TILE[3] = { FLM_TILE + 33, FLM_TILE + 32, FLM_TILE };    /* 0xA1, 0xA2, 0xA3 */
            const u8 *src = sa_aria_flame_tile + r * 0x20;
            for (w = 0; w < 8; w++) {           /* VRAM takes no byte writes: a word of four bytes at a time */
                u32 q = 0, i;
                for (i = 0; i < 4; i++) {
                    u32 b = src[4 * w + i];
                    q |= (u32)(FL.map[b & 15] | FL.map[b >> 4] << 4) << (8 * i);
                }
                VRAM_OBJ[FL_TILE[r] * 8 + w] = q;
            }
        }
    }
    if (!red_out())
        return;
    {                                           /* Lane O (souls.c): the other red souls' tiles */
        extern u32 souls_red_transfer(u32 soul, volatile struct Spear *sp0);
        if (souls_red_transfer(C.soul, C.sp))
            return;
    }
    if (C.soul == SOUL_SLIME) {
        /* m8 39: its head's two cells (sheet row 0, columns 0 and 1) and its trail's four (rows 1 and 2) */
        static const u16 SL_CELLS[6][2] = { {0x000, SL_TILE}, {0x020, SL_TILE + 1}, {0x200, SL_TILE + 32},
                                           {0x220, SL_TILE + 33}, {0x400, SLT_TILE}, {0x420, SLT_TILE + 32} };
        for (r = 0; r < 6; r++)
            for (w = 0; w < 8; w++)
                VRAM_OBJ[SL_CELLS[r][1] * 8 + w] = ((const u32 *)(sa_aria_slime_tile + SL_CELLS[r][0]))[w];
        return;
    }
    for (r = 0; r < 2; r++) {
        const u32 *s = (const u32 *)(sa_aria_wskel_sheet + (r + 1) * 0x200 + 12 * 0x20);
        volatile u32 *d = VRAM_OBJ + (SP_TILE + 32 * r) * 8;
        for (w = 0; w < 4 * 8; w++)
            d[w] = s[w];
    }
}

/* floor(256 x sin(2 pi a / 256)) for a = 0..64: the quarter sine in 8.8, mathematics. Aria's own matrix for the spear
 * holds exactly these values for the angles measured (a = -7 .. 21; the check soma-combat compares the matrix of every
 * frame with Aria's). */
static const u16 SIN[65] = {
    0, 6, 12, 18, 25, 31, 37, 43, 49, 56, 62, 68, 74,
    80, 86, 92, 97, 103, 109, 115, 120, 126, 131, 136, 142, 147,
    152, 157, 162, 167, 171, 176, 181, 185, 189, 193, 197, 201, 205,
    209, 212, 216, 219, 222, 225, 228, 231, 234, 236, 238, 241, 243,
    244, 246, 248, 249, 251, 252, 253, 254, 254, 255, 255, 255, 256,
};

/* One OAM entry per spear from `slot` on; returns the next free slot. As Aria draws it: a rotated sprite whose angle
 * starts 7 units (of 1/256 turn) above level and turns one unit a frame, mirrored when thrown to the left (the drawing
 * points right). Aria's entry is the whole 32 x 32 cell; this one is its two middle rows with the double-size flag, so
 * nothing of the turned picture is cut: the same pixels on screen. Matrix 31 - k is used for spear k (the last OAM
 * matrices; Fusion's own rotating sprites would have to reach them: not seen, ASSUMED free). */
static u32 draw_souls(u32 slot, u32 prio)
{
    u32 k, j;
    PIC.mleaf = 0;                      /* m8 36: set again below while a Mandragora shows */
    md_stun_off();                      /* Lane O3: after Fusion's ProjectileUpdate */
    if (souls_hidden())
        return slot;                    /* m8-soma-engine-r3 2: nothing of a soul while a door changes the room */
    slot = nums_draw(slot, prio);   /* m8 44: in front of the souls */
    if (clouds_shown()) {           /* m8 61: Catoblepas's clouds */
        extern u32 souls_cato_draw(u32 slot, u32 prio);
        slot = souls_cato_draw(slot, prio);
    }
    for (k = 0; G.on && G.blue == SOUL_BUER && k < 2 && slot < 128; k++) {  /* m8 24: Buer's wheels */
        s32 x = (G.wx[k] >> 2) - (sa_gBg1XPosition >> 2) - 8, y = (G.wy[k] >> 2) - (sa_gBg1YPosition >> 2) - 8;
        u16 *o;
        if (x <= -16 || x >= 240 || y <= -16 || y >= 160)
            continue;
        o = sa_gOamData + 4 * slot;
        o[0] = (u16)(y & 0xFF);
        o[1] = (u16)((x & 0x1FF) | (1u << 14));
        o[2] = (u16)(BU_TILE | (prio << 10) | (SP_PAL_ROW << 12));
        slot++;
    }
    for (k = 0; G.on && G.blue == SOUL_BUER && k < 4; k++) {    /* m8 40: the flames, behind the wheels */
        static const u8 FL_CELL[6] = { FLM_TILE, FLM_TILE, FLM_TILE, FLM_TILE + 32, FLM_TILE + 32, FLM_TILE + 33 };
        if (FL.f[k].on)
            slot = put(slot, FL.f[k].x - (sa_gBg1XPosition >> 2), FL.f[k].y - FL_RISE[FL.f[k].age]
                       - (sa_gBg1YPosition >> 2), 0, 0, FL_CELL[FL.f[k].age], 0, prio);
    }
    for (k = 0; k < 6 && slot < 128; k++) {
        volatile struct Spear *sp = &C.sp[k];
        s32 x, y, a, s, c, m[4];
        u32 idx = 31 - k;
        u16 *o;
        if (!sp->on)
            continue;                   /* the integration of round 3: an empty slot at once (the frame time above) */
        if (sp->on == MD_ON) {
            if (sp->drawn == 1)
                slot = md_draw(sp, slot, prio);  /* m8 36 */
            continue;
        }
        if (sp->on >= 0x10) {                   /* Lane O (souls.c): the other red souls */
            extern u32 souls_red_draw(u32 k, volatile struct Spear *sp0, u32 slot, u32 prio);
            slot = souls_red_draw(k, C.sp, slot, prio);
            continue;
        }
        if (!sp->on || sp->drawn != 1)
            continue;
        if (sp->on == SL_ON) {
            /* m8 23, 39: as Aria draws it (tools/spikes/soma-mode/slime_frames.py): its head, an 8 x 8 cell 4 px left
             * of and above its place, the sheet's first cell for 10 frames and its second for 10 by turns; and a
             * trail of 8 cells at the head's places of the 8 frames before (the newest two the largest, then
             * smaller by twos); flipped when thrown left. */
            static const u8 DOT[8] = { SL_TILE + 32, SL_TILE + 32, SL_TILE + 33, SL_TILE + 33, SLT_TILE, SLT_TILE,
                                       SLT_TILE + 32, SLT_TILE + 32 };
            s32 cx = ((sp->dx >> 8) >> 2) - (sa_gBg1XPosition >> 2), cy = ((sp->dy >> 8) >> 2) - (sa_gBg1YPosition >> 2);
            s32 tr = trail_of(k);
            u32 age = SL_LIFE - ((u32)sp->vy >> 16), fl = sp->right ? 0 : 1;
            slot = put(slot, cx - 4, cy - 4, 0, 0, SL_TILE + ((age / 10) & 1), fl, prio);
#ifndef SC_MUT_SLIME_NO_TRAIL   /* the soma-pictures check's breakage: no trail (as before m8 39) */
            for (j = 0; tr >= 0 && j < 8; j++)
                slot = put(slot, (s32)TR.x[tr][j] - (sa_gBg1XPosition >> 2) - 4,
                           (s32)TR.y[tr][j] - (sa_gBg1YPosition >> 2) - 4, 0, 0, DOT[j], fl, prio);
#endif
            continue;
        }
        if (sp->on == 2 && sp->age >= 2 && !(sp->age & 1))
            continue;                       /* stopped: it blinks, as in Aria */
        x = ((sp->dx >> 8) >> 2) - (sa_gBg1XPosition >> 2) - 32;
        y = ((sp->dy >> 8) >> 2) - (sa_gBg1YPosition >> 2) - 16;
        if (x <= -64 || x >= 240 || y <= -32 || y >= 160)
            continue;
        a = C.ang[k];
        s = a < 0 ? -(s32)SIN[-a] : (s32)SIN[a];
        c = SIN[64 - (a < 0 ? -a : a)];
        m[0] = sp->right ? c : -c;
#ifdef SC_MUT_SPEAR_BACK        /* the soma-combat check's deliberate breakage: the spear flies butt first */
        m[0] = -m[0];
#endif
        m[1] = s;
        m[2] = sp->right ? -s : s;
        m[3] = c;
        for (j = 0; j < 4; j++)
            sa_gOamData[(idx * 4 + j) * 4 + 3] = (u16)m[j];
        o = sa_gOamData + 4 * slot;
        o[0] = (y & 0xFF) | 0x300 | (1u << 14);                 /* rotated, double size, wide */
        o[1] = (x & 0x1FF) | (idx << 9) | (2u << 14);            /* 32 x 16 */
        o[2] = SP_TILE | (prio << 10) | (SP_PAL_ROW << 12);
        slot++;
    }
    if (*(volatile u8 *)0x03006C00) {   /* Lane O2, round 5 (blues.c struct Cd +0): a blue soul's companion (Shadow
                                         * Knight's since round 4), behind his souls */
        extern u32 cd_draw(u32 slot, u32 prio);
        slot = cd_draw(slot, prio);
    }
    return slot;
}

/* Lane O3 (m8-soma-souls.md 40.4): his souls' pictures, tiles and row 2 are those of the soul that is out, which may
 * not be the one he wears since the Doppelganger changed his set; nothing out, the one he wears (as before). C.soul is
 * the soul out for the call and the one he wears again after it (sc_transfer runs in the V-blank handler: it puts
 * back what it found). */
static u32 soul_in(void)
{
    u32 worn = C.soul, o = OUT_DIFF;
    if (o)
        C.soul = (u8)o;
    return worn;
}

u32 sc_draw(u32 slot, u32 prio)
{
    u32 worn = soul_in();
    slot = draw_souls(slot, prio);
    C.soul = (u8)worn;
    return slot;
}

void sc_transfer(void)
{
    u32 worn = soul_in();
    transfer_souls();
    C.soul = (u8)worn;
}

const u16 *sc_soul_palette(void)
{
    u32 worn = soul_in();
    const u16 *p = soul_palette();
    C.soul = (u8)worn;
    return p;
}
