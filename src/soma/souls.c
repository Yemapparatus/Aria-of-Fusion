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

/* combat.c weapon_worth (lane O hook; was soma.c swing_start before round 2's integration): the swing's ATK with the yellow soul's STR (Aria: ATK = STR + equipment). */
u32 souls_swing_atk(u32 atk)
{
    atk += yellow_stat(STAT_STR);
    return atk > 255 ? 255 : atk;
}

/* combat.c sc_def (lane O hook; was life.c soma_damage_in before round 2's integration): his DEF with the yellow soul's CON (Aria: DEF = CON / 2 + equipment). */
u32 souls_def(u32 def)
{
    return def + yellow_stat(STAT_CON) / 2;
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
u32 souls_red_kind(u32 soul)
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
    if (fn == ((u32)soma_a_red_merman_use | 1))
        return SO_MERMAN;
    return 0;
}

static const u8 *variant(u32 v) { return soma_a_thrower + 24 * v; }
static const u8 *gfx(u32 i, u32 which) { return (const u8 *)rd32(soma_a_soul_gfx + 12 * i + 4 * which) + 4; }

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
    } else if (kind == SO_MERMAN) {
        sp->x = hx + (sp->right ? PX(MER_FRONT) : -PX(MER_FRONT));    /* where the drops start */
        sp->y = hy - PX(MER_UP);
    } else {
        sp->x = hx + (sp->right ? PX(BONE_FRONT) : -PX(BONE_FRONT));
        sp->y = hy - PX(BONE_UP);
        sp->vy = (s32)rd32(variant(THROW_BONE) + 4) >> 6;   /* 16.16 px to 1/1024 */
    }
    sp->dx = sp->x;
    sp->dy = sp->y;
}

/* Blocks and hatches in the cells of a box (1/1024 px), as a missile treats them. */
static void missile_box(s32 l, s32 r, s32 t, s32 b)
{
    s32 bx, by, w = *(volatile u16 *)(sa_gBackgroundsData + 0x1C), h = *(volatile u16 *)(sa_gBackgroundsData + 0x1E);
    volatile u16 *clip = *(volatile u16 *volatile *)(sa_gBackgroundsData + 0x18);
#ifdef SOULS_MUT_RED_NO_BLOCKS  /* the soma-souls-red check's breakage: they break nothing */
    return;
#endif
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
    if (sp->on != souls_red_kind(*(volatile u8 *)0x03006205)) {    /* combat.c Cmb +5: the red soul changed */
        sp->on = 0;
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
    if (kind == SO_BONE)
        return (const u16 *)gfx(rd16(variant(THROW_BONE) + 0xC) & 0xFF, 1);
    if (kind == SO_BAT)
        return (const u16 *)gfx(BAT_GFX, 1);
    if (kind == SO_MERMAN)
        return (const u16 *)gfx(MER_GFX, 1);
    return 0;
}
