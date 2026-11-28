/* Lane SX, round R2 (docs/design/m14-sox.md): the SO-X ending, the lead's "larger idea" of 2026-11-21.
 *
 * This file holds:
 *  - a small soul-flight engine: up to 13 of Aria's souls (red, blue, yellow in turn) leaving a point one every 8
 *    frames and flying on Aria's homing rule (cvaos sub_08044AA4, sub_08044BB4; measured in Chaos's intro, m14-sox.md
 *    2) to a target, with their sparkles (particle kind 8) and, at the target, Aria's burst (animation 12) and song
 *    0xBC (in the steal his hurt voice 411 instead: batch 16). Everything is drawn from Aria's data in the image at
 *    run time (the common frame set 0x0820ED60, its sheet 0x081C15F4, Aria's OBJ rows 6-8), into the tiles and rows
 *    the act was granted (m14-sox.md 6);
 *  - the steal (5.1): the Ice Beam Core-X's AI entry (0xC2, patch sox-core-x) runs Fusion's BeamCoreX (it rests at
 *    Fusion's own place, the room's Core-X target's: the lead's answer 4, 2026-11-22; low enough to reach from the
 *    floor when he owns neither Malphas nor Hippogryph: the lead's answer 11, m14-sox.md 12.1), and when Fusion's own
 *    near test would make it flee (pose 0x37 to 0x38) it first holds him and takes his souls (pose SX_POSE_STEAL),
 *    then flees;
 *  - the lock (5.2): bit 1 of his record's status byte +8, set at the steal and cleared at the return; combat.c
 *    sc_resolve reads it (its red, blue and yellow souls as none while it is set).
 * The SO-X at the Omega (5.3, 5.4) is in mirror.c (soma_sox_omega), which draws its body as the mirror's; its burst
 * and the souls' return use this engine.
 *
 * RAM: struct Sox, EWRAM 0x02019E00-0x02019FBF (granted 2026-11-22, R2-ram.md; after struct Mir); the act in struct Mh
 * +0xE (IWRAM 0x03006C4E, the mirror's padding: cleared by Fusion's start-up, so a death or Continue ends any act). */
#include "numbers.h"

typedef unsigned char u8;
typedef unsigned short u16;
typedef signed short s16;
typedef signed char s8;
typedef int s32;
typedef unsigned u32;

/* ---- build defines (test images only) ----
 * SOX_MUT_NO_STEAL   the sox-steal check's breakage: the core flees at once, as Fusion's (no hold, no souls)
 * SOX_MUT_NO_LOCK    the steal sets no bit: his souls stay usable (sox-steal's lock step)
 * SOX_MUT_NO_RETURN  the souls fly back at the Omega but the bit stays: his souls stay taken (sox-omega)
 * SOX_MUT_REST_MOVED the low resting place whatever he owns (sox-reach, sox-rest B)
 * SOX_MUT_REST_NEVER_LOW  Fusion's own resting place whatever he owns (sox-rest A)
 * SOX_MUT_STEAL_SONG_OLD  the steal's souls end with the soul-gained song 0xBC, as before batch 16 (sox-steal)
 * SOX_MUT_STEAL_NO_ARRIVAL_VOICE  the steal's arrivals play nothing, as c0cd183 (sox-steal)
 * SOX_MUT_STEAL_NO_END_GROAN  no groan at the steal's end, as first built (sox-steal)
 * SOX_MUT_NO_DOLL    the return gives no Lightning Doll (sox-omega)
 * SOX_MUT_DOLL_ALWAYS  the return gives Lightning Doll even when he owns it (sox-omega-souls)
 * (mirror.c: SOX_MUT_OMEGA_OLD, Fusion's SA-X and its X for Soma too, as before; src/aria/doppel.c:
 * ARIA_MUT_SOX_NO_LOCK, no lock in the castle) */

#define SX_SOULS      8                     /* soul slots in flight at once (13 made, one every SX_GAP frames) */
#define SX_SPARKS     12
#define SX_BURSTS     4
#define SX_CELLS      16
#define SX_N          13                    /* the lead's question 7 (recommended): Chaos's intro's 13 */
#define SX_GAP        8                     /* Chaos's intro: one every 8 frames (its counter's step, read) */
#define SX_FIRST      8                     /* the first soul's frame: the cells are put over the frames before */
#define SX_LIFE       (200 + 64)            /* sub_08044BB4: +0x0D 200 down, then 0x40 more, then deleted */
#define SX_TIMEOUT    600
#define SX_ACT_STEAL  1                     /* struct Mh +0xE: the souls fly from him to the core */
#define SX_ACT_BODY   2                     /* mirror.c: the SO-X at the Omega */
#define SX_ACT_RETURN 3                     /* the souls fly from the SO-X back into him */
#define ANIM_SOUL     6
#define ANIM_BURST    12
#define PARTICLE_SPARK 8
#define SONG_ARRIVE   0xBC                  /* sub_08044BB4's song when a soul reaches its target (read) */
/* Lane M, batch 16 (the lead, 2026-11-27: "When the Mimic Core X steals Soma's souls, we hear the "good" sound effect
 * of Soma gaining a soul. Replace that with like a grunt or some negative sound"; m14-sox.md 15.2): in place of 0xBC,
 * his hurt voice: Aria's 411, the voice Aria plays one frame after an enemy's hit on him (measured in vanilla Aria,
 * m4-sound.md 4; sound.c SONG_VOICE_HURT). Then (the lead: "can you make it so the full groan plays at the end of the
 * soul steal? It kinda stutters currently"; m14-sox.md 15.8), and batch 17 ("I liked the stuttering grunt during the
 * soul steal, just leave the full grunt at the end"; m14-sox.md 16): each of the steal's arrivals plays 411, and when
 * the steal ends (sox_core_x) it plays once more, whole. The return keeps 0xBC at each arrival. */
