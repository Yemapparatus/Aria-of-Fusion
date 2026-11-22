/* Soma unit (copied from the test unit soma-all). soma-all: copied from soma-hero, driven by soma-all's soma.c (moves, weapon classes). Slide draws the
 * crouch animation and back-dash the walk-stop animation (nearest found; Aria's own ones not located). Every weapon
 * class draws the swing animation; lane W draws each weapon with its own graphics (weapons.c). Original header follows.
 * Soma on the station drawn as himself (docs/design/port-soma-hero.md). Built from soma-gfx (the frame
 * format, the two 64 x 32 OAM parts) and driven by soma-proto's state (soma.c in this unit), not by Samus's pose.
 *
 * Animation numbers are indices into Aria's animation list (vanilla 0x08639660), measured by watching Aria play each
 * move (tools/spikes/soma-hero/aria_anims.py): 0 stand, 1 walk, 26 walk start, 25 walk stop, 24 turn, 50 jump
 * take-off, 12 rising, 13 falling, 4 swing, 5 swing recovery, 9 crouch down, 2 crouching, 10 stand up.
 * An animation is {u16 count, u16 flags} then count x {u8 frame, u8 duration, u16 flags}.
 *
 * The weapon (lane W, weapons.c, docs/design/m8-soma-weapons.md): Aria loads the weapon's 16 x 4 tile sheet into OBJ
 * VRAM and draws its sprite's parts with palette row 1. Here the tiles of the frame drawn are copied to OBJ tiles
 * 0x10-0x1F and 0x30-0x3F and row 1 holds the weapon's own palette. The HUD's tiles 0x50-0x7F are left alone. */

/* SA_MUTATE (build_combined.py --define SA_MUTATE=N, test images under build/ only): deliberate breakage that shows
 * the soma-fix checks can fail. 1: palette written every VBlank whatever Fusion asks (the old behaviour);
 * 2: tiles copied every VBlank (the old behaviour). 3 is in soma.c. */
#ifndef SA_MUTATE
#define SA_MUTATE 0
#endif

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef signed short s16;
typedef int s32;

extern volatile u8 sa_gSamusOnTopOfBackgrounds;
extern u16 sa_gOamData[];
extern volatile u8 sa_gNextOamSlot;
extern volatile u16 sa_gBg1XPosition, sa_gBg1YPosition;
extern volatile u8 sa_gSamusData[];
extern const u8 sa_aria_soma_pages[];
extern const u16 sa_aria_soma_palette[];
extern const u32 sa_aria_anim_list[];
/* lane W (weapons.c, docs/design/m8-soma-weapons.md): every weapon drawn with its own graphics and palette. */
extern unsigned sw_draw(unsigned slot, int bx, int by, unsigned left, unsigned prio);
extern void sw_transfer(void);
extern const u16 *sw_palette(void);
/* Round 6's playtest batch, lane O2 (m8-soma-souls.md 51.2; the lead: "The Rush souls seem to have improperly colored
 * graphics when summoned"): while Devil, Manticore or Curly holds his pose, Aria loads another of his own palettes
 * into his row (measured with tools/spikes/soma-souls/blue_soul.py 18|19|20 --mem 05000200:20, the castle's 00-00:
 * the set at 0x082097D8 + 0x20 x k; Devil k = 2 in its animations 33 and 34, Manticore 3 in 43 and 42, Curly 5 in its
 * rush 75; his own (k = 0) in the transformation's start and in the returns 35, 44, 77, whose frames are 33's). */
static const u16 *soul_body_palette(void)
{
    unsigned a = *(volatile unsigned char *)0x03006EE0, k = 0;     /* blues.c SOUL_POSE: Aria's animation + 1 */
#ifndef SOMA_GFX_MUT_DEMON_COLOURS  /* the soma-souls-dv check's breakage: his own colours, as before */
    if (a == 34 || a == 35)
        k = 2;
    else if (a == 44 || a == 43)
        k = 3;
    else if (a == 76)
        k = 5;
#endif
    return sa_aria_soma_palette + 16 * k;
}
extern volatile u16 sa_gSamusPalette[48];
extern volatile u16 sa_gSamusPaletteLength;
extern volatile u8 sa_gFrameCounter8Bit;
extern volatile s16 sa_gSubGameMode1;
extern void sa_SamusDraw_orig(void);
extern void sa_TransferSamusGraphics_orig(int update_palette);
extern void sa_SamusUpdateGraphics(void);

/* soma.c's state (0x03006000): on +0, grounded +2, knock +3, vy +0x10, attack +0x1A. */
#define SOMA ((volatile u8 *)0x03006000)
#define S_ON (SOMA[0])
#define S_GROUNDED (SOMA[2])
#define S_KNOCK (SOMA[3])
#define S_VX (*(volatile s32 *)(SOMA + 0x0C))
#define S_VY (*(volatile s32 *)(SOMA + 0x10))
#define S_ATTACK (SOMA[0x1A])    /* soma-all: = weapon swing clock W.t, counting UP from 1, 0 idle */
#define S_MOVE (SOMA[0x23])      /* 0 normal, 1 crouch, 2 slide, 3 back-dash */
#define S_INIT (SOMA[1])         /* his own state was seeded from gSamusData (soma.c) */
#define S_RIDE (SOMA[0x26])      /* Samus's code carries his body (an elevator, a pad, the facing pose) */
#define S_DJ (SOMA[0x25])        /* m5: a double jump was used in this flight (soma.c djUsed, cleared on the ground) */
#define S_KK (SOMA[0x3E])        /* m5: the hit reaction's kind (soma.c KK_*: 2, 3 in mid-air, 4 landing) */
/* m5: soma.c struct Moves at 0x03006140: afterimages (+0 kind, +1 frames since the press), the Hippogryph rise (+2),
 * his place at each frame of the move (+4, 12 x (x, y), by frame modulo 12). */
#define MV_TRAIL (*(volatile u8 *)0x03006140)
#define MV_TFRAME (*(volatile u8 *)0x03006141)
#define MV_HIPPO (*(volatile u8 *)0x03006142)
#define FT_BONK (*(volatile u8 *)0x030064D0)  /* m8 42: soma.c struct Fault +0, the Hippogryph held at a ceiling */
#define AN_HIPPO_BONK 37    /* m8 42: Aria's animation while held there (state 6), measured */
#define MVH(i, c) (*(volatile u16 *)(0x03006144 + 4 * (i) + 2 * (c)))
#define W_CLS (*(volatile u8 *)0x03006041)
#define S_CROUCH (S_MOVE == 1 || S_MOVE == 2)
/* m8 ladders (soma.c struct Ladder at 0x030061E0): +0 kind (0 none), +7 moving frames drawn. His borrowed pose
 * (decision 6; docs/design/m8-soma-mode.md 28): Aria has no climbing frames, so he hangs by one raised arm, the two
 * frames 131 and 143 of Aria's animation 78 (its arm-raised frames, chosen from pictures of every frame,
 * tools/spikes/soma-mode/ladder_frames.py), shown by animation 78's slot: 131 while he hangs, the two by turns every
 * 4 moving frames (Samus's ladder frames last 4) while he climbs or moves along. */
