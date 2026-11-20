/* Lane S, round 5 (docs/design/m12-sax-soma.md): a Soma in the SA-X's place.
 *
 * While Soma is the hero, the SA-X boss's first phase is a Soma (the mirror): his body's frames recoloured, the set he
 * wears when the fight begins (his weapon, his red soul, his figures), moving as he moves (his walk, his jumps and
 * their arcs, the back-dash, his swing and his throw), by an AI of its own (the lead, 2026-11-19: "Move like Soma").
 * Fusion's SA-X sprite still gives the fight its slot, its health and its hitbox, and its defeat path: at 0 health the
 * sprite's pose becomes 0x51 and Fusion's own SaXBoss runs from there on (mf sa_x_boss.c SaXBossKneelingInit, the
 * kneel of 2 + 2 seconds, SaXBossTransformingIntoMonster, the monster spawned in the same slot's place, then the
 * Core-X), with the mirror drawn kneeling until the monster comes.
 *
 * The hook: the primary sprites' AI table word of PSPRITE_SA_X_BOSS (0xC0; vanilla and MARS 0x0879A59C, the word
 * 0x0801B251 on both: patches.json "soma-sax-boss"). Samus as the hero: Fusion's SaXBoss, nothing else. Soma: Fusion's
 * SaXBoss for its set-up and its wait (poses below 0x45: hidden, MARS's go-mode test, the screen shake, the music);
 * from the frame it appears (pose 0x45) the mirror; at 0 health Fusion's again.
 *
 * Nothing of either game is copied: the mirror's numbers are soma.c's (measured in Aria), its pictures and data are
 * Aria's own read from the Aria half (soma_gfx.c's pages and animations, weapons.c's weapon tables), its red soul is
 * lane O's own code run on the mirror's slots (the interface below).
 *
 * Resources (m3-heroes.md 6): IWRAM 0x03006C40-0x03006C4F (struct Mh: the owner byte, on, the slot), EWRAM
 * 0x02019C00-0x02019DFF (struct Mir), OBJ tiles 0x200-0x23F (his body: the SA-X's own frame tiles) and 0x280-0x2FF
 * (the weapon's 16 x 4 sheet), OBJ rows 8 (his body) and 10 (the weapon), OAM matrix 23 (the heavy weapon), patch
 * site 0x0879A59C; only in the SA-X's room while the mirror is drawn.
 *
 * The red-soul interface (agreed with lane O, shared notes lane-S-sax-soma.md): the mirror's red soul is thrown with
 * lane O's entry points (souls.c souls_red_kind, _begin, _step, _draw, _transfer, _palette) on the mirror's own
 * struct Spear slots 4 and 5. Around each call lane O's owner record is set (reds.c reds_owner, m8-soma-souls.md 14.13;
 * switched to at round 5's integration, m12-sax-soma.md 8.1) and soma.c's S_X, S_Y hold the mirror's place; while it
 * is, combat.c sc_red_hits and sc_stone_hits hand the box to the record's hit (own_hit: mirror_red_hits, the box
 * against the hero), missile_box breaks nothing, and reds.c's kinds draw in the mirror's own tiles 0x300-0x31C and
 * 0x320-0x33C, row 11 and OAM matrices 17-22. MH.owner is still 0xA5 around the calls, now a marker for the checks. */

#include "numbers.h"

typedef unsigned char u8;
typedef unsigned short u16;
typedef signed short s16;
typedef signed char s8;
typedef int s32;
typedef unsigned u32;

/* ---- build defines (test images only) ----
 * SOMA_MUT_SAX_OLD          the mirror never comes: Fusion's SA-X as before (the soma-sax checks' first breakage)
 * SOMA_MUT_MIRROR_SWING     the mirror's swing hurts nothing
 * SOMA_MUT_MIRROR_SOUL      the mirror's red soul hurts nothing
 * SOMA_MUT_MIRROR_NO_KNEEL  at 0 health the mirror goes on (the defeat path never begins)
 * SOMA_MUT_MIRROR_FLOAT     the mirror's jump is the SA-X's arc, not Soma's (a gravity of 1/8 px a frame per frame)
 * SOMA_MUT_MIRROR_NO_BLUE   the mirror does not dash with Black Panther
 * SOMA_MUT_MIRROR_NO_DRAW   the mirror is not drawn (no OAM entries of its own)
 * SOMA_MUT_MIRROR_FIGS     its hits are worth Fusion's figure for the SA-X (99), not its own
 * MIRROR_PROF               the frame's scanlines (VCOUNT at the end of the mirror's step and its draw) in struct Mir */

struct Spear {              /* combat.c struct Spear, 0x18 bytes */
    u8 on, right, age, drawn;
    s32 x, y, vy;
    s32 dx, dy;
};

struct Mh {                 /* at 0x03006C40 (IWRAM, lane S; cleared by Fusion's start-up) */
    u8 owner;               /* +0 0xA5 while the mirror's soul slots run lane O's code (a marker since round 5's
                             * integration: lane O's reds_owner carries the owner) */
    u8 on;                  /* +1 0 none; 1 the mirror runs the SA-X sprite; 2 its defeat path (Fusion's kneel) */
    u8 slot;                /* +2 the SA-X sprite's slot */
    u8 soulOut;             /* +3 a soul slot of the mirror's is out */
    u8 pending;             /* +4 the next SpriteUtilTakeDamageFromSprite of this slot is a hit of the mirror's */
    u8 frame;               /* +5 the frame drawn this frame (Aria's frame number) */
    u8 copied;              /* +6 the frame whose tiles are in OBJ 0x200-0x23F, 0xFF none */
    u8 sheet;               /* +7 1 the weapon's sheet is in OBJ 0x280-0x2FF (checked against VRAM each VBlank) */
    u16 fig;                /* +8 the pending hit's figure (Aria's worth) */
    u8 drawn;               /* +A OAM entries of the mirror last frame */
    u8 flash;               /* +B the body's blend toward white, 0..32 (hit flash, the transformation) */
    u8 frozen;              /* +C the frozen tint is on */
    u8 pad[3];
};
#define MH (*(volatile struct Mh *)0x03006C40)
#define OWNER_MIRROR 0xA5

/* Lane O's owner record (reds.c struct RedOwner, m8-soma-souls.md 14.13): the same layout, 0x1C bytes. */
struct RedOwner {
    volatile struct Spear *sp0;                          /* +0 its six slots (struct Mir +0x100) */
    volatile u32 *mask;                                  /* +4 its six hit masks (OWN_MASK) */
    volatile u8 *side;                                   /* +8 16 B a slot of lane O's side state (OWN_SIDE) */
    u32 (*hit)(u32 k, s32 l, s32 r, s32 t, s32 b, u32 worth);   /* +C worth bit 31: Cockatrice's freeze */
    s16 tx, ty;                                          /* +10 the hero's middle, whole px (seekers aim there) */
    u16 tile0;                                           /* +14 reds.c's pictures' first tile */
    u8 mtx0, pal;                                        /* +16 OAM matrices mtx0 .. mtx0 + 5, the OBJ row */
    u8 soul, pad[3];                                     /* +18 the red soul the slots run */
};
extern void reds_owner(const struct RedOwner *o);
#define OWN_SIDE ((volatile u8 *)0x03006C60)    /* lane S's IWRAM: 6 x 16 B (m12-sax-soma.md 8.1) */
#define OWN_MASK ((volatile u32 *)0x03006CC0)   /* lane S's IWRAM: 6 x u32, bit 0 a box of its soul met him */
#define OWN_TILE0 0x300
#define OWN_MTX0 17
#define OWN_ROW 11
#define SO_R4 0x14              /* souls.c: kinds from here on are reds.c's (they draw where the owner says) */

struct Mir {                /* at 0x02019C00 (EWRAM, lane S), 0x200 bytes */
    u32 magic;              /* +00 MIR_MAGIC once set up this fight */
    u8 weapon, red, blue, yellow;   /* +04 the set he wore when the fight began */
    u8 cls, sub, abil, state;       /* +08 the weapon's class and record +0x16; his abilities (soma.c +0x22); AI */
    s32 x, y, vx, vy;       /* +0C +10 +14 +18 1/1024 px (soma.c's units) */
    s16 ay;                 /* +1C Aria's second vertical acceleration (soma.c MV.ay) */
    u8 grounded, right;     /* +1E +1F */
    u8 anim, entry, timer, pad; /* +20 the animation (soma_gfx.c's player) */
    u8 lastAnim, djUsed, aHeld, holdA;  /* +24 ... the jump's A, frames A is held this jump */
    u8 t, n, kind, endAnim; /* +28 the attack clock (1 on the press .. n), its length, kind (1 swing ground, 2 air,
                             * 4 throw), the recovery animation (0xFE none) */
    u8 swAnim, hitHero, wait, react;    /* +2C the attack's animation; the swing met him; frames before the next
                                         * choice; the reaction time drawn for it */
    u8 knock, kk, bdT, dashes;          /* +30 frames of the hit reaction, its kind; back-dash frames left; count */
    s32 bdv;                /* +34 the back-dash's speed */
    u16 atk, def, str, intl;    /* +38 his figures when the fight began (combat.c struct Bal) */
    u16 mp, mpMax;          /* +40 the mirror's MP (his maximum when the fight began; Aria's regeneration) */
    u16 frames;             /* +44 frames run */
    u16 lastHp;             /* +46 the sprite's health last frame (a hit taken) */
    s16 reach, top, bot;    /* +48 the weapon's reach forward and its box's top and bottom over its swing (sub-px,
                             * from his feet), measured from Aria's data at the start */
    u16 rng;                /* +4E */
    /* counters for the checks */
    u16 swings, swingHits, throws, soulHits, jumps, backdashes, hitsTaken, heroDamage;   /* +50 */
    u16 lastFig, lastCost;  /* +60 the last hit's figure and what it cost him (life.c's L.lastCost after) */
    u16 copies, walkFrames; /* +64 */
    s16 boxL, boxR, boxT, boxB; /* +68 the swing's live box this frame (sub-px), 0 none */
    u8 boxOn, kneelSeen, monsterSeen, takeoverPose; /* +70 */
    u16 tookOver, defeatedAt;   /* +74 his frame count (soma.c +0x1C) when the mirror came and when it fell */
    u8 profStep, profDraw, profMaxStep, profMaxDraw;   /* +78 MIRROR_PROF: scanlines */
    u16 doubleJumps, airSwings; /* +7C */
    u8 pal[32];             /* +80 his 16 colours recoloured (row 8) */
    s32 saveX, saveY;       /* +A0 soma.c's S_X, S_Y while the mirror's soul slots run (own_begin) */
    s8 ang[6];              /* +A8 the spear's angle by slot, 1/256 turns (combat.c C.ang) */
    u8 hippoUsed, hippoT;   /* +AE the Hippogryph this flight; its frames left */
    u16 hippos, unders;     /* +B0 Hippogryph rises; frames spent walking out from under a ceiling */
    s16 outX;               /* +B4 where it walks to get out from under a ceiling (sub-px), 0 none */
    u8 refused[4];          /* +B6 throws refused: not his soul now or not built, MP, slots, tried */
    s16 near;               /* +BA the nearest its swing's box comes in front of it (sub-px) */
    u8 skyWait, pad3;       /* +BC frames before open_sky is searched again */
    u8 blueOn, blueDrain;   /* +BE its blue soul is on this frame; frames toward the next MP it costs */
    u16 dashFrames, pad4;   /* +C0 frames of Black Panther's dash */
    struct RedOwner own;    /* +C4 lane O's owner record for the mirror's soul slots (begin fills it) */
    u8 pad2[0x20];          /* +E0 */
    struct Spear sp[6];     /* +100 the mirror's soul slots (only 4 and 5 used) */
};
#define M (*(volatile struct Mir *)0x02019C00)
#define MIR_MAGIC 0x53524D53u   /* "SMRS" */

