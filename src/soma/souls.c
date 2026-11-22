/* Lane O (docs/design/m8-soma-souls.md): the souls nothing else on the station builds, kind by kind.
 *
 * Kind 1, built first (m8-soma-souls.md 4): the yellow souls that raise a stat. Aria keeps them in its yellow soul
 * table (vanilla 0x080E1B08, 12 bytes a soul, indexed by the equipped byte: soul n is n + 1, 0 none; cvaos
 * sub_08031FC4): +0 the routine of the soul's entity, +6 u16 the stat (0 STR, 1 CON, 2 INT, 3 LCK; cvaos ewram.h
 * currentStats), +8 u32 how much. Fourteen souls share one routine (vanilla 0x0803226C, cvaos
 * Skill_SkeletonKnight_..._Gremlin_Use), which adds the amount to the stat and recomputes ATK = STR + equipment and
 * DEF = CON / 2 + equipment (sub_08021C44, sub_08021F64, sub_08021F84). Nothing here names a soul: a soul is of this
 * kind when its record's routine is that one, and its stat and amount are its record's, read from the image.
 *
 * On the station his ATK and DEF are Aria's figures for what he wears (lane E's combat.c sc_bal, round 2); the two
 * hooks (since round 2's integration in combat.c: weapon_worth and sc_def, which life.c and soma.c take damage
 * through) add what Aria's rule adds to them: STR + n gives ATK + n, CON + n gives
 * DEF + n / 2 (every amount in the table is even, so exactly n / 2 whatever his CON). INT and LCK have no reading on
 * the station yet (his thrown souls' damage is Aria's multiplier, not INT; nothing drops): equipped, they change
 * nothing there. The yellow soul equipped is the one combat.c sc_resolve read from his record (soma.c struct Water
 * +0, 0x03006390), so a change on his page counts at once. No RAM of its own. */
#include "numbers.h"     /* lane P, round 5: SOMA_PICKUPS sends ClipdataProcess calls through pickups.c */

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned u32;

#define YELLOW_EQUIPPED (*(volatile u8 *)0x03006390)     /* soma.c struct Water +0 (combat.c sc_resolve) */
#define YELLOW_SOULS 35                                  /* yellow souls 0..34 (DSVEdit's ranges) */
#define STAT_STR 0
#define STAT_CON 1

extern const u8 soma_a_yellow_souls[];                   /* Aria's yellow soul table (symbols.txt, lane O) */
extern void soma_a_yellow_stat_use(void);                /* the stat souls' shared routine */

/* The amount yellow soul e adds to `stat`, 0 if it is not a stat soul of that stat (m9: amenu.c's figures, for any
 * yellow soul the menu shows). */
u32 souls_yellow_stat(u32 e, u32 stat)
{
    const u8 *r;
    u32 fn;
#ifdef SOULS_MUT_STATS_NONE     /* the soma-souls-stats check's deliberate breakage: the stat souls do nothing */
    return 0;
#endif
    if (e == 0 || e > YELLOW_SOULS)
        return 0;
    r = soma_a_yellow_souls + e * 12;
    fn = (u32)r[0] | (u32)r[1] << 8 | (u32)r[2] << 16 | (u32)r[3] << 24;
    if ((fn | 1) != ((u32)soma_a_yellow_stat_use | 1) || (u32)(r[6] | r[7] << 8) != stat)
        return 0;
    return (u32)r[8] | (u32)r[9] << 8;                   /* +8 is a u32; every amount is under 0x10000 */
}

/* The amount the equipped yellow soul adds to `stat`. */
static u32 yellow_stat(u32 stat)
{
    return souls_yellow_stat(YELLOW_EQUIPPED, stat);
}

/* Lane O2 (m8-soma-souls.md 11, 13): the figures of the yellow soul equipped, decided where combat.c sc_bal computes his
 * own (an arrival, his menu, a level) and kept in bytes, so that the swing's first frame reads no record (that frame is
 * within a few cycles of Fusion's, section 12): YF[0] the kind (YK_*), YF[1] a stat soul's STR, YF[2] its CON; his CON
 * with what he wears and the souls he has collected, for Lubicant and Headhunter. */
#define YF ((volatile u8 *)0x030065E9)                   /* struct O2 +0x29 .. +0x2B */
#define YF_CON (*(volatile u16 *)0x030065EE)             /* struct O2 +0x2E */
#define YF_SOULS (*(volatile u16 *)0x030065F0)           /* struct O2 +0x30 */
#define YK_BASILISK 3
#define YK_LUBICANT 4
#define YK_HEADHUNTER 5
#define YK_STAT 6
#define SOMA_HP_NOW (*(volatile u16 *)0x03006030)        /* soma.c S.hp */
#define SOMA_MAXHP (*(volatile u16 *)0x03006128)         /* hero.c SH.maxHp */
#define BAL_STR (*(volatile u16 *)0x030064D8)            /* combat.c struct Bal +4: his STR with what he wears */

/* Lubicant (SkillLubicantUse 0x08032360, read): stat v grown by v x (max - HP) / max (its << 8 on both sides cancel). */
static u32 lubicant(u32 v)
{
    u32 max = SOMA_MAXHP ? SOMA_MAXHP : 320, hp = SOMA_HP_NOW;
    return hp >= max ? 0 : v * (max - hp) / max;
}

/* Headhunter (SkillHeadhunterUse 0x080323DC, read): 1 + min(souls collected / 16, 32) on STR, CON and INT. */
static u32 headhunter(void)
{
    u32 n = (u32)YF_SOULS >> 4;
    return (n > 32 ? 32 : n) + 1;
}

/* combat.c weapon_worth (lane O hook; was soma.c swing_start before round 2's integration): the swing's ATK with the yellow soul's STR (Aria: ATK = STR + equipment). */
u32 souls_swing_atk(u32 atk)
{
    u32 k = YF[0];
    if (k == YK_STAT)
        atk += YF[1];
    else if (k == YK_BASILISK)
        atk -= atk / 2;                                  /* SkillBasiliskUse: ATK - ATK / 2 */
    else if (k == YK_LUBICANT)
        atk += lubicant(BAL_STR);                        /* ATK = STR + equipment, STR grown */
    else if (k == YK_HEADHUNTER)
        atk += headhunter();
#ifndef SOULS_MUT_B17_NONE      /* the soma-souls-blue check's breakage: Great Armor does nothing */
    if (*(volatile u8 *)0x030061C4 == 1 && *(volatile u8 *)0x030061C5 == 8)
        atk += (BAL_STR * 0x133 >> 8) - BAL_STR;          /* round 5, Great Armor held (section 17): STR x 0x133 / 256 */
#endif
    atk += *(volatile u8 *)0x03006EE2;                   /* round 6, Sky Fish's timed STR rise (blues.c SF_STR) */
    return atk > 255 ? 255 : atk;
}

/* combat.c sc_def (lane O hook; was life.c soma_damage_in before round 2's integration): his DEF with the yellow soul's CON (Aria: DEF = CON / 2 + equipment). */
u32 souls_def(u32 def)
{
    u32 k = YF[0], c = YF_CON;
    if (k == YK_STAT)
        def += YF[2] / 2;
    else if (k == YK_BASILISK)
        def += def / 4;                                  /* SkillBasiliskUse: DEF + DEF / 4 */
    else if (k == YK_LUBICANT)
        def += ((c + (lubicant(c) >> 3)) >> 1) - (c >> 1);   /* CON + an eighth of the growth; DEF = CON / 2 + ... */
    else if (k == YK_HEADHUNTER)
        def += ((c + headhunter()) >> 1) - (c >> 1);
    return def;
}

/* ---- Kind 2, round 3 (m8-soma-souls.md 5): the first canister's red souls, thrown with UP+B ----
 *
 * combat.c keeps every thrown red soul in its six struct Spear slots (Cmb +0x28), counted against the soul's "most at
 * once" and its MP cost by sc_soul_throw from Aria's red soul table, cleared for a ride. A slot whose `on` is SO_FIRST
 * or more is this file's: combat.c's hooks (each marked "Lane O") hand it here to be begun (souls_red_begin), stepped
 * (souls_red_step) and drawn (souls_red_draw), and its tiles and colours put in (souls_red_transfer,
 * souls_red_palette).
 * Its hits go through combat.c sc_red_hits, the spear's rule (spear_hits): a missile's weakness, Aria's red-soul worth,
 * one hit a sprite a throw. Blocks and hatches it touches are treated as a missile treats them, as the spear's point
 * and the Slime's are (a Reading: Fusion's missile is what a red soul is to the station, m8-soma-mode.md 7).
 *
 * Which soul is which is Aria's own record, as for the stat souls: a red soul is of a kind when its record's routine is
 * that kind's (and, for the shared thrower, its variant +0xE is one built here); its figures are read from the image.
 *
 *  - The Bat (SkillBatUse 0x08026C54, read; tools/spikes/soma-souls/red_soul.py measured it in the castle): a ring of
 *    sound made at his x and 26 px above his feet (whole pixels), where it stays; it lives 17 frames (its animation:
 *    Aria deletes it when sub_0803F17C returns 3). Its hit box is its animation frame's (sub_08042848), measured: none
 *    on frames 0-3, then 16 x 16 (4-9), 32 x 32 (10-11), 48 x 48 (12-15), 64 x 64 (16), centred on it. Its picture
 *    (measured, Aria's OAM frame by frame) is one 8 x 8 cell, then four quadrants of a cell mirrored about its centre,
 *    each cell shown two frames pulled in by 1 to 3 px and two at its place: table BAT_PIC.
 *  - The Skeleton (the shared thrower Skill_Skeleton_..._BomberArmor_Use 0x08025784 with variant 3, read): a bone made
 *    8 px in front of him and 26 px above his feet (whole pixels), flying by the variant's record in Aria's table at
 *    0x084F12C8 (+0 vx 0.5, +4 vy -4, +8 gravity 0.125 px a frame: each frame vy += g, then the move), turning by its
 *    +0x14 (2816 / 65536 of a turn a frame; its flags +0x12 0x80), through walls (its flags ask no collision), with
 *    the 16 x 16 box centred on it (sub_08042884(e, 0x1010F8F8)); it goes the frame after its whole-pixel place on
 *    screen is more than 48 px outside it (sub_0806D128(e, 4): the margins at 0x08118D08, read). Its picture: the
 *    16 x 16 cell at its sheet's start, an affine OAM entry (not double size) 8 px up and left of its place, Aria's
 *    matrix for its angle (measured: pa -cos, pb -sin, pc -sin, pd cos thrown left, from Aria's sine).
 *  - The Merman (SkillMermanUse 0x08026F74 and its drops sub_08026DB8, read; measured): a mouth at his whole pixel and
 *    26 px up that follows him for 5 frames (no box), and five drops made 6 px in front of him, 26 px up, at 1 to 5 px
 *    a frame, each slowed by a 128th of its first speed a frame; after 16 frames their boxes (16 x 16) go and they
 *    fall at 0.125 px a frame per frame; each goes the frame after it is 32 px off the screen (sub_0806D128(e, 3)).
 *    Graphics entry 0 (the Winged Skeleton's sheet): the mouth's 16 x 16 cell and the drops' two 16 x 8 cells.
 *
 * OBJ tiles (red souls are one at a time, so these share the spear's and Mandragora's, which cannot be out while
 * another red soul is equipped): the bone 0x80-0x81 and 0xA0-0xA1; the Bat's cell 0x90-0x97 and 0xB0-0xB7; the
 * Merman's mouth 0x90-0x91 and 0xB0-0xB1, its drops 0x92-0x95. OBJ row 2,
 * as every thrown soul's. OAM matrix 31 - slot, as the spear's. No RAM of its own: the slot holds all of it (the bone's
 * angle is its age's: (age + 1) x the turn; the Merman's drops are closed forms of its age, +0xC their gone and
 * marked bits). Not built: their sounds (Aria plays 0xE2 for the Bat, the variant's +0x10 0xE6 for the bone, 0xED for
 * the Merman), the Merman's splashes, the thrower's other variants. */

typedef signed short s16;
typedef int s32;

struct Spear {              /* combat.c struct Spear, 0x18 bytes */
    u8 on;                  /* +0 this file's kinds from SO_FIRST */
    u8 right;               /* +1 thrown to the right */
    u8 age;                 /* +2 frames since the throw (0 on the throw's frame) */
    u8 drawn;               /* +3 0 before its first step; 1 out; 2 the bone was off the screen: it goes now */
    s32 x, y, vy;           /* +4 +8 +C 1/1024 px (Fusion sub-pixels << 8); vy the bone's */
    s32 dx, dy;             /* +10 +14 (combat.c's; kept as x, y) */
};

#define SO_FIRST 0x10
#define SO_BAT 0x10
#define SO_BONE 0x11
#define SO_MERMAN 0x12
#define SO_COCK 0x13                                     /* m8-soma-mode.md 61: Cockatrice's beam */
#define SND_COCK 0xCD                                    /* Lane O3 (40.3): its looped song, played for its life */
#define SO_R4 0x14                                       /* round 4: reds.c's kinds (m8-soma-souls.md 7) */
#define THROW_BONE 3                                     /* the thrower's variant the Skeleton's record names (+0xE) */
#define BAT_GFX 3                                        /* SkillBatUse loads soul graphics entry 3 (its +0x24, read) */
#define BAT_LIFE 17
#define BAT_UP 26
#define BONE_FRONT 8
#define BONE_UP 26
#define BONE_MARGIN 48                                   /* sub_0806D128(e, 4) */
#define MER_FRONT 6                                      /* SkillMermanUse: sub_08031EA4(e, him, 6, -26) */
#define MER_UP 26
#define MER_DROPS 5
#define MER_FLY 16                                       /* the drops' +0xD counts 16 down */
#define MER_MOUTH 5                                      /* the mouth's animation: frames 0-4 */
#define MER_MARGIN 32                                    /* sub_0806D128(e, 3) */
#define S_X (*(volatile s32 *)0x03006004)                /* soma.c's state: his place (the mouth follows it) */
#define S_Y (*(volatile s32 *)0x03006008)
#define T_BONE 0x80
#define T_BAT 0x90
#define T_MER_MOUTH 0x90                                 /* and 0x91, 0xB0, 0xB1 */
#define T_MER_DROP_A 0x92                                /* and 0x93: its drops' first cell */
#define T_MER_DROP_B 0x94                                /* and 0x95: their second */
#define MER_GFX 0                                        /* SkillMermanUse loads soul graphics entry 0 (read) */
#define PAL_ROW 2
#define CAA_NONE 0
#define CAA_MISSILE 8                                    /* mf include/constants/clipdata.h */
#define PX(n) ((s32)(n) << 10)

extern const u8 sa_aria_red_souls[];                     /* combat.c's: Aria's red soul records, 16 B */
extern void soma_a_red_bat_use(void);                    /* cvaos SkillBatUse */
extern void soma_a_red_thrower_use(void);                /* cvaos Skill_Skeleton_..._BomberArmor_Use */
extern void soma_a_red_merman_use(void);                 /* cvaos SkillMermanUse */
extern void soma_a_red_cockatrice_use(void);             /* cvaos SkillCockatriceUse (m8 61) */
extern const u8 soma_a_thrower[];                        /* the thrower's variants, 24 B (cvaos 0x084F12C8) */
extern const u8 soma_a_soul_gfx[];                       /* soul graphics, 12 B: tiles, palette, sprites (0x080E13BC) */
extern const u16 sa_aria_sine[];                         /* cvaos sSineTable: a quarter sine in 0.16, 0x400 entries */
extern u16 sa_gOamData[];
extern volatile u16 sa_gBg1XPosition, sa_gBg1YPosition;
extern volatile u8 sa_gBackgroundsData[];
extern volatile u8 sa_gCurrentClipdataAffectingAction;
extern u32 sa_ClipdataProcess(u16 y, u16 x);
extern u32 sc_red_hits(u32 k, s32 l, s32 r, s32 t, s32 b);     /* combat.c, lane O's hook */
#define VRAM_OBJ ((volatile u32 *)0x06010000)