#define LAD_KIND (*(volatile u8 *)0x030061E0)
#define PULL_STEP (*(volatile u8 *)0x030064CC)      /* m8 41: soma.c struct Pull +8, the pull-up's step */
#define LAD_ANIM (*(volatile u8 *)0x030061E7)
#define AN_LADDER 78
#define LAD_FRAME_HANG 131
#define LAD_FRAME_MOVE 143
#define LAD_FRAME_GRIP 133          /* round 4: the wall ladder's grip (below, in step) */
#ifndef SOMA_MUT_LADDER_LOOK
#define ladder_lift() (A.anim == AN_LADDER && LAD_KIND == 2 && ((LAD_ANIM >> 2) & 1) ? 2 : 0)
#else
#define ladder_lift() 0
#endif

/* m8 29: the Giant Bat (soma.c struct Bat at 0x03006380): +0 phase (0 none, 1 changing, 2 flying, 3 changing back),
 * +2 a direction drives it. Aria draws the bat from his own animations (measured, tools/spikes/soma-mode/bat.py): 29
 * while he changes (10 frames), then 27 hovering or 28 with a direction held, 30 while he changes back. They are
 * frames of his own sheet, so they are drawn as every other frame of his: no OBJ tiles or palette row of their own. */
#define BAT_PHASE (*(volatile u8 *)0x03006380)
/* m8-soma-mode.md 61: Catoblepas's breath (souls.c struct Breath +0, its pose's two frames after +4): Aria's 53 */
#define AN_BREATH 53
#define CATO_POSE (*(volatile u8 *)0x03006700 || *(volatile u8 *)0x03006704)
#define BAT_HELD (*(volatile u8 *)0x03006382)
#define AN_BAT_HOVER 27
#define AN_BAT_FLY 28
#define AN_BAT_CHANGE 29
#define AN_BAT_BACK 30

/* m8 30: Black Panther (soma.c struct Panther at 0x0300638C): +0 he dashes this frame, +1 faster than the walk since a
 * dash. Aria plays 3 while he dashes (on the ground and in the air), the turn (24) when he turns, and the walk's stop
 * (25) while a dash's speed runs out on the ground (measured, tools/spikes/soma-mode/hold_soul.py). */
#define PAN_DASH (*(volatile u8 *)0x0300638C)
#define PAN_FAST (*(volatile u8 *)0x0300638D)
#define AN_DASH 3

/* m8-soma-engine-r3 5: his holding-up pose. soma.c struct Up at 0x030067E2: +0 bit 6 he stood with UP held this
 * frame (Aria's standing path counting), bit 7 the pose shows; +1 the low byte of soma.c's frame count (+0x1C) when
 * +0 was written, so that a frame whose update did not reach the standing path does not read an old one. Aria plays
 * 23 (frames 58, 57, 56, 20, 56, 57: he turns his back, his coat swinging), once, holding its last frame; it takes
 * the place of whatever the standing path would show (the walk's stop, the stand-up, a swing's recovery, the
 * landing), and a landing with UP held shows the stand, not the landing (measured: tools/spikes/soma-mode/hold_up.py). */
#define UP_N (*(volatile u8 *)0x030067E2)
#define UP_STAMP (*(volatile u8 *)0x030067E3)
/* Round 6, the pose hook (choose below; m8-soma-engine-r6.md 4): IWRAM 0x03006EE0 (lane O2's range, m3-heroes.md 6),
 * Aria's player animation + 1 that a soul holds him in, 0 none. Written by blues.c, cleared by souls.c at a hit. */
#define SOUL_POSE (*(volatile u8 *)0x03006EE0)
#define S_FRAMES8 (SOMA[0x1C])
#define UP_HELD 0x40
#define UP_POSE 0x80
#define AN_UP 23
#define UP_NOW() (UP_STAMP == S_FRAMES8 ? UP_N : 0u)    /* read only where the standing branches need it */

struct Anim {               /* soma-all: at 0x03006070 (0x03006040 is the weapon state), after soma.c's state; same ASSUMED-free range */
    u8 anim, entry, timer, frame;
    u8 wasGrounded, lastDir, airTime, crouched;
    u16 drawn;              /* frames drawn (debug) */
    u8 lastAnim, pad;
    u8 copied;              /* +0C soma-fix: frame number whose tiles are in VRAM, 0xFF none */
    u8 sheet;               /* +0D soma-fix: 1 while the sword sheet was in VRAM; unused since lane W (weapons.c) */
    u16 copies;             /* +0E soma-fix: tile copies made (test counter) */
};
#define A (*(volatile struct Anim *)0x03006070)

#define POSE (sa_gSamusData[1])
#define DIR (*(volatile u16 *)(sa_gSamusData + 0x12))
#define XPOS (*(volatile u16 *)(sa_gSamusData + 0x16))
#define YPOS (*(volatile u16 *)(sa_gSamusData + 0x18))
#define INVINC (sa_gSamusData[5])
#define COUNTER (sa_gSamusData[0x0F])
#define SPOSE_FROZEN 0x30
#define SPOSE_FROZEN_AND_FALLING 0x31
#define SPOSE_DYING 0x3E
#define SOMA_FEET_DROP 15
#define VRAM_OBJ ((volatile u32 *)0x06010000)
#define PAL_OBJ ((volatile u16 *)0x05000200)

enum { AN_STAND = 0, AN_WALK = 1, AN_CROUCH = 2, AN_SWING = 4, AN_SWING_END = 5, AN_CROUCH_DOWN = 9, AN_STAND_UP = 10,
       AN_RISE = 12, AN_FALL = 13, AN_HURT = 14, AN_TURN = 24, AN_STOP = 25, AN_START = 26, AN_TAKEOFF = 50,
       AN_DEATH = 51,       /* soma-life: Aria's own death animation, measured (tools/spikes/soma-life/aria_measure.py) */
       AN_KNOCK_FWD = 16, AN_KNOCK_BACK = 17, AN_KNOCK_LAND = 19,   /* m5: measured (m5-station.md) */
       AN_BACKDASH = 21, AN_SLIDE = 31, AN_HIPPO = 36, AN_DOUBLE = 20 };            /* m5: measured (tools/spikes/backdash/moves.py) */

static const u8 *anim_ptr(unsigned n)
{
    /* In the combined image the list's pointers are already relinked to the Aria half (read at run time:
     * tools/spikes/soma-hero/aria_anims.py found the entity's pointer 0x08A2A7B8 in the list as stored). */
    return (const u8 *)sa_aria_anim_list[n];
}

static unsigned anim_count(unsigned n) { const u8 *a = anim_ptr(n); return a[0] | a[1] << 8; }
/* stage 4: a one-shot animation is over one frame after its last entry ran out (A.pad, set by step): measured in Aria
 * for the swing recoveries (5, 7, 72), the turn (24), crouching down (9), standing up (10) and the landing (13), each
 * shown one frame longer than its durations sum to. The walk start (26) and the take-off are not: Aria leaves them on
 * the frame their entries run out. */
static unsigned anim_done(void)
{
    if (A.entry < anim_count(A.anim))
        return 0;
    return A.anim == 26 || A.anim == 50 || A.pad;
}

static void play(unsigned n)
{
    if (A.anim == n)
        return;
    A.anim = n;
    A.entry = 0;
    A.timer = 0;
    A.pad = 0;
}