/* ---- Fusion ---- */
extern volatile u8 sa_gCurrentSprite[];
extern volatile u8 sa_gSpriteData[];
extern volatile u8 sa_gSamusData[];
extern volatile u8 sa_gSaXData[];
extern u16 sa_gOamData[];
extern volatile u16 sa_gBg1XPosition, sa_gBg1YPosition;
extern volatile s16 sa_gSubGameMode1;
extern volatile u8 sa_gBackgroundsData[];
extern void sa_SaXBoss(void);
extern void sa_SpriteUtilTakeDamageFromSprite(u32 kb, u32 slot, u32 mult);
extern u32 sa_ClipdataProcessForSamus(u16 y, u16 x);

#define CS sa_gCurrentSprite
#define CS16(o) (*(volatile u16 *)(sa_gCurrentSprite + (o)))
#define SPR(i) (sa_gSpriteData + (u32)(i) * 0x38)
#define ST_EXISTS 1
#define ST_ONSCREEN 2
#define ST_NOT_DRAWN 4
#define ST_FACING_RIGHT (1 << 9)
#define ST_HIDDEN (1 << 13)
#define ST_IGNORE_PROJ (1 << 15)
#define SP_IMMUNE_PROJ (1 << 6)
#define PSPRITE_SA_X_BOSS 0xC0
#define POSE_APPEAR 0x45        /* SaXBossWaitingToAppear sets 0x45 when it shows itself (mf sa_x_boss.c) */
#define POSE_KNEEL_INIT 0x51
#define POSE_AFTER 0x55
#define SAX_SCREEN (sa_gSaXData[0])      /* gSaXData.screenFlag: 0 not present (SaXUpdateGraphicsAndDraw draws none) */
#define KEY_RIGHT 0x10
#define KEY_LEFT 0x20
#define HERO_X (*(volatile u16 *)(sa_gSamusData + 0x16))
#define HERO_Y (*(volatile u16 *)(sa_gSamusData + 0x18))
#define HERO_DIR (*(volatile u16 *)(sa_gSamusData + 0x12))
#define HERO_INV (sa_gSamusData[5])
#define HERO_POSE (sa_gSamusData[1])
#define HERO_DL (*(volatile s16 *)(sa_gSamusData + 0x24))
#define HERO_DT (*(volatile s16 *)(sa_gSamusData + 0x26))
#define HERO_DR (*(volatile s16 *)(sa_gSamusData + 0x28))
#define HERO_DB (*(volatile s16 *)(sa_gSamusData + 0x2A))
#define SPOSE_DYING 0x3E

/* ---- the Soma unit ---- */
#define SOMA_ON (*(volatile u8 *)0x03006000)
#define S_X (*(volatile s32 *)0x03006004)
#define S_Y (*(volatile s32 *)0x03006008)
#define S_ABIL (*(volatile u8 *)0x03006022)
#define S_FRAMES (*(volatile u16 *)0x0300601C)
#define S_DYING (*(volatile u8 *)0x03006039)
#define W_WEAPON (*(volatile u8 *)0x03006040)
#define RED_SOUL (*(volatile u8 *)0x03006205)       /* combat.c Cmb +5 */
#define BLUE_SOUL (*(volatile u8 *)0x030061C5)      /* combat.c struct Guard +1 */
#define YELLOW_SOUL (*(volatile u8 *)0x03006390)    /* soma.c struct Water +0 */
#define BAL_ATK (*(volatile u16 *)0x030064D4)       /* combat.c struct Bal */
#define BAL_DEF (*(volatile u16 *)0x030064D6)
#define BAL_STR (*(volatile u16 *)0x030064D8)
#define BAL_INT (*(volatile u16 *)0x030064DA)
#define SH_MAXMP (*(volatile u16 *)0x0300612A)
#define L_LASTCOST (*(volatile u16 *)0x03006184)    /* life.c struct Life +4: the last hit's HP cost (read back) */

extern const u8 sa_aria_soma_pages[];
extern const u16 sa_aria_soma_palette[];
extern const u32 sa_aria_anim_list[];
extern const u8 sa_aria_weapons[];
extern const u8 *const sa_aria_weapon_gfx[];
extern const u8 *const sa_aria_weapon_sprites[];
extern const u16 sa_aria_weapon_palettes[];
extern const u16 sa_aria_sine[];
extern const u8 sa_aria_heavy_life[];
extern const u8 sa_aria_swing_tables[];
extern const u16 sa_aria_attack_kinds[];
extern const u8 sa_aria_red_souls[];
extern u32 souls_swing_atk(u32 atk);
extern u32 souls_red_kind(u32 soul);
extern void souls_red_begin(volatile struct Spear *sp, u32 soul, s32 hx, s32 hy);
extern void souls_red_step(u32 k, volatile struct Spear *sp);
extern u32 souls_red_draw(u32 k, volatile struct Spear *sp0, u32 slot, u32 prio);
extern u32 souls_red_transfer(u32 soul, volatile struct Spear *sp0);
extern const u16 *souls_red_palette(u32 soul);
extern u32 sc_spear_active(void);

/* ---- soma.c's numbers (measured in Aria; soma.c) ---- */
#define WALK      (6 << 8)
#define JUMP_VY   (-(0x4F400 >> 6))
#define GRAVITY   (0x3A00 >> 6)
#define GRAVITY_FALL (0x1A00 >> 6)
#define FALL_MAX  (0x60000 >> 6)
#define CUT_VY    (-(0x4000 >> 6))
#define AY_CUT    (-(0x2000 >> 6))
#define AY_GROUND (-(0x1000 >> 6))
#define AY_STEP   (0x400 >> 6)
#define AY_MAX    (0x1000 >> 6)
#define AY_FLOAT  (0x800 >> 6)
#define DJ_VY     (-4224)
#define BD_V      3680
#define BD_DEC    160
#define BD_T      27
#define KNOCK_VX  (0x18000 >> 6)
#define KNOCK_VY  (-(0x20000 >> 6))
#define HALF_W    (6 * 4)
#define HEIGHT    (28 * 4)
#define SOMA_FEET_DROP 15
#define ABIL_DOUBLE 4           /* soma.c S.abil bit 2 */
#define ABIL_HIPPO 0x10         /* soma.c S.abil bit 4 */
/* Its blue soul: Black Panther's dash (combat.c's byte and upkeep, soma.c's speed, measured in Aria there), 4 px a frame
 * in place of the walk's 1.5, Aria's 3 looping, 1 MP every 30 frames. The other blue souls do nothing for the mirror
 * yet (m12-sax-soma.md 9). */
#define BLUE_BLACK_PANTHER 3
#define DASH (16 << 8)
#define PANTHER_DRAIN 30
#define AN_DASH 3
#define HIPPO_VY  (-10240)      /* soma.c: 10 px/f up on the press frame, then ordinary gravity */
#define HIPPO_T   45
#define AN_HIPPO  36

/* The Winged Skeleton's spear, combat.c's own red soul (not in lane O's entry points): flown by combat.c's numbers
 * (measured in Aria, tools/spikes/soma-combat/spear.py), drawn as combat.c draws it. The mirror's slot holds it with
 * on = SP_FLY (flying) or SP_STUCK_ON (stopped in the ground), so that lane O's code never steps it. */
#define SOUL_WINGED_SKELETON 1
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
#define SP_ANGLE0 (-7)
#define SP_HALF_W 14
#define SP_HALF_H 4
#define SP_FLY 0xE1
#define SP_STUCK_ON 0xE2
#define SP_TILE 0x80
#define SP_PAL_ROW 2
extern const u8 sa_aria_wskel_sheet[];

/* Aria's animations (soma_gfx.c's list, measured in Aria) */
enum { AN_STAND = 0, AN_WALK = 1, AN_CROUCH = 2, AN_JUMP_MOVING = 11, AN_RISE = 12, AN_FALL = 13, AN_HURT = 14,
       AN_KNOCK_BACK = 17, AN_KNOCK_LAND = 19, AN_DOUBLE = 20, AN_BACKDASH = 21, AN_THROW = 22, AN_TURN = 24,
       AN_STOP = 25, AN_START = 26, AN_TAKEOFF = 50, AN_CROUCH_DOWN = 9, AN_STAND_UP = 10 };

