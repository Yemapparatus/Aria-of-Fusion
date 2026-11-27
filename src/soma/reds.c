/* Lane O, round 4 (docs/design/m8-soma-souls.md 7): the red souls built after the first canister's, on the station,
 * each measured in Aria first (tools/spikes/soma-souls/red_soul.py, the castle room of 0x8001, thrown left) and read
 * (ref/cvaos). souls.c hands this file its kinds (from K_FIRST): souls_red_kind asks reds_kind, and souls_red_begin,
 * _step, _draw, _transfer and _palette pass this file's slots on (each hook marked "round 4" there). The slots are
 * combat.c's six struct Spear (Cmb +0x28), so Aria's cost and "most at once" are the record's (sc_soul_throw), a
 * soul changed on his page ends them (souls_red_step), a door shifts x, y, dx and dy (combat.c souls_room_change:
 * every place this file keeps is in those four), and a ride clears them. Hits go through combat.c sc_red_hits (the
 * spear's rule: a missile's weakness, Aria's red-soul worth, one hit a sprite a throw, the 17 advanced souls' Super
 * Missile Geron rule); blocks and hatches their boxes meet are treated as a missile treats them (souls.c's rule).
 *
 * Which soul is which is Aria's own record (its routine, +0), as in souls.c; nothing names a soul.
 *
 *  - Axe Armor (cvaos SkillAxeArmorUse 0x08024274, read; measured): an axe made at his whole pixel, 26 px above his
 *    feet, flying forward at 3.25 px a frame and slowed by 1/16 px a frame per frame (to 8 px a frame back at the
 *    most), so it turns and comes back past him; each frame it moves, then its speed changes (x += v, v += a). It
 *    turns 1/32 of a turn a frame (0x800 << 0: its +0x2A << 11, counted up by its facing), unflipped. Its 20 x 20 box
 *    is centred on it (sub_08042884(e, 0x1414F6F6)); it goes through walls (nothing tests them) and goes the frame
 *    after its whole-pixel place is 48 px off the screen (sub_0806D128(e, 4)). Its picture: soul graphics entry 0's
 *    sprite frame 6 (the 32 x 32 cell at sheet column 8), Aria's one affine 32 x 32 entry with the matrix (cos, sin,
 *    -sin, cos) of its angle; and two semi-transparent copies (sub_080240A0) at its whole-pixel place 3 and 6 frames
 *    before, turned as it was (age - 2) and (age - 5) frames in. Fusion's blending (BLDALPHA 16/0, measured in Sector
 *    1 room 21) shows a semi-transparent sprite opaque, so each copy is drawn on every other frame, by turns (the
 *    first on even ages, the second on odd: a Reading for the lead), still marked semi-transparent for a room that
 *    blends. The station draws each picture as two 32 x 16 halves
 *    (the souls' tiles are two rows tall) with one matrix, double size, each centred where that half of the turned
 *    picture lies (as combat.c's growing ghost); matrices from 26 to 31 by angle, the axes first.
 *  - Skull Archer (cvaos SkillSkullArcherUse 0x08028D68, its arrow sub_08028BC4; read; measured): an archer made at his
 *    whole pixel 12 px behind him and 24 px above his feet, where it stays, playing its sprite's animation 0 (soul
 *    graphics entry 18); it goes when the animation ends (64 frames). When the animation reaches its entry 14 (frame
 *    53) it looses an arrow from its place, which flies forward at 6 px a frame through walls (sub_0806D3D8: no
 *    test), its box 2 x 2 at 8 px before it (0x0202FF08, mirrored when thrown left). The first sprite it meets stops
 *    it: it stays 16 frames more, then goes. Off the screen by more than 24 px (sub_0806D128(e, 2)) it goes at once.
 *    Its picture: the sprite's frame 1. The archer's parts drawn from its sprite's frames as Aria draws them
 *    (mirrored thrown left), their cells copied into the souls' tiles each VBlank.
 *
 * Taken (m3-heroes.md 6): no RAM (each slot holds its soul: the axe x0 in dx, the archer's arrow in dx, dy and its
 * state in vy). OBJ tiles from 0x80 to 0x9C and 0xA0 to 0xBC, the red souls' time-shared range (one soul equipped at
 * a time); OBJ row 2 (the equipped soul's colours, sc_soul_palette); OAM matrices 26-31 (the spear's) while the Axe
 * Armor is equipped. No patch site. Not built: their sounds (Aria's 0xE3 for the axe, 0xC8 for the arrow; sound.c is
 * lane E's). */
#include "numbers.h"     /* lane P, round 5: SOMA_PICKUPS sends ClipdataProcess calls through pickups.c */

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned u32;
typedef signed short s16;
typedef int s32;

struct Spear {              /* combat.c struct Spear, 0x18 bytes */
    u8 on;                  /* +0 this file's kinds from K_FIRST */
    u8 right;               /* +1 thrown to the right */
    u8 age;                 /* +2 frames since the throw (0 on the throw's frame) */
    u8 drawn;               /* +3 0 before its first step; 1 out; 2 off the screen: it goes now */
    s32 x, y, vy;           /* +4 +8 +C 1/1024 px; vy this file's (not a place: a door does not shift it) */
    s32 dx, dy;             /* +10 +14 1/1024 px: places only (shifted by a door) */
};

#define K_FIRST 0x14
#define K_AXE 0x14
#define K_ARCHER 0x15
#define K_FISH 0x16
#define K_CROW 0x17
#define K_THROW 0x18                                     /* the shared thrower's variants but the Skeleton's (souls.c) */
#define K_SIREN 0x19
#define K_DURGA 0x1A
#define K_GHOST 0x1B                                     /* round 5 (m8-soma-souls.md 14): the seeking souls */
#define K_DEVIL 0x1C
#define K_CAT 0x1D                                       /* the Student Witch's cat */
#define K_WEB 0x1E                                       /* Arachne's web, Mudman's mud (the variant +0xE) */
#define K_FLEA 0x1F                                      /* Fleaman's flea */
#define K_EAGLE 0x20                                     /* Altair's eagle */
#define K_BEAM 0x21                                      /* the attached souls: Beam Skeleton, Legion, Demon Lord */
#define K_LEGION 0x22
#define K_DEMON 0x23
#define K_DOLL 0x24                                      /* Lightning Doll, Valkyrie: they stand where made too */
#define K_VALK 0x25
#define K_NMARE 0x26                                     /* Nightmare */

#define PX(n) ((s32)(n) << 10)
#define T_FIRST 0x80                                     /* the red souls' tiles: columns 0x80-0x9C of rows 4 and 5 */
#define T_END 0x9D                                       /* (0x9D-0x9F and 0xBD-0xBF lane E's damage numbers) */
#define PAL_ROW 2
#define CAA_NONE 0
#define CAA_MISSILE 8                                    /* mf include/constants/clipdata.h */
#define VRAM_OBJ ((volatile u32 *)0x06010000)
#define HIT_MASK ((volatile u32 *)0x03006210)            /* combat.c struct Cmb +0x10: per slot, the sprites it met */

#define AXE_GFX 0                                        /* SkillAxeArmorUse loads soul graphics entry 0 (read) */
#define AXE_FRAME 6                                      /* its picture: entry 0's sprite frame 6 (measured: Aria's tiles) */
#define AXE_UP 26
#define AXE_V0 3328                                      /* 3.25 px a frame (0x34000) in 1/1024 px */
#define AXE_A 64                                         /* 1/16 px a frame per frame (0x1000) */
#define AXE_CAP 8192                                     /* 8 px a frame (0x80000) */
#define AXE_CAP_AT 180                                   /* (AXE_V0 + AXE_CAP) / AXE_A: the frame it reaches the cap */
#define AXE_TURN 0x800
#define AXE_HALF 10                                      /* its 20 x 20 box */
#define AXE_MARGIN 48
#define AXE_MTX0 26                                      /* OAM matrices 26-31 */
#define ARCHER_GFX 18                                    /* SkillSkullArcherUse loads soul graphics entry 18 (+0xD8) */
#define ARCHER_BACK 12                                   /* sub_08031EA4(e, him, -12, -24) */
#define ARCHER_UP 24
#define ARCHER_SHOT 14                                   /* the arrow at the animation's entry 14 (+0x6E, read) */
#define ARROW_FRAME 1
#define ARROW_V 6144                                     /* 6 px a frame (0x60000) */
#define ARROW_STUCK 16
#define ARROW_MARGIN 24
#define FISH_GFX 11                                      /* SkillKillerFishUse loads soul graphics entry 11 (+0x84) */
#define FISH_FRONT 20                                    /* sub_08031EA4(e, him, 20, -12) */
#define FISH_UP 12
#define FISH_VX 1280                                     /* its -2.5 px a frame halved at the leap (0xFFFD8000 / 2) */
#define FISH_VY0 (-3584)                                 /* -3.5 px a frame (0xFFFC8000) */
#define FISH_G 128                                       /* 0.125 (0x2000) */
#define FISH_CAP 8192                                    /* sub_0806D3D8(e, 0x80000) */
#define FISH_MARGIN 48
#define CROW_GFX 31                                      /* the Blue Crow's routine loads soul graphics entry 31 (+0x174) */
#define CROW_ANIM 2
#define CROW_LIFE 50                                     /* its count +0xD: 0x32, down to 0, then gone */
#define CROW_PHASE 0x28F
#define CROW_TURN 0x147
#define CROW_UP 18
#define TH_FRONT 8                                       /* sub_08031EA4(e, him, 8, -26) */
#define TH_UP 26
#define TH_CAP 8192                                      /* every move's speeds capped at 8 px a frame */
#define TH_BLAST_WAIT 80                                 /* flags 0x60: +0xD = 0x50 */
#define TH_REST 200                                      /* flag 0x400: +0xD = 0xC8 */
#define TH_MARGIN 48
#define RED_SOUL (*(volatile u8 *)0x03006205)            /* combat.c Cmb +5: his red soul */
#define S_FRAMES (*(volatile u16 *)0x0300601C)           /* soma.c's frame count (combat.c's Slime takes its chance from it) */
#define SIREN_GFX 0                                      /* SkillSirenUse loads soul graphics entry 0 */
#define SIREN_FRAME 2                                    /* its note: frame 2 or 3, by chance */
#define SIREN_FRONT 8                                    /* sub_08031EA4(e, him, 8, -26) */
#define SIREN_UP 26
#define SIREN_TURN 0x400                                 /* its wave's angle a frame */
#define SIREN_MARGIN 16                                  /* sub_0806D128(e, 1) */
#define DURGA_GFX 24                                     /* SkillDurgaUse loads soul graphics entry 24 (+0x120) */
#define DURGA_FRAME 2                                    /* measured (its +0x65) */
#define DURGA_FRONT 8
#define DURGA_UP 26
#define DURGA_V 4096                                     /* 4 px a frame (0x40000) */
#define DURGA_MARGIN 32                                  /* sub_0806D128(e, 3), deleted at once */
#define S_X (*(volatile s32 *)0x03006004)                /* soma.c's state: his place, 1/1024 px */
#define S_Y (*(volatile s32 *)0x03006008)

extern const u8 soma_a_soul_gfx[];                       /* soul graphics, 12 B: tiles, palette, sprite (souls.c's) */
extern const u16 sa_aria_sine[];
extern u16 sa_gOamData[];
extern volatile u16 sa_gBg1XPosition, sa_gBg1YPosition;
extern volatile u8 sa_gBackgroundsData[];
extern volatile u8 sa_gCurrentClipdataAffectingAction;
extern u32 sa_ClipdataProcess(u16 y, u16 x);
extern u32 sc_red_hits(u32 k, s32 l, s32 r, s32 t, s32 b);     /* combat.c */
extern void soma_a_red_axe_use(void);                    /* cvaos SkillAxeArmorUse */
extern void soma_a_red_archer_use(void);                 /* cvaos SkillSkullArcherUse */
extern void soma_a_red_fish_use(void);                   /* cvaos SkillKillerFishUse */
extern void soma_a_red_crow_use(void);                   /* the Blue Crow's routine (cvaos sub_SkillBlueCrowUse) */
extern const u8 soma_a_thrower[];                        /* the thrower's variants, 24 B (souls.c's) */
extern void soma_a_red_siren_use(void);                  /* cvaos SkillSirenUse */
extern void soma_a_red_durga_use(void);                  /* cvaos SkillDurgaUse */
extern const u8 sa_aria_red_souls[];                     /* combat.c's: Aria's red soul records, 16 B */
extern u32 sa_ClipdataProcessForSamus(u16 y, u16 x);     /* (y, x) sub-pixels -> clip type, bit 24 solid */
extern volatile u8 sa_gTilemapAndClipPointers[];         /* +8 the clip values' behaviours (soma.c's) */
extern const u8 soma_a_th_probe[], soma_a_th_probe_rest[];   /* the thrower's probe tables (cvaos 0x084F1388, 0x084F139C) */
extern void soma_a_red_ghost_use(void);                  /* round 5: cvaos SkillGhostUse */
extern void soma_a_red_devil_use(void);                  /* cvaos SkillTinyDevilUse */
extern void soma_a_red_cat_use(void);                    /* cvaos SkillStudentWitchUse */
extern const u8 soma_a_cat_probe[];                      /* its room move's probe table (cvaos 0x084F12BC) */
extern void soma_a_red_web_use(void);                    /* cvaos SkillArachneUse (Arachne, Mudman) */
extern void soma_a_red_flea_use(void);                   /* cvaos SkillFleamanUse */
extern void soma_a_red_eagle_use(void);                  /* cvaos SkillAltairUse */
extern void soma_a_red_beam_use(void);                   /* cvaos SkillBeamSkeletonUse */
extern void soma_a_red_legion_use(void);                 /* cvaos SkillLegionUse */
extern void soma_a_red_demon_use(void);                  /* cvaos SkillDemonLordUse */
extern void soma_a_red_doll_use(void);                   /* cvaos SkillLightningDollUse */
extern void soma_a_red_valk_use(void);                   /* cvaos SkillValkyrieUse */
extern void soma_a_red_nmare_use(void);                  /* cvaos SkillNightmareUse */
extern void soma_snd_soul_stop(u32 id);                  /* sound.c: a looped song stopped */
extern const u8 soma_a_flea_probe[];                     /* its room move's probe table (cvaos 0x084F13BE) */
extern u32 sc_red_target(u32 i);                         /* combat.c: a sprite a seeking soul may choose */
extern volatile u8 sa_gSpriteData[];
extern void soma_snd_soul(u32 id, u32 later);            /* sound.c: one of Aria's songs (round 5) */

static u32 rd16(const u8 *p) { return p[0] | (u32)p[1] << 8; }
static u32 rd32(const u8 *p) { return rd16(p) | rd16(p + 2) << 16; }
static const u8 *rdp(const u8 *p) { return (const u8 *)rd32(p); }
static const u8 *sheet_of(u32 e) { return rdp(soma_a_soul_gfx + 12 * e) + 4; }
static const u8 *sprite_of(u32 e) { return rdp(soma_a_soul_gfx + 12 * e + 8); }
static s32 cam_x(void) { return sa_gBg1XPosition >> 2; }
static s32 cam_y(void) { return sa_gBg1YPosition >> 2; }

/* ---- Round 5 (m8-soma-souls.md 14.13): another owner of the red souls (lane S's mirror, a Soma in the SA-X's place) ----
 * Between reds_owner(&o) and reds_owner(0) the souls_red_* calls act for o: its own slots (o->sp0, o->mask, its per-slot
 * side state o->side: 16 B a slot, +0 the trail (2 x u32), +8 the frames (u32), +12 the 16.16 fraction (u16), +14 the
 * target, +15 spare), the soul o->soul (not his Cmb+5), its hits through o->hit (combat.c sc_red_hits and sc_stone_hits;
 * worth bit 31: freeze), no block broken, seekers aiming at (o->tx, o->ty) (the hero's middle, whole px), reds.c's
 * pictures at o->tile0 (29 columns x 2 rows), row o->pal, matrices o->mtx0 .. o->mtx0 + 5. The caller puts the
 * owner's place in soma.c's S_X / S_Y around the calls (every soul reads its thrower's place there). The pointer is
 * kept at IWRAM 0x03006DC0 (lane O's, round 5; Fusion's start-up clears it). Not covered: souls.c's Bat, bone, Merman
 * and Cockatrice draw in his tiles, row 2 and matrix 31 - slot (their hits and blocks are covered). */
struct RedOwner {
    volatile struct Spear *sp0;                          /* +0 its six slots */
    volatile u32 *mask;                                  /* +4 its six hit masks */
    volatile u8 *side;                                   /* +8 16 B a slot */
    u32 (*hit)(u32 k, s32 l, s32 r, s32 t, s32 b, u32 worth);   /* +C */
    s16 tx, ty;                                          /* +10 */
    u16 tile0;                                           /* +14 */
    u8 mtx0, pal;                                        /* +16 */
    u8 soul, pad[3];                                     /* +18 */
};
#ifndef REDS_MUT_OWNER_IGNORED  /* the soma-reds5 check's breakage: an owner is never seen */
#define OWN (*(const struct RedOwner *volatile *)0x03006DC0)
#else
#define OWN ((const struct RedOwner *)0)
#endif
void reds_owner(const struct RedOwner *o) { *(const struct RedOwner *volatile *)0x03006DC0 = o; }
u32 reds_owned(void) { return OWN != 0; }
/* combat.c sc_red_hits / sc_stone_hits while an owner is set: its hit function (none: nothing). */
u32 reds_owner_hit(u32 k, s32 l, s32 r, s32 t, s32 b, u32 freeze)
{
    const struct RedOwner *o = OWN;
    return o && o->hit ? o->hit(k, l, r, t, b, freeze ? 0x80000000u : 0) : 0;
}
/* The red soul the slots run: the owner's, or his (souls.c souls_red_step). */
u32 reds_soul(void) { return OWN ? OWN->soul : RED_SOUL; }
static u32 tbase(void) { return OWN ? OWN->tile0 : T_FIRST; }
static u32 prow(void) { return OWN ? OWN->pal : PAL_ROW; }
static u32 mslot(u32 k) { return OWN ? OWN->mtx0 + 5 - k : 31 - k; }
static volatile u32 *hmask(u32 k) { return OWN ? &OWN->mask[k] : &HIT_MASK[k]; }

/* This file's kind of a red soul whose record's routine is fn, 0 if none (souls.c souls_red_kind). */
u32 reds_kind(u32 fn)
{
#ifdef REDS_MUT_NONE            /* the soma-reds checks' breakage: these souls are not built (UP+B swings) */
    return 0;
#endif
    fn |= 1;
    if (fn == ((u32)soma_a_red_axe_use | 1))
        return K_AXE;
    if (fn == ((u32)soma_a_red_archer_use | 1))
        return K_ARCHER;
    if (fn == ((u32)soma_a_red_fish_use | 1))
        return K_FISH;
    if (fn == ((u32)soma_a_red_crow_use | 1))
        return K_CROW;
    if (fn == ((u32)soma_a_red_siren_use | 1))
        return K_SIREN;
    if (fn == ((u32)soma_a_red_durga_use | 1))
        return K_DURGA;
    {
        extern u32 reds5_kind(u32 fn);                   /* round 5 (below) */
        return reds5_kind(fn);
    }
}

/* The shared thrower's variants built here (souls.c builds the Skeleton's, 3): its record's +0xE. */
u32 reds_thrower_kind(u32 variant)
{
#ifdef REDS_MUT_NONE
    return 0;
#endif
    return variant == 0 || variant == 1 || variant == 2 || variant == 4 || variant == 5 ? K_THROW : 0;
}

/* ---- shared helpers ---- */

/* Aria's sine of a (0x10000 a turn) in 16.16 (cvaos sub_080009E4, as souls.c reads it). */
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

/* One OAM entry (flips 1 h, 2 v); returns the next slot. */
static u32 put(u32 slot, s32 x, s32 y, u32 shape, u32 size, u32 tile, u32 flips, u32 prio)
{
    u16 *o;
    if (slot >= 128 || x <= -64 || x >= 240 || y <= -64 || y >= 160)
        return slot;
    o = sa_gOamData + 4 * slot;
    o[0] = (u16)((y & 0xFF) | (shape << 14));
    o[1] = (u16)((x & 0x1FF) | ((flips & 3) << 12) | (size << 14));
    o[2] = (u16)(tile | (prio << 10) | (prow() << 12));
    return slot + 1;
}
static u32 shape_of(u32 w, u32 h) { return w == h ? 0 : w > h ? 1 : 2; }
static u32 size_of(u32 w, u32 h)
{
    u32 big = w > h ? w : h, small = w > h ? h : w;
    if (w == h)
        return big == 8 ? 0 : big == 16 ? 1 : 2;
    return big == 16 ? 0 : small == 8 ? 1 : 2;
}

/* Blocks and hatches in the cells of a box (1/1024 px), as a missile treats them (souls.c's missile_box). */
static void missile_box(s32 l, s32 r, s32 t, s32 b)
{
    s32 bx, by, w = *(volatile u16 *)(sa_gBackgroundsData + 0x1C), h = *(volatile u16 *)(sa_gBackgroundsData + 0x1E);
    volatile u16 *clip = *(volatile u16 *volatile *)(sa_gBackgroundsData + 0x18);
#ifdef REDS_MUT_NO_BLOCKS       /* the soma-reds checks' breakage: they break nothing */
    return;
#endif
    if (OWN)
        return;                                     /* (an owner's souls break no block: 14.13) */
    for (by = (t >> 14) < 0 ? 0 : t >> 14; by <= (b - 1) >> 14; by++)
        for (bx = (l >> 14) < 0 ? 0 : l >> 14; bx <= (r - 1) >> 14; bx++)
            if (bx < w && by < h && clip[by * w + bx]) {
                sa_gCurrentClipdataAffectingAction = CAA_MISSILE;
                sa_ClipdataProcess((u16)(by * 64 + 32), (u16)(bx * 64 + 32));
            }
    sa_gCurrentClipdataAffectingAction = CAA_NONE;
}

/* A whole-pixel place (x, y) more than m px outside the screen (Aria's sub_0806D128 on its +0x42, +0x46). */
static u32 off_screen(s32 x, s32 y, s32 m)
{
    x -= cam_x();
    y -= cam_y();
    return x < -m || x > 240 + m || y < -m || y > 160 + m;
}

/* Aria's hit box of an entity at the whole pixel (x, y): (bx, by, w, h) as its routine or frame gives it, mirrored by
 * its flip bits (cvaos sub_080415A8, read: unflipped x + bx .. x + bx + w - 1, flipped x - bx - w + 1 .. x - bx; the
 * same vertically), inclusive. Put to the station's sprites (combat.c sc_red_hits, in Fusion sub-pixels: Aria's pixel
 * p is 4p .. 4p + 3); its cells' blocks as a missile when `blocks`. Returns the Fusion damage dealt. */
/* Round 5 (m8-soma-souls.md 14.1): whether any sprite's box meets the box l..r, t..b (Fusion sub-pixels), by the
 * test attack_box and boss.c's meets make; when none does, sc_red_hits would deal nothing and is not called (its own
 * work, about 2.5 scanlines a call, measured, made every soul out cost a scanline or more a frame). */
extern volatile u8 sa_gSpriteData[];
/* Lane O3 (m8-soma-souls.md 40.4): moved from 0x03006638 and 0x0300663C, where the mask lay over SIDE_FRAC's slots 4
 * and 5 (0x03006630 + 2k), to lane O's round-5 IWRAM after the per-slot souls (combat.c SLOT_SOUL, 0x03006DC4). */
#define LIVE_MASK (*(volatile u32 *)0x03006DCC)         /* round 5: the sprite slots that exist, this frame's */
#define LIVE_AT (*(volatile u16 *)0x03006DD0)           /* his frame count when LIVE_MASK was taken, + 1 */
/* Lane O4 (m8-soma-souls.md 40.16): the sprites the slot has met already (its mask: one hit a sprite a throw) are
 * passed by too, as attack_box passes them: a box held over a sprite it has hit (the Biphron's fires, a beam) called
 * sc_red_hits, about 2.5 scanlines, every frame for nothing (the Biphron lost frames of Fusion's, measured). */
static u32 any_sprite(s32 l, s32 r, s32 t, s32 b, u32 skip)
{
    u32 i, m;
    if (LIVE_AT != (u16)(S_FRAMES + 1)) {           /* once a frame: which of the 24 slots hold a sprite */
        for (m = 0, i = 0; i < 24; i++)
            if (*(volatile u16 *)(sa_gSpriteData + i * 0x38) & 1)
                m |= 1u << i;
        LIVE_MASK = m;
        LIVE_AT = (u16)(S_FRAMES + 1);
    }
    for (m = LIVE_MASK & ~skip, i = 0; m; i++, m >>= 1) {
        volatile u8 *s = sa_gSpriteData + i * 0x38;
        s32 sx, sy;
        if (!(m & 1))
            continue;
        sx = *(volatile u16 *)(s + 4);
        sy = *(volatile u16 *)(s + 2);
        if (sx + *(volatile s16 *)(s + 0x0E) > r || sx + *(volatile s16 *)(s + 0x10) < l
            || sy + *(volatile s16 *)(s + 0x0A) > b || sy + *(volatile s16 *)(s + 0x0C) < t)
            continue;
        return 1;
    }
    return 0;
}

/* Lane PB (docs/design/m15-playtest-station.md 2; the lead, 2026-11-22: "Make sure missile blocks are weak to all red
 * souls, I was unable to break a missile block with Giant Skeleton"): every box of a red soul is a missile to the
 * cells it covers, as its hit is to the sprites. Before, only the boxes passed `blocks` were (Bomber Armor's and Zombie
 * Soldier's blast, Crow's, Curry's...); the others broke blocks at their middle only, so the Giant Skeleton's skull,
 * whose middle arcs over a two-block wall right before him, passed over a missile block its 32 x 32 box covered, and
 * the souls whose middle never enters a block (a body in contact, a fire that stays by him) broke none (measured by
 * the check soma-reds-missile, both layouts). One kind keeps its own rule (BOX_OWN_RULE): the thrower's small box of
 * the boulder, the dish and the bomb and grenade before their blast, which break at their middle as they fly, the dish
 * after the lead's delay (th_curry) and the blast in its box, as built and checked (soma-reds-thrower).
 * REDS_MUT_BOX_POINT: the rule as before. */
#define BOX_OWN_RULE 2
static u32 aria_box(u32 k, s32 x, s32 y, s32 bx, s32 by, s32 w, s32 h, u32 hf, u32 vf, u32 blocks)
{
    s32 l = hf ? x - bx - w + 1 : x + bx, t = vf ? y - by - h + 1 : y + by;
#ifdef REDS_MUT_BOX_POINT
    if (blocks == 1)
#else
    if (blocks != BOX_OWN_RULE)
#endif
        missile_box(PX(l), PX(l + w), PX(t), PX(t + h));
#ifndef REDS_MUT_HITS_ALWAYS    /* (cost measurements only: every box through sc_red_hits, as in round 4) */
    if (!OWN) {
        extern u32 sc_red_skip(u32 k);             /* (round 6's batch: the wait's sprites, or the mask) */
        if (!any_sprite(l * 4, (l + w - 1) * 4 + 3, t * 4, (t + h - 1) * 4 + 3, sc_red_skip(k)))
            return 0;
    }
#endif
    return sc_red_hits(k, l * 4, (l + w - 1) * 4 + 3, t * 4, (t + h - 1) * 4 + 3);
}

/* Aria's sprite data (souls.c's reading): +4 the frames, 16 B each (+5 the parts, +12 a pointer to them: 12 B each,
 * s8 x, s8 y, +4 sheet x, +5 sheet y (px), +6 w, +7 h, +10 flips: bit 0 vertical, bit 1 horizontal); +12 the
 * animations, a pointer each to a u16 count and from +4 four bytes an entry (the frame, frames shown). */
static const u8 *anim_of(const u8 *sprite, u32 anim) { return rdp(rdp(sprite + 12) + 4 * anim); }
static u32 anim_len(const u8 *sprite, u32 anim, u32 upto)
{
    const u8 *an = anim_of(sprite, anim);
    u32 n = rd16(an), i, acc = 0;
    for (i = 0; i < n && i < upto; i++)
        acc += an[4 + 4 * i + 1];
    return acc;
}
static u32 anim_frame(const u8 *sprite, u32 anim, u32 t)
{
    const u8 *an = anim_of(sprite, anim);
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

/* The tiles of one frame's drawing: each cell of a sheet given a place in the souls' tiles once (the same cell drawn
 * twice shares it). The draw and the VBlank's copy walk the same plan, so they agree on every tile. */
struct Plan {
    u8 n, copy;
    u16 next;
    u8 key[16][4];
    u16 tile[16];
    const u8 *sheet;
    /* round 5 (m8-soma-souls.md 14.1): the pieces of each frame already planned, so that a frame drawn again (a
     * trail, a copy, the same soul out twice) is put without reading its parts and cells again (about a scanline a
     * picture, measured) */
    const u8 *csprite;
    u8 cn, np;
    u8 ckey[12], cfirst[12], ccount[12];
    signed char px[32], py[32];
    u8 pss[32], pfl[32];
    u16 ptile[32];
};
#define PLAN_FRAMES 12
#define PLAN_PIECES 32
#define PLAN_INIT(pl, cp) ((pl).n = 0, (pl).next = (u16)tbase(), (pl).copy = (cp), (pl).cn = 0, (pl).np = 0, \
                           (pl).csprite = 0)

static u32 cell_tile(struct Plan *pl, u32 cx, u32 cy, u32 w8, u32 h8)
{
    u32 i, r, c, w, t;
    for (i = 0; i < pl->n; i++)
        if (pl->key[i][0] == cx && pl->key[i][1] == cy && pl->key[i][2] == w8 && pl->key[i][3] == h8)
            return pl->tile[i];
    if (pl->n >= 16 || pl->next + w8 > tbase() + (T_END - T_FIRST))
        return 0;
    t = pl->next;
    pl->next += (u16)w8;
    pl->key[pl->n][0] = (u8)cx;
    pl->key[pl->n][1] = (u8)cy;
    pl->key[pl->n][2] = (u8)w8;
    pl->key[pl->n][3] = (u8)h8;
    pl->tile[pl->n++] = (u16)t;
    if (pl->copy)
        for (r = 0; r < h8; r++) {
            /* a row of the cell is w8 tiles in a row of the sheet and of the souls' tiles alike: one DMA 3 copy
             * (immediate, 32 bits), as Fusion moves Samus's tiles (round 5, m8-soma-souls.md 14.10: the CPU's copy
             * of Valkyrie's 48 tiles from the cartridge took a few scanlines a frame) */
            const u32 *src = (const u32 *)(pl->sheet + (cy + r) * 0x200 + cx * 0x20);
            volatile u32 *d = VRAM_OBJ + (t + 32 * r) * 8;
#ifndef REDS_MUT_TILES_CPU      /* (cost measurements only: the CPU's copy, as before) */
            *(volatile u32 *)0x040000D4 = (u32)src;
            *(volatile u32 *)0x040000D8 = (u32)d;
            *(volatile u32 *)0x040000DC = 0x84000000u | (w8 * 8);
            (void)c;
            (void)w;
#else
            for (c = 0; c < w8 * 8; c++)
                d[c] = src[c];
            (void)w;
#endif
        }
    return t;
}

/* Round 5 (m8-soma-souls.md 14.1): frame f's entry in the plan's cache, planned on a miss (its cells given tiles, and
 * copied in the tiles' pass); 0xFF when it cannot be kept (the cache full, or a piece's place beyond a byte). */
static u32 plan_frame(struct Plan *pl, const u8 *sprite, u32 f, u32 left, u32 up)
{
    u32 np, n, key = f | (left ? 0x40 : 0) | (up ? 0x80 : 0), c;
    const u8 *parts;
    if (pl->csprite != sprite) {
        pl->csprite = sprite;
        pl->cn = 0;
        pl->np = 0;
    }
    for (c = 0; c < pl->cn; c++)
        if (pl->ckey[c] == key)
            return c;
    if (c >= PLAN_FRAMES)
        return 0xFF;
    pl->ckey[c] = (u8)key;
    pl->cfirst[c] = pl->np;
    pl->ccount[c] = 0;
    parts = frame_parts(sprite, f, &np);
    for (n = 0; n < np; n++) {
        const u8 *p = parts + 12 * n;
        s32 x = (signed char)p[0], y = (signed char)p[1], w = p[6], h = p[7], i, j;
        u32 fl = (p[10] >> 1 & 1) | (p[10] & 1) << 1;
        if (left) {
            x = -(x + w);
            fl ^= 1;
        }
        if (up) {
            y = -(y + h);
            fl ^= 2;
        }
        for (j = 0; j < h; j += 16)
            for (i = 0; i < w; i += 32) {
                s32 pw = w - i > 32 ? 32 : w - i, ph = h - j > 16 ? 16 : h - j;
                s32 px = (fl & 1) ? x + w - i - pw : x + i, py = (fl & 2) ? y + h - j - ph : y + j;
                u32 t = cell_tile(pl, (p[4] + i) >> 3, (p[5] + j) >> 3, pw >> 3, ph >> 3), q;
                if (!t)
                    continue;
                if (pl->np >= PLAN_PIECES || px < -128 || px > 127 || py < -128 || py > 127) {
                    pl->np = pl->cfirst[c];         /* (not kept: drawn by frame_put_v's own walk) */
                    return 0xFF;
                }
                q = pl->np++;
                pl->px[q] = (signed char)px;
                pl->py[q] = (signed char)py;
                pl->pss[q] = (u8)(shape_of(pw, ph) | size_of(pw, ph) << 2);
                pl->ptile[q] = (u16)t;
                pl->pfl[q] = (u8)fl;
                pl->ccount[c]++;
            }
    }
    pl->cn++;
    return c;
}

/* Cache entry c's pieces at the screen place (sx, sy): their OAM entries, written here (`semi`: 0x400, the OAM's
 * semi-transparent mode, or 0). */
static u32 put_cached(struct Plan *pl, u32 c, s32 sx, s32 sy, u32 slot, u32 prio, u32 semi)
{
    u32 i = pl->cfirst[c], e = i + pl->ccount[c], a2 = prio << 10 | prow() << 12;
    for (; i < e && slot < 128; i++) {
        s32 x = sx + pl->px[i], y = sy + pl->py[i];
        u16 *o;
        if (x <= -64 || x >= 240 || y <= -64 || y >= 160)
            continue;
        o = sa_gOamData + 4 * slot++;
        o[0] = (u16)((y & 0xFF) | (u32)(pl->pss[i] & 3) << 14 | semi);
        o[1] = (u16)((x & 0x1FF) | (u32)pl->pfl[i] << 12 | (u32)(pl->pss[i] >> 2) << 14);
        o[2] = (u16)(pl->ptile[i] | a2);
    }
    return slot;
}

/* Frame f of a sprite at the screen place (sx, sy), mirrored when `left` (and upside down when `up`, Aria's +0x58 bit
 * 7): each part as Aria places it, cut into pieces of at most 32 x 16 (two tile rows); the pieces' cells planned (and
 * copied when the plan copies). */
static u32 frame_put_v(struct Plan *pl, const u8 *sprite, u32 f, s32 sx, s32 sy, u32 left, u32 up, u32 slot,
                       u32 prio)
{
    u32 np, n, c = plan_frame(pl, sprite, f, left, up);
    const u8 *parts;
    if (c != 0xFF)
        return pl->copy ? slot : put_cached(pl, c, sx, sy, slot, prio, 0);
    parts = frame_parts(sprite, f, &np);
    for (n = 0; n < np; n++) {
        const u8 *p = parts + 12 * n;
        s32 x = (signed char)p[0], y = (signed char)p[1], w = p[6], h = p[7], i, j;
        u32 fl = (p[10] >> 1 & 1) | (p[10] & 1) << 1;
        if (left) {
            x = -(x + w);
            fl ^= 1;
        }
        if (up) {
            y = -(y + h);
            fl ^= 2;
        }
        for (j = 0; j < h; j += 16)
            for (i = 0; i < w; i += 32) {
                s32 pw = w - i > 32 ? 32 : w - i, ph = h - j > 16 ? 16 : h - j;
                s32 px = (fl & 1) ? x + w - i - pw : x + i, py = (fl & 2) ? y + h - j - ph : y + j;
                u32 t = cell_tile(pl, (p[4] + i) >> 3, (p[5] + j) >> 3, pw >> 3, ph >> 3);
                if (t && !pl->copy)
                    slot = put(slot, sx + px, sy + py, shape_of(pw, ph), size_of(pw, ph), t, fl, prio);
            }
    }
    return slot;
}

/* The same, never upside down. */
static u32 frame_put(struct Plan *pl, const u8 *sprite, u32 f, s32 sx, s32 sy, u32 left, u32 slot, u32 prio)
{
    return frame_put_v(pl, sprite, f, sx, sy, left, 0, slot, prio);
}

/* ---- Axe Armor ---- */

/* The axe's place after its moves of frames 0 .. n, from where it was made, thrown right (1/1024 px): the sum of its
 * speeds v_i = max(V0 - A i, -CAP) (Aria: x += v, then v += a while above the cap; the cap is reached exactly). */
static s32 axe_off(s32 n)
{
#ifdef REDS_MUT_AXE_STRAIGHT    /* the soma-reds check's breakage: the axe never slows or comes back */
    return (n + 1) * AXE_V0;
#endif
    if (n <= AXE_CAP_AT)
        return (n + 1) * (AXE_V0 - AXE_A / 2 * n);
    return (AXE_CAP_AT + 1) * (AXE_V0 - AXE_A / 2 * AXE_CAP_AT) - (n - AXE_CAP_AT) * AXE_CAP;
}