#define SONG_STEAL    411
#define SX_MAGIC      0x584F5321u           /* "!SOX" */

struct SxSoul {             /* 24 bytes */
    s32 x, y;               /* +00 room pixels, 16.16 (Aria's +0x40, +0x44) */
    u16 spd;                /* +08 speed >> 4 (Aria's +0x20: 0x30000 to 0x80000) */
    u16 ang, turn;          /* +0A +0C Aria's +0x18, +0x1C */
    u16 age;                /* +0E frames flown */
    u8 on, var;             /* +10 1 flying; 0 red, 1 blue, 2 yellow */
    u8 d, out;              /* +12 Aria's +0x0D (a sparkle when even); it has been outside his box (the return) */
    s16 vx, vy;             /* +14 this frame's velocity, 1/256 px (the sparkles') */
};
struct SxSpark {            /* 10 bytes: closed form of Aria's step (x += v; v += a; v0 = -vs / 4, a = vs / 64) */
    s16 x0, y0;             /* where made, 1/4 px */
    s16 vx, vy;             /* the soul's velocity then, 1/256 px */
    u8 age, var;            /* var 0xFF: free */
};
struct SxBurst { u8 on, age; };
struct Sox {                /* at 0x02019E00, 0x1C0 bytes at most */
    u32 magic;              /* +00 SX_MAGIC while an act's souls are set up */
    u8 mode;                /* +04 1 to the core (the steal), 2 to him (the return) */
    u8 made, arrived, nCells;   /* +05 */
    u16 t;                  /* +08 frames since the engine began */
    u16 tile0;              /* +0A the act's tiles: 4 tile rows of 32 from here (2D mapping) */
    u8 rowA, rowB;          /* +0C the act's two OBJ rows: Aria's 7 and 6 (red, blue, the burst) in A, 8 (yellow) in B */
    u8 slot;                /* +0E the sprite slot of the core (the steal) or the SO-X (the return) */
    u8 prep;                /* +0F cells put so far */
    u32 rng;                /* +10 Aria's generator's rule, on our own seed */
    s32 sx, sy;             /* +14 +18 where the souls leave from (16.16 room px) */
    u16 sparks, bursts;     /* +1C counters for the checks */
    u16 timeouts, songs;    /* +20 */
    u16 steals, returns;    /* +24 */
    u8 oamMax, odd;         /* +28 most entries drawn in a frame; colour indices outside Aria's five (expected 0) */
    u8 held, dolls;         /* +2A frames he was held (to 255); +2B Lightning Dolls the return gave (batch 16) */
    u16 locks, unlocks;     /* +2C */
    u16 cell[SX_CELLS];     /* +30 the cells: sheet x / 8 | sheet y / 8 << 4 | big << 9 */
    struct SxSoul s[SX_SOULS];      /* +50 */
    struct SxSpark k[SX_SPARKS];    /* +110 */
    struct SxBurst b[SX_BURSTS];    /* +188 */
    u8 pad2[8];             /* +190 to +198 */
};
typedef char sox_fits[sizeof(struct Sox) <= 0x1C0 && __builtin_offsetof(struct Sox, s) == 0x50
                      && sizeof(struct SxSoul) == 24 && sizeof(struct SxSpark) == 10 ? 1 : -1];
#define SX (*(volatile struct Sox *)0x02019E00)

/* struct Mh (mirror.c, IWRAM 0x03006C40): +1 3 while an act runs (soma_gfx.c calls mirror_draw and mirror_transfer
 * while +1 is not 0; every other hook of the mirror's wants 1), +0xE the act (0 none). struct Mx (mirror.c, 0x03006FC0)
 * +0, +1: soma.c skips his update while +0 is set and mirror_slow_frame answers so (the stun: he stands frozen, as the
 * mirror's Chronomage freezes his every other frame), soma_gfx.c his animation's step while +1 is. */
#define MH_ON (*(volatile u8 *)0x03006C41)
#define MH_ACT (*(volatile u8 *)0x03006C4E)
#define MX_SLOW (*(volatile u8 *)0x03006FC0)
#define MX_SKIP (*(volatile u8 *)0x03006FC1)
#define MH_ON_ACT 3