static u32 rd16(const u8 *p) { return p[0] | (u32)p[1] << 8; }
static u32 rd32(const u8 *p) { return rd16(p) | rd16(p + 2) << 16; }

/* This file's kind of red soul `soul` (Aria's equipped byte), 0 if none. */
static u32 souls_red_kind_read(u32 soul)
{
    const u8 *r;
    u32 fn;
#ifdef SOULS_MUT_RED_NONE       /* the soma-souls-red check's breakage: these souls are not built (nothing thrown) */
    return 0;
#endif
    if (soul == 0 || soul >= 0x38)
        return 0;
    r = sa_aria_red_souls + soul * 16;
    fn = rd32(r) | 1;
    if (fn == ((u32)soma_a_red_bat_use | 1))
        return SO_BAT;
    if (fn == ((u32)soma_a_red_thrower_use | 1) && rd16(r + 0xE) == THROW_BONE)
        return SO_BONE;
    if (fn == ((u32)soma_a_red_thrower_use | 1)) {  /* round 4 (reds.c): the thrower's other variants */
        extern u32 reds_thrower_kind(u32 variant);
        return reds_thrower_kind(rd16(r + 0xE));
    }
    if (fn == ((u32)soma_a_red_merman_use | 1))
        return SO_MERMAN;
#ifndef STONE_MUT_NO_COCK       /* the soma-stone check's breakage: Cockatrice not built (UP+B swings, as before) */
    if (fn == ((u32)soma_a_red_cockatrice_use | 1))
        return SO_COCK;
#endif
    {                               /* round 4 (reds.c, m8-soma-souls.md 7): the other red souls' kinds, from 0x14 */
        extern u32 reds_kind(u32 fn);
        return reds_kind(fn);
    }
}

/* Round 5 (lane O, m8-soma-souls.md 14.1): the kind of the soul last asked, kept (it is asked every frame through
 * sc_soul_palette, and the routines' compares grow with every soul built: three more of round 5's tipped a frame of
 * soma-boss-charge's bot). 0x0300677A the soul, +1 its kind, +2 u16 a check (IWRAM is not cleared at boot). */
#define RK_SOUL (*(volatile u8 *)0x0300677A)
#define RK_KIND (*(volatile u8 *)0x0300677B)
#define RK_CHECK (*(volatile u16 *)0x0300677C)
u32 souls_red_kind(u32 soul)
{
    u32 k;
    if (RK_SOUL == soul && RK_CHECK == (u16)((soul << 8 | RK_KIND) ^ 0x5AC3))
        return RK_KIND;
    k = souls_red_kind_read(soul);
    RK_SOUL = (u8)soul;
    RK_KIND = (u8)k;
    RK_CHECK = (u16)((soul << 8 | k) ^ 0x5AC3);
    return k;
}

static const u8 *variant(u32 v) { return soma_a_thrower + 24 * v; }
static const u8 *gfx(u32 i, u32 which) { return (const u8 *)rd32(soma_a_soul_gfx + 12 * i + 4 * which) + 4; }

/* m8-soma-mode.md 61: Cockatrice's beam (below, after the drawing helpers). */
static void cock_place(volatile struct Spear *sp);
static void cock_step(u32 k, volatile struct Spear *sp);
static u32 cock_draw(u32 k, volatile struct Spear *sp, u32 slot, u32 prio);
static void cock_transfer(volatile struct Spear *sp0);
#define COCK_GFX 27                                      /* SkillCockatriceUse loads soul graphics entry 27 (read) */

/* combat.c sc_soul_throw (lane O hook): slot sp is thrown (its `right` set, MP paid); hx, hy his whole pixel. */
void souls_red_begin(volatile struct Spear *sp, u32 soul, s32 hx, s32 hy)
{
    u32 kind = souls_red_kind(soul);
    sp->age = 0;
    sp->drawn = 0;
    sp->vy = 0;
    sp->on = (u8)kind;
    if (kind == SO_BAT) {
        sp->x = hx;
        sp->y = hy - PX(BAT_UP);
    } else if (kind == SO_COCK) {
        cock_place(sp);
    } else if (kind == SO_MERMAN) {
        sp->x = hx + (sp->right ? PX(MER_FRONT) : -PX(MER_FRONT));    /* where the drops start */
        sp->y = hy - PX(MER_UP);
    } else if (kind >= SO_R4) {                     /* round 4 (reds.c) */
        extern void reds_begin(volatile struct Spear *sp, u32 kind, s32 hx, s32 hy);
        reds_begin(sp, kind, hx, hy);
        return;
    } else {
        sp->x = hx + (sp->right ? PX(BONE_FRONT) : -PX(BONE_FRONT));
        sp->y = hy - PX(BONE_UP);
        sp->vy = (s32)rd32(variant(THROW_BONE) + 4) >> 6;   /* 16.16 px to 1/1024 */
    }
    sp->dx = sp->x;
    sp->dy = sp->y;
#ifndef SOMA_SND_MUT_REDS4      /* round 5 (lane O, m8-soma-souls.md 14.9): their songs at the throw, the frame after the
                                 * press (cvaos SkillBatUse 0xE2, the thrower's variant 3 +0x10 0xE6, SkillMermanUse 0xED) */
    {
        extern void soma_snd_soul(u32 id, u32 later);
        u32 id = kind == SO_BAT ? 0xE2 : kind == SO_MERMAN ? 0xED : kind == SO_BONE ? rd16(variant(THROW_BONE) + 0x10) : 0;
#ifndef REDS_MUT_TH_SONGS       /* Lane O3 (m8-soma-souls.md 40.3): Cockatrice's looped 0xCD (cvaos SkillCockatriceUse:
                                 * sub_08013D60(0xCD) as it sets itself up; stopped as it goes, cock_step) */
        if (kind == SO_COCK)
            id = SND_COCK;
#endif
        if (id)
            soma_snd_soul(id, 1);
    }
#endif
}

/* Blocks and hatches in the cells of a box (1/1024 px), as a missile treats them. */
static void missile_box(s32 l, s32 r, s32 t, s32 b)
{
    s32 bx, by, w = *(volatile u16 *)(sa_gBackgroundsData + 0x1C), h = *(volatile u16 *)(sa_gBackgroundsData + 0x1E);
    volatile u16 *clip = *(volatile u16 *volatile *)(sa_gBackgroundsData + 0x18);
#ifdef SOULS_MUT_RED_NO_BLOCKS  /* the soma-souls-red check's breakage: they break nothing */
    return;
#endif
    {
        extern u32 reds_owned(void);
        if (reds_owned())
            return;                                 /* round 5 (reds.c reds_owner): another owner breaks no block */
    }
    for (by = (t >> 14) < 0 ? 0 : t >> 14; by <= (b - 1) >> 14; by++)          /* a block is 16 px: 1 << 14 */
        for (bx = (l >> 14) < 0 ? 0 : l >> 14; bx <= (r - 1) >> 14; bx++)
            if (bx < w && by < h && clip[by * w + bx]) {
                sa_gCurrentClipdataAffectingAction = CAA_MISSILE;   /* (ClipdataProcess clears it each call) */
                sa_ClipdataProcess((u16)(by * 64 + 32), (u16)(bx * 64 + 32));
            }
    sa_gCurrentClipdataAffectingAction = CAA_NONE;
}

/* The Bat's box half-size by its age, px (measured; 0 none). */
static u32 bat_half(u32 age)
{
    return age < 4 ? 0 : age < 10 ? 8 : age < 12 ? 16 : age < 16 ? 24 : 32;
}

/* The Merman's five drops (measured: each its own entity in Aria, sub_08026DB8): drop i (0-4) starts at
 * (i + 1) px a frame forward and slows by a 128th of that a frame (exact in 1/1024 px: 1024 (i + 1) and 8 (i + 1));
 * Aria moves it once a frame, twice on frame 16 (its last flying frame's move and its first falling one's), and from
 * frame 16 it falls, 0.125 px a frame per frame. Their place by the slot's age, closed form. */
static s32 mer_drop_x(volatile struct Spear *sp, u32 i)
{
    s32 n = (s32)sp->age + (sp->age >= MER_FLY ? 2 : 1), d = (s32)(i + 1) * (-1024 * n + 4 * n * (n + 1));
    return sp->x + (sp->right ? -d : d);
}
static s32 mer_drop_y(volatile struct Spear *sp)
{
    s32 m = sp->age >= MER_FLY ? (s32)sp->age - (MER_FLY - 1) : 0;
    return sp->y + 64 * m * (m + 1);
}

/* One frame of slot k (sc_souls_step, lane O hook). */
void souls_red_step(u32 k, volatile struct Spear *sp)
{
    s32 half;
    extern u32 reds_soul(void);                     /* round 5 (reds.c): the owner's soul, or his (14.13) */
    if (sp->on != souls_red_kind(reds_soul())) {    /* combat.c Cmb +5: the red soul changed */
        sp->on = 0;
        return;
    }
    if (sp->on == SO_COCK) {
        cock_step(k, sp);
        return;
    }
    if (sp->on >= SO_R4) {                          /* round 4 (reds.c) */
        extern void reds_step(u32 k, volatile struct Spear *sp);
        reds_step(k, sp);
        return;
    }
    if (sp->on == SO_BAT) {
        if (sp->drawn && ++sp->age >= BAT_LIFE) {
            sp->on = 0;
            return;
        }
        sp->drawn = 1;
        half = (s32)bat_half(sp->age);
        if (half) {
            s32 l = (sp->x >> 8) - half * 4, r = (sp->x >> 8) + half * 4, t = (sp->y >> 8) - half * 4;
            s32 b = (sp->y >> 8) + half * 4;
            if (half != (s32)bat_half(sp->age - 1u))
                missile_box(l << 8, r << 8, t << 8, b << 8);
            sc_red_hits(k, l, r, t, b);
        }
        return;
    }
    if (sp->on == SO_MERMAN) {
        u32 i, gone = (u32)sp->vy & 0x1F, marked = (u32)sp->vy >> 8 & 0x1F;
        if (sp->drawn)
            sp->age++;
        sp->drawn = 1;
        gone |= marked;                             /* off the screen at the end of the frame before: gone now */
        marked = 0;
        {
            s32 y = mer_drop_y(sp), lo = 0x7FFFFFFF, hi = -0x7FFFFFFF, sy = (y >> 10) - (sa_gBg1YPosition >> 2);
            for (i = 0; i < MER_DROPS; i++) {
                s32 x, sx;
                if (gone >> i & 1)
                    continue;
                x = mer_drop_x(sp, i);
                lo = x < lo ? x : lo;
                hi = x > hi ? x : hi;
                sx = (x >> 10) - (sa_gBg1XPosition >> 2);
                if (sx < -MER_MARGIN || sx > 240 + MER_MARGIN || sy < -MER_MARGIN || sy > 160 + MER_MARGIN)
                    marked |= 1u << i;
            }
            /* Their 16 x 16 boxes until they fall, and their middles as missiles. They fly in one row, the next
             * within 15 px of each other (n - n^2 / 256 px at most, n <= 17), and the first to leave the screen are
             * the outermost, so the boxes of those left make one box, and every cell between the outer middles
             * holds one: one call each, not five (five made the MARS base lose frames: soma-souls-red M). */
            if (sp->age < MER_FLY && lo <= hi) {
                missile_box(lo, hi + 1, y, y + 1);
                sc_red_hits(k, (lo >> 8) - 8 * 4, (hi >> 8) + 8 * 4, (y >> 8) - 8 * 4, (y >> 8) + 8 * 4);
            }
        }
        sp->vy = (s32)(gone | marked << 8);
        if (gone == 0x1F && sp->age >= MER_MOUTH)
            sp->on = 0;
        return;
    }
    /* the bone */
    if (sp->drawn == 2) {                           /* off the screen at the end of the frame before */
        sp->on = 0;
        return;
    }
    if (sp->drawn) {
        const u8 *v = variant(THROW_BONE);
        sp->age++;
        sp->vy += (s32)rd32(v + 8) >> 6;
        sp->x += (sp->right ? (s32)rd32(v) : -(s32)rd32(v)) >> 6;
        sp->y += sp->vy;
    }
    sp->drawn = 1;
    sp->dx = sp->x;
    sp->dy = sp->y;
    {
        s32 cx = sp->x >> 8, cy = sp->y >> 8;       /* Fusion sub-pixels */
        s32 sx = (sp->x >> 10) - (sa_gBg1XPosition >> 2), sy = (sp->y >> 10) - (sa_gBg1YPosition >> 2);
        missile_box(sp->x, sp->x + 1, sp->y, sp->y + 1);
        sc_red_hits(k, cx - 8 * 4, cx + 8 * 4, cy - 8 * 4, cy + 8 * 4);
        if (sx < -BONE_MARGIN || sx > 240 + BONE_MARGIN || sy < -BONE_MARGIN || sy > 160 + BONE_MARGIN)
            sp->drawn = 2;
    }
}

/* Aria's sine of a (0x10000 a turn) in 16.16 (cvaos sub_080009E4, as weapons.c reads it). */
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

/* One OAM entry; returns the next slot. flips 1 h, 2 v. */
static u32 put(u32 slot, s32 x, s32 y, u32 shape, u32 size, u32 tile, u32 flips, u32 prio)
{
    u16 *o;
    if (slot >= 128 || x <= -64 || x >= 240 || y <= -64 || y >= 160)
        return slot;
    o = sa_gOamData + 4 * slot;
    o[0] = (u16)((y & 0xFF) | (shape << 14));
    o[1] = (u16)((x & 0x1FF) | ((flips & 3) << 12) | (size << 14));
    o[2] = (u16)(tile | (prio << 10) | (PAL_ROW << 12));
    return slot + 1;
}

/* The Bat's picture by age (measured: Aria's OAM shows its entity's frame f on frame f + 1, and so does the station's
 * draw of frame f): the cell (0 the single 8 x 8, 1 the 8 x 8 quadrant, 2 the 16 x 16, 3 and 4 the two 32 x 32) and
 * how far each quadrant is pulled in, px. */
static const u8 BAT_PIC[BAT_LIFE] = { 0x00, 0x00, 0x11, 0x11, 0x10, 0x10, 0x22, 0x22, 0x20, 0x20, 0x32, 0x32, 0x30,
                                      0x30, 0x43, 0x43, 0x40 };
static const u8 BAT_CELL[5][3] = { {0, 0, 8}, {1, 0, 8}, {0, 1, 16}, {0, 4, 32}, {0, 8, 32} };  /* row, col, px */

/* The newest Bat out (its slot + 1), 0 none: the one drawn (they cannot overlap in practice: its 17 frames are within
 * the throw's own animation). */
static u32 bat_newest(volatile struct Spear *sp0)
{
    u32 k, best = 0, age = 256;
    for (k = 0; k < 6; k++)
        if (sp0[k].on == SO_BAT && sp0[k].drawn && sp0[k].age < age) {
            age = sp0[k].age;
            best = k + 1;
        }
    return best;
}