static void axe_step(u32 k, volatile struct Spear *sp)
{
    s32 cx, cy, d;
    if (sp->drawn == 2) {                           /* off the screen at the end of the frame before */
        sp->on = 0;
        return;
    }
    if (sp->drawn)
        sp->age++;
    sp->drawn = 1;
    d = axe_off(sp->age);
    sp->x = sp->dx + (sp->right ? d : -d);
    cx = sp->x >> 10;
    cy = sp->y >> 10;
    missile_box(sp->x, sp->x + 1, sp->y, sp->y + 1);
    aria_box(k, cx, cy, -AXE_HALF, -AXE_HALF, 2 * AXE_HALF, 2 * AXE_HALF, 0, 0, 0);  /* (its facing bit stays clear) */
    if (off_screen(sp->x >> 10, sp->y >> 10, AXE_MARGIN))
        sp->drawn = 2;
}

/* One picture of the axe: its two halves about the whole-pixel place (x, y), turned by angle step s (1/32 turn),
 * with matrix m; `ghost` semi-transparent. */
static u32 axe_put(u32 slot, s32 x, s32 y, u32 s, u32 m, u32 ghost, u32 prio, u32 tile)
{
    s32 a = (s32)(s * AXE_TURN), S = q8(sine16(a)), Cc = q8(sine16(a + 0x4000));
    s32 ox = (8 * S + 128) >> 8, oy = (8 * Cc + 128) >> 8, h;
    x -= cam_x();
    y -= cam_y();
    for (h = 0; h < 2 && slot < 128; h++) {
        s32 cx = h ? x - ox : x + ox, cy = h ? y + oy : y - oy;    /* (0, -8) and (0, 8) of the cell, turned */
        u16 *o;
        if (cx <= -32 || cx >= 240 + 32 || cy <= -16 || cy >= 160 + 16)
            continue;
        o = sa_gOamData + 4 * slot;
        o[0] = (u16)(((cy - 16) & 0xFF) | 0x300 | (ghost ? 0x400 : 0) | (1u << 14));   /* affine, double, wide */
        o[1] = (u16)(((cx - 32) & 0x1FF) | (m << 9) | (2u << 14));                     /* 32 x 16 */
        o[2] = (u16)((tile + 4 * h) | (prio << 10) | (prow() << 12));
        slot++;
    }
    return slot;
}

/* Every axe out, from the first axe slot: the axes, then their copies (3 and 6 frames behind), each matrix by the
 * angle it shows (26-31; a copy with none left is not drawn). */
static u32 axe_draw_all(volatile struct Spear *sp0, u32 slot, u32 prio)
{
    u8 mtx[32];
    u32 k, img, next = OWN ? OWN->mtx0 : AXE_MTX0, last = next + 5;
    for (k = 0; k < 32; k++)
        mtx[k] = 0xFF;
    for (img = 0; img < 3; img++)
        for (k = 0; k < 6; k++) {
            volatile struct Spear *sp = &sp0[k];
            s32 a = sp->age, d = img == 0 ? 0 : img == 1 ? 3 : 6, x, m;
            u32 s;
            if (sp->on != K_AXE || !sp->drawn)
                continue;
#ifndef REDS_MUT_AXE_GHOSTS     /* the soma-reds check's breakage: both copies every frame (opaque on the station) */
            if (img && (u32)(a & 1) != img - 1)
                continue;                           /* each copy on every other frame, by turns */
#endif
            if (img) {
                s32 back = axe_off(a > d ? a - d : 0);
                x = (sp->dx + (sp->right ? back : -back)) >> 10;
                m = a - d + 1;
            } else {
                x = sp->x >> 10;
                m = a;
            }
            s = (u32)(sp->right ? m : -m) & 31;
#ifdef REDS_MUT_AXE_FLAT        /* the soma-reds check's breakage: the axe is not turned */
            s = 0;
#endif
            if (mtx[s] == 0xFF) {
                s32 S = q8(sine16((s32)(s * AXE_TURN))), Cc = q8(sine16((s32)(s * AXE_TURN) + 0x4000));
                if (next > last)
                    continue;
                mtx[s] = (u8)next++;
                sa_gOamData[(mtx[s] * 4 + 0) * 4 + 3] = (u16)Cc;
                sa_gOamData[(mtx[s] * 4 + 1) * 4 + 3] = (u16)S;
                sa_gOamData[(mtx[s] * 4 + 2) * 4 + 3] = (u16)-S;
                sa_gOamData[(mtx[s] * 4 + 3) * 4 + 3] = (u16)Cc;
            }
            slot = axe_put(slot, x, sp->y >> 10, s, mtx[s], img != 0, prio, tbase());
        }
    return slot;
}

/* The axe's 32 x 32 cell: rows 0-1 at T_FIRST (and + 32), rows 2-3 at T_FIRST + 4 (and + 36). */
static void axe_transfer(void)
{
    u32 np, r, c, w;
    const u8 *p = frame_parts(sprite_of(AXE_GFX), AXE_FRAME, &np), *sheet = sheet_of(AXE_GFX);
    for (r = 0; r < 4; r++)
        for (c = 0; c < 4; c++) {
            const u32 *src = (const u32 *)(sheet + ((p[5] >> 3) + r) * 0x200 + ((p[4] >> 3) + c) * 0x20);
            volatile u32 *d = VRAM_OBJ + (tbase() + 4 * (r >> 1) + 32 * (r & 1) + c) * 8;
            for (w = 0; w < 8; w++)
                d[w] = src[w];
        }
}

/* ---- Skull Archer ---- */

/* vy: bits 0-7 the arrow's state (0 not loosed, 1 flying, 2 stuck in a sprite, 3 gone), bits 8-15 frames it stays */
static void archer_step(u32 k, volatile struct Spear *sp)
{
    const u8 *spr = sprite_of(ARCHER_GFX);
    u32 st = (u32)sp->vy & 0xFF, left = (u32)sp->vy >> 8 & 0xFF;
    if (sp->drawn)
        sp->age++;
    sp->drawn = 1;
    if (st == 0 && sp->age == anim_len(spr, 0, ARCHER_SHOT)) {
        sp->dx = sp->x;                             /* loosed from the archer's place */
        sp->dy = sp->y;
        st = 1;
#ifndef SOMA_SND_MUT_REDS4
        soma_snd_soul(0xC8, 0);                     /* round 5 (14.9): Aria's arrow, sub_08028BC4 */
#endif
    }
    if (st == 1) {
        s32 ax, ay;
        u32 before = (*hmask(k));
        sp->dx += sp->right ? ARROW_V : -ARROW_V;
        ax = sp->dx >> 10;
        ay = sp->dy >> 10;
        aria_box(k, ax, ay, 8, -1, 2, 2, !sp->right, 0, 1);   /* 0x0202FF08: 2 x 2, 8 px before it */
#ifndef REDS_MUT_ARROW_ON       /* the soma-reds check's breakage: the arrow flies on through what it meets */
        if ((*hmask(k)) != before) {
            st = 2;
            left = ARROW_STUCK;
        }
#else
        (void)before;
#endif
        if (off_screen(ax, ay, ARROW_MARGIN))
            st = 3;
    } else if (st == 2) {
        if (left == 0)
            st = 3;
        else
            left--;
    }
    sp->vy = (s32)(st | left << 8);
    if (sp->age >= anim_len(spr, 0, 0xFF) && (st == 0 || st == 3))
        sp->on = 0;
}

/* ---- Killer Fish ---- */

/* x, y its place; dx, dy where it was made (a door shifts all four). Its jump is a closed form of the frames since it
 * began (Aria's sub_0806D3D8: v += a, capped at 8 px a frame, then the move). */
static s32 fish_jump_y(s32 n)
{
    s32 i, v = FISH_VY0, y = 0;
    for (i = 0; i < n; i++) {
        v += FISH_G;
        if (v > FISH_CAP)
            v = FISH_CAP;
        y += v;
    }
    return y;
}

static u32 fish_swim(u32 k, volatile struct Spear *sp, s32 n);     /* Lane O5 (40.32, below) */
static u32 fish_swims(u32 k);

static void fish_step(u32 k, volatile struct Spear *sp)
{
    u32 j = anim_len(sprite_of(FISH_GFX), 1, 0xFF);
    s32 n;
    if (sp->drawn >= 2) {                           /* off the screen (or, Lane O5, at a wall) the frame before */
        sp->on = 0;
        return;
    }
    if (sp->drawn)
        sp->age++;
    sp->drawn = 1;
    n = (s32)sp->age - (s32)j;                      /* its moves so far (the jump begins at its animation's end) */
    if (n >= 0 && fish_swim(k, sp, n))
        return;                                     /* Lane O5 (40.32): in water at its animation's end it swims */
#ifndef SOMA_SND_MUT_REDS4
    if (n == 0) {                                   /* round 5 (14.9): Aria's leap, 0x1AD and 0xDB */
        soma_snd_soul(0x1AD, 0);
        soma_snd_soul(0xDB, 0);
    }
#endif
#ifdef REDS_MUT_FISH_STILL      /* the soma-reds check's breakage: the fish never leaps */
    n = 0;
#endif
    if (n > 0) {
        sp->x = sp->dx + (sp->right ? FISH_VX : -FISH_VX) * n;
        sp->y = sp->dy + fish_jump_y(n);
    }
    missile_box(sp->x, sp->x + 1, sp->y, sp->y + 1);
    /* its box (0x2030F0E8: 48 x 32 about it), mirrored by its facing (Aria's, against his) and, leaping, upside down.
     * Lane O, round 6 (m8-soma-souls.md 41.6; the lead: "Killer Fish should only hurt when it swims in water"): Aria's
     * box is off through the wait and the leap (+0x72 bit 1, measured 40.32) and on only while it swims (fish_swim), so
     * the leap hurts nothing; the blocks its path meets break as before (souls.c's missile rule, not Aria's). */
#ifdef REDS_MUT_FISH_LEAP_HITS  /* the soma-reds6 check's breakage: the leap hurts, as rounds 4 and 5 built it */
    aria_box(k, sp->x >> 10, sp->y >> 10, -24, -16, 48, 32, sp->right, n >= 0, 0);
#endif
    if (off_screen(sp->x >> 10, sp->y >> 10, FISH_MARGIN))
        sp->drawn = 2;
}

/* ---- Blue Crow ---- */

/* Its place by its age a (its count d = 50 - a): r = 60 sin(d x 0x28F) (whole pixels, toward 0), the angle from 0x1000
 * (he faces right) or 0x7000 turning -0x147 or +0x147 a frame (once before the first place), about his place 18 px up. */
static void crow_place(volatile struct Spear *sp, s32 *x, s32 *y)
{
    s32 d = CROW_LIFE - (s32)sp->age, r = sine16(d * CROW_PHASE) * 60, a;
    r = r >= 0 ? r >> 16 : -((-r) >> 16);
#ifdef REDS_MUT_CROW_STILL      /* the soma-reds check's breakage: the crow stays over his head */
    r = 0;
#endif
    a = sp->right ? 0x1000 - CROW_TURN * ((s32)sp->age + 1) : 0x7000 + CROW_TURN * ((s32)sp->age + 1);
    *x = S_X + ((r * sine16(a + 0x4000)) >> 6);
    *y = S_Y + ((r * sine16(a)) >> 6) - PX(CROW_UP);
}

/* Its frame's box (the sprite frame's +8: s8 x, s8 y, u8 w, u8 h; none when 0), mirrored as it faces. */
static const u8 *frame_box(const u8 *sprite, u32 f) { return rdp(rdp(sprite + 4) + 16 * f + 8); }

static void crow_step(u32 k, volatile struct Spear *sp)
{
    const u8 *spr = sprite_of(CROW_GFX), *b;
    s32 x, y;
    if (sp->drawn)
        sp->age++;
    sp->drawn = 1;
    if (sp->age > CROW_LIFE) {
        sp->on = 0;
        return;
    }
    crow_place(sp, &x, &y);
    sp->x = sp->dx = x;
    sp->y = sp->dy = y;
    b = frame_box(spr, anim_frame(spr, CROW_ANIM, sp->age));
    if (b)
        aria_box(k, x >> 10, y >> 10, (signed char)b[0], (signed char)b[1], b[2], b[3], sp->right, 0, 1);
}

/* ---- the shared thrower's variants (Rock Armor 0, Waiter Skeleton 1, Bomber Armor 2, Giant Skeleton 4, Zombie
 * Soldier 5; cvaos Skill_Skeleton_..._BomberArmor_Use 0x08025784, read; each measured: m8-soma-souls.md 7.7) ----
 *
 * The variant's record (soma_a_thrower, 24 B): +0 vx, +4 vy, +8 gravity (16.16), +0xC soul graphics entry, +0xD sprite
 * frame, +0xE animation (flag 0x01), +0x12 flags, +0x14 turn a frame (0x80). Flags: 0x80 turning; 0x200 the box of
 * the sprite frame, 0x60 the blast's 56 x 40 (live from the blast), else 16 x 16; 0x02 a move that meets the room
 * (walls stop it across; the floor: 0x10 breaks it, 0x420 stops it across), 0x04 the same move bouncing (a wall turns
 * it back; the floor: half its speed back up while it fell faster than 1 px a frame, else it stops across), neither:
 * through walls; 0x60 a blast 80 frames after the throw (then 2 frames, 16 more, gone); 0x400 it rests until 200
 * frames after the throw (shown every other frame for the last 16). The moving rule: v += a (each capped at 8 px a
 * frame), then the move, from the frame after the throw (the throw's frame makes it).
 *
 * The room on the station is Fusion's clipdata (sa_ClipdataProcessForSamus's solid bit) at Aria's probe points
 * (cvaos sub_0806C828 with the table the thrower passes, read: 0x084F1388, or 0x084F139C with flag 0x400; +0 the side
 * probes' count, +2 the ceiling probe's y, +4 the floor's, +6 the sides' x, +8 their y): moving across, a side probe
 * in a solid cell puts it back out of the cell (its fraction kept); moving up, the ceiling probe; else the floor
 * probe, which sets its vertical speed 0 and puts it on the cell (its pixel the last free one above).
 *
 * The slot: x, y its place; vy: bits 0-15 its vertical speed (1/256 px a frame), 16-23 its count (+0xD), 24-26 its
 * state (1 flying, 2 and 4 the blast, 3 gone the next frame), bit 27 stopped across, bit 28 turned back by a wall. */
/* Lane O3 (m8-soma-souls.md 40.3): its later songs, each where the routine plays it (cvaos, read; Aria measured in the
 * room of 0x8001 with tools/spikes/soma-mode/sound_probe.py): 0xD7 as the blast goes off (flags 0x60: Zombie Soldier
 * and Bomber Armor, frame 80), 0xD3 as the floor breaks it (flag 0x10: Rock Armor, frame 45 there), 0x11B as it bounces
 * off the floor falling faster than 1 px a frame (flag 0x04: Zombie Soldier, frame 37 there). The routine's 0xD2 (with
 * the mud's particle) is reached only with flag 0x100 and no room move, which no variant it runs has (Mudman's 0x101
 * runs SkillArachneUse, whose own 0xD2 is built: 14.5). */
#define SND_TH_BLAST 0xD7
#define SND_TH_BREAK 0xD3
#define SND_TH_BOUNCE 0x11B
#ifdef REDS_MUT_TH_SONGS        /* the soma-reds5b check's breakage: none of these, as before */
#define th_song(id) ((void)0)
#else
#define th_song(id) soma_snd_soul(id, 0)
#endif
#define TH_VY(v) ((s32)(s16)((u32)(v) & 0xFFFF))
extern void sight_soul(u32 bit, s32 x, s32 y);           /* Lane O, round 6 (sight.c): what the enemies see */
#define SG_DRAW 1
#define SG_HIDE 2
#define SG_STOP 4
#define SG_NEG 8
#define TH_D(v) ((u32)(v) >> 16 & 0xFF)
#define TH_ST(v) ((u32)(v) >> 24 & 7)
#define TH_STOP (1u << 27)
#define TH_BACK (1u << 28)

static const u8 *th_variant(void) { return soma_a_thrower + 24 * rd16(sa_aria_red_souls + reds_soul() * 16 + 0xE); }
static u32 th_flags(const u8 *v) { return rd16(v + 0x12); }

static u32 solid_px(s32 x, s32 y)
{
    if (x < 0 || y < 0)
        return 0;
    return (sa_ClipdataProcessForSamus((u16)(y * 4), (u16)(x * 4)) >> 24) & 1;
}

/* Lane PB (aria_box, docs/design/m15-playtest-station.md 2): a red soul's object that meets a wall (its side probe,
 * whole pixels px, py) gives the wall's cell a missile's hit before it turns, stops, bounces or goes, so a missile
 * block it strikes breaks (Aria's walls it meets this way are its own breakable ones, which take its hit). */
static void wall_hit(s32 px, s32 py)
{
#ifndef REDS_MUT_BOX_POINT
    missile_box(PX(px), PX(px) + 1, PX(py), PX(py) + 1);
#else
    (void)px;
    (void)py;
#endif
}

/* One move of Aria's sub_0806C828 with the probe table p: returns its flags (1 left wall, 2 right wall, 4 ceiling, 8
 * floor). vx, vy in 1/1024 px a frame (vy updated: 0 on a ceiling or the floor). */
/* Lane PB (the lead, 2026-11-23: "Mandragora and Bomber Armor, as \"power bombs\" shouldn't break missile blocks, only
 * reveal them"): `hit` 0 for Bomber Armor's bomb, whose walls take no missile's hit (th_step). */
static u32 th_move_hit(volatile struct Spear *sp, const u8 *p, s32 vx, s32 *vy, u32 hit);
static u32 th_move(volatile struct Spear *sp, const u8 *p, s32 vx, s32 *vy)
{
    return th_move_hit(sp, p, vx, vy, 1);
}

static u32 th_move_hit(volatile struct Spear *sp, const u8 *p, s32 vx, s32 *vy, u32 hit)
{
    s32 n = (s16)rd16(p), top = (s16)rd16(p + 2), bot = (s16)rd16(p + 4), side = (s16)rd16(p + 6), i, x, y;
    u32 r = 0;
    sp->x += vx;
    x = sp->x >> 10;
    y = sp->y >> 10;
    for (i = 0; i < n && vx; i++) {
        s32 py = y + (s16)rd16(p + 8 + 2 * i), px = vx < 0 ? x - side : x + side;
        if (solid_px(px, py)) {
            s32 d = vx < 0 ? ((px | 15) + 1) - px : (px & ~15) - 1 - px;     /* out of the cell, whole pixels */
            if (hit)
                wall_hit(px, py);                    /* lane PB: the wall it meets takes a missile's hit */
            sp->x += PX(d);
            r |= vx < 0 ? 1 : 2;
            break;
        }
    }
    sp->y += *vy;
    x = sp->x >> 10;
    y = sp->y >> 10;
    if (*vy < 0) {
        if (solid_px(x, y + top)) {
            sp->y += PX(((y + top) | 15) + 1 - (y + top));
            *vy = 0;
            r |= 4;
        }
    } else if (solid_px(x, y + bot)) {
        sp->y += PX(((y + bot) & ~15) - 1 - (y + bot));
        *vy = 0;
        r |= 8;
    }
    return r;
}

/* The lead, 2026-11-19 (00-lead-directives.md, "round 4's lane questions", d14ef30: "it's box, but also any power bomb
 * blocks on screen. Logic change included."): Bomber Armor's blast (the variant with the white flash, flag 0x20) also
 * breaks every Power Bomb block on the screen, as Fusion's power bomb breaks one: each cell in the camera's view whose
 * clip is a Power Bomb block (its behaviour mf CLIP_BEHAVIOR_POWER_BOMB_BLOCK_NEVER_REFORM, 25; the room's behaviour
 * table at gTilemapAndClipPointers + 8) goes through Fusion's ClipdataProcess with the power bomb's action
 * (CAA_POWER_BOMB): BlockCheckClipdataAction's path, the one mf PowerBombExplosion's BlockApplyClipdataAction takes for
 * the cells its blast covers (read), and combat.c's Mandragora's. Only those blocks: a bomb block or a hidden one on
 * screen stays (the lead named the Power Bomb blocks). Once, when the blast goes off. */
#define CAA_POWER_BOMB 9
#define BEH_PB_BLOCK 25
/* Lane PB: the cells of a box (1/1024 px) through Fusion's ClipdataProcess with the power bomb's action, as
 * missile_box does with the missile's: a missile block is revealed (mf block.c BlockCheckRevealOrDestroyNonBombBlock),
 * a Power Bomb or bomb block breaks. */
static void th_pb_box(s32 l, s32 r, s32 t, s32 b)
{
    s32 bx, by, w = *(volatile u16 *)(sa_gBackgroundsData + 0x1C), h = *(volatile u16 *)(sa_gBackgroundsData + 0x1E);
    volatile u16 *clip = *(volatile u16 *volatile *)(sa_gBackgroundsData + 0x18);
    if (OWN)
        return;
    for (by = (t >> 14) < 0 ? 0 : t >> 14; by <= (b - 1) >> 14; by++)
        for (bx = (l >> 14) < 0 ? 0 : l >> 14; bx <= (r - 1) >> 14; bx++)
            if (bx < w && by < h && clip[by * w + bx]) {
                sa_gCurrentClipdataAffectingAction = CAA_POWER_BOMB;
                sa_ClipdataProcess((u16)(by * 64 + 32), (u16)(bx * 64 + 32));
            }
    sa_gCurrentClipdataAffectingAction = CAA_NONE;
}

static void th_screen_pb(void)
{
    s32 w = *(volatile u16 *)(sa_gBackgroundsData + 0x1C), h = *(volatile u16 *)(sa_gBackgroundsData + 0x1E);
    s32 bx, by, x0 = cam_x() >> 4, y0 = cam_y() >> 4, x1 = (cam_x() + 239) >> 4, y1 = (cam_y() + 159) >> 4;
    volatile u16 *clip = *(volatile u16 *volatile *)(sa_gBackgroundsData + 0x18);
    const u16 *beh = *(const u16 *volatile *)(sa_gTilemapAndClipPointers + 8);
#ifdef REDS_MUT_BOMBER_NO_PB    /* the soma-reds-thrower check's breakage: the blast breaks no Power Bomb block */
    return;
#endif
    if (OWN)
        return;
    for (by = y0 < 0 ? 0 : y0; by <= y1 && by < h; by++)
        for (bx = x0 < 0 ? 0 : x0; bx <= x1 && bx < w; bx++) {
            u32 c = clip[by * w + bx];
            if (c && !(c & 0x8000) && beh[c] == BEH_PB_BLOCK) {
                sa_gCurrentClipdataAffectingAction = CAA_POWER_BOMB;    /* (ClipdataProcess clears it each call) */
                sa_ClipdataProcess((u16)(by * 64 + 32), (u16)(bx * 64 + 32));
            }
        }
    sa_gCurrentClipdataAffectingAction = CAA_NONE;
}

/* Lane O-c, round 6's playtest batch (m8-soma-souls.md 42.10; the lead, 2026-11-21: "Curry should break breakable
 * blocks when it lands on them (compare to Aria behavior, there's a delay on the breakage ...)"). Aria, measured
 * (tools/spikes/soma-souls/curry_aria.py, the breakable floor of 04-04): the dish's 16 x 16 box meets the wall on the
 * frame it lands and again every 41 frames while it rests (its hit wait 40, 42.8); the wall has HP 3, so its fourth
 * meeting, 123 frames after the landing, breaks it, and the dish falls through. Then the lead (2026-11-21, "the
 * playtest batch's questions answered"): "Curry: Make it break after 41 frames instead" -- one of Aria's spacings, not
 * its three. The station's blocks have no HP: the dish that has rested CURRY_BREAK frames on a floor puts the cells its
 * box covers (Aria's box: the floor's top row under it, and a wall it rests against) through a missile's action once
 * (missile_box, the red souls' rule), so the blocks a missile breaks go and the dish falls where the floor went. CURRY:
 * a byte per spear slot (k < 6), the frames it has rested + 1 (1 on the landing frame), 0 while it is not resting; set
 * 0 on the throw's frame. */
#define CURRY ((volatile u8 *)0x03006F41)               /* 0x03006F41-0x03006F46 (lane O's batch range, r6-ram.md) */
#ifdef REDS_MUT_CURRY_ARIA      /* the soma-reds-thrower check's breakage: Aria's own delay, before the lead's 41 */
#define CURRY_BREAK 123                                  /* Aria's: 3 x 41 frames, the landing to the fourth meeting */
#else
#define CURRY_BREAK 41                                   /* the lead's: one of Aria's meetings, 41 frames on */
#endif
static void th_curry(u32 k, volatile struct Spear *sp, s32 cx, s32 cy)
{
    u32 c;
    s32 l;
    if (OWN || k >= 6)
        return;
    if (!solid_px(cx, cy + (s16)rd16(soma_a_th_probe_rest + 4) + 1)) {    /* (its floor probe's pixel + 1) */
        CURRY[k] = 0;
        return;
    }
    c = CURRY[k];
    if (c >= 0xFF)
        return;
    CURRY[k] = (u8)++c;
#ifdef REDS_MUT_CURRY_NOW       /* the soma-reds-thrower check's breakage: the blocks go on the landing frame */
    if (c != 1)
        return;
#else
    if (c != CURRY_BREAK + 1)
        return;
#endif
    l = sp->right ? cx - 8 : cx - 7;                    /* 0x1010F8F8 mirrored as aria_box mirrors it */
    missile_box(PX(l), PX(l + 16), PX(cy - 8), PX(cy + 8));
}

/* Lane O, round 6 (m8-soma-souls.md 41.7; the lead: "Use Fusion's explosion for the blasts"): as a blast goes off
 * (Zombie Soldier's grenade, Bomber Armor's bomb: flags 0x60), Fusion's own explosion at the middle of its box
 * (0x2838E2E4: 56 x 40 from (-28, -30)): mf ParticleSet with PE_0xD, ParticleSuperMissileExplosionNoScreenShake, a
 * super missile's explosion with no sound or shake of its own (read), its tiles and row Fusion's common particle ones
 * (mf particle_data.c: row 3), so the red souls' row 2 is not touched. **Readings:** one explosion for Aria's sixteen
 * frames of sparks and fire (40.33); Aria's own song 0xD7 is the blast's sound (lane O3's); the other effects of Aria's
 * common sheet (Needles' burst, Flame Demon's, the Gladiator's end, the fish's splash) stay out. */
#define PE_EXPLOSION 0x0D
extern void sa_f_ParticleSet(u16 y, u16 x, u8 effect);
static void th_explode(volatile struct Spear *sp)
{
#ifdef REDS_MUT_TH_NO_EXPLOSION /* the soma-reds6 check's breakage: no explosion */
    return;
#endif
    if (OWN)
        return;
    sa_f_ParticleSet((u16)(((sp->y >> 10) - 10) * 4), (u16)((sp->x >> 10) * 4), PE_EXPLOSION);
}

static void th_step(u32 k, volatile struct Spear *sp)
{
    const u8 *v = th_variant();
    u32 fl = th_flags(v), w = (u32)sp->vy, st = TH_ST(w), d = TH_D(w), stop = w & TH_STOP, back = w & TH_BACK;
    s32 vy = TH_VY(w) << 2, g = (s32)rd32(v + 8) >> 6, cx, cy;
    if (st == 3) {
        sp->on = 0;
        return;
    }
    if (sp->drawn)
        sp->age++;
    if (!sp->drawn) {                               /* the throw's frame: made, not moved */
        sp->drawn = 1;
        st = 1;
        vy = (s32)rd32(v + 4) >> 6;
        d = (fl & 0x60) ? TH_BLAST_WAIT : (fl & 0x400) ? TH_REST : 0;
        if ((fl & 0x400) && !OWN && k < 6)
            CURRY[k] = 0;                           /* (42.10) not resting yet */
    } else if (st == 1) {
        if ((fl & 0x60) && --d == 0) {
#ifndef REDS_MUT_BOMBER_OLD_BLAST   /* the soma-reds-thrower check's breakage: Bomber Armor's own blast, as before */
            /* Lane O, round 6's playtest batch (42.2): Bomber Armor's bomb (flag 0x20) is a Power Bomb, Fusion's own
             * (combat.c sc_pb_blast: the slot becomes its blast); its own blast below only when that does not start */
            if ((fl & 0x20) && !OWN) {
                extern u32 sc_pb_blast(u32 k);
                if (sc_pb_blast(k))
                    return;
            }
#endif
            st = 2;                                 /* the blast: its box from now */
            d = 2;
            th_song(SND_TH_BLAST);
            th_explode(sp);                         /* Lane O, round 6 (41.7): Fusion's own explosion */
            if (fl & 0x20)
                th_screen_pb();                     /* Bomber Armor's: the screen's Power Bomb blocks too */
        } else if (fl & 0x400) {
            if (d && --d == 0)
                st = 3;
        }
        {
            s32 vx = stop ? 0 : (s32)rd32(v) >> 6, before = vy;
            if ((sp->right != 0) == (back != 0))
                vx = -vx;
            if (fl & 0x06) {
                u32 r;
                vy += g;
                if (vy > TH_CAP)
                    vy = TH_CAP;
                r = th_move_hit(sp, (fl & 0x400) ? soma_a_th_probe_rest : soma_a_th_probe, vx, &vy,
#ifndef REDS_MUT_PB_MISSILE     /* soma-reds-missile's breakage: Bomber Armor's bomb a missile to blocks, as before */
                                !(fl & 0x20)        /* (lane PB: Bomber Armor's bomb hits no wall as a missile) */
#else
                                1
#endif
                                );
                if (fl & 0x02) {
                    if (r & 3)
                        stop = TH_STOP;
                    if ((r & 8) && (fl & 0x10)) {
                        st = 3;
                        th_song(SND_TH_BREAK);
                    }
                    if ((r & 8) && (fl & 0x420))
                        stop = TH_STOP;
                } else {
                    if (r & 3)
                        back ^= TH_BACK;
                    if (r & 8) {
#ifndef REDS_MUT_TH_NO_BOUNCE   /* the soma-reds check's breakage: the grenade never bounces */
                        if (before > 1024) {
                            vy = -(before / 2);
                            th_song(SND_TH_BOUNCE);
                        } else
#endif
                            stop = TH_STOP;
                    }
                }
            } else {
                vy += g;
                if (vy > TH_CAP)
                    vy = TH_CAP;
                sp->x += vx;
                sp->y += vy;
            }
        }
    } else if (st == 2) {
        if (d == 0) {
            d = 16;                                 /* (Aria's second white flash here, not built) */
            st = 4;
        } else {
            d--;
        }
    } else if (st == 4) {
        if (d == 0)
            st = 3;
        else
            d--;
    }
    cx = sp->x >> 10;
    cy = sp->y >> 10;
    if (fl & 0x60) {
#ifdef REDS_MUT_BOMBER_NO_BOX   /* the soma-reds-thrower check's breakage: Bomber Armor's blast keeps no box */
        if (fl & 0x20)
            ;
        else
#endif
        if (st == 2 || st == 4 || (st == 3 && TH_ST(w) == 4)) {
#ifndef REDS_MUT_PB_MISSILE
            if (fl & 0x20) {                        /* lane PB: Bomber Armor's own blast (when Fusion's did not start)
                                                     * is a power bomb to the cells of its box, as Fusion's: it reveals
                                                     * a missile block and breaks Power Bomb and bomb blocks */
                s32 l = !sp->right ? cx + 28 - 56 + 1 : cx - 28, t = cy - 30;
                th_pb_box(PX(l), PX(l + 56), PX(t), PX(t + 40));
                aria_box(k, cx, cy, -28, -30, 56, 40, !sp->right, 0, BOX_OWN_RULE);
            } else
#endif
            aria_box(k, cx, cy, -28, -30, 56, 40, !sp->right, 0, 1);       /* 0x2838E2E4, live from the blast */
        }
    } else {
        if (fl & 0x200) {
            const u8 *spr = sprite_of(v[0xC]), *b = frame_box(spr, v[0xD]);
            if (b)
                aria_box(k, cx, cy, (signed char)b[0], (signed char)b[1], b[2], b[3], !sp->right, 0, 0);
        } else {
            aria_box(k, cx, cy, -8, -8, 16, 16, !sp->right, 0, BOX_OWN_RULE);   /* 0x1010F8F8 */
        }
        if (st == 1
#ifndef REDS_MUT_PB_MISSILE
            && !(fl & 0x20)                         /* lane PB: Bomber Armor's bomb, a power bomb, breaks no missile
                                                     * block as it flies */
#endif
            )
            missile_box(sp->x, sp->x + 1, sp->y, sp->y + 1);
#ifndef REDS_MUT_CURRY_NONE     /* the soma-reds-thrower check's breakage: the resting dish breaks nothing */
        if ((fl & 0x400) && st == 1 && stop)
            th_curry(k, sp, cx, cy);                /* (42.10) the resting dish's blocks, after Aria's delay */
#endif
    }
    if (st != 3 && off_screen(cx, cy, TH_MARGIN))
        st = 3;
    /* Lane O, round 6 (sight.c, m8-soma-souls.md 41.1): the Waiter Skeleton's dish (the variant that rests, flag
     * 0x400) draws the chosen sprites while it is out: its place, at the floor its rest probe stands on */
    if ((fl & 0x400) && st != 3 && !OWN)
        sight_soul(SG_DRAW, cx, cy + (s16)rd16(soma_a_th_probe_rest + 4) + 1);
    sp->vy = (s32)(((u32)(vy >> 2) & 0xFFFF) | d << 16 | st << 24 | stop | back);
}

/* ---- Siren (cvaos SkillSirenUse 0x08026368, read; measured: m8-soma-souls.md 7.8) ----
 * A note 8 px in front and 26 px up, 1 px a frame forward and a vertical speed of the sine of its angle (1 px a
 * frame at most), the angle from a chance start turning 0x400 a frame (one wave each 64 frames), moved from the throw's
 * frame; its 8 x 8 box (unmirrored: its facing bit is cleared); 16 px off the screen it goes the next frame. Its picture
 * entry 0's frame 2 or 3 by chance. vy: bits 0-15 its angle, bit 16 the frame, 24-26 2 = gone the next frame. */
static void siren_step(u32 k, volatile struct Spear *sp)
{
    u32 w = (u32)sp->vy, a = w & 0xFFFF;
    if ((w >> 24 & 7) == 2) {
        sp->on = 0;
        return;
    }
    if (sp->drawn)
        sp->age++;
    sp->drawn = 1;
    sp->x += sp->right ? 1024 : -1024;
#ifndef REDS_MUT_SIREN_FLAT     /* the soma-reds check's breakage: the note flies straight */
    sp->y += sine16((s32)(s16)a) >> 6;
#endif
    a = (a + SIREN_TURN) & 0xFFFF;
    missile_box(sp->x, sp->x + 1, sp->y, sp->y + 1);
    aria_box(k, sp->x >> 10, sp->y >> 10, -4, -4, 8, 8, 0, 0, 0);     /* 0x0808FCFC */
    sp->vy = (s32)(a | (w & 0x10000) | (off_screen(sp->x >> 10, sp->y >> 10, SIREN_MARGIN) ? 2u << 24 : 0));
}

/* ---- Durga (cvaos SkillDurgaUse 0x0802B808, read; measured: 7.8) ----
 * A katana 8 px in front and 26 px up, 4 px a frame forward, moved from the throw's frame; its box its frame's (32 x
 * 8), mirrored as it faces; more than 32 px off the screen it is deleted at once (that frame it meets nothing). */
static void durga_step(u32 k, volatile struct Spear *sp)
{
    const u8 *b;
    if (sp->drawn)
        sp->age++;
    sp->drawn = 1;
    sp->x += sp->right ? DURGA_V : -DURGA_V;
    if (off_screen(sp->x >> 10, sp->y >> 10, DURGA_MARGIN)) {
        sp->on = 0;
        return;
    }
    missile_box(sp->x, sp->x + 1, sp->y, sp->y + 1);
    b = frame_box(sprite_of(DURGA_GFX), DURGA_FRAME);
    if (b)
        aria_box(k, sp->x >> 10, sp->y >> 10, (signed char)b[0], (signed char)b[1], b[2], b[3], !sp->right, 0, 0);
}

static u32 one_plan(struct Plan *pl, volatile struct Spear *sp0, u32 kind, u32 slot, u32 prio)
{
    u32 k;
    for (k = 0; k < 6; k++) {
        volatile struct Spear *sp = &sp0[k];
        if (sp->on != kind || !sp->drawn)
            continue;
        if (kind == K_SIREN)
            slot = frame_put(pl, sprite_of(SIREN_GFX), SIREN_FRAME + ((u32)sp->vy >> 16 & 1),
                             (sp->x >> 10) - cam_x(), (sp->y >> 10) - cam_y(), 0, slot, prio);
        else
            slot = frame_put(pl, sprite_of(DURGA_GFX), DURGA_FRAME, (sp->x >> 10) - cam_x(), (sp->y >> 10) - cam_y(),
                             !sp->right, slot, prio);
    }
    return slot;
}

/* ---- the hooks ---- */

/* souls.c souls_red_begin: slot sp of kind `kind` thrown (its `right` set, MP paid); hx, hy his whole pixel. */
/* Round 5 (m8-soma-souls.md 14.9): round 4's souls' songs, each read in its routine: at the throw, the frame after the
 * press as Aria's entity's first update (the axe 0xE3, the fish 0x19C, the crow 0xEE, Durga 0xC7, the thrower's variants
 * their +0x10, the Siren one of two from 0x084F13A6 by the chance that picks its frame); later ones in their steps. */
extern const u8 soma_a_siren_songs[];                    /* cvaos 0x084F13A6: u16 x 2 */
static void reds_throw_song(volatile struct Spear *sp, u32 kind)
{
    u32 id = kind == K_AXE ? 0xE3 : kind == K_FISH ? 0x19C : kind == K_CROW ? 0xEE : kind == K_DURGA ? 0xC7 : 0;
    if (kind == K_THROW)
        id = rd16(th_variant() + 0x10);
    else if (kind == K_SIREN)
        id = rd16(soma_a_siren_songs + 2 * ((u32)sp->vy >> 16 & 1));
    if (id)
        soma_snd_soul(id, 1);
}