/* stage 4 (combat.c struct Cmb at 0x03006200, docs/design/m4-soma-combat.md): the attack state. */
#define CMB ((volatile u8 *)0x03006200)
#define C_KIND (CMB[0])     /* 0 none; swing 1 ground, 2 air, 3 crouched; throw 4 ground, 5 air */
#define C_ANIM (CMB[1])     /* Aria's animation for it */
#define C_END (CMB[2])      /* the animation of the frame after it: 0xFF keep the last frame, 0xFE none */
#define C_N (CMB[3])        /* its length in frames */
#define C_T (CMB[4])        /* 1 on the press frame ... N, N + 1 the frame after, 0 idle */
#define C_GFX (CMB[0x0B])   /* the weapon's graphics index in Aria's weapon record */
#define C_KEEP (CMB[7])     /* lane W, W2: change to C_ANIM keeping the entry and tick (combat.c sc_landed) */
extern unsigned sc_draw(unsigned slot, unsigned prio);
extern unsigned sc_draw_front(unsigned slot, int bx, int by, unsigned left, unsigned prio);   /* m8 35: the ghost */
extern unsigned sc_lv_frame(void);              /* m8-soma-engine-r3 8: the LEVEL UP sign's clock; 1 while all stands */
extern unsigned sc_lv_draw(unsigned slot, int bx, int by, unsigned prio);  /* and its pictures (only while it stands) */
extern void sc_transfer(void);
extern unsigned sc_spear_active(void);
extern const u16 *sc_soul_palette(void);
extern void soma_x_row2(unsigned borrowing);    /* lane X, round 3 (xpar.c): Fusion's OBJ row 2 given back */
#define X_ROW2_BORROWED (*(volatile u8 *)0x03006800)  /* lane X: xpar.c struct XLane +0 */
#define AN_JUMP_MOVING 11   /* rising with a direction held */
#define AN_REC_STAND 5      /* recovery after a standing swing (sword and heavy classes) */
#define AN_REC_CROUCH 7     /* recovery after a crouched swing */
#define AN_REC_THRUST 72    /* recovery after a standing thrust */

/* A recovery animation still playing (it runs one frame longer than its entries: 22 frames measured in Aria for
 * animation 5, whose durations sum to 21; 19 for animation 7, 18; see anim_done). */
static int recovering(unsigned a)
{
    return (a == AN_REC_STAND || a == AN_REC_CROUCH || a == AN_REC_THRUST) && !anim_done();
}

/* Choose the animation from Soma's own state. One-shot animations (start, stop, turn, take-off, swing, crouch down,
 * stand up) run to their end and then hand over; stand and walk loop. */
#define S_FORCE (SOMA[0x3C])     /* soma-fix, test only: non-zero = draw Aria animation S_FORCE - 1 (survey) */