/* AI states */
enum { MS_GROUND = 0, MS_AIR = 1, MS_ATTACK = 2, MS_BACKDASH = 3, MS_HURT = 4, MS_FROZEN = 5 };

#define VRAM_OBJ ((volatile u32 *)0x06010000)
#define PAL_OBJ ((volatile u16 *)0x05000200)
#define BODY_TILE 0x200         /* the SA-X's own frame tiles: rows 16 and 17 */
#define SHEET_TILE 0x280        /* rows 20-23, columns 0-15: the weapon's 16 x 4 sheet */
#define BODY_ROW 8
#define WEAPON_ROW 10
#define HEAVY_MATRIX 23

static u32 rd16(const u8 *p) { return p[0] | p[1] << 8; }
static const u8 *rdp(const u8 *p) { return (const u8 *)(p[0] | p[1] << 8 | p[2] << 16 | (u32)p[3] << 24); }
static const u8 *rec_of(u32 w) { return sa_aria_weapons + (w < 59 ? w : 0) * 28; }

static u32 rnd(void)
{
    M.rng = (u16)(M.rng * 25173u + 13849u);
    return M.rng >> 8;
}

/* ---- the room ---- */
/* soma.c's own answer (soma_clip_kind: air and solid from Fusion's tables, the rest through Fusion's
 * ClipdataProcessForSamus): the same as his body's tests, at a fraction of the cost. */
extern u32 soma_clip_kind(s32 ysub, s32 xsub);
static u32 solid(s32 ysub, s32 xsub)
{
    s32 h = *(volatile u16 *)(sa_gBackgroundsData + 0x1E);
    if (ysub < 0 || xsub < 0 || (ysub >> 6) >= h)
        return 1;
    return soma_clip_kind(ysub, xsub);
}

/* His box's side at x (sub-pixels) meets a wall between his feet and his head. */
static u32 wall_at(s32 xs, s32 ys)
{
    return solid(ys - 1, xs) || solid(ys - HEIGHT / 2, xs) || solid(ys - HEIGHT + 1, xs);
}

static u32 floor_at(s32 xs, s32 ys)
{
    return solid(ys, xs - HALF_W + 1) || solid(ys, xs + HALF_W - 1);
}

/* ---- the animation (soma_gfx.c's player, for the mirror) ---- */
static const u8 *anim_ptr(u32 n) { return (const u8 *)sa_aria_anim_list[n]; }
static u32 anim_count(u32 n) { const u8 *a = anim_ptr(n); return a[0] | a[1] << 8; }
static u32 anim_len(u32 n)
{
    const u8 *p = anim_ptr(n);
    u32 cnt = p[0] | p[1] << 8, i, s = 0;
    for (i = 0; i < cnt; i++)
        s += p[4 + 4 * i + 1];
    return s > 250 ? 250 : s;
}
static u32 anim_done(void)
{
    if (M.entry < anim_count(M.anim))
        return 0;
    return M.anim == AN_START || M.anim == AN_TAKEOFF || M.pad;
}
static void play(u32 n)
{
    if (M.anim == n)
        return;
    M.anim = (u8)n;
    M.entry = 0;
    M.timer = 0;
    M.pad = 0;
}
static void step_anim(void)
{
    const u8 *p = anim_ptr(M.anim);
    u32 n = p[0] | p[1] << 8, e;
    if (!n)
        return;
    if (M.entry >= n) {
        M.entry = (u8)((M.anim == AN_STAND || M.anim == AN_WALK || M.anim == AN_CROUCH || M.anim == AN_DASH) ? 0 : n);
        M.pad = 1;
    }
    e = M.entry < n ? M.entry : n - 1;
    MH.frame = p[4 + 4 * e];
    if (M.entry < n && ++M.timer >= p[4 + 4 * e + 1]) {
        M.timer = 0;
        M.entry++;
    }
}

/* ---- his weapon (Aria's data, as weapons.c reads it) ---- */
static u32 sw_anim_of(u32 stance)
{
    const u8 *rec = rec_of(M.weapon);
    u32 cls = rec[8], sub = rec[0x16], i = cls * 3 + sub, a;
    static const u8 off[3] = { 0x00, 0x30, 0x18 };
    a = i < 18 ? sa_aria_swing_tables[off[stance] + i] : 0xFF;
    return a == 0xFF ? sa_aria_swing_tables[off[stance] + 1] : a;
}
static u32 sw_end_of(void)
{
    u32 cls = rec_of(M.weapon)[8];
    return sa_aria_swing_tables[0x12 + (cls < 6 ? cls : 0)];
}

/* The weapon's animation's entries: total length, and the entry at row r. */
static const u8 *w_anim(u32 *cnt, u32 *tot)
{
    const u8 *rec = rec_of(M.weapon), *sp = sa_aria_weapon_sprites[rec[0x13]], *an;
    u32 i;
    an = rdp(rdp(sp + 12) + 4 * rec[0x14]);
    *cnt = rd16(an);
    for (i = 0, *tot = 0; i < *cnt; i++)
        *tot += an[4 + 4 * i + 1];
    return an;
}

/* The attack box at row r (frames since the press) for his feet (x, y: sub-pixels), facing left or not: weapons.c
 * sw_box's rule for the mirror's own weapon. Returns 1 with the box in l, r, t, b (sub-pixels). The gun's shot is not
 * built for the mirror (no weapon of the gun class is placed on the station: m8-soma-weapons.md). */
static u32 w_box(u32 r, s32 x, s32 y, u32 left, s32 *bl, s32 *br, s32 *bt, s32 *bb)
{
    const u8 *rec = rec_of(M.weapon), *sp = sa_aria_weapon_sprites[rec[0x13]], *an, *fr, *hb;
    u32 cls = rec[8], cnt, tot, e, acc;
    s32 ex, ey, bx, by, bw, bh, x0;
    an = w_anim(&cnt, &tot);
    if (cls == 4 || cls == 5)
        return 0;
    if (cls == 1) {
        u32 b16 = rec[0x16], t = r + 1, per = b16 == 0 ? 5 : 4;
        s32 off = (s32)(t / per + 1);
        if (t >= sa_aria_heavy_life[b16])
            return 0;
        if (off > 3)
            off = 3;
        ex = x + (left ? -off : off) * 4;
        ey = y - 25 * 4;
    } else {
        if (r + 1 >= tot)
            return 0;
        ex = x;
        ey = y;
    }
    for (e = 0, acc = 0; e < cnt; e++) {
        acc += an[4 + 4 * e + 1];
        if (r < acc)
            break;
    }
    if (e >= cnt)
        e = cnt - 1;
    while (e > 0 && an[4 + 4 * e] == an[4 + 4 * (e - 1)])
        e--;
    if (e == 0)
        return 0;
    fr = rdp(sp + 4) + 16 * an[4 + 4 * e];
    if (!fr[4])
        return 0;
    hb = rdp(fr + 8);
    bx = (s8)hb[0]; by = (s8)hb[1]; bw = hb[2]; bh = hb[3];
    if (bw <= 1 || bh <= 1)
        return 0;
    x0 = left ? -bx - bw + 1 : bx;
    *bl = ex + 4 * x0;
    *br = ex + 4 * (x0 + bw - 1) + 3;
    *bt = ey + 4 * by;
    *bb = ey + 4 * (by + bh - 1) + 3;
    return 1;
}

/* At the fight's start: how far the swing reaches in front of him and how high, over all its rows: the boxes of the
 * animation's frames (w_box's rule, each frame once, the heavy weapon's forward step at its most), not row by row
 * (that took 39 scanlines on the mirror's first frame: tools/spikes/sax-soma/frametime.py). */
static void w_reach(void)
{
    const u8 *rec = rec_of(M.weapon), *sp = sa_aria_weapon_sprites[rec[0x13]], *an, *fr, *hb;
    u32 cls = rec[8], cnt, tot, e;
    s32 best = 0, top = 0, bot = -HEIGHT, near = 0x7FFF, ex = 0, ey = 0;
    an = w_anim(&cnt, &tot);
    if (cls == 1) {
        ex = 3 * 4;
        ey = -25 * 4;
    }
    for (e = 1; e < cnt; e++) {
        s32 bx, by, bw, bh, l, r;
        if (an[4 + 4 * e] == an[4 + 4 * (e - 1)] || cls == 4 || cls == 5)
            continue;
        fr = rdp(sp + 4) + 16 * an[4 + 4 * e];
        if (!fr[4])
            continue;
        hb = rdp(fr + 8);
        bx = (s8)hb[0]; by = (s8)hb[1]; bw = hb[2]; bh = hb[3];
        if (bw <= 1 || bh <= 1)
            continue;
        l = ex + 4 * bx;
        r = ex + 4 * (bx + bw - 1) + 3;
        if (r > best)
            best = r;
        if (l < near)
            near = l;
        if (ey + 4 * by < top)
            top = ey + 4 * by;
        if (ey + 4 * (by + bh - 1) + 3 > bot)
            bot = ey + 4 * (by + bh - 1) + 3;
    }
    M.reach = (s16)(best ? best : 24 * 4);
    M.near = (s16)(near == 0x7FFF ? 0 : near);
    M.top = (s16)top;
    M.bot = (s16)bot;
}

/* ---- the mirror's colours: his 16, recoloured (the lead: "maybe recolored to red or black") ---- */
static void recolour(void)
{
    u32 i;
    volatile u16 *pal = (volatile u16 *)M.pal;
    for (i = 0; i < 16; i++) {
        u32 c = sa_aria_soma_palette[i], r = c & 31, g = (c >> 5) & 31, b = (c >> 10) & 31;
        u32 l = (r * 77 + g * 150 + b * 29) >> 8;           /* luminance, 0..31 */
        u32 nr = l + (l >> 2), ng = l >> 2, nb = (l >> 2) + (l >> 3);
        if (nr > 31)
            nr = 31;
        pal[i] = (u16)(nr | ng << 5 | nb << 10);
    }
    pal[0] = sa_aria_soma_palette[0];
}