void reds_begin(volatile struct Spear *sp, u32 kind, s32 hx, s32 hy)
{
    if (kind == K_AXE) {
        sp->x = sp->dx = hx;
        sp->y = sp->dy = hy - PX(AXE_UP);
    } else if (kind == K_ARCHER) {
        sp->x = sp->dx = hx + (sp->right ? -PX(ARCHER_BACK) : PX(ARCHER_BACK));
        sp->y = sp->dy = hy - PX(ARCHER_UP);
    } else if (kind == K_FISH) {
        sp->x = sp->dx = hx + (sp->right ? PX(FISH_FRONT) : -PX(FISH_FRONT));
        sp->y = sp->dy = hy - PX(FISH_UP);
    } else if (kind == K_THROW) {
        sp->x = sp->dx = hx + (sp->right ? PX(TH_FRONT) : -PX(TH_FRONT));
        sp->y = sp->dy = hy - PX(TH_UP);
    } else if (kind == K_SIREN) {
        u32 r = (u32)S_FRAMES * 0x9E37u;            /* Aria: RandomNumberGenerator for its angle and its frame */
        sp->x = sp->dx = hx + (sp->right ? PX(SIREN_FRONT) : -PX(SIREN_FRONT));
        sp->y = sp->dy = hy - PX(SIREN_UP);
        sp->vy = (s32)((r >> 4 & 0xFFFF) | (r >> 20 & 1) << 16);
    } else if (kind == K_DURGA) {
        sp->x = sp->dx = hx + (sp->right ? PX(DURGA_FRONT) : -PX(DURGA_FRONT));
        sp->y = sp->dy = hy - PX(DURGA_UP);
    } else if (kind >= K_GHOST) {
        extern void reds5_begin(volatile struct Spear *sp, u32 kind, s32 hx, s32 hy);
        reds5_begin(sp, kind, hx, hy);              /* round 5 (below) */
    }
#ifndef SOMA_SND_MUT_REDS4      /* the soma-reds5 check's breakage: round 4's souls silent, as before */
    if (kind < K_GHOST)
        reds_throw_song(sp, kind);                  /* round 5 (14.9) */
#endif
}

/* souls.c souls_red_step: one frame of slot k. */
void reds_step(u32 k, volatile struct Spear *sp)
{
    if (sp->on == K_AXE)
        axe_step(k, sp);
    else if (sp->on == K_ARCHER)
        archer_step(k, sp);
    else if (sp->on == K_FISH)
        fish_step(k, sp);
    else if (sp->on == K_CROW)
        crow_step(k, sp);
    else if (sp->on == K_THROW)
        th_step(k, sp);
    else if (sp->on == K_SIREN)
        siren_step(k, sp);
    else if (sp->on == K_DURGA)
        durga_step(k, sp);
    else if (sp->on >= K_GHOST) {
        extern void reds5_step(u32 k, volatile struct Spear *sp);
        reds5_step(k, sp);                          /* round 5 (below) */
    } else
        sp->on = 0;
}

/* The archers and their arrows, every slot at once (the draw and the VBlank's copy). */
static u32 archer_plan(struct Plan *pl, volatile struct Spear *sp0, u32 slot, u32 prio)
{
    const u8 *spr = sprite_of(ARCHER_GFX);
    u32 k, life = anim_len(spr, 0, 0xFF);
    for (k = 0; k < 6; k++) {
        volatile struct Spear *sp = &sp0[k];
        u32 st = (u32)sp->vy & 0xFF;
        if (sp->on != K_ARCHER || !sp->drawn)
            continue;
        if (st == 1 || st == 2)
            slot = frame_put(pl, spr, ARROW_FRAME, (sp->dx >> 10) - cam_x(), (sp->dy >> 10) - cam_y(), !sp->right,
                             slot, prio);
        if (sp->age < life)
            slot = frame_put(pl, spr, anim_frame(spr, 0, sp->age), (sp->x >> 10) - cam_x(), (sp->y >> 10) - cam_y(),
                             !sp->right, slot, prio);
    }
    return slot;
}

/* Every fish out: before its leap its animation 1, then its animation 0 upside down and shown every other frame (from
 * the leap's first); mirrored when he faces right (its sprite faces left). */
static u32 fish_plan(struct Plan *pl, volatile struct Spear *sp0, u32 slot, u32 prio)
{
    const u8 *spr = sprite_of(FISH_GFX);
    u32 k, j = anim_len(spr, 1, 0xFF);
    for (k = 0; k < 6; k++) {
        volatile struct Spear *sp = &sp0[k];
        s32 sx = (sp->x >> 10) - cam_x(), sy = (sp->y >> 10) - cam_y();
        if (sp->on != K_FISH || !sp->drawn || sp->drawn == 2)
            continue;
        if (sp->age < j)
            slot = frame_put(pl, spr, anim_frame(spr, 1, sp->age), sx, sy, sp->right, slot, prio);
        else if (fish_swims(k))                     /* Lane O5 (40.32): swimming, upright, every frame */
            slot = frame_put(pl, spr, anim_frame(spr, 0, sp->age - j), sx, sy, sp->right, slot, prio);
#ifndef REDS_MUT_FISH_STEADY    /* the soma-reds check's breakage: shown on every frame of its leap */
        else if (!((sp->age - j) & 1))
#else
        else
#endif
            slot = frame_put_v(pl, spr, anim_frame(spr, 0, sp->age - j), sx, sy, sp->right, 1, slot, prio);
    }
    return slot;
}

/* Every crow out: its animation 2, mirrored when he faces right (its sprite faces left). */
static u32 crow_plan(struct Plan *pl, volatile struct Spear *sp0, u32 slot, u32 prio)
{
    const u8 *spr = sprite_of(CROW_GFX);
    u32 k;
    for (k = 0; k < 6; k++) {
        volatile struct Spear *sp = &sp0[k];
        if (sp->on == K_CROW && sp->drawn)
            slot = frame_put(pl, spr, anim_frame(spr, CROW_ANIM, sp->age), (sp->x >> 10) - cam_x(),
                             (sp->y >> 10) - cam_y(), sp->right, slot, prio);
    }
    return slot;
}

/* The thrower's pictures but the turning one: its frame (+0xD) or animation (+0xE, flag 0x01), mirrored as it faces
 * (its sprite faces right), the last 16 frames of a rest shown every other frame (Aria's +0xF). */
static u32 th_plan(struct Plan *pl, volatile struct Spear *sp0, u32 slot, u32 prio)
{
    const u8 *v = th_variant(), *spr = sprite_of(v[0xC]);
    u32 k, fl = th_flags(v);
    for (k = 0; k < 6; k++) {
        volatile struct Spear *sp = &sp0[k];
        u32 w = (u32)sp->vy, f = (fl & 0x01) ? anim_frame(spr, v[0xE], sp->age) : v[0xD];
        if (sp->on != K_THROW || !sp->drawn)
            continue;
        if ((fl & 0x400) && TH_D(w) <= 16 && ((16 - TH_D(w)) & 1))
            continue;
        slot = frame_put(pl, spr, f, (sp->x >> 10) - cam_x(), (sp->y >> 10) - cam_y(),
                         !sp->right ^ ((w & TH_BACK) != 0), slot, prio);
    }
    return slot;
}

/* The turning variant (the Giant Skeleton's skull, 0x80): its 32 x 32 frame as two halves of one matrix (31 - slot),
 * Aria's matrix for its angle (age + 1) x the turn, mirrored thrown left (pa, pb negated), as souls.c's bone. */
static u32 th_turn_draw(volatile struct Spear *sp0, u32 slot, u32 prio)
{
    const u8 *v = th_variant();
    u32 k;
    for (k = 0; k < 6 && slot < 128; k++) {
        volatile struct Spear *sp = &sp0[k];
        s32 a, c, sn, x, y, ox, oy, h;
        u32 idx = mslot(k);
        if (sp->on != K_THROW || !sp->drawn)
            continue;
        a = ((s32)sp->age + 1) * (s16)rd16(v + 0x14) * (sp->right ? 1 : -1);
#ifdef REDS_MUT_TH_FLAT         /* the soma-reds check's breakage: the skull is not turned */
        a = 0;
#endif
        c = q8(sine16(a + 0x4000));
        sn = q8(sine16(a));
        sa_gOamData[(idx * 4 + 0) * 4 + 3] = (u16)(sp->right ? c : -c);
        sa_gOamData[(idx * 4 + 1) * 4 + 3] = (u16)(sp->right ? sn : -sn);
        sa_gOamData[(idx * 4 + 2) * 4 + 3] = (u16)-sn;
        sa_gOamData[(idx * 4 + 3) * 4 + 3] = (u16)c;
        x = (sp->x >> 10) - cam_x();
        y = (sp->y >> 10) - cam_y();
        ox = (8 * sn + 128) >> 8;
        oy = (8 * c + 128) >> 8;
        for (h = 0; h < 2 && slot < 128; h++) {
            s32 cx = h ? x - ox : x + ox, cy = h ? y + oy : y - oy;
            u16 *o;
            if (cx <= -32 || cx >= 240 + 32 || cy <= -16 || cy >= 160 + 16)
                continue;
            o = sa_gOamData + 4 * slot;
            o[0] = (u16)(((cy - 16) & 0xFF) | 0x300 | (1u << 14));
            o[1] = (u16)(((cx - 32) & 0x1FF) | (idx << 9) | (2u << 14));
            o[2] = (u16)((tbase() + 4 * h) | (prio << 10) | (prow() << 12));
            slot++;
        }
    }
    return slot;
}

/* A 32 x 32 part's cell into the souls' tiles as two halves: rows 0-1 at T_FIRST, 2-3 at T_FIRST + 4. */
static void cell32_halves(const u8 *sheet, const u8 *part)
{
    u32 r, c, w;
    for (r = 0; r < 4; r++)
        for (c = 0; c < 4; c++) {
            const u32 *src = (const u32 *)(sheet + ((part[5] >> 3) + r) * 0x200 + ((part[4] >> 3) + c) * 0x20);
            volatile u32 *d = VRAM_OBJ + (tbase() + 4 * (r >> 1) + 32 * (r & 1) + c) * 8;
            for (w = 0; w < 8; w++)
                d[w] = src[w];
        }
}

/* souls.c souls_red_draw: this file's slots, all drawn from the first of them (k); returns the next OAM slot. */
u32 reds_draw(u32 k, volatile struct Spear *sp0, u32 slot, u32 prio)
{
    u32 j;
    struct Plan pl;
    for (j = 0; j < k; j++)
        if (sp0[j].on >= K_FIRST && sp0[j].drawn)
            return slot;                            /* drawn with the first */
    if (sp0[k].on == K_AXE)
        return axe_draw_all(sp0, slot, prio);
    PLAN_INIT(pl, 0);
    pl.sheet = 0;
    if (sp0[k].on == K_ARCHER)
        return archer_plan(&pl, sp0, slot, prio);
    if (sp0[k].on == K_FISH)
        return fish_plan(&pl, sp0, slot, prio);
    if (sp0[k].on == K_CROW)
        return crow_plan(&pl, sp0, slot, prio);
    if (sp0[k].on == K_THROW)
        return (th_flags(th_variant()) & 0x80) ? th_turn_draw(sp0, slot, prio) : th_plan(&pl, sp0, slot, prio);
    if (sp0[k].on == K_SIREN || sp0[k].on == K_DURGA)
        return one_plan(&pl, sp0, sp0[k].on, slot, prio);
    if (sp0[k].on >= K_GHOST) {
        extern u32 reds5_plan(void *pl, volatile struct Spear *sp0, u32 kind, u32 slot, u32 prio);
        return reds5_plan(&pl, sp0, sp0[k].on, slot, prio);     /* round 5 (below) */
    }
    return slot;
}

/* souls.c souls_red_transfer (VBlank): the tiles of what reds_draw drew. */
void reds_transfer(u32 kind, volatile struct Spear *sp0)
{
    struct Plan pl;
    if (kind == K_AXE) {
        axe_transfer();
        return;
    }
    PLAN_INIT(pl, 1);
    if (kind == K_ARCHER) {
        pl.sheet = sheet_of(ARCHER_GFX);
        archer_plan(&pl, sp0, 0, 0);
    } else if (kind == K_FISH) {
        pl.sheet = sheet_of(FISH_GFX);
        fish_plan(&pl, sp0, 0, 0);
    } else if (kind == K_CROW) {
        pl.sheet = sheet_of(CROW_GFX);
        crow_plan(&pl, sp0, 0, 0);
    } else if (kind == K_THROW) {
        const u8 *v = th_variant();
        u32 np;
        pl.sheet = sheet_of(v[0xC]);
        if (th_flags(v) & 0x80)
            cell32_halves(pl.sheet, frame_parts(sprite_of(v[0xC]), v[0xD], &np));
        else
            th_plan(&pl, sp0, 0, 0);
    } else if (kind == K_SIREN || kind == K_DURGA) {
        pl.sheet = sheet_of(kind == K_SIREN ? SIREN_GFX : DURGA_GFX);
        one_plan(&pl, sp0, kind, 0, 0);
    } else if (kind >= K_GHOST) {
        extern u32 reds5_gfx(u32 kind);
        extern u32 reds5_plan(void *pl, volatile struct Spear *sp0, u32 kind, u32 slot, u32 prio);
        extern const u8 *reds5_sheet(u32 kind);
        pl.sheet = reds5_sheet(kind);               /* (Lane O3: the knife's from its own table) */
        reds5_plan(&pl, sp0, kind, 0, 0);           /* round 5 (below) */
    }
}

/* souls.c souls_red_palette: the soul's colours (row 2). */
const u16 *reds_palette(u32 kind)
{
    u32 e = kind == K_AXE ? AXE_GFX : kind == K_ARCHER ? ARCHER_GFX : kind == K_FISH ? FISH_GFX : kind == K_CROW ? CROW_GFX
            : kind == K_THROW ? th_variant()[0xC] : kind == K_SIREN ? SIREN_GFX : kind == K_DURGA ? DURGA_GFX : 0;
    if (kind >= K_GHOST) {
        extern u32 reds5_gfx(u32 kind);
        extern const u16 *reds5_palette(u32 kind);
        if (reds5_palette(kind))
            return reds5_palette(kind);             /* Lane O3: the knife's from its own table */
        e = reds5_gfx(kind);                        /* round 5 (below) */
    }
    return (const u16 *)(rdp(soma_a_soul_gfx + 12 * e + 4) + 4);
}

/* ==== Lane O, round 5 (docs/design/m8-soma-souls.md 14): the red souls after round 4's ====
 *
 * Each measured in Aria first (tools/spikes/soma-souls/red_soul.py, thrown left in the room of 0x8001) and its routine
 * read in ref/cvaos. Their element is their record's +0xC (Aria's attack attribute bits: 1 Slash, 2 Flame, 4 Water, 8
 * Thunder, 0x10 Dark, 0x20 Holy; read: the Merman's 4, the Ghost's 0x20, the Tiny Devil's 1), which lane R's element
 * rule reads for every red soul's hit (sc_red_hits); nothing here names an element.
 *
 * Taken (m3-heroes.md 6): IWRAM 0x03006600-0x0300663F and 0x0300675C-0x0300677F (lane O's reserve): per spear slot
 * k, its trail (8 B at 0x03006600 + 8k: eight frames of whole-pixel moves, a nibble each way), the fractions of its
 * 16.16 place below 1/1024 px (u16 at 0x03006630 + 2k: 6 bits x, 6 bits y), its pictures' frames of the last eight
 * frames (u32 at 0x0300675C + 4k, a nibble each), its target (0x03006774 + k: Fusion's sprite slot + 1, 0 none). */

#define SIDE_TRAIL ((volatile u32 *)0x03006600)          /* [2k] newest four frames, [2k + 1] the four before */
#define SIDE_FRAC ((volatile u16 *)0x03006630)
#define SIDE_FRAMES ((volatile u32 *)0x0300675C)
#define SIDE_TARGET ((volatile u8 *)0x03006774)
#define SPEAR0 ((volatile struct Spear *)0x03006228)     /* combat.c struct Cmb +0x28: the six slots */
/* the per-slot state of the slots' owner (14.13) */
#define SIDE_TRAIL_P(k) (OWN ? (volatile u32 *)(OWN->side + 16 * (k)) : &SIDE_TRAIL[2 * (k)])
#define SIDE_FRAMES_P(k) (OWN ? (volatile u32 *)(OWN->side + 16 * (k) + 8) : &SIDE_FRAMES[k])
#define SIDE_FRAC_P(k) (OWN ? (volatile u16 *)(OWN->side + 16 * (k) + 12) : &SIDE_FRAC[k])
#define SIDE_TARGET_P(k) (OWN ? (volatile u8 *)(OWN->side + 16 * (k) + 14) : &SIDE_TARGET[k])
static volatile struct Spear *sp0_of(void) { return OWN ? OWN->sp0 : SPEAR0; }
#define TGT_HERO 0xFF                                    /* an owner's seekers: the hero at (tx, ty) */

/* The station's chance (Aria's RandomNumberGenerator): his frame count and a salt, mixed. */
static u32 chance(u32 salt)
{
    u32 h = ((u32)S_FRAMES + 1) * 0x9E3779B1u + salt * 0x85EBCA77u;
    h ^= h >> 15;
    h *= 0x2C1B3C6Du;
    h ^= h >> 12;
    return h;
}

/* The BIOS's ArcTan2 (Aria calls it, cvaos libagbsyscall: svc 0xA): the angle of (x, y), 0x10000 a turn. */
static u32 arctan2(s32 x, s32 y)
{
    register s32 r0 asm("r0") = x;
    register s32 r1 asm("r1") = y;
    asm volatile("swi 0xA" : "+r"(r0), "+r"(r1) : : "r2", "r3", "memory");
    return (u32)r0 & 0xFFFF;
}

/* A free slot of combat.c's six (a soul that makes more than one object takes one each), 6 if none. */
static u32 free_slot(void)
{
    u32 k;
    for (k = 0; k < 6; k++)
        if (!sp0_of()[k].on)
            return k;
    return 6;
}

/* The trail: eight frames of whole-pixel moves (a nibble each, -8 .. 7) and the eight frames' picture numbers. */
static void trail_clear(u32 k, u32 frame)
{
    SIDE_TRAIL_P(k)[0] = 0;
    SIDE_TRAIL_P(k)[1] = 0;
    SIDE_FRAMES_P(k)[0] = (frame & 15) * 0x11111111u;
}
static void trail_push(u32 k, s32 mx, s32 my, u32 frame)
{
    u32 lo = SIDE_TRAIL_P(k)[0];
    mx = mx < -8 ? -8 : mx > 7 ? 7 : mx;
    my = my < -8 ? -8 : my > 7 ? 7 : my;
    SIDE_TRAIL_P(k)[1] = SIDE_TRAIL_P(k)[1] << 8 | lo >> 24;
    SIDE_TRAIL_P(k)[0] = lo << 8 | ((u32)mx & 15) | ((u32)my & 15) << 4;
    SIDE_FRAMES_P(k)[0] = SIDE_FRAMES_P(k)[0] << 4 | (frame & 15);
}
/* Where slot k's whole pixel was n frames ago (0 .. 8), and its picture then. */
static void trail_at(u32 k, u32 n, s32 *x, s32 *y, u32 *frame)
{
    u32 i;
    s32 px = 0, py = 0;
    for (i = 0; i < n && i < 8; i++) {
        u32 b = (i < 4 ? SIDE_TRAIL_P(k)[0] >> (8 * i) : SIDE_TRAIL_P(k)[1] >> (8 * (i - 4))) & 0xFF;
        px += (s32)((b & 15) ^ 8) - 8;
        py += (s32)((b >> 4 & 15) ^ 8) - 8;
    }
    *x -= px;
    *y -= py;
    *frame = SIDE_FRAMES_P(k)[0] >> (4 * (n < 8 ? n : 7)) & 15;
}

/* ---- the seeking souls: Ghost (cvaos SkillGhostUse 0x0802A8D4, its spirits sub_0802A49C, their trail sub_0802A330
 * and its drawing sub_0802DC10) and Tiny Devil (SkillTinyDevilUse 0x08029FB0, its blades SkillTinyDevilUpdate
 * 0x08029C68, their copies sub_0802383C / sub_08023724); read whole; measured with no enemy in the castle ----
 *
 * The Ghost makes two spirits 16 px from his place 24 px up, at headings (chance 0 .. 0xFFF) - 0x7800 and (chance) -
 * 0x1800 (whichever way he faces); the Tiny Devil three blades 8 px in front and 26 px up, headings -0x1800, 0, 0x1800
 * (0x8000 - h thrown left). Each plays its animation (entry 21: the spirit's 1, the blade's 0), then chooses: the Ghost
 * the nearest of Aria's four tracked enemies, the Tiny Devil one of them by chance (the first held from a random
 * index on); on the station any enemy or boss on the screen (combat.c sc_red_target; the lead, 2026-11-19), the
 * nearest by the squared distance between whole pixels, or the first from a random slot on. With a target it turns
 * toward it each frame (the BIOS's ArcTan2 of the whole-pixel difference; 0x300 a frame the Ghost, 0x100 the Tiny
 * Devil, the way that is shorter), its speed rising (0.125 a frame to 4 px, 0.25 to 5), moving by the speed along its
 * heading (16.16: (sin >> 8) x (speed >> 8)), for 64 frames, or until the target has no health or it hit something
 * (Aria's hit callback sub_0802D9B4, read the frame after); then straight on. The Ghost with no target turns toward a
 * point drawn by chance each frame (x 0-511, y 0-255 of the screen) for 64 frames; the Tiny Devil with none goes
 * straight on. Its box 16 x 16 about it (0x1010F8F8) from the animation's end; more than 24 px off the screen it is
 * deleted at once (sub_0806D128(e, 2)). Pictures: the spirit its animation, then its last frame and a trail of five
 * (frames 16-20 at its places 0, 2, 4, 6, 8 frames before: sub_0802DC10); the blade its animation (never mirrored:
 * Aria's OAM on frames 1 and 15 shows the sprite data's frames 6 and 4 unmirrored, measured), then the frame by its heading (((h + 0x4000) toward 0 by 0x1000) & 15), with two copies 3 and 7 frames
 * behind with the pictures they had (semi-transparent in Aria; on the station by turns, the axe's rule: 7.2).
 * Sounds: 0xD6 at the Ghost's throw, 0x1A3 at the Tiny Devil's and 0x134 as its blades choose (read).
 *
 * The slot: x, y its place (1/1024 px; the fraction below in SIDE_FRAC); vy: bits 0-15 its heading, 16-21 its speed
 * in steps, 22-23 its phase (0 animating, 1 a target, 2 a point, 3 straight), 24-30 its count (+0xD), bit 31 a hit
 * seen (the callback's +0x18). dx: the cell its middle last entered (its blocks are met once as it enters). */
#define SEEK_GFX 21
#define GHOST_ANIM 1
#define DEVIL_ANIM 0
#define GHOST_UP 24
#define GHOST_R 16
#define DEVIL_FRONT 8
#define DEVIL_UP 26
#define SEEK_LIFE 64
#define SEEK_MARGIN 24
#define SEEK_HEAD(w) ((u32)(w) & 0xFFFF)
#define SEEK_SPD(w) ((u32)(w) >> 16 & 63)
#define SEEK_PH(w) ((u32)(w) >> 22 & 3)
#define SEEK_N(w) ((u32)(w) >> 24 & 127)
#define SEEK_HIT (1u << 31)
#define SND_GHOST 0xD6
#define SND_DEVIL 0x1A3
#define SND_DEVIL_GO 0x134

static u32 seek_turn(u32 kind) { return kind == K_GHOST ? 0x300 : 0x100; }
static u32 seek_inc(u32 kind) { return kind == K_GHOST ? 0x2000 : 0x4000; }
static u32 seek_steps(u32 kind) { return kind == K_GHOST ? 32 : 20; }   /* + step while speed <= 0x3FFFF, 0x4FFFF */

/* The blade's picture by its heading (SkillTinyDevilUpdate's end, read). */
static u32 devil_frame(u32 h)
{
    s32 a = (s32)(s16)h + 0x4000;
    if (a < 0)
        a = (s32)(s16)h + 0x4FFF;
    return (u32)(a >> 12) & 15;
}

/* A target's point: the middle of its box, in whole pixels (Fusion sub-pixels / 4). */
static void tgt_point(u32 i, s32 *x, s32 *y)
{
    volatile u8 *s = sa_gSpriteData + i * 0x38;
    s32 sy = *(volatile u16 *)(s + 2), sx = *(volatile u16 *)(s + 4);
    *x = (sx + ((*(volatile s16 *)(s + 0x0E) + *(volatile s16 *)(s + 0x10)) >> 1)) >> 2;
    *y = (sy + ((*(volatile s16 *)(s + 0x0A) + *(volatile s16 *)(s + 0x0C)) >> 1)) >> 2;
}

/* The target chosen at the animation's end: the Ghost the nearest, the Tiny Devil the first from a random slot on. */
static u32 seek_choose(u32 kind, u32 k, s32 x, s32 y)
{
    u32 i, best = 0, bd = 0xFFFFFFFFu, r;
#ifdef REDS_MUT_SEEK_BLIND      /* the soma-reds5 check's breakage: no target is ever chosen */
    return 0;
#endif
    if (OWN)
        return TGT_HERO;                            /* an owner's seekers: the hero (14.13) */
    if (kind == K_DEVIL) {
        r = chance(k + 7) % 24;
        for (i = 0; i < 24; i++)
            if (sc_red_target((r + i) % 24))
                return (r + i) % 24 + 1;
        return 0;
    }
    for (i = 0; i < 24; i++) {
        s32 tx, ty;
        u32 d;
        if (!sc_red_target(i))
            continue;
        tgt_point(i, &tx, &ty);
        d = (u32)((tx - x) * (tx - x) + (ty - y) * (ty - y));
        if (bd > d) {
            bd = d;
            best = i + 1;
        }
    }
    return best;
}

/* One seeker begun at (x, y) (1/1024 px) with heading h; k its slot. */
static void seek_make(u32 k, u32 kind, u32 right, s32 x, s32 y, u32 h)
{
    volatile struct Spear *sp = &sp0_of()[k];
    sp->on = (u8)kind;
    sp->right = (u8)right;
    sp->age = 0;
    sp->drawn = 0;
    sp->x = x;
    sp->y = sp->dy = y;
    sp->dx = -1;                                    /* (no cell entered yet) */
    sp->vy = (s32)(h & 0xFFFF);
    (*hmask(k)) = 0;
    SIDE_FRAC_P(k)[0] = 0;
    SIDE_TARGET_P(k)[0] = 0;
    trail_clear(k, 0);
}

static void seek_begin(volatile struct Spear *sp, u32 kind, s32 hx, s32 hy)
{
    u32 k = (u32)(sp - sp0_of()), n, j;
    if (kind == K_GHOST) {
        s32 px = hx, py = hy - PX(GHOST_UP);
        for (n = 0; n < 2; n++) {
            u32 h = ((chance(n) & 0xFFF) - 0x7800 + n * 0x6000) & 0xFFFF;
            if (n && (j = free_slot()) < 6)
                k = j;
            else if (n)
                break;
            /* sin << 4 in 16.16: 16 px about the parent; >> 6 to 1/1024 px */
            seek_make(k, kind, sp->right, px + ((sine16((s32)h + 0x4000) << 4) >> 6), py + ((sine16((s32)h) << 4) >> 6),
                      h);
            {   /* the 16.16 fraction below 1/1024 px */
                s32 fx = (sine16((s32)h + 0x4000) << 4) & 63, fy = (sine16((s32)h) << 4) & 63;
                SIDE_FRAC_P(k)[0] = (u16)(fx | fy << 6);
            }
        }
        soma_snd_soul(SND_GHOST, 1);
    } else {
        s32 px = hx + (sp->right ? PX(DEVIL_FRONT) : -PX(DEVIL_FRONT)), py = hy - PX(DEVIL_UP);
        for (n = 0; n < 3; n++) {
            u32 h = (n * 0x1800 - 0x1800) & 0xFFFF;
            if (!sp->right)
                h = (0x8000 - h) & 0xFFFF;
            if (n && (j = free_slot()) < 6)
                k = j;
            else if (n)
                break;
            seek_make(k, kind, sp->right, px, py, h);
        }
        soma_snd_soul(SND_DEVIL, 1);
    }
}

static void seek_step(u32 k, volatile struct Spear *sp)
{
    u32 kind = sp->on, w = (u32)sp->vy, h = SEEK_HEAD(w), spd = SEEK_SPD(w), ph = SEEK_PH(w), n = SEEK_N(w);
    u32 hit = w & SEEK_HIT, anim = kind == K_GHOST ? GHOST_ANIM : DEVIL_ANIM;
    const u8 *spr = ph ? 0 : sprite_of(SEEK_GFX);
    s32 ox = sp->x >> 10, oy = sp->y >> 10;
    u32 frame;
    if (sp->drawn)
        sp->age++;
    sp->drawn = 1;
    if (ph == 0 && (u32)sp->age + 1 >= anim_len(spr, anim, 0xFF)) {
        /* its animation's last frame: it chooses (Aria's sub_0803F17C returns 3 as it ends) */
        u32 t = seek_choose(kind, k, ox, oy);
        SIDE_TARGET_P(k)[0] = (u8)t;
        ph = t ? 1 : kind == K_GHOST ? 2 : 3;
        n = SEEK_LIFE;
        trail_clear(k, kind == K_GHOST ? anim_frame(spr, anim, 0xFFFF) : anim_frame(spr, anim, sp->age));
        if (kind == K_DEVIL)
            soma_snd_soul(SND_DEVIL_GO, 0);
        frame = kind == K_GHOST ? anim_frame(spr, anim, 0xFFFF) : devil_frame(h);
        trail_push(k, 0, 0, frame);
        w = (u32)(h | (u32)ph << 22 | n << 24);
        sp->vy = (s32)w;
    } else if (ph) {
        s32 tx = 0, ty = 0, d, p16x, p16y;
        u32 i = SIDE_TARGET_P(k)[0];
        volatile u8 *s = sa_gSpriteData + (i && i != TGT_HERO ? i - 1 : 0) * 0x38;
        if (spd < seek_steps(kind))
            spd++;
        if (ph == 1 && i != TGT_HERO && !(*(volatile u16 *)s & 1))
            ph = 3;                                 /* (its slot emptied: gone, not only beaten) */
        if (ph == 1 && i == TGT_HERO) {
            tx = OWN ? OWN->tx : ox;                /* (an owner's: the hero's middle) */
            ty = OWN ? OWN->ty : oy;
        } else if (ph == 1)
            tgt_point(i - 1, &tx, &ty);
        else if (ph == 2) {
            tx = cam_x() + (s32)(chance(k * 2 + 1) & 0x1FF);
            ty = cam_y() + (s32)(chance(k * 2 + 2) & 0xFF);
        }
        if (ph == 1 || ph == 2) {
#ifndef REDS_MUT_SEEK_STRAIGHT  /* the soma-reds5 check's breakage: the seekers never turn */
            d = (s32)arctan2((s32)(s16)(tx - ox), (s32)(s16)(ty - oy)) - (s32)(s16)h;
            if (d > 0)
                h += d <= 0x7FFF ? seek_turn(kind) : (u32)-(s32)seek_turn(kind);
            else
                h += d < -0x8000 ? seek_turn(kind) : (u32)-(s32)seek_turn(kind);
            h &= 0xFFFF;
#endif
        }
        {   /* (sin >> 8) x (speed >> 8) in 16.16, moved with the fraction kept */
            s32 v = (s32)(spd * seek_inc(kind)) >> 8, vx = (sine16((s32)(s16)h + 0x4000) >> 8) * v;
            s32 vy = (sine16((s32)(s16)h) >> 8) * v;
            u32 fr = SIDE_FRAC_P(k)[0];
            p16x = sp->x * 64 + (s32)(fr & 63) + vx;
            p16y = sp->y * 64 + (s32)(fr >> 6 & 63) + vy;
            sp->x = p16x >> 6;
            sp->y = p16y >> 6;
            SIDE_FRAC_P(k)[0] = (u16)((p16x & 63) | (p16y & 63) << 6);
        }
        if (ph == 1 || ph == 2) {
            n--;
            if (n == 0 || (ph == 1 && (hit || (i != TGT_HERO && *(volatile u16 *)(s + 0x14) == 0))))
                ph = 3;
        }
        frame = kind == K_GHOST ? 0 : devil_frame(h);   /* (the Ghost's trail has frames of its own) */
        trail_push(k, (sp->x >> 10) - ox, (sp->y >> 10) - oy, frame);
        w = (u32)(h | spd << 16 | ph << 22 | n << 24);
        sp->vy = (s32)w;
    }
    if (off_screen(sp->x >> 10, sp->y >> 10, SEEK_MARGIN)) {
        sp->on = 0;                                 /* deleted at once: it meets nothing this frame */
        return;
    }
    if (ph) {
        u32 before = (*hmask(k));
        s32 cell = (sp->x >> 14) | (sp->y >> 14) << 16;
        if (cell != sp->dx) {                       /* (its middle's cell, once as it enters: dx, unused else) */
            sp->dx = cell;
            missile_box(sp->x, sp->x + 1, sp->y, sp->y + 1);
        }
        aria_box(k, sp->x >> 10, sp->y >> 10, -8, -8, 16, 16, 0, 0, 0);     /* 0x1010F8F8 */
        if ((*hmask(k)) != before)
            sp->vy = (s32)((u32)sp->vy | SEEK_HIT);
    }
}

/* Every seeker out of `kind`: its picture (and the Ghost's trail, the Tiny Devil's copies), each frame planned once
 * and its pieces written straight (m8-soma-souls.md 14.1: drawn as twelve calls of frame_put the Ghost's two spirits
 * took 9 scanlines). */
static u32 seek_plan(struct Plan *pl, volatile struct Spear *sp0, u32 kind, u32 slot, u32 prio)
{
    const u8 *spr = sprite_of(SEEK_GFX);
    u32 k, anim = kind == K_GHOST ? GHOST_ANIM : DEVIL_ANIM, c[5], i;
    for (k = 0; k < 6; k++) {
        volatile struct Spear *sp = &sp0[k];
        s32 x = (sp->x >> 10) - cam_x(), y = (sp->y >> 10) - cam_y();
        u32 ph = SEEK_PH(sp->vy), f;
        if (sp->on != kind || !sp->drawn)
            continue;
        if (!ph) {
            slot = frame_put(pl, spr, anim_frame(spr, anim, sp->age), x, y, 0, slot, prio);
            continue;
        }
        if (kind == K_GHOST) {
            u32 lo = SIDE_TRAIL_P(k)[0], hi = SIDE_TRAIL_P(k)[1], b;
            for (i = 0; i < 5; i++)
                c[i] = plan_frame(pl, spr, 16 + i, 0, 0);   /* (frame 16 also the spirit's own: its anim's last) */
            if (pl->copy)
                continue;
            /* The spirit's own picture and the trail's first are the same frame at the same place (Aria draws both):
             * one is drawn (m8-soma-souls.md 14.1: the frame time). */
            for (i = 0; i < 5; i++) {                   /* sub_0802DC10: frames 16 + i at 2i frames before */
                if (c[i] != 0xFF)
                    slot = put_cached(pl, c[i], x, y, slot, prio, 0);
                if (i == 4)
                    break;
                b = i < 2 ? lo >> (16 * i) : hi >> (16 * (i - 2));
                x -= (s32)((b & 15) ^ 8) - 8 + (s32)((b >> 8 & 15) ^ 8) - 8;   /* the two frames' moves back */
                y -= (s32)((b >> 4 & 15) ^ 8) - 8 + (s32)((b >> 12 & 15) ^ 8) - 8;
            }
        } else {
            u32 back = (sp->age & 1) ? 7 : 3, cc;
            s32 tx = x, ty = y;
            cc = plan_frame(pl, spr, devil_frame(SEEK_HEAD(sp->vy)), 0, 0);
            if (!pl->copy && cc != 0xFF)
                slot = put_cached(pl, cc, x, y, slot, prio, 0);
            trail_at(k, back, &tx, &ty, &f);
            cc = plan_frame(pl, spr, f, 0, 0);
            if (!pl->copy && cc != 0xFF)
                slot = put_cached(pl, cc, tx, ty, slot, prio, 0x400);   /* semi-transparent, as Aria's */
        }
    }
    return slot;
}

/* ---- Student Witch (canister 6; cvaos SkillStudentWitchUse 0x08025360, read whole; measured) ----
 * A cat made 8 px in front of his whole pixel and 26 px up (sub_08031EA4(e, him, 8, -26)), facing as he does, playing
 * soul graphics entry 4's animation 0 (or 1, one time in eight by chance), looped. Each frame from the throw's it runs
 * 2 px forward under a gravity of 0.125 px a frame per frame (capped at 8) with Aria's room move (sub_0806CAF8 with the
 * probe table 0x084F12BC and flag 8: sub_0806C828, as the thrower's, 7.7): a floor puts it on the floor (its first
 * landing plays song 0xD0), a wall puts it back where it was across (and on a floor, where it was up and down too) and
 * ends its run: it stands 16 frames shown every other frame, then goes. Its box 24 x 16 above its feet (0x1018F0F4:
 * x -12, y -16), mirrored by its facing, live while it is out. More than 48 px off the screen it goes the next frame.
 * Slopes: Aria's move slows it on one (flag 8, +0x3F); the station's floor test does not (not built).
 * vy: bits 0-15 its vertical speed (1/256 px a frame), 16-23 the blink's count, 24-26 its state (1 running, 2
 * standing, 3 gone the next frame), bit 27 landed once, bit 28 its animation (0 or 1). */