/* ---- Fusion ---- */
extern volatile u8 sa_gCurrentSprite[];
extern volatile u8 sa_gSpriteData[];
extern volatile u8 sa_gSamusData[];
extern u16 sa_gOamData[];
extern volatile u16 sa_gBg1XPosition, sa_gBg1YPosition;
extern volatile u8 sa_gFrameCounter8Bit;
extern void sa_BeamCoreX(void);
#define CS sa_gCurrentSprite
#define CS16(o) (*(volatile u16 *)(sa_gCurrentSprite + (o)))
#define SPR(i) (sa_gSpriteData + (u32)(i) * 0x38)
#define HERO_X (*(volatile u16 *)(sa_gSamusData + 0x16))
#define HERO_Y (*(volatile u16 *)(sa_gSamusData + 0x18))
#define ST_EXISTS 1
#define ST_NOT_DRAWN 4
#define POSE_CORE_WAIT 0x37                 /* BeamCoreXWaitToFlee (the Ice Beam Core-X only) */
#define POSE_CORE_FLEE 0x38                 /* BeamCoreXFlee: 180 frames (work1), then MARS's flag and the doors */
#define SX_POSE_STEAL 0x39                  /* ours: BeamCoreX has no case for it, so Fusion leaves the sprite alone */
#define CORE_FLEE_FRAMES 180
/* The lead's answer 11 (2026-11-22, m14-sox.md 12.1): the core's resting place. Fusion's own is the room's Core-X
 * target's (1056, 896), 241 px above the floor: from the floor he reaches it only by a higher rise (sox-reach). When he
 * owns neither Malphas nor Hippogryph, the souls the logic counts for that climb (lane GF's hero_req, the Hi-Jump:
 * Malphas, Hippogryph or the Giant Bat, and the Giant Bat is a blue soul, taken), it rests low instead: 3 blocks less a
 * quarter above his feet on the floor, above the arena's middle (the first build's place), where his jump from the
 * floor meets Fusion's own near test. Judged on what his record owns (an owned ability soul, switched on or not), while
 * the core goes to rest: nothing he owns can change from the fight's start to then (the doors are shut, no pickup). */
#define REST_AREA 0
#define REST_ROOM 13
#define REST_LOW_X 1100
#define REST_LOW_Y (1855 - 176)
#define POSE_CORE_TO_TARGET 0x5C            /* mf BeamCoreXMovingToTargetInit (its eye gone) */
#define POSE_CORE_GOING 0x5D                /* BeamCoreXMovingToTarget */
#define CUR_AREA (*(volatile u8 *)0x0300002C)
#define CUR_ROOM (*(volatile u8 *)0x0300002D)
extern volatile u16 sa_gAbilityRestingY, sa_gAbilityRestingX;   /* set every frame by the room's target sprite */

/* ---- the Soma unit ---- */
#define SOMA_ON (*(volatile u8 *)0x03006000)
#define SH_RECVALID (*(volatile u8 *)0x03006122)
#define REC ((volatile u8 *)0x0203E800)
#define R_STATUS8 (0x10 + 0x190 + 8)        /* his record's status byte +8 (record +0x1A8) */
#define R_SOX_TAKEN 2                       /* bit 1: his souls taken by the core X (bit 0 the charged swing) */
#define R_ABIL_OWN (0x10 + 0x136)           /* his record's player block: the ability souls owned, a nibble each */
#define R_RED_OWN (0x10 + 0xC0)             /* the red souls owned, a nibble each at byte - 1 (redSoulInventory[0]) */
#define R_RED_OWN2 (0x10 + 0xDC)            /* and the second group (redSoulInventory[1]; doppel.c soul_count) */
#define SOUL_LIGHTNING_DOLL 45              /* Aria's red soul byte 45 (mirror.c: the SO-X's soul at the Omega) */
#define ABIL_MALPHAS 2                      /* Aria's ability souls 2 and 4 */
#define ABIL_HIPPOGRYPH 4
extern void soma_hero_rec_commit(void);    /* hero.c: REC to the kernel at once */
extern void sc_resolve(void);               /* combat.c: what he wears, from REC (and the lock) */
extern void mirror_song(u32 id);            /* mirror.c: one of Aria's songs on Fusion's group 5 (the SA-X's) */

/* ---- Aria's data (symbols.txt, lane P's names) ---- */
extern const u16 sa_aria_sine[];
extern const u8 soma_pk_aria_common[];
extern const u8 soma_pk_aria_frames[];
extern const u8 soma_pk_aria_particles[];
extern const u16 soma_pk_aria_row6[];       /* Aria's OBJ rows 6, 7, 8 (16 colours each) */

static u32 rnd(void)                        /* cvaos RandomNumberGenerator's rule */
{
    SX.rng = (SX.rng >> 8) * 0x3243F6ADu + 0x1B0CB175u;
    return SX.rng;
}