/* sc_draw (lane O hook): slot k's entries from OAM slot `slot`; returns the next. sp0 the six slots. */
u32 souls_red_draw(u32 k, volatile struct Spear *sp0, u32 slot, u32 prio)
{
    volatile struct Spear *sp = &sp0[k];
    s32 cx = (sp->x >> 10) - (sa_gBg1XPosition >> 2), cy = (sp->y >> 10) - (sa_gBg1YPosition >> 2);
    if (!sp->drawn)
        return slot;
    if (sp->on >= SO_R4) {                          /* round 4 (reds.c) */
        extern u32 reds_draw(u32 k, volatile struct Spear *sp0, u32 slot, u32 prio);
        return reds_draw(k, sp0, slot, prio);
    }
    if (sp->on == SO_COCK)
        return cock_draw(k, sp, slot, prio);
    if (sp->on == SO_BAT) {
        u32 c, s, i, n;
        static const signed char Q[4][3] = { {0, -1, 0}, {0, 0, 2}, {-1, 0, 3}, {-1, -1, 1} };  /* NE SE SW NW */
        if (bat_newest(sp0) != k + 1 || sp->age >= BAT_LIFE)
            return slot;
        c = BAT_PIC[sp->age] >> 4;
        i = BAT_PIC[sp->age] & 15;
        s = BAT_CELL[c][2];
        if (c == 0)
            return put(slot, cx - 4, cy - 4, 0, 0, T_BAT, 1, prio);
        for (n = 0; n < 4; n++) {
            s32 x = cx + (Q[n][0] ? -(s32)s + (s32)i : -(s32)i), y = cy + (Q[n][1] ? -(s32)s + (s32)i : -(s32)i);
            u32 fl = (u32)Q[n][2];
            if (s == 8)
                slot = put(slot, x, y, 0, 0, T_BAT, fl, prio);
            else if (s == 16)
                slot = put(slot, x, y, 0, 1, T_BAT, fl, prio);
            else {                                  /* a 32 x 32 cell held as two 32 x 16 halves */
                slot = put(slot, x, y + ((fl & 2) ? 16 : 0), 1, 2, T_BAT, fl, prio);
                slot = put(slot, x, y + ((fl & 2) ? 0 : 16), 1, 2, T_BAT + 4, fl, prio);
            }
        }
        return slot;
    }
    if (sp->on == SO_MERMAN) {
        u32 i, out = (u32)sp->vy & 0x1F, fl = sp->right ? 0 : 1;
        out |= (u32)sp->vy >> 8 & 0x1F;             /* (a drop marked off the screen is not drawn, as in Aria) */
        if (sp->age < MER_MOUTH) {                  /* the mouth, at his whole pixel and 26 px up */
            s32 mx = (S_X >> 10) - (sa_gBg1XPosition >> 2), my = (S_Y >> 10) - MER_UP - (sa_gBg1YPosition >> 2);
            u32 late = sp->age >= 3;                /* its second frame: flipped vertically, 1 px higher */
            slot = put(slot, mx + (sp->right ? 0 : -16), my - 8 - (s32)late, 0, 1, T_MER_MOUTH, fl | late << 1,
                       prio);
        }
        for (i = 0; i < MER_DROPS; i++)
            if (!(out >> i & 1))
                slot = put(slot, (mer_drop_x(sp, i) >> 10) - (sa_gBg1XPosition >> 2) - 8,
                           (mer_drop_y(sp) >> 10) - (sa_gBg1YPosition >> 2) - 5, 1, 0,
                           (sp->age >> 1 & 1) ? T_MER_DROP_A : T_MER_DROP_B, fl, prio);
        return slot;
    }
    if (sp->on == SO_BONE && slot < 128) {
        u32 idx = 31 - k, j;
        s32 a = ((s32)sp->age + 1) * (s16)rd16(variant(THROW_BONE) + 0x14) * (sp->right ? 1 : -1), c, s, m[4];
        u16 *o;
        s32 x = cx - 8, y = cy - 8;
        if (x <= -16 || x >= 240 || y <= -16 || y >= 160)
            return slot;
        c = q8(sine16(a + 0x4000));
        s = q8(sine16(a));
        m[0] = sp->right ? c : -c;
        m[1] = sp->right ? s : -s;
        m[2] = -s;
        m[3] = c;
#ifdef SOULS_MUT_BONE_FLAT      /* the soma-souls-red check's breakage: the bone is not turned */
        m[0] = sp->right ? 256 : -256;
        m[1] = m[2] = 0;
        m[3] = 256;
#endif
        for (j = 0; j < 4; j++)
            sa_gOamData[(idx * 4 + j) * 4 + 3] = (u16)m[j];
        o = sa_gOamData + 4 * slot;
        o[0] = (u16)((y & 0xFF) | 0x100);                        /* affine, not double size, square */
        o[1] = (u16)((x & 0x1FF) | (idx << 9) | (1u << 14));     /* 16 x 16 */
        o[2] = (u16)(T_BONE | (prio << 10) | (PAL_ROW << 12));
        return slot + 1;
    }
    return slot;
}

/* sc_transfer (lane O hook, VBlank): the tiles of the equipped soul's picture. 1 when the soul is this file's. */
u32 souls_red_transfer(u32 soul, volatile struct Spear *sp0)
{
    u32 kind = souls_red_kind(soul), r, w, n;
    if (kind >= SO_R4) {                            /* round 4 (reds.c) */
        extern void reds_transfer(u32 kind, volatile struct Spear *sp0);
        reds_transfer(kind, sp0);
        return 1;
    }
    if (kind == SO_COCK) {
        cock_transfer(sp0);
        return 1;
    }
    if (kind == SO_BONE) {
        const u8 *sheet = gfx(rd16(variant(THROW_BONE) + 0xC) & 0xFF, 0);
        for (r = 0; r < 2; r++)
            for (w = 0; w < 16; w++)
                VRAM_OBJ[(T_BONE + 32 * r) * 8 + w] = ((const u32 *)(sheet + r * 0x200))[w];
        return 1;
    }
    if (kind == SO_MERMAN) {
        /* the mouth: the 16 x 16 cell at sheet row 2, column 6; the drops: 16 x 8 cells at rows 0 and 1, column 4 */
        static const u16 CELLS[8][2] = { {0x4C0, T_MER_MOUTH}, {0x4E0, T_MER_MOUTH + 1}, {0x6C0, T_MER_MOUTH + 32},
                                         {0x6E0, T_MER_MOUTH + 33}, {0x080, T_MER_DROP_A}, {0x0A0, T_MER_DROP_A + 1},
                                         {0x280, T_MER_DROP_B}, {0x2A0, T_MER_DROP_B + 1} };
        const u8 *sheet = gfx(MER_GFX, 0);
        for (r = 0; r < 8; r++)
            for (w = 0; w < 8; w++)
                VRAM_OBJ[CELLS[r][1] * 8 + w] = ((const u32 *)(sheet + CELLS[r][0]))[w];
        return 1;
    }
    if (kind == SO_BAT) {
        const u8 *sheet = gfx(BAT_GFX, 0), *src;
        u32 b = bat_newest(sp0), c, rows;
        if (!b || sp0[b - 1].age >= BAT_LIFE)
            return 1;
        c = BAT_PIC[sp0[b - 1].age] >> 4;
        src = sheet + BAT_CELL[c][0] * 0x200 + BAT_CELL[c][1] * 0x20;
        rows = BAT_CELL[c][2] / 8;
        for (r = 0; r < rows; r++) {
            /* rows 0-1 of a cell at T_BAT and T_BAT + 32; rows 2-3 (a 32 x 32's bottom half) at T_BAT + 4, + 36 */
            volatile u32 *d = VRAM_OBJ + (T_BAT + (r & 1) * 32 + (r & 2) * 2) * 8;
            for (n = 0; n < rows * 8; n++)
                d[n] = ((const u32 *)(src + r * 0x200))[n];
        }
        return 1;
    }
    return 0;
}

/* sc_soul_palette (lane O hook): the equipped soul's colours, 0 if it is not this file's. */
const u16 *souls_red_palette(u32 soul)
{
    u32 kind = souls_red_kind(soul);
    if (kind >= SO_R4) {                            /* round 4 (reds.c) */
        extern const u16 *reds_palette(u32 kind);
        return reds_palette(kind);
    }
    if (kind == SO_BONE)
        return (const u16 *)gfx(rd16(variant(THROW_BONE) + 0xC) & 0xFF, 1);
    if (kind == SO_BAT)
        return (const u16 *)gfx(BAT_GFX, 1);
    if (kind == SO_MERMAN)
        return (const u16 *)gfx(MER_GFX, 1);
    if (kind == SO_COCK)
        return (const u16 *)gfx(COCK_GFX, 1);
    return 0;
}

/* ---- m8-soma-mode.md 61 (the lead, 2026-11-19): Cockatrice (red) and Catoblepas (blue), the station's Ice Missiles ----
 *
 * Aria measured in the castle (tools/spikes/soma-souls/stone.py, the soma-combat lab's image, the room of 0x8001) and
 * read (cvaos SkillCockatriceUse 0x0802968C, its eye sub_08029568, its drawing sub_0802DBD0; SkillCatoblepasUse
 * 0x08030E64, its clouds sub_08030D6C; the matrix sub_0803E058 and sub_0803E968). On the station what their stone
 * catches is frozen as Fusion's Ice Missile freezes it (combat.c ON_FREEZE: Fusion's rule, read); in the castle they are
 * Aria's own and nothing here runs.
 *
 *  - Cockatrice (red, 24 MP, one at once, multiplier 134: its record): a beam from 8 px in front of him and 26 px
 *    above his feet (his own fraction kept), following him, for 32 frames (ages 0-31; it goes at its 33rd update). Its
 *    angle starts at 0x2800 thrown right (0x5800 left) and turns 64 a frame upward, the first step taken on the throw's
 *    frame. Each frame its 16 x 16 box is at one of eight points along it, 32 px apart: point (32 - age) & 7, the
 *    point's offset Aria's 32 px step (cos, sin of the angle x 32, whole pixels toward 0) times that number. Aria keeps
 *    the box's offset in a signed byte, so its two farthest points wrap to places off the beam (the bytes measured:
 *    122, -82 for point 7 thrown left); the station keeps them on the beam (a Reading for the lead). One hit a sprite a
 *    throw (Aria's wait, 60 frames, outlasts the beam). Its box breaks missile blocks, as every red soul's.
 *    Its picture: eight 32 px pieces of a 32 x 32 cell (soul graphics entry 27, column 12, rows 1-2 drawn, uniform
 *    along the beam) turned by Aria's matrix for the angle and squashed across by s = sin((32 - age) x 1/64 turn) (thin,
 *    thick, thin again); the station's entries are 32 x 16 (the two drawn rows) with the double-size flag at the same
 *    centre and Aria's own matrix: the same pixels. An eye (animation 0 of the entry's sprite) at the beam's whole
 *    pixel. Its sound, Aria's looped 0xCD for the beam's life: Lane O3 (m8-soma-souls.md 40.3).
 *  - Catoblepas (blue, held: its record's +5 is 1, +4 15: 1 MP every 4 frames): while R is held on the ground (not in
 *    the air, a swing, a slide or a back-dash; from a crouch he stands) he breathes: no walk, turn, jump, crouch, swing
 *    or throw, Aria's animation 53, and every 5 frames from the first a cloud is made 16 px in front of him and 28 px
 *    above his feet (whole pixels), at 1.5 px a frame forward plus his own speed and the table's 0, -0.125, 0.125 px a
 *    frame (by turns) plus 0.5 down, speeding up 1/64 px a frame per frame forward and 1/128 down, moved once on the
 *    frame it is made, through walls, for 25 frames, its 20 x 20 box live throughout (combat.c sc_cloud_touch: the
 *    blue souls' touch, a wait of 31 frames a sprite). Letting go of R, MP running out, a hit, the air: the breath
 *    and every cloud end at once (with R held it starts again on the first frame it can); his pose stays two frames
 *    after. Its picture: the cloud sprite's animation 0 (cells of 16 x 16 and 32 x 32). Not built: its sound (Aria's
 *    0x8E every second cloud).
 *
 * Taken (m3-heroes.md 6): IWRAM 0x03006700-0x0300675B (struct Breath, lane O's round-3 reserve). OBJ tiles: the beam
 * 0x90-0x93 and 0xB0-0xB3, the eye 0x94-0x95 and 0xB4-0xB5 (inside the red souls' time-shared range); the clouds
 * 0x80-0x95 and 0xA0-0xB5 (the souls' rows: drawn only while no red soul is out, as row 2 then holds the cloud's
 * colours, sc_soul_palette's rule). OBJ row 2. OAM matrix 31 - slot for the beam, as the spear's. No patch site. */

#define COCK_LIFE 32
#define COCK_FRONT 8
#define COCK_UP 26
#define COCK_A0 0x2800
#define COCK_TURN 64
#define COCK_SEGS 8
#define T_COCK 0x90                                      /* and 0x91-0x93, 0xB0-0xB3 */
#define T_COCK_EYE 0x94                                  /* and 0x95, 0xB4, 0xB5 */

/* Aria's sprite data (as weapons.c reads it): +4 the frames, 16 B each (+5 the parts, +12 a pointer to them: 12 B each,
 * s8 x, s8 y, +4 sheet x, +5 sheet y (px), +6 w, +7 h, +10 flips: bit 0 vertical, bit 1 horizontal); +12 the
 * animations, a pointer each to a u16 count and from +4 four bytes an entry (the frame, frames shown). */
static const u8 *rdp(const u8 *p) { return (const u8 *)rd32(p); }

static u32 anim_frame(const u8 *sprite, u32 anim, u32 t)
{
    const u8 *an = rdp(rdp(sprite + 12) + 4 * anim);
    u32 n = rd16(an), i, acc = 0;
    for (i = 0; i < n; i++) {
        acc += an[4 + 4 * i + 1];
        if (t < acc)
            return an[4 + 4 * i];
    }
    return an[4 + 4 * (n - 1)];
}

static const u8 *frame_parts(const u8 *sprite, u32 f, u32 *np)
{
    const u8 *fr = rdp(sprite + 4) + 16 * f;
    *np = fr[5];
    return rdp(fr + 12);
}

/* OAM shape and size of a w x h part (8, 16 or 32 px a side). */
static u32 shape_of(u32 w, u32 h) { return w == h ? 0 : w > h ? 1 : 2; }
static u32 size_of(u32 w, u32 h)
{
    u32 big = w > h ? w : h, small = w > h ? h : w;
    if (w == h)
        return big == 8 ? 0 : big == 16 ? 1 : 2;
    return big == 16 ? 0 : small == 8 ? 1 : 2;
}

/* A cell of a 16-tile-wide sheet (rows 0x200 apart) into OBJ tiles from t: w8 x h8 tiles (t + 32 a row). */
static void cell_copy(const u8 *sheet, u32 cx, u32 cy, u32 w8, u32 h8, u32 t)
{
    u32 r, c, w;
    for (r = 0; r < h8; r++)
        for (c = 0; c < w8; c++) {
            const u32 *src = (const u32 *)(sheet + (cy + r) * 0x200 + (cx + c) * 0x20);
            volatile u32 *d = VRAM_OBJ + (t + 32 * r + c) * 8;
            for (w = 0; w < 8; w++)
                d[w] = src[w];
        }
}

static s32 tz16(s32 v) { return v >= 0 ? v >> 16 : -((-v) >> 16); }   /* 16.16 to whole, toward 0 */

/* Aria's fixed-point product (cvaos sub_0803E86C) and reciprocal (sub_0803E8FC), 16.16. */
static s32 fx_mul(s32 a, s32 b)
{
    s32 p;
    if (a == 0 || b == 0)
        return 0;
    if (a == 0x10000)
        return b;
    if (b == 0x10000)
        return a;
    p = (a >= 0 ? a >> 8 : -((-a) >> 8)) * (b >= 0 ? b >> 8 : -((-b) >> 8));
    if (p < 0)
        p += 0xFF;
    return (p >> 8) << 8;
}
static s32 fx_recip(s32 v)
{
    if (v == 0x10000)
        return 0x10000;
    return (0x10000 / (v >= 0 ? v >> 8 : -((-v) >> 8))) << 8;
}