#define CAT_GFX 4
#define CAT_FRONT 8
#define CAT_UP 26
#define CAT_V 2048                                       /* sub_0806CAF8(e, -0x20000, ...): 2 px a frame forward */
#define CAT_G 128                                        /* +0x54 = 0x2000 */
#define CAT_BLINK 16
#define CAT_MARGIN 48                                    /* sub_0806D128(e, 4) */
#define SND_CAT_LAND 0xD0
#define CAT_LANDED (1u << 27)
#define CAT_ANIM1 (1u << 28)

static void cat_begin(volatile struct Spear *sp, s32 hx, s32 hy)
{
    sp->x = sp->dx = hx + (sp->right ? PX(CAT_FRONT) : -PX(CAT_FRONT));
    sp->y = sp->dy = hy - PX(CAT_UP);
    sp->vy = (s32)(1u << 24 | ((chance(3) & 7) == 0 ? CAT_ANIM1 : 0));
}

static void cat_step(u32 k, volatile struct Spear *sp)
{
    u32 w = (u32)sp->vy, st = TH_ST(w), d = TH_D(w);
    s32 vy = TH_VY(w) << 2;
    if (st == 3) {
        sp->on = 0;
        return;
    }
    if (sp->drawn)
        sp->age++;
    sp->drawn = 1;
    if (st == 1) {
        s32 ox = sp->x, oy = sp->y;
        u32 r;
        vy += CAT_G;
        if (vy > TH_CAP)
            vy = TH_CAP;
#ifdef REDS_MUT_CAT_FLOAT       /* the soma-reds5 check's breakage: the cat falls through the floor */
        sp->x += sp->right ? CAT_V : -CAT_V;
        sp->y += vy;
        r = 0;
#else
        r = th_move(sp, soma_a_cat_probe, sp->right ? CAT_V : -CAT_V, &vy);
#endif
        if ((r & 8) && !(w & CAT_LANDED)) {
            w |= CAT_LANDED;
            soma_snd_soul(SND_CAT_LAND, 0);
        }
        if (r & 3) {                                /* a wall: back where it was, and it stops */
            sp->x = ox;
            if (r & 8)
                sp->y = oy;
            st = 2;
            d = CAT_BLINK;
        }
    } else if (st == 2) {
        if (d == 0)
            st = 3;
        else
            d--;
    }
    if (off_screen(sp->x >> 10, sp->y >> 10, CAT_MARGIN))
        st = 3;
    if (st != 3) {
        s32 cell = (sp->x >> 14) | (sp->y >> 14) << 16;
        if (cell != sp->dy) {                       /* (its middle's cell, met once as it enters: dy, unused else) */
            sp->dy = cell;
            missile_box(sp->x, sp->x + 1, sp->y - PX(8), sp->y - PX(8) + 1);
        }
        aria_box(k, sp->x >> 10, sp->y >> 10, -12, -16, 24, 16, !sp->right, 0, 0);     /* 0x1018F0F4 */
    }
    sp->vy = (s32)(((u32)(vy >> 2) & 0xFFFF) | d << 16 | st << 24 | (w & (CAT_LANDED | CAT_ANIM1)));
}

/* Its animation, looped, mirrored as it faces; standing, shown every other frame (Aria's +0xF). */
static u32 anim_loop(const u8 *sprite, u32 anim, u32 t)
{
    u32 n = anim_len(sprite, anim, 0xFF);
    return anim_frame(sprite, anim, n ? t % n : 0);
}
static u32 cat_plan(struct Plan *pl, volatile struct Spear *sp0, u32 slot, u32 prio)
{
    const u8 *spr = sprite_of(CAT_GFX);
    u32 k;
    for (k = 0; k < 6; k++) {
        volatile struct Spear *sp = &sp0[k];
        u32 w = (u32)sp->vy;
        if (sp->on != K_CAT || !sp->drawn || TH_ST(w) == 3)
            continue;
        if (TH_ST(w) == 2 && ((CAT_BLINK - TH_D(w)) & 1))
            continue;
        slot = frame_put(pl, spr, anim_loop(spr, (w & CAT_ANIM1) ? 1 : 0, sp->age), (sp->x >> 10) - cam_x(),
                         (sp->y >> 10) - cam_y(), !sp->right, slot, prio);
    }
    return slot;
}

/* ---- Arachne and Mudman (canisters 7 and 9; cvaos SkillArachneUse 0x08028EC0, its hit callback sub_0802DB84 and the
 * stick it makes sub_080239E4; read whole; measured) ----
 * The shared thrower's variant table (soma_a_thrower) by the record's +0xE (Arachne 6, Mudman 7): +0 vx, +4 vy, +8
 * gravity, +0xC soul graphics entry, +0xE its animation, +0xF looped, +0x10 a song at the throw (Arachne 0xD1), +0x12
 * flags. Made 8 px in front and 26 px up and moved from the throw's frame (sub_0806D3D8: v += a, capped at 8, then the
 * move; no walls), its box its animation frame's (none: none). The first enemy its box meets (Aria's callback) takes
 * its one hit (the box goes off) and holds it: from the next frame, after that frame's move, it is put at the place
 * it had against the enemy when it hit (sub_080239E4 each frame) until the enemy has no health. Then: without flag
 * 0x100 (Arachne's web) it shows frame 5 for 16 frames, blinking, and goes; with it (Mudman's mud) song 0xD2, three
 * bits of mud (Aria's common particles: not on the station) and its animation 2 until that ends, then goes. Either
 * goes at once when the enemy it holds has no health; more than 24 px off the screen it is deleted at once
 * (sub_0806D128(e, 2)). Nothing holds the enemy still (read): the lead's question whether the web should freeze it is
 * open (m8-soma-souls.md 2), built as Aria.
 * Slot: x, y its place; vy flying: bits 0-15 its vertical speed (1/256 px a frame); held: bits 0-15 frames held;
 * bits 16-23 the count, 24-26 the state (1 flying, 2 the web, 3 the mud, 4 gone the next frame), bit 27 a hit seen.
 * Its target's slot + 1 at SIDE_TARGET_P(k)[0], its place against it (1/1024 px) in SIDE_TRAIL[2k], [2k + 1]. */
#define WEB_FRONT 8
#define WEB_UP 26
#define WEB_HOLD 0x100                                   /* the variant's flag for the mud's splash */
#define WEB_FRAME 5                                      /* the web held: frame +0x65 = 5 */
#define WEB_BLINK 16
#define WEB_MARGIN 24
#define SND_WEB_SPLAT 0xD2
#define WEB_HIT (1u << 27)

static const u8 *web_variant(void) { return th_variant(); }

static void web_begin(volatile struct Spear *sp, s32 hx, s32 hy)
{
    const u8 *v = web_variant();
    u32 snd = rd16(v + 0x10);
    u32 k = (u32)(sp - sp0_of());
    sp->x = sp->dx = hx + (sp->right ? PX(WEB_FRONT) : -PX(WEB_FRONT));
    sp->y = hy - PX(WEB_UP);
    sp->dy = -1;                                    /* (no cell met yet) */
    sp->vy = (s32)(1u << 24 | ((u32)(((s32)rd32(v + 4) >> 6) >> 2) & 0xFFFF));
    SIDE_TARGET_P(k)[0] = 0;
    if (snd)
        soma_snd_soul(snd, 1);
}

static void web_step(u32 k, volatile struct Spear *sp)
{
    const u8 *v = web_variant(), *spr = sprite_of(v[0xC]);
    u32 w = (u32)sp->vy, st = TH_ST(w), d = TH_D(w), t = w & 0xFFFF, i = SIDE_TARGET_P(k)[0];
    volatile u8 *s = sa_gSpriteData + (i ? i - 1 : 0) * 0x38;
    if (st == 4) {
        sp->on = 0;
        return;
    }
    if (sp->drawn)
        sp->age++;
    sp->drawn = 1;
    if (st == 1) {
        s32 vy = TH_VY(w) << 2, g = (s32)rd32(v + 8) >> 6, vx = (s32)rd32(v) >> 6;
        vy += g;
        if (vy > TH_CAP)
            vy = TH_CAP;
        sp->x += sp->right ? vx : -vx;
        sp->y += vy;
        t = (u32)(vy >> 2) & 0xFFFF;
        if (w & WEB_HIT) {                          /* (Aria's callback set its target the frame before) */
#ifndef REDS_MUT_WEB_LOOSE      /* the soma-reds5 check's breakage: it flies on through what it hit */
            if (rd16(v + 0x12) & WEB_HOLD) {
                st = 3;
                soma_snd_soul(SND_WEB_SPLAT, 0);
            } else {
                st = 2;
                d = WEB_BLINK;
            }
            t = 0;
#endif
        }
    } else if (st == 2) {
        if (d)
            d--;
        else
            st = 4;
        t++;
    } else if (st == 3) {
        t++;
        if (t >= anim_len(spr, 2, 0xFF))
            st = 4;
    }
    if ((st == 2 || st == 3) && i == TGT_HERO) {    /* an owner's: held against the hero (14.13) */
        sp->x = ((s32)(OWN ? OWN->tx : 0) << 10) + (s32)SIDE_TRAIL_P(k)[0];
        sp->y = ((s32)(OWN ? OWN->ty : 0) << 10) + (s32)SIDE_TRAIL_P(k)[1];
    } else if (st == 2 || st == 3) {                /* held: at its place against the enemy (sub_080239E4) */
        if (!(*(volatile u16 *)s & 1) || *(volatile u16 *)(s + 0x14) == 0) {
            st = 4;                                 /* (the enemy has no health: it goes) */
        } else {
            sp->x = ((s32)*(volatile u16 *)(s + 4) << 8) + (s32)SIDE_TRAIL_P(k)[0];
            sp->y = ((s32)*(volatile u16 *)(s + 2) << 8) + (s32)SIDE_TRAIL_P(k)[1];
        }
    }
    if (off_screen(sp->x >> 10, sp->y >> 10, WEB_MARGIN)) {
        sp->on = 0;
        return;
    }
    if (st == 1 && !(w & WEB_HIT)) {
        const u8 *b = frame_box(spr, anim_frame(spr, v[0xE], sp->age));
        s32 cell = (sp->x >> 14) | (sp->y >> 14) << 16;
        u32 before = (*hmask(k));
        if (cell != sp->dy) {
            sp->dy = cell;
            missile_box(sp->x, sp->x + 1, sp->y, sp->y + 1);
        }
        if (b)
            aria_box(k, sp->x >> 10, sp->y >> 10, (signed char)b[0], (signed char)b[1], b[2], b[3], !sp->right, 0, 0);
        if ((*hmask(k)) != before && OWN) {        /* an owner's hit the hero (14.13) */
            SIDE_TARGET_P(k)[0] = TGT_HERO;
            SIDE_TRAIL_P(k)[0] = (u32)(sp->x - ((s32)OWN->tx << 10));
            SIDE_TRAIL_P(k)[1] = (u32)(sp->y - ((s32)OWN->ty << 10));
            w |= WEB_HIT;
        } else if ((*hmask(k)) != before) {
            u32 j, m = (*hmask(k)) & ~before;
            for (j = 0; j < 24 && !(m >> j & 1); j++)
                ;
            s = sa_gSpriteData + j * 0x38;
            SIDE_TARGET_P(k)[0] = (u8)(j + 1);
            SIDE_TRAIL_P(k)[0] = (u32)(sp->x - ((s32)*(volatile u16 *)(s + 4) << 8));
            SIDE_TRAIL_P(k)[1] = (u32)(sp->y - ((s32)*(volatile u16 *)(s + 2) << 8));
            w |= WEB_HIT;
        }
    }
    sp->vy = (s32)(t | d << 16 | st << 24 | (w & WEB_HIT));
}

static u32 web_plan(struct Plan *pl, volatile struct Spear *sp0, u32 slot, u32 prio)
{
    const u8 *v = web_variant(), *spr = sprite_of(v[0xC]);
    u32 k;
    for (k = 0; k < 6; k++) {
        volatile struct Spear *sp = &sp0[k];
        u32 w = (u32)sp->vy, st = TH_ST(w), f;
        if (sp->on != K_WEB || !sp->drawn || st == 4)
            continue;
        if (st == 2) {
            if ((WEB_BLINK - TH_D(w)) & 1)
                continue;
            f = WEB_FRAME;
        } else if (st == 3) {
            f = anim_frame(spr, 2, w & 0xFFFF);
        } else {
            f = v[0xF] ? anim_loop(spr, v[0xE], sp->age) : anim_frame(spr, v[0xE], sp->age);
        }
        slot = frame_put(pl, spr, f, (sp->x >> 10) - cam_x(), (sp->y >> 10) - cam_y(), !sp->right, slot, prio);
    }
    return slot;
}

/* ---- Fleaman (canister 7; cvaos SkillFleamanUse 0x080299A0, read whole; measured) ----
 * A flea (soul graphics entry 20) made 8 px in front of his whole pixel and 26 px up, song 0x19C. For 160 frames it
 * hops on: each frame 1.5 px forward under a gravity of 0.125 through Aria's room move (sub_0806CAF8, probe table
 * 0x084F13BE, flag 8, as the cat's); after the move its frame by its vertical speed (below -0.5: 0, above 0.5: 2, else
 * 1); a wall turns it round; on the floor it springs again, three times in four by chance a hop (-1 px a frame), else
 * a leap of -5 px a frame and a chance fraction of one (cvaos: -5 + (chance & 0xFFFF) / 65536). Its box its frame's,
 * mirrored by its facing (the sprite faces left: mirrored while it moves right). Then it fades: animation 1 (frame 10),
 * blinking, Aria's common sparkles every 4 frames (not on the station), 16 frames, and goes. More than 24 px off the
 * screen it is deleted at once (sub_0806D128(e, 2)).
 * vy: bits 0-15 its vertical speed (1/256 px a frame), 16-23 its count, 24-26 its state (1 hopping, 2 fading), bit 27
 * moving right. */
#define FLEA_GFX 20
#define FLEA_FRONT 8
#define FLEA_UP 26
#define FLEA_V 1536                                      /* sub_0806CAF8(e, 0x18000, ...) */
#define FLEA_G 128
#define FLEA_LIFE 160                                    /* +0xD = 0xA0 */
#define FLEA_FADE 16
#define FLEA_FADE_FRAME 10                               /* (its animation 1: frame 10) */
#define FLEA_MARGIN 24
#define SND_FLEA 0x19C
#define FLEA_RIGHT (1u << 27)

static void flea_begin(volatile struct Spear *sp, s32 hx, s32 hy)
{
    sp->x = sp->dx = hx + (sp->right ? PX(FLEA_FRONT) : -PX(FLEA_FRONT));
    sp->y = hy - PX(FLEA_UP);
    sp->dy = -1;
    sp->vy = (s32)(1u << 24 | FLEA_LIFE << 16 | (sp->right ? FLEA_RIGHT : 0));
    soma_snd_soul(SND_FLEA, 1);
}

static u32 flea_frame(s32 vy)                             /* vy in 1/1024 px a frame */
{
    return vy < -512 ? 0 : vy > 512 ? 2 : 1;
}

static void flea_step(u32 k, volatile struct Spear *sp)
{
    u32 w = (u32)sp->vy, st = TH_ST(w), d = TH_D(w), right = w & FLEA_RIGHT, f;
    s32 vy = TH_VY(w) << 2;
    const u8 *b;
    if (sp->drawn)
        sp->age++;
    sp->drawn = 1;
    if (st == 1) {
        s32 ox = sp->x;
        u32 r;
        vy += FLEA_G;
        if (vy > TH_CAP)
            vy = TH_CAP;
        r = th_move(sp, soma_a_flea_probe, right ? FLEA_V : -FLEA_V, &vy);
        if (r & 3) {
            sp->x = ox;                             /* (sub_0806CAF8: back where it was across) */
            right ^= FLEA_RIGHT;
        }
#ifndef REDS_MUT_FLEA_FLAT      /* the soma-reds5 check's breakage: the flea never springs */
        if (r & 8) {
            u32 c = chance(k + 11);
            vy = (c & 3) ? -1024 : -5120 + (s32)((c >> 8 & 0xFFFF) >> 6);
        }
#endif
        if (d == 0) {
            st = 2;
            d = FLEA_FADE;
        } else {
            d--;
        }
    } else {
        if (d == 0) {
            sp->on = 0;
            return;
        }
        d--;
    }
    if (off_screen(sp->x >> 10, sp->y >> 10, FLEA_MARGIN)) {
        sp->on = 0;
        return;
    }
    f = st == 1 ? flea_frame(vy) : FLEA_FADE_FRAME;
    if (st == 1) {
        s32 cell = (sp->x >> 14) | (sp->y >> 14) << 16;
        if (cell != sp->dy) {
            sp->dy = cell;
            missile_box(sp->x, sp->x + 1, sp->y - PX(8), sp->y - PX(8) + 1);
        }
    }
    b = frame_box(sprite_of(FLEA_GFX), f);
    if (b)
        aria_box(k, sp->x >> 10, sp->y >> 10, (signed char)b[0], (signed char)b[1], b[2], b[3], right != 0, 0, 0);
    sp->vy = (s32)(((u32)(vy >> 2) & 0xFFFF) | d << 16 | st << 24 | right);
}

static u32 flea_plan(struct Plan *pl, volatile struct Spear *sp0, u32 slot, u32 prio)
{
    const u8 *spr = sprite_of(FLEA_GFX);
    u32 k;
    for (k = 0; k < 6; k++) {
        volatile struct Spear *sp = &sp0[k];
        u32 w = (u32)sp->vy, st = TH_ST(w);
        if (sp->on != K_FLEA || !sp->drawn)
            continue;
        if (st == 2 && ((FLEA_FADE - TH_D(w)) & 1))
            continue;
        slot = frame_put(pl, spr, st == 1 ? flea_frame(TH_VY(w) << 2) : FLEA_FADE_FRAME, (sp->x >> 10) - cam_x(),
                         (sp->y >> 10) - cam_y(), (w & FLEA_RIGHT) != 0, slot, prio);
    }
    return slot;
}

/* ---- Altair (canister 9; cvaos SkillAltairUse 0x08027A04, read whole; measured) ----
 * An eagle (soul graphics entry 10) made 20 px in front of his whole pixel and 26 px up, facing against him (its sprite
 * faces left), song 0xD6. It appears where it was made: animation 1 to its end (26 frames), then animation 2 (6
 * frames) flashing between its palette and another (OAM rows 2 and 4 by turns: not built, a Reading: it is drawn in
 * its own colours), then flies straight forward at 2.5 px a frame (sub_0806D430 with its vx of -2.5, mirrored), animation
 * 0 looped, playing song 0xEE while that animation is at its entry 2 (a wing beat). Its box 32 x 16 (0x1020F8F0: x -16,
 * y -8), mirrored by its facing, live only once it flies. More than 24 px off the screen it is deleted at once
 * (sub_0806D128(e, 2)). Measured thrown left: at (-20.25, -26) from his exact place to frame 32, moving from 33
 * (-27.75 on 35, -40.25 on 40, -140.25 on 80); state 2 on frames 26-31, flying from 32.
 * Its place and picture are closed forms of its age: x, y where it was made (dx, dy); no state kept. */
#define EAGLE_GFX 10
#define EAGLE_FRONT 20
#define EAGLE_UP 26
#define EAGLE_V 2560                                     /* 0xFFFD8000: 2.5 px a frame */
#define EAGLE_MARGIN 24
#define SND_EAGLE 0xD6
#define SND_EAGLE_WING 0xEE

static u32 eagle_flies(void)                             /* the age it flies from: animations 1 and 2 */
{
    const u8 *spr = sprite_of(EAGLE_GFX);
    return anim_len(spr, 1, 0xFF) + anim_len(spr, 2, 0xFF);
}

static void eagle_begin(volatile struct Spear *sp, s32 hx, s32 hy)
{
    sp->x = sp->dx = hx + (sp->right ? PX(EAGLE_FRONT) : -PX(EAGLE_FRONT));
    sp->y = sp->dy = hy - PX(EAGLE_UP);
    soma_snd_soul(SND_EAGLE, 1);
}

/* Its anim 0 entry at the frames t since it flies (looped), for the wing beat. */
static u32 anim_entry(const u8 *sprite, u32 anim, u32 t)
{
    const u8 *an = anim_of(sprite, anim);
    u32 n = rd16(an), i, acc = 0, len = anim_len(sprite, anim, 0xFF);
    t = len ? t % len : 0;
    for (i = 0; i < n; i++) {
        acc += an[4 + 4 * i + 1];
        if (t < acc)
            return i;
    }
    return n - 1;
}

static void eagle_step(u32 k, volatile struct Spear *sp)
{
    u32 fly = eagle_flies();
    if (sp->drawn)
        sp->age++;
    sp->drawn = 1;
#ifndef REDS_MUT_EAGLE_STILL    /* the soma-reds5 check's breakage: the eagle never flies */
    if (sp->age > fly)
        sp->x = sp->dx + (s32)(sp->age - fly) * (sp->right ? EAGLE_V : -EAGLE_V);
#endif
    if (off_screen(sp->x >> 10, sp->y >> 10, EAGLE_MARGIN)) {
        sp->on = 0;
        return;
    }
    if (sp->age >= fly) {
        if (anim_entry(sprite_of(EAGLE_GFX), 0, sp->age - fly) == 2 && sp->age > fly)
            soma_snd_soul(SND_EAGLE_WING, 0);
        missile_box(sp->x, sp->x + 1, sp->y, sp->y + 1);
        aria_box(k, sp->x >> 10, sp->y >> 10, -16, -8, 32, 16, sp->right, 0, 0);    /* 0x1020F8F0 */
    }
}

static u32 eagle_plan(struct Plan *pl, volatile struct Spear *sp0, u32 slot, u32 prio)
{
    const u8 *spr = sprite_of(EAGLE_GFX);
    u32 k, a1 = anim_len(spr, 1, 0xFF), fly = eagle_flies(), f;
    for (k = 0; k < 6; k++) {
        volatile struct Spear *sp = &sp0[k];
        if (sp->on != K_EAGLE || !sp->drawn)
            continue;
        f = sp->age < a1 ? anim_frame(spr, 1, sp->age) : sp->age < fly ? anim_frame(spr, 2, sp->age - a1)
            : anim_loop(spr, 0, sp->age - fly);
        slot = frame_put(pl, spr, f, (sp->x >> 10) - cam_x(), (sp->y >> 10) - cam_y(), sp->right, slot, prio);
    }
    return slot;
}

/* ---- the souls that stand with him: Beam Skeleton (cvaos SkillBeamSkeletonUse 0x080289B4), Legion (SkillLegionUse
 * 0x0802C0D4) and Demon Lord (SkillDemonLordUse 0x0802BF68, its flame SkillFlameDemonUpdate 0x0802BD1C); read whole;
 * measured) ----
 * Each one picture (its soul graphics entry's animation 0, played once) facing as he faced at the throw:
 *  - Beam Skeleton (entry 19): at his whole pixel 20 px in front and 16 px up, every frame (it follows him); its box
 *    its frame's (the beam's 88 x 16 from frame 10), mirrored as it faces; song 0x1A9 at the throw, the looped hum 0xCE
 *    from its animation's entry 10 to its end; out while its animation runs (59 frames), gone the frame after.
 *  - Legion (entry 29): at his whole pixel, every frame; its box its frame's (128 x 40 with its lasers); 0x1A9, and
 *    0xCE from its entry 12; gone on its animation's last frame (it ends as it is reached: 76 frames shown). Aria also
 *    ends it at once while his flags +0x10 have bit 0x80, whose meaning is not read: not built.
 *  - Demon Lord (entry 28): where it was made, 8 px in front and 16 px up; no box of its own; song 0x1A4; on its 29th
 *    frame (age 28) it looses a flame (0x12A) from 10 px in front of it and 2 px up: the flame's frame 9 (32 x 32,
 *    affine), its box that frame's (24 x 24 about it), moving from that frame (sub_0806D3D8: v += a, then the move) at
 *    1.5 px a frame forward and 1/64 more each frame, turning 0x234 a frame (back thrown left); more than 32 px off the
 *    screen it is deleted at once (sub_0806D128(e, 3)); Aria's sparks every 8 frames (its common sheet) not built.
 *    The demon goes on its animation's last frame (37 frames shown).
 *  - Lightning Doll (entry 9; SkillLightningDollUse 0x080277B0): where it was made, 16 px in front and 28 px up, upside
 *    down by chance (+0x58 bit 7); songs 0x1A9 (0x1A2 while Aria's lock holds a nearly beaten enemy: the station has
 *    none) and 0xE9; its box (0, -16, w, 32) with w 16, growing 8 a frame once its animation is past its entry 3 while
 *    w is at most 127 (the s8 test: to 128), mirrored as it faces, upside down with it; it goes as its animation's last
 *    frame is reached (24 frames shown); more than 24 px off the screen it is deleted at once. At its entry 8 Aria loads
 *    a flash palette (0x0820B188, not built). While its animation is before its entry 4 Aria puts it at him again when
 *    his flags +0x10 hold bit 0x100, not read (not built: it stays where made).
 *  - Valkyrie (entry 2; SkillValkyrieUse 0x08024CBC): where it was made, 20 px in front and 16 px up; song 0x1AF; its box
 *    its frame's (her strikes, 48 x 48), mirrored; at its animation's end (58 frames) it blinks 10 frames more and goes
 *    (68 frames shown); Aria's sparkles every 4 frames from its 20th (its common sheet) not built.
 * More than 48 px off the screen any of them goes (sub_0806D128(e, 4)). Closed forms of the age: dx, dy the demon's
 * place; x, y the picture's (Beam, Legion) or the flame's. vy: bit 0 the flame gone (off the screen), bit 1 the hum
 * started, bits 8-15 its animation's entry, 16-23 the frames into it, 24-31 its frames out (the animation's length,
 * taken at the throw): the animation stepped once a frame (Legion's 34 entries walked from the start several times a
 * frame lost frames on the MARS demo base, measured). */
#define DEMON_FLAME_AT 28                                /* +0xD counted to 0x1D */
#define DEMON_FLAME_FRAME 9
#define DEMON_FLAME_TURN 0x234
#define DEMON_FLAME_MARGIN 32
#define ATT_MARGIN 48
#define SND_BEAM 0x1A9
#define SND_HUM 0xCE
#define SND_DEMON 0x1A4
#define SND_DEMON_FLAME 0x12A
#define ATT_FLAME_GONE 1u
#define ATT_HUM 2u
#define SND_DOLL 0xE9
#define SND_VALK 0x1AF
#define DOLL_W0 16                                       /* the doll's box width at first (+0xD = 0x10) */
#define DOLL_UP 4u                                       /* vy bit 2: the doll upside down */
#define VALK_BLINK 10

static u32 att_gfx(u32 kind)
{
    return kind == K_BEAM ? 19 : kind == K_LEGION ? 29 : kind == K_DOLL ? 9 : kind == K_VALK ? 2 : 28;
}
/* frames shown: the Beam Skeleton's whole animation; Legion's and the demon's but the last (they go as it ends) */
static u32 att_life(u32 kind)
{
    u32 n = anim_len(sprite_of(att_gfx(kind)), 0, 0xFF);
    return kind == K_BEAM || kind == K_VALK ? n : n - 1;
}
static void att_place(volatile struct Spear *sp, u32 kind)
{
    s32 hx = (S_X >> 10) << 10, hy = (S_Y >> 10) << 10;
    if (kind == K_BEAM) {
#ifndef REDS_MUT_ATT_PLACE      /* the soma-reds5 check's breakage: the Beam Skeleton at his whole pixel itself */
        sp->x = hx + (sp->right ? PX(20) : -PX(20));
        sp->y = hy - PX(16);
#else
        sp->x = hx;
        sp->y = hy;
#endif
    } else if (kind == K_LEGION) {
        sp->x = hx;
        sp->y = hy;
    }
}
/* The flame's place m frames after it was made (moved from its first): 1.5 m + m (m + 1) / 128 px, in 1/1024 px. */
static s32 flame_off(s32 m) { return 1536 * m + 8 * m * (m + 1); }

/* The entry e of a soul's animation 0: its frame (byte 0) and its frames shown (byte 1). */
static const u8 *att_entry(const u8 *spr, u32 e) { return anim_of(spr, 0) + 4 + 4 * e; }
#define ATT_E(w) ((u32)(w) >> 8 & 0xFF)
#define ATT_T(w) ((u32)(w) >> 16 & 0xFF)
#define ATT_LIFE(w) ((u32)(w) >> 24 & 0xFF)

static void att_begin(volatile struct Spear *sp, u32 kind, s32 hx, s32 hy)
{
    sp->vy = (s32)(att_life(kind) << 24);
    if (kind == K_DEMON) {
        sp->x = sp->dx = hx + (sp->right ? PX(8) : -PX(8));
        sp->y = sp->dy = hy - PX(16);
        soma_snd_soul(SND_DEMON, 1);
    } else if (kind == K_DOLL || kind == K_VALK) {
        s32 f = kind == K_DOLL ? 16 : 20, u = kind == K_DOLL ? 28 : 16;
        sp->x = hx + (sp->right ? PX(f) : -PX(f));
        sp->y = hy - PX(u);
        sp->dx = -1;
        if (kind == K_DOLL && (chance(5) & 1))
            sp->vy |= (s32)DOLL_UP;
        soma_snd_soul(kind == K_DOLL ? SND_BEAM : SND_VALK, 1);
        if (kind == K_DOLL)
            soma_snd_soul(SND_DOLL, 0);
    } else {
        att_place(sp, kind);
        sp->dx = -1;                                /* (no box's blocks met yet) */
        soma_snd_soul(SND_BEAM, 1);
    }
}

static void att_step(u32 k, volatile struct Spear *sp)
{
    u32 kind = sp->on, w = (u32)sp->vy, hum = kind == K_BEAM ? 10 : 12, e = ATT_E(w), tt = ATT_T(w), fr;
    const u8 *spr = sprite_of(att_gfx(kind)), *b;
    if (sp->drawn) {
        sp->age++;
        if (++tt >= att_entry(spr, e)[1]) {         /* the animation, one step a frame */
            tt = 0;
            e++;
        }
    }
    sp->drawn = 1;
    if ((u32)sp->age < ATT_LIFE(w))
        w = (w & ~0x00FFFF00u) | e << 8 | tt << 16;
    fr = (u32)sp->age < ATT_LIFE(w) ? att_entry(spr, ATT_E(w))[0] : 0;
    if (kind == K_DEMON) {
        s32 m = (s32)sp->age - (DEMON_FLAME_AT - 1);
        if (sp->age == DEMON_FLAME_AT)
            soma_snd_soul(SND_DEMON_FLAME, 0);
        if (m >= 1 && !(w & ATT_FLAME_GONE)) {
            s32 x0 = sp->dx + (sp->right ? PX(10) : -PX(10));
#ifdef REDS_MUT_FLAME_STILL     /* the soma-reds5 check's breakage: the flame does not move */
            m = 0;
#endif
            sp->x = x0 + (sp->right ? flame_off(m) : -flame_off(m));
            sp->y = sp->dy - PX(2);
            if (off_screen(sp->x >> 10, sp->y >> 10, DEMON_FLAME_MARGIN))
                w |= ATT_FLAME_GONE;                /* deleted at once */
            else {
                b = frame_box(spr, DEMON_FLAME_FRAME);
                missile_box(sp->x, sp->x + 1, sp->y, sp->y + 1);
                if (b)
                    aria_box(k, sp->x >> 10, sp->y >> 10, (signed char)b[0], (signed char)b[1], b[2], b[3], !sp->right,
                             0, 0);
            }
        }
        if ((u32)sp->age >= ATT_LIFE(w) && (sp->age < DEMON_FLAME_AT || (w & ATT_FLAME_GONE))) {
            sp->on = 0;
            return;
        }
        sp->vy = (s32)w;
        return;
    }
    if (kind == K_VALK && (u32)sp->age >= ATT_LIFE(w) && (u32)sp->age < ATT_LIFE(w) + VALK_BLINK)
        fr = att_entry(spr, ATT_E(w))[0];           /* (blinking on its last frame) */
    else if ((u32)sp->age >= ATT_LIFE(w)) {
        if (w & ATT_HUM)
            soma_snd_soul_stop(SND_HUM);
        sp->on = 0;
        return;
    }
    if (kind == K_DOLL) {
        const u8 *an = anim_of(spr, 0);
        s32 past = an[5] + an[9] + an[13] + an[17];      /* its entries 0-3 (8 frames) */
        s32 dw = DOLL_W0 + 8 * ((s32)sp->age >= past ? (s32)sp->age - past + 1 : 0);
        if (dw > 128)
            dw = 128;                               /* (8 more while it is at most 127: to 128) */
#ifdef REDS_MUT_DOLL_SHORT      /* the soma-reds5 check's breakage: the lightning never grows */
        dw = DOLL_W0;
#endif
        sp->vy = (s32)w;
        if (off_screen(sp->x >> 10, sp->y >> 10, 24)) {
            sp->on = 0;
            return;
        }
        {
            s32 x = sp->x >> 10, y = sp->y >> 10, l = sp->right ? x : x - (s32)dw + 1;
            u32 up = w & DOLL_UP;
            s32 t = up ? y - 15 : y - 16;
            s32 key = (l & 0xFFF) | (t & 0xFFF) << 12 | (s32)(dw & 0x7F) << 24;
            if (key != sp->dx) {
                sp->dx = key;
                missile_box(PX(l), PX(l + (s32)dw), PX(t), PX(t + 32));
            }
            aria_box(k, x, y, 0, -16, (s32)dw, 32, !sp->right, up != 0, 0);    /* 0x2000F000 + (w << 16) */
        }
        return;
    }
    if (kind != K_VALK)
        att_place(sp, kind);
    if ((kind == K_BEAM || kind == K_LEGION) && ATT_E(w) == hum && !(w & ATT_HUM)) {
        soma_snd_soul(SND_HUM, 0);
        w |= ATT_HUM;
    }
    sp->vy = (s32)w;
    if (off_screen(sp->x >> 10, sp->y >> 10, ATT_MARGIN)) {
        if (w & ATT_HUM)
            soma_snd_soul_stop(SND_HUM);
        sp->on = 0;
        return;
    }
    b = frame_box(spr, fr);
    if (b) {
        /* its blocks once a box: only when the box's place or frame changed (a beam's box held still over solid
         * cells put each through ClipdataProcess every frame: Legion's 128 x 40 lost a frame in four, measured);
         * dx keeps the last box's key (unused else; a door shifts it, which only makes it test again) */
        s32 x = sp->x >> 10, y = sp->y >> 10, bx = (signed char)b[0], w = b[2];
        s32 l = sp->right ? x + bx : x - bx - w + 1, t = y + (signed char)b[1];
        s32 key = (l & 0xFFF) | (t & 0xFFF) << 12 | (s32)(fr & 0x7F) << 24;
        if (key != sp->dx) {
            sp->dx = key;
            missile_box(PX(l), PX(l + w), PX(t), PX(t + b[3]));
        }
        aria_box(k, x, y, bx, (signed char)b[1], w, b[3], !sp->right, 0, 0);
    }
}

/* The flame: affine 32 x 32 as two 32 x 16 halves (as the Giant Skeleton's skull, th_turn_draw), matrix 31 - k, Aria's
 * for its angle, mirrored thrown left (sub_0803E058 with its facing bit). */
static u32 flame_draw(volatile struct Spear *sp, u32 k, u32 slot, u32 prio, u32 tile)
{
    s32 m = (s32)sp->age - (DEMON_FLAME_AT - 1), a = (sp->right ? 1 : -1) * DEMON_FLAME_TURN * m, c, sn, x, y, ox, oy, h;
    u32 idx = mslot(k);
    c = q8(sine16(a + 0x4000));
    sn = q8(sine16(a));
    sa_gOamData[(idx * 4 + 0) * 4 + 3] = (u16)(sp->right ? c : -c);   /* (mirrored thrown left, as the bone's) */
    sa_gOamData[(idx * 4 + 1) * 4 + 3] = (u16)(sp->right ? sn : -sn);
    sa_gOamData[(idx * 4 + 2) * 4 + 3] = (u16)-sn;
    sa_gOamData[(idx * 4 + 3) * 4 + 3] = (u16)c;
    x = (sp->x >> 10) - cam_x();
    y = (sp->y >> 10) - cam_y();
    ox = (8 * sn + 128) >> 8;
    oy = (8 * c + 128) >> 8;
    for (h = 0; h < 2 && slot < 128; h++) {
        s32 cx = h ? x - ox : x + ox, cy = h ? y + oy : y - oy;
        u16 *o;
        if (cx <= -32 || cx >= 240 + 32 || cy <= -16 || cy >= 160 + 16)
            continue;
        o = sa_gOamData + 4 * slot;
        o[0] = (u16)(((cy - 16) & 0xFF) | 0x300 | (1u << 14));
        o[1] = (u16)(((cx - 32) & 0x1FF) | (idx << 9) | (2u << 14));
        o[2] = (u16)((tile + 4 * h) | (prio << 10) | (prow() << 12));
        slot++;
    }
    return slot;
}

static u32 att_plan(struct Plan *pl, volatile struct Spear *sp0, u32 kind, u32 slot, u32 prio)
{
    const u8 *spr = sprite_of(att_gfx(kind));
    u32 k;
    for (k = 0; k < 6; k++) {
        volatile struct Spear *sp = &sp0[k];
        s32 px, py;
        if (sp->on != kind || !sp->drawn)
            continue;
        px = (kind == K_DEMON ? sp->dx : sp->x) >> 10;
        py = (kind == K_DEMON ? sp->dy : sp->y) >> 10;
        if ((u32)sp->age < ATT_LIFE(sp->vy))
            slot = frame_put_v(pl, spr, att_entry(spr, ATT_E(sp->vy))[0], px - cam_x(), py - cam_y(), !sp->right,
                               kind == K_DOLL && ((u32)sp->vy & DOLL_UP), slot, prio);
        else if (kind == K_VALK && (u32)sp->age < ATT_LIFE(sp->vy) + VALK_BLINK
                 && !(((u32)sp->age - ATT_LIFE(sp->vy)) & 1))   /* (its blink: every other frame, INFERRED) */
            slot = frame_put(pl, spr, att_entry(spr, ATT_E(sp->vy))[0], px - cam_x(), py - cam_y(), !sp->right,
                             slot, prio);
        if (kind == K_DEMON && sp->age >= DEMON_FLAME_AT && !((u32)sp->vy & ATT_FLAME_GONE)) {
            /* the flame's 32 x 32 cell in two halves at the plan's next 8 columns (planned as a frame of 32 x 16
             * pieces would not turn): its tiles from the plan's last free columns */
            u32 np;
            const u8 *part = frame_parts(spr, DEMON_FLAME_FRAME, &np);
            u32 t0 = cell_tile(pl, part[4] >> 3, part[5] >> 3, 4, 2), t1 = cell_tile(pl, part[4] >> 3,
                                                                                          (part[5] >> 3) + 2, 4, 2);
            if (!pl->copy && t0 && t1 == t0 + 4)
                slot = flame_draw(sp, k, slot, prio, t0);
        }
    }
    return slot;
}