static s32 aria_sin(u32 a)                  /* cvaos sub_080009E4 (as pickups.c) */
{
    a = (a + 8) & 0xFFFF;
    if (a & 0x8000) {
        a -= 0x8000;
        if (a & 0x4000)
            return (a & 0xFFFFBFF0u) ? -(s32)sa_aria_sine[(0x800F - a) >> 4] : -0x10000;
        return -(s32)sa_aria_sine[a >> 4];
    }
    if (a & 0x4000)
        return (a & 0xFFFFBFF0u) ? (s32)sa_aria_sine[(0x800F - a) >> 4] : 0x10000;
    return sa_aria_sine[a >> 4];
}

__attribute__((naked)) static u32 bios_atan2(s32 x, s32 y)
{
    (void)x, (void)y;
    __asm__ volatile("swi 0x0A\n"
                     "bx lr\n");
}

static s32 int16(s32 v) { return v < 0 ? -((-v) >> 16) : v >> 16; }   /* cvaos sub_0802D344's rounding */

static u32 aim(s32 x, s32 y, s32 tx, s32 ty)                           /* cvaos sub_0802D344 */
{
    s16 dx = (s16)(int16(tx) - (s16)(x >> 16)), dy = (s16)(int16(ty) - (s16)(y >> 16));
    return bios_atan2(dx, dy) & 0xFFFF;
}

static u32 turn_to(s32 x, s32 y, s32 tx, s32 ty, u32 ang, u32 step)     /* cvaos sub_0802D408 */
{
    s32 d = (s32)aim(x, y, tx, ty) - (s32)ang;
    if (d > 0)
        ang = d <= 0x7FFF ? ang + step : ang - step;
    else
        ang = d >= -0x8000 ? ang - step : ang + step;
    return ang & 0xFFFF;
}

static const u8 *ptr_at(const u8 *p) { return (const u8 *)(u32)(p[0] | p[1] << 8 | p[2] << 16 | (u32)p[3] << 24); }
static const u8 *anim_of(u32 n) { return ptr_at(ptr_at(soma_pk_aria_frames + 0xC) + 4 * n); }
static const u8 *spark_anim(void) { return ptr_at(soma_pk_aria_particles + 8 * PARTICLE_SPARK + 4); }
static const u8 *frame_of(u32 f) { return ptr_at(soma_pk_aria_frames + 4) + 16 * f; }

/* An animation's frame at `age` frames into it (Aria's {u16 count, u16 flags}, then {u8 frame, u8 shown, u16});
 * 0xFFFF past its end unless it loops. */
static u32 anim_frame(const u8 *a, u32 age, u32 loop)
{
    u32 n = a[0] | a[1] << 8, i, sum = 0;
    for (i = 0; i < n; i++)
        sum += a[5 + 4 * i] ? a[5 + 4 * i] : 1;
    if (!n || (!loop && age >= sum))
        return 0xFFFF;
    age %= sum;
    for (i = 0; i < n; i++) {
        u32 d = a[5 + 4 * i] ? a[5 + 4 * i] : 1;
        if (age < d)
            return a[4 + 4 * i];
        age -= d;
    }
    return a[4 + 4 * (n - 1)];
}

static u32 anim_len(const u8 *a)
{
    u32 n = a[0] | a[1] << 8, i, sum = 0;
    for (i = 0; i < n; i++)
        sum += a[5 + 4 * i] ? a[5 + 4 * i] : 1;
    return sum;
}

/* ---- the cells: each distinct cell of the three animations, twice (two colour maps), at fixed places ---- */
static u32 cell_key(const u8 *pp) { return (pp[4] >> 3) | (pp[5] >> 3) << 4 | (pp[6] == 16 ? 1u << 9 : 0); }

static void cells_of(const u8 *a)
{
    u32 n = a[0] | a[1] << 8, i, j, k;
    for (i = 0; i < n; i++) {
        const u8 *fr = frame_of(a[4 + 4 * i]), *pp = ptr_at(fr + 12);
        for (j = 0; j < fr[5]; j++, pp += 12) {
            u32 key;
            if (!((pp[6] == 8 && pp[7] == 8) || (pp[6] == 16 && pp[7] == 16)))
                continue;
            key = cell_key(pp);
            for (k = 0; k < SX.nCells && SX.cell[k] != key; k++)
                ;
            if (k == SX.nCells && k < SX_CELLS)
                SX.cell[SX.nCells++] = (u16)key;
        }
    }
}

/* Colour maps: copy 0 keeps Aria's indices (red in row A, yellow in row B), copy 1 moves them to 2-6 (blue and the burst
 * in row A beside red). The souls', sparkles' and burst's cells use only indices 1, 8, 9, 10 and 15 (tools/spikes/sox/
 * cells.py, read from the ROM); any other is counted (SX.odd) and left clear. */
static u32 map_of(u32 copy, u32 c)
{
    static const u8 M1[16] = {0, 2, 0, 0, 0, 0, 0, 0, 3, 4, 5, 0, 0, 0, 0, 6};
    if (!c)
        return 0;
    if (c != 1 && c != 8 && c != 9 && c != 10 && c != 15) {
        SX.odd++;
        return 0;
    }
    return copy ? M1[c] : c;
}