static u32 own_hit(u32 k, s32 l, s32 r, s32 t, s32 b, u32 worth);

/* ---- the fight's start: the set he wears ---- */
static void begin(void)
{
    const u8 *rec;
    u32 i;
    volatile u8 *p = (volatile u8 *)&M;
    for (i = 0; i < sizeof(struct Mir); i++)
        p[i] = 0;
    M.weapon = W_WEAPON < 59 ? W_WEAPON : 0;
    M.red = RED_SOUL;
    M.blue = BLUE_SOUL;
    M.yellow = YELLOW_SOUL;
    rec = rec_of(M.weapon);
    M.cls = rec[8];
    M.sub = rec[0x16];
    M.abil = S_ABIL;
    M.atk = (u16)(souls_swing_atk(BAL_ATK) * sa_aria_attack_kinds[3] / 16);
    M.def = BAL_DEF;
    M.str = BAL_STR;
    M.intl = BAL_INT;
    M.mpMax = M.mp = SH_MAXMP ? SH_MAXMP : SOMA_FRESH_MP;
    M.x = (s32)CS16(4) << 8;
    M.y = (s32)CS16(2) << 8;
    M.right = (u8)(HERO_X > CS16(4));
    M.vy = JUMP_VY;                     /* it comes in with his jump, toward him */
    M.vx = M.right ? WALK : -WALK;
    M.ay = 0;
    M.grounded = 0;
    M.aHeld = 1;
    M.holdA = 20;                       /* its entry: his jump with A held 20 frames (the soma-sax check's moves) */
    M.state = MS_AIR;
    M.anim = 0xFF;
    M.rng = (u16)(S_FRAMES * 0x9E37u + 1);
    M.wait = 30;
    M.tookOver = S_FRAMES;
    M.takeoverPose = CS[0x24];
    M.magic = MIR_MAGIC;
    recolour();
    w_reach();
    MH.copied = 0xFF;
    MH.sheet = 0;
    MH.flash = 0;
    MH.soulOut = 0;
    MH.pending = 0;
    {
        for (i = 0; i < 6; i++)
            OWN_MASK[i] = 0;
        for (i = 0; i < 6 * 16; i++)
            OWN_SIDE[i] = 0;
        M.own.sp0 = M.sp;
        M.own.mask = OWN_MASK;
        M.own.side = OWN_SIDE;
        M.own.hit = own_hit;
        M.own.tile0 = OWN_TILE0;
        M.own.mtx0 = OWN_MTX0;
        M.own.pal = OWN_ROW;
        M.own.soul = M.red;
    }
}

/* ---- hits on the hero, through Fusion's own sprite-to-hero path ---- */
static u32 hero_box_meets(s32 l, s32 r, s32 t, s32 b)
{
    s32 hx = HERO_X, hy = HERO_Y;
    if (hx + HERO_DL > r || hx + HERO_DR < l || hy + HERO_DT > b || hy + HERO_DB < t)
        return 0;
    return 1;
}

/* A hit of the mirror's worth fig (Aria's figure for that attack of his) on the hero: as Fusion's sprite contact
 * hurts Samus (mf SpriteUtilSamusAndSpriteCollision, SSC_HURTS_SAMUS): only while he is not invincible, turned to face
 * the hit, through SpriteUtilTakeDamageFromSprite(TRUE, slot, 1). life.c (soma_take_damage) asks mirror_raw for the
 * figure; the SA-X is a boss (boss.c), so it costs him 2 x fig - DEF (Aria's DamagePlayer, the boss scale). */
static u32 hurt_hero(s32 l, s32 r, s32 t, s32 b, u32 fig)
{
    if (HERO_INV || HERO_POSE == SPOSE_DYING || S_DYING || !SOMA_ON)
        return 0;
    if (!hero_box_meets(l, r, t, b))
        return 0;
    HERO_DIR = (u16)(((l + r) / 2 >= (s32)HERO_X) ? KEY_RIGHT : KEY_LEFT);
    MH.pending = 1;
    MH.fig = (u16)(fig ? fig : 1);
    sa_SpriteUtilTakeDamageFromSprite(1, MH.slot, 1);
    MH.pending = 0;
    M.lastFig = (u16)fig;
    M.lastCost = L_LASTCOST;
    M.heroDamage = (u16)(M.heroDamage + L_LASTCOST);
    return 1;
}

/* life.c soma_take_damage: what a hit of sprite slot `slot` is worth. The mirror's swing and soul: their own figure
 * (hurt_hero); its body's touch (Fusion's own contact path): its ATK, as Aria's enemies hurt by their attack. Any other
 * sprite: Fusion's figure as before. */
u32 mirror_raw(u32 slot, u32 raw)
{
    if (MH.on != 1 || slot != MH.slot || M.magic != MIR_MAGIC)
        return raw;
#ifdef SOMA_MUT_MIRROR_FIGS
    return raw;
#endif
    if (MH.pending)
        return MH.fig;
    M.lastFig = M.atk;
    return M.atk;
}

/* Lane O's interface: a red soul's box while MH.owner is the mirror (combat.c sc_red_hits, sc_stone_hits). The soul's
 * figure is Aria's for the mirror's STR and INT (sub_08021530: (STR x m / 10 + INT / 4 + 6m) / 16, m the soul's
 * multiplier, record +0xA). Returns the hits made (1 or 0). */
u32 mirror_red_hits(u32 k, s32 l, s32 r, s32 t, s32 b, u32 freeze)
{
    const u8 *rec = sa_aria_red_souls + (u32)(M.red < 0x38 ? M.red : 0) * 16;
    u32 m = rec[10] | rec[11] << 8, fig;
    (void)k;
    (void)freeze;
#ifdef SOMA_MUT_MIRROR_SOUL
    return 0;
#endif
    fig = ((u32)M.str * m / 10 + (M.intl >> 2) + m * 6) / 16;
    if (hurt_hero(l, r, t, b, fig)) {
        M.soulHits++;
        return 1;
    }
    return 0;
}

/* ---- the soul slots: lane O's code on the mirror's slots ---- */
/* Round 5's integration (m12-sax-soma.md 8.1): lane O's owner record in place of lane S's owner byte. The record's
 * hit: the box against the hero; a hit sets bit 0 of the slot's mask (the arrow, the seekers and the web stop on it). */
static u32 own_hit(u32 k, s32 l, s32 r, s32 t, s32 b, u32 worth)
{
    u32 n = mirror_red_hits(k, l, r, t, b, worth >> 31);
    if (n && k < 6)
        OWN_MASK[k] |= 1;
    return n;
}
static void own_set(void)
{
    M.own.tx = (s16)(HERO_X >> 2);
    M.own.ty = (s16)((HERO_Y + (HERO_DT + HERO_DB) / 2) >> 2);
    reds_owner((const struct RedOwner *)&M.own);
}
static void own_begin(void)
{
    M.saveX = S_X;
    M.saveY = S_Y;
    S_X = M.x;
    S_Y = M.y;
    MH.owner = OWNER_MIRROR;
    own_set();
}
static void own_end(void)
{
    reds_owner(0);
    MH.owner = 0;
    S_X = M.saveX;
    S_Y = M.saveY;
}

/* boss.c boss_any_weapon: every weapon of his hurts the mirror (as Mega-X: a swing counts as the charged beam the SA-X
 * is weak to on MARS, a red soul as a missile). */
u32 mirror_any_weapon(u32 slot)
{
    return MH.on == 1 && slot == MH.slot && M.magic == MIR_MAGIC;
}

u32 mirror_soul_out(void)
{
    return MH.on && MH.soulOut;
}

u32 mirror_red_hits(u32 k, s32 l, s32 r, s32 t, s32 b, u32 freeze);

/* One frame of the mirror's spear in slot k (combat.c sc_souls_step's spear, for the mirror). */
static void spear_step(u32 k, volatile struct Spear *sp)
{
    s32 cx, cy, tip;
    if (sp->on == SP_STUCK_ON) {
        if (++sp->age > SP_STUCK)
            sp->on = 0;
        else if (sp->age < SP_STUCK)
            mirror_red_hits(k, (sp->x >> 8) - SP_HALF_W * 4, (sp->x >> 8) + SP_HALF_W * 4,
                            (sp->y >> 8) - SP_HALF_H * 4, (sp->y >> 8) + SP_HALF_H * 4, 0);
        return;
    }
    if (!sp->drawn) {
        sp->drawn = 1;
        sp->dx = sp->x;
        sp->dy = sp->y;
        M.ang[k] = SP_ANGLE0;
        return;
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
        return;
    }
    mirror_red_hits(k, cx - SP_HALF_W * 4, cx + SP_HALF_W * 4, cy - SP_HALF_H * 4, cy + SP_HALF_H * 4, 0);
    sp->dx = sp->x;
    sp->dy = sp->y;
    if (M.ang[k] < 64)
        M.ang[k]++;
    if (solid(cy + SP_STOP_BELOW * 4, cx) || solid(cy, tip)) {
        sp->on = SP_STUCK_ON;
        sp->age = 0;
    }
}

static void souls_step(void)
{
    u32 k, out = 0;
    if (!MH.soulOut)
        return;
    own_begin();
    for (k = 4; k < 6; k++)
        if (M.sp[k].on) {
            if (M.sp[k].on == SP_FLY || M.sp[k].on == SP_STUCK_ON)
                spear_step(k, &M.sp[k]);
            else
                souls_red_step(k, &M.sp[k]);
            if (M.sp[k].on)
                out = 1;
        }
    own_end();
    MH.soulOut = (u8)out;
}