/* ---- Nightmare (canister 14; cvaos SkillNightmareUse 0x0802A9DC, its copies sub_0802383C; read; measured) ----
 * A body (soul graphics entry 23, animation 0 looped) made 8 px in front of his whole pixel at his feet, facing against
 * him (its sprite faces left), songs 0x19C and 0xE1. From the throw's frame it moves forward: v += a, then the move
 * (sub_0806D3D8), v from 0.25 and a 0.125 px a frame (capped at 8). For its first 16 frames it materializes: Aria draws
 * it affine, stretched across by 4096 / (age + 1) in 8.8 down to 1, semi-transparent, with sparks of its common sheet;
 * on the station it is drawn at its own width from the start, marked semi-transparent (a Reading: Fusion shows it
 * opaque, 7.2), the sparks not built. From its 17th frame (age 16) two copies follow it, 3 and 7 frames behind with the
 * pictures they had (semi-transparent; drawn by turns as the Tiny Devil's, 14.3; with its current picture on the
 * station, a Reading: two of its frames do not fit the red souls' 29 tile columns). Its box its frame's (56 x 32),
 * mirrored by its facing. More than 32 px off the screen it is deleted at once (sub_0806D128(e, 3)). Measured thrown
 * left: -8.625 from his exact place on frame 0, -9.125 on 1, -19.25 on 10, -42.375 on 20, -126.125 on 40; its matrix's
 * pa 4096, 2048, ..., 409 on frame 10 (the state of 9), 256 from 16; state 2 from frame 16.
 * A closed form of its age: dx where it was made; its copies' places and pictures its own of 3 and 7 frames before. */
#define NMARE_GFX 23
#define NMARE_FRONT 8
#define NMARE_SOLID 16                                   /* its materializing frames */
#define NMARE_MARGIN 32
#define SND_NMARE 0x19C
#define SND_NMARE2 0xE1

static s32 nmare_off(s32 a)                              /* its distance after the moves of frames 0..a, 1/1024 px */
{
    s32 i, d = 0, v = 256;                               /* v_i = 0.25 + 0.125 i, capped at 8 */
#ifdef REDS_MUT_NMARE_STILL     /* the soma-reds5 check's breakage: it does not move */
    return 0;
#endif
    for (i = 1; i <= a + 1; i++) {
        v = 256 + 128 * i;
        d += v > 8192 ? 8192 : v;
    }
    return d;
}

static void nmare_begin(volatile struct Spear *sp, s32 hx, s32 hy)
{
    sp->x = sp->dx = hx + (sp->right ? PX(NMARE_FRONT) : -PX(NMARE_FRONT));
    sp->y = sp->dy = hy;
    soma_snd_soul(SND_NMARE, 1);
    soma_snd_soul(SND_NMARE2, 0);
}

static void nmare_step(u32 k, volatile struct Spear *sp)
{
    const u8 *spr = sprite_of(NMARE_GFX), *b;
    s32 d;
    if (sp->drawn)
        sp->age++;
    sp->drawn = 1;
    d = nmare_off(sp->age);
    sp->x = sp->dx + (sp->right ? d : -d);
    if (off_screen(sp->x >> 10, sp->y >> 10, NMARE_MARGIN)) {
        sp->on = 0;
        return;
    }
    missile_box(sp->x, sp->x + 1, sp->y - PX(16), sp->y - PX(16) + 1);
    b = frame_box(spr, anim_loop(spr, 0, sp->age));
    if (b)
        aria_box(k, sp->x >> 10, sp->y >> 10, (signed char)b[0], (signed char)b[1], b[2], b[3], sp->right, 0, 0);
}

static u32 nmare_plan(struct Plan *pl, volatile struct Spear *sp0, u32 slot, u32 prio)
{
    const u8 *spr = sprite_of(NMARE_GFX);
    u32 k;
    for (k = 0; k < 6; k++) {
        volatile struct Spear *sp = &sp0[k];
        u32 c, semi = sp->age < NMARE_SOLID ? 0x400 : 0;
        if (sp->on != K_NMARE || !sp->drawn)
            continue;
        c = plan_frame(pl, spr, anim_loop(spr, 0, sp->age), sp->right, 0);
        if (!pl->copy && c != 0xFF)
            slot = put_cached(pl, c, (sp->x >> 10) - cam_x(), (sp->y >> 10) - cam_y(), slot, prio, semi);
        if (sp->age >= NMARE_SOLID) {           /* a copy, 3 frames behind on even ages, 7 on odd */
            s32 back = (sp->age & 1) ? 7 : 3, a = (s32)sp->age - back, d;
            if (a < NMARE_SOLID)
                a = NMARE_SOLID;
            d = nmare_off(a);
            /* (its current frame, not the one it had: two of its 64 x 32 frames take 32 tile columns, and the red
             * souls have 29; a Reading) */
            c = plan_frame(pl, spr, anim_loop(spr, 0, sp->age), sp->right, 0);
            if (!pl->copy && c != 0xFF)
                slot = put_cached(pl, c, ((sp->dx + (sp->right ? d : -d)) >> 10) - cam_x(), (sp->y >> 10) - cam_y(),
                                  slot, prio, 0x400);
        }
    }
    return slot;
}

/* ---- Lane O3 (m8-soma-souls.md 40.5): Evil Butcher and Ripper, their knife (cvaos Skill_EvilButcher_Ripper_Use
 * 0x08023A70, decompiled in src/code/code_080211F0.c, and its hit callback sub_0802D9BC, read whole; measured with
 * red_soul.py, thrown left, no enemy) ----
 * The record's +0xE is the knife's entry in Aria's table 0x084F128C (16 B: +0 tiles, +4 palette, +8 sprite, as a soul
 * graphics entry; +0xC its frame): Evil Butcher 0 (frame 0), Ripper 1 (frame 1). Made at his whole pixel 26 px up,
 * facing as he does, song 0xE6, moved on the throw's frame: 6 px a frame forward (measured -6.25 on frame 0 from his
 * exact place, -222.25 on 36, all Aria's arithmetic), its box 2 x 2 (0x0202FFFF). A wall (Aria's side probe 6 px out at
 * its middle, sub_08002058 / sub_0800207C: a solid block puts it back out of the cell) bounces it: song 0x138, 1.5 px a
 * frame back and 2 up, falling 0.125 more a frame, turning 1/20 of a turn a frame, its box off, blinking, 50 frames,
 * then gone. The first enemy it meets (the callback): it holds on at its place against the enemy (Arachne's stick,
 * sub_080239E4), its box 20 x 16 (0x1014F8F6); Evil Butcher's goes the frame after; Ripper's stays 120 frames,
 * meeting the enemy again as Aria's wait for it allows (20, set by the throw: every 21 frames, as the spear's,
 * INFERRED), and goes when 21 frames pass with no new hit or the enemy has no health; then 15 frames blinking, box off.
 * More than 48 px off the screen it goes (sub_0806D128 entry 4, read: 48 px each way). Its picture the sprite's frame,
 * one 16 x 16 cell, mirrored as it faces (Aria's affine entry with the facing's matrix, measured [-256, 0, 0, 256]
 * thrown left: the same pixels); while it falls, affine, Aria's matrix for its angle (sub_0803E058, as the Demon
 * Lord's flame, 14.8). Element: the record's +0xC (both Slash, 1).
 * vy: bits 0-15 its vertical speed (1/256 px a frame), 16-23 its count, 24-26 its state (1 flying, 2 falling, 3
 * blinking, 4 gone, 5 held), bit 27 blinking's second phase. dx: the cell its middle was last in; dy: frames since
 * its last hit while held. */
#define K_KNIFE 0x27
#define KNIFE_UP 26
#define KNIFE_V 6144                                     /* 0x60000 */
#define KNIFE_PROBE 6
#define KNIFE_BACK 1536                                  /* 0x18000 */
#define KNIFE_JUMP 2048                                  /* 0x20000 */
#define KNIFE_G 128                                      /* 0x2000 */
#define KNIFE_BOUNCE 50
#define KNIFE_HOLD 120                                   /* the callback's +0xD = 0x78 */
#define KNIFE_BLINK 15
#define KNIFE_REHIT 21
#define KNIFE_LOST 21                                    /* +0x26 counted past 20 */
#define KNIFE_MARGIN 48
#define SND_KNIFE 0xE6
#define SND_KNIFE_WALL 0x138
extern void soma_a_red_knife_use(void);                  /* cvaos Skill_EvilButcher_Ripper_Use */
extern const u8 soma_a_knives[];                         /* Aria's knife table 0x084F128C, 16 B an entry */
static const u8 *knife_rec(void) { return soma_a_knives + 16 * rd16(sa_aria_red_souls + reds_soul() * 16 + 0xE); }
static const u8 *knife_sheet(void) { return rdp(knife_rec()) + 4; }

static void knife_begin(volatile struct Spear *sp, s32 hx, s32 hy)
{
    u32 k = (u32)(sp - sp0_of());
    sp->x = hx;
    sp->y = hy - PX(KNIFE_UP);
    sp->dx = -1;
    sp->dy = 0;
    sp->vy = (s32)(1u << 24);
    SIDE_TARGET_P(k)[0] = 0;
    soma_snd_soul(SND_KNIFE, 1);
}

static void knife_step(u32 k, volatile struct Spear *sp)
{
    u32 w = (u32)sp->vy, st = TH_ST(w), d = TH_D(w), i = SIDE_TARGET_P(k)[0], butcher = !knife_rec()[0xC], st0 = st;
    s32 vy = TH_VY(w) << 2;
    volatile u8 *s = sa_gSpriteData + (i && i != TGT_HERO ? i - 1 : 0) * 0x38;
    if (st == 4) {
        sp->on = 0;
        return;
    }
    if (st0 == 2 || st0 == 3) {                     /* blinking (Aria's +0xF: 1, then 2 for its last 10) */
        if (d)
            d--;
        else {
            sp->on = 0;                             /* (case 4 at once) */
            return;
        }
    }
    if (sp->drawn)
        sp->age++;
    sp->drawn = 1;
    if (st == 1) {
        s32 x, y, px, push = 0;
        sp->x += sp->right ? KNIFE_V : -KNIFE_V;
        x = sp->x >> 10;
        y = sp->y >> 10;
        px = sp->right ? x + KNIFE_PROBE : x - KNIFE_PROBE;
        if (!OWN && solid_px(px, y))                /* (an owner's knife passes walls: it breaks nothing either) */
            push = sp->right ? -((px & 15) + 1) : 16 - (px & 15);
#ifdef REDS_MUT_KNIFE_NO_WALL   /* the soma-reds5b check's breakage: walls do nothing to it */
        push = 0;
#endif
        if (push) {
            wall_hit(px, y);            /* lane PB: the block it strikes takes a missile's hit before it bounces */
            sp->x += PX(push);
            st = 2;
            d = KNIFE_BOUNCE;
            vy = -KNIFE_JUMP;
            soma_snd_soul(SND_KNIFE_WALL, 0);
        }
    } else if (st == 2) {
        sp->x += sp->right ? -KNIFE_BACK : KNIFE_BACK;
        sp->y += vy;
        vy += KNIFE_G;
    }
    if (st == 5) {                                  /* held against what it hit */
        if (i == TGT_HERO) {
            sp->x = ((s32)(OWN ? OWN->tx : 0) << 10) + (s32)SIDE_TRAIL_P(k)[0];
            sp->y = ((s32)(OWN ? OWN->ty : 0) << 10) + (s32)SIDE_TRAIL_P(k)[1];
        } else if (!(*(volatile u16 *)s & 1) || *(volatile u16 *)(s + 0x14) == 0) {
            st = 4;                                 /* (the enemy has no health: it goes) */
        } else {
            sp->x = ((s32)*(volatile u16 *)(s + 4) << 8) + (s32)SIDE_TRAIL_P(k)[0];
            sp->y = ((s32)*(volatile u16 *)(s + 2) << 8) + (s32)SIDE_TRAIL_P(k)[1];
        }
        if (st == 5 && (butcher || sp->dy++ > KNIFE_LOST - 1))
            st = 4;
        else if (st == 5 && --d == 0) {
            st = 3;
            d = KNIFE_BLINK;
        }
        if (st == 5) {                              /* (its enemy's bit alone: Aria's wait is the enemy's own) */
            u32 bit = i && i != TGT_HERO ? 1u << (i - 1) : 0;
            if (sp->dy % KNIFE_REHIT == 0)
                (*hmask(k)) &= ~bit;                /* Aria's wait for it run out: it may meet the enemy again */
            aria_box(k, sp->x >> 10, sp->y >> 10, -10, -8, 20, 16, !sp->right, 0, 0);
            if (bit && ((*hmask(k)) & bit) && sp->dy % KNIFE_REHIT == 0)
                sp->dy = 0;                         /* met again (the callback's +0x26 = 0) */
        }
    }
    if (off_screen(sp->x >> 10, sp->y >> 10, KNIFE_MARGIN)) {
        sp->on = 0;
        return;
    }
    if (st == 1) {
        s32 cell = (sp->x >> 14) | (sp->y >> 14) << 16;
        u32 before = (*hmask(k));
        if (cell != sp->dx) {
            sp->dx = cell;
            missile_box(sp->x, sp->x + 1, sp->y, sp->y + 1);
        }
        aria_box(k, sp->x >> 10, sp->y >> 10, -1, -1, 2, 2, !sp->right, 0, 0);
#ifndef REDS_MUT_KNIFE_LOOSE    /* the soma-reds5b check's breakage: it flies on through what it hit */
        if ((*hmask(k)) != before) {                /* the callback: held from the next frame */
            u32 j, m = (*hmask(k)) & ~before;
            for (j = 0; j < 24 && !(m >> j & 1); j++)
                ;
            st = 5;
            d = KNIFE_HOLD;
            sp->dy = 0;
            if (OWN) {
                SIDE_TARGET_P(k)[0] = TGT_HERO;
                SIDE_TRAIL_P(k)[0] = (u32)(sp->x - ((s32)OWN->tx << 10));
                SIDE_TRAIL_P(k)[1] = (u32)(sp->y - ((s32)OWN->ty << 10));
            } else {
                s = sa_gSpriteData + j * 0x38;
                SIDE_TARGET_P(k)[0] = (u8)(j + 1);
                SIDE_TRAIL_P(k)[0] = (u32)(sp->x - ((s32)*(volatile u16 *)(s + 4) << 8));
                SIDE_TRAIL_P(k)[1] = (u32)(sp->y - ((s32)*(volatile u16 *)(s + 2) << 8));
            }
        }
#endif
    }
    sp->vy = (s32)(((u32)(vy >> 2) & 0xFFFF) | d << 16 | st << 24);
}

static u32 knife_plan(struct Plan *pl, volatile struct Spear *sp0, u32 slot, u32 prio)
{
    const u8 *rec = knife_rec(), *spr = rdp(rec + 8);
    u32 k;
    for (k = 0; k < 6; k++) {
        volatile struct Spear *sp = &sp0[k];
        u32 w = (u32)sp->vy, st = TH_ST(w), d = TH_D(w), n;
        if (sp->on != K_KNIFE || !sp->drawn)
            continue;                               /* (state 4, gone the next frame, is still drawn: Aria's) */
        if ((st == 2 || st == 3) && (d & 1))
            continue;                               /* (blinking: shown every other frame, INFERRED as 7.7's) */
        n = frame_put(pl, spr, rec[0xC], (sp->x >> 10) - cam_x(), (sp->y >> 10) - cam_y(), !sp->right, slot, prio);
        if (st == 2 && n > slot && !pl->copy) {     /* falling: affine, Aria's matrix for its angle */
            s32 a = (s32)((KNIFE_BOUNCE - d - 1) << 16) / 20, c = q8(sine16(a + 0x4000)), sn = q8(sine16(a));
            u32 idx = mslot(k);
            u16 *o = sa_gOamData + 4 * slot;
            if (sp->right)
                a = -a;
            c = q8(sine16(a + 0x4000));
            sn = q8(sine16(a));
            sa_gOamData[(idx * 4 + 0) * 4 + 3] = (u16)(sp->right ? c : -c);
            sa_gOamData[(idx * 4 + 1) * 4 + 3] = (u16)(sp->right ? sn : -sn);
            sa_gOamData[(idx * 4 + 2) * 4 + 3] = (u16)-sn;
            sa_gOamData[(idx * 4 + 3) * 4 + 3] = (u16)c;
            o[0] |= 0x100;
            o[1] = (u16)((o[1] & ~0x3E00u) | idx << 9);
        }
        slot = n;
    }
    return slot;
}

/* ==== Lane O4, round 5 (docs/design/m8-soma-souls.md 40.7 on): part 2 of the red souls ====
 *
 * Each measured in Aria first (tools/spikes/soma-souls/red_soul.py, thrown left in the room of 0x8001; Aria's frame f
 * is a slot's age f: its first step runs on the throw's frame) and its routine read (ref/cvaos asm). Element: the
 * record's +0xC, read by lane R's rule in combat.c sc_red_hits as for every red soul; nothing here names one.
 *
 * The slot of these kinds: x, y its place (1/1024 px); vy bits 0-15 a vertical speed (1/256 px a frame), 16-23 a count
 * (Aria's +0x0D), 24-27 its state (Aria's +0x0A), bit 28 a hit seen this frame (Aria's hit callback sets +0x18 during
 * the collision pass, which its update reads the frame after), bits 29-31 the soul's own; dy the cell its middle last
 * entered (its missile blocks are met once as it enters a cell); dx the soul's own. SIDE_FRAMES_P(k) holds an
 * animation stepped once a frame (o4_anim) or the soul's own word; SIDE_TRAIL_P(k) the soul's own. */
#define K_WOLF 0x28                                      /* Werewolf */
#define K_HARPY 0x29
#define K_UNE 0x2A
#define K_NEEDLES 0x2B
#define K_MANEATER 0x2C
#define K_UKOBACK 0x2D
#define K_FISHH 0x2E                                     /* Fish Head */
#define K_O4_LAST 0x39                                   /* (to Killer Doll, 0x39: below) */
#define O4_VY(w) ((s32)(s16)((u32)(w) & 0xFFFF) << 2)   /* in 1/1024 px a frame */
#define O4_D(w) ((u32)(w) >> 16 & 0xFF)
#define O4_ST(w) ((u32)(w) >> 24 & 15)
#define O4_HIT (1u << 28)
#define O4_F1 (1u << 29)
#define O4_F2 (1u << 30)
#define O4_F3 (1u << 31)
static u32 o4_pack(s32 vy, u32 d, u32 st, u32 fl)
{
    return ((u32)(vy >> 2) & 0xFFFF) | (d & 0xFF) << 16 | (st & 15) << 24 | (fl & 0xF0000000u);
}
extern void soma_a_red_wolf_use(void);                   /* cvaos SkillWerewolfUse */
extern void soma_a_red_harpy_use(void);                  /* cvaos SkillHarpyUse */
extern void soma_a_red_une_use(void);                    /* cvaos SkillUneUse */
extern void soma_a_red_needles_use(void);                /* cvaos SkillNeedlesUse */
extern void soma_a_red_maneater_use(void);               /* cvaos SkillManEaterUse */
extern void soma_a_red_ukoback_use(void);                /* cvaos SkillUkobackUse */
extern void soma_a_red_fishhead_use(void);               /* cvaos SkillFishHeadUse */
extern const u8 soma_a_une_probe[];                      /* Une's probe table for its room move (cvaos 0x084F13AA) */

/* Slot k's box (Aria's at its whole pixel, mirrored when hf) put to the sprites; 1 when it met a sprite it had not. */
static u32 o4_box(u32 k, volatile struct Spear *sp, s32 bx, s32 by, s32 w, s32 h, u32 hf)
{
    u32 before = *hmask(k);
    aria_box(k, sp->x >> 10, sp->y >> 10, bx, by, w, h, hf, 0, 0);
    return *hmask(k) != before;
}
/* The same with frame f's own box (none: nothing, as Aria turns the box off: its +0x72 bit 2). */
static u32 o4_fbox(u32 k, volatile struct Spear *sp, const u8 *spr, u32 f, u32 hf)
{
    const u8 *b = frame_box(spr, f);
    return b ? o4_box(k, sp, (signed char)b[0], (signed char)b[1], b[2], b[3], hf) : 0;
}
/* Its middle (my px above its place) through the missile blocks once as it enters a cell (dy keeps the cell). */
static void o4_blocks(volatile struct Spear *sp, s32 my)
{
    s32 y = sp->y - PX(my), cell = (sp->x >> 14) | (y >> 14) << 16;
    if (cell != sp->dy) {
        sp->dy = cell;
        missile_box(sp->x, sp->x + 1, y, y + 1);
    }
}
/* An animation stepped once a frame in SIDE_FRAMES_P(k): bits 0-7 its entry, 8-15 frames into it, 16-23 the frame
 * shown (as att_*: an animation walked from its start every frame cost frames on MARS, 14.8). */
#define AN_F(a) ((u32)(a) >> 16 & 0xFF)
static void o4_anim_set(u32 k, const u8 *spr, u32 anim) { SIDE_FRAMES_P(k)[0] = (u32)anim_of(spr, anim)[4] << 16; }
static u32 o4_anim_step(u32 k, const u8 *spr, u32 anim, u32 loop)
{
    const u8 *an = anim_of(spr, anim);
    u32 a = SIDE_FRAMES_P(k)[0], e = a & 0xFF, t = (a >> 8 & 0xFF) + 1, n = rd16(an);
    if (t >= an[4 + 4 * e + 1]) {
        t = 0;
        if (++e >= n)
            e = loop ? 0 : n - 1;
    }
    SIDE_FRAMES_P(k)[0] = (a & 0xFF000000u) | e | t << 8 | (u32)an[4 + 4 * e] << 16;     /* (bits 24-31 the soul's) */
    return an[4 + 4 * e];
}
static u32 o4_frame(u32 k) { return AN_F(SIDE_FRAMES_P(k)[0]); }
/* A second slot made for a soul that makes more than one object; 6 when none is free (Aria's table full). */
static u32 o4_make(u32 kind, u32 right, s32 x, s32 y)
{
    u32 j = free_slot();
    volatile struct Spear *sp;
    if (j >= 6)
        return 6;
    sp = &sp0_of()[j];
    sp->on = (u8)kind;
    sp->right = (u8)right;
    sp->age = 0;
    sp->drawn = 0;
    sp->x = sp->dx = x;
    sp->y = y;
    sp->dy = -1;
    sp->vy = 0;
    (*hmask(j)) = 0;
    return j;
}

/* ---- Werewolf (canister 10; cvaos SkillWerewolfUse 0x080284FC, read; measured) ----
 * A pillar of fire (soul graphics entry 14, animation 0 once) made 20 px in front of his whole pixel and 10 px up, then
 * dropped onto the floor below (sub_0802393C: the pixels 0, 8, ... 32 below tried in turn; on the first solid one it is
 * put on that cell; none, or still in a block: deleted at once, no song); song 0xD9. Each frame from the throw's it
 * moves 0.25 px forward with Aria's room move (sub_0806CAF8 with flag 4 and the cat's probe table 0x084F13B4: a wall
 * puts it back where it was, and with no floor under it it does not move); it goes as its animation's last frame is
 * reached (70 frames: shown 69, measured frames 0-68). Its box its frame's, mirrored. No off-screen test (read).
 * Measured thrown left: (-20.5, 0) from his exact place on frame 0 (at his feet), -0.25 more each frame. */
#define WOLF_GFX 14
#define WOLF_FRONT 20
#define WOLF_UP 10
#define WOLF_V 256                                       /* sub_0806CAF8(e, -0x4000, ...) */
#define SND_WOLF 0xD9

/* Aria's sub_0802393C (read): put on the floor below; 0 when there is none within 32 px or it is still in a block. */
static u32 o4_drop(volatile struct Spear *sp)
{
    s32 x = sp->x >> 10, y = sp->y >> 10, i;
    for (i = 0; i < 5; i++)
        if (solid_px(x, y + 8 * i)) {
            y = ((y + 8 * i) & ~15) - 1;
            sp->y = PX(y);
            return !solid_px(x, y);
        }
    return 0;
}

/* Lane PB (aria_box): a fire or runner made inside a block (and so deleted at once, as Aria does) gives that block a
 * missile's hit first: a missile block right before him breaks (y0 the place it was made at, before o4_drop). */
static void o4_made_in_block(volatile struct Spear *sp, s32 y0)
{
#ifndef REDS_MUT_BOX_POINT
    missile_box(sp->x, sp->x + 1, y0, y0 + 1);
#else
    (void)sp;
    (void)y0;
#endif
}

static void wolf_begin(volatile struct Spear *sp, s32 hx, s32 hy)
{
    u32 k = (u32)(sp - sp0_of());
    sp->x = hx + (sp->right ? PX(WOLF_FRONT) : -PX(WOLF_FRONT));
    sp->y = hy - PX(WOLF_UP);
    sp->dy = -1;
#ifndef REDS_MUT_WOLF_AIR       /* the soma-reds5c check's breakage: the fire stays where it is made */
    if (!o4_drop(sp)) {
        o4_made_in_block(sp, hy - PX(WOLF_UP));
        sp->on = 0;                                 /* (Aria deletes it at once; the MP is spent) */
        return;
    }
#endif
    sp->vy = (s32)(anim_len(sprite_of(WOLF_GFX), 0, 0xFF) - 1) << 16;    /* its frames shown */
    o4_anim_set(k, sprite_of(WOLF_GFX), 0);
    soma_snd_soul(SND_WOLF, 1);
}

static void wolf_step(u32 k, volatile struct Spear *sp)
{
    const u8 *spr = sprite_of(WOLF_GFX);
    u32 f;
    s32 ox = sp->x, x, y;
    if (sp->drawn) {
        sp->age++;
        f = o4_anim_step(k, spr, 0, 0);
    } else
        f = o4_frame(k);
    sp->drawn = 1;
    if ((u32)sp->age >= ((u32)sp->vy >> 16)) {     /* its animation's last frame reached */
        sp->on = 0;
        return;
    }
    sp->x += sp->right ? WOLF_V : -WOLF_V;
    x = sp->x >> 10;
    y = sp->y >> 10;
    if (solid_px(sp->right ? x + 5 : x - 5, y - 7) || !solid_px(x, y + 1))
        sp->x = ox;                                 /* (a wall, or no floor: flag 4) */
    o4_blocks(sp, 8);
    o4_fbox(k, sp, spr, f, !sp->right);
}

/* ---- Harpy (canister 11; cvaos SkillHarpyUse 0x0802CC84, its daggers sub_0802CAC0 and their trail sub_0802C9E8 /
 * sub_0802C944 / sub_0802DC60; read; measured) ----
 * Two daggers (Durga's soul graphics entry 24, frame 1) from 20 px in front of his whole pixel, 26 px up: one forward,
 * one back (Aria: +0x58's facing bit i & 1 whatever his facing), song 0xE6; 5 px a frame from the throw's frame through
 * walls' cells until its probe 6 px out at its middle (sub_08002058 / sub_0800207C) is in a block: it stops there, its
 * box still live, and blinks 16 frames, then goes; the first enemy its box (2 x 2) meets ends it (Aria: the frame after
 * the hit it moves once more, then goes). More than 48 px off the screen it goes. A trail of three pictures (frames 3,
 * 4, 5) at its places 1, 2, 3 frames before (its places before it was made: where it was made). "1 at once": the two
 * daggers count, as Aria's count does (no throw while one is out). Measured thrown left: (-15.25, -26) and (-25.25,
 * -26) from his exact place on frame 0, 5 px a frame on. State: 1 flying, 2 stopped, 3 blinking, 4 gone. */
#define HARPY_GFX 24
#define HARPY_FRAME 1
#define HARPY_FRONT 20
#define HARPY_UP 26
#define HARPY_V 5120
#define HARPY_PROBE 6
#define HARPY_BLINK 16
#define HARPY_MARGIN 48
#define SND_HARPY 0xE6

static void harpy_begin(volatile struct Spear *sp, s32 hx, s32 hy)
{
    u32 k = (u32)(sp - sp0_of()), j;
    s32 x = hx + (sp->right ? PX(HARPY_FRONT) : -PX(HARPY_FRONT)), y = hy - PX(HARPY_UP);
    sp->x = sp->dx = x;
    sp->y = y;
    sp->dy = -1;
    sp->vy = (s32)o4_pack(0, 0, 1, 0);
    trail_clear(k, 0);
    j = o4_make(K_HARPY, !sp->right, x, y);
    if (j < 6) {
        sp0_of()[j].vy = (s32)o4_pack(0, 0, 1, 0);
        trail_clear(j, 0);
    }
    soma_snd_soul(SND_HARPY, 1);
}

static void harpy_step(u32 k, volatile struct Spear *sp)
{
    u32 w = (u32)sp->vy, st = O4_ST(w), d = O4_D(w), hit = 0;
    s32 mx = 0, x, y;
    if (st == 4) {
        sp->on = 0;
        return;
    }
    if (sp->drawn)
        sp->age++;
    sp->drawn = 1;
    if (st == 1) {
        sp->x += sp->right ? HARPY_V : -HARPY_V;
        mx = sp->right ? 5 : -5;
        x = sp->x >> 10;
        y = sp->y >> 10;
        if (w & O4_HIT)
            st = 4;
#ifndef REDS_MUT_HARPY_NO_WALL  /* the soma-reds5c check's breakage: walls do nothing to the daggers */
        else if (solid_px(sp->right ? x + HARPY_PROBE : x - HARPY_PROBE, y)) {
            wall_hit(sp->right ? x + HARPY_PROBE : x - HARPY_PROBE, y);
            st = 2;
        }
#endif
    } else if (st == 2) {
        d = HARPY_BLINK;
        st = 3;
    } else if (st == 3) {
        if (d)
            d--;
        else
            st = 4;
    }
    if (off_screen(sp->x >> 10, sp->y >> 10, HARPY_MARGIN))
        st = 4;
    trail_push(k, mx, 0, 0);
    if (st != 4) {
        o4_blocks(sp, 0);
        hit = o4_box(k, sp, -1, -1, 2, 2, !sp->right);     /* 0x0202FFFF */
    }
    sp->vy = (s32)o4_pack(0, d, st, hit ? O4_HIT : 0);
}

/* ---- Une (canister 11; cvaos SkillUneUse 0x080265C0, read; measured) ----
 * A seed (soul graphics entry 0, animation 3: frame 14) made 8 px in front and 26 px up, 0.625 px a frame forward,
 * -1.5 up and 0.125 down more a frame, through Aria's room move (sub_0806CAF8 with the probe table 0x084F13AA, each
 * frame v += a, then the move): a wall puts it back where it was across and sends it back at half its speed; its box
 * off while it flies. Landed (the floor's bit): song 0xE0, its box its frame's from then, and it waits 128 frames (or
 * until the frame after its first hit); then it sprouts (animation 4, 58 frames, its frames' boxes), song 0xE8, and goes
 * the frame after the animation ends. More than 48 px off the screen it goes. Measured thrown left: (-8.875, -27.375) on
 * frame 0; landed on frame 35 at his feet's row ((-30.75, 0.25)); sprouting from frame 163; gone after 221.
 * State: 1 flying, 2 waiting, 3 sprouting, 4 gone. SIDE_FRAMES_P(k): its horizontal speed (1/1024 px, signed) while it
 * flies, then the animation. */
#define UNE_GFX 0
#define UNE_SEED 14                                      /* animation 3's one frame */
#define UNE_SPROUT 4
#define UNE_FRONT 8
#define UNE_UP 26
#define UNE_VX 640                                       /* +0x24 = 0xA000 */
#define UNE_VY0 (-1536)
#define UNE_G 128
#define UNE_WAIT 128
#define UNE_MARGIN 48
#define SND_UNE_LAND 0xE0
#define SND_UNE_SPROUT 0xE8

static void une_begin(volatile struct Spear *sp, s32 hx, s32 hy)
{
    u32 k = (u32)(sp - sp0_of());
    sp->x = sp->dx = hx + (sp->right ? PX(UNE_FRONT) : -PX(UNE_FRONT));
    sp->y = hy - PX(UNE_UP);
    sp->dy = -1;
    sp->vy = (s32)o4_pack(UNE_VY0, 0, 1, 0);
    SIDE_FRAMES_P(k)[0] = (u32)(sp->right ? UNE_VX : -UNE_VX);
}

static void une_step(u32 k, volatile struct Spear *sp)
{
    u32 w = (u32)sp->vy, st = O4_ST(w), d = O4_D(w), hit = 0, f = UNE_SEED;
    s32 vy = O4_VY(w);
    const u8 *spr = sprite_of(UNE_GFX);
    if (st == 4) {
        sp->on = 0;
        return;
    }
    if (sp->drawn)
        sp->age++;
    sp->drawn = 1;
    if (st == 1) {
        s32 vx = (s32)SIDE_FRAMES_P(k)[0], ox = sp->x;
        u32 r;
        vy += UNE_G;
        if (vy > TH_CAP)
            vy = TH_CAP;
#ifdef REDS_MUT_UNE_FLOAT       /* the soma-reds5c check's breakage: the seed meets no floor */
        sp->x += vx;
        sp->y += vy;
        r = 0;
#else
        r = th_move(sp, soma_a_une_probe, vx, &vy);
#endif
        if (r & 3) {
            sp->x = ox;
            SIDE_FRAMES_P(k)[0] = (u32)(-(vx / 2));
        }
        if (r & 8) {
            soma_snd_soul(SND_UNE_LAND, 0);
            st = 2;
            d = UNE_WAIT;
            vy = 0;
        }
    } else if (st == 2) {
        if (d)
            d--;
        if ((w & O4_HIT) || d == 0) {
            st = 3;
            o4_anim_set(k, spr, UNE_SPROUT);
            soma_snd_soul(SND_UNE_SPROUT, 0);
            d = anim_len(spr, UNE_SPROUT, 0xFF);
        }
    } else if (st == 3) {
        o4_anim_step(k, spr, UNE_SPROUT, 0);
        if (d)
            d--;
        if (d == 0)
            st = 4;                                 /* (Aria's +0x6C bit 2: shown this frame, gone the next) */
    }
    if (st >= 3)
        f = o4_frame(k);
    if (off_screen(sp->x >> 10, sp->y >> 10, UNE_MARGIN)) {
        sp->on = 0;                                 /* (hidden, and deleted the next frame) */
        return;
    }
    o4_blocks(sp, 4);
    if (st >= 2)
        hit = o4_fbox(k, sp, spr, f, !sp->right);
    sp->vy = (s32)o4_pack(vy, d, st, hit ? O4_HIT : 0);
}

/* ---- Needles (canister 11; cvaos SkillNeedlesUse 0x080280B0, its drawing sub_08028018; read; measured) ----
 * A ball (soul graphics entry 12, animation 0) made 20 px in front and 26 px up, unmoving, its box 16 x 16 about it,
 * song 0xE0; it waits 128 frames (measured: frame 127) or until the frame after its first hit, then bursts: song 0xD7,
 * a vertical speed of -1 px a frame less a chance fraction below 0.5 (-(1 + (chance & 0x7FFF) / 65536)) and 0.125 down
 * more a frame (capped at 8), four needles at headings 0xF000 + i 0x3333 + (chance & 0x3FF) whose distance from it grows
 * by n / 8 px on the frame its count is n (32 down to 1: about 66 px in all), two of the four drawn each frame by turns
 * (frame i of the entry where (count & 1) != (i & 1)); its box stays 16 x 16 about it; it goes when its count has run
 * out (32 frames: measured gone on frame 160). Aria's burst effect (its common sheet) is not built. More than 32 px off
 * the screen it goes. State: 1 waiting, 2 burst. SIDE_TRAIL_P(k): the four headings (u16 each). */
#define NEEDLES_GFX 12
#define NEEDLES_FRONT 20
#define NEEDLES_UP 26
#define NEEDLES_WAIT 128
#define NEEDLES_BURST 32
#define NEEDLES_G 128
#define NEEDLES_MARGIN 32
#define SND_NEEDLES 0xE0
#define SND_NEEDLES_BURST 0xD7

static void needles_begin(volatile struct Spear *sp, s32 hx, s32 hy)
{
    u32 k = (u32)(sp - sp0_of());
    sp->x = sp->dx = hx + (sp->right ? PX(NEEDLES_FRONT) : -PX(NEEDLES_FRONT));
    sp->y = hy - PX(NEEDLES_UP);
    sp->dy = -1;
    sp->vy = (s32)o4_pack(0, NEEDLES_WAIT, 1, 0);
    o4_anim_set(k, sprite_of(NEEDLES_GFX), 0);
    soma_snd_soul(SND_NEEDLES, 1);
}

/* the distance of its needles from it on the frame its count is d (1/256 px): the sum of 32 n over n = d + 1 .. 32 */
static s32 needles_r(u32 d) { return 16 * (NEEDLES_BURST * (NEEDLES_BURST + 1) - (s32)(d * (d + 1))); }