static u32 cell_tile(u32 i, u32 copy) { return SX.tile0 + 64 * copy + 2 * i; }

static void put_cell(u32 i)
{
    u32 key = SX.cell[i], sx = key & 15, sy = key >> 4 & 31, big = key >> 9 & 1, w = big ? 2 : 1, copy, tx, ty, b;
    for (copy = 0; copy < 2; copy++)
        for (ty = 0; ty < w; ty++)
            for (tx = 0; tx < w; tx++) {
                const u8 *src = soma_pk_aria_common + 32 * ((sy + ty) * 16 + sx + tx);
                volatile u16 *dst = (volatile u16 *)(0x06010000u + 32 * (cell_tile(i, copy) + 32 * ty + tx));
                for (b = 0; b < 32; b += 2)
                    *dst++ = (u16)(map_of(copy, src[b] & 15) | map_of(copy, src[b] >> 4) << 4
                                   | map_of(copy, src[b + 1] & 15) << 8 | map_of(copy, src[b + 1] >> 4) << 12);
            }
}

/* ---- the engine ---- */
static void engine_begin(u32 mode, s32 x, s32 y, u32 tile0, u32 rowA, u32 rowB, u32 slot)
{
    volatile u8 *p = (volatile u8 *)&SX;
    u32 i;
    u16 steals = SX.magic == SX_MAGIC ? SX.steals : 0, returns = SX.magic == SX_MAGIC ? SX.returns : 0;
    u16 locks = SX.magic == SX_MAGIC ? SX.locks : 0, unlocks = SX.magic == SX_MAGIC ? SX.unlocks : 0;
    for (i = 0; i < sizeof(struct Sox); i++)
        p[i] = 0;
    SX.steals = steals, SX.returns = returns, SX.locks = locks, SX.unlocks = unlocks;
    for (i = 0; i < SX_SPARKS; i++)
        SX.k[i].var = 0xFF;
    SX.mode = (u8)mode;
    SX.sx = x, SX.sy = y;
    SX.tile0 = (u16)tile0, SX.rowA = (u8)rowA, SX.rowB = (u8)rowB, SX.slot = (u8)slot;
    SX.rng = 0x1234u + sa_gFrameCounter8Bit * 0x9E37u;
    cells_of(anim_of(ANIM_SOUL));
    cells_of(anim_of(ANIM_BURST));
    cells_of(spark_anim());
    SX.magic = SX_MAGIC;
}

/* The target now (16.16 room px): the core's place (mode 1), or 16 px above his feet (mode 2). */
static void target(s32 *tx, s32 *ty)
{
    if (SX.mode == 1) {
        volatile u8 *s = SPR(SX.slot);
        *tx = (s32)(*(volatile u16 *)(s + 4) >> 2) << 16;
        *ty = (s32)(*(volatile u16 *)(s + 2) >> 2) << 16;
    } else {
        *tx = (s32)(HERO_X >> 2) << 16;
        *ty = ((s32)(HERO_Y >> 2) - 16) << 16;
    }
}

static u32 arrived_at(const volatile struct SxSoul *s, s32 tx, s32 ty)
{
    s32 dx = (s->x - tx) >> 16, dy = (s->y - ty) >> 16;
    if (SX.mode == 1)                       /* Aria: its 20 x 20 box about it meets the target's (the core: 16 x 16) */
        return dx > -18 && dx < 18 && dy > -18 && dy < 18;
    /* the return: inside his 12 x 28 box (soma.c), once it has been outside it (as pickups.c's canister souls) */
    return dx > -14 && dx < 14 && dy > -22 && dy < 22;
}

static void spark(const volatile struct SxSoul *s)  /* cvaos sub_08045B44 (particle kind 8), as sub_08044BB4 makes it */
{
    u32 i;
    for (i = 0; i < SX_SPARKS && SX.k[i].var != 0xFF; i++)
        ;
    if (i == SX_SPARKS)
        return;
    SX.k[i].x0 = (s16)((s->x + (s32)(rnd() & 0x1FFFFF) - 0x100000) >> 14);
    SX.k[i].y0 = (s16)((s->y + (s32)(rnd() & 0x1FFFFF) - 0x100000) >> 14);
    SX.k[i].vx = s->vx, SX.k[i].vy = s->vy;
    SX.k[i].age = 0, SX.k[i].var = s->var;
    SX.sparks++;
}