/* The beam's angle at its age (the first turn taken on the throw's frame). */
static s32 cock_angle(volatile struct Spear *sp)
{
    s32 a = COCK_A0 - COCK_TURN * ((s32)sp->age + 1);
    a += (s16)sp->vy;           /* Lane S, round 6's third batch (mirror.c cock_aim, m12-sax-soma.md 16.10): the mirror's
                                 * beam turned to aim at him; 0 for his own (souls_red_begin clears vy; nothing sets it) */
    return sp->right ? a : 0x8000 - a;
}

static void cock_place(volatile struct Spear *sp)
{
    sp->x = S_X + (sp->right ? PX(COCK_FRONT) : -PX(COCK_FRONT));    /* Aria: his +0x40 + 8.0, his fraction kept */
    sp->y = (S_Y & ~0x3FF) - PX(COCK_UP);           /* his feet's whole pixel (Aria's feet stand on whole pixels; the
                                                     * station's on quarters) */
}

static void cock_step(u32 k, volatile struct Spear *sp)
{
    s32 a, ax, ay, n, ox, oy, l, t;
    if (sp->drawn && ++sp->age >= COCK_LIFE) {
        extern void soma_snd_soul_stop(u32 id);
        soma_snd_soul_stop(SND_COCK);               /* Lane O3: its looped song ends with it (cvaos sub_08013E18) */
        sp->on = 0;
        return;
    }
    sp->drawn = 1;
    cock_place(sp);                                 /* it follows him (Aria: from his place each frame) */
    sp->dx = sp->x;
    sp->dy = sp->y;
    a = cock_angle(sp);
    ax = tz16(sine16(a + 0x4000) << 5);
    ay = tz16(sine16(a) << 5);
    n = (COCK_LIFE - (s32)sp->age) & 7;
    ox = (sp->x >> 10) + n * ax;                    /* the point's whole pixel (Aria: its +0x42 and the box's offset) */
    oy = (sp->y >> 10) + n * ay;
    l = (ox - 8) * 4;
    t = (oy - 8) * 4;
    missile_box(l << 8, (l + 64) << 8, t << 8, (t + 64) << 8);
    {
        extern u32 sc_stone_hits(u32 k, s32 l, s32 r, s32 t, s32 b);      /* combat.c: with Fusion's freeze */
        sc_stone_hits(k, l, l + 64, t, t + 64);
    }
}

/* Its eye's sprite frame at the beam's age (the eye lives as long; animation 0 from its first frame). */
static const u8 *cock_sprite(void) { return (const u8 *)rd32(soma_a_soul_gfx + 12 * COCK_GFX + 8); }

static u32 cock_draw(u32 k, volatile struct Spear *sp, u32 slot, u32 prio)
{
    s32 cam_x = sa_gBg1XPosition >> 2, cam_y = sa_gBg1YPosition >> 2, a, sy, S, Cc, pa, pb, pc, pd, ry, m0, m2, ex, ey;
    s32 ax, ay;
    u32 i, np, idx = 31 - k;
    const u8 *parts = frame_parts(cock_sprite(), anim_frame(cock_sprite(), 0, sp->age), &np);
    /* the eye: its parts about the beam's whole pixel, not flipped (Aria clears its flip), the parts' own flips */
    for (i = 0; i < np; i++) {
        const u8 *p = parts + 12 * i;
        slot = put(slot, (sp->x >> 10) - cam_x + (signed char)p[0], (sp->y >> 10) - cam_y + (signed char)p[1],
                   shape_of(p[6], p[7]), size_of(p[6], p[7]), T_COCK_EYE, (p[10] >> 1 & 1) | (p[10] & 1) << 1, prio);
    }
    if (slot >= 128)
        return slot;
    /* the beam: Aria's matrix (sub_0803E058 with scale 1 along it and sy across) */
    a = cock_angle(sp);
    sy = sine16((COCK_LIFE - (s32)sp->age) << 10);
    S = sine16(a);
    Cc = sine16(a + 0x4000);
    ry = sy > 0x400 ? fx_recip(sy) : 0x7FFFFF;
    pa = q8(Cc);
    pb = q8(S);
    pc = q8(fx_mul(-S, ry));
    pd = q8(fx_mul(Cc, ry));
#ifdef STONE_MUT_BEAM_FLAT      /* the soma-stone check's breakage: the beam drawn without its squash */
    pc = q8(-S);
    pd = q8(Cc);
#endif
    sa_gOamData[(idx * 4 + 0) * 4 + 3] = (u16)pa;
    sa_gOamData[(idx * 4 + 1) * 4 + 3] = (u16)pb;
    sa_gOamData[(idx * 4 + 2) * 4 + 3] = (u16)pc;
    sa_gOamData[(idx * 4 + 3) * 4 + 3] = (u16)pd;
    /* the pieces' places (sub_0803E968's forward matrix: x along, sy x sin across; sub_0803AC40 as weapons.c measured
     * it: the part's centre (16, 0) turned, less half the cell, from the beam's place lowered by 8 - 8 sy) */
    m0 = Cc >> 8;
    m2 = ((sy >> 8) * (S >> 8)) >> 8;
    ax = sine16(a + 0x4000) << 5;
    ay = S << 5;
    ex = (sp->x << 6) - (cam_x << 16) + m0 * (16 << 8) - (16 << 16);
    ey = (sp->y << 6) - (cam_y << 16) + 0x80000 - (sy << 3) + m2 * (16 << 8) - (16 << 16);
    for (i = 0; i < COCK_SEGS && slot < 128; i++) {
        s32 X = tz16(ex + (s32)i * ax) - 16, Y = tz16(ey + (s32)i * ay);       /* 32 x 16, double size: its centre */
        u16 *o;
        if (X <= -64 || X >= 240 || Y <= -32 || Y >= 160)
            continue;
        o = sa_gOamData + 4 * slot;
        o[0] = (u16)((Y & 0xFF) | 0x300 | (1u << 14));         /* affine, double size, wide */
        o[1] = (u16)((X & 0x1FF) | (idx << 9) | (2u << 14));    /* 32 x 16 */
        o[2] = (u16)(T_COCK | (prio << 10) | (PAL_ROW << 12));
        slot++;
    }
    return slot;
}

static void cock_transfer(volatile struct Spear *sp0)
{
    const u8 *sheet = gfx(COCK_GFX, 0), *p;
    u32 k, np;
    cell_copy(sheet, 12, 1, 4, 2, T_COCK);          /* the beam's two drawn rows */
    for (k = 0; k < 6; k++)
        if (sp0[k].on == SO_COCK && sp0[k].drawn) {
            p = frame_parts(cock_sprite(), anim_frame(cock_sprite(), 0, sp0[k].age), &np);
            if (np)
                cell_copy(sheet, p[4] >> 3, p[5] >> 3, p[6] >> 3, p[7] >> 3, T_COCK_EYE);
            return;
        }
}

/* ---- Catoblepas ---- */
struct Cloud {              /* 12 bytes */
    u8 age;                 /* +0 frames since it was made (0 on that frame); 0xFF none */
    u8 left;                /* +1 made facing left */
    u8 kind;                /* +2 the speed table's index */
    u8 pad;
    s16 x0, y0;             /* +4 +6 where it was made, whole px */
    s32 vx0;                /* +8 its first speed forward, 16.16 px a frame (his own added) */
};
struct Breath {             /* at 0x03006700 (lane O's round-3 reserve) */
    u8 on;                  /* +0 he breathes this frame */
    u8 drain;               /* +1 frames toward the next MP */
    u8 puff;                /* +2 frames to the next cloud (Aria's +0xD) */
    u8 made;                /* +3 clouds made this breath (Aria's +0x26 counts 0, 1, 2) */
    u8 tail;                /* +4 frames his pose stays after the breath ended */
    u8 starts;              /* +5 breaths begun (diagnostic) */
    u16 touches;            /* +6 cloud boxes put to the sprites (diagnostic) */
    u16 freezes;            /* +8 sprites frozen by either soul (combat.c sc_freeze; diagnostic) */
    u16 drawn;              /* +A frames clouds were drawn (diagnostic) */
    u8 cell[5];             /* +C the cells drawn this frame (sheet column | row << 4; 0xFF none): three of 16 x 16,
                             * two of 32 x 32, for the VBlank's copy */
    u8 shown;               /* +11 clouds drawn this frame */
    u16 ends;               /* +12 breaths ended (diagnostic) */
    struct Cloud c[6];      /* +14 */
};
#define BR (*(volatile struct Breath *)0x03006700)
#define SOUL_CATOBLEPAS 9
#define CATO_FRONT 16                                    /* the emitter: his whole pixel +-16 (its +0x42), */
#define CATO_UP 28                                       /* and -28 (its +0x46) */
#define CATO_PUFF 5
#define CATO_LIFE 25                                     /* a cloud's +0xD: 26, counted down after its first move */
#define CATO_VX 0x18000                                  /* 1.5 px a frame */
#define CATO_AX 0x400                                    /* 1/64 */
#define CATO_VY 0x8000                                   /* 0.5 */
#define CATO_AY 0x200                                    /* 1/128 */
#define CATO_TAIL 2
#define T_CL_SMALL 0x80                                  /* 0x80, 0x82, 0x84 (and 0xA0 ...) */
#define T_CL_BIG 0x86                                    /* 0x86 / 0x8A, 0x8E / 0x92 (top / bottom halves) */
#define KEY_R 0x100
#define S_VX (*(volatile s32 *)0x0300600C)
#define S_MP (*(volatile u16 *)0x03006032)
#define DIR (*(volatile u16 *)(sa_gSamusData + 0x12))
extern volatile u16 sa_gButtonInput;
extern volatile u8 sa_gSamusData[];
extern const u8 soma_am_blue_souls[];                    /* Aria's blue soul records, 12 B (+4 MP a second) */
extern const u8 soma_a_cato_sheet[];                     /* SkillCatoblepasUse's tiles, palette, sprite (read) */
extern const u16 soma_a_cato_palette[];
extern const u8 soma_a_cato_sprite[];
extern const u8 soma_a_cato_vy[];                        /* 3 x s32: the clouds' vertical speeds less 0.5 */
extern void sc_cloud_touch(s32 l, s32 r, s32 t, s32 b);  /* combat.c */
extern u32 soma_breath_ok(void);                         /* soma.c: on the ground, free to breathe */

void souls_cato_off(void)
{
    u32 i;
    if (BR.on)
        BR.ends++;
    BR.on = 0;
    BR.tail = 0;
    for (i = 0; i < 6; i++)
        BR.c[i].age = 0xFF;
}

static void cato_end(void)
{
    souls_cato_off();
    BR.tail = CATO_TAIL;
}

static s32 cl_x(volatile struct Cloud *c)
{
    s32 m = (s32)c->age + 1, ax = c->left ? -CATO_AX : CATO_AX;
    return ((s32)c->x0 << 16) + m * c->vx0 + ax * (m * (m + 1) / 2);
}

static s32 cl_y(volatile struct Cloud *c)
{
    s32 m = (s32)c->age + 1, vy = (s32)rd32(soma_a_cato_vy + 4 * c->kind) + CATO_VY;
    return ((s32)c->y0 << 16) + m * vy + CATO_AY * (m * (m + 1) / 2);
}

/* combat.c guard_step, with Catoblepas the blue soul: one frame of the breath; 1 while he breathes. again: the second
 * call of a frame (combat.c sc_cato_late, after his landing), which only begins a breath. */
u32 souls_cato_step(u32 again)
{
    u32 i, per;
    if (!again && BR.tail)
        BR.tail--;
#ifdef STONE_MUT_NO_CATO        /* the soma-stone check's breakage: Catoblepas not built (R does nothing, as before) */
    return 0;
#endif
    if (!(sa_gButtonInput & KEY_R) || S_MP == 0 || !soma_breath_ok()) {
        if (BR.on)
            cato_end();
        return 0;
    }
    if (!BR.on) {
        souls_cato_off();
        BR.on = 1;
        BR.drain = 0;
        BR.puff = 0;
        BR.made = 0;
        BR.starts++;
    }
    per = soma_am_blue_souls[SOUL_CATOBLEPAS * 12 + 4];
    per = per ? 60 / per : 60;                      /* MP a second (Buer's 5: 12 frames; Black Panther's 2: 30) */
    if (++BR.drain >= per) {
        BR.drain = 0;
        if (S_MP <= 1) {
            S_MP = 0;
            cato_end();
            return 0;
        }
        S_MP--;
    }
    for (i = 0; i < 6; i++)
        if (BR.c[i].age != 0xFF && ++BR.c[i].age >= CATO_LIFE)
            BR.c[i].age = 0xFF;
    if (BR.puff == 0) {                             /* Aria's emitter: a cloud when its count is 0, then 5 again */
        for (i = 0; i < 6 && BR.c[i].age != 0xFF; i++)
            ;
        if (i < 6) {
            volatile struct Cloud *c = &BR.c[i];
            u32 left = !(DIR & 0x10);
            c->age = 0;
            c->left = (u8)left;
            c->kind = (u8)(BR.made % 3);
            c->x0 = (s16)((S_X >> 10) + (left ? -CATO_FRONT : CATO_FRONT));
            c->y0 = (s16)((S_Y >> 10) - CATO_UP);
            c->vx0 = (left ? -CATO_VX : CATO_VX) + (S_VX << 6);
        }
        BR.made++;
        BR.puff = CATO_PUFF;
    }
    BR.puff--;
    for (i = 0; i < 6; i++)
        if (BR.c[i].age != 0xFF) {
            s32 x = cl_x(&BR.c[i]) >> 16, y = cl_y(&BR.c[i]) >> 16;
            sc_cloud_touch((x - 10) * 4, (x + 10) * 4, (y - 10) * 4, (y + 10) * 4);
            BR.touches++;
        }
    return 1;
}

/* combat.c sc_draw, while he breathes and no red soul is out: the clouds. */
u32 souls_cato_draw(u32 slot, u32 prio)
{
    s32 cam_x = sa_gBg1XPosition >> 2, cam_y = sa_gBg1YPosition >> 2;
    u32 i, j, np, shown = 0;
    for (j = 0; j < 5; j++)
        BR.cell[j] = 0xFF;
    for (i = 0; i < 6; i++) {
        volatile struct Cloud *c = &BR.c[i];
        const u8 *p;
        u32 key, w, h, base, t, fl;
        s32 x, y, px;
        if (c->age == 0xFF)
            continue;
        p = frame_parts(soma_a_cato_sprite, anim_frame(soma_a_cato_sprite, 0, c->age), &np);
        if (!np)
            continue;
        w = p[6];
        h = p[7];
        key = (u32)(p[4] >> 3) | (u32)(p[5] >> 3) << 4;
        base = w == 32 ? 3 : 0;                     /* the cell's place: three small ones, then two big ones */
        for (j = base; j < base + (w == 32 ? 2u : 3u) && BR.cell[j] != 0xFF && BR.cell[j] != key; j++)
            ;
        if (j >= base + (w == 32 ? 2u : 3u))
            continue;                               /* no room for its cell (not seen: INFERRED, m8-soma-mode.md 61) */
        BR.cell[j] = (u8)key;
        t = w == 32 ? T_CL_BIG + 8 * (j - 3) : T_CL_SMALL + 2 * j;
        fl = (u32)((p[10] >> 1 & 1) ^ c->left) | (u32)(p[10] & 1) << 1;
        px = (signed char)p[0];
#ifdef STONE_MUT_CLOUD_FLAT     /* the soma-stone check's breakage: the clouds drawn unmirrored facing left */
        fl = (u32)(p[10] >> 1 & 1) | (u32)(p[10] & 1) << 1;
        px += c->left ? (s32)w : 0;
#endif
        x = (cl_x(c) >> 16) - cam_x + (c->left ? -px - (s32)w : px);
        y = (cl_y(c) >> 16) - cam_y + (signed char)p[1];
        if (w == 32) {                              /* two 32 x 16 halves (a vertical flip swaps them) */
            slot = put(slot, x, y + ((fl & 2) ? 16 : 0), 1, 2, t, fl, prio);
            slot = put(slot, x, y + ((fl & 2) ? 0 : 16), 1, 2, t + 4, fl, prio);
        } else {
            slot = put(slot, x, y, shape_of(w, h), size_of(w, h), t, fl, prio);
        }
        shown++;
    }
    BR.shown = (u8)shown;
    if (shown)
        BR.drawn++;
    return slot;
}