static void needles_step(u32 k, volatile struct Spear *sp)
{
    u32 w = (u32)sp->vy, st = O4_ST(w), d = O4_D(w), hit = 0;
    s32 vy = O4_VY(w);
    if (st == 3) {
        sp->on = 0;
        return;
    }
    if (sp->drawn) {
        sp->age++;
        if (st == 1)
            o4_anim_step(k, sprite_of(NEEDLES_GFX), 0, 1);
    }
    sp->drawn = 1;
    if (st == 1) {
        u32 go = (w & O4_HIT) != 0;
        if (d && --d == 0)
            go = 1;
#ifdef REDS_MUT_NEEDLES_STILL   /* the soma-reds5c check's breakage: the ball never bursts */
        go = 0;
        d = d ? d : 1;
#endif
        if (go) {
            u32 i, c = chance(11);
            vy = -1024 - (s32)((c & 0x7FFF) >> 6);
            for (i = 0; i < 4; i++) {
                u32 h = (0xF000 + i * 0x3333 + (chance(12 + i) & 0x3FF)) & 0xFFFF;
                volatile u16 *a = (volatile u16 *)SIDE_TRAIL_P(k);
                a[i] = (u16)h;
            }
            soma_snd_soul(SND_NEEDLES_BURST, 0);
            d = NEEDLES_BURST;
            st = 2;
        }
    } else if (st == 2) {
        vy += NEEDLES_G;
        if (vy > TH_CAP)
            vy = TH_CAP;
        sp->y += vy;
        if (d == 0) {
            sp->on = 0;
            return;
        }
        d--;
    }
    if (off_screen(sp->x >> 10, sp->y >> 10, NEEDLES_MARGIN))
        st = 3;
    o4_blocks(sp, 0);
    hit = o4_box(k, sp, -8, -8, 16, 16, !sp->right);   /* 0x1010F8F8 */
    sp->vy = (s32)o4_pack(vy, d, st, hit ? O4_HIT : 0);
}

/* ---- Man-Eater (canister 12; cvaos SkillManEaterUse 0x0802C6EC, read; measured) ----
 * A ripple (soul graphics entry 32, frames written, no animation): one of three by chance (frames 0-4, 5-9, 10-14),
 * made 8 px in front and 26 px up, 1.125 px a frame forward from the throw's frame through walls, its box 12 x 12 about
 * it, song 0x15E. Its frame the variant's + age / 10 for 30 frames (then its third stays), 48 frames more, then 16
 * blinking (shown on its odd frames from the blink's start, measured), then gone (measured: the last frame 95). Its first
 * hit (seen the frame after) stops it, its frame the variant's fifth, 16 frames, then the blink. More than 24 px off the
 * screen it goes at once. State: 1 growing, 2 flying, 3 blinking, 4 stopped by a hit, 5 gone; bits 29-30 the variant,
 * bit 31 stopped (no move); dx unused; SIDE_FRAMES_P(k) the frames of state 1 counted, and the blink's first age. */
#define ME_GFX 32
#define ME_FRONT 8
#define ME_UP 26
#define ME_V 1152                                        /* 0x12000 */
#define ME_GROW 30
#define ME_FLY 48
#define ME_BLINK 16
#define ME_MARGIN 24
#define SND_ME 0x15E
#define ME_VAR(w) ((u32)(w) >> 29 & 3)

static void me_begin(volatile struct Spear *sp, s32 hx, s32 hy)
{
    u32 k = (u32)(sp - sp0_of()), v = chance(21) % 3;
    sp->x = sp->dx = hx + (sp->right ? PX(ME_FRONT) : -PX(ME_FRONT));
    sp->y = hy - PX(ME_UP);
    sp->dy = -1;
    sp->vy = (s32)(o4_pack(0, 0, 1, 0) | v << 29);
    SIDE_FRAMES_P(k)[0] = 0;
    soma_snd_soul(SND_ME, 1);
}

static u32 me_frame(volatile struct Spear *sp, u32 k)
{
    u32 w = (u32)sp->vy, t = SIDE_FRAMES_P(k)[0] & 0xFF;
    if (w & O4_F3)
        return ME_VAR(w) * 5 + 4;
    t = t ? t - 1 : 0;                              /* (Aria's frame is set before its count's increment) */
    return ME_VAR(w) * 5 + (t >= ME_GROW ? ME_GROW - 1 : t) / 10;
}

static void me_step(u32 k, volatile struct Spear *sp)
{
    u32 w = (u32)sp->vy, st = O4_ST(w), d = O4_D(w), hit = 0, fl = w & (O4_F1 | O4_F2 | O4_F3);
    u32 a = SIDE_FRAMES_P(k)[0], t = a & 0xFF;
    if (st == 5) {
        sp->on = 0;
        return;
    }
    if (sp->drawn)
        sp->age++;
    sp->drawn = 1;
    if (st != 4 && !(fl & O4_F3))
        sp->x += sp->right ? ME_V : -ME_V;
    if (st == 1) {
        if (++t > ME_GROW - 1) {
            d = ME_FLY;
            st = 2;
        }
    } else if (st == 2 || st == 4) {
        if (d)
            d--;
        else {
            d = ME_BLINK;
            st = 3;
            a = (a & 0xFF) | (u32)sp->age << 8;
        }
    } else if (st == 3) {
        if (d)
            d--;
        else
            st = 5;
    }
#ifndef REDS_MUT_ME_ON          /* the soma-reds5c check's breakage: a hit does not stop it */
    if (st <= 2 && (w & O4_HIT)) {
        fl |= O4_F3;
        st = 4;
        d = ME_BLINK;
    }
#endif
    SIDE_FRAMES_P(k)[0] = (a & ~0xFFu) | t;
    if (off_screen(sp->x >> 10, sp->y >> 10, ME_MARGIN)) {
        sp->on = 0;
        return;
    }
    o4_blocks(sp, 0);
    hit = o4_box(k, sp, -6, -6, 12, 12, !sp->right);   /* 0x0C0CFAFA */
    sp->vy = (s32)(o4_pack(0, d, st, hit ? O4_HIT : 0) | fl);
}

/* ---- Ukoback (canister 12; cvaos SkillUkobackUse 0x0802A0DC, read; measured) ----
 * A fire (soul graphics entry 22, animation 1 looped, affine) made 8 px in front and 26 px up, where it stays, its box
 * 16 x 16 about it, song 0xDC; its scale 1/16 more each frame to 1 (16 frames), mirrored by his facing; 240 frames, or
 * to the frame after its first hit, then it shrinks by 1/8 a frame and goes when it is 0 (measured: the scale's matrix
 * 4096, 2048, 1365 ... 256 from frame 16). More than 24 px off the screen it goes. Drawn with matrix 31 - slot as Aria's
 * scale (pa = pd = 256 / scale; the picture inside its 16 x 16 entry). State: 1 burning, 2 shrinking; SIDE_FRAMES_P(k)
 * bits 24-31 its scale in sixteenths (0-16), the animation below. */
#define UKO_GFX 22
#define UKO_ANIM 1
#define UKO_FRONT 8
#define UKO_UP 26
#define UKO_LIFE 240
#define UKO_MARGIN 24
#define SND_UKO 0xDC
#define UKO_S(k) (SIDE_FRAMES_P(k)[0] >> 24)

static void uko_begin(volatile struct Spear *sp, s32 hx, s32 hy)
{
    u32 k = (u32)(sp - sp0_of());
    sp->x = sp->dx = hx + (sp->right ? PX(UKO_FRONT) : -PX(UKO_FRONT));
    sp->y = hy - PX(UKO_UP);
    sp->dy = -1;
    sp->vy = (s32)o4_pack(0, UKO_LIFE, 1, 0);
    o4_anim_set(k, sprite_of(UKO_GFX), UKO_ANIM);
    soma_snd_soul(SND_UKO, 1);
}

static void uko_step(u32 k, volatile struct Spear *sp)
{
    u32 w = (u32)sp->vy, st = O4_ST(w), d = O4_D(w), hit = 0, s;
    if (sp->drawn) {
        sp->age++;
        o4_anim_step(k, sprite_of(UKO_GFX), UKO_ANIM, 1);
    }
    sp->drawn = 1;
    s = UKO_S(k);
    if (st == 1) {
        if (s < 16)
            s++;                                    /* +0x24 += 0x1000 while at most 0xFFFF */
        if (w & O4_HIT)
            d = 0;
#ifdef REDS_MUT_UKO_FOREVER     /* the soma-reds5c check's breakage: it burns on whatever it meets */
        d = d ? d : 1;
#endif
        if (d)
            d--;
        else
            st = 2;
    }
    if (st == 2) {
        if (s == 0) {
            sp->on = 0;
            return;
        }
        s = s >= 2 ? s - 2 : 0;
    }
    SIDE_FRAMES_P(k)[0] = (SIDE_FRAMES_P(k)[0] & 0xFFFFFFu) | s << 24;
    if (off_screen(sp->x >> 10, sp->y >> 10, UKO_MARGIN)) {
        sp->on = 0;
        return;
    }
    o4_blocks(sp, 0);
    hit = o4_box(k, sp, -8, -8, 16, 16, !sp->right);   /* 0x1010F8F8 */
    sp->vy = (s32)o4_pack(0, d, st, hit ? O4_HIT : 0);
}

/* ---- Fish Head (canister 13; cvaos SkillFishHeadUse 0x0802B350, read; measured) ----
 * A fireball (soul graphics entry 17, animation 0 looped) made 8 px in front and 26 px up, 2 px a frame forward and
 * 1/16 more each frame (v += a, then the move; capped at 8: sub_0806D3D8), through walls, its box 12 x 12 about it, song
 * 0xD8; it goes the frame after its first hit, or at once more than 24 px off the screen. Measured thrown left: -10.3125
 * from his exact place on frame 0, -12.4375 on 1, -64.6875 on 20, -193.125 on 50 (all Aria's arithmetic). */
#define FH_GFX 17
#define FH_FRONT 8
#define FH_UP 26
#define FH_MARGIN 24
#define SND_FH 0xD8

/* its distance after the moves of frames 0 .. n (1/1024 px): v_i = min(2 + (i + 1) / 16, 8) px */
static s32 fh_off(s32 n)
{
    s32 m = n < 95 ? n : 95;
#ifdef REDS_MUT_FH_STEADY       /* the soma-reds5c check's breakage: it never speeds up */
    return (n + 1) * 2048;
#endif
    return (m + 1) * 2048 + 32 * (m + 1) * (m + 2) + (n - m) * 8192;
}

static void fh_begin(volatile struct Spear *sp, s32 hx, s32 hy)
{
    u32 k = (u32)(sp - sp0_of());
    sp->x = sp->dx = hx + (sp->right ? PX(FH_FRONT) : -PX(FH_FRONT));
    sp->y = hy - PX(FH_UP);
    sp->dy = -1;
    sp->vy = (s32)o4_pack(0, 0, 1, 0);
    o4_anim_set(k, sprite_of(FH_GFX), 0);
    soma_snd_soul(SND_FH, 1);
}

static void fh_step(u32 k, volatile struct Spear *sp)
{
    u32 w = (u32)sp->vy, hit;
    s32 d;
    if (sp->drawn) {
        sp->age++;
        o4_anim_step(k, sprite_of(FH_GFX), 0, 1);
    }
    sp->drawn = 1;
    d = fh_off(sp->age);
    sp->x = sp->dx + (sp->right ? d : -d);
    if (off_screen(sp->x >> 10, sp->y >> 10, FH_MARGIN) || (w & O4_HIT)) {
        sp->on = 0;
        return;
    }
    o4_blocks(sp, 0);
    hit = o4_box(k, sp, -6, -6, 12, 12, !sp->right);   /* 0x0C0CFAFA */
    sp->vy = (s32)o4_pack(0, 0, 1, hit ? O4_HIT : 0);
}

/* ---- Dryad (canister 15; cvaos SkillDryadUse 0x080282DC, its hit callback sub_0802D9BC and stick sub_080239E4 (the
 * Ripper's, 40.5); read; measured with no enemy) ----
 * A seed (soul graphics entry 13, frame 0) made 20 px in front and 26 px up, 1 px a frame forward, -2 up and 0.125 down
 * more a frame (v += a, then the move, each axis capped at 4 px: sub_0806D3D8(e, 0x40000)), through walls, its box 2 x
 * 2, song 0xE5. The first enemy its box meets: it holds on at its place against the enemy (the stick), its box 20 x 16
 * (0x1014F8F6), and it plays its animation 0 (162 frames) from the frame after; on the frame after each hit it plays
 * 0xD5 and heals him 8 HP (sub_08021FEC(8): capped at his most), the first the frame after the hold begins; it meets
 * the enemy again as Aria's wait allows (20: every 21 frames, as the Ripper's knife); more than 21 frames with no hit,
 * or the enemy with no health, and it goes; its animation ended, it blinks 16 frames and goes. More than 48 px off the
 * screen it goes. Measured thrown left, no enemy: (-21.25, -27.875) from his exact place on frame 0, (-41.25, -39.125)
 * on 20, (-69.25, 29) on 48, gone after 66.
 * State: 1 flying, 2 held, 3 blinking, 4 gone. SIDE_TARGET_P(k) its enemy's slot + 1, SIDE_TRAIL_P(k) its place against
 * it, SIDE_FRAC_P(k) the age it heals on (+1; 0 none), SIDE_FRAMES_P(k) its animation; dy frames since its last hit while
 * held (its cell while it flies); bits 24-31 of SIDE_FRAMES_P(k) the age its animation ends (low byte). */
#define K_DRYAD 0x2F
#define DRYAD_GFX 13
#define DRYAD_FRONT 20
#define DRYAD_UP 26
#define DRYAD_VX 1024
#define DRYAD_VY0 (-2048)
#define DRYAD_G 128
#define DRYAD_CAP 4096
#define DRYAD_HEAL 8
#define DRYAD_REHIT 21
#define DRYAD_LOST 21
#define DRYAD_BLINK 16
#define DRYAD_MARGIN 48
#define SND_DRYAD 0xE5
#define SND_DRYAD_HEAL 0xD5
#define DR_HP (*(volatile u16 *)0x03006030)               /* souls.c's S_HP, SH_MAXHP and hud.c's mailbox */
#define DR_MAXHP (*(volatile u16 *)0x03006128)
#define DR_BOX_HP ((volatile u8 *)0x03006130)
extern void soma_a_red_dryad_use(void);                  /* cvaos SkillDryadUse */

static void dryad_begin(volatile struct Spear *sp, s32 hx, s32 hy)
{
    u32 k = (u32)(sp - sp0_of());
    sp->x = sp->dx = hx + (sp->right ? PX(DRYAD_FRONT) : -PX(DRYAD_FRONT));
    sp->y = hy - PX(DRYAD_UP);
    sp->dy = -1;
    sp->vy = (s32)o4_pack(DRYAD_VY0, 0, 1, 0);
    SIDE_TARGET_P(k)[0] = 0;
    SIDE_FRAC_P(k)[0] = 0;
    SIDE_FRAMES_P(k)[0] = 0;                        /* (frame 0: no animation while it flies) */
    soma_snd_soul(SND_DRYAD, 1);
}

static void dryad_step(u32 k, volatile struct Spear *sp)
{
    u32 w = (u32)sp->vy, st = O4_ST(w), d = O4_D(w), i = SIDE_TARGET_P(k)[0];
    s32 vy = O4_VY(w);
    const u8 *spr = sprite_of(DRYAD_GFX);
    volatile u8 *s = sa_gSpriteData + (i && i != TGT_HERO ? i - 1 : 0) * 0x38;
    if (st == 4) {
        sp->on = 0;
        return;
    }
    if (sp->drawn)
        sp->age++;
    sp->drawn = 1;
    if (st == 1) {
        vy += DRYAD_G;
        if (vy > DRYAD_CAP)
            vy = DRYAD_CAP;
        sp->x += sp->right ? DRYAD_VX : -DRYAD_VX;
        sp->y += vy;
    } else if (st == 2) {
        if (i == TGT_HERO) {
            sp->x = ((s32)(OWN ? OWN->tx : 0) << 10) + (s32)SIDE_TRAIL_P(k)[0];
            sp->y = ((s32)(OWN ? OWN->ty : 0) << 10) + (s32)SIDE_TRAIL_P(k)[1];
        } else if (!(*(volatile u16 *)s & 1) || *(volatile u16 *)(s + 0x14) == 0)
            st = 4;                                 /* (the enemy has no health: it goes) */
        else {
            sp->x = ((s32)*(volatile u16 *)(s + 4) << 8) + (s32)SIDE_TRAIL_P(k)[0];
            sp->y = ((s32)*(volatile u16 *)(s + 2) << 8) + (s32)SIDE_TRAIL_P(k)[1];
        }
        if (st == 2 && SIDE_FRAC_P(k)[0] == (u16)(sp->age + 1)) {
            SIDE_FRAC_P(k)[0] = 0;
            soma_snd_soul(SND_DRYAD_HEAL, 0);
#ifndef REDS_MUT_DRYAD_NO_HEAL  /* the soma-reds5c check's breakage: it heals nothing */
            if (!OWN) {                             /* (an owner's Dryad heals nothing of his) */
                u32 hp = DR_HP + DRYAD_HEAL;
                DR_HP = (u16)(hp > DR_MAXHP ? DR_MAXHP : hp);
                DR_BOX_HP[2] = (u8)DR_HP;
                DR_BOX_HP[3] = (u8)(DR_HP >> 8);
            }
#endif
        }
        if (st == 2 && sp->dy++ > DRYAD_LOST)
            st = 4;                                 /* (+0x26 counted past 0x14) */
        if (st == 2) {
            if ((u8)sp->age == (u8)(SIDE_FRAMES_P(k)[0] >> 24)) {
                st = 3;                             /* its animation ended */
                d = DRYAD_BLINK;
            }
        }
    } else if (st == 3) {
        if (d)
            d--;
        else
            st = 4;
    }
    if (off_screen(sp->x >> 10, sp->y >> 10, DRYAD_MARGIN)) {
        sp->on = 0;
        return;
    }
    if (st == 1) {
        u32 before = *hmask(k);
        o4_blocks(sp, 0);
        aria_box(k, sp->x >> 10, sp->y >> 10, -1, -1, 2, 2, !sp->right, 0, 0);     /* 0x0202FFFF */
#ifndef REDS_MUT_DRYAD_LOOSE    /* the soma-reds5c check's breakage: it flies on through what it hit */
        if (*hmask(k) != before) {                  /* the callback: held from the next frame (the stick) */
            u32 j, m = *hmask(k) & ~before;
            for (j = 0; j < 24 && !(m >> j & 1); j++)
                ;
            st = 2;
            sp->dy = 0;
            SIDE_FRAC_P(k)[0] = (u16)(sp->age + 2 + 1);     /* healed two frames on (state 2's first update) */
            /* its animation from the frame after (Aria's state 1 sets it then): its first age, and the age its
             * last frame is reached (shown n - 1 frames, as the Werewolf's) */
            SIDE_FRAMES_P(k)[0] = (u32)(u8)(sp->age + 1) | (u32)(u8)(sp->age + anim_len(spr, 0, 0xFF)) << 24;
            if (OWN) {
                SIDE_TARGET_P(k)[0] = TGT_HERO;
                SIDE_TRAIL_P(k)[0] = (u32)(sp->x - ((s32)OWN->tx << 10));
                SIDE_TRAIL_P(k)[1] = (u32)(sp->y - ((s32)OWN->ty << 10));
            } else {
                s = sa_gSpriteData + j * 0x38;
                SIDE_TARGET_P(k)[0] = (u8)(j + 1);
                SIDE_TRAIL_P(k)[0] = (u32)(sp->x - ((s32)*(volatile u16 *)(s + 4) << 8));
                SIDE_TRAIL_P(k)[1] = (u32)(sp->y - ((s32)*(volatile u16 *)(s + 2) << 8));
            }
        }
#endif
    } else if (st == 2 || st == 3) {
        u32 bit = i && i != TGT_HERO ? 1u << (i - 1) : 0;
        if (sp->dy % DRYAD_REHIT == 0)
            (*hmask(k)) &= ~bit;                    /* Aria's wait for it run out: it may meet the enemy again */
        aria_box(k, sp->x >> 10, sp->y >> 10, -10, -8, 20, 16, !sp->right, 0, 0);  /* 0x1014F8F6 */
        if (bit && ((*hmask(k)) & bit) && sp->dy % DRYAD_REHIT == 0) {
            sp->dy = 0;                             /* met again (the callback's +0x26 = 0): healed the frame after */
            SIDE_FRAC_P(k)[0] = (u16)(sp->age + 1 + 1);
        }
    }
    sp->vy = (s32)o4_pack(vy, d, st, 0);
}

/* ---- Biphron (canister 17; cvaos SkillBiphronUse 0x08028800, its fires sub_080286BC; read; measured) ----
 * An unseen runner made 20 px in front and 10 px up and put on the floor below (sub_0802393C, as the Werewolf's; none:
 * gone), song 0x1A4; from the throw's frame its speed 0.5 px a frame + 1/16 a frame to 2 (+0x24 += 0x1000 while at most
 * 0x1FFFF), moved forward with Aria's room move (sub_0806CAF8, flag 4, the cat's probe table: a wall turns it round, no
 * floor holds it); on the frames its count (64 down) is a multiple of 8 it leaves a fire where it is (frames 0, 8, ...
 * 64: nine), then goes. Each fire (soul graphics entry 15, animation 0, 48 frames: shown 47, as the Werewolf's), song
 * 0xD9, unmoving, its box its frame's. Measured thrown left: the runner at -20.8125 from his exact place on frame 0 (0.5625
 * the first move), fires from frames 0, 8, ... 64, the last gone after 110. On the station the whole Biphron is one
 * slot (Aria makes each fire an entity): one hit a sprite a throw for all its fires (**a Reading**: the red souls' rule);
 * the fires' places are kept as whole-pixel offsets from where the runner began.
 * State: 1 running, 2 the fires only. vy bits 0-15 its speed (1/1024 px), 16-23 its count. SIDE_TRAIL_P(k) bytes 0-7
 * and SIDE_FRAC_P(k)'s low byte the nine fires' offsets (s8); SIDE_FRAMES_P(k) bits 0-8 their facings, 16-19 how many. */
#define K_BIPHRON 0x30
#define BIPH_GFX 15
#define BIPH_FRONT 20
#define BIPH_UP 10
#define BIPH_V0 512
#define BIPH_INC 64
#define BIPH_VMAX 2048
#define BIPH_COUNT 64
#define BIPH_EVERY 8
#define SND_BIPH 0x1A4
#define SND_BIPH_FIRE 0xD9
extern void soma_a_red_biphron_use(void);                /* cvaos SkillBiphronUse */

static volatile signed char *biph_off(u32 k, u32 i)
{
    return i < 8 ? (volatile signed char *)SIDE_TRAIL_P(k) + i : (volatile signed char *)SIDE_FRAC_P(k);
}
static u32 biph_life(u32 k) { return SIDE_TARGET_P(k)[0]; }     /* (its fires' frames shown, kept at the throw) */
/* Each fire's frame at the slot's age (0xFF: gone or not yet made), in one walk of the animation (the fires are 8
 * frames apart: a walk for each, three times a frame, lost frames of Fusion's with six fires out, measured). */
static void biph_frames(u32 k, u32 age, u32 n, u8 *out)
{
    const u8 *an = anim_of(sprite_of(BIPH_GFX), 0);
    u32 cnt = rd16(an), e = 0, acc = an[5], i, life = biph_life(k);
    for (i = n; i-- > 0;) {                         /* the youngest first: its time is the smallest */
        u32 a = age - BIPH_EVERY * i;
        if (age < BIPH_EVERY * i || a >= life) {
            out[i] = 0xFF;
            continue;
        }
        while (a >= acc && e + 1 < cnt) {
            e++;
            acc += an[4 + 4 * e + 1];
        }
        out[i] = an[4 + 4 * e];
    }
}

/* Lane O, round 6 (m8-soma-souls.md 41.5; the lead: "Biphron multihits, compare to Aria"): Aria's fires are entities of
 * their own and hit an enemy again once its wait has run out (measured: tools/spikes/soma-souls/nemesis_aria.py, a
 * Minotaur 70 px before him took 5 hits of 29, 13 frames apart, its +0x74 set at each hit and clear 12 frames later).
 * So a fire's box goes through the red souls' wait (combat.c sc_red_hits_wait, 13 frames), not once a throw; the
 * sprites whose wait runs are passed by first (any_sprite's cost rule). */
#define BIPH_REHIT 13
extern u32 sc_red_hits_wait(u32 k, s32 l, s32 r, s32 t, s32 b, u32 cool);
extern u32 sc_red_waiting(void);
static void biph_box(u32 k, s32 x, s32 y, s32 bx, s32 by, s32 w, s32 h, u32 hf, u32 skip)
{
    s32 l = hf ? x - bx - w + 1 : x + bx, t = y + by;
#ifdef REDS_MUT_BIPH_ONCE       /* the soma-reds6 check's breakage: one hit a sprite a Biphron, as before */
    aria_box(k, x, y, bx, by, w, h, hf, 0, 0);
    return;
#endif
    if (OWN) {
        aria_box(k, x, y, bx, by, w, h, hf, 0, 0);  /* (another owner: its own hit rule) */
        return;
    }
    if (!any_sprite(l * 4, (l + w - 1) * 4 + 3, t * 4, (t + h - 1) * 4 + 3, skip))
        return;
    sc_red_hits_wait(k, l * 4, (l + w - 1) * 4 + 3, t * 4, (t + h - 1) * 4 + 3, BIPH_REHIT);
}

static void biph_begin(volatile struct Spear *sp, s32 hx, s32 hy)
{
    u32 k = (u32)(sp - sp0_of());
    sp->x = sp->dx = hx + (sp->right ? PX(BIPH_FRONT) : -PX(BIPH_FRONT));
    sp->y = hy - PX(BIPH_UP);
    sp->dy = -1;
    if (!o4_drop(sp)) {
        o4_made_in_block(sp, hy - PX(BIPH_UP));
        sp->on = 0;
        return;
    }
    sp->vy = (s32)(BIPH_V0 | BIPH_COUNT << 16 | 1u << 24);
    SIDE_FRAMES_P(k)[0] = 0;
    SIDE_TARGET_P(k)[0] = (u8)(anim_len(sprite_of(BIPH_GFX), 0, 0xFF) - 1);
    soma_snd_soul(SND_BIPH, 1);
}

static void biph_step(u32 k, volatile struct Spear *sp)
{
    u32 w = (u32)sp->vy, st = O4_ST(w), d = O4_D(w), spd = w & 0xFFFF, fr = SIDE_FRAMES_P(k)[0], n = fr >> 16 & 15, i;
    u32 life = biph_life(k);
    const u8 *spr = sprite_of(BIPH_GFX);
    u8 fs[9];
    if (sp->drawn)
        sp->age++;
    sp->drawn = 1;
    if (st == 1) {
        s32 ox = sp->x, x, y;
        if (spd < BIPH_VMAX)
            spd += BIPH_INC;
        sp->x += sp->right ? (s32)spd : -(s32)spd;
        x = sp->x >> 10;
        y = sp->y >> 10;
        if (solid_px(sp->right ? x + 5 : x - 5, y - 7)) {
            wall_hit(sp->right ? x + 5 : x - 5, y - 7);
            sp->x = ox;
#ifndef REDS_MUT_BIPH_NO_TURN   /* the soma-reds5c check's breakage: a wall does not turn it */
            sp->right ^= 1;
#endif
        } else if (!solid_px(x, y + 1))
            sp->x = ox;
        if ((d & (BIPH_EVERY - 1)) == 0 && n < 9) {
            *biph_off(k, n) = (signed char)((sp->x >> 10) - (sp->dx >> 10));
            fr |= (u32)sp->right << n;
            n++;
            soma_snd_soul(SND_BIPH_FIRE, 0);
            missile_box(sp->x, sp->x + 1, sp->y - PX(8), sp->y - PX(8) + 1);
        }
        if (d == 0)
            st = 2;
        else
            d--;
        SIDE_FRAMES_P(k)[0] = (fr & 0x1FF) | n << 16;
    }
    if (st == 2 && n && (u32)sp->age > BIPH_EVERY * (n - 1) + life - 1) {
        sp->on = 0;                                 /* its last fire gone */
        return;
    }
    biph_frames(k, sp->age, n, fs);
    {
        u32 skip = OWN ? 0 : sc_red_waiting();
        for (i = 0; i < n; i++) {
            const u8 *b;
            if (fs[i] == 0xFF || ((sp->age + i) & 1))     /* (the fires drawn this frame: their boxes, by turns too) */
                continue;
            b = frame_box(spr, fs[i]);
            if (b)
                biph_box(k, (sp->dx >> 10) + *biph_off(k, i), sp->y >> 10, (signed char)b[0], (signed char)b[1], b[2],
                         b[3], !(fr >> i & 1), skip);
        }
    }
    sp->vy = (s32)(spd | d << 16 | st << 24);
}

/* ---- Nemesis (canister 24; cvaos SkillNemesisUse 0x080251F0, decompiled; measured) ----
 * A figure (soul graphics entry 21, animation 2 looped) that follows him, at his whole pixel and 8 px up, rising a pixel
 * a frame to 38 px up; song 0x97; 300 frames, then 30 blinking (shown on odd frames from the blink's start, measured),
 * then gone (measured: frames 0-329). No box. Aria's effect: while it is out the enemies' target is none
 * (gEwramData + 0x13168), so Aria's enemies lose him (their shared helpers answer with their own place). **Not built
 * on the station: the lead's choice (40.17).** */
#define K_NEMESIS 0x31
#define NEM_GFX 21
#define NEM_ANIM 2
#define NEM_UP 8
#define NEM_RISE 30
#define NEM_LIFE 299                                     /* the blink from this age */
#define NEM_BLINK 30
#define SND_NEM 0x97
extern void soma_a_red_nemesis_use(void);                /* cvaos SkillNemesisUse */

static void o4_follow(volatile struct Spear *sp, s32 up)
{
    sp->x = (S_X >> 10) << 10;
    sp->y = ((S_Y >> 10) - up) << 10;
}

static void nem_begin(volatile struct Spear *sp, s32 hx, s32 hy)
{
    u32 k = (u32)(sp - sp0_of());
    (void)hx;
    (void)hy;
    sp->dy = -1;
    sp->vy = (s32)o4_pack(0, 0, 1, 0);
    SIDE_FRAC_P(k)[0] = 0;
    o4_anim_set(k, sprite_of(NEM_GFX), NEM_ANIM);
    soma_snd_soul(SND_NEM, 1);
}

static void nem_step(u32 k, volatile struct Spear *sp)
{
    u32 w = (u32)sp->vy, st = O4_ST(w), d = O4_D(w), r, n = SIDE_FRAC_P(k)[0];
    if (sp->drawn) {
        sp->age++;
        SIDE_FRAC_P(k)[0] = (u16)++n;               /* (its frames: it outlives the slot's u8 age) */
        o4_anim_step(k, sprite_of(NEM_GFX), NEM_ANIM, 1);
    }
    sp->drawn = 1;
    if (st == 2) {
        if (d == 0) {
            sp->on = 0;
            return;
        }
        d--;
    } else if (n >= NEM_LIFE) {
#ifndef REDS_MUT_NEM_ENDLESS    /* the soma-reds5c check's breakage: it never ends */
        st = 2;
        d = NEM_BLINK;
#endif
    }
    r = n + 1u > NEM_RISE ? NEM_RISE : n + 1u;
    o4_follow(sp, NEM_UP + (s32)r);
    if (!OWN)
        sight_soul(SG_HIDE, 0, 0);                  /* Lane O, round 6 (sight.c, 41.2): the enemies lose him */
    sp->vy = (s32)o4_pack(0, d, st, 0);
}

/* ---- Kyoma Demon (canister 25; cvaos SkillKyomaDemonUse 0x0802BB44, read; measured) ----
 * A figure (soul graphics entry 27, frame 0, affine, semi-transparent) at his whole pixel, following him, song 0x97,
 * its width opening and closing as sine(count << 10) with its count from 32 down (measured matrix pa 32767 on frame 0,
 * 2621, ..., 256 on 16, ..., 2621 on 31; its height 1); at its count's 0 (frame 32) it is hidden and he is made
 * invincible for 180 frames (sub_08022134(0xB4): no damage while the count runs, and he blinks), and it goes 180 frames
 * later (measured: frames 0-211). On the station: Fusion's invincibility timer (gSamusData +5), which Fusion counts
 * down and which keeps every sprite's touch from hurting him while it is 8 or more (mf SpriteUtilSamusAndSpriteCollision,
 * read), set to 180 + 7 (**a Reading**: 180 frames with no damage, as Aria's; he blinks while it runs, as after a hit). */
#define K_KYOMA 0x32
#define KYO_GFX 27
#define KYO_OPEN 32
#define KYO_TIME 180
#define KYO_TIMER (KYO_TIME + 7)
#define SND_KYO 0x97
extern void soma_a_red_kyoma_use(void);                  /* cvaos SkillKyomaDemonUse */
extern volatile u8 sa_gSamusData[];                      /* +5 invincibilityTimer (soma.c's) */

static void kyo_begin(volatile struct Spear *sp, s32 hx, s32 hy)
{
    (void)hx;
    (void)hy;
    sp->dy = -1;
    sp->vy = (s32)o4_pack(0, KYO_OPEN, 1, 0);
    soma_snd_soul(SND_KYO, 1);
}

static void kyo_step(u32 k, volatile struct Spear *sp)
{
    u32 w = (u32)sp->vy, st = O4_ST(w), d = O4_D(w);
    (void)k;
    if (sp->drawn)
        sp->age++;
    sp->drawn = 1;
    o4_follow(sp, 0);
    if (st == 1) {
        SIDE_FRAMES_P(k)[0] = (u32)sine16((s32)(d << 10));     /* its width this frame (16.16) */
        if (d == 0) {
            st = 2;
            d = KYO_TIME;
#ifndef REDS_MUT_KYO_NONE       /* the soma-reds5c check's breakage: he is not made invincible */
            if (!OWN)
                sa_gSamusData[5] = KYO_TIMER;
#endif
        } else
            d--;
    } else if (--d == 0) {
        sp->on = 0;
        return;
    }
    sp->vy = (s32)o4_pack(0, d, st, 0);
}

/* ---- Chronomage (canister 25; cvaos SkillChronomageUse 0x08024950, decompiled; measured) ----
 * A clock (soul graphics entry 1, animation 0: its hands, 30 frames a step) 48 px above his whole pixel, following him,
 * songs 0x19D and 0xEC (and Aria's 0x1030, which stops the music: not built), affine: its scale 1/16 more a frame to 1
 * (measured pa 4096, 2048, ... 256 from frame 16), unmirrored (measured). Time stops for 300 frames (gEwramData + 0x4BE:
 * the enemies that are not immune skip their updates, the music is held, a looped tick 0x16E from its count's first
 * multiple of 16, the palettes fade to their negative over 16 frames: read); then the tick stops, and the clock shrinks
 * 1/16 a frame and goes 32 frames later (measured: state 2 from frame 299, gone after 331). **The stop itself is not
 * built on the station: the lead's choice (40.19)**; the clock, its time and its sounds are. */
#define K_CHRONO 0x33
#define CHR_GFX 1
#define CHR_UP 48
#define CHR_STOP 300
#define CHR_END 32
#define SND_CHR 0x19D
#define SND_CHR2 0xEC
#define SND_CHR_TICK 0x16E
extern void soma_a_red_chrono_use(void);                 /* cvaos SkillChronomageUse */

static void chr_begin(volatile struct Spear *sp, s32 hx, s32 hy)
{
    u32 k = (u32)(sp - sp0_of());
    (void)hx;
    (void)hy;
    sp->dy = -1;
    sp->vy = (s32)o4_pack(0, 0, 1, 0);
    SIDE_FRAC_P(k)[0] = 0;
    o4_anim_set(k, sprite_of(CHR_GFX), 0);
    soma_snd_soul(SND_CHR, 1);
    soma_snd_soul(SND_CHR2, 0);
}

static void chr_step(u32 k, volatile struct Spear *sp)
{
    u32 w = (u32)sp->vy, st = O4_ST(w), d = O4_D(w), s = SIDE_FRAMES_P(k)[0] >> 24, t, n = SIDE_FRAC_P(k)[0];
    if (sp->drawn) {
        sp->age++;
        SIDE_FRAC_P(k)[0] = (u16)++n;               /* (its frames: it outlives the slot's u8 age) */
        o4_anim_step(k, sprite_of(CHR_GFX), 0, 1);
    }
    sp->drawn = 1;
    o4_follow(sp, CHR_UP);
    t = n < CHR_STOP ? CHR_STOP - n : 0;            /* Aria's 0x4BE before this frame's count */
    if (!OWN)                                       /* Lane O, round 6 (sight.c, 41.3): the stop while Aria's count
                                                     * runs, the negative while the clock is out */
        sight_soul((st == 1 && t ? SG_STOP : 0) | SG_NEG, 0, 0);
    if (st == 1) {
        if (s < 16)
            s++;
        if (t && (t & 15) == 0 && t != CHR_STOP)
            soma_snd_soul(SND_CHR_TICK, 0);         /* (looped: started once, as sub_08013DA8) */
        if (t == 1) {
            soma_snd_soul_stop(SND_CHR_TICK);
            st = 2;
            d = CHR_END;
        }
    } else {
        if (s)
            s--;
        if (d == 0) {
            sp->on = 0;
            return;
        }
        d--;
    }
    SIDE_FRAMES_P(k)[0] = (SIDE_FRAMES_P(k)[0] & 0xFFFFFFu) | s << 24;
    sp->vy = (s32)o4_pack(0, d, st, 0);
}

/* ---- The Super Missile souls (combat.c SUPER_SOULS; lane O4, 40.20 on) ---- */