/* One frame of the engine; 1 while anything of it is left. */
static u32 engine_step(void)
{
    s32 tx, ty;
    u32 i, busy = 0, spl = anim_len(spark_anim()), bl = anim_len(anim_of(ANIM_BURST));
    if (SX.magic != SX_MAGIC)
        return 0;
    while (SX.prep < SX.nCells && SX.prep < (SX.t + 1) * 4u)
        put_cell(SX.prep++);
    target(&tx, &ty);
    for (i = 0; i < SX_SPARKS; i++)
        if (SX.k[i].var != 0xFF && ++SX.k[i].age >= spl)
            SX.k[i].var = 0xFF;
    for (i = 0; i < SX_BURSTS; i++)
        if (SX.b[i].on && ++SX.b[i].age >= bl)
            SX.b[i].on = 0;
    if (SX.made < SX_N && SX.t >= SX_FIRST && (SX.t - SX_FIRST) % SX_GAP == 0) {
        for (i = 0; i < SX_SOULS && SX.s[i].on; i++)
            ;
        if (i < SX_SOULS) {                 /* cvaos sub_08044AA4 */
            volatile struct SxSoul *s = &SX.s[i];
            u32 a = aim(SX.sx, SX.sy, tx, ty);
            s->x = SX.sx, s->y = SX.sy;
            s->var = (u8)(SX.made % 3);     /* red, blue, yellow: Chaos's (counter >> 3) mod 3 */
            if (SX.mode == 1)
                a = a - 0x1000 + (rnd() & 0x1FFF);  /* toward a target that is not the player */
            else
                a = a + 0x3000 + (rnd() & 0x3FFF);  /* toward the player: away from him first */
            s->ang = (u16)a;
            s->turn = 0;
            s->spd = 0x30000 >> 4;
            s->d = 200;
            s->age = 0;
            s->out = 0;
            s->on = 1;
            SX.made++;
        }
    }
    for (i = 0; i < SX_SOULS; i++) {
        volatile struct SxSoul *s = &SX.s[i];
        s32 spd, vx, vy, in;
        if (!s->on)
            continue;
        s->ang = (u16)turn_to(s->x, s->y, tx, ty, s->ang, s->turn);             /* cvaos sub_08044BB4 */
        s->turn = (u16)(s->turn + 0x2A > 0x4000 ? 0x4000 : s->turn + 0x2A);
        spd = (s32)s->spd << 4;
        spd = spd + 0x1800 > 0x80000 ? 0x80000 : spd + 0x1800;
        s->spd = (u16)(spd >> 4);
        vx = (aria_sin(s->ang + 0x4000) >> 8) * (spd >> 8);
        vy = (aria_sin(s->ang) >> 8) * (spd >> 8);
        s->x += vx, s->y += vy;
        s->vx = (s16)(vx >> 8), s->vy = (s16)(vy >> 8);
        if (!(s->d & 1))
            spark(s);
        s->d--;
        s->age++;
        in = (s32)arrived_at(s, tx, ty);
        if (!in)
            s->out = 1;
        if ((in && (SX.mode == 1 || s->out)) || s->age >= SX_LIFE) {
            u32 j;
            if (!in)
                SX.timeouts++;
            s->on = 0;
            SX.arrived++;
            for (j = 0; j < SX_BURSTS && SX.b[j].on; j++)
                ;
            if (j < SX_BURSTS) {
                SX.b[j].on = 1, SX.b[j].age = 0;
                SX.bursts++;
            }
#if defined(SOX_MUT_STEAL_SONG_OLD)
            mirror_song(SONG_ARRIVE);
#elif defined(SOX_MUT_STEAL_NO_ARRIVAL_VOICE)
            if (SX.mode != 1)
                mirror_song(SONG_ARRIVE);
#else
            mirror_song(SX.mode == 1 ? SONG_STEAL : SONG_ARRIVE);  /* the steal's stuttering grunt (batch 17) */
#endif
            SX.songs++;                     /* (arrivals counted, a song or not) */
        }
    }
    for (i = 0; i < SX_SOULS; i++)
        busy |= SX.s[i].on;
    for (i = 0; i < SX_SPARKS; i++)
        busy |= SX.k[i].var != 0xFF;
    for (i = 0; i < SX_BURSTS; i++)
        busy |= SX.b[i].on;
    SX.t++;
    return SX.made < SX_N || busy;
}

static u32 put8(u32 slot, s32 x, s32 y, u32 big, u32 flip, u32 tile, u32 row, u32 prio)
{
    u32 w = big ? 16 : 8;
    if (slot >= 128 || x <= -(s32)w || x >= 240 || y <= -(s32)w || y >= 160)
        return slot;
    sa_gOamData[4 * slot] = (u16)((u32)y & 0xFF);
    sa_gOamData[4 * slot + 1] = (u16)(((u32)x & 0x1FF) | (flip & 2 ? 1u << 12 : 0) | (flip & 1 ? 1u << 13 : 0)
                                      | (big ? 1u << 14 : 0));
    sa_gOamData[4 * slot + 2] = (u16)(tile | prio << 10 | row << 12);
    return slot + 1;
}

/* One of Aria's frames at screen (x, y) in colour map `copy` and row `row`. */
static u32 frame_put(u32 slot, u32 f, s32 x, s32 y, u32 copy, u32 row, u32 prio)
{
    const u8 *fr, *pp;
    u32 j, k;
    if (f == 0xFFFF)
        return slot;
    fr = frame_of(f);
    pp = ptr_at(fr + 12);
    for (j = 0; j < fr[5]; j++, pp += 12) {
        u32 key;
        if (!((pp[6] == 8 && pp[7] == 8) || (pp[6] == 16 && pp[7] == 16)))
            continue;
        key = cell_key(pp);
        for (k = 0; k < SX.nCells && SX.cell[k] != key; k++)
            ;
        if (k == SX.nCells || k >= SX.prep)
            continue;
        slot = put8(slot, x + (s8)pp[0], y + (s8)pp[1], pp[6] == 16, pp[10], cell_tile(k, copy), row, prio);
    }
    return slot;
}