/* combat.c sc_transfer (VBlank): the cells the clouds drew this frame. */
void souls_cato_transfer(void)
{
    u32 j;
    for (j = 0; j < 5; j++) {
        u32 key = BR.cell[j], cx = key & 15, cy = key >> 4;
        if (key == 0xFF)
            continue;
        if (j < 3) {
            cell_copy(soma_a_cato_sheet, cx, cy, 2, 2, T_CL_SMALL + 2 * j);
        } else {
            cell_copy(soma_a_cato_sheet, cx, cy, 4, 2, T_CL_BIG + 8 * (j - 3));
            cell_copy(soma_a_cato_sheet, cx, cy + 2, 4, 2, T_CL_BIG + 8 * (j - 3) + 4);
        }
    }
}

const u16 *souls_cato_palette(void) { return soma_a_cato_palette; }

/* ==== Lane O2, round 4 (docs/design/m8-soma-souls.md 8 on): blue, yellow and ability souls ====
 *
 * IWRAM 0x030065C0-0x030065FF (the first half of lane O's round-2 reserve; m3-heroes.md 6): struct O2 below. */
struct O2 {                 /* at 0x030065C0 */
    u8 igKept;              /* +0 hits Iron Golem kept from moving him (diagnostic) */
    u8 zoUps;               /* +1 air knockbacks Zombie Officer ended (diagnostic) */
    u8 pad[0x3E];           /* +2 the pieces below: +2..+0x13 struct Sk (Shadow Knight) */
};
#define O2 (*(volatile struct O2 *)0x030065C0)

/* ---- Kind 3 (m8-soma-souls.md 8): the yellow souls that set a flag ----
 * Twelve yellow souls share one routine (vanilla 0x08032204, cvaos Skill_Undine_..._ArcDemon_Use), which ORs the
 * record's +8 into gEwramData + 0x13260 while the soul is equipped; the code that tests each bit does the soul's work.
 * As for the stat souls, nothing here names a soul: the equipped yellow soul's bits are its record's +8 when its
 * record's routine is that one (Undine and Skula are lane E's, by their own bytes, m8-soma-mode.md 32). */
extern void soma_a_yellow_flag_use(void);               /* cvaos Skill_Undine_..._ArcDemon_Use */
#define YF_IRON_GOLEM 0x00020000u                       /* tested by Aria's hurt code at 0x0801B536 (read) */
#define YF_ZOMBIE_OFFICER 0x00400000u                   /* tested by the air knockback's state, 0x08019A34 (read) */

/* The equipped yellow soul's flag bits (Aria's +8), 0 when it is not a flag soul. */
u32 souls_yellow_flags(void)
{
    const u8 *r;
    u32 e = YELLOW_EQUIPPED;
    if (e == 0 || e > YELLOW_SOULS)
        return 0;
    r = soma_a_yellow_souls + e * 12;
    if ((rd32(r) | 1) != ((u32)soma_a_yellow_flag_use | 1))
        return 0;
    return rd32(r + 8);
}

/* Iron Golem (soma.c soma_set_pose, lane O2 hook). Aria (0x0801B536, read): an ordinary hit (not Aria's hit kinds 2
 * and 3) with the flag set and not the Giant Bat's (0x200) takes HP, sets the hurt flash and 30 frames of invincibility
 * (+0x78 = 0x1E), and leaves his state alone: no flinch on the ground, no knockback in the air. Measured
 * (tools/spikes/soma-souls/o2_hits.py, the zombie of 00-00): walking, he stays in his walk (its stop, animation 25,
 * when the key is let go); in a jump he goes on rising and falling as before; the zombie's next touch came 30 frames
 * after the first (50 without the soul). 1 when the hit is to leave him as he is. */
u32 souls_iron_golem(void)
{
#ifdef SOULS_MUT_IG_NONE        /* the soma-souls-flags check's breakage: Iron Golem does nothing */
    return 0;
#endif
    if (!(souls_yellow_flags() & YF_IRON_GOLEM))
        return 0;
    O2.igKept++;
    return 1;
}

/* Zombie Officer (soma.c's knockback, lane O2 hook). Aria (sub_080199A0 0x08019A34, read): in the air knockback
 * (state 13, airborne), the flag set and the jump key newly pressed: vertical speed and its second acceleration 0,
 * the jump's sound (0xB9), back to the ordinary state; the sideways speed is kept. Measured (o2_hits.py): A on the
 * 7th frame of the knockback, vertical speed 0.227 then 0.344, 0.477, 0.625 (his ordinary fall from 0), the sideways
 * speed -1.445 then running out by 0.25 a frame; A in the ground flinch (state 12) did nothing; A held from before the
 * hit did nothing. Called only in the air knockback with A newly pressed; 1 when he comes out of it. */
u32 souls_zombie_officer(void)
{
#ifdef SOULS_MUT_ZO_NONE        /* the soma-souls-flags check's breakage: Zombie Officer does nothing */
    return 0;
#endif
    if (!(souls_yellow_flags() & YF_ZOMBIE_OFFICER))
        return 0;
    O2.zoUps++;
    return 1;
}

/* ---- Shadow Knight (blue soul 13; m8-soma-souls.md 9): his shadow fighting beside him ----
 * Aria (SkillShadowKnightUse 0x0802F548, read; tools/spikes/soma-souls/blue_soul.py measured it in the castle): R calls
 * it and R again sends it away at once (its record +5 = 2, as Buer's), 1 MP every 12 frames while out (+4 = 5); it
 * stands at his whole pixel, at his feet, facing his way (it copies his flip each frame, inverted: its pictures face
 * left), drawn behind him. Called: it grows from its feet for 32 frames (its +0x28, +0x2C, an OAM matrix: x by 1/16 a
 * frame to 1 on its 16th frame, y by 1/32 to 1 on its 32nd) while its waiting animation (1: frame 0 for 26 frames, then
 * 13, 14, 15, 16 for 27, 15, 14, 13, a loop of 79) runs; then it waits, and on any frame his weapon's swing exists (not
 * a thrown soul: measured) it attacks: animation 0 (53 frames: 0, 1, 2, 3, 4-8, 7, 8, 7 for 6, 8 for 9, 9, 10, 11), then
 * waits again from the loop's start. Its hit box is the frame's own (sub_0802E1D0: Aria's sprite frame +8), frames 4
 * and 6-8 (frame 4: 0 to 32 px in front, 32 to 40 px up; 7 and 8: 16 to 56 px in front, 24 to 40 up); its hits are a guardian's, base 0x23 = 35 (gEwramData + 0x131C2,
 * read and measured), Aria's guardian worth (combat.c blue_worth) with a wait of 60 frames an enemy (sub_08042A54(2,
 * 0x3C), read). Its tiles are a 16-tile-wide sheet of 4 rows; its colours one row.
 * On the station: combat.c guard_step keeps R, its MP and its end (as the Giant Ghost's), and calls souls_sk_step while
 * it is out; its hits go through combat.c sc_blue_box (blue_touch: every station sprite a weapon of Samus's hurts,
 * bosses on their scale, the lead's 2026-11-19 rule; Super Missile Gerons too, the lead's 18th soul). Since round 5 its
 * pictures are drawn by blues.c's companion drawer (m8-soma-souls.md 20), which keeps what follows. Its pictures take
 * the room's highest free sprite graphics slot (combat.c sc_free_gfx_slot, as the LEVEL UP sign does: 64 tiles, two rows,
 * and its palette row 8 + slot), the frame's parts copied there in the VBlank when the frame changes; a 32-tall part is
 * drawn as two 32 x 16 halves. No slot free: it fights undrawn. While the LEVEL UP sign or a broken canister holds that
 * slot it is not drawn. Growing, its parts are affine with OAM matrix 25 (the Giant Ghost's: one blue soul at a time),
 * each part's middle scaled about its feet (Aria's own placement is IWRAM code not read: within a few pixels, section 9). */
#define SOUL_SHADOW_KNIGHT 13
#define SK_BASE 35                                       /* 0x23 (read; gEwramData + 0x131C2 measured 35 while out) */
#define SK_COOL 61                                       /* the guardians' wait 60 (read): Buer's 24 hit every 25 */
#define SK_GROW 32
#define SK_ATTACK 0                                      /* its animations */
#define SK_WAIT 1
#define SK_KEY_RIGHT 0x10
#define G_ON (*(volatile u8 *)0x030061C4)                /* combat.c struct Guard +0, +1, +9 */
#define G_BLUE (*(volatile u8 *)0x030061C5)
#define G_STARTS (*(volatile u8 *)0x030061CD)
#define LV_N (*(volatile u8 *)0x0300648A)                /* combat.c struct Lv +0 (the sign shows), +4 (its slot + 1) */
#define LV_SLOT (*(volatile u8 *)0x0300648E)
#define F_AREA (*(volatile u8 *)0x0300002C)              /* mf gCurrentArea, gCurrentRoom */
#define F_ROOM (*(volatile u8 *)0x0300002D)
extern const u8 soma_a_sk_sheet[];                       /* symbols.txt, lane O2 */
extern const u16 soma_a_sk_palette[];
extern const u8 soma_a_sk_sprite[];
extern u32 sc_swing_clock(void);                         /* combat.c: nonzero while his weapon's swing runs */
extern void sc_blue_box(s32 l, s32 r, s32 t, s32 b, u32 base, u32 cool);    /* combat.c, lane O2 hook */
/* round 5: its pictures through blues.c's companion drawer (m8-soma-souls.md 20) */
extern void soma_snd_song(u32 id);                       /* sound.c: one of Aria's songs on its own player's group */
#define CD_KNIGHT 1
extern void cd_begin(u32 kind);
extern void cd_end(void);
extern void cd_scale(u32 sx, u32 sy, u32 aff);

struct Sk {                 /* struct O2 +2 .. +0x13 */
    u8 state;               /* +2 0 away, 1 growing, 2 waiting, 3 attacking */
    u8 t;                   /* +3 frames into its animation */
    u8 age;                 /* +4 frames since it was called (to 255) */
    u8 frame;               /* +5 Aria's sprite frame of this frame */
    u8 copied;              /* +6 unused since round 5 (blues.c struct Cd keeps the drawing's state) */
    u8 slot;                /* +7 unused since round 5 */
    u8 starts;              /* +8 combat.c's G.starts when it was called */
    u8 attacks;             /* +9 attacks begun (diagnostic) */
    u8 right;               /* +A facing right this frame */
    u8 shown;               /* +B unused since round 5 */
    u8 area, room;          /* +C +D unused since round 5 */
    u16 drawn;              /* +E unused since round 5 */
    u16 boxes;              /* +10 frames its box was put to the sprites (diagnostic) */
    u8 slotArea, slotRoom;  /* +12 +13 unused since round 5 */
};
#define SK (*(volatile struct Sk *)0x030065C2)

typedef signed char s8;

static u32 sk_anim_len(u32 anim)
{
    const u8 *an = rdp(rdp(soma_a_sk_sprite + 12) + 4 * anim);
    u32 n = rd16(an), i, acc = 0;
    for (i = 0; i < n; i++)
        acc += an[4 + 4 * i + 1];
    return acc;
}

/* Its frame's box (Aria's sprite frame +8: s8 x, s8 y, u8 w, u8 h about its place, facing left), 0 if none. */
static const u8 *sk_box(u32 f)
{
    const u8 *fr = rdp(soma_a_sk_sprite + 4) + 16 * f;
    u32 b = rd32(fr + 8);
    return (b >= 0x08000000u && b < 0x0A000000u) ? (const u8 *)b : 0;
}

void souls_sk_off(void)
{
    SK.state = 0;
    if (*(volatile u8 *)0x03006C00 == CD_KNIGHT)        /* blues.c struct Cd +0: the drawer is the knight's */
        cd_end();
}

/* combat.c guard_step (lane O2 hook): one frame of the knight while it is out (G.on 1, the blue soul 13). */
void souls_sk_step(void)
{
    const u8 *bx;
    s32 px, py;
#ifdef SOULS_MUT_SK_NONE        /* the soma-souls-sk check's breakage: the knight not built (R calls nothing) */
    return;
#endif
    if (!SK.state || SK.starts != G_STARTS) {
        SK.state = 1;
        SK.t = 0;
        SK.age = 0;
        SK.starts = G_STARTS;
        cd_begin(CD_KNIGHT);                            /* round 5: blues.c's drawer chooses its slot */
#ifndef BLUES_MUT_NO_SONGS      /* the soma-souls-songs check's breakage: the blue souls' songs not played */
        soma_snd_song(0x1A6);                           /* round 5: Aria's song as it comes (SkillShadowKnightUse, read) */
#endif
    } else {
        if (SK.age < 255)
            SK.age++;
        SK.t++;
        if (SK.state == 3 && SK.t >= sk_anim_len(SK_ATTACK)) {
            SK.state = 2;
            SK.t = 0;
        } else if (SK.state != 3 && SK.t >= sk_anim_len(SK_WAIT)) {
            SK.t = 0;
        }
        if (SK.state == 1 && SK.age >= SK_GROW)
            SK.state = 2;
    }
#ifndef SOULS_MUT_SK_IDLE       /* the soma-souls-sk check's breakage: it never attacks */
    if (SK.state == 2 && sc_swing_clock()) {
        SK.state = 3;
        SK.t = 0;
        SK.attacks++;
    }
#endif
    SK.right = (DIR & SK_KEY_RIGHT) != 0;
    SK.frame = (u8)anim_frame(soma_a_sk_sprite, SK.state == 3 ? SK_ATTACK : SK_WAIT, SK.t);
    /* round 5: drawn by blues.c's drawer (which reads its frame and facing from here) at his whole pixel and feet,
     * mirrored facing right (its pictures face left); growing, x by 1/16 a frame and y by 1/32 (Aria's +0x28, +0x2C) */
    if (SK.state == 1) {
        u32 gx = 0x100 * (SK.age + 1u), gy = 0x80 * (SK.age + 1u);
        cd_scale(gx > 0x1000 ? 0x1000 : gx, gy > 0x1000 ? 0x1000 : gy, 1);
    } else {
        cd_scale(0x1000, 0x1000, 0);
    }
    bx = sk_box(SK.frame);
    if (!bx)
        return;
    px = S_X >> 10;
    py = S_Y >> 10;
    {
        s32 l = (s8)bx[0], r = (s8)bx[0] + bx[2], t = py + (s8)bx[1], b = py + (s8)bx[1] + bx[3];
        if (SK.right) {
            s32 m = -r;
            r = -l;
            l = m;
        }
#ifdef SOULS_MUT_SK_BACK        /* the soma-souls-sk check's breakage: its box behind him */
        { s32 m = -r; r = -l; l = m; }
#endif
        sc_blue_box((px + l) << 2, (px + r) << 2, t << 2, b << 2, SK_BASE, SK_COOL);
        SK.boxes++;
    }
}