/* Skull Millione (canister 18; cvaos SkillSkullMillioneUse 0x0802B1B8, its skulls sub_0802B028; read; measured): an
 * unseen spawner that follows him at (20 + its age, -20) from his whole pixel, song 0xC9; on frames 1, 3 and 5 it
 * leaves a skull (soul graphics entry 7, animation 0 once: frames 8, 9, 10, 8 frames, each its frame's box) where it
 * is, then goes. Measured thrown left: skulls at -21.25, -23.25, -25.25 from his exact place, 20 px up, shown frames 1-8,
 * 3-10, 5-12. One slot here: the skulls' places as whole-pixel offsets (SIDE_TRAIL_P(k) bytes: x, y of each from dx and
 * his whole y - 20 at the throw), one hit a sprite a throw (a Reading, as the Biphron's). */
#define K_MILLIONE 0x34
#define MIL_GFX 7
#define MIL_FRONT 20
#define MIL_UP 20
#define MIL_LAST 12                                      /* the third skull's last frame */
#define SND_MIL 0xC9
extern void soma_a_red_millione_use(void);               /* cvaos SkillSkullMillioneUse */

static void mil_begin(volatile struct Spear *sp, s32 hx, s32 hy)
{
    sp->x = sp->dx = hx;                            /* (his whole pixel at the throw; the skulls from it) */
    sp->y = hy - PX(MIL_UP);
    sp->dy = -1;
    sp->vy = (s32)o4_pack(0, 0, 1, 0);
    soma_snd_soul(SND_MIL, 1);
}

static volatile signed char *mil_off(u32 k) { return (volatile signed char *)SIDE_TRAIL_P(k); }