static u32 copy_of(u32 var) { return var == 1; }
static u32 row_of(u32 var) { return var == 2 ? SX.rowB : SX.rowA; }

static u32 engine_draw(u32 slot, u32 prio)
{
    s32 cx = sa_gBg1XPosition >> 2, cy = sa_gBg1YPosition >> 2, tx, ty;
    u32 i, first = slot;
    if (SX.magic != SX_MAGIC)
        return slot;
    target(&tx, &ty);
    for (i = 0; i < SX_BURSTS; i++)
        if (SX.b[i].on)
            slot = frame_put(slot, anim_frame(anim_of(ANIM_BURST), SX.b[i].age, 0), (tx >> 16) - cx, (ty >> 16) - cy,
                             1, SX.rowA, prio);
    for (i = 0; i < SX_SOULS; i++) {
        volatile struct SxSoul *s = &SX.s[i];
        if (s->on)
            slot = frame_put(slot, anim_frame(anim_of(ANIM_SOUL), s->age, 1), (s->x >> 16) - cx, (s->y >> 16) - cy,
                             copy_of(s->var), row_of(s->var), prio);
    }
    for (i = 0; i < SX_SPARKS; i++) {
        volatile struct SxSpark *k = &SX.k[i];
        s32 t = k->age, ox, oy;
        if (k->var == 0xFF)
            continue;
        ox = ((s32)k->vx * t * (t - 33)) >> 13;      /* 1/256 px x t (t - 33) / 128, to 1/4 px */
        oy = ((s32)k->vy * t * (t - 33)) >> 13;
        slot = frame_put(slot, anim_frame(spark_anim(), k->age, 0), ((k->x0 + ox) >> 2) - cx, ((k->y0 + oy) >> 2) - cy,
                         copy_of(k->var), row_of(k->var), prio);
    }
    if (slot - first > SX.oamMax)
        SX.oamMax = (u8)(slot - first);
    return slot;
}

/* VBlank: the act's two rows: Aria's rows 7 (red) at their own indices and 6 (blue, the burst) at 2-6 in row A; Aria's 8
 * (yellow) in row B. */
static void engine_vblank(void)
{
    static const u8 IDX[5] = {1, 8, 9, 10, 15};
    volatile u16 *a, *b;
    u32 i;
    if (SX.magic != SX_MAGIC)
        return;
    a = (volatile u16 *)0x05000200 + 16 * SX.rowA;
    b = (volatile u16 *)0x05000200 + 16 * SX.rowB;
    for (i = 0; i < 5; i++) {
        a[IDX[i]] = soma_pk_aria_row6[16 + IDX[i]];
        a[2 + i] = soma_pk_aria_row6[IDX[i]];
        b[IDX[i]] = soma_pk_aria_row6[32 + IDX[i]];
    }
}

/* ---- the lock (5.2): bit 1 of his record's status byte +8 ---- */
u32 sox_souls_taken(void)
{
    return SH_RECVALID && (REC[R_STATUS8] & R_SOX_TAKEN);
}

static void lock_set(u32 on)
{
    if (!SH_RECVALID || !SOMA_ON)
        return;
#ifdef SOX_MUT_NO_LOCK
    if (on)
        return;
#endif
    if (on) {
        REC[R_STATUS8] |= R_SOX_TAKEN;
        SX.locks++;
    } else {
        REC[R_STATUS8] &= (u8)~R_SOX_TAKEN;
        SX.unlocks++;
    }
    soma_hero_rec_commit();                 /* the kernel's copy at once: an exit's or a save's store keeps it */
    sc_resolve();                           /* combat.c: his red, blue and yellow souls as none, or back */
}

/* ---- the steal (5.1): the Ice Beam Core-X's AI (patch sox-core-x, 0xC2) ---- */
static u32 owns_ability(u32 i)              /* his record's owned count of Aria's ability soul i */
{
    return (REC[R_ABIL_OWN + (i >> 1)] >> ((i & 1) * 4)) & 0xF;
}