static void choose(void)
{
    /* stage 4: "moving" is walking speed or more (1.5 px/frame = 1536 in soma.c's units): the slide to rest after the
     * direction is let go shows the stop animation from its first frame, as in Aria. */
    unsigned dir = DIR & 0x30, moving = (S_VX >= 1536 || S_VX <= -1536) && !S_KNOCK, a = A.anim;
    int oneshot_running = (a == AN_START || a == AN_STOP || a == AN_TURN || a == AN_TAKEOFF || a == AN_SWING
                           || a == AN_SWING_END || a == AN_CROUCH_DOWN || a == AN_STAND_UP) && !anim_done();
    if (S_FORCE) {
        play(S_FORCE - 1u);
    } else if (POSE == SPOSE_DYING) {
#ifdef SOMA_MUT_DEATH_STAND                  /* soma-life check, deliberate breakage: the old standing death */
        play(AN_STAND);
#else
        play(AN_DEATH);                      /* soma-life: Aria's own death frames (knocked off his feet, then lying),
                                              * played once and held on the last. The stray piece that kept the old
                                              * code on the standing frame was Samus's hair (life.c
                                              * soma_life_death_begin), not part of these frames. */
#endif
#ifndef SOMA_MUT_RIDE_DRAW                   /* the soma-carried check's deliberate breakage: the old drawing */
    } else if (S_RIDE || !S_INIT) {
        /* Independent verification of stage 4: while Samus's code carries his body he stands. soma_update does not
         * run then, so his own state is whatever the hand-over left: zero after an arrival or a Continue (which read as
         * "in the air": he hung in the falling pose through the whole elevator ride into Sector 1 and on the platform
         * until a direction was pressed, and on the save pad after a Continue), or a walk or a swing frozen at the
         * frame a pad took him (he walked on the spot, or held the blade out, through a navigation briefing). */
        play(AN_STAND);
#endif
#ifndef SOMA_GFX_MUT_NO_SOUL_POSE   /* the soma-souls-sf and -dv checks' breakage: no soul's pose drawn */
    } else if (SOUL_POSE) {
        /* The pose hook (round 6: built by lane O2, adopted by lane E as the hook its brief asked for, m8-soma-engine-r6.md
         * 4; m8-soma-souls.md 50.5): while SOUL_POSE is not 0 he is drawn in Aria's player animation SOUL_POSE - 1, from
         * its first entry when the number changes, then stepped as any of his animations (Sky Fish 25, 9, 52, 10; the
         * Devil's kind 25, 32-35, 42-44, 75-77). After death and the ride, before everything else, so a writer sets
         * it only while it holds him (struct Dk +4 = 4, no control); a hit clears it (souls.c souls_o2_mode) before
         * this is drawn, so the knockback shows from the hit. A hand-over leaves it 0 (Fusion's start). */
        play(SOUL_POSE - 1u);
#endif
    } else if (BAT_PHASE) {
        play(BAT_PHASE == 1 ? AN_BAT_CHANGE : BAT_PHASE == 3 ? AN_BAT_BACK : BAT_HELD ? AN_BAT_FLY : AN_BAT_HOVER);
#ifndef SOMA_MUT_NO_LADDER
    } else if (LAD_KIND && !(C_T && (C_T <= C_N || C_END != 0xFE))) {
        play(AN_LADDER);                     /* (round 4: an attack from a ladder or a ledge draws the attack's own
                                              * animation, below; m8-soma-engine-r4.md 9) */
#endif
    } else if (*(volatile unsigned short *)0x030065DC && (*(volatile unsigned char *)0x030065DC
                                                         || ((a == 38 || a == 39) && !S_GROUNDED))) {
        /* Lane O2 (souls.c struct Dk +4 kicking, +5 after its rebound; m8-soma-souls.md 10): the dive kick, Aria's
         * animation 38 when his sideways speed is over 1 px a frame, else 39 (sub_08017D90, read and measured); its
         * rebound rises as a jump's takeoff (Aria: 11) */
        if (*(volatile unsigned char *)0x030065DC == 2)
            play(53);                       /* round 5 (m8-soma-souls.md 18): Final Guard's guard, Aria's animation 53 */
        else if (*(volatile unsigned char *)0x030065DC == 3)
            play(a);                        /* Medusa Head holding him: his air animation goes on (Aria's 11, 12) */
        else if (*(volatile unsigned char *)0x030065DC)
            play(S_VX > 1024 || S_VX < -1024 ? 38u : 39u);
        else
            play(S_VX ? AN_JUMP_MOVING : AN_TAKEOFF);
    } else if (S_KNOCK && S_KK >= 2) {
        /* m5: Aria's knockback in mid-air (soma.c KK_*): nothing new on the hit frame itself (Aria shows it from the
         * next), then 17 pushed backwards or 16 forwards, and on landing 19 and then 10 for its last 6 frames. */
        if (S_KNOCK != 0xFF)
            play(S_KK == 2 ? AN_KNOCK_BACK : S_KK == 3 ? AN_KNOCK_FWD : S_KNOCK > 6 ? AN_KNOCK_LAND : AN_STAND_UP);
    } else if (S_KNOCK || (a == AN_HURT && !anim_done())) {
        play(AN_HURT);                       /* soma-fix: Aria's own hurt animation (14, measured: tools/spikes/
                                              * soma-all/aria_hurt.py), played to its end (27 frames in Aria) */
    } else if (CATO_POSE) {
        play(AN_BREATH);                     /* m8 61: breathing (and the two frames after, as Aria's) */
#ifdef SOMA_MUT_OLD_MOVES
    } else if (S_MOVE == 3) {
        play(AN_STOP);                       /* the soma-moves check's breakage: the walk stop, as before m5 */
#else
    } else if (S_MOVE == 3) {
        play(AN_BACKDASH);                   /* m5: Aria's back-dash animation (21), for its 27 frames */
    } else if (S_MOVE == 2) {
        play(AN_SLIDE);                      /* m5: Aria's slide (31), for its 33 frames */
    } else if (FT_BONK) {
        play(AN_HIPPO_BONK);                 /* m8 42: the Hippogryph held at a ceiling (Aria's state 6) */
    } else if (MV_HIPPO && !(C_T && C_T <= C_N)) {
        play(AN_HIPPO);                      /* m5: Aria's Hippogryph rise (36), 45 frames; 12 follows (below) */
#endif
    } else if (C_T && C_T <= C_N) {
        if (C_KEEP) {
            A.anim = C_ANIM;                 /* lane W, W2: a swing in the air that landed goes on with the ground
                                              * animation at the same entry and tick, as Aria (m8-soma-weapons.md 12) */
            C_KEEP = 0;
        }
        play(C_ANIM);                        /* stage 4: the attack state shows Aria's animation for the weapon's class
                                              * and his stance, or the throw's, for exactly its own length */
    } else if (C_T && C_END != 0xFE) {
        if (C_END != 0xFF)
            play(C_END);                     /* the frame after: the recovery animation starts (0xFF: the throw's last
                                              * frame stays) */
    } else if (PAN_DASH && !(S_GROUNDED && ((a == AN_TURN && !anim_done()) || (dir != A.lastDir && A.lastDir)))) {
        play(AN_DASH);                       /* m8 30: Black Panther's dash, Aria's 3 (a turn on the ground first) */
    } else if (PAN_FAST && S_GROUNDED && !S_KNOCK && !PAN_DASH) {
        play(AN_STOP);                       /* m8 30: the dash's speed running out (Aria: 25 from its first frame) */
    } else if (!S_GROUNDED) {
        /* stage 4, as measured in Aria (the unit's older names are off by one): rising plays 50 from a stand and 11
         * with a direction held; from the top on 12 plays; 13 is the landing, on the ground (below). */
#ifndef SOMA_MUT_OLD_FALL
        if (S_DJ && S_VY < 0)
            play(AN_DOUBLE);                 /* m5: Aria's double jump (20) while it rises, held to 0.25 px/f below */
        else
#endif
        if (A.wasGrounded && S_VY < 0)
            play(S_VX ? AN_JUMP_MOVING : AN_TAKEOFF);
#ifdef SOMA_MUT_OLD_FALL
        else if (S_VY >= 0)
#else
        else if (S_VY >= 256 || (S_VY >= 0 && a != AN_TAKEOFF && a != AN_JUMP_MOVING && a != AN_DOUBLE))
#endif
            play(AN_RISE);                   /* m5: out of a rising animation Aria shows 12 once he falls at 0.25 px/f
                                              * (three jumps: 0.273, 0.266, 0.266; at 0.234 and 0.227 not yet); before,
                                              * at 0 */
#ifndef SOMA_MUT_OLD_CUT
        else if (a == AN_JUMP_MOVING && !S_VX)
            play(AN_TAKEOFF);                /* m5: rising, 11 gives way to 50 on the frame his horizontal speed runs
                                              * out (vanilla Aria after a back-dash's jump, three trials: frames 16,
                                              * 18, 20). The other way round (a direction pressed while rising with
                                              * 50) was not measured and is not done */
#endif
        else if (a != AN_TAKEOFF && a != AN_JUMP_MOVING && a != AN_DOUBLE)
            play(AN_TAKEOFF);
    } else if (S_CROUCH) {
        if (a == AN_SLIDE) {
            play(AN_CROUCH);                 /* m5: a slide ends crouched with DOWN held (Aria: 31, then 2) */
        } else if (a == AN_REC_CROUCH) {
            if (!recovering(a))
                play(AN_CROUCH);             /* stage 4: after a crouched swing's recovery he is simply crouched */
        } else if (a != AN_CROUCH && a != AN_CROUCH_DOWN)
            play(AN_CROUCH_DOWN);
        else if (a == AN_CROUCH_DOWN && anim_done())
            play(AN_CROUCH);
    } else if (UP_NOW() & UP_POSE) {
        play(AN_UP);                         /* m8-soma-engine-r3 5: UP held standing, the count at 4 (soma.c up_step) */
    } else if (a == AN_CROUCH || a == AN_CROUCH_DOWN || a == AN_REC_CROUCH || a == AN_SLIDE) {
        play(AN_STAND_UP);                   /* m5: and a slide without DOWN (Aria: 31, then 10 for 6 frames) */
    } else if (!A.wasGrounded && !moving && a != AN_FALL) {
        /* stage 4: Aria's landing animation (13) when he lands standing; m8-soma-engine-r3 5: with UP held on the
         * landing frame Aria shows the stand instead (measured) */
        play((UP_NOW() & UP_HELD) ? AN_STAND : AN_FALL);
    } else if (a == AN_FALL && !anim_done() && !moving) {
        /* the landing plays out */
    } else if (moving && dir != A.lastDir && A.lastDir) {
        play(AN_TURN);
    } else if (!moving && recovering(a)) {
        /* stage 4: a swing's recovery plays out while he stands; a walk or a turn replaces it at once, as in Aria */
#ifndef SOMA_MUT_UNPAUSE_KEYS
    } else if (oneshot_running && a != AN_TAKEOFF && a != AN_SWING && a != AN_SWING_END && !(moving && a == AN_STOP)) {
        /* m5: a walk interrupts the walk stop (Aria holds 25's last frame about 87 frames and starts the walk from it at
         * once: 25, 26, 1, measured in vanilla Aria); before, he walked drawn in the stop pose until it ran out */
#else
    } else if (oneshot_running && a != AN_TAKEOFF && a != AN_SWING && a != AN_SWING_END) {
#endif
        /* let it finish */
    } else if (moving) {
        if (a == AN_TURN || a == AN_WALK)
            play(AN_WALK);
        else if (a == AN_START && anim_done())
            play(AN_WALK);
        else if (a != AN_START)
            play(AN_START);
    } else {
        if (a == AN_WALK || (a == AN_TURN && !anim_done()))
            play(AN_STOP);
        else if (!(a == AN_STOP && !anim_done()))
            play(AN_STAND);
    }
    A.wasGrounded = S_GROUNDED;
#ifndef SOMA_MUT_RIDE_DRAW
    if ((S_RIDE || !S_INIT) && POSE != SPOSE_DYING)
        A.wasGrounded = 1;                   /* carried, he stood: no landing animation when he moves himself again */
#endif
    A.lastDir = dir;
}