static void mil_step(u32 k, volatile struct Spear *sp)
{
    const u8 *spr = sprite_of(MIL_GFX);
    u32 n = anim_len(spr, 0, 0xFF), i;
    if (sp->drawn)
        sp->age++;
    sp->drawn = 1;
    if (sp->age > MIL_LAST) {
        sp->on = 0;
        return;
    }
#ifndef REDS_MUT_MIL_ONE        /* the soma-reds5e check's breakage: one skull only */
    if (sp->age == 1 || sp->age == 3 || sp->age == 5) {    /* the spawner, at (20 + age, -20) from him */
#else
    if (sp->age == 1) {
#endif
        s32 x = (S_X >> 10) + (sp->right ? MIL_FRONT + sp->age : -(MIL_FRONT + (s32)sp->age)), y = (S_Y >> 10) - MIL_UP;
        i = sp->age >> 1;
        mil_off(k)[2 * i] = (signed char)(x - (sp->dx >> 10));
        mil_off(k)[2 * i + 1] = (signed char)(y - (sp->y >> 10));
    }
    for (i = 0; i < 3; i++) {
        u32 a = (u32)sp->age - (1 + 2 * i);
        const u8 *b;
        if (sp->age < 1 + 2 * i || a >= n)
            continue;
        b = frame_box(spr, anim_frame(spr, 0, a));
        if (b)
            aria_box(k, (sp->dx >> 10) + mil_off(k)[2 * i], (sp->y >> 10) + mil_off(k)[2 * i + 1], (signed char)b[0],
                     (signed char)b[1], b[2], b[3], !sp->right, 0, 0);
    }
}

/* Flame Demon (canister 20; cvaos SkillFlameDemonUse 0x080293C4, its fireballs sub_080292B4; read; measured): from 8 px
 * in front and 16 px up, three fireballs (five, one time in eight by chance) at headings -0x1000 / n (n >> 1) + i 0x1000 /
 * n (three: -0x555, 0, 0x555, 7.5 degrees apart), 2 px a frame along it and 1/64 of that more each frame (v += a, then the
 * move; capped at 8), through walls; soul graphics entry 17, animation 3 looped; box 16 x 16; song 0xD8 (and Aria's
 * effect 0xC: not built); each goes the frame after its first hit, or more than 24 px off the screen. Measured thrown
 * left: (-10.264, -16.264), (-10.281, -16), (-10.264, -15.736) from his exact place on frame 0. A slot each; SIDE_FRAMES_P
 * its speed (s16 x, s16 y in 1/1024 px: Aria's 16.16 truncated), dx, dy where it was made. */
#define K_FLAMED 0x35
#define FD_GFX 17
#define FD_ANIM 3
#define FD_FRONT 8
#define FD_UP 16
#define FD_V 2                                           /* px a frame */
#define FD_MARGIN 24
#define SND_FD 0xD8
extern void soma_a_red_flamedemon_use(void);             /* cvaos SkillFlameDemonUse */

static void fd_make(u32 j, volatile struct Spear *sp, s32 h)
{
    s32 vx = (sine16(h + 0x4000) * FD_V) >> 6, vy = (sine16(h) * FD_V) >> 6;    /* 16.16 to 1/1024 px */
    sp->dx = sp->x;
    sp->dy = sp->y;
    if (!sp->right)
        vx = -vx;
    SIDE_FRAMES_P(j)[0] = ((u32)vx & 0xFFFF) | (u32)vy << 16;
    sp->vy = (s32)o4_pack(0, 0, 1, 0);
}

static void fd_begin(volatile struct Spear *sp, s32 hx, s32 hy)
{
    u32 k = (u32)(sp - sp0_of()), n = (chance(31) & 7) == 0 ? 5 : 3, i, j;
    s32 x = hx + (sp->right ? PX(FD_FRONT) : -PX(FD_FRONT)), y = hy - PX(FD_UP), h0 = -0x1000 / (s32)n * (s32)(n >> 1);
#ifdef REDS_MUT_FD_ONE          /* the soma-reds5e check's breakage: one fireball */
    n = 1;
    h0 = 0;
#endif
    sp->x = x;
    sp->y = y;
    fd_make(k, sp, h0);
    for (i = 1; i < n; i++) {
        j = o4_make(K_FLAMED, sp->right, x, y);
        if (j < 6)
            fd_make(j, &sp0_of()[j], h0 + (s32)i * (0x1000 / (s32)n));
    }
    soma_snd_soul(SND_FD, 1);
}

/* its distance on one axis after the moves of frames 0 .. m from the speed v0 (1/1024 px): v_i = v0 + (i + 1) v0 / 64 */
static s32 fd_off(s32 v0, s32 m)
{
    s32 a = v0 / 64;
    return (m + 1) * v0 + a * (m + 1) * (m + 2) / 2;
}

static void fd_step(u32 k, volatile struct Spear *sp)
{
    u32 w = (u32)sp->vy, hit;
    s32 vx = (s16)(SIDE_FRAMES_P(k)[0] & 0xFFFF), vy = (s16)(SIDE_FRAMES_P(k)[0] >> 16);
    if (w & O4_HIT) {
        sp->on = 0;
        return;
    }
    if (sp->drawn)
        sp->age++;
    sp->drawn = 1;
    sp->x = sp->dx + fd_off(vx, sp->age);
    sp->y = sp->dy + fd_off(vy, sp->age);
    if (off_screen(sp->x >> 10, sp->y >> 10, FD_MARGIN)) {
        sp->on = 0;
        return;
    }
    missile_box(sp->x, sp->x + 1, sp->y, sp->y + 1);
    hit = o4_box(k, sp, -8, -8, 16, 16, !sp->right);   /* 0x1010F8F8 */
    sp->vy = (s32)o4_pack(0, 0, 1, hit ? O4_HIT : 0);
}

/* Killer Mantle (canister 24; cvaos SkillKillerMantleUse 0x0802B9A8, read; measured): a cape (soul graphics entry 26,
 * animation 0 once, 23 frames) at his whole pixel, following him, its box its frame's, song 0xD1; it goes after its
 * animation's last frame (measured: frames 0-22). Aria's effect is its record's +0xC 0x800: an enemy it hits whose own
 * table entry has that bit has its HP and MP swapped (the enemy damage routine sub_0806B7D8, read). Fusion's sprites
 * have no MP: on the station it deals its damage only (**a Reading**, the survey's kind N; for the lead, 40.22). */
#define K_MANTLE 0x36
#define MANTLE_GFX 26
#define SND_MANTLE 0xD1
extern void soma_a_red_mantle_use(void);                 /* cvaos SkillKillerMantleUse */

static void mantle_begin(volatile struct Spear *sp, s32 hx, s32 hy)
{
    (void)hx;
    (void)hy;
    sp->dy = -1;
    sp->vy = (s32)o4_pack(0, 0, 1, 0);
    soma_snd_soul(SND_MANTLE, 1);
}

static void mantle_step(u32 k, volatile struct Spear *sp)
{
    const u8 *spr = sprite_of(MANTLE_GFX);
    if (sp->drawn)
        sp->age++;
    sp->drawn = 1;
    if (sp->age >= anim_len(spr, 0, 0xFF)) {
        sp->on = 0;
        return;
    }
    o4_follow(sp, 0);
#ifndef REDS_MUT_MANTLE_NO_BOX  /* the soma-reds5e check's breakage: the cape meets nothing */
    o4_fbox(k, sp, spr, anim_frame(spr, 0, sp->age), !sp->right);
#endif
}

/* Gladiator (canister 19; cvaos SkillGladiatorUse 0x0802B4C8, read; measured): a wheel (soul graphics entry 24, frame
 * 0, 32 x 32, affine) made 8 px in front and 26 px up, 2 px a frame forward, -2.5 up and 0.125 down more a frame, with
 * Aria's room move (sub_0806CAF8, flag 2, probe table 0x084F13C8: side probes 12 px out, the ceiling 14 up, the floor
 * 14 down); its speed 1/128 px a frame less each frame (to 0: 256 frames); a wall sends it back at half its speed with
 * song 0x15F, a landing plays 0x15F; it turns by its speed / 64 a frame (0x800 at 2 px), unmirrored; its box 32 x 32;
 * stopped, it blinks 17 frames (Aria's effects every 4: not built) and goes; more than 32 px off the screen it goes.
 * Measured thrown left: (-10.25, -28.375) from his exact place on frame 0, (-12.242, -30.625) on 1, its matrix [251,
 * -49, 49, 251] on frame 1. vy bits 0-15 its vertical speed; SIDE_FRAMES_P(k) its horizontal speed (16.16, signed),
 * SIDE_FRAC_P(k) its angle. */
#define K_GLAD 0x37
#define GLAD_GFX 24
#define GLAD_FRONT 8
#define GLAD_UP 26
#define GLAD_V 0x20000                                   /* 16.16 */
#define GLAD_VY0 (-2560)
#define GLAD_G 128
#define GLAD_FRICTION 0x200
#define GLAD_END 17
#define GLAD_MARGIN 32
#define SND_GLAD 0xC5
#define SND_GLAD_HIT 0x15F
#define GLAD_LAND_V (4 * GLAD_G)                         /* round 6: a floor contact faster than 0.5 px a frame lands */
extern void soma_a_red_gladiator_use(void);              /* cvaos SkillGladiatorUse */
extern const u8 soma_a_glad_probe[];                     /* its probe table (cvaos 0x084F13C8) */

static void glad_begin(volatile struct Spear *sp, s32 hx, s32 hy)
{
    u32 k = (u32)(sp - sp0_of());
    sp->x = sp->dx = hx + (sp->right ? PX(GLAD_FRONT) : -PX(GLAD_FRONT));
    sp->y = hy - PX(GLAD_UP);
    sp->dy = -1;
    sp->vy = (s32)o4_pack(GLAD_VY0, 0, 1, 0);
    SIDE_FRAMES_P(k)[0] = (u32)(sp->right ? GLAD_V : -GLAD_V);
    SIDE_FRAC_P(k)[0] = 0;
    soma_snd_soul(SND_GLAD, 1);
}

static void glad_step(u32 k, volatile struct Spear *sp)
{
    u32 w = (u32)sp->vy, st = O4_ST(w), d = O4_D(w);
    s32 vy = O4_VY(w), v = (s32)SIDE_FRAMES_P(k)[0];
    if (sp->drawn)
        sp->age++;
    sp->drawn = 1;
    if (st == 1) {
        s32 before = vy, ox = sp->x;
        u32 r;
        vy += GLAD_G;
        if (vy > TH_CAP)
            vy = TH_CAP;
        r = th_move(sp, soma_a_glad_probe, v >> 6, &vy);
#ifndef REDS_MUT_GLAD_ENDLESS   /* the soma-reds5e check's breakage: it never slows */
        if (v > 0)
            v = v > GLAD_FRICTION ? v - GLAD_FRICTION : 0;
        else
            v = v < -GLAD_FRICTION ? v + GLAD_FRICTION : 0;
#endif
        if (v == 0) {
            st = 2;
            d = GLAD_END;
        }
        SIDE_FRAC_P(k)[0] = (u16)(SIDE_FRAC_P(k)[0] + (v >= 0 ? v / 64 : -(-v / 64)));
        if (r & 3) {
            sp->x = ox;
            soma_snd_soul(SND_GLAD_HIT, 0);
            v = -(v / 2);
        }
        /* Round 6 (lane E, m8-soma-engine-r6.md 5): a landing is a floor contact faster than GLAD_LAND_V. Rolling, the
         * wheel's fall starts again from 0 each frame and its sub-pixels meet the floor every 2-4 frames at up to 3/8 px
         * a frame: that is no landing (Aria plays 0x15F once as it lands and not while it rolls: measured, tools/spikes/
         * soma-mode/sound_probe.py FROM=1 RED=42, player 1 idle from frame 70 of a 150-frame roll). Unheard before round
         * 6: sound.c refused every song on Aria's player 1. */
#ifdef SOMA_SND_MUT_GLAD_ROLL       /* the soma-reds5e check's breakage: 0x15F at every floor contact while it rolls */
        if ((r & 8) && before > 0)
#else
        if ((r & 8) && before > GLAD_LAND_V)
#endif
            soma_snd_soul(SND_GLAD_HIT, 0);
        SIDE_FRAMES_P(k)[0] = (u32)v;
    } else if (st == 2) {
        if (d == 0) {
            sp->on = 0;
            return;
        }
        d--;
    }
    if (off_screen(sp->x >> 10, sp->y >> 10, GLAD_MARGIN)) {
        sp->on = 0;
        return;
    }
    o4_blocks(sp, 0);
    o4_box(k, sp, -16, -16, 32, 32, 0);            /* 0x2020F0F0 */
    sp->vy = (s32)o4_pack(vy, d, st, 0);
}

/* Disc Armor (canister 14; cvaos SkillDiscArmorUse 0x08027340, its chain sub_08027140 and its drawing sub_0802DB3C;
 * read; measured): a disc (soul graphics entry 7, frame 1, 32 x 32, affine) about a point 24 px above his place (it
 * follows him), at a distance trunc(60 sin(n 0x4EC)) px and a heading from 0x2000 (thrown right; 0x6000 thrown left)
 * turning 0x276 a frame toward his front's top (back thrown left), n its count from 26 down: out and back in 28 frames
 * (measured: frames 0-26); its scale sin(n 0x4EC), its spin 0x1B00 a frame (back thrown left), mirrored thrown left; box
 * 32 x 32 about it all along; song 0xD4. The chain (frame 2) drawn twice between the point and the disc, a quarter and
 * three quarters of the way, turned to the heading and stretched across by the distance / 64 (to 1). Measured thrown
 * left: (-5.512, -19.685) from his exact place on frame 1, (-59.892, -27.587) on 13, (-16.535, -36.945) on 23; the
 * disc's matrix [-1714, 1339, 1339, 1714] on frame 1 (scale and spin of frame 0). SIDE_FRAMES_P(k) its heading (low
 * half) and spin (high half); vy bits 16-23 its count. */
#define K_DISC 0x38
#define DISC_GFX 7
#define DISC_FRAME 1
#define DISC_CHAIN 2
#define DISC_UP 24
#define DISC_R 60
#define DISC_N 26
#define DISC_TURN 0x276
#define DISC_STEP 0x4EC
#define DISC_SPIN 0x1B00
#define SND_DISC 0xD4
extern void soma_a_red_disc_use(void);                   /* cvaos SkillDiscArmorUse */

static void disc_begin(volatile struct Spear *sp, s32 hx, s32 hy)
{
    u32 k = (u32)(sp - sp0_of());
    (void)hx;
    (void)hy;
    sp->dy = -1;
    sp->vy = (s32)o4_pack(0, DISC_N, 1, 0);
    SIDE_FRAMES_P(k)[0] = sp->right ? 0x2000 : 0x6000;
    soma_snd_soul(SND_DISC, 1);
}

static void disc_step(u32 k, volatile struct Spear *sp)
{
    u32 w = (u32)sp->vy, d = O4_D(w), a = SIDE_FRAMES_P(k)[0] & 0xFFFF, spin = SIDE_FRAMES_P(k)[0] >> 16;
    s32 r, cx = S_X, cy = S_Y - PX(DISC_UP);
    if (O4_ST(w) == 2) {
        sp->on = 0;
        return;
    }
    if (sp->drawn)
        sp->age++;
    sp->drawn = 1;
    r = (DISC_R * sine16((s32)(d * DISC_STEP))) >> 16;     /* trunc(60 sin), whole px */
#ifdef REDS_MUT_DISC_STILL      /* the soma-reds5e check's breakage: the disc stays at the point */
    r = 0;
#endif
    a = (a + (sp->right ? -DISC_TURN : DISC_TURN)) & 0xFFFF;
    spin = (spin + DISC_SPIN) & 0xFFFF;
    sp->dx = cx;                                    /* (the point it turns about, for the chain) */
    sp->dy = cy;
    sp->x = cx + ((r * sine16((s32)a + 0x4000)) >> 6);
    sp->y = cy + ((r * sine16((s32)a)) >> 6);
    SIDE_FRAMES_P(k)[0] = a | spin << 16;
    SIDE_FRAC_P(k)[0] = (u16)(d ? d - 1 : 0);       /* (its scale: the count after this frame, measured) */
    o4_box(k, sp, -16, -16, 32, 32, !sp->right);   /* 0x2020F0F0 */
    sp->vy = (s32)o4_pack(0, d ? d - 1 : 0, d ? 1 : 2, 0);
}

/* ---- Killer Doll (canister 23; cvaos SkillKillerDollUse 0x08024F38, decompiled; measured) ----
 * A doll (soul graphics entry 6, animation 0 or 1 by chance, looped) made 8 px in front and 16 px up, 1.5 px a frame
 * forward and -2.5 up; each frame it moves, then 0.125 down more (capped at 8); falling, the pixel below it in a block
 * puts it on that block's top row (its y there, measured 1 px below his feet) and stops its fall; rising, a block 32 px
 * above it stops its rise; a block 8 px before it at 16 px up puts it back out and sends it back at half its speed; its
 * speed across 1/256 px a frame less each frame, 1/4 on a floor; 180 frames, then 30 blinking, then gone; more than 24
 * px off the screen it goes; song 0xE5. **No box: it hurts nothing** (read: no hit set up), as Aria's. Its effect, the
 * enemies' target made the doll (gEwramData + 0x13168: a decoy), is **not built**: the lead's choice (40.2).
 * Measured thrown left: (-9.75, -18.5) from his exact place on frame 0, (-11.246, -20.875) on 1, at rest (-68.191, 1)
 * from frame 78; its blink from 180. vy bits 0-15 its vertical speed, 16-23 its count, 24-27 its state (1, 2 blinking),
 * bit 29 its animation; SIDE_FRAMES_P(k) its speed across (16.16, signed). */
#define K_KDOLL 0x39
#define KD_GFX 6
#define KD_FRONT 8
#define KD_UP 16
#define KD_VX 0x18000                                    /* 16.16 */
#define KD_VY0 (-2560)
#define KD_G 128
#define KD_LIFE 180
#define KD_BLINK 30
#define KD_MARGIN 24
#define SND_KD 0xE5
extern void soma_a_red_kdoll_use(void);                  /* cvaos SkillKillerDollUse */

static void kd_begin(volatile struct Spear *sp, s32 hx, s32 hy)
{
    u32 k = (u32)(sp - sp0_of());
    sp->x = sp->dx = hx + (sp->right ? PX(KD_FRONT) : -PX(KD_FRONT));
    sp->y = hy - PX(KD_UP);
    sp->dy = -1;
    sp->vy = (s32)(o4_pack(KD_VY0, KD_LIFE, 1, 0) | ((chance(41) & 1) ? O4_F1 : 0));
    SIDE_FRAMES_P(k)[0] = (u32)(sp->right ? KD_VX : -KD_VX);
    soma_snd_soul(SND_KD, 1);
}

static void kd_step(u32 k, volatile struct Spear *sp)
{
    u32 w = (u32)sp->vy, st = O4_ST(w), d = O4_D(w), fl = w & O4_F1;
    s32 vy = O4_VY(w), v = (s32)SIDE_FRAMES_P(k)[0], x, y, fr = 0x100;
    if (sp->drawn)
        sp->age++;
    sp->drawn = 1;
    if (st == 1) {
        sp->x += v >> 6;
        sp->y += vy;
        vy += KD_G;
        if (vy > TH_CAP)
            vy = TH_CAP;
        x = sp->x >> 10;
        y = sp->y >> 10;
#ifndef REDS_MUT_KD_FLOAT       /* the soma-reds5e check's breakage: the doll meets no floor */
        if (vy >= 0 && solid_px(x, y + 1)) {
            sp->y = (sp->y & 1023) | PX((y + 1) & ~15);     /* (on the block's top row: Aria's y there, measured) */
            vy = 0;
            fr = 0x4000;
        } else if (vy < 0 && solid_px(x, y - 32)) {
            sp->y += PX(16 - ((y - 32) & 15));
            vy = 0;
        }
#endif
        if (v && solid_px(v > 0 ? x + 8 : x - 8, y - 16)) {
            s32 px = v > 0 ? x + 8 : x - 8;
            sp->x += PX(v > 0 ? (px & ~15) - 1 - px : (px | 15) + 1 - px);
            v = -(v >> 1);
        }
        v = v > 0 ? (v > fr ? v - fr : 0) : (v < -fr ? v + fr : 0);
        SIDE_FRAMES_P(k)[0] = (u32)v;
        if (d)
            d--;
        else {
            st = 2;
            d = KD_BLINK - 1;                       /* (measured: 29 on its first blinking frame) */
        }
    } else {
        if (d == 0) {
            sp->on = 0;
            return;
        }
        d--;
    }
    if (off_screen(sp->x >> 10, sp->y >> 10, KD_MARGIN)) {
        sp->on = 0;
        return;
    }
    if (!OWN)
        sight_soul(SG_DRAW, sp->x >> 10, sp->y >> 10);   /* Lane O, round 6 (sight.c, 41.1): it draws the enemies */
    sp->vy = (s32)(o4_pack(vy, d, st, 0) | fl);
}

/* A frame of one 32 x 32 part, turned by a (0x10000 a turn) and scaled by (sx, sy) (16.16), as two 32 x 16 halves of one
 * matrix (as the flame's, flame_draw), double size when a scale is over 1; Aria's matrix for an angle and a scale
 * (sub_0803E058; the scale's 0x10000 / (scale >> 8), as Kyoma Demon's); mirrored when left (pa, pb negated). */
#define O4_T16(v) ((v) >= 0 ? (s32)(v) >> 16 : -((-(s32)(v)) >> 16))     /* toward 0 (as q8: the Gladiator's -49) */
static u32 o4_rot32(struct Plan *pl, const u8 *spr, u32 f, s32 x, s32 y, s32 a, s32 sx, s32 sy, u32 left, u32 idx,
                    u32 slot, u32 prio)
{
    /* Round 6's playtest batch (the lead: "Gladiator seems to have slightly broken behavior and graphics"; m8-soma-
     * souls.md 42.6): each half is drawn double size whenever it turns. A turned 32 x 16 half in its own 32 x 16 box
     * loses what turns out of it (at a quarter turn it needs 16 x 32); Aria's one 32 x 32 wheel never does (a disc
     * stays in its box). Measured before: the station's wheel had Aria's places and matrices on every frame and lost
     * its corners as it rolled. */
#ifdef REDS_MUT_ROT_CLIPPED         /* the soma-reds5e check's breakage: double size only when scaled up, as before */
    u32 np, h, dbl = sx > 0x10000 || sy > 0x10000;
#else
    u32 np, h, dbl = 1;
#endif
    const u8 *part = frame_parts(spr, f, &np);
    u32 t0 = cell_tile(pl, part[4] >> 3, part[5] >> 3, 4, 2), t1 = cell_tile(pl, part[4] >> 3, (part[5] >> 3) + 2, 4, 2);
    s32 c = sine16(a + 0x4000), sn = sine16(a), qx, qy, px = (signed char)part[0] + 16, py = (signed char)part[1] + 16;
    if (pl->copy || !t0 || t1 != t0 + 4 || !sx || !sy)
        return slot;
    qx = (sx >> 8) > 0 ? 0x10000 / (sx >> 8) : 32767;
    qy = (sy >> 8) > 0 ? 0x10000 / (sy >> 8) : 32767;
    sa_gOamData[(idx * 4 + 0) * 4 + 3] = (u16)(left ? -(O4_T16(c * qx)) : O4_T16(c * qx));
    sa_gOamData[(idx * 4 + 1) * 4 + 3] = (u16)(left ? -(O4_T16(sn * qx)) : O4_T16(sn * qx));
    sa_gOamData[(idx * 4 + 2) * 4 + 3] = (u16)-(O4_T16(sn * qy));
    sa_gOamData[(idx * 4 + 3) * 4 + 3] = (u16)(O4_T16(c * qy));
    if (left)
        px = -px;
    for (h = 0; h < 2 && slot < 128; h++) {
        s32 tx = (px * sx) >> 16, ty = ((py + (h ? 8 : -8)) * sy) >> 16;   /* the half's middle, scaled */
        s32 ox = x + ((c * tx - sn * ty) >> 16), oy = y + ((sn * tx + c * ty) >> 16);
        u16 *o;
        ox -= dbl ? 32 : 16;
        oy -= dbl ? 16 : 8;
        if (ox <= -64 || ox >= 240 || oy <= -32 || oy >= 160)
            continue;
        o = sa_gOamData + 4 * slot++;
        o[0] = (u16)((oy & 0xFF) | 0x100 | (dbl ? 0x200 : 0) | (1u << 14));
        o[1] = (u16)((ox & 0x1FF) | idx << 9 | (2u << 14));
        o[2] = (u16)((h ? t1 : t0) | (prio << 10) | (prow() << 12));
    }
    return slot;
}

/* ---- Lane O4's pictures ---- */

/* Frame f of spr at the screen place (x, y), every piece affine with matrix mslot(k) (pa = 256 / sx, pd = 256 / sy:
 * sx, sy 16.16; pa negated when left), each piece's middle scaled about the frame's origin by (sx, sy), as Aria draws
 * an affine sprite of several parts (measured: Kyoma Demon's pieces move as its width opens). semi 0x400 or 0. The
 * parts' own flips are not kept (none of these souls' affine frames has any: read). */
static u32 o4_scaled(struct Plan *pl, const u8 *spr, u32 f, s32 x, s32 y, s32 sx, s32 sy, u32 left, u32 k, u32 slot,
                     u32 prio, u32 semi)
{
    static const u8 dim[3][4][2] = {{{8, 8}, {16, 16}, {32, 32}, {64, 64}}, {{16, 8}, {32, 8}, {32, 16}, {64, 32}},
                                    {{8, 16}, {8, 32}, {16, 32}, {32, 64}}};
    u32 c = plan_frame(pl, spr, f, left, 0), i, e, idx = mslot(k), a2 = prio << 10 | prow() << 12;
    /* Aria's matrix for a scale (sub_0803E058, measured: Kyoma Demon's pa 2621 for a sine of 6423, 1337 for 12785):
     * 0x10000 / (scale >> 8) */
    s32 qx = (sx >> 8) > 0 ? 0x10000 / (sx >> 8) : 32767, qy = (sy >> 8) > 0 ? 0x10000 / (sy >> 8) : 32767;
    if (c == 0xFF || pl->copy)
        return slot;
    qx = qx > 32767 ? 32767 : qx;
    qy = qy > 32767 ? 32767 : qy;
    sa_gOamData[(idx * 4 + 0) * 4 + 3] = (u16)(left ? -qx : qx);
    sa_gOamData[(idx * 4 + 1) * 4 + 3] = 0;
    sa_gOamData[(idx * 4 + 2) * 4 + 3] = 0;
    sa_gOamData[(idx * 4 + 3) * 4 + 3] = (u16)qy;
    for (i = pl->cfirst[c], e = i + pl->ccount[c]; i < e && slot < 128; i++) {
        u32 ss = pl->pss[i];
        s32 w = dim[ss & 3][ss >> 2][0], h = dim[ss & 3][ss >> 2][1];
        s32 cx = ((pl->px[i] + w / 2) * sx) >> 16, cy = ((pl->py[i] + h / 2) * sy) >> 16;
        s32 ox = x + cx - w / 2, oy = y + cy - h / 2;
        u16 *o;
        if (ox <= -64 || ox >= 240 || oy <= -64 || oy >= 160)
            continue;
        o = sa_gOamData + 4 * slot++;
        o[0] = (u16)((oy & 0xFF) | (ss & 3) << 14 | 0x100 | semi);
        o[1] = (u16)((ox & 0x1FF) | idx << 9 | (ss >> 2) << 14);
        o[2] = (u16)(pl->ptile[i] | a2);
    }
    return slot;
}

/* Slot k's OAM entry at `slot` made affine with matrix mslot(k): pa = pd = q (8.8; negated in pa when mirrored). */
static void o4_affine(u32 k, u32 slot, s32 q, u32 left)
{
    u32 idx = mslot(k);
    u16 *o = sa_gOamData + 4 * slot;
    sa_gOamData[(idx * 4 + 0) * 4 + 3] = (u16)(left ? -q : q);
    sa_gOamData[(idx * 4 + 1) * 4 + 3] = 0;
    sa_gOamData[(idx * 4 + 2) * 4 + 3] = 0;
    sa_gOamData[(idx * 4 + 3) * 4 + 3] = (u16)q;
    o[0] |= 0x100;
    o[1] = (u16)((o[1] & ~0x3E00u) | idx << 9);
}

static u32 o4_plan(struct Plan *pl, volatile struct Spear *sp0, u32 kind, u32 slot, u32 prio)
{
    u32 k;
    for (k = 0; k < 6; k++) {
        volatile struct Spear *sp = &sp0[k];
        u32 w = (u32)sp->vy, st = O4_ST(w), left = !sp->right;
        s32 sx = (sp->x >> 10) - cam_x(), sy = (sp->y >> 10) - cam_y();
        if (sp->on != kind || !sp->drawn)
            continue;
        if (kind == K_WOLF) {
            slot = frame_put(pl, sprite_of(WOLF_GFX), o4_frame(k), sx, sy, left, slot, prio);
        } else if (kind == K_HARPY) {
            const u8 *spr = sprite_of(HARPY_GFX);
            u32 n, f;
            if (st == 3 && (O4_D(w) & 1))
                continue;                           /* (blinking: every other frame, INFERRED as 40.5's) */
            slot = frame_put(pl, spr, HARPY_FRAME, sx, sy, left, slot, prio);
            for (n = 1; n <= 3; n++) {              /* the trail: frames 3, 4, 5 at its places 1, 2, 3 frames before */
                s32 tx = sp->x >> 10, ty = sp->y >> 10;
                trail_at(k, n, &tx, &ty, &f);
                slot = frame_put(pl, spr, 2 + n, tx - cam_x(), ty - cam_y(), left, slot, prio);
            }
        } else if (kind == K_UNE) {
            slot = frame_put(pl, sprite_of(UNE_GFX), st >= 3 ? o4_frame(k) : UNE_SEED, sx, sy, left, slot, prio);
        } else if (kind == K_NEEDLES) {
            const u8 *spr = sprite_of(NEEDLES_GFX);
            if (st == 1)
                slot = frame_put(pl, spr, o4_frame(k), sx, sy, left, slot, prio);
            else {
                u32 i, d = O4_D(w);
                s32 r = needles_r(d) >> 8;
                volatile u16 *a = (volatile u16 *)SIDE_TRAIL_P(k);
                for (i = 0; i < 4; i++)
                    if ((d & 1) != (i & 1)) {
                        s32 h = a[i];
                        slot = frame_put(pl, spr, i, sx + ((sine16(h + 0x4000) * r) >> 16),
                                         sy + ((sine16(h) * r) >> 16), left, slot, prio);
                    }
            }
        } else if (kind == K_MANEATER) {
            u32 b = SIDE_FRAMES_P(k)[0] >> 8 & 0xFF;
            if (st >= 3 && st != 4 && !((sp->age - b) & 1))
                continue;                           /* (blinking: shown on its odd frames from the blink's start) */
            slot = frame_put(pl, sprite_of(ME_GFX), me_frame(sp, k), sx, sy, left, slot, prio);
        } else if (kind == K_UKOBACK) {
            u32 s = UKO_S(k), n;
            if (!s)
                continue;
            n = frame_put(pl, sprite_of(UKO_GFX), o4_frame(k), sx, sy, 0, slot, prio);
            if (n > slot && !pl->copy)
                o4_affine(k, slot, 4096 / (s32)s, left);
            slot = n;
        } else if (kind == K_FISHH) {
            slot = frame_put(pl, sprite_of(FH_GFX), o4_frame(k), sx, sy, left, slot, prio);
        } else if (kind == K_DRYAD) {
            const u8 *spr = sprite_of(DRYAD_GFX);
            u32 a0 = SIDE_FRAMES_P(k)[0] & 0xFF;
            if (st == 3 && (O4_D(w) & 1))
                continue;                           /* (blinking: every other frame, INFERRED as 40.5's) */
            slot = frame_put(pl, spr, st == 1 ? 0 : anim_frame(spr, 0, (u8)(sp->age - a0)), sx, sy, left, slot, prio);
        } else if (kind == K_BIPHRON) {
            const u8 *spr = sprite_of(BIPH_GFX);
            u32 fr = SIDE_FRAMES_P(k)[0], n = fr >> 16 & 15, i;
            u8 fs[9];
            biph_frames(k, sp->age, n, fs);
            /* (a Reading for the frame's time: half its fires a frame, by turns, as Aria draws Needles' needles; all
             * six drawn each frame took about 3 scanlines a fire and lost frames of Fusion's, measured) */
            for (i = 0; i < n; i++)
                if (fs[i] != 0xFF && !((sp->age + i) & 1))
                    slot = frame_put(pl, spr, fs[i], (sp->dx >> 10) + *biph_off(k, i) - cam_x(), sy, !(fr >> i & 1),
                                     slot, prio);
        } else if (kind == K_NEMESIS) {
            if (st == 2 && !((SIDE_FRAC_P(k)[0] - NEM_LIFE) & 1))
                continue;                           /* (blinking: shown on its odd frames from the blink's start) */
            slot = frame_put(pl, sprite_of(NEM_GFX), o4_frame(k), sx, sy, left, slot, prio);
        } else if (kind == K_KYOMA) {
            if (st == 1)
                slot = o4_scaled(pl, sprite_of(KYO_GFX), 0, sx, sy, (s32)SIDE_FRAMES_P(k)[0], 0x10000, 0, k, slot, prio,
                                 0x400);
        } else if (kind == K_MILLIONE) {
            const u8 *spr = sprite_of(MIL_GFX);
            u32 i, n = anim_len(spr, 0, 0xFF);
            for (i = 0; i < 3; i++) {
                u32 a = (u32)sp->age - (1 + 2 * i);
                if (sp->age >= 1 + 2 * i && a < n)
                    slot = frame_put(pl, spr, anim_frame(spr, 0, a), (sp->dx >> 10) + mil_off(k)[2 * i] - cam_x(),
                                     (sp->y >> 10) + mil_off(k)[2 * i + 1] - cam_y(), left, slot, prio);
            }
        } else if (kind == K_FLAMED) {
            slot = frame_put(pl, sprite_of(FD_GFX), anim_loop(sprite_of(FD_GFX), FD_ANIM, sp->age), sx, sy, left, slot,
                             prio);
        } else if (kind == K_MANTLE) {
            slot = frame_put(pl, sprite_of(MANTLE_GFX), anim_frame(sprite_of(MANTLE_GFX), 0, sp->age), sx, sy, left,
                             slot, prio);
        } else if (kind == K_GLAD) {
            if (st == 2 && !((GLAD_END - O4_D(w)) & 1))
                continue;                           /* (blinking: shown on its odd frames from the blink's start) */
            slot = o4_rot32(pl, sprite_of(GLAD_GFX), 0, sx, sy, (s16)SIDE_FRAC_P(k)[0], 0x10000, 0x10000, 0, mslot(k),
                            slot, prio);
        } else if (kind == K_DISC) {
            const u8 *spr = sprite_of(DISC_GFX);
            u32 a = SIDE_FRAMES_P(k)[0] & 0xFFFF, spin = SIDE_FRAMES_P(k)[0] >> 16;
            s32 sc = sine16((s32)(SIDE_FRAC_P(k)[0] * DISC_STEP)), n;
            s32 r = (DISC_R * sine16((s32)((DISC_N - (u32)sp->age) * DISC_STEP))) >> 16;     /* (its distance now) */
            s32 px = (sp->dx >> 10) - cam_x(), py = (sp->dy >> 10) - cam_y(), cs = (r < 64 ? r : 64) * 0x400;
            slot = o4_rot32(pl, spr, DISC_FRAME, sx, sy, sp->right ? (s32)spin : -(s32)spin, sc, sc, left, mslot(k),
                            slot, prio);
            for (n = 1; n <= 3 && cs > 0; n += 2)      /* the chain: a quarter and three quarters of the way */
                slot = o4_rot32(pl, spr, DISC_CHAIN, px + (((sx - px) * n) >> 2), py + (((sy - py) * n) >> 2), (s32)a,
                                cs, 0x10000, left, mslot((k + 1) % 6), slot, prio);
        } else if (kind == K_KDOLL) {
            const u8 *spr = sprite_of(KD_GFX);
            if (st == 2 && !(O4_D(w) & 1))
                continue;                           /* (blinking: measured shown on its first frame, then by turns) */
            slot = frame_put(pl, spr, anim_loop(spr, (w & O4_F1) ? 1 : 0, sp->age), sx, sy, left, slot, prio);
        } else if (kind == K_CHRONO) {
            slot = o4_scaled(pl, sprite_of(CHR_GFX), o4_frame(k), sx, sy, (s32)(SIDE_FRAMES_P(k)[0] >> 24) << 12,
                             (s32)(SIDE_FRAMES_P(k)[0] >> 24) << 12, 0, k, slot, prio, 0);
        }
    }
    return slot;
}

static u32 o4_gfx(u32 kind)
{
    return kind == K_WOLF ? WOLF_GFX : kind == K_HARPY ? HARPY_GFX : kind == K_UNE ? UNE_GFX
           : kind == K_NEEDLES ? NEEDLES_GFX : kind == K_MANEATER ? ME_GFX : kind == K_UKOBACK ? UKO_GFX
           : kind == K_FISHH ? FH_GFX : kind == K_DRYAD ? DRYAD_GFX : kind == K_BIPHRON ? BIPH_GFX
           : kind == K_NEMESIS ? NEM_GFX : kind == K_KYOMA ? KYO_GFX : kind == K_CHRONO ? CHR_GFX
           : kind == K_MILLIONE ? MIL_GFX : kind == K_FLAMED ? FD_GFX : kind == K_MANTLE ? MANTLE_GFX
           : kind == K_GLAD ? GLAD_GFX : kind == K_DISC ? DISC_GFX : KD_GFX;
}

static u32 o4_kind(u32 fn)
{
    if (fn == ((u32)soma_a_red_wolf_use | 1))
        return K_WOLF;
    if (fn == ((u32)soma_a_red_harpy_use | 1))
        return K_HARPY;
    if (fn == ((u32)soma_a_red_une_use | 1))
        return K_UNE;
    if (fn == ((u32)soma_a_red_needles_use | 1))
        return K_NEEDLES;
    if (fn == ((u32)soma_a_red_maneater_use | 1))
        return K_MANEATER;
    if (fn == ((u32)soma_a_red_ukoback_use | 1))
        return K_UKOBACK;
    if (fn == ((u32)soma_a_red_fishhead_use | 1))
        return K_FISHH;
    if (fn == ((u32)soma_a_red_dryad_use | 1))
        return K_DRYAD;
    if (fn == ((u32)soma_a_red_biphron_use | 1))
        return K_BIPHRON;
    if (fn == ((u32)soma_a_red_nemesis_use | 1))
        return K_NEMESIS;
    if (fn == ((u32)soma_a_red_kyoma_use | 1))
        return K_KYOMA;
    if (fn == ((u32)soma_a_red_chrono_use | 1))
        return K_CHRONO;
    if (fn == ((u32)soma_a_red_millione_use | 1))
        return K_MILLIONE;
    if (fn == ((u32)soma_a_red_flamedemon_use | 1))
        return K_FLAMED;
    if (fn == ((u32)soma_a_red_mantle_use | 1))
        return K_MANTLE;
    if (fn == ((u32)soma_a_red_gladiator_use | 1))
        return K_GLAD;
    if (fn == ((u32)soma_a_red_disc_use | 1))
        return K_DISC;
    if (fn == ((u32)soma_a_red_kdoll_use | 1))
        return K_KDOLL;
    return 0;
}

static void o4_begin(volatile struct Spear *sp, u32 kind, s32 hx, s32 hy)
{
    if (kind == K_WOLF)
        wolf_begin(sp, hx, hy);
    else if (kind == K_HARPY)
        harpy_begin(sp, hx, hy);
    else if (kind == K_UNE)
        une_begin(sp, hx, hy);
    else if (kind == K_NEEDLES)
        needles_begin(sp, hx, hy);
    else if (kind == K_MANEATER)
        me_begin(sp, hx, hy);
    else if (kind == K_UKOBACK)
        uko_begin(sp, hx, hy);
    else if (kind == K_FISHH)
        fh_begin(sp, hx, hy);
    else if (kind == K_DRYAD)
        dryad_begin(sp, hx, hy);
    else if (kind == K_BIPHRON)
        biph_begin(sp, hx, hy);
    else if (kind == K_NEMESIS)
        nem_begin(sp, hx, hy);
    else if (kind == K_KYOMA)
        kyo_begin(sp, hx, hy);
    else if (kind == K_CHRONO)
        chr_begin(sp, hx, hy);
    else if (kind == K_MILLIONE)
        mil_begin(sp, hx, hy);
    else if (kind == K_FLAMED)
        fd_begin(sp, hx, hy);
    else if (kind == K_MANTLE)
        mantle_begin(sp, hx, hy);
    else if (kind == K_GLAD)
        glad_begin(sp, hx, hy);
    else if (kind == K_DISC)
        disc_begin(sp, hx, hy);
    else if (kind == K_KDOLL)
        kd_begin(sp, hx, hy);
}

static void o4_step(u32 k, volatile struct Spear *sp)
{
    u32 kind = sp->on;
    if (kind == K_WOLF)
        wolf_step(k, sp);
    else if (kind == K_HARPY)
        harpy_step(k, sp);
    else if (kind == K_UNE)
        une_step(k, sp);
    else if (kind == K_NEEDLES)
        needles_step(k, sp);
    else if (kind == K_MANEATER)
        me_step(k, sp);
    else if (kind == K_UKOBACK)
        uko_step(k, sp);
    else if (kind == K_FISHH)
        fh_step(k, sp);
    else if (kind == K_DRYAD)
        dryad_step(k, sp);
    else if (kind == K_BIPHRON)
        biph_step(k, sp);
    else if (kind == K_NEMESIS)
        nem_step(k, sp);
    else if (kind == K_KYOMA)
        kyo_step(k, sp);
    else if (kind == K_CHRONO)
        chr_step(k, sp);
    else if (kind == K_MILLIONE)
        mil_step(k, sp);
    else if (kind == K_FLAMED)
        fd_step(k, sp);
    else if (kind == K_MANTLE)
        mantle_step(k, sp);
    else if (kind == K_GLAD)
        glad_step(k, sp);
    else if (kind == K_DISC)
        disc_step(k, sp);
    else if (kind == K_KDOLL)
        kd_step(k, sp);
    else
        sp->on = 0;
}

/* ==== Lane O5, round 5 (m8-soma-souls.md 40.29 on) ==== */

/* ---- The souls that move him: Werejaguar and Weretiger (cvaos Skill_Werejaguar_Weretiger_Use 0x08027608) and Balore
 * (SkillBaloreUse 0x0802C2C4); read; measured (tools/spikes/soma-souls/red_soul.py and body_soul.py) ----
 * Aria's UseSoul moves HIM by the record's use type (soma.c soma_body_begin: his speed, his time with no damage, his
 * pose); the soul's own entity is a picture on him: made at his whole pixel and put there again every frame
 * (sub_08031EA4(e, him, 0, 0)), soul graphics entry 8 animation (the record's +0xE: Werejaguar 1, Weretiger 0) or
 * entry 30 animation 0 (Balore), played once, its box its frame's (none on a frame without one), mirrored by his
 * facing; the red souls' wait of an enemy it hits 15 (Werejaguar, Weretiger) or 60 (Balore) frames
 * (sub_08042A54(1, n)), more than its box is out: one hit a sprite a throw, the station's mask. It goes as its
 * animation ends (measured: shown to its length - 1: frames 0-20, 0-22, 0-41) or as he leaves the pose (his flags
 * 0x180 not 0x100: a cancel, a hit, a landing). Song 0xEB (Werejaguar, Weretiger) or 0x1A1 (Balore; 0x19F when
 * sub_080213F4, a scene's entity with a count of 1-199, is set: not on the station). Measured: its place his whole
 * pixel after his move each frame (-0.25 in x from his exact place); its pictures in OAM from frame 1 (the frame-0
 * drawing, as the station's: OAM is copied the frame after). For him, its place and
 * box are taken after his move (soma.c body_late -> reds_body_late), as Aria's entity follows his update; for another
 * owner (the mirror) in its step, at the owner's place, and only its animation ends it (**a Reading**: the mirror is
 * not moved). vy: bits 0-7 the animation, 16-23 its frames shown; SIDE_FRAMES_P(k) the frame shown. */
#define K_WERE 0x3A
#define K_BALORE 0x3B
#define K_O5_FIRST K_WERE
#define K_O5_LAST K_BALORE
#define WERE_GFX 8
#define BALORE_GFX 30
#define SND_WERE 0xEB
#define SND_BALORE 0x1A1
extern void soma_a_red_were_use(void);                   /* cvaos Skill_Werejaguar_Weretiger_Use */
extern void soma_a_red_balore_use(void);                 /* cvaos SkillBaloreUse */
extern u32 sc_attacking(void);                           /* combat.c: his pose (the attack state) runs */

static u32 body_gfx(u32 kind) { return kind == K_WERE ? WERE_GFX : BALORE_GFX; }

static void body_begin(volatile struct Spear *sp, u32 kind, s32 hx, s32 hy)
{
    u32 k = (u32)(sp - sp0_of());
    u32 anim = kind == K_WERE ? rd16(sa_aria_red_souls + reds_soul() * 16 + 0xE) & 0xFF : 0;
    const u8 *spr = sprite_of(body_gfx(kind));
    sp->x = sp->dx = hx;
    sp->y = sp->dy = hy;
    sp->vy = (s32)(anim | (anim_len(spr, anim, 0xFF) - 1) << 16);
    SIDE_FRAMES_P(k)[0] = anim_frame(spr, anim, 0);
    soma_snd_soul(kind == K_WERE ? SND_WERE : SND_BALORE, 1);
}

static void body_box(u32 k, volatile struct Spear *sp)
{
#ifndef REDS_MUT_BODY_NO_BOX    /* the soma-reds5f check's breakage: the soul meets nothing */
    o4_fbox(k, sp, sprite_of(body_gfx(sp->on)), SIDE_FRAMES_P(k)[0], !sp->right);
#else
    (void)k;
    (void)sp;
#endif
}

static void body_step(u32 k, volatile struct Spear *sp)
{
    u32 w = (u32)sp->vy;
    if (sp->drawn)
        sp->age++;
    sp->drawn = 1;
    if (sp->age >= (w >> 16 & 0xFF) || (!OWN && !sc_attacking())) {
        sp->on = 0;
        return;
    }
    SIDE_FRAMES_P(k)[0] = anim_frame(sprite_of(body_gfx(sp->on)), w & 0xFF, sp->age);
    if (OWN) {
        o4_follow(sp, 0);                           /* (the owner's place, which its caller puts in S_X / S_Y) */
        body_box(k, sp);
    }
}

/* soma.c body_late, after his move (only while a body soul's pose runs): its place on him, its box, its end. */
void reds_body_late(void)
{
    u32 k;
    for (k = 0; k < 6; k++) {
        volatile struct Spear *sp = &SPEAR0[k];
        if (sp->on != K_WERE && sp->on != K_BALORE)
            continue;
        if (!sc_attacking()) {
            sp->on = 0;                             /* (a landing this frame ended his pose) */
            continue;
        }
        o4_follow(sp, 0);
        body_box(k, sp);
    }
}

/* ---- The Killer Fish's swim (cvaos SkillKillerFishUse 0x08027C58 states 1 and 3, its move sub_08069CF4; read;
 * measured: red_soul.py "Killer Fish" --arrival 0x8022, the pool of 07-04, m8-soma-souls.md 40.32) ----
 * At its animation's end Aria asks for water at its place and 16 px above (sub_08001F3C); in water it swims instead of
 * leaping: song 0xDA, animation 0 upright, its box on (+0x72 bit 1 cleared: measured 5 from then, 7 before), 2.5 px a
 * frame forward (its speed at the throw, against his facing's mirror: forward for him), from the frame after; toward the
 * nearest of the enemies Aria tracks: when it is more than 32 px above or below, its vertical speed 1/128 of the height
 * and its acceleration 1/128 of that (16.16, toward 0), each frame v += a (capped at 3 px a frame), then the move;
 * whenever 7 px above it is out of the water it is put down to the first of the next 8 pixels in water, its vertical
 * speed 0 and its acceleration 1/64; a wall 8 px before it ends it (Aria: a splash of its common sheet, not built, and
 * gone the frame after: measured); more than 48 px off the screen it goes. On the station the water is soma.c's
 * liquid (his own probes': Fusion's water, lava and acid: **a Reading**), the enemies are the sprites a seeking soul may
 * choose (combat.c sc_red_target), their middles; a floor or ceiling its middle moves into puts it back (vertical speed
 * 0: Aria's own push-outs, sub_08001C1C / sub_08001D94, not read further: **a Reading**). SIDE_TARGET_P(k): 1 swimming,
 * 2 leaping (decided once, at the animation's end); vy its vertical speed (16.16); SIDE_FRAMES_P(k) its acceleration
 * (16.16); SIDE_FRAC_P(k) bits 6-11 its place's fraction below 1/1024 px. */
#define FISH_SWIM_V 2560                                 /* 2.5 px a frame (0x28000) */
#define FISH_SWIM_CAP 0x30000                            /* sub_08069CF4's stack argument: 3 px a frame */
#define FISH_SWIM_NEAR (32 << 16)                        /* 0x200000 */
#define FISH_SWIM_TOP 7                                  /* its probe 7 px above (0xFFF90000) */
#define FISH_SWIM_WALL 8                                 /* its side probes 8 px out (0x80000) */
#define FISH_SWIM_FLOAT 0x400                            /* its acceleration put under the surface: 1/64 */
#define SND_FISH_SWIM 0xDA
extern u32 soma_liquid_px(s32 x, s32 y);                 /* soma.c */

static u32 fish_swims(u32 k) { return SIDE_TARGET_P(k)[0] == 1; }

static s32 div128(s32 v) { return v < 0 ? -((-v) >> 7) : v >> 7; }     /* (Aria: asr 7, toward 0) */

static u32 fish_swim(u32 k, volatile struct Spear *sp, s32 n)
{
    s32 x = sp->x >> 10, y = sp->y >> 10, y16, vy, ay;
    u32 i;
    if (n == 0) {
#ifndef REDS_MUT_FISH_DRY       /* the soma-reds5f check's breakage: it leaps in water too, as before */
        if (!soma_liquid_px(x, y) && !soma_liquid_px(x, y - 16)) {
            SIDE_TARGET_P(k)[0] = 2;
            return 0;
        }
#else
        SIDE_TARGET_P(k)[0] = 2;
        return 0;
#endif
        SIDE_TARGET_P(k)[0] = 1;
        SIDE_FRAC_P(k)[0] = (u16)(SIDE_FRAC_P(k)[0] & ~0xFC0u);     /* (its place whole 1/1024 px so far) */
        vy = ay = 0;
        if (!OWN) {
            s32 best = -1, by = 0;
            for (i = 0; i < 24; i++) {
                s32 tx, ty, d;
                if (!sc_red_target(i))
                    continue;
                tgt_point(i, &tx, &ty);
                d = (tx - x) * (tx - x) + (ty - y) * (ty - y);
                if (best < 0 || d < best) {
                    best = d;
                    by = ty;
                }
            }
            if (best >= 0) {
                s32 dy = (by << 16) - ((sp->y << 6) | (SIDE_FRAC_P(k)[0] >> 6 & 63));
                if (dy > FISH_SWIM_NEAR || dy < -FISH_SWIM_NEAR) {
                    vy = div128(dy);
                    ay = div128(vy);
                }
            }
        }
        sp->vy = vy;
        SIDE_FRAMES_P(k)[0] = (u32)ay;
        soma_snd_soul(SND_FISH_SWIM, 0);
    } else if (SIDE_TARGET_P(k)[0] != 1)
        return 0;
    else {
        s32 ox;
        sp->x += sp->right ? FISH_SWIM_V : -FISH_SWIM_V;
        x = sp->x >> 10;
        ox = sp->right ? x + FISH_SWIM_WALL : x - FISH_SWIM_WALL;
        if (solid_px(ox, y)) {
            /* a wall: put back out of it (Aria's push keeps the fraction: measured 153 to 151 before a face at 160),
             * the frame's vertical move made, and gone the frame after (Aria's state 4) */
            sp->x += ((sp->right ? (ox & ~15) - 1 : (ox | 15) + 1) - ox) << 10;
            x = sp->x >> 10;
            sp->drawn = 3;                          /* (drawn this frame, as Aria's state 4 frame) */
        }
        vy = sp->vy + (s32)SIDE_FRAMES_P(k)[0];
        vy = vy > FISH_SWIM_CAP ? FISH_SWIM_CAP : vy < -FISH_SWIM_CAP ? -FISH_SWIM_CAP : vy;
        y16 = ((sp->y << 6) | (SIDE_FRAC_P(k)[0] >> 6 & 63)) + vy;
        if (solid_px(x, y16 >> 16)) {
            y16 = (sp->y << 6) | (SIDE_FRAC_P(k)[0] >> 6 & 63);
            vy = 0;
        }
        if (!soma_liquid_px(x, (y16 >> 16) - FISH_SWIM_TOP)) {
            for (i = 0; i < 8; i++)
                if (soma_liquid_px(x, (y16 >> 16) - FISH_SWIM_TOP + (s32)i))
                    break;
            y16 += (s32)i << 16;
            vy = 0;
            SIDE_FRAMES_P(k)[0] = FISH_SWIM_FLOAT;
        }
        sp->vy = vy;
        sp->y = y16 >> 6;
        SIDE_FRAC_P(k)[0] = (u16)((SIDE_FRAC_P(k)[0] & ~0xFC0u) | (u32)(y16 & 63) << 6);
        y = sp->y >> 10;
    }
    missile_box(sp->x, sp->x + 1, sp->y, sp->y + 1);
    aria_box(k, x, y, -24, -16, 48, 32, sp->right, 0, 0);
    if (sp->drawn != 2 && off_screen(x, y, FISH_MARGIN))
        sp->drawn = 2;
    return 1;
}

static u32 o5_plan(struct Plan *pl, volatile struct Spear *sp0, u32 kind, u32 slot, u32 prio)
{
    u32 k;
    const u8 *spr = sprite_of(body_gfx(kind));
    for (k = 0; k < 6; k++) {
        volatile struct Spear *sp = &sp0[k];
        if (sp->on != kind || !sp->drawn)
            continue;
        slot = frame_put(pl, spr, SIDE_FRAMES_P(k)[0], (sp->x >> 10) - cam_x(), (sp->y >> 10) - cam_y(), !sp->right,
                         slot, prio);
    }
    return slot;
}

static u32 o5_kind(u32 fn)
{
    if (fn == ((u32)soma_a_red_were_use | 1))
        return K_WERE;
    if (fn == ((u32)soma_a_red_balore_use | 1))
        return K_BALORE;
    return 0;
}

/* ---- Lane O, round 6 (m8-soma-souls.md 41.8): Red Minotaur (canister 22; a Super Missile soul) ----
 * Aria (SkillRedMinotaurUse 0x080269BC and its hit sub_08026858, read; measured, 40.25): cost 150, 1 at once, multiplier
 * 760, element 1. An axe (soul graphics entry 5, frame 0: four 32 x 32 parts, a 64 x 64 picture, affine, mirrored thrown
 * left) about the point 26 px above his place at the throw (it does not follow him), songs 0x1A0 and 0xCF. Its angle
 * (+0x2C) from 0x4000 (0xC000 thrown left), its turn (+0x2E) -0x800 (0x800) changed by +0x40 (-0x40) a frame; its scale
 * (+0x24) 1/8 more a frame to 2 (then state 2); a count of 80 from the throw (state 3 at its end); then the turn changes
 * by twice the other way and the scale 1/8 less a frame to 0 (state 4: gone). Each frame (states 1 and 2) the angle
 * moves by the turn, then the turn by its change. Its hit: an unseen 64 x 64 box at 80 px from the point along the angle
 * (x + sin a * 80, y + sin(a - 0x4000) * 80), live while the axe is in state 2 (frames 16-79); the red souls' wait 60
 * (here: once a throw, the red souls' rule). Measured thrown left: the box's middle (-78.46, -41.61) from his whole pixel
 * on frame 0; the matrix [-392, 2008, 2008, 392] on frame 1.
 * Its picture (the coordinating session's OK, 2026-11-20): its eight 32 x 16 halves take a whole sprite graphics slot the
 * room's set leaves free while it is out (combat.c sc_axe_slot: the second-highest free slot, else the highest, never
 * one another user holds, sc_gfx_slot_held), tiles 0x200 + 0x40 slot + 4 half, colours in palette row 8 + slot; with no
 * such slot (and always for another owner, lane S's mirror) seven halves from the red souls' tiles and row 2, the one
 * nearest the point (a handle's) left out. State: struct Mino at IWRAM 0x03006EC0 (lane O's round-6 range). */
#define K_MINO 0x3C
#define MINO_GFX 5
#define MINO_UP 26
#define MINO_REACH 80
#define MINO_COUNT 80
#define MINO_GROW 0x2000
#define MINO_FULL 0x1FFFF
#define SND_MINO 0x1A0
#define SND_MINO2 0xCF
struct Mino {               /* at 0x03006EC0 */
    u8 slot;                /* +0 the sprite graphics slot the axe holds, plus one; 0 none (drawn partly) */
    u8 copied;              /* +1 the slot (plus one) its tiles were copied into this throw */
    u8 area, room;          /* +2 +3 the room its slot was chosen in */
    u16 slotted, partly;    /* +4 +6 frames drawn in a slot, frames drawn partly */
    u8 dropped;             /* +8 the half left out when drawn partly (0-7) */
    u8 thrown;              /* +9 axes thrown */
    u8 halves;              /* +A OAM entries written last frame */
    u8 pad;
};
#define MINO (*(volatile struct Mino *)0x03006EC0)
#define F_CUR_AREA (*(volatile u8 *)0x0300002C)
#define F_CUR_ROOM (*(volatile u8 *)0x0300002D)
#define PAL_OBJ_RAM ((volatile u16 *)0x05000200)
extern void soma_a_red_minotaur_use(void);              /* cvaos SkillRedMinotaurUse */
extern u32 sc_axe_slot(void);                           /* combat.c */

static void mino_begin(volatile struct Spear *sp, s32 hx, s32 hy)
{
    u32 k = (u32)(sp - sp0_of());
    sp->x = sp->dx = hx;
    sp->y = hy - PX(MINO_UP);
    sp->dy = -1;
    SIDE_TRAIL_P(k)[0] = (sp->right ? 0x4000u : 0xC000u) | (u32)(u16)(sp->right ? -0x800 : 0x800) << 16;
    SIDE_TRAIL_P(k)[1] = 0;
    sp->vy = (s32)o4_pack(0, MINO_COUNT, 1, 0);
    if (!OWN) {
        MINO.slot = (u8)sc_axe_slot();
        MINO.copied = 0;
        MINO.area = F_CUR_AREA;
        MINO.room = F_CUR_ROOM;
        MINO.thrown++;
    }
    soma_snd_soul(SND_MINO, 1);
    soma_snd_soul(SND_MINO2, 0);
}

static void mino_step(u32 k, volatile struct Spear *sp)
{
    u32 w = (u32)sp->vy, st = O4_ST(w), d = O4_D(w), t0 = SIDE_TRAIL_P(k)[0];
    s32 a = (s32)(t0 & 0xFFFF), v = (s16)(t0 >> 16), acc = sp->right ? 0x40 : -0x40, sc = (s32)SIDE_TRAIL_P(k)[1];
    if (sp->drawn)
        sp->age++;
    sp->drawn = 1;
    if (st == 4) {
        if (!OWN)
            MINO.slot = 0;
        sp->on = 0;
        return;
    }
    if (st <= 2) {
        if (st == 1) {
            if (sc > MINO_FULL)
                st = 2;
            else
                sc += MINO_GROW;
        }
        a += v;
        v += acc;
        if (d)
            d--;
        else
            st = 3;
    } else {
        a += v;
        v -= 2 * acc;
        if (sc > 0)
            sc -= MINO_GROW;
        else
            st = 4;
    }
    a &= 0xFFFF;
    SIDE_TRAIL_P(k)[0] = (u32)a | (u32)(v & 0xFFFF) << 16;
    SIDE_TRAIL_P(k)[1] = (u32)sc;
    if (!OWN && (MINO.area != F_CUR_AREA || MINO.room != F_CUR_ROOM)) {    /* a door: the next room's set may use it */
        MINO.slot = (u8)sc_axe_slot();
        MINO.copied = 0;
        MINO.area = F_CUR_AREA;
        MINO.room = F_CUR_ROOM;
    }
    if (!OWN && MINO.slot) {        /* Lane PT (m8-soma-souls.md 43.2): Fusion took its slot while it flew (Ridley's
                                     * sheet coming in, boss.c boss_fusion_slots): drawn partly from now on */
        extern u32 sc_slot_fusion(u32 s1);
        if (sc_slot_fusion(MINO.slot))
            MINO.slot = 0;
    }
    if (st == 2)
        aria_box(k, (sp->x + ((sine16(a) * MINO_REACH) >> 6)) >> 10, (sp->y + ((sine16(a - 0x4000) * MINO_REACH) >> 6)) >> 10,
                 -32, -32, 64, 64, 0, 0, 0);
    sp->vy = (s32)o4_pack(0, d, st, 0);
}

/* The half (2 part + 0 top, 1 bottom) left out when drawn partly: the one whose middle is nearest the point. */
static u32 mino_drop(const u8 *part, u32 np)
{
    u32 j, best = 0, bd = 0xFFFF;
#ifdef REDS_MUT_MINO_DROP_HEAD  /* the soma-reds6 check's breakage: the half farthest from the point is left out */
    bd = 0;
#endif
    for (j = 0; j < 2 * np; j++) {
        const u8 *p = part + 12 * (j >> 1);
        s32 px = (signed char)p[0] + 16, py = (signed char)p[1] + 16 + ((j & 1) ? 8 : -8);
        u32 dd = (u32)((px < 0 ? -px : px) + (py < 0 ? -py : py));
#ifdef REDS_MUT_MINO_DROP_HEAD
        if (dd > bd) {
#else
        if (dd < bd) {
#endif
            bd = dd;
            best = j;
        }
    }
    return best;
}

/* Every axe out (one at once): its halves drawn (copy 0) or their cells copied and, in a slot, its colours (copy 1). */
static u32 mino_plan(struct Plan *pl, volatile struct Spear *sp0, u32 slot, u32 prio)
{
    const u8 *spr = sprite_of(MINO_GFX), *part;
    u32 k, np, s1 = OWN ? 0 : MINO.slot, base, row, drop, j, n = 0, col = 0;
    for (k = 0; k < 6; k++)
        if (sp0[k].on == K_MINO && sp0[k].drawn)
            break;
    if (k == 6)
        return slot;
    part = frame_parts(spr, 0, &np);
    if (np > 4)
        return slot;
    base = s1 ? 0x200 + 0x40 * (s1 - 1) : tbase();
    row = s1 ? 8 + (s1 - 1) : prow();
    drop = s1 ? 0xFF : mino_drop(part, np);
    if (pl->copy) {
        if (s1 && MINO.copied == s1) {
            const u16 *pal = (const u16 *)(rdp(soma_a_soul_gfx + 12 * MINO_GFX + 4) + 4);
            for (j = 0; j < 16; j++)
                PAL_OBJ_RAM[16 * row + j] = pal[j];
            return slot;
        }
        for (j = 0; j < 2 * np; j++) {
            const u8 *p = part + 12 * (j >> 1);
            u32 r, t;
            if (j == drop)
                continue;
            t = base + 4 * col++;
            for (r = 0; r < 2; r++) {
                const u32 *src = (const u32 *)(pl->sheet + ((p[5] >> 3) + 2 * (j & 1) + r) * 0x200 + (p[4] >> 3) * 0x20);
                *(volatile u32 *)0x040000D4 = (u32)src;
                *(volatile u32 *)0x040000D8 = (u32)(VRAM_OBJ + (t + 32 * r) * 8);
                *(volatile u32 *)0x040000DC = 0x84000000u | 32;
            }
        }
        if (s1) {
            const u16 *pal = (const u16 *)(rdp(soma_a_soul_gfx + 12 * MINO_GFX + 4) + 4);
            for (j = 0; j < 16; j++)
                PAL_OBJ_RAM[16 * row + j] = pal[j];
            MINO.copied = (u8)s1;
        }
        return slot;
    }
    {
        volatile struct Spear *sp = &sp0[k];
        u32 t0 = SIDE_TRAIL_P(k)[0], idx = mslot(k), left = !sp->right, dbl;
        s32 a = (s32)(t0 & 0xFFFF), sc = (s32)SIDE_TRAIL_P(k)[1], c = sine16(a + 0x4000), sn = sine16(a), q;
        s32 x = (sp->x >> 10) - cam_x(), y = (sp->y >> 10) - cam_y();
        if (sc <= 0)
            return slot;
        q = (sc >> 8) > 0 ? 0x10000 / (sc >> 8) : 32767;
#ifdef REDS_MUT_ROT_CLIPPED
        dbl = sc > 0x10000;
#else
        dbl = 1;                                    /* (round 6's batch: turned halves double size, as o4_rot32) */
#endif
        sa_gOamData[(idx * 4 + 0) * 4 + 3] = (u16)(left ? -(O4_T16(c * q)) : O4_T16(c * q));
        sa_gOamData[(idx * 4 + 1) * 4 + 3] = (u16)(left ? -(O4_T16(sn * q)) : O4_T16(sn * q));
        sa_gOamData[(idx * 4 + 2) * 4 + 3] = (u16)-(O4_T16(sn * q));
        sa_gOamData[(idx * 4 + 3) * 4 + 3] = (u16)(O4_T16(c * q));
        for (j = 0; j < 2 * np && slot < 128; j++) {
            const u8 *p = part + 12 * (j >> 1);
            s32 px = (signed char)p[0] + 16, py = (signed char)p[1] + 16 + ((j & 1) ? 8 : -8), tx, ty, ox, oy;
            u16 *o;
            u32 t;
            if (j == drop)
                continue;
            t = base + 4 * col++;
            if (left)
                px = -px;
            tx = (px * sc) >> 16;
            ty = (py * sc) >> 16;
            ox = x + ((c * tx - sn * ty) >> 16) - (dbl ? 32 : 16);
            oy = y + ((sn * tx + c * ty) >> 16) - (dbl ? 16 : 8);
            if (ox <= -64 || ox >= 240 || oy <= -32 || oy >= 160)
                continue;
            o = sa_gOamData + 4 * slot++;
            o[0] = (u16)((oy & 0xFF) | 0x100 | (dbl ? 0x200 : 0) | (1u << 14));
            o[1] = (u16)((ox & 0x1FF) | idx << 9 | (2u << 14));
            o[2] = (u16)(t | (prio << 10) | (row << 12));
            n++;
        }
        if (!OWN) {
            MINO.halves = (u8)n;
            MINO.dropped = (u8)drop;
            if (s1)
                MINO.slotted++;
            else
                MINO.partly++;
        }
    }
    return slot;
}

/* ---- round 5's hooks (reds.c's: reds_kind, _begin, _step, _draw, _transfer, _palette hand these kinds here) ---- */

u32 reds5_kind(u32 fn)
{
    if (fn == ((u32)soma_a_red_ghost_use | 1))
        return K_GHOST;
    if (fn == ((u32)soma_a_red_devil_use | 1))
        return K_DEVIL;
    if (fn == ((u32)soma_a_red_cat_use | 1))
        return K_CAT;
    if (fn == ((u32)soma_a_red_web_use | 1))
        return K_WEB;
    if (fn == ((u32)soma_a_red_flea_use | 1))
        return K_FLEA;
    if (fn == ((u32)soma_a_red_eagle_use | 1))
        return K_EAGLE;
    if (fn == ((u32)soma_a_red_beam_use | 1))
        return K_BEAM;
    if (fn == ((u32)soma_a_red_legion_use | 1))
        return K_LEGION;
    if (fn == ((u32)soma_a_red_demon_use | 1))
        return K_DEMON;
    if (fn == ((u32)soma_a_red_doll_use | 1))
        return K_DOLL;
    if (fn == ((u32)soma_a_red_valk_use | 1))
        return K_VALK;
    if (fn == ((u32)soma_a_red_nmare_use | 1))
        return K_NMARE;
    if (fn == ((u32)soma_a_red_knife_use | 1))
        return K_KNIFE;                             /* Lane O3 (40.5) */
    {
        u32 k = o4_kind(fn);                        /* Lane O4 (40.7 on) */
        if (fn == ((u32)soma_a_red_minotaur_use | 1))
            return K_MINO;                          /* Lane O, round 6 (41.8) */
        return k ? k : o5_kind(fn);                 /* Lane O5 (40.29 on) */
    }
}

void reds5_begin(volatile struct Spear *sp, u32 kind, s32 hx, s32 hy)
{
    if (kind == K_GHOST || kind == K_DEVIL)
        seek_begin(sp, kind, hx, hy);
    else if (kind == K_CAT)
        cat_begin(sp, hx, hy);
    else if (kind == K_WEB)
        web_begin(sp, hx, hy);
    else if (kind == K_FLEA)
        flea_begin(sp, hx, hy);
    else if (kind == K_EAGLE)
        eagle_begin(sp, hx, hy);
    else if (kind >= K_BEAM && kind <= K_VALK)
        att_begin(sp, kind, hx, hy);
    else if (kind == K_NMARE)
        nmare_begin(sp, hx, hy);
    else if (kind == K_KNIFE)
        knife_begin(sp, hx, hy);                    /* Lane O3 (40.5) */
    else if (kind >= K_WOLF && kind <= K_O4_LAST)
        o4_begin(sp, kind, hx, hy);                 /* Lane O4 (40.7 on) */
    else if (kind >= K_O5_FIRST && kind <= K_O5_LAST)
        body_begin(sp, kind, hx, hy);               /* Lane O5 (40.29 on) */
    else if (kind == K_MINO)
        mino_begin(sp, hx, hy);                     /* Lane O, round 6 (41.8) */
}

void reds5_step(u32 k, volatile struct Spear *sp)
{
    if (sp->on == K_GHOST || sp->on == K_DEVIL)
        seek_step(k, sp);
    else if (sp->on == K_CAT)
        cat_step(k, sp);
    else if (sp->on == K_WEB)
        web_step(k, sp);
    else if (sp->on == K_FLEA)
        flea_step(k, sp);
    else if (sp->on == K_EAGLE)
        eagle_step(k, sp);
    else if (sp->on >= K_BEAM && sp->on <= K_VALK)
        att_step(k, sp);
    else if (sp->on == K_NMARE)
        nmare_step(k, sp);
    else if (sp->on == K_KNIFE)
        knife_step(k, sp);                          /* Lane O3 (40.5) */
    else if (sp->on >= K_WOLF && sp->on <= K_O4_LAST)
        o4_step(k, sp);                             /* Lane O4 (40.7 on) */
    else if (sp->on >= K_O5_FIRST && sp->on <= K_O5_LAST)
        body_step(k, sp);                           /* Lane O5 (40.29 on) */
    else if (sp->on == K_MINO)
        mino_step(k, sp);                           /* Lane O, round 6 (41.8) */
    else
        sp->on = 0;
}

u32 reds5_gfx(u32 kind)
{
    return kind == K_GHOST || kind == K_DEVIL ? SEEK_GFX : kind == K_CAT ? CAT_GFX : kind == K_WEB ? web_variant()[0xC]
           : kind == K_FLEA ? FLEA_GFX : kind == K_EAGLE ? EAGLE_GFX
           : kind >= K_BEAM && kind <= K_VALK ? att_gfx(kind) : kind == K_NMARE ? NMARE_GFX
           : kind >= K_WOLF && kind <= K_O4_LAST ? o4_gfx(kind)            /* (Lane O4) */
           : kind >= K_O5_FIRST && kind <= K_O5_LAST ? body_gfx(kind)       /* (Lane O5) */
           : kind == K_MINO ? MINO_GFX : 0;                                 /* (Lane O, round 6) */
}

/* Lane O3: the sheet and colours of a kind whose pictures are not a soul graphics entry (the knife's table). */
const u8 *reds5_sheet(u32 kind) { return kind == K_KNIFE ? knife_sheet() : sheet_of(reds5_gfx(kind)); }
const u16 *reds5_palette(u32 kind) { return kind == K_KNIFE ? (const u16 *)(rdp(knife_rec() + 4) + 4) : 0; }

u32 reds5_plan(void *pl, volatile struct Spear *sp0, u32 kind, u32 slot, u32 prio)
{
    if (kind == K_GHOST || kind == K_DEVIL)
        return seek_plan((struct Plan *)pl, sp0, kind, slot, prio);
    if (kind == K_CAT)
        return cat_plan((struct Plan *)pl, sp0, slot, prio);
    if (kind == K_WEB)
        return web_plan((struct Plan *)pl, sp0, slot, prio);
    if (kind == K_FLEA)
        return flea_plan((struct Plan *)pl, sp0, slot, prio);
    if (kind == K_EAGLE)
        return eagle_plan((struct Plan *)pl, sp0, slot, prio);
    if (kind >= K_BEAM && kind <= K_VALK)
        return att_plan((struct Plan *)pl, sp0, kind, slot, prio);
    if (kind == K_NMARE)
        return nmare_plan((struct Plan *)pl, sp0, slot, prio);
    if (kind == K_KNIFE)
        return knife_plan((struct Plan *)pl, sp0, slot, prio);     /* Lane O3 (40.5) */
    if (kind >= K_WOLF && kind <= K_O4_LAST)
        return o4_plan((struct Plan *)pl, sp0, kind, slot, prio);  /* Lane O4 (40.7 on) */
    if (kind >= K_O5_FIRST && kind <= K_O5_LAST)
        return o5_plan((struct Plan *)pl, sp0, kind, slot, prio);  /* Lane O5 (40.29 on) */
    if (kind == K_MINO)
        return mino_plan((struct Plan *)pl, sp0, slot, prio);      /* Lane O, round 6 (41.8) */
    return slot;
}