/* ---- The dive kick (Kicker Skeleton, ability soul 3; m8-soma-souls.md 10) ----
 * Aria (sub_08017D90 its start, sub_08018020 its motion, sub_08017F94 its hit; read; tools/spikes/soma-souls/
 * dive_kick.py measured it in the castle): with ability soul 3 owned and switched on, in the air, DOWN held and the
 * jump key newly pressed: state 7, +0x70 = 2 (attack kind 2: STR x 8 / 16, sub_08021530 with the table at 0x080E1320),
 * vertical speed 4.875 px a frame and its second acceleration 0.125 (his ordinary fall from there: 5.102, 5.266 ...,
 * +0.164 a frame, measured to 6.578 with no cap seen); a direction held: 4 px a frame that way (and he faces it), else
 * his sideways speed slides to 0 by 0.25 a frame; animation 38 when that speed is over 1 px a frame, else 39; his kick
 * box (measured, the frame's): 38 [6, -8, 20, 16], 39 [-6, -4, 12, 16] about his feet (x, y, w, h facing right). Its
 * hit on an enemy (flags 0x80000 set on frame N): on N + 1 he still moves by the kick's speed, then the rebound: speed
 * -3.5 (-3.273 once that frame's gravity is in), second acceleration -0.125, the jump's song 0xB9, his ordinary state
 * (a direction held gives his air walk, 1.5, from N + 2). Landing, Aria's hard landing (state 4): animation 19 for 28
 * frames, then 10 for 6, the sideways speed slowing 0.1875 a frame: soma.c's knockback landing, without its hit's
 * invincibility (KK 5). Aria starts the kick only after a double jump (its flag bit 2: the double jump and Zombie
 * Officer's recovery set it, landing and the Hippogryph clear it; DOWN + A after a plain jump does nothing there,
 * measured), and so does the station (the lead, 2026-11-19, asked: "Only after double jump"; again 2026-11-21): before
 * it DOWN + A is the air slide before a one-tile opening (soma.c, round 6's batch), else the double jump; the station's
 * rebound allows the kick again at once (round 6's second small batch, a Reading). The station: its box through combat.c sc_kick_box (every
 * sprite a weapon of Samus's hurts, kind 2's worth; a sprite met once a kick); since round 5 the beam blocks its box
 * covers break and he rebounds off each (dk_blocks below; the lead: "Beam blocks only"). */
struct Dk {                 /* at 0x030065D8 (struct O2 +0x18) */
    u32 mask;               /* +0 the sprites this kick has met */
    u8 on;                  /* +4 kicking */
    u8 bounced;             /* +5 after a rebound, to the landing: no jump cut (Aria's flag bit 3, measured: the rise
                             * went on with A let go). +4 and +5 are read as one halfword by soma.c and soma_gfx.c */
    u8 free;                /* +6 no direction was held at its start: the sideways speed slides to 0 */
    u8 kicks;               /* +7 kicks begun (diagnostic) */
    u8 rebounds;            /* +8 */
    u8 lands;               /* +9 */
    u8 bounce;              /* +A it met a sprite last frame: the rebound comes at the end of this one */
    u8 may;                 /* +B Aria's flag bit 2: a double jump (or Zombie Officer's recovery) this flight; soma.c
                             * sets and clears it (the lead, 2026-11-19: "Only after double jump") */
};
#define DK (*(volatile struct Dk *)0x030065D8)
#define SS ((volatile u8 *)0x03006000)                   /* soma.c struct SomaState */
#define SS_GROUNDED (SS[2])
#define SS_KNOCK (SS[3])
#define SS_VX (*(volatile s32 *)0x0300600C)
#define SS_VY (*(volatile s32 *)0x03006010)
#define SS_ABIL (SS[0x22])
#define SS_MOVE (SS[0x23])
#define SS_DJ (SS[0x25])
#define SS_RIDE (SS[0x26])
#define SS_KK (SS[0x3E])
#define SS_MVA (*(volatile s16 *)0x03006174)             /* soma.c struct Moves +0x34: Aria's second acceleration */
#define LAD_KIND (*(volatile u8 *)0x030061E0)
#define BAT_PHASE (*(volatile u8 *)0x03006380)
#define DK_VY 4992                                       /* 4.875 px a frame, soma.c's units (1/1024 px) */
#define DK_AY 128                                        /* 0.125 */
#define DK_VX 4096                                       /* 4 */
#define DK_SLOW 256                                      /* 0.25 a frame */
#define DK_FAST 1024                                     /* animation 38 over 1 px a frame */
#define DK_BOUNCE_VY (-3584 + 232)                       /* -3.5, and that frame's gravity (soma.c GRAVITY) */
#define DK_BOUNCE_AY (-128)                              /* -0.125 */
#define DK_LAND 34                                       /* 28 + 6 (numbers.h SOMA_KNOCK_LAND_FRAMES + RISE) */
/* Round 6's playtest batch (lane E, m8-soma-engine-r6.md 9; the lead, 2026-11-21: "there should be no hard fall when
 * dive-kicking from low-height"). Aria, measured (tools/spikes/soma-mode/dive_land.py, 00-00, kicks of 3 to 12 frames
 * after a double jump): a kick of 9 frames or more lands hard (state 4: animation 19, then 10), one of 8 or fewer lands
 * as any landing (state 0, 13); on the frame before the landing its speed is 6.4141 px a frame at 9 frames and 6.25 at
 * 8. The station's kick has Aria's speeds from the press frame (5224, 5392 ... in 1/1024 px) and meets the floor on the
 * same count of frames, its speed then the frame's own (one step past the frame before's, which is what Aria's shows):
 * 6568 (6.4141 px) at 8 frames, 6736 at 9 (measured, soma-souls-dk L). So: a landing faster than 6568 is hard (soma.c
 * keeps the speed he met the floor with), i.e. a kick of 9 frames or more, as Aria. */
#define DK_HARD_VY 6568                                  /* 6.4141 px a frame, 1/1024 px */
#define LAND_VY (*(volatile s32 *)0x03006E80)            /* soma.c struct E6 +0: the speed of his last landing */
#define KK_KICK_LAND 5
#define KEY_DIR_RIGHT 0x10
#define KEY_DIR_LEFT 0x20
extern u32 sc_kick_box(s32 l, s32 r, s32 t, s32 b, volatile u32 *mask);     /* combat.c, lane O2 hook */
extern void soma_snd(u32 ev);

void souls_attack_met(void);                              /* round 5 (section 15), below */
static void souls_o2_mode(void);                         /* round 5 (section 18), below */
#define DK_GUARD 2                                       /* struct Dk +4 while Final Guard guards */
#define DK_HOLD 3                                        /* and while Medusa Head holds him in mid-air */
#define DK_POSE 4                                        /* round 6: a blue soul holds his pose (blues.c: Sky Fish) */
#define SOUL_POSE (*(volatile u8 *)0x03006EE0)           /* round 6 (blues.c): Aria's player animation + 1 it shows */
u32 souls_dk_on(void) { return DK.on; }
u32 souls_dk_bounced(void) { return DK.bounced; }

/* Round 5 (m8-soma-souls.md 10.1; the lead, 2026-11-19: the kick "breaks blocks but bounces, like candles in aria", then
 * "Beam blocks only"). Aria, measured (tools/spikes/soma-souls/candle_kick.py, the candle of 00-03): the kick meets the
 * candle on frame N (flags 0x80000, the candle's breaking state from that frame), still moves down by the kick's speed on
 * N + 1 and then rebounds as off an enemy (-3.273, second acceleration -0.125, flags & ~5 | 8): the same rebound. The
 * station: each beam block (a shot block of any kind, mf ClipBehavior 16-21 and 27-31) its box covers goes to Fusion's
 * ClipdataProcess with the beam's action, as his swing's blade does (soma.c swing_clip); a cell that changed broke, and
 * the rebound follows as off a sprite. No other block kind is passed: bomb, missile, Power Bomb, speed, Screw Attack and
 * crumble blocks are floor to him. */
extern volatile u8 sa_gBackgroundsData[];
extern volatile u8 sa_gTilemapAndClipPointers[];
extern volatile u8 sa_gCurrentClipdataAffectingAction;
extern u32 sa_ClipdataProcess(u16 y, u16 x);
#define DK_BLOCKS (*(volatile u8 *)0x030065D6)           /* struct O2 +0x16: beam blocks the kick broke (diagnostic) */
#define CAA_BEAM 6

static u32 dk_beam_block(u32 c, const u16 *beh)
{
    u32 b;
    if (!c || (c & 0x8000))
        return 0;
    b = beh[c];
    return (b >= 16 && b <= 21) || (b >= 27 && b <= 31);
}

/* The beam blocks in l..r, t..b (whole pixels): 1 when one broke. */
static u32 dk_blocks(s32 l, s32 r, s32 t, s32 b)
{
    volatile u16 *clip = *(volatile u16 *volatile *)(sa_gBackgroundsData + 0x18);
    const u16 *beh = *(const u16 *volatile *)(sa_gTilemapAndClipPointers + 8);
    s32 cw = *(volatile u16 *)(sa_gBackgroundsData + 0x1C), ch = *(volatile u16 *)(sa_gBackgroundsData + 0x1E);
    s32 cx, cy, x0 = l >> 4, x1 = (r - 1) >> 4, y0 = t >> 4, y1 = (b - 1) >> 4;
    u32 broke = 0;
#ifdef SOULS_MUT_DK_NO_BLOCKS   /* the soma-souls-dk check's breakage: the kick breaks no block */
    return 0;
#endif
    for (cy = y0 < 0 ? 0 : y0; cy <= y1 && cy < ch; cy++)
        for (cx = x0 < 0 ? 0 : x0; cx <= x1 && cx < cw; cx++) {
            u32 c = clip[cy * cw + cx];
            s32 px = cx * 16 + 8, py = cy * 16 + 8;
#ifdef SOULS_MUT_DK_ANY_BLOCK   /* the soma-souls-dk check's breakage: he rebounds off any block his box covers */
            if (c && !(c & 0x8000) && beh[c] >= 16 && beh[c] <= 52) {
                broke = 1;
                continue;
            }
#endif
            if (!dk_beam_block(c, beh))
                continue;
            px = px < l ? l : px >= r ? r - 1 : px;
            py = py < t ? t : py >= b ? b - 1 : py;
            sa_gCurrentClipdataAffectingAction = CAA_BEAM;
            sa_ClipdataProcess((u16)(py << 2), (u16)(px << 2));
            broke = 1;                                   /* the beam's action breaks every shot block (mf block.c
                                                          * BlockCheckClipdataAction: destroy stays TRUE for them); a
                                                          * reforming one changes its cell from its broken-block entry */
            DK_BLOCKS++;
        }
    sa_gCurrentClipdataAffectingAction = 0;
    return broke;
}

/* soma.c, DOWN + A newly pressed in the air (before the air slide and the double jump): 1 when the kick begins. in: the
 * keys held; dir: Fusion's direction word (his facing), set when a direction is held. */
u32 souls_dk_try(u32 in, volatile u16 *dir)
{
#ifdef SOULS_MUT_DK_NONE        /* the soma-souls-dk check's breakage: no dive kick (DOWN + A is the air slide again) */
    return 0;
#endif
    if (!(SS_ABIL & 8) || DK.on)
        return 0;
#ifndef SOULS_MUT_DK_ANY_AIR    /* the soma-souls-dk check's breakage: any DOWN + A in the air kicks (a single jump too) */
    /* The kick waits for a double jump (Aria's flag bit 2; the lead, 2026-11-19, "Only after double jump"), or comes
     * straight after a rebound (below, at the rebound). Round 6's second small batch (the lead, 2026-11-21: "Dive kick:
     * Only a double jump after a rebound, no dive kick on a single jump"; m8-soma-engine-r6.md 16): the batch's
     * Reading that it no longer waited was rejected. On a single jump DOWN+A is the air slide before a one-tile opening
     * (soma.c), else A: the double jump, as Aria (measured: DOWN+A on a single jump with Malphas and Kicker is the double
     * jump, -3.898 and animation 20, tools/spikes/soma-mode/dive_land.py). */
    if (!DK.may)
        return 0;
#endif
    DK.on = 1;
    DK.bounce = 0;
    DK.bounced = 0;
    DK.mask = 0;
    DK.kicks++;
    SS_MOVE = 0;
    SS_VY = DK_VY;
    SS_MVA = DK_AY;
    DK.free = 0;
    if (in & KEY_DIR_RIGHT) {
        SS_VX = DK_VX;
        *dir = KEY_DIR_RIGHT;
    } else if (in & KEY_DIR_LEFT) {
        SS_VX = -DK_VX;
        *dir = KEY_DIR_LEFT;
    } else {
        DK.free = 1;
    }
    return 1;
}

/* soma.c, each frame of the kick in place of his air control: no control; with no direction at its start his sideways
 * speed slides to 0. */
void souls_dk_frame(void)
{
    s32 v = SS_VX;
    if (DK.on >= DK_GUARD) {
        souls_o2_mode();                                 /* round 5: Final Guard, Medusa Head (section 18) */
        return;
    }
    if (DK.free)
        SS_VX = v > DK_SLOW ? v - DK_SLOW : v < -DK_SLOW ? v + DK_SLOW : 0;
}

/* soma.c, after his move each frame (x, y his whole pixel, feet; right: facing right): the landing, the rebound of the
 * frame after a meeting, else the kick's box to the sprites. Ends the kick when anything else took him. */