static void souls_clear(void)
{
    u32 k;
    for (k = 0; k < 6; k++)
        M.sp[k].on = 0;
    MH.soulOut = 0;
}

/* The throw: lane O's soul from the mirror's whole pixel, as combat.c sc_soul_throw throws his. Only a soul of lane
 * O's kinds (souls.c souls_red_kind). Since round 5's integration the owner record gives reds.c's kinds the mirror's
 * own soul, tiles, row and matrices, so they are thrown whatever he wears now; the spear and souls.c's own kinds (the
 * Bat, the bone, the Merman, Cockatrice) still draw in his tiles and row 2, so they are thrown only while he wears
 * the same red soul (m12-sax-soma.md 8.1). */
static u32 throw_soul(void)
{
    const u8 *rec = sa_aria_red_souls + (u32)M.red * 16;
    u32 cost = rd16(rec + 6), most = rec[8], k, out = 0, slot = 6;
    u32 spear = M.red == SOUL_WINGED_SKELETON, kind = M.red && M.red < 0x38 ? souls_red_kind(M.red) : 0;
    M.refused[3]++;
    if (!M.red || M.red >= 0x38 || !(spear || kind) || (kind < SO_R4 && RED_SOUL != M.red)) {
        M.refused[0]++;
        return 0;
    }
    if (most > 2)
        most = 2;
    for (k = 4; k < 6; k++) {
        if (M.sp[k].on)
            out++;
        else if (slot == 6)
            slot = k;
    }
    if (M.mp < cost) {
        M.refused[1]++;
        return 0;
    }
    if (out >= most || slot == 6) {
        M.refused[2]++;
        return 0;
    }
    M.mp = (u16)(M.mp - cost);
    M.sp[slot].right = M.right;
    if (spear) {
        volatile struct Spear *sp = &M.sp[slot];
        sp->x = ((M.x >> 10) << 10) + (M.right ? SP_FRONT : -SP_FRONT);
        sp->y = ((M.y >> 10) << 10) - SP_UP;
        sp->vy = SP_VY0;
        sp->age = 0;
        sp->drawn = 0;
        sp->on = SP_FLY;
    } else {
        OWN_MASK[slot] = 0;                 /* (as sc_soul_throw clears his slot's mask) */
        own_begin();
        souls_red_begin(&M.sp[slot], M.red, (M.x >> 10) << 10, (M.y >> 10) << 10);
        own_end();
    }
    MH.soulOut = 1;
    M.throws++;
    return 1;
}

/* ---- attacks ---- */
static void attack_begin(u32 kind)
{
    M.kind = (u8)kind;
    M.t = 1;
    M.hitHero = 0;
    if (kind == 4) {
        M.swAnim = AN_THROW;
        M.endAnim = 0xFE;
    } else {
        M.swAnim = (u8)sw_anim_of(kind == 2 ? 1 : 0);
        M.endAnim = kind == 2 ? 0xFE : (u8)sw_end_of();
        M.swings++;
        if (kind == 2)
            M.airSwings++;
    }
    M.n = (u8)anim_len(M.swAnim);
    if (M.n < 4)
        M.n = 4;
    M.state = MS_ATTACK;
}

/* One frame of the swing's box: the hero in it is hurt (once a swing). */
static void swing_frame(void)
{
    s32 l, r, t, b;
    M.boxOn = 0;
    if (M.kind == 4 || !M.t || M.t > M.n)
        return;
    if (!w_box((u32)M.t - 1u, M.x >> 8, M.y >> 8, !M.right, &l, &r, &t, &b))
        return;
    M.boxOn = 1;
    M.boxL = (s16)l;
    M.boxR = (s16)r;
    M.boxT = (s16)t;
    M.boxB = (s16)b;
#ifndef SOMA_MUT_MIRROR_SWING
    if (!M.hitHero && hurt_hero(l, r, t, b, M.atk)) {
        M.hitHero = 1;
        M.swingHits++;
    }
#endif
}

/* ---- movement: soma.c's rules ---- */
static void move_x(void)
{
    s32 nx = M.x + M.vx, xs = nx >> 8, ys = M.y >> 8;
    if (M.vx > 0 && wall_at(xs + HALF_W, ys)) {
        nx = ((((xs + HALF_W) >> 6) << 6) - HALF_W - 1) << 8;
        M.vx = 0;
    } else if (M.vx < 0 && wall_at(xs - HALF_W, ys)) {
        nx = (((((xs - HALF_W) >> 6) + 1) << 6) + HALF_W) << 8;
        M.vx = 0;
    }
    M.x = nx;
}

/* Aria's fall (soma.c): gravity 0.2266 px/f^2 under 0.125 px/f, 0.1016 above, the second acceleration from -0.25 on;
 * A let go while rising cuts to -0.25; A held near the top floats. */
static void move_y(void)
{
    s32 v0, ny, ys, xs = M.x >> 8;
    if (!M.grounded) {
        if (M.aHeld) {
            if (M.vy >= -1792 && M.vy <= 128) {
                s32 a = M.ay - AY_FLOAT;
                M.ay = (s16)(a < AY_CUT ? AY_CUT : a);
            }
        } else if (M.vy < CUT_VY) {
            M.vy = CUT_VY;
            M.ay = AY_CUT;
        }
        v0 = M.vy;
#ifdef SOMA_MUT_MIRROR_FLOAT
        M.vy += 128;
#else
        M.vy += v0 < 128 ? GRAVITY : GRAVITY_FALL;
        if (v0 > -256) {
            s32 a = M.ay;
            M.vy += a;
            M.ay = (s16)(a + AY_STEP > AY_MAX ? AY_MAX : a + AY_STEP);
        }
#endif
        if (M.vy > FALL_MAX)
            M.vy = FALL_MAX;
    }
    ny = M.y + M.vy;
    ys = ny >> 8;
    if (M.vy < 0) {
        if (solid(ys - HEIGHT, xs - HALF_W + 1) || solid(ys - HEIGHT, xs + HALF_W - 1)) {
            ys = (((ys - HEIGHT) >> 6) + 1) * 64 + HEIGHT;
            ny = ys << 8;
            M.vy = 0;
        }
        M.grounded = 0;
    } else if (floor_at(xs, ys)) {
        ny = (ys & ~63) << 8;
        if (!M.grounded && M.state == MS_AIR && M.kind != 2)
            play(AN_FALL);
        M.grounded = 1;
        M.vy = 0;
        M.ay = AY_GROUND;
        M.djUsed = 0;
        M.hippoUsed = 0;
        M.hippoT = 0;
    } else {
        M.grounded = 0;
    }
    M.y = ny;
}

static void face_hero(void)
{
    u32 r = (s32)HERO_X > (M.x >> 8);
    if (r != M.right) {
        M.right = (u8)r;
        if (M.grounded && M.state == MS_GROUND)
            play(AN_TURN);
    }
}

static void jump(void)
{
    M.vy = JUMP_VY;
    M.ay = 0;
    M.grounded = 0;
    M.aHeld = 1;
    M.holdA = (u8)(14 + (rnd() & 15));
    M.state = MS_AIR;
    M.jumps++;
    play(M.vx ? AN_JUMP_MOVING : AN_TAKEOFF);
}

/* A ceiling within a jump's height over his head at x (sub-pixels): a jump from here meets it. */
static u32 roof_at(s32 xs, s32 ys)
{
    s32 h;
    for (h = HEIGHT + 4 * 4; h <= HEIGHT + 48 * 4; h += 8 * 4)
        if (solid(ys - h, xs))
            return 1;
    return 0;
}

/* The nearest place, toward the hero first, where nothing is over his head (8 blocks each way at most); 0 none. */
static s32 open_sky(s32 xs, s32 ys, s32 toward)
{
    s32 d, side;
    for (d = 16 * 4; d <= 8 * 64; d += 8 * 4)
        for (side = 0; side < 2; side++) {
            s32 x = xs + ((side == 0) == (toward > 0) ? d : -d);
            if (x < HALF_W || wall_at(x, ys) || !floor_at(x, ys))
                continue;
            if (!roof_at(x, ys))
                return x;
        }
    return 0;
}