static void step(void)
{
    const u8 *p = anim_ptr(A.anim);
    unsigned n = p[0] | p[1] << 8, e;
    if (A.anim == AN_LADDER && LAD_KIND) {
#ifndef SOMA_MUT_LADDER_LOOK        /* the soma-ladder check's breakage (part K): 131 and 143 by turns, as before */
        /* round 4 (the lead, 2026-11-19: "Can you make Soma look like he's climbing when he's on ladders (vertical and
         * overhead)"; m8-soma-engine-r4.md 10): 131 and 143 were the same pose (60 pixels of his coat apart). On a wall
         * ladder (and up its top) his reach, 131 (an arm straight up), and his grip, 133 (Aria's 53, Catoblepas's
         * breath: the arm held out in front at his chest, here on the rungs before him), by turns every 4 moving
         * frames, hand over hand; on a ceiling ladder 131 hanging, raised 2 px on every other 4 moving frames (the
         * pull of the hand he holds by; ladder_lift); still or on a ledge, 131. */
        A.frame = (LAD_KIND == 1 || LAD_KIND == 3) && ((LAD_ANIM >> 2) & 1) ? LAD_FRAME_GRIP : LAD_FRAME_HANG;
#else
        A.frame = (LAD_ANIM >> 2) & 1 ? LAD_FRAME_MOVE : LAD_FRAME_HANG;
#endif
        if (LAD_KIND == 3 && PULL_STEP >= 10)
            A.frame = anim_ptr(AN_CROUCH)[4];   /* m8 41: over the top, crouched (his crouch's frame) */
        return;
    }
    if (n == 0)
        return;
    if (A.entry >= n) {
        /* round 4 (the lead, 2026-11-19: "Can you make Panther flicker like it does in Aria?"; m8-soma-engine-r4.md 6):
         * Aria's 3, the dash, loops while he dashes (measured, tools/spikes/soma-mode/panther_flicker.py: its entries
         * (43, 2), (40, 1), (43, 2), (41, 1), (43, 2), (42, 1) round and round, frame 43 a dark blue figure of him and
         * 40-42 his run in white streaks: the flicker); the station played it once and held frame 42 */
        A.entry = (A.anim == AN_STAND || A.anim == AN_WALK || A.anim == AN_CROUCH
#ifndef SOMA_MUT_PANTHER_ONCE       /* the soma-panther check's breakage (part F): the dash played once, as before */
                   || A.anim == AN_DASH
#endif
                   ) ? 0 : n;
        A.pad = 1;              /* stage 4: the frame after a one-shot's entries ran out (anim_done) */
    }
    e = A.entry < n ? A.entry : n - 1;
    A.frame = p[4 + 4 * e];
    if (A.entry < n && ++A.timer >= p[4 + 4 * e + 1]) {
        A.timer = 0;
        A.entry++;
    }
}

/* TransferSamusGraphics replacement (VBlank). Flag clear: Fusion's own routine, so Samus is Samus.
 * soma-fix: Soma's frame tiles are copied only when the frame changes (2 KiB, about 1/4 of VBlank's DMA time saved
 * on most frames), or when a cheap check finds them overwritten (a room load rewrites OBJ VRAM): the first word of
 * each of the 8 rows is compared with the source. The weapon's tiles likewise (weapons.c). The palette is written only when Fusion asks (update_palette), from gSamusPalette, which
 * soma_update_graphics fills with his colours and Fusion's effects: so Fusion's door fades (which run with
 * update_palette 0 and fade the palette RAM) now reach him. */
static const u32 *frame_src(unsigned n)
{
    return (const u32 *)(sa_aria_soma_pages + (n >> 2) * 0x2004 + 4 + (n & 1) * 0x100 + ((n >> 1) & 1) * 0x1000);
}

static unsigned frame_tile(unsigned r) { return r < 4 ? 32 * r : 8 + 32 * (r - 4); }

/* lane W: the weapon's tiles, 0x10-0x1F and 0x30-0x3F (columns 16-31 of rows 0-1, where Samus's legs go: not written
 * while he is the hero; the HUD's 0x50-0x7F below them are left alone), are weapons.c's: it copies the tiles of the
 * frame drawn (sw_transfer) instead of a sheet copied whole. */

/* m8 43: the elevator's floor panel. Fusion draws it as Samus's arm-cannon part of the pose SPOSE_USING_ELEVATOR (mf
 * SamusDraw, gSamusGraphicsInfo.unk_26 & 0x2000, before her body; sArmCannonOam_UsingElevator: one 32 x 8 or 16 x 8
 * entry, palette row 3, tiles 0x40-0x45 and 0x60-0x65 from sArmCannonGfx_Elevator_Top/Bottom, 0xC0 bytes each,
 * TransferSamusGraphics). His drawing replaced hers whole, so the ride showed no panel. Fusion's SamusUpdateGraphics
 * still runs and fills gSamusGraphicsInfo for her pose, so while she carries his body in that pose the same entry is
 * drawn, its tiles moved to 0x90-0x95 and 0xB0-0xB5 (the thrown souls' rows: a ride clears every soul, soma.c
 * carried_begin) and copied every VBlank while it lasts. Palette row 3 is Fusion's own (the HUD's), not his. */
extern volatile u8 sa_gSamusGraphicsInfo[];
#define GI_UNK26 (*(volatile u16 *)(sa_gSamusGraphicsInfo + 0x26))
#define GI_AC_OAM (*(const u16 *volatile *)(sa_gSamusGraphicsInfo + 0x28))
#define GI_AC_TOP (*(const u32 *volatile *)(sa_gSamusGraphicsInfo + 0x2C))
#define GI_AC_TOP_LEN (*(volatile u16 *)(sa_gSamusGraphicsInfo + 0x30))
#define GI_AC_BOT (*(const u32 *volatile *)(sa_gSamusGraphicsInfo + 0x34))
#define GI_AC_BOT_LEN (*(volatile u16 *)(sa_gSamusGraphicsInfo + 0x38))
#define SPOSE_USING_ELEVATOR 0x17
#define PANEL_TILE_SHIFT 0x50       /* Fusion's tiles 0x40.. and 0x60.. -> 0x90.. and 0xB0.. */
#define PANEL_BYTES 0xC0

static unsigned panel_on(void)
{
#ifdef SOMA_MUT_NO_PANEL            /* the soma-panel check's breakage: no panel during the ride, as before */
    return 0;
#else
    return POSE == SPOSE_USING_ELEVATOR && (GI_UNK26 & 0x2000) && GI_AC_OAM && GI_AC_TOP && GI_AC_BOT;
#endif
}