void souls_dk_after(s32 x, s32 y, u32 right)
{
    s32 bx, by, bw, bh, l, r;
    u32 got;
    if (SS_KNOCK && SS_KK == KK_KICK_LAND)
        SS_VX = SS_VX > 192 ? SS_VX - 192 : SS_VX < -192 ? SS_VX + 192 : 0;    /* numbers.h SOMA_KNOCK_LAND_DEC */
    if (SS_GROUNDED || SS_KNOCK || SS_RIDE || LAD_KIND)
        DK.bounced = 0;
    if (!DK.on)
        return;
    if (DK.on >= DK_GUARD) {
        if (SS_KNOCK)
            souls_o2_mode();                             /* a hit ends them (the chain's kick branch does not run) */
        return;
    }
    if (SS_KNOCK || SS_RIDE || LAD_KIND || BAT_PHASE) {
        DK.on = 0;                                       /* a hit, a ride, a ladder, the bat: the kick is over */
        return;
    }
    if (!DK.bounce) {
        /* round 5: the beam blocks its box covers, before the landing (a block it lands on breaks under him) */
        if (SS_VX > DK_FAST || SS_VX < -DK_FAST) {
            bx = 6;
            by = -8;
            bw = 20;
        } else {
            bx = -6;
            by = -4;
            bw = 12;
        }
        l = right ? bx : -(bx + bw);
        if (dk_blocks(x + l, x + l + bw, y + by, y + by + 16)) {
            DK.bounce = 1;                               /* the rebound at the end of the next frame, as off a sprite */
            souls_attack_met();                          /* (Aria's candle sets the same flag: measured, section 10.1) */
            return;
        }
    }
    if (SS_GROUNDED) {
        DK.on = 0;
        DK.lands++;
#ifndef SOULS_MUT_DK_HARD_ALWAYS    /* the soma-souls-dk check's breakage: every kick lands hard, as before */
        if (LAND_VY <= DK_HARD_VY)
            return;                                      /* round 6's batch: a low kick lands as any landing (above) */
#endif
        SS_KNOCK = DK_LAND;
        SS_KK = KK_KICK_LAND;
        SS_VX = SS_VX > 192 ? SS_VX - 192 : SS_VX < -192 ? SS_VX + 192 : 0;
        return;
    }
    if (DK.bounce) {
#ifndef SOULS_MUT_DK_NO_BOUNCE  /* the soma-souls-dk check's breakage: the kick goes through what it meets */
        DK.on = 0;
        DK.bounce = 0;
        DK.rebounds++;
        DK.bounced = 1;
#ifdef SOULS_MUT_DK_DOUBLE_ONLY /* the soma-souls-dk check's breakage: Aria's rebound (flags & ~5), as before the batch */
        DK.may = 0;
#else
        DK.may = 1;                                      /* round 6's batch (m8-soma-engine-r6.md 16): **Reading** of
                                                          * the lead's "Only a double jump after a rebound" (the
                                                          * coordinating session's): the kick again straight after a
                                                          * rebound (Aria clears it: flags & ~5) */
#endif
#ifndef SOULS_MUT_DK_NO_REFRESH /* the soma-souls-dk check's breakage: the rebound keeps the double jump spent */
        SS_DJ = 0;                                       /* and the double jump comes back (measured: A after it is a
                                                          * double jump, and DOWN + A after that kicks again) */
#endif
        SS_VY = DK_BOUNCE_VY;
        SS_MVA = DK_BOUNCE_AY;
        soma_snd(1);                                     /* his jump's sound: Aria's 0xB9 */
        return;
#endif
    }
    if (SS_VX > DK_FAST || SS_VX < -DK_FAST) {
        bx = 6;
        by = -8;
        bw = 20;
        bh = 16;
    } else {
        bx = -6;
        by = -4;
        bw = 12;
        bh = 16;
    }
    l = right ? bx : -(bx + bw);
    r = l + bw;
    got = sc_kick_box((x + l) << 2, (x + r) << 2, (y + by) << 2, (y + by + bh) << 2, &DK.mask);
    if (got) {
        DK.bounce = 1;
        souls_attack_met();                              /* round 5: Succubus (Aria's kick sets the same flag) */
    }
}

/* ---- Kind 4 (m8-soma-souls.md 11): yellow souls that give back HP or MP, and Basilisk ----
 * Aria (read, and measured with tools/spikes/soma-souls/o2_hits.py: the zombie of 00-03, his MP set to 20 first):
 *  - Arc Demon (the flag routine's bit 0x80000, sub_08021654: sub_08022028(damage x 2)): a hit's HP cost x 2 as MP
 *    (measured: a hit of 7, MP 22 to 36, and again 37 to 51 on the next).
 *  - Wooden Golem (SkillWoodenGolemUse 0x080322E8): its entity counts frames (+0x0D) and gives 1 MP every 32nd
 *    (measured: MP every 32 frames beside Aria's own 1 every 64).
 *  - Giant Worm (SkillGiantWormUse 0x080320D8): while his HP is under his maximum, his sideways speed 0 and none of
 *    his flags 0x360 (attacks, the bat), it counts frames (+0x0D, kept between) and on the 61st gives 5 HP (sub_08021FEC,
 *    capped; measured: 306 to 311 on the 61st counted frame, then every 61 to 320).
 *  - Basilisk (SkillBasiliskUse 0x08032154): DEF + DEF / 4 and ATK - ATK / 2 on top of his figures (measured in
 *    section 4: ATK 15 to 8, DEF 11 to 13).
 * Nothing names a soul: each is its record's routine or bit. */
extern void soma_a_yellow_worm_use(void);                /* cvaos SkillGiantWormUse */
extern void soma_a_yellow_wood_use(void);                /* cvaos SkillWoodenGolemUse */
extern void soma_a_yellow_basilisk_use(void);            /* cvaos SkillBasiliskUse */
extern void soma_a_yellow_lubicant_use(void);            /* cvaos SkillLubicantUse (section 13) */
extern void soma_a_yellow_headhunter_use(void);          /* cvaos SkillHeadhunterUse (section 13) */
#define YF_ARC_DEMON 0x00080000u
#define Y4K (*(volatile u8 *)0x030065E4)                 /* struct O2 +0x24: which of the two that soul is (1, 2), 0 */
#define Y4 ((volatile u8 *)0x030065E5)                   /* struct O2 +0x25: +0 Wooden Golem's count, +1 Giant Worm's,
                                                          * +2 the yellow soul they count for, +3 their gifts */
#define SH_MAXHP (*(volatile u16 *)0x03006128)
#define SH_MAXMP (*(volatile u16 *)0x0300612A)
#define S_HP (*(volatile u16 *)0x03006030)
#define BOX_HP ((volatile u8 *)0x03006130)                /* hud.c's mailbox: +2 HP, +4 MP */
#define WORM_HEAL 5
#define WORM_WAIT 60                                     /* healed on the count's 61st frame */
#define WOOD_EVERY 32

static u32 yellow_is(void (*fn)(void))
{
    u32 e = YELLOW_EQUIPPED;
    if (e == 0 || e > YELLOW_SOULS)
        return 0;
    return (rd32(soma_a_yellow_souls + e * 12) | 1) == ((u32)fn | 1);
}

/* Round 6's playtest batch, lane O2 (m8-soma-souls.md 51.5; the lead: "Headhunter and Lubicant don't modify stats
 * yet?"): section 13 gave their STR and CON to his swing and DEF; his menu's figures and his INT (the souls' worth) left
 * them out. Aria's rules (SkillLubicantUse 0x08032360, SkillHeadhunterUse 0x080323DC, read in section 13): Lubicant
 * STR + STR x m / f, CON + (CON x m / f) >> 3, INT + INT x m / f (m his missing HP, f his maximum); Headhunter
 * + min(souls collected / 16, 32) + 1 on STR, CON and INT. */
#define YF_INT (*(volatile u8 *)0x03006EE7)              /* the yellow stat soul's INT (souls_bal) */
#define SOULS_INT_LAST (*(volatile u8 *)0x03006EE8)      /* the INT the souls' worth last used (diagnostic) */
static u32 yellow_kind_is(u32 e, void (*fn)(void))
{
    if (e == 0 || e > YELLOW_SOULS)
        return 0;
    return (rd32(soma_a_yellow_souls + e * 12) | 1) == ((u32)fn | 1);
}

/* amenu.c figures: yellow soul e's Lubicant or Headhunter change to st[0] STR, st[1] CON, st[2] INT. */
void souls_yellow_more(u32 e, s32 *st)
{
#ifdef SOULS_MUT_Y6_MENU        /* the soma-souls-yellow check's breakage: the menu leaves them out, as before */
    return;
#endif
    if (yellow_kind_is(e, soma_a_yellow_lubicant_use)) {
        st[0] += (s32)lubicant((u32)(st[0] < 0 ? 0 : st[0]));
        st[1] += (s32)(lubicant((u32)(st[1] < 0 ? 0 : st[1])) >> 3);
        st[2] += (s32)lubicant((u32)(st[2] < 0 ? 0 : st[2]));
    } else if (yellow_kind_is(e, soma_a_yellow_headhunter_use)) {
        u32 n = headhunter();
        st[0] += (s32)n;
        st[1] += (s32)n;
        st[2] += (s32)n;
    }
}

/* combat.c blue_worth and red_worth: his INT with the yellow soul's (Aria's currentStats[2]). */
u32 souls_int(u32 intl)
{
    u32 k = YF[0];
#ifndef SOULS_MUT_Y6_INT        /* the soma-souls-yellow check's breakage: the souls' worth without it, as before */
    if (k == YK_STAT)
        intl += YF_INT;
    else if (k == YK_LUBICANT)
        intl += lubicant(intl);
    else if (k == YK_HEADHUNTER)
        intl += headhunter();
#endif
    SOULS_INT_LAST = (u8)intl;
    return intl;
}


static void give_mp(u32 n)
{
    u32 max = SH_MAXMP ? SH_MAXMP : 120, mp = S_MP + n;
    S_MP = (u16)(mp > max ? max : mp);
    BOX_HP[4] = (u8)S_MP;
    BOX_HP[5] = (u8)(S_MP >> 8);
}

/* life.c soma_take_damage (lane O2 hook): a hit cost him `cost` HP and left him alive. */
void souls_hurt(u32 cost)
{
#ifdef SOULS_MUT_Y4_NONE
    return;
#endif
    if (cost && (souls_yellow_flags() & YF_ARC_DEMON)) {
        give_mp(cost * 2);
        Y4[3]++;
    }
}

/* combat.c sc_bal (lane O2 hook, the end; an arrival, his menu, a level): his CON with what he wears, the souls he has
 * collected (his record's totalNbrSoulsCollected, player block +8), and the yellow soul's figures (YF, above). */
static void souls_yellow_resolved(void);
static void souls_flags_resolved(void);
void souls_bal(s32 con, u32 souls)
{
    u32 e = YELLOW_EQUIPPED, k = 0;
    YF_CON = (u16)(con < 0 ? 0 : con);
    YF_SOULS = (u16)souls;
    YF[1] = (u8)souls_yellow_stat(e, STAT_STR);
    YF[2] = (u8)souls_yellow_stat(e, STAT_CON);
    YF_INT = (u8)souls_yellow_stat(e, 2);                /* round 6's batch (51.5): its INT for the souls' worth */
    if (YF[1] || YF[2] || YF_INT)
        k = YK_STAT;
#ifndef SOULS_MUT_Y4_NONE       /* the soma-souls-yellow check's breakage: Basilisk does nothing (with the other three) */
    else if (yellow_is(soma_a_yellow_basilisk_use))
        k = YK_BASILISK;
#endif
#ifndef SOULS_MUT_Y5_NONE       /* the soma-souls-yellow check's second breakage: Lubicant and Headhunter do nothing */
    else if (yellow_is(soma_a_yellow_lubicant_use))
        k = YK_LUBICANT;
    else if (yellow_is(soma_a_yellow_headhunter_use))
        k = YK_HEADHUNTER;
#endif
    YF[0] = (u8)k;
    souls_yellow_resolved();
    souls_flags_resolved();                              /* round 5 (section 15): the flag souls' bits */
}

/* souls_bal: which of Wooden Golem and Giant Worm the yellow soul is; a new soul counts from 0, as Aria makes the soul's
 * entity anew. */
static void souls_yellow_resolved(void)
{
    u32 e = YELLOW_EQUIPPED;
#ifdef SOULS_MUT_Y4_NONE
    Y4K = 0;
    return;
#endif
    if (Y4[2] != e) {
        Y4[2] = (u8)e;
        Y4[0] = 0;
        Y4[1] = 0;
    }
    Y4K = (u8)(yellow_is(soma_a_yellow_wood_use) ? 1 : yellow_is(soma_a_yellow_worm_use) ? 2 : 0);
}

/* combat.c sc_mp_regen (lane O2 hook): Wooden Golem's MP and Giant Worm's HP. combat.c calls it only while Y4K says the
 * yellow soul is one of these two: an ordinary frame costs one byte test (section 12). */
void souls_regen(void)
{
#ifdef SOULS_MUT_Y4_NONE
    return;
#endif
    if (Y4K == 1) {
        if ((++Y4[0] & (WOOD_EVERY - 1)) == 0) {
            give_mp(1);
            Y4[3]++;
        }
    } else if (Y4K == 2) {
        u32 max = SH_MAXHP ? SH_MAXHP : 320;
        if (S_HP < max && SS_VX == 0 && !BAT_PHASE && !sc_swing_clock() && ++Y4[1] > WORM_WAIT) {
            u32 hp = S_HP + WORM_HEAL;
            Y4[1] = 0;
            S_HP = (u16)(hp > max ? max : hp);
            BOX_HP[2] = (u8)S_HP;
            BOX_HP[3] = (u8)(S_HP >> 8);
            Y4[3]++;
        }
    }
}

/* ==== Lane O2, round 5 (docs/design/m8-soma-souls.md 15): the other flag yellows ====
 * The flag routine's souls not built in round 4 (section 1's table; each bit read where Aria tests it):
 *  - Succubus (0x10000; the player's frame, 0x0801CF04, read): his entity's "attack met" flag (0x80000: his weapon or
 *    his kick met an enemy on the frame before) gives 5 HP (sub_08021FEC(5), capped at his maximum). Measured
 *    (tools/spikes/soma-souls/yellow_plan.py, the zombie of 00-00): the swing's hit on frame N sets the flag, HP 100 to
 *    105 on N + 1, and again for the next swing's hit; with no soul the flag is set and HP stays.
 *  - Flesh Golem (0x100000; the item use, sub_0804B36C, read): a harmful food (an item of type 3: the rotting beef and
 *    the old milk) restores its amount instead (amenu.c item_use, lane M's, built from Aria's rule; since round 5 it
 *    reads the equipped soul's bit here, not his record's saved flags word, which only Aria updates).
 *  - Dead Warrior (0x800000; the attack state, 0x0801C494, read): UP held and B newly pressed during a swing on the
 *    ground (none of his flags 0x540: the air, a throw, a crouch) throws his red soul at once (sub_08019478, the red
 *    soul's use, which refuses as ever for lack of MP). Measured (yellow_plan.py): UP+B on a swing's 9th frame: state
 *    2 (the throw), animation 22, the weapon gone, MP 80 to 68, on that frame; with no soul the swing goes on.
 *  - Erinys (0x2000000; the kill's experience, sub_080683BC 0x0806843E, read): the experience times 0x133 / 256.
 *  - Peeping Eye (0x1000000): below.
 * The bits are kept as a halfword (>> 16) where combat.c sc_bal hands the yellow soul's figures to souls_bal (an
 * arrival, his menu, a level), so a frame reads one halfword. */
#define YB (*(volatile u16 *)0x030065EC)                 /* struct O2 +0x2C: the flag soul's bits >> 16 */
#define YB_SUCCUBUS (0x00010000u >> 16)
#define YB_FLESH_GOLEM (0x00100000u >> 16)
#define YB_DEAD_WARRIOR (0x00800000u >> 16)
#define YB_PEEPING_EYE (0x01000000u >> 16)
#define YB_ERINYS (0x02000000u >> 16)
#define Y5 ((volatile u8 *)0x030065F2)                   /* struct O2 +0x32: +0 the frame's work (bit 0 Succubus's heal
                                                          * due, bit 1 Peeping Eye worn), +1 Succubus's heals, +2 Dead
                                                          * Warrior's throws, +3 Erinys's kills */
#define Y5_SUCC 1
#define Y5_PEEP 2
#define SUCC_HEAL 5

static void souls_flags_resolved(void)
{
    u32 b = souls_yellow_flags() >> 16;
#ifdef SOULS_MUT_Y6_NONE        /* the soma-souls-yflags check's breakage: the five flag souls do nothing */
    b &= ~(YB_SUCCUBUS | YB_FLESH_GOLEM | YB_DEAD_WARRIOR | YB_PEEPING_EYE | YB_ERINYS);
#endif
    YB = (u16)b;
    Y5[0] = (u8)((Y5[0] & Y5_SUCC) | ((b & YB_PEEPING_EYE) ? Y5_PEEP : 0));
}

u32 souls_flag_bits(void) { return (u32)YB << 16; }

/* hero.c soma_hero_kill: the kill's experience with Erinys. */
u32 souls_exp(u32 xp)
{
    if (YB & YB_ERINYS) {
        xp = xp * 0x133 >> 8;
        Y5[3]++;
    }
    return xp;
}

/* soma.c (his swing met a sprite this frame) and the dive kick: Succubus's heal comes on the next frame, as Aria's. */
void souls_attack_met(void)
{
    if (YB & YB_SUCCUBUS)
        Y5[0] |= Y5_SUCC;
}