void sox_core_x(void)
{
    u32 pose = CS[0x24];
    if (!SOMA_ON) {
        sa_BeamCoreX();
        return;
    }
    if (pose == SX_POSE_STEAL) {
        CS[0x26] = 1;                       /* ignoreSamusCollisionTimer, as Fusion's wait keeps it */
        CS16(0) &= (u16)~ST_NOT_DRAWN;      /* drawn steadily while it takes his souls */
        if (SX.held < 255 && MX_SLOW)
            SX.held++;
        if (!engine_step()) {
#if !defined(SOX_MUT_STEAL_SONG_OLD) && !defined(SOX_MUT_STEAL_NO_END_GROAN)
            mirror_song(SONG_STEAL);        /* batch 16: his groan, once more and whole, as the steal ends */
#endif
            MH_ACT = 0;
            MH_ON = 0;
            MX_SLOW = 0;                    /* the stun ends */
            MX_SKIP = 0;
            lock_set(1);
            CS[0x24] = POSE_CORE_FLEE;      /* then Fusion's flee (mf BeamCoreXFlee), MARS's flag and doors at its end */
            CS[0x2E] = CORE_FLEE_FRAMES;
        }
        return;
    }
#ifndef SOX_MUT_REST_NEVER_LOW      /* sox-rest A's breakage: Fusion's own place whatever he owns */
    /* the lead's answer 11: the low place when he owns neither (SOX_MUT_REST_MOVED, the breakage of sox-reach and
     * sox-rest B: whatever he owns). The room's target writes its own place every frame before the core's update (it
     * is in sprite slot 0), so it is written over on every frame the core goes to rest. */
    if ((pose == POSE_CORE_TO_TARGET || pose == POSE_CORE_GOING) && CUR_AREA == REST_AREA && CUR_ROOM == REST_ROOM
#ifndef SOX_MUT_REST_MOVED
        && !owns_ability(ABIL_MALPHAS) && !owns_ability(ABIL_HIPPOGRYPH)
#endif
        ) {
        sa_gAbilityRestingY = REST_LOW_Y;
        sa_gAbilityRestingX = REST_LOW_X;
    }
#endif
    sa_BeamCoreX();
#ifndef SOX_MUT_NO_STEAL
    if (pose == POSE_CORE_WAIT && CS[0x24] == POSE_CORE_FLEE) {
        /* Fusion's own near test (3 blocks both ways) met: the steal first. The souls leave his middle (Aria's player y
         * - 16) and fly into the core; tiles OBJ 0x380-0x3FF and rows 15, 14 (sprite slots 7, 6: m14-sox.md 3, 6). */
        u32 slot = CS[0x23];                /* primarySpriteRamSlot: its own slot */
        CS[0x24] = SX_POSE_STEAL;
        CS[0x2E] = 0;
        engine_begin(1, (s32)(HERO_X >> 2) << 16, ((s32)(HERO_Y >> 2) - 16) << 16, 0x380, 15, 14, slot);
        SX.steals++;
        MH_ACT = SX_ACT_STEAL;
        MH_ON = MH_ON_ACT;
        MX_SLOW = 1;                        /* the stun: question 3 (recommended), no HP lost */
    }
#endif
}

/* ---- the return (5.4): from mirror.c's SO-X ---- */
void sox_return_begin(s32 x, s32 y, u32 slot)
{
    engine_begin(2, x, y, 0x200, 8, 9, slot);
    SX.returns++;
    MH_ACT = SX_ACT_RETURN;
}

/* Lane M, batch 16 (the lead, 2026-11-27: "Have the SO-X Core-X give the player Lightning Doll if they don't have it
 * already, for consistency"; m14-sox.md 15.3): the SO-X threw Lightning Doll at the Omega, so the souls it gives back
 * include one Lightning Doll when his record owns none (either group's nibble), added as Aria's own pickup adds a soul
 * (cvaos sub_080441F8: the first group's nibble up by one; pickups.c give). lock_set then commits the record. */
static u32 red_nib(u32 off, u32 i) { return (REC[off + i / 2] >> (i & 1 ? 4 : 0)) & 0x0F; }

static void give_doll(void)
{
    u32 i = SOUL_LIGHTNING_DOLL - 1;
    if (!SH_RECVALID || !SOMA_ON)
        return;
#ifndef SOX_MUT_DOLL_ALWAYS
    if (red_nib(R_RED_OWN, i) + red_nib(R_RED_OWN2, i))
        return;
#else
    if (red_nib(R_RED_OWN, i) >= 9)
        return;
#endif
    REC[R_RED_OWN + i / 2] = (u8)(REC[R_RED_OWN + i / 2] + (i & 1 ? 0x10 : 0x01));
    SX.dolls++;
}

/* 1 while the souls fly back; at their end his souls are his again (the bit cleared), Lightning Doll among them. */
u32 sox_return_step(void)
{
    if (engine_step())
        return 1;
#ifndef SOX_MUT_NO_DOLL
    give_doll();
#endif
#ifndef SOX_MUT_NO_RETURN               /* the sox-omega check's breakage: the souls fly back but are not his again */
    lock_set(0);
#endif
    return 0;
}

/* ---- from mirror.c's draw and VBlank (soma_gfx.c's hooks), while an act runs ---- */
u32 sox_draw(u32 slot, u32 prio)
{
    if (MH_ACT == SX_ACT_STEAL || MH_ACT == SX_ACT_RETURN)
        slot = engine_draw(slot, prio);
    return slot;
}

void sox_vblank(void)
{
    if (MH_ACT == SX_ACT_STEAL || MH_ACT == SX_ACT_RETURN)
        engine_vblank();
}