void sa_hero_transfer(int update_palette)
{
    unsigned n = A.frame, r, w, i, ok;
    const u32 *src;
    if (!S_ON) {
        A.copied = 0xFF;
        A.sheet = 0;
        sa_TransferSamusGraphics_orig(update_palette);
        return;
    }
    src = frame_src(n);
    ok = A.copied == n && SA_MUTATE != 2;
    for (r = 0; ok && r < 8; r++)
        ok = VRAM_OBJ[frame_tile(r) * 8] == src[r * (0x200 / 4)];
    if (!ok) {
#ifdef SOMA_PROF                    /* round 5, test images only (soma-cost part T): the copy's most scanlines, at +0xE
                                     * (the one byte of soma.c's SOMA_PROF range not in use: +8-+0xD are its marks) */
        unsigned pv0 = *(volatile u16 *)0x04000006;
#endif
        for (r = 0; r < 8; r++) {
            volatile u32 *dst = VRAM_OBJ + frame_tile(r) * 8;
            const u32 *s = src + r * (0x200 / 4);
#ifndef SOMA_MUT_CPU_TILES          /* the soma-cost check's breakage (part T): the CPU's copy, as before round 5 */
            /* round 4 (m8-soma-engine-r4.md 8.5, the lag in the Novas' room): the same 64 words by DMA 3 (immediate, 32
             * bits), as Fusion's own TransferSamusGraphics moves hers: the CPU's copy from the cartridge (no prefetch)
             * takes about 8 scanlines of the V-blank's time on every frame his picture changes (measured; up to 14 in
             * the Novas' room, round 5, against 3 by DMA). Round 5
             * (m8-soma-engine-r5.md 2): on, with soma-boss-charge's and soma-x-red's bots no longer tuned to the old
             * lag (round 4 had left it off because they failed with it). */
            *(volatile u32 *)0x040000D4 = (u32)s;
            *(volatile u32 *)0x040000D8 = (u32)dst;
            *(volatile u32 *)0x040000DC = 0x84000000u | (0x100 / 4);
            (void)w;
#else
            for (w = 0; w < 0x100 / 4; w++)
                dst[w] = s[w];
#endif
        }
        A.copied = n;
        A.copies++;
#ifdef SOMA_PROF
        pv0 = (*(volatile u16 *)0x04000006 + 228 - pv0) % 228;
        if (pv0 > ((volatile u8 *)0x030067F0)[14])
            ((volatile u8 *)0x030067F0)[14] = (u8)pv0;
#endif
    }
    sw_transfer();              /* lane W (weapons.c): the weapon's tiles, 0x10-0x1F and 0x30-0x3F */
    sc_transfer();              /* stage 4: the thrown soul's tiles, while one is out */
    {
        extern void soma_efx_transfer(void);
        soma_efx_transfer();    /* m8-soma-mode.md 63 (elemfx.c): the element hit graphics' tiles and colours */
    }
    {
        extern void soma_bonk_transfer(void);
        soma_bonk_transfer();   /* round 5 (bonk.c): the Hippogryph's bonk pieces' tile and colours */
    }
    if (*(volatile u8 *)0x03006C41) {   /* (mirror.c Mh +1: the mirror on) */
        extern void mirror_transfer(void);
        mirror_transfer();      /* lane S (mirror.c, m12-sax-soma.md): the SA-X's Soma's tiles and colours */
    }
    {
        /* Lane S, round 6's third batch (mirror.c mirror_sax_frames, m12-sax-soma.md 16.7): the SA-X Fusion draws
         * itself (gSaXData.screenFlag 2: the Omega's cutscene, its transformation after the mirror) has its frames and
         * colours copied as Fusion's TransferSamusGraphics copies them after Samus's */
        extern volatile u8 sa_gSaXData[];
        if (sa_gSaXData[0] == 2) {
            extern void mirror_sax_frames(u32 update_palette);
            mirror_sax_frames((u32)update_palette);
        }
    }
    if (panel_on()) {           /* m8 43: the elevator's floor panel */
        unsigned nt = GI_AC_TOP_LEN > PANEL_BYTES ? PANEL_BYTES : GI_AC_TOP_LEN;
        unsigned nb = GI_AC_BOT_LEN > PANEL_BYTES ? PANEL_BYTES : GI_AC_BOT_LEN;
        for (w = 0; w < nt / 4; w++)
            VRAM_OBJ[(0x40 + PANEL_TILE_SHIFT) * 8 + w] = GI_AC_TOP[w];
        for (w = 0; w < nb / 4; w++)
            VRAM_OBJ[(0x60 + PANEL_TILE_SHIFT) * 8 + w] = GI_AC_BOT[w];
    }
    if (update_palette || SA_MUTATE == 1) {
        unsigned len = sa_gSamusPaletteLength / 2;
        if (len > 48)
            len = 48;
        for (i = 0; i < len; i++)
            PAL_OBJ[i] = sa_gSamusPalette[i];
    }
}

/* One colour (BGR555) moved toward `to` by k/32. */
static u16 blend(u16 c, u16 to, unsigned k)
{
    unsigned out = 0, sh;
    for (sh = 0; sh < 15; sh += 5) {
        int a = (c >> sh) & 31, b = (to >> sh) & 31;
        out |= (unsigned)(a + (b - a) * (int)k / 32) << sh;
    }
    return (u16)out;
}

/* SamusUpdateGraphics replacement (pointer-table word +0x10). Fusion's routine always runs: it picks Samus's frame
 * pointers (unused while he is drawn) and her palette, and in the dying pose counts to game mode 8. With the flag set
 * his palette then replaces hers in gSamusPalette, with Fusion's own effects re-stated for him (mf SamusUpdatePalette):
 * the invincibility flash on frames where (gFrameCounter8Bit & 3) <= 1, a frozen tint, and the dying fade to white
 * over the counter's 60 frames. Row 1 holds the palette of the weapon in his hands (lane W). Colours of the effects are ours (ASSUMED look). */
extern void soma_resolve(void);
/* soma-life (life.c): the dying sequence's stage and palette row (gSamusAnimationInfo +0, +2), the hazard flash. */
extern volatile u8 sa_gSamusAnimationInfo[];
#define LIFE_STAGE (sa_gSamusAnimationInfo[0])
#define LIFE_PALROW (sa_gSamusAnimationInfo[2])
#define LIFE_HAZFLASH (*(volatile u8 *)0x0300618F)
#define LIFE_DIE_T (*(volatile u8 *)0x030061A9)    /* struct Life +0x29: frames of the dying pose drawn */

void soma_update_graphics(void)
{
    unsigned i, pose = sa_gSamusData[1], k = 0;
    u16 to = 0x7FFF;
#ifdef SOMA_PROF                    /* round 5, lane B, test images only: the line SamusUpdateGraphics begins on */
    ((volatile u8 *)0x03006D70)[3] = (u8)*(volatile u16 *)0x04000006;
#endif
    sa_SamusUpdateGraphics();
    soma_resolve();             /* hero.c: the first room load of a start-up decides the hero before any drawing */
    if (!S_ON)
        return;
    if (pose == SPOSE_DYING) {
        /* soma-life: his own colours while he falls and lies (Fusion's screen is black, then white); the fade to
         * white only in the sequence's last stage, where Fusion's counter runs to game mode 8 (mf SamusUpdateGraphics:
         * currentPaletteRow > 4). Before, the same counter's first use (the half second of stage 0) whitened him and
         * then snapped back. */
        k = 0;
        if (LIFE_STAGE >= 2 && LIFE_PALROW > 4)
            k = COUNTER >= 60 ? 32 : (COUNTER * 32) / 60;
    } else if (LIFE_HAZFLASH) {
        k = 20;                 /* soma-life: the room's own damage ticks (Fusion flashes Samus the same way) */
    } else if (pose == SPOSE_FROZEN || pose == SPOSE_FROZEN_AND_FALLING) {
        to = 0x7F94;          /* pale ice blue */
        k = 18;
    } else if (INVINC && (sa_gFrameCounter8Bit & 3) <= 1
               && !(*(volatile u8 *)0x03006DD8 && INVINC <= 9)) {  /* Lane O5 (soma.c struct Body +4): not while the
                                                                    * timer is a body soul's no-damage count (Aria's
                                                                    * shows no blink, measured) */
        k = 20;
    }
    const u16 *bp = soul_body_palette();    /* lane O2 (51.2): the demon's colours in the rush souls' pose */
    {
        const u16 *wp = sw_palette();   /* lane W: row 1 holds the colours of the weapon in his hands */
        /* Lane C, round 6 (charge.c soma_chg_glow, m13-charged-swing.md): a full charge's glow on his body's and his
         * weapon's rows, at Fusion's steps and times, when no other effect has the frame (hers gives way the same) */
        extern u32 soma_chg_glow(u16 *to);
        u16 gto = 0;
        u32 g = k ? 0 : soma_chg_glow(&gto), kb = k ? k : g;
        u16 tb = k ? to : gto;
        for (i = 0; i < 16; i++) {
            sa_gSamusPalette[i] = kb ? blend(bp[i], tb, kb) : bp[i];
            sa_gSamusPalette[16 + i] = kb ? blend(wp[i], tb, kb) : wp[i];
        }
        sa_gSamusPalette[16] = wp[0];
    }
    sa_gSamusPalette[0] = bp[0];
    sa_gSamusPaletteLength = 64;
    extern u32 mirror_soul_out(void);   /* lane S (mirror.c): the SA-X's Soma's soul, the same soul he wears */
    extern const unsigned short *cd_row2(void);   /* lane O2 (blues.c, m8-soma-souls.md 51.1): a companion in row 2 */
    if (sc_spear_active() || (*(volatile u8 *)0x03006C43 && mirror_soul_out()) || cd_row2()) {  /* the thrown soul's
                                                                                     * colours in OBJ row 2 while one
                                                                                     * is out (Mh +3: the mirror's) */
        const u16 *sp = sc_soul_palette();
        for (i = 1; i < 16; i++)
            sa_gSamusPalette[32 + i] = k ? blend(sp[i], to, k) : sp[i];
        sa_gSamusPalette[32] = sp[0];
        sa_gSamusPaletteLength = 96;
        if (!X_ROW2_BORROWED)
            soma_x_row2(1);     /* lane X, round 3 (m8-soma-x.md 2): Fusion's row 2 kept on the first frame */
    } else if (X_ROW2_BORROWED) {
        soma_x_row2(0);         /* lane X: given back the first frame nothing borrows it (the red X's colours) */
    }
}

/* lane W: the blade's table of stage 4 (the Knife's six OAM entries, measured) is replaced by Aria's own data for
 * every weapon (weapons.c sw_draw, docs/design/m8-soma-weapons.md), drawn before his body as Aria draws it. */

#ifdef SOMA_PROF                    /* round 4, test images only (soma.c's SOMA_PROF): the drawing's scanlines */
void sa_hero_draw_inner(void);
void sa_hero_draw(void)
{
    unsigned v0 = *(volatile u16 *)0x04000006, n;
    ((volatile u8 *)0x03006D70)[4] = (u8)v0;  /* round 5, lane B: the line SamusDraw begins on */
    sa_hero_draw_inner();
    n = (*(volatile u16 *)0x04000006 + 228 - v0) % 228;
    ((volatile u8 *)0x030067F0)[6] = (u8)n;
    if (n > ((volatile u8 *)0x030067F0)[7])
        ((volatile u8 *)0x030067F0)[7] = (u8)n;
}
#define sa_hero_draw sa_hero_draw_inner
#endif
void sa_hero_draw(void)
{
    unsigned slot, prio, p, need, lv;
    if (!S_ON) {
#if defined(SOMA_PICKUPS) && AOF_ONE_POOL
        { extern void soma_pk_draw_her(void); soma_pk_draw_her(); }  /* lane D (pickups.c): a canister, its break */
#endif
        sa_SamusDraw_orig();            /* soma-fix: flag clear, Samus is drawn by Fusion's own routine */
        return;
    }
    /* soma-fix: Fusion's own OAM rules (mf SamusDraw): while dying, slot 0 and priority 0 (the sequence draws the body
     * alone over a black screen and does not reset the slot counter, so starting anywhere else leaves a trail of
     * copies); otherwise priority 1 over the backgrounds or 2, and the slot clamped to 106. */
    slot = sa_gNextOamSlot;
    prio = sa_gSamusOnTopOfBackgrounds ? 1 : 2;
    if (POSE == SPOSE_DYING) {
        slot = 0;
        prio = 0;
    }
    if (slot > 106)
        slot = 106;
    {
    int x = (XPOS >> 2) - (sa_gBg1XPosition >> 2) - 32;
    int y = (YPOS >> 2) - (sa_gBg1YPosition >> 2) + 2 - 64 + SOMA_FEET_DROP - ladder_lift();
    unsigned left = (DIR & 0x20) != 0, hflip = left ? 1u << 12 : 0;
    /* soma-life: Aria shows its death animation at half speed (measured in the castle: each frame of list entry 51
     * stays twice its listed duration, tools/spikes/soma-life/aria_measure.py), so in the dying pose the animation
     * steps every second frame. Integration: the frames of the dying pose are counted in life.c's own byte
     * (LIFE_DIE_T); soma-life counted them in A.pad, which soma-combat made the "one frame after a one-shot's last
     * entry" mark of anim_done (set by step, cleared by play). */
    /* Independent verification of stage 4: outside play (a door transition: sub-modes 3, 0 and 1) Fusion keeps Samus
     * on the frame she had (measured on the demo image: one frame for the 79 frames of a transition); his animation ran
     * on, so he walked on the spot at every door. His frame is kept the same way. The dying sequence has its own
     * sub-mode and its own clock (LIFE_DIE_T). */
    /* m8-soma-engine-r3 8: the LEVEL UP sign's clock (combat.c); while the game stands still for it his frame is kept,
     * as Aria keeps his entity still */
    lv = *(volatile u8 *)0x0300648A ? sc_lv_frame() : 0;  /* (combat.c struct Lv +0: tested here, no call on an
                                                             * ordinary frame: the lag-sensitive swing, r3 2.7) */
#ifndef SOMA_MUT_DOOR_ANIM                  /* the soma-carried check's deliberate breakage: the animation runs on */
    if (!lv && (POSE == SPOSE_DYING || sa_gSubGameMode1 == 2))
#else
    if (!lv)
#endif
    /* Lane S, round 6's third batch (mirror.c struct Mx +1, m12-sax-soma.md 16.5): nothing of his animation on a frame
     * his time skips (the SA-X's Soma's Chronomage) */
    if (!*(volatile u8 *)0x03006FC1 || POSE == SPOSE_DYING)
    {
        choose();
        if (POSE != SPOSE_DYING) {
            LIFE_DIE_T = 0;
            step();
        } else if ((LIFE_DIE_T++ & 1) == 0) {
            step();
        }
    }
    A.drawn++;
    /* soma-fix: OAM rule. Fusion's OAM buffer has 128 entries; he needs 2 (and the weapon's, up to 8). Nothing is written
     * past entry 127: without room for his body he is not drawn this frame, without room for the weapon it is left out.
     * soma-fix: no blink; the invincibility flash is in his palette (soma_update_graphics), as Fusion does it. */
#ifdef SOMA_PICKUPS
    {   /* lane P, round 3 (P7, m8-soma-pickups.md 16): a broken canister's puffs and souls, in front of him */
        extern unsigned soma_pk_draw(unsigned slot, unsigned prio);
        if (POSE != SPOSE_DYING)
            slot = soma_pk_draw(slot, prio);
    }
#endif
#ifndef SOMA_MUT_NO_SPLASH          /* the soma-water check's breakage: no splash drawn, as before round 5 */
    if (POSE != SPOSE_DYING) {
        /* Round 5 (the lead, 2026-11-20: "Water has no splash animation"; m8-soma-engine-r5.md 12). The station's
         * splash is Fusion's own environmental effect: SamusUpdateEnvironmentEffect (Fusion's graphics update, which
         * still runs for him) starts effect 5 when the body's mid-air pose crosses a water surface (6: walking in or
         * out) and plays its sound, and SamusDraw, which this file replaces, draws it (measured: the effect and its
         * frames run for him as for Samus, tools/spikes/soma-mode/splash.py; nothing was drawn). Its entries are
         * copied here as SamusDraw copies them (mf samus.c, read): each OAM frame's parts at the effect's place, 2 px
         * lower, at his priority, before his body. Their tiles and palette row (3) are Fusion's common ones. Only the
         * water's two kinds: the other effects are hers (the dust of her run, her breathing bubbles, her lava). */
        unsigned i;
        for (i = 0; i < 2; i++) {
            volatile unsigned char *e = (volatile unsigned char *)0x030012F0 + 16 * i;   /* gSamusEnvironmentalEffects */
            const unsigned short *src;
            unsigned n, k;
            int ex, ey;
            if (e[0] != 5 && e[0] != 6)
                continue;
            src = *(const unsigned short *volatile *)(e + 12);
            n = src[0] & 0xFF;
            if (slot + n + 2 > 128)
                break;
            ex = (*(volatile unsigned short *)(e + 8) >> 2) - (sa_gBg1XPosition >> 2);
            ey = (*(volatile unsigned short *)(e + 10) >> 2) - (sa_gBg1YPosition >> 2) + 2;
            for (k = 0; k < n; k++, slot++) {
                unsigned a0 = src[1 + 3 * k], a1 = src[2 + 3 * k], a2 = src[3 + 3 * k];
                u16 *o = sa_gOamData + 4 * slot;
                o[0] = (u16)((a0 & 0xFF00) | ((a0 + ey) & 0xFF));
                o[1] = (u16)((a1 & 0xFE00) | ((a1 + ex) & 0x1FF));
                o[2] = (u16)((a2 & ~0x0C00u) | prio << 10);
            }
        }
    }
#endif
    need = 2;
    if (slot + need > 128)
        return;
    if (lv && slot + need + 2 <= 128)
        slot = sc_lv_draw(slot, x, y, prio);    /* m8-soma-engine-r3 8: the LEVEL UP sign, in front of all of his */
    if (POSE != SPOSE_DYING) {
        extern unsigned soma_efx_draw(unsigned slot, unsigned prio);
        slot = soma_efx_draw(slot, prio);       /* m8-soma-mode.md 63 (elemfx.c): the element hit graphics */
    }
    {
        extern unsigned soma_bonk_draw(unsigned slot, unsigned prio);
        slot = soma_bonk_draw(slot, prio);      /* round 5 (bonk.c): the Hippogryph's bonk pieces */
    }
    if (POSE != SPOSE_DYING && slot + need + 2 <= 128)
        slot = sc_draw_front(slot, x, y, left, prio);  /* m8 35: the Giant Ghost, in front of him as in Aria */
    if (panel_on()) {
        /* m8 43: the elevator's panel, before his body as SamusDraw puts her arm-cannon part of this pose: its entries
         * at her position (mf SamusDraw: x, y in pixels from the backgrounds' scroll, y + 2), its tiles moved */
        const u16 *src = GI_AC_OAM;
        unsigned n = src[0] & 0xFF, k;
        int px = (XPOS >> 2) - (sa_gBg1XPosition >> 2), py = (YPOS >> 2) - (sa_gBg1YPosition >> 2) + 2;
        for (k = 0; k < n && slot + need + 1 <= 128; k++, src += 3) {
            u16 *o = sa_gOamData + 4 * slot;
            u16 t = src[3];
            o[0] = (u16)((src[1] & 0xFF00) | ((src[1] + py) & 0xFF));
            o[1] = (u16)((src[2] & 0xFE00) | ((src[2] + px) & 0x1FF));
            o[2] = (u16)((t & 0xF000) | (prio << 10) | ((t & 0x3FF) + PANEL_TILE_SHIFT));
            slot++;
        }
    }
    if (POSE != SPOSE_DYING)
        slot = sw_draw(slot, x, y, left, prio);     /* lane W: the weapon, in front of him (after lane E's ghost and panel) (it leaves room for him) */
    for (p = 0; p < 2; p++) {
        u16 *o = sa_gOamData + 4 * (slot + p);
        o[0] = ((y + 32 * p) & 0xFF) | (1u << 14);
        o[1] = (x & 0x1FF) | hflip | (3u << 14);
        o[2] = (8 * p) | (prio << 10);
    }
    slot += 2;
#ifndef SOMA_MUT_OLD_MOVES
    if (MV_TRAIL && POSE != SPOSE_DYING) {
        /* m5: Aria's afterimages of the back-dash and the Hippogryph: copies of his body as it is now, at places he
         * stood earlier in the move. Measured in vanilla Aria (tools/spikes/backdash/moves.py, OAM): from the first
         * frame he moves, one copy on even frames and two on odd ones, d and d + 2 frames back, d = 6 - frame / 4
         * down to 0, places before the first moving frame being that frame's. A rule fitted to the measurement
         * (INFERRED; within a frame of Aria's copies), not Aria's code. */
        unsigned r = MV_TFRAME, k, n, dl, j, v = MV_TRAIL == 2;
        /* The Hippogryph (v): the station moves him vertically on the press frame itself (soma.c's vertical order),
         * Aria from the next, so his history is kept from the press frame and a copy is placed at the distance he
         * covered between frames r - 1 - d and r - 1, the distance Aria's copy shows. */
        if (r == (v ? 0u : 1u)) {
            for (k = 0; k < 12; k++) {
                MVH(k, 0) = XPOS;
                MVH(k, 1) = YPOS;
            }
        } else if (r >= 1) {
            MVH(r % 12, 0) = XPOS;
            MVH(r % 12, 1) = YPOS;
        }
        if (r >= 1) {
            for (n = 0; n < ((r & 1) ? 2u : 1u) && slot + 2 <= 128; n++) {
                int hy;
                dl = (r / 4 >= 6 ? 0 : 6 - r / 4) + 2 * n;
                j = r > dl ? r - dl : 1;
                if (v) {
                    unsigned jj = r - 1 > dl ? r - 1 - dl : 0;
                    hy = (int)YPOS + ((int)MVH(jj % 12, 1) - (int)MVH((r - 1) % 12, 1));
                } else {
                    hy = MVH(j % 12, 1);
                }
                {
                    int cx = (MVH(j % 12, 0) >> 2) - (sa_gBg1XPosition >> 2) - 32;
                    int cy = (hy >> 2) - (sa_gBg1YPosition >> 2) + 2 - 64 + SOMA_FEET_DROP;
                    for (p = 0; p < 2; p++) {
                        u16 *o = sa_gOamData + 4 * (slot + p);
                        o[0] = ((cy + 32 * p) & 0xFF) | (1u << 14);
                        o[1] = (cx & 0x1FF) | hflip | (3u << 14);
                        o[2] = (8 * p) | (prio << 10);
                    }
                    slot += 2;
                }
            }
        }
        if (r < 255)
            MV_TFRAME = (u8)(r + 1);
    }
#endif
    if (POSE != SPOSE_DYING)
        slot = sc_draw(slot, prio);     /* stage 4: the thrown souls */
    if (POSE != SPOSE_DYING && *(volatile u8 *)0x03006C41) {    /* (mirror.c Mh +1: the mirror on) */
        extern u32 mirror_draw(u32 slot, u32 prio);
        slot = mirror_draw(slot, prio); /* lane S (mirror.c, m12-sax-soma.md): the SA-X's Soma, behind him */
    }
    if (POSE == SPOSE_DYING) {
        /* The sequence does not clear the entries the HUD and the last ordinary frame left after his (Samus's own
         * dying frames cover them with more parts than his two): hide entries up to 7. */
        for (p = slot; p < 8; p++)
            sa_gOamData[4 * p] = 0x200;
    }
    sa_gNextOamSlot = slot;
    }
}