static void souls_peep(void);
/* combat.c sc_tick (each frame's start, only while Y5[0] is set): Succubus's 5 HP; Peeping Eye's rows. */
void souls_succubus(void)
{
    u32 max = SH_MAXHP ? SH_MAXHP : 320, hp = S_HP;
    if (Y5[0] & Y5_PEEP)
        souls_peep();
    if (!(Y5[0] & Y5_SUCC))
        return;
    Y5[0] &= (u8)~Y5_SUCC;
    if (!hp)
        return;
    hp += SUCC_HEAL;
    S_HP = (u16)(hp > max ? max : hp);
    BOX_HP[2] = (u8)S_HP;
    BOX_HP[3] = (u8)(S_HP >> 8);
    Y5[1]++;
}

/* soma.c, the ground swing's lock with UP held and B newly pressed: Dead Warrior's throw. 1 when the red soul was thrown
 * (the swing is over: combat.c's attack state is the throw's now). */
u32 souls_dead_warrior(void)
{
    extern u32 sc_dw_throw(void);
    if (!(YB & YB_DEAD_WARRIOR) || !sc_dw_throw())
        return 0;
    Y5[2]++;
    return 1;
}

/* Peeping Eye (0x1000000; Aria's breakable wall objects, Object08Update and Object09Update, test it through
 * sub_08021E38: while it is set each wall makes a sparkle at its place every 16 frames, read). The station's breakable
 * walls are its blocks; while the soul is worn each room's blocks are drawn as their kind with Fusion's own block
 * graphics (the common tilemap Fusion draws a revealed or reforming block with: mf BgClipSetBg1BlockValueCommon, vanilla
 * 0x0806C6E4, the same bytes on the MARS bases), from the room's first frame, a few rows a frame. Only BG1 changes: the
 * blocks' clipdata, and so what breaks them, are Fusion's as before. The single blocks of every kind (shot, missile,
 * bomb, Power Bomb, speed booster, Screw Attack, crumble: mf ClipBehavior 16, 21-27, 32-35); the 2 x 2 shot blocks
 * (17-20, 28-31) keep their own drawing (the common tilemap has no 2 x 2 block), and tanks are not walls. */
extern void sa_BgClipSetBg1BlockValueCommon(u16 value, u16 y, u16 x);
#define PEEP ((volatile u8 *)0x030065F6)                 /* struct O2 +0x36: +0 area, +1 room scanned, +2 the next row
                                                          * (0xFF done), +3 unused, +4 u16 cells redrawn */
#define PEEP_ROWS 4
#define TILEMAP_FLAG 0x8000
/* mf ClipBehavior 16..35 to the common tilemap entry of its kind (mf ClipdataTilemap: 5 bomb, 6 missile never-reform,
 * 7 Power Bomb, 8 speed no-reform, 9 speed reform, 10 Screw Attack, 11 crumble, 12 shot, 13 missile no-reform); 0 none */
static const u8 PEEP_TILE[20] = {12, 0, 0, 0, 0, 12, 6, 5, 5, 7, 13, 12, 0, 0, 0, 0, 8, 9, 10, 11};

static void souls_peep(void)
{
    volatile u8 *bg = sa_gBackgroundsData;
    const u16 *clip = *(const u16 *volatile *)(bg + 0x18);
    const u16 *beh = *(const u16 *volatile *)(sa_gTilemapAndClipPointers + 8);
    volatile u16 *bg1 = *(volatile u16 *volatile *)(bg + 8);
    u32 cw = *(volatile u16 *)(bg + 0x1C), ch = *(volatile u16 *)(bg + 0x1E), w1 = *(volatile u16 *)(bg + 0xC);
    u32 y, x, n;
    if (PEEP[0] != F_AREA || PEEP[1] != F_ROOM) {
        PEEP[0] = F_AREA;
        PEEP[1] = F_ROOM;
        PEEP[2] = 0;
    }
    if (PEEP[2] == 0xFF)
        return;
    for (n = 0, y = PEEP[2]; n < PEEP_ROWS && y < ch; n++, y++)
        for (x = 0; x < cw; x++) {
            u32 c = clip[y * cw + x], b, v;
            if (!c || (c & TILEMAP_FLAG))
                continue;
            b = beh[c];
            if (b < 16 || b > 35 || !PEEP_TILE[b - 16])
                continue;
            v = TILEMAP_FLAG | PEEP_TILE[b - 16];
            if (bg1[y * w1 + x] == v)
                continue;
            sa_BgClipSetBg1BlockValueCommon((u16)v, (u16)y, (u16)x);
            *(volatile u16 *)(PEEP + 4) += 1;
        }
    PEEP[2] = (u8)(y >= ch ? 0xFF : y);
}

/* ==== Lane O2, round 5 (m8-soma-souls.md 17): the blue souls held for a figure ====
 *  - Great Armor (blue 8, SkillGreatArmorUse 0x08031948, read): held (its record +5 = 1, +4 = 60: 1 MP a frame); each
 *    frame currentStats[its +8: 0, STR] x 0x133 / 256, then ATK again (sub_08021C44); its aura's sparkles (sub_08045CEC)
 *    every 8 frames, song 0x94 every 32 frames (and at random on the 16th). Measured (yellow_plan.py --blue 8): MP 80 to
 *    79 on the press frame and 1 a frame after; STR 10 to 11, ATK 15 to 16 while held, back at once when let go; with
 *    Skeleton Knight (STR + 4) STR 14 to 15, ATK 19 to 20: the multiplication is on his STR before the yellow soul's.
 *    The station: souls_swing_atk above (the swing's ATK, decided at its start). Its aura and song are not built.
 *  - Alura Une (blue 17, SkillAluraUneUse 0x0802E960, read): held, 1 MP a frame, only while his HP is under his maximum
 *    (at the maximum its entity deletes itself: measured, no MP taken); a flower 16 px before him and 26 px up grows in;
 *    its count (+0x0D) gives 10 HP (sub_08021FEC(10), capped) and song 0x140 when it passes 15, then starts again.
 *    Measured (--blue 17, HP 200): 210, 220, 230, 240 on the 17th, 34th, 51st and 68th frames from the press frame.
 *    The station: combat.c guard_step keeps it as Black Panther's held soul; here its count. Its flower is not drawn. */
#define AU_N (*(volatile u8 *)0x030065D7)                /* struct O2 +0x17: Alura Une's count (Aria's +0x0D) */
#define HOV (*(volatile u8 *)0x030065D4)                 /* +0x14: Medusa Head holds him (section 18) */
#define FG_BLOCKS (*(volatile u8 *)0x030065D5)           /* +0x15: hits Final Guard blocked (diagnostic) */
#define HOV_VY (*(volatile s16 *)0x030065FE)             /* +0x3E: his fall speed when it began, 0 if rising */
#define AU_ST (*(volatile u8 *)0x030065FC)               /* +0x3C: combat.c's G.starts when it came out */
#define AU_HEALS (*(volatile u8 *)0x030065FD)            /* +0x3D: its heals (diagnostic) */
#define SOUL_ALURA_UNE 17
#define AU_HEAL 10
#define AU_EVERY 15
extern void soma_snd_song(u32 id);

/* combat.c guard_step: a held blue soul Aria does not keep out now (Alura Une at his maximum HP; Final Guard off his
 * feet or busy; Medusa Head on the ground or busy: section 18). */
#define SOUL_FINAL_GUARD 7
#define SOUL_MEDUSA_HEAD 15
#define C_KIND (*(volatile u8 *)0x03006200)              /* combat.c struct Cmb +0: an attack state */
u32 souls_held_off(u32 blue)
{
    u32 max = SH_MAXHP ? SH_MAXHP : 320;
    if (blue == SOUL_ALURA_UNE)
        return S_HP >= max;
    if (blue != SOUL_FINAL_GUARD && blue != SOUL_MEDUSA_HEAD)
        return 0;                                        /* (Black Panther and Flying Armor: combat.c's own rules) */
    if (SS_KNOCK || SS_RIDE || LAD_KIND || BAT_PHASE)
        return 1;
    if (blue == SOUL_FINAL_GUARD)                        /* Aria: his flags & 0x1001A2 == 0x100000 (read) */
        return !SS_GROUNDED || SS_MOVE != 0 || C_KIND;
    return SS_GROUNDED || DK.on == 1;                    /* Medusa Head; Aria: his flags & 0x01008082 == 2 (read) */
}

/* combat.c guard_step: one frame of a held blue soul of this lane's (Great Armor's work is in souls_swing_atk). */
void souls_held_step(u32 blue)
{
    u32 max = SH_MAXHP ? SH_MAXHP : 320, hp;
#ifdef SOULS_MUT_B17_NONE       /* the soma-souls-blue check's breakage: Alura Une does nothing */
    return;
#endif
    if (blue == SOUL_FINAL_GUARD) {
        SS_VX = 0;                                       /* Aria's 0x131B8 bits 0x820: no sideways speed from its start */
#ifndef SOULS_MUT_B18_NONE
        DK.on = DK_GUARD;                                /* soma.c's kick branch: no control (section 18) */
#endif
        return;
    }
    if (blue == SOUL_MEDUSA_HEAD) {
#ifndef SOULS_MUT_B18_NONE
        if (!HOV) {
            s32 v = SS_VY;
            HOV = 1;
            HOV_VY = (s16)(v < 0 ? 0 : v > 0x7FFF ? 0x7FFF : v);
        }
        SS_VX = 0;                                       /* still from the press frame (Aria: speed 0 that frame, */
        SS_VY = -(0x3A00 >> 6);                          /* sideways 0 from the next): soma.c's fall step leaves 0 */
        SS_MVA = 0;
        DK.on = DK_HOLD;
#endif
        return;
    }
    if (blue == 8) {                                     /* Great Armor */
        extern void blues_ga_frame(void);
        blues_ga_frame();                               /* round 5 (blues.c, m8-soma-souls.md 26): its song */
        return;
    }
    if (blue != SOUL_ALURA_UNE)
        return;
    {
        extern void blues_au_frame(void);
        blues_au_frame();                               /* round 6's playtest batch (blues.c): its flower */
    }
    if (AU_ST != G_STARTS) {
        AU_ST = G_STARTS;
        AU_N = 0;
    }
    if (AU_N++ <= AU_EVERY)
        return;
    AU_N = 0;
    hp = S_HP + AU_HEAL;
    S_HP = (u16)(hp > max ? max : hp);
    BOX_HP[2] = (u8)S_HP;
    BOX_HP[3] = (u8)(S_HP >> 8);
    {
        extern void blues_song(u32 id);
        blues_song(0x140);                              /* round 5: on a group that plays it (m8-soma-souls.md 26) */
    }
    AU_HEALS++;
    if (S_HP >= max) {
        extern void blues_au_full(void);
        blues_au_full();                                /* round 5 (blues.c, m8-soma-souls.md 26): Aria's 0x1AC */
    }
}

/* ==== Lane O2, round 5 (m8-soma-souls.md 18): Final Guard and Medusa Head ====
 *  - Final Guard (blue 7, SkillFinalGuardUse 0x0802FC5C, read): held (+4 = 60: 1 MP a frame), on his feet and not busy
 *    (his flags & 0x1001A2 == 0x100000): state 10, animation 53, song 0x1A7; while held the flags word's bit 0x2000,
 *    which the hurt routine (sub_08021654, code_080211F0.c 406) tests first: the hit costs nothing and has no flinch
 *    (song 0x13B and the guard's mark, sub_08042A7C(0, 0)). Measured (yellow_plan.py --blue 7, 00-00): R held on the
 *    ground: state 10, animation 53, 1 MP a frame, he stays where he stood, until his MP runs out. The station: combat.c
 *    guard_step holds it; soma.c gives him no control while it is out; soma_gfx.c draws animation 53; a hit while it is
 *    out (life.c, soma.c soma_set_pose) costs nothing, has no flinch and asks for Aria's song 0x13B. Reading: Fusion's
 *    invincibility timer is set to Iron Golem's 30 frames after a blocked hit, so that a sprite held on him is not a hit
 *    every frame (Aria's repeat of a blocked hit not measured).
 *  - Medusa Head (blue 15, SkillMedusaHeadUse 0x08030CC8, read): held (+4 = 10: 1 MP every 6 frames), in the air (his
 *    flags & 0x01008082 == 2): it keeps his fall speed (0 if he was rising) and from then sets his vertical speed and
 *    its second acceleration to 0 each frame, with the flag (0x131B8 bit 0x20) that stops his sideways speed; let go,
 *    or no longer in the air, his kept fall speed comes back with second acceleration 0x2800. Measured (--blue 15, a
 *    jump in 00-00): vertical speed 0 on the press frame, sideways 0 from the next, held still; MP every 6 frames from
 *    the 6th; let go: 0.320, 0.578, 0.742, 0.906 px a frame. The station: both mark struct Dk +4 (DK_GUARD, DK_HOLD),
 *    which soma.c's input chain (the kick's branch: no control), its frame end and soma_gfx.c already test each frame,
 *    so that an ordinary frame costs nothing more (three tests of their own tipped soma-boss-charge's bot: section 18).
 *    Reading: a hit ends Medusa Head's hold without giving back the kept speed (the knockback's own speed stands). */
#ifdef SOULS_MUT_B18_NONE       /* the soma-souls-blue check's breakage: Final Guard blocks nothing, Medusa Head holds nothing */
#define B18_OFF 1
#else
#define B18_OFF 0
#endif

/* Final Guard is guarding now. */
u32 souls_guarding(void)
{
    return !B18_OFF && G_ON == 1 && G_BLUE == SOUL_FINAL_GUARD;
}

/* life.c soma_take_damage: a hit while Final Guard guards costs nothing (Aria's song 0x13B). 1 when blocked. */
u32 souls_guard_hit(void)
{
    if (!souls_guarding())
        return 0;
    soma_snd_song(0x13B);
    FG_BLOCKS++;
    return 1;
}

/* souls_dk_frame and souls_dk_after (struct Dk +4 is 2 or 3): while held, he stays (Medusa Head: his speeds such that
 * soma.c's fall leaves him where he is: GRAVITY back off its first step, second acceleration 0); let go, Final Guard's
 * mark goes and Medusa Head's kept fall speed comes back with second acceleration 0x2800 (not after a hit: the
 * knockback's own speed stands). */
static void souls_o2_mode(void)
{
    u32 want = DK.on == DK_GUARD ? SOUL_FINAL_GUARD : SOUL_MEDUSA_HEAD;
    if (DK.on == DK_POSE) {
        /* Lane O2, round 6 (m8-soma-souls.md 50.3): the blue soul that holds his pose (blues.c) ends it; a hit ends it
         * at once (Aria: his flags & 0x1A2 end Sky Fish's prayer), and the soul sees it ended */
        if (SOUL_POSE && !SS_KNOCK)
            return;
        DK.on = 0;
        SOUL_POSE = 0;
        return;
    }
    if (DK.on == DK_GUARD && G_BLUE == 10)
        want = 10;                                       /* round 5: Bone Pillar takes the same pose (blues.c) */
    if (G_ON == 1 && G_BLUE == want && !SS_KNOCK) {
        SS_VX = 0;
        if (want == SOUL_MEDUSA_HEAD) {
            SS_VY = -(0x3A00 >> 6);                      /* soma.c GRAVITY: his speed after the fall's step is 0 */
            SS_MVA = 0;
        }
        return;
    }
    if (DK.on == DK_HOLD && !SS_KNOCK) {
        SS_VY = HOV_VY;
        SS_MVA = 0x2800 >> 6;                           /* Aria's 0x2800, soma.c's units */
    }
    DK.on = 0;
    HOV = 0;
}