/* ---- the AI: what Soma would do, with a reaction time ---- */
static void decide_ground(void)
{
    s32 hx = HERO_X, hy = HERO_Y, mx = M.x >> 8, my = M.y >> 8, dx = hx - mx, adx = dx < 0 ? -dx : dx;
    s32 dy = hy - my;
    u32 inReach = adx <= M.reach - 8 && hy + HERO_DT <= my + M.bot && hy + HERO_DB >= my + M.top;
    face_hero();
    if (M.wait) {
        M.wait--;
        M.vx = 0;
        return;
    }
    if (inReach && adx + HALF_W < M.near) {
        /* nearer than the swing's box comes: a step back first (his back-dash, or a walk away) */
        if (M.abil & 1) {
            M.state = MS_BACKDASH;
            M.bdv = M.right ? -BD_V : BD_V;
            M.bdT = BD_T;
            M.backdashes++;
            play(AN_BACKDASH);
        } else {
            M.vx = dx > 0 ? -WALK : WALK;
        }
        return;
    }
    if (inReach) {
        attack_begin(1);
        M.vx = 0;
        return;
    }
    if (adx < 12 * 4 && (M.abil & 1) && (rnd() & 3) == 0) {
        /* too near: his back-dash (soma.c, Aria's 3.59 px on the press frame, 0.156 less a frame) */
        M.state = MS_BACKDASH;
        M.bdv = M.right ? -BD_V : BD_V;
        M.bdT = BD_T;
        M.backdashes++;
        play(AN_BACKDASH);
        return;
    }
    if (dy < -20 * 4 && adx < 48 * 4) {
        /* he is above: a jump toward him, from a place with nothing over the mirror's head */
        if (M.outX && ((M.outX > mx) ? mx >= M.outX - 8 : mx <= M.outX + 8))
            M.outX = 0;
        if (M.outX || (!M.skyWait && roof_at(mx, my))) {
            if (!M.outX) {
                M.outX = (s16)open_sky(mx, my, dx);
                if (!M.outX)
                    M.skyWait = 32;         /* none near: not searched again for half a second */
            }
            if (M.outX) {
                M.vx = M.outX > mx ? WALK : -WALK;
                M.right = (u8)(M.vx > 0);
                M.unders++;
                if (M.anim != AN_WALK && M.anim != AN_START)
                    play(AN_START);
                else if (M.anim == AN_START && anim_done())
                    play(AN_WALK);
                return;
            }
        } else {
            jump();
            M.vx = dx > 0 ? WALK : -WALK;
            return;
        }
    }
    M.outX = 0;
    if (adx > M.reach - 8 && adx < 150 * 4 && dy > -24 * 4 && dy < 24 * 4 && (rnd() & 7) == 0 && throw_soul()) {
        attack_begin(4);
        M.vx = 0;
        return;
    }
    /* walk toward him (Black Panther's dash when he is far and its MP allows); a wall in the way is jumped */
    M.vx = dx > 0 ? WALK : -WALK;
#ifndef SOMA_MUT_MIRROR_NO_BLUE
    if (M.blue == BLUE_BLACK_PANTHER && adx > 64 * 4 && M.mp) {
#else
    if (0) {
#endif
        M.vx = dx > 0 ? DASH : -DASH;
        M.blueOn = 1;
        M.dashFrames++;
        play(AN_DASH);
        if (wall_at((M.x >> 8) + (dx > 0 ? HALF_W + 4 : -HALF_W - 4), M.y >> 8))
            jump();
        return;
    }
    if (wall_at((M.x >> 8) + (dx > 0 ? HALF_W + 4 : -HALF_W - 4), M.y >> 8)) {
        jump();
        return;
    }
    M.walkFrames++;
    if (M.anim != AN_WALK && M.anim != AN_START && M.anim != AN_TURN)
        play(AN_START);
    else if ((M.anim == AN_START || M.anim == AN_TURN) && anim_done())
        play(AN_WALK);
}

static void decide_air(void)
{
    s32 hx = HERO_X, hy = HERO_Y, mx = M.x >> 8, my = M.y >> 8, dx = hx - mx, adx = dx < 0 ? -dx : dx;
    /* steer toward him, as he steers his jump (with Black Panther's speed while it dashes) */
    if (adx > 8)
        M.vx = dx > 0 ? (M.blueOn && M.blue == BLUE_BLACK_PANTHER ? DASH : WALK)
                      : (M.blueOn && M.blue == BLUE_BLACK_PANTHER ? -DASH : -WALK);
    else
        M.vx = 0;
    if (M.holdA)
        M.holdA--;
    else if (!M.hippoT)
        M.aHeld = 0;
    /* Malphas: the second jump near the top when he is still above */
    if ((M.abil & ABIL_DOUBLE) && !M.djUsed && M.vy >= -512 && hy + HERO_DB < my - 8 * 4) {
        M.vy = DJ_VY;
        M.ay = 0;
        M.djUsed = 1;
        M.aHeld = 1;
        M.holdA = 12;
        M.doubleJumps++;
        play(AN_DOUBLE);
        return;
    }
    /* the Hippogryph (UP+L in the air): a rise of 10 px a frame, once a flight, when he is still well above */
    if ((M.abil & ABIL_HIPPO) && !M.hippoUsed && (M.djUsed || !(M.abil & ABIL_DOUBLE)) && M.vy >= -512
        && hy + HERO_DB < my - 24 * 4) {
        M.vy = HIPPO_VY;
        M.ay = 0;
        M.hippoUsed = 1;
        M.hippoT = HIPPO_T;
        M.aHeld = 1;
        M.holdA = 0;
        M.hippos++;
        play(AN_HIPPO);
        return;
    }
    if (M.hippoT) {
        M.hippoT--;
        play(AN_HIPPO);
        return;
    }
    if (adx <= M.reach - 4 && hy + HERO_DT <= my + M.bot + 16 && hy + HERO_DB >= my + M.top - 16 && !M.wait
        && (rnd() & 3) == 0) {
        face_hero();
        attack_begin(2);
        return;
    }
    if (M.wait)
        M.wait--;
    if (M.djUsed && M.vy < 0)
        play(AN_DOUBLE);
    else if (M.vy >= 256 || (M.vy >= 0 && M.anim != AN_TAKEOFF && M.anim != AN_JUMP_MOVING && M.anim != AN_DOUBLE))
        play(AN_RISE);
    else if (M.anim != AN_TAKEOFF && M.anim != AN_JUMP_MOVING && M.anim != AN_DOUBLE)
        play(AN_TAKEOFF);
}

static void hit_taken(void)
{
    /* Fusion's ProjecileDealDamage set the stun timer 17 on a hit of more than 3: his own hit reaction, Aria's (soma.c
     * soma_set_pose): a flinch on the ground (27 frames, the walk running out), the knockback in the air */
    M.hitsTaken++;
    M.kind = 0;
    M.t = 0;
    M.boxOn = 0;
    if (M.grounded) {
        M.knock = SOMA_FLINCH_FRAMES;
        M.kk = 0;
        play(AN_HURT);
    } else {
        M.knock = 0xFF;
        M.kk = 2;
        M.vx = (s32)HERO_X > (M.x >> 8) ? -KNOCK_VX : KNOCK_VX;
        M.vy = KNOCK_VY;
        M.ay = AY_GROUND;
        M.aHeld = 0;
        play(AN_KNOCK_BACK);
    }
    M.state = MS_HURT;
    MH.flash = 20;
}

static void ai_frame(void)
{
    u32 isft = CS[0x2C] & 0x7F, hp = CS16(0x14);
    M.frames++;
    if (M.skyWait)
        M.skyWait--;
    if ((M.frames & 63) == 0 && M.mp < M.mpMax)
        M.mp++;                         /* Aria's MP: 1 every 64 frames (combat.c sc_mp_regen) */
    if (MH.flash)
        MH.flash--;
    /* frozen (his Ice Missile souls, Fusion's freeze): as the SA-X thaws (mf SaXUpdateFreezeTimer: 3 a frame) */
    if (CS[0x32]) {
        CS[0x32] = (u8)(CS[0x32] > 3 ? CS[0x32] - 3 : 0);
        MH.frozen = 1;
        M.lastHp = (u16)hp;
        return;
    }
    MH.frozen = 0;
    if (M.blueOn) {                     /* its blue soul's upkeep (combat.c's rates) */
        if (++M.blueDrain >= PANTHER_DRAIN) {
            M.blueDrain = 0;
            if (M.mp)
                M.mp--;
        }
        if (M.blue != BLUE_BLACK_PANTHER || M.grounded)
            M.blueOn = 0;               /* (the dash's speed is kept through a jump begun in it, as his) */
    }
    if (hp < M.lastHp && isft >= 15 && M.state != MS_HURT)
        hit_taken();
    M.lastHp = (u16)hp;

    switch (M.state) {
    case MS_HURT:
        if (M.kk == 0) {
            M.vx = M.vx > 512 ? M.vx - 512 : M.vx < -512 ? M.vx + 512 : 0;
            if (!--M.knock) {
                M.state = MS_GROUND;
                M.wait = (u8)(6 + (rnd() & 15));
            }
        } else if (M.knock == 0xFF) {
            M.vx = M.vx > 8 ? M.vx - 8 : M.vx < -8 ? M.vx + 8 : 0;
            if (M.grounded) {
                M.knock = 28;
                play(AN_KNOCK_LAND);
            }
        } else {
            M.vx = M.vx > 192 ? M.vx - 192 : M.vx < -192 ? M.vx + 192 : 0;
            if (!--M.knock) {
                M.state = MS_GROUND;
                M.wait = (u8)(4 + (rnd() & 7));
                play(AN_STAND_UP);
            }
        }
        break;
    case MS_BACKDASH:
        M.vx = M.bdv;
        M.bdv = M.bdv > BD_DEC ? M.bdv - BD_DEC : M.bdv < -BD_DEC ? M.bdv + BD_DEC : 0;
        if (!--M.bdT) {
            M.state = MS_GROUND;
            M.vx = 0;
            M.wait = (u8)(rnd() & 15);
        }
        break;
    case MS_ATTACK:
        if (M.kind != 2 || M.grounded)
            M.vx = M.vx > 256 ? M.vx - 256 : M.vx < -256 ? M.vx + 256 : 0;
        if (M.kind == 2 && M.grounded) {
            M.t = (u8)(M.n + 1);        /* an air swing that lands is over (the sword's rule; combat.c sc_landed) */
        }
        if (M.t <= M.n)
            play(M.swAnim);
        else if (M.endAnim != 0xFE)
            play(M.endAnim);
        swing_frame();
        if (++M.t > M.n + 1) {
            M.t = 0;
            M.kind = 0;
            M.boxOn = 0;
            M.state = M.grounded ? MS_GROUND : MS_AIR;
            M.react = (u8)(14 + (rnd() & 31));
            M.wait = M.react;
        }
        break;
    case MS_AIR:
        decide_air();
        break;
    default:
        if (!M.grounded) {
            M.state = MS_AIR;
            M.aHeld = 0;
            break;
        }
        if (M.anim == AN_FALL && !anim_done() && M.wait) {
            M.wait--;
            M.vx = 0;
            break;
        }
        decide_ground();
        if (M.state == MS_GROUND && !M.vx) {
            /* standing: a one-shot (the turn, the landing, standing up, a swing's recovery, the walk's stop) plays out,
             * then the stand, as soma_gfx.c chooses for him */
            u32 a = M.anim, busy = a != AN_STAND && a != AN_WALK && a != AN_START && !anim_done();
            if (a == AN_WALK || a == AN_START)
                play(AN_STOP);
            else if (!busy)
                play(AN_STAND);
        }
        break;
    }
    if (M.state == MS_ATTACK && M.kind == 2) {
        /* an air swing steers as his does */
        s32 dx = (s32)HERO_X - (M.x >> 8);
        M.vx = dx > 8 ? WALK : dx < -8 ? -WALK : 0;
        if (M.holdA)
            M.holdA--;
        else
            M.aHeld = 0;
    }
    move_x();
    move_y();
    if (M.state == MS_AIR && M.grounded) {
        M.state = MS_GROUND;
        if (!M.wait)
            M.wait = (u8)(rnd() & 7);
    }
    souls_step();
}

/* ---- the hook ---- */
void soma_sax_boss(void)
{
    u32 pose;
#ifdef MIRROR_PROF
    u32 v0 = *(volatile u16 *)0x04000006;
#endif
#ifdef SOMA_MUT_SAX_OLD
    sa_SaXBoss();
    return;
#endif
    pose = CS[0x24];
    if (!SOMA_ON) {
        if (MH.on == 1) {
            /* the hero changed to Samus mid-fight: the SA-X's own AI takes the sprite back from a fall */
            CS[0x24] = 0x43;
            MH.on = 0;
            souls_clear();
        }
        sa_SaXBoss();
        return;
    }
    if (MH.on != 1 || M.magic != MIR_MAGIC || MH.slot != CS[0x23]) {
        if (pose < POSE_APPEAR || pose >= POSE_KNEEL_INIT) {
            if (pose < POSE_APPEAR)
                MH.on = 0;
            sa_SaXBoss();
            if (pose >= POSE_KNEEL_INIT && MH.on == 2)
                SAX_SCREEN = 0;         /* the SA-X's own kneeling picture is not drawn: the mirror kneels */
            if (CS[0x24] >= POSE_AFTER || !(CS16(0) & ST_EXISTS))
                MH.on = 0;
            return;
        }
        MH.slot = CS[0x23];
        begin();
        MH.on = 1;
    }
    /* the mirror's frame */
    CS16(0) = (u16)((CS16(0) & ~(ST_HIDDEN | ST_IGNORE_PROJ)) | ST_NOT_DRAWN);
    CS[0x34] &= (u8)~SP_IMMUNE_PROJ;
#ifndef SOMA_MUT_MIRROR_NO_KNEEL
    if (CS16(0x14) == 0) {
        /* defeated: Fusion's own path from here (mf SaxBossFallingFromKnockback: health 0 on the ground, pose 0x51) */
        MH.on = 2;
        M.defeatedAt = S_FRAMES;
        M.kneelSeen = 1;
        M.kind = 0;
        M.t = 0;
        M.boxOn = 0;
        souls_clear();
        if (!M.grounded) {
            /* (it kneels where it lands: Fusion's kneel keeps the sprite's place) */
            s32 xs = M.x >> 8, ys = M.y >> 8;
            while (ys < 0x7FFF && !floor_at(xs, ys))
                ys++;
            M.y = (ys & ~63) << 8;
            M.grounded = 1;
        }
        CS16(2) = (u16)(M.y >> 8);
        CS16(4) = (u16)(M.x >> 8);
        CS[0x24] = POSE_KNEEL_INIT;
        play(AN_CROUCH_DOWN);
        sa_SaXBoss();
        SAX_SCREEN = 0;
        return;
    }
#endif
    ai_frame();
    CS16(2) = (u16)(M.y >> 8);
    CS16(4) = (u16)(M.x >> 8);
    if (M.right)
        CS16(0) |= ST_FACING_RIGHT;
    else
        CS16(0) &= ~ST_FACING_RIGHT;
    SAX_SCREEN = 0;                     /* gSaXData: nothing of the SA-X's own drawing */
#ifdef MIRROR_PROF
    {
        u32 n = (*(volatile u16 *)0x04000006 + 228 - v0) % 228;
        M.profStep = (u8)n;
        if (n > M.profMaxStep)
            M.profMaxStep = (u8)n;
    }
#endif
}

/* ---- the drawing (soma_gfx.c sa_hero_draw, after his own) ---- */
static u32 put(u32 slot, s32 x, s32 y, u32 shape, u32 size, u32 tile, u32 hf, u32 vf, u32 prio, u32 row)
{
    u16 *o;
    if (slot >= 128 || x <= -64 || x >= 240 || y <= -64 || y >= 160)
        return slot;
    o = sa_gOamData + 4 * slot;
    o[0] = (u16)((y & 0xFF) | (shape << 14));
    o[1] = (u16)((x & 0x1FF) | (hf << 12) | (vf << 13) | (size << 14));
    o[2] = (u16)(tile | (prio << 10) | (row << 12));
    return slot + 1;
}

static u32 shape_size(u32 w8, u32 h8, u32 *shape)
{
    if (w8 == h8) {
        *shape = 0;
        return w8 >= 8 ? 3 : w8 >= 4 ? 2 : w8 >= 2 ? 1 : 0;
    }
    if (w8 > h8) {
        *shape = 1;
        return w8 == 2 ? 0 : (w8 == 4 && h8 == 1) ? 1 : (w8 == 4) ? 2 : 3;
    }
    *shape = 2;
    return h8 == 2 ? 0 : (h8 == 4 && w8 == 1) ? 1 : (h8 == 4) ? 2 : 3;
}

static s32 sine16(s32 a)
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
static s32 q8(s32 v) { return v >= 0 ? v >> 8 : -((-v) >> 8); }
static s32 trunc16(s32 v) { return v >= 0 ? v >> 16 : -((-v) >> 16); }

/* The weapon as Aria draws it, from its sheet in OBJ 0x280 on (weapons.c sw_draw's rule, Aria's own entries: each part
 * one OAM entry from the sheet's tiles; the heavy weapon's 32 x 32 parts turned by an OAM matrix, double size). */
static u32 draw_weapon(u32 slot, s32 bx, s32 by, u32 left, u32 prio)
{
    const u8 *rec = rec_of(M.weapon), *sp = sa_aria_weapon_sprites[rec[0x13]], *an, *fr, *parts;
    u32 cnt, tot, r, f, i, acc, np, cls = rec[8];
    if (M.kind == 4 || !M.t || M.t > M.n || cls == 5 || !MH.sheet)
        return slot;
    r = M.t - 1u;
    an = w_anim(&cnt, &tot);
    f = an[4 + 4 * (cnt - 1)];
    for (i = 0, acc = 0; i < cnt; i++) {
        acc += an[4 + 4 * i + 1];
        if (r < acc) {
            f = an[4 + 4 * i];
            break;
        }
    }
    fr = rdp(sp + 4) + 16 * f;
    np = fr[5];
    parts = rdp(fr + 12);
    if (cls != 1) {
        s32 ey = by + 47, ex = bx + 32;
        if (r + 1 >= tot)
            return slot;
        for (i = 0; i < np && slot < 128; i++) {
            const u8 *p = parts + 12 * i;
            s32 px = (s8)p[0], py = (s8)p[1];
            u32 tx = p[4] >> 3, ty = p[5] >> 3, w8 = p[6] >> 3, h8 = p[7] >> 3, fl = p[10], shape, size;
            u32 hf = (left ? 1u : 0u) ^ ((fl >> 1) & 1), vf = fl & 1;
            s32 x = left ? -px - (s32)(w8 * 8) : px;
            if (!w8 || !h8 || tx + w8 > 16 || ty + h8 > 4)
                continue;
            size = shape_size(w8, h8, &shape);
            slot = put(slot, ex + x, ey + py, shape, size, SHEET_TILE + ty * 32 + tx, hf, vf, prio, WEAPON_ROW);
        }
        return slot;
    } else {
        u32 b16 = rec[0x16], t = r + 1, last = b16 == 0 ? 16 : 12, per = b16 == 0 ? 5 : 4;
        s32 step = b16 == 0 ? 0x980 : 0xCC0, ang, off, sn, cs, m0, m1, m2, m3, ex, ey, pa, pb, pc, pd;
        if (t >= sa_aria_heavy_life[b16])
            return slot;
        ang = -0x3000 + (s32)(t < last - 1 ? t : last - 1) * step;
        off = (s32)(t / per + 1);
        if (off > 3)
            off = 3;
        if (left) {
            ang = -ang;
            off = -off;
        }
        sn = sine16(ang);
        cs = sine16(ang + 0x4000);
        pa = q8(cs);
        pb = q8(sn);
        pc = q8(-sn);
        pd = q8(cs);
        if (left) {
            pa = -pa;
            pb = -pb;
        }
        m0 = cs >> 8;
        m1 = (-sn) >> 8;
        m2 = sn >> 8;
        m3 = cs >> 8;
        sa_gOamData[(HEAVY_MATRIX * 4 + 0) * 4 + 3] = (u16)pa;
        sa_gOamData[(HEAVY_MATRIX * 4 + 1) * 4 + 3] = (u16)pb;
        sa_gOamData[(HEAVY_MATRIX * 4 + 2) * 4 + 3] = (u16)pc;
        sa_gOamData[(HEAVY_MATRIX * 4 + 3) * 4 + 3] = (u16)pd;
        ex = (bx + 32 + off) << 16;
        ey = (by + 47 - 25) << 16;
        for (i = 0; i < np && i < 2 && slot < 128; i++) {
            const u8 *p = parts + 12 * i;
            s32 px = (s8)p[0], py = (s8)p[1], w = p[6], h = p[7], vx, vy, X, Y;
            s32 x = left ? -px - w : px;
            u16 *o;
            if (w != 32 || h != 32 || (p[4] >> 3) + 4 > 16 || (p[5] >> 3) + 4 > 4)
                continue;
            vx = (x << 16) + (w << 15);
            vy = (py << 16) + (h << 15);
            X = trunc16(m0 * (vx >> 8) + m1 * (vy >> 8) - (w << 15) + ex) - 16;
            Y = trunc16(m2 * (vx >> 8) + m3 * (vy >> 8) - (h << 15) + ey) - 16;
            if (X <= -64 || X >= 240 || Y <= -64 || Y >= 160)
                continue;
            o = sa_gOamData + 4 * slot;
            o[0] = (u16)((Y & 0xFF) | 0x300);                          /* affine, double size, square */
            o[1] = (u16)((X & 0x1FF) | (HEAVY_MATRIX << 9) | (2u << 14)); /* 32 x 32 */
            o[2] = (u16)((SHEET_TILE + (p[5] >> 3) * 32 + (p[4] >> 3)) | (prio << 10) | (WEAPON_ROW << 12));
            slot++;
        }
        return slot;
    }
}

/* combat.c's spear drawing (the quarter sine in 8.8 of combat.c's SIN table, computed: floor(256 sin)), matrix 31 - k */
static s32 sin256(s32 a)
{
    s32 v = sine16(a * 256) >> 8;     /* 1/256 turns to Aria's 0x10000 a turn; 16.16 to 8.8 */
    return v;
}
static u32 spear_draw(u32 k, volatile struct Spear *sp, u32 slot, u32 prio)
{
    s32 x, y, a = M.ang[k], sn, cs;
    u32 idx = 31 - k, j;
    s32 m[4];
    u16 *o;
    if (!sp->drawn || slot >= 128)
        return slot;
    if (sp->on == SP_STUCK_ON && sp->age >= 2 && !(sp->age & 1))
        return slot;
    x = ((sp->dx >> 8) >> 2) - (sa_gBg1XPosition >> 2) - 32;
    y = ((sp->dy >> 8) >> 2) - (sa_gBg1YPosition >> 2) - 16;
    if (x <= -64 || x >= 240 || y <= -32 || y >= 160)
        return slot;
    sn = sin256(a);
    cs = sin256(64 - (a < 0 ? -a : a));
    m[0] = sp->right ? cs : -cs;
    m[1] = sn;
    m[2] = sp->right ? -sn : sn;
    m[3] = cs;
    for (j = 0; j < 4; j++)
        sa_gOamData[(idx * 4 + j) * 4 + 3] = (u16)m[j];
    o = sa_gOamData + 4 * slot;
    o[0] = (u16)((y & 0xFF) | 0x300 | (1u << 14));
    o[1] = (u16)((x & 0x1FF) | (idx << 9) | (2u << 14));
    o[2] = (u16)(SP_TILE | (prio << 10) | (SP_PAL_ROW << 12));
    return slot + 1;
}

u32 mirror_draw(u32 slot, u32 prio)
{
    volatile u8 *s;
    s32 x, y, k;
    u32 left, kneel, first = slot;
#ifdef MIRROR_PROF
    u32 v0 = *(volatile u16 *)0x04000006;
#endif
    if (!MH.on || M.magic != MIR_MAGIC)
        return slot;
#ifdef SOMA_MUT_MIRROR_NO_DRAW
    return slot;
#endif
    s = SPR(MH.slot);
    if (!(*(volatile u16 *)s & ST_EXISTS) || s[0x1D] != PSPRITE_SA_X_BOSS) {
        MH.on = 0;
        return slot;
    }
    kneel = MH.on == 2;
    if (kneel) {
        u32 pose = s[0x24];
        if (pose >= POSE_AFTER)
            return slot;
        if (M.anim != AN_CROUCH_DOWN && M.anim != AN_CROUCH)
            play(AN_CROUCH_DOWN);
        else if (M.anim == AN_CROUCH_DOWN && anim_done())
            play(AN_CROUCH);
        /* the transformation (Fusion's SA-X: its picture flashes before the monster comes, mf SaXUpdateGraphicsAndDraw
         * frames 24-33): the mirror's colours flash every 4 frames from the kneel's second half */
        if (pose >= 0x53 || (pose == 0x52 && s[0x2E] == 0))
            MH.flash = (u8)(((M.frames++ >> 2) & 1) ? 26 : 0);
        M.x = (s32)*(volatile u16 *)(s + 4) << 8;
        M.y = (s32)*(volatile u16 *)(s + 2) << 8;
    }
    if (sa_gSubGameMode1 == 2)
        step_anim();
    left = !M.right;
    x = (M.x >> 10) - (sa_gBg1XPosition >> 2) - 32;
    y = (M.y >> 10) - (sa_gBg1YPosition >> 2) + 2 - 64 + SOMA_FEET_DROP;
    if (!kneel)
        slot = draw_weapon(slot, x, y, left, prio);
    for (k = 0; k < 4 && slot + 2 <= 128; k++) {
        u32 ta = BODY_TILE + 8 * (u32)k;
        slot = put(slot, x + (left ? 32 : 0), y + 16 * k, 1, 2, ta, left, 0, prio, BODY_ROW);
        slot = put(slot, x + (left ? 0 : 32), y + 16 * k, 1, 2, ta + 4, left, 0, prio, BODY_ROW);
    }
    if (MH.soulOut && !kneel) {
        u32 kk;
        own_begin();
        for (kk = 4; kk < 6; kk++) {
            volatile struct Spear *sp = &M.sp[kk];
            if (!sp->on)
                continue;
            if (sp->on == SP_FLY || sp->on == SP_STUCK_ON)
                slot = spear_draw(kk, sp, slot, prio);
            else
                slot = souls_red_draw(kk, M.sp, slot, prio);
        }
        own_end();
    }
    MH.drawn = (u8)(slot - first);
#ifdef MIRROR_PROF
    {
        u32 n = (*(volatile u16 *)0x04000006 + 228 - v0) % 228;
        M.profDraw = (u8)n;
        if (n > M.profMaxDraw)
            M.profMaxDraw = (u8)n;
    }
#endif
    return slot;
}

/* ---- VBlank (soma_gfx.c sa_hero_transfer): the tiles and colours ---- */
static const u32 *frame_src(u32 n)
{
    return (const u32 *)(sa_aria_soma_pages + (n >> 2) * 0x2004 + 4 + (n & 1) * 0x100 + ((n >> 1) & 1) * 0x1000);
}

static u16 blend(u16 c, u16 to, u32 k)
{
    u32 out = 0, sh;
    for (sh = 0; sh < 15; sh += 5) {
        s32 a = (c >> sh) & 31, b = (to >> sh) & 31;
        out |= (u32)(a + (((b - a) * (s32)k) >> 5)) << sh;
    }
    return (u16)out;
}

void mirror_transfer(void)
{
    u32 n, r, i, ok;
    const u32 *src;
    volatile u16 *pal = (volatile u16 *)M.pal;
    if (!MH.on || M.magic != MIR_MAGIC)
        return;
    n = MH.frame;
    src = frame_src(n);
    /* his frame: row r (8 px) of the 64 x 64 picture to tile row 16 + (r & 1), columns 8 (r >> 1) .. + 7; copied when
     * the frame changes or the tiles were overwritten (the first word of each row compared, as soma_gfx.c does) */
    ok = MH.copied == n;
    for (r = 0; ok && r < 8; r++)
        ok = VRAM_OBJ[(BODY_TILE + 32 * (r & 1) + 8 * (r >> 1)) * 8] == src[r * (0x200 / 4)];
    if (!ok) {
        for (r = 0; r < 8; r++) {
            *(volatile u32 *)0x040000D4 = (u32)(src + r * (0x200 / 4));
            *(volatile u32 *)0x040000D8 = (u32)(VRAM_OBJ + (BODY_TILE + 32 * (r & 1) + 8 * (r >> 1)) * 8);
            *(volatile u32 *)0x040000DC = 0x84000000u | (0x100 / 4);
        }
        MH.copied = (u8)n;
        M.copies++;
    }
    /* the weapon's sheet, once (and again if a room's load overwrote it) */
    if (MH.on == 1) {
        const u8 *rec = rec_of(M.weapon);
        const u32 *sheet = (const u32 *)(sa_aria_weapon_gfx[rec[0x12]] + 4);
        if (!MH.sheet || VRAM_OBJ[SHEET_TILE * 8] != sheet[0] || VRAM_OBJ[(SHEET_TILE + 96) * 8 + 8] != sheet[0x600 / 4 + 8]) {
            for (r = 0; r < 4; r++) {
                *(volatile u32 *)0x040000D4 = (u32)(sheet + r * (0x200 / 4));
                *(volatile u32 *)0x040000D8 = (u32)(VRAM_OBJ + (SHEET_TILE + 32 * r) * 8);
                *(volatile u32 *)0x040000DC = 0x84000000u | (0x200 / 4);
            }
            MH.sheet = 1;
        }
        for (i = 0; i < 16; i++)
            PAL_OBJ[WEAPON_ROW * 16 + i] = sa_aria_weapon_palettes[rec[0x15] * 16 + i];
    }
    for (i = 0; i < 16; i++) {
        u16 c = pal[i];
        if (i && MH.frozen)
            c = blend(c, 0x7F94, 18);
        else if (i && MH.flash)
            c = blend(c, 0x7FFF, MH.flash > 20 ? 20 : MH.flash);
        PAL_OBJ[BODY_ROW * 16 + i] = c;
    }
    if (MH.soulOut && MH.on == 1 && M.red && M.red < 0x38 && souls_red_kind(M.red) >= SO_R4) {
        /* reds.c's kinds: their tiles at OWN_TILE0 and their colours in row 11, through the owner record */
        const u16 *p = souls_red_palette(M.red);
        own_set();
        souls_red_transfer(M.red, M.sp);
        reds_owner(0);
        if (p)
            for (i = 0; i < 16; i++)
                PAL_OBJ[OWN_ROW * 16 + i] = p[i];
    } else if (MH.soulOut && MH.on == 1 && !sc_spear_active()) {
        if (M.red == SOUL_WINGED_SKELETON) {
            for (r = 0; r < 2; r++)
                for (i = 0; i < 4 * 8; i++)
                    VRAM_OBJ[(SP_TILE + 32 * r) * 8 + i] =
                        ((const u32 *)(sa_aria_wskel_sheet + (r + 1) * 0x200 + 12 * 0x20))[i];
        } else {
            souls_red_transfer(M.red, M.sp);
        }
    }
}
