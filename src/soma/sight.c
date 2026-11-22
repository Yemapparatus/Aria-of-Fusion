/* Soma unit, round 6 lane O (docs/design/m8-soma-souls.md 41): what the station's enemies see while some red souls are
 * out, and Killer Mantle's list. The lead, 2026-11-20 (00-lead-directives.md, "round 6's questions answered"):
 *   "Waiter Skeleton and Killer Doil should attract all enemies that aggro towards Soma, as well as X-Parasites. No
 *    bosses affected"; "Nemesis, as in Aria, enemies can't see Soma, they can still hit him"; "Chronomage: Chosen
 *    sprites don't run, add negative palettes and held music"; "Killer Mantle: One-shot kill on: Gold Space Pirates,
 *    Kagos, Rippers, Namihe, Fune, Gerubus, Powamp ... Regular damage on other enemies and bosses".
 *
 * The hook (sight_orig.s, patches "soma-ai-sec" and "soma-ai-pri"): Fusion's SpriteUpdate calls each sprite's AI
 * between SpriteUtilSamusAndSpriteCollision (her touch with every sprite, once, before the loop) and
 * SpriteUtilSamusStandingOnSprite (after the AI); both calls go through soma_ai_call while struct Sight +0 is not 0.
 * For a chosen sprite (CHOSEN below) the AI runs with another place written in gSamusData's x and y for its call only
 * and the real place put back after it, so every read of her place in it (the shared sprite_util.c helpers and the
 * direct reads of gSamusData.x/yPosition in 48 AI files, 40.2) sees that place, and her touch and standing (outside
 * the call) keep his: a sprite still hurts him where he is. No AI of the chosen set writes her place (mf: only pads,
 * the gunship and the bosses Nettori, Omega Metroid, Ridley, Yakuza, Zazabi do; read by search), so putting it back is
 * safe.
 *  - The dish (Waiter Skeleton: the thrower's variant 1, reds.c th_step) and the Killer Doll (reds.c kd_step) while out:
 *    the dish's or the doll's place, its feet (SG_DRAW).
 *  - Nemesis while out (reds.c nem_step; SG_HIDE). Aria (SkillNemesisUse, read; measured with
 *    tools/spikes/soma-souls/nemesis_aria.py): the enemies' target is none, an enemy that had not seen him stays idle
 *    (the room's Minotaur stayed in its state 0 for 330 frames 34 px from him; without it, it walked over and hit him
 *    for 51). Fusion's detection helpers test her place against ranges, so the sprite's own place would put "her" in
 *    every range (the opposite); a place far below the sprite, at its own x, is out of every range (VERIFIED read:
 *    SpriteUtilCheckSamusNear* test the y range first or both ranges) and gives a chaser no way across (its x). The
 *    X parasites, which fly to her whatever the range (x_parasite_util.c), get their own place: they hover, as
 *    Aria's chasers stop (their speed toward their own place is 0, read). **Reading** for both.
 *  - Chronomage's stop (reds.c chr_step, its 300 frames; SG_STOP): a chosen sprite's AI is not run and its animation
 *    does not advance (its counter put back by one: SpriteUpdateAnimation adds one after the AI), as Aria's stopped
 *    enemies skip their whole update; its stun flash still counts down (before the AI) and his attacks still meet it.
 *    Fusion's music is held from the stop's start to its end (SG_STOP) and the palettes are their negative while the
 *    clock is out (SG_NEG), each by Fusion's own code (below).
 * Never redirected or stopped: a sprite whose touch with him Fusion found this frame (SPRITE_STATUS_SAMUS_COLLIDING:
 * an X he absorbs, a grab), one dying, spawning from or turning into an X (poses 0x57-0x5B) and an X being absorbed
 * (0x5E), so that a kill, an X's birth and its absorption go on as Fusion's; and anything while he is not the hero.
 * The souls of another owner (lane S's mirror) set nothing (reds.c tests OWN).
 *
 * State: struct Sight at IWRAM 0x03006EA0-0x03006EBF (lane O's round-6 range 0x03006EA0-0x03006EDF, the coordinating
 * session's r6-ram.md; 0x03006EC0-0x03006EDF unused). Fusion's start-up clears it. No OBJ tile or palette row of his. */
#include "numbers.h"

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned u32;
typedef signed short s16;
typedef int s32;

struct Sight {              /* at 0x03006EA0 */
    u8 mode;                /* +00 this frame's bits (SG_*): the stub tests this byte */
    u8 next;                /* +01 the bits the souls set during this frame's step (sight_soul) */
    u16 x, y;               /* +02 +04 the draw place: Fusion sub-pixels, his feet's convention */
    u8 neg;                 /* +06 1 while the palettes are their negative */
    u8 held;                /* +07 1 while the music is held */
    u16 drawn;              /* +08 AI calls run with the draw place */
    u16 hidden;             /* +0A AI calls run with his place hidden */
    u16 stopped;            /* +0C AI calls not run */
    u8 area, room;          /* +0E +0F where the negative began (a room change ends it: the new room's colours) */
    u16 nx, ny;             /* +10 +12 the draw place set during this frame's step */
    u16 kills;              /* +14 sprites Killer Mantle killed at once */
    u8 negs, holds;         /* +16 negatives begun, music holds begun */
    u8 lastId;              /* +18 the last sprite id redirected or stopped (primary; a secondary's primary) */
    u8 lastKill;            /* +19 the last sprite id Killer Mantle killed */
    u8 musBits;             /* +1A the held music's group (bit 3) and bit 1 of its TrackData +0x1E before the hold */
    u8 pad[5];              /* +1B to +1F */
};
#define SG (*(volatile struct Sight *)0x03006EA0)
#define SG_DRAW 1
#define SG_HIDE 2
#define SG_STOP 4
#define SG_NEG 8

#define SOMA_ON (*(volatile u8 *)0x03006000)
#define SAMUS_X (*(volatile u16 *)((volatile u8 *)&sa_gSamusData + 0x16))   /* mf struct SamusData xPosition */
#define SAMUS_Y (*(volatile u16 *)((volatile u8 *)&sa_gSamusData + 0x18))
#define CUR_AREA (*(volatile u8 *)0x0300002C)       /* mf gCurrentArea, gCurrentRoom */
#define CUR_ROOM (*(volatile u8 *)0x0300002D)
#define ST_SAMUS_COLLIDING 0x800                    /* mf SPRITE_STATUS_SAMUS_COLLIDING */
#define SP_SECONDARY 0x80                           /* mf SP_SECONDARY_SPRITE (properties, +0x34) */
#define HIDE_BELOW 0x2000                           /* 128 blocks below the sprite: out of every range */
#define PAL_BG ((volatile u16 *)0x05000000)
#define PAL_OBJ ((volatile u16 *)0x05000200)
#define CF_STATUS (*(volatile u8 *)((volatile u8 *)&sa_gColorFading + 4))  /* mf struct ColorFading +4 status */

extern volatile u8 sa_gSamusData[];
extern volatile u8 sa_gCurrentSprite[];
extern volatile u8 sa_gSpriteData[];
extern volatile u8 sa_gColorFading[];
extern volatile u16 sa_gBackgroundPalette1[], sa_gObjectPalette1[], sa_gBackgroundPalette3[], sa_gObjectPalette3[];
extern const u32 sa_f_sMusicTrackDataRom[];
extern volatile u8 sa_gMusicInfo[];
extern void sa_f_MusicHold(u32 interrupting);       /* mf unk_3190 */
extern void sa_f_MusicContinue(u32 interrupting);   /* mf unk_3338 */

/* The chosen sprites (mf enum PrimarySpriteId; a secondary sprite counts as its primary): every enemy, the X parasites
 * that fly at her (X_PARASITE 0x38, the room's 0x34 and 0x36, BLUE_X 0x74); no boss (Arachnus, Zazabi, Serris, Yakuza,
 * Nettori, Nightmare, Ridley, B.O.X., the Core-X, the stabilizers, the SA-X, the Omega Metroid), no X that forms a boss
 * or an event's Zebesian (0x32, 0x40, 0xB9), no pad, item, platform, spawner, hazard, animal or event sprite, no
 * Geron (they stand still: nothing to draw, stop or hide). Listed by id:
 *   0x12 Hornoad, 0x13 Halzyn, 0x14 Zebesian (wall), 0x18 Moto, 0x1B Yameba, 0x22 Kago, 0x26 Samus eater bud, 0x27
 *   Samus eater, 0x31 Zeela, 0x33 Skree, 0x34 X (in room), 0x36 X (in room, proximity), 0x37 Zombie, 0x38 X, 0x39
 *   Geemer, 0x3B Waver, 0x3C Sciser, 0x3D Sidehopper, 0x3E Dessgeega, 0x5A Zoro, 0x5B-0x5D Kihunter (flying, ground,
 *   hive), 0x5E Reo, 0x60 Namihe, 0x61 Fune, 0x63 blue Zoro, 0x64 Geruta, 0x6A-0x6B Skultera, 0x6C Sova, 0x6D Yard,
 *   0x6E Evir, 0x6F Bull, 0x70 Memu, 0x71 Gerubus, 0x72 Choot, 0x73 Zebesian (ground), 0x74 blue X, 0x76 Hornoad
 *   (quarantine bay), 0x88 Ripper, 0x89 Zoro cocoon, 0x8B gold Sciser, 0x8F-0x9E the Gadoras, 0xA2 gold Zebesian, 0xA3
 *   red Zeela, 0xA4 Owtch, 0xA5 Geega, 0xA8 Genesis, 0xA9 Puyo, 0xAD-0xAE the mimics, 0xB3 Zebesian (aqua), 0xB5
 *   Skultera, 0xBA Metroid, 0xBD Powamp, 0xBE Zozoro.
 * Lane PT (the lead, 2026-11-21: "Space Pirates still don't freeze during Chronomage, including their lasers";
 * m8-soma-souls.md 43.1): 0xB4 Zebesian (pre-aqua), the walking, shooting Space Pirates of Sector 5 rooms 45 and 46 (mf
 * PSPRITE_ZEBESIAN_PRE_AQUA: the ground Zebesian's own AI, zebesian_ground.c), and 0xB9, the X one of them turns into
 * when killed (mf PSPRITE_X_PARASITE_AQUA_ZEBESIAN: the X parasites' AI, absorbed by her touch as any X), were left
 * out; measured in room 46 with the stop on: three of them changed pose and their beams flew 10 sub-pixels a frame
 * (VERIFIED, tools/spikes/pt-notes/survey.py engage). 74 ids. */
static const u32 CHOSEN[8] = {                      /* bit id of word id / 32: the 74 ids above */
#ifndef SIGHT_MUT_NO_PRE_AQUA   /* the soma-pt check's breakage: Sector 5's pirates and their X left out, as before */
    0x091C0000, 0x7BDA00C4, 0x7C000000, 0x005FFC1B, 0x7FFF8B00, 0x6638633C, 0x00000000, 0x00000000,
#else
    0x091C0000, 0x7BDA00C4, 0x7C000000, 0x005FFC1B, 0x7FFF8B00, 0x6428633C, 0x00000000, 0x00000000,
#endif
};
#define X_FLIES(id) ((id) == 0x38 || (id) == 0x34 || (id) == 0x36 || (id) == 0x74 || (id) == 0xB9)

/* Killer Mantle's list (the lead's names, mf ids): Gold Space Pirates (GOLD_ZEBESIAN 0xA2), Kagos (KAGO 0x22), Rippers
 * (RIPPER 0x88), Namihe (NAHIME 0x60), Fune (FUNE 0x61), Gerubus (GERUBOSS 0x71), Powamps (POWAMP 0xBD). Primary
 * sprites only: a Kago's insects and a Fune's or Namihe's shots are not on the list. */
static const u8 MANTLE_IDS[] = {0xA2, 0x22, 0x88, 0x60, 0x61, 0x71, 0xBD};

static u32 in_list(const u8 *l, u32 n, u32 id)
{
    u32 i;
    for (i = 0; i < n; i++)
        if (l[i] == id)
            return 1;
    return 0;
}

/* A soul's bit for this frame (reds.c, from a slot's step; not for another owner's). x, y: world pixels (SG_DRAW: the
 * place the chosen sprites see as hers, its feet). */
void sight_soul(u32 bit, s32 x, s32 y)
{
    SG.next = (u8)(SG.next | bit);
    if (bit & SG_DRAW) {
        SG.nx = (u16)(x << 2);
        SG.ny = (u16)(y << 2);
    }
}

/* Fusion's music held or let go on (mf DecreaseMusicVolume's unk_3190 and ResetMusicVolume's unk_3338, which hold and
 * let go on the groups of mask 0x4D: the music and groups 2, 3 and 6; read). Groups 2, 3 and 6 carry his own sounds and
 * the clock's tick (sound.c), so they are marked busy around the call (their TrackData +0x1C, occupied: the routine
 * passes a busy group by) and only the music holds. The routine takes the music's TrackData from group 1 when
 * gMusicInfo +0x20 is 0, else from group 0, and holds it only while its +0x1E has bit 1 (read). Measured in room 21:
 * the music on group 0, gMusicInfo +0x20 0 (so the call alone held nothing). So for the call the byte is made to name
 * the group that plays (flags bit 1) and bit 1 is set on it; both are put back as they were (bit 1 after the music
 * goes on, which unk_3338 sets). */
#define MUS_TRACK(g) ((volatile u8 *)sa_f_sMusicTrackDataRom[(g) * 3])
#define MUS_INFO20 (*(volatile u8 *)((volatile u8 *)&sa_gMusicInfo + 0x20))
static void music_hold(u32 on)
{
    static const u8 g[3] = {2, 3, 6};
    u8 keep[3], k20 = MUS_INFO20;
    u32 i, grp;
    volatile u8 *m;
    if (on) {
        grp = (MUS_TRACK(0)[0] & 2) ? 0 : 1;
        m = MUS_TRACK(grp);
        SG.musBits = (u8)((m[0x1E] & 2) | grp << 3);
        m[0x1E] |= 2;
    } else {
        grp = SG.musBits >> 3 & 1;
        m = MUS_TRACK(grp);
    }
    for (i = 0; i < 3; i++) {
        keep[i] = MUS_TRACK(g[i])[0x1C];
        MUS_TRACK(g[i])[0x1C] = 1;
    }
    MUS_INFO20 = (u8)(grp == 0);
    if (on)
        sa_f_MusicHold(0);
    else
        sa_f_MusicContinue(0);
    MUS_INFO20 = k20;
    for (i = 0; i < 3; i++)
        MUS_TRACK(g[i])[0x1C] = keep[i];
    if (!on)
        m[0x1E] = (u8)((m[0x1E] & ~2u) | (SG.musBits & 2));
}

/* The palettes' negative (each colour's 5-bit channels 31 - c: c ^ 0x7FFF), through Fusion's own faded-palette path
 * (mf ColorEffectCheckTransferFadedPalette_SkipSamus, each V-blank: EWRAM palette 1 to the hardware when gColorFading
 * status asks, OBJ rows 2-15 only). The colours as they were are kept in Fusion's palette 3 (mf gBackgroundPalette3,
 * gObjectPalette3: ASSUMED unused while he plays, only special fades read it) and put back at the end, in the same
 * room. Every BG row; OBJ rows 4, 5 and 7-15 (rows 0-2 are his and his souls', 3 and 6 the HUD's and minimap's, which
 * Fusion's own fades keep too). Aria fades in over 16 frames and out over 32 (SkillChronomageUse's gEwramData + 0x12FE4,
 * read); the station's negative is whole from the clock's first frame to its last (**a Reading**: a fade would cost a
 * frame's time for each of its steps). */
#define NEG_OBJ_ROWS 0xFFB0u                        /* bits of the OBJ rows made negative */
static void negative(u32 on)
{
    u32 i;
#ifdef SIGHT_MUT_NO_NEG         /* the soma-sight check's breakage: no negative */
    return;
#endif
    if (on) {
        for (i = 0; i < 256; i++) {
            u16 b = PAL_BG[i], o = PAL_OBJ[i];
            sa_gBackgroundPalette3[i] = b;
            sa_gObjectPalette3[i] = o;
            sa_gBackgroundPalette1[i] = (u16)(b ^ 0x7FFF);
            sa_gObjectPalette1[i] = (NEG_OBJ_ROWS >> (i >> 4) & 1) ? (u16)(o ^ 0x7FFF) : o;
        }
        SG.area = CUR_AREA;
        SG.room = CUR_ROOM;
        SG.negs++;
    } else {
        if (SG.area != CUR_AREA || SG.room != CUR_ROOM)
            return;                                 /* another room: its own colours were loaded */
        for (i = 0; i < 256; i++) {
            sa_gBackgroundPalette1[i] = sa_gBackgroundPalette3[i];
            sa_gObjectPalette1[i] = (NEG_OBJ_ROWS >> (i >> 4) & 1) ? sa_gObjectPalette3[i] : PAL_OBJ[i];
        }
    }
    CF_STATUS = (u8)(CF_STATUS | 3);                /* COLOR_FADING_STATUS_ON_BG | _ON_OBJ */
}

/* The end of combat.c sc_souls_step, each frame of his update, when a bit is or was set: this frame's bits take effect
 * (Fusion's SpriteUpdate runs after his update in the frame, mf in_game.c) and the music and palettes follow. */
void sight_update(void)
{
    u32 m = SG.next;
    SG.next = 0;
#ifdef SIGHT_MUT_OFF            /* the soma-sight check's breakage: nothing is drawn, hidden or stopped */
    m &= SG_NEG;
#endif
    if (m & SG_DRAW) {
        SG.x = SG.nx;
        SG.y = SG.ny;
    }
    SG.mode = (u8)(m & (SG_DRAW | SG_HIDE | SG_STOP));
#ifndef SIGHT_MUT_NO_HOLD       /* the soma-sight check's breakage: the music is not held */
    if ((m & SG_STOP) && !SG.held) {
        music_hold(1);
        SG.held = 1;
        SG.holds++;
    } else if (!(m & SG_STOP) && SG.held) {
        music_hold(0);
        SG.held = 0;
    }
#endif
    if ((m & SG_NEG) && !SG.neg) {
        negative(1);
        SG.neg = 1;
    } else if (!(m & SG_NEG) && SG.neg) {
        negative(0);
        SG.neg = 0;
    }
}

/* sight_orig.s ai_call, while struct Sight +0 is not 0: the AI of the sprite in gCurrentSprite. While he is not the
 * hero (a swap to Samus while a soul of his was out) nothing is drawn, hidden or stopped, and the held music and the
 * negative are let go at once (sight_update runs in his update only). */
void soma_ai_call(void (*ai)(void))
{
    volatile u8 *s = sa_gCurrentSprite;
    u32 m = SG.mode, id = s[0x1D], pose = s[0x24], prim = 1;
    u16 x, y;
    if (!SOMA_ON) {
        SG.next = 0;
        sight_update();                             /* (mode, the music and the colours back to none) */
        ai();
        return;
    }
    if (s[0x34] & SP_SECONDARY) {                   /* a secondary sprite: its primary's (primarySpriteRamSlot) */
        u32 p = s[0x23];
        volatile u8 *ps = sa_gSpriteData + p * 0x38;
        if (p >= 24 || !(*(volatile u16 *)ps & 1) || (ps[0x34] & SP_SECONDARY)) {
            ai();
            return;
        }
        id = ps[0x1D];
        prim = 0;
    }
#ifndef SIGHT_MUT_ALL           /* the soma-sight check's breakage: every sprite is chosen, bosses too */
    if (!(CHOSEN[id >> 5] >> (id & 31) & 1)) {
        ai();
        return;
    }
#endif
    /* Round 6's playtest batch (the lead, 2026-11-21: "Chronomage didn't fully freeze enemies, I still had some Space
     * Pirates moving, and their projectile beams didn't freeze"; m8-soma-souls.md 42.5): while time stands only a sprite
     * dying (its kill goes on) and an X he touches or absorbs run; one touching him, forming from an X (Fusion's
     * Space Pirates often do) or turning into one stands too. The redirects keep the exemptions below. */
#ifndef SIGHT_MUT_STOP_EXEMPT   /* the soma-sight check's breakage: the stop passes them by as the redirects do */
    if (m & SG_STOP) {
        u32 xp = prim && X_FLIES(id);
        if (pose == 0x57 || pose == 0x58 || (xp && ((*(volatile u16 *)s & ST_SAMUS_COLLIDING) || pose == 0x5E))) {
            ai();
            return;
        }
    } else
#endif
    if ((*(volatile u16 *)s & ST_SAMUS_COLLIDING) || (pose >= 0x57 && pose <= 0x5B) || pose == 0x5E) {
        ai();
        return;
    }
    SG.lastId = (u8)id;
    if (m & SG_STOP) {
        s[0x1C] = (u8)(s[0x1C] - 1);                /* animationDurationCounter: SpriteUpdateAnimation adds it back */
        SG.stopped++;
        return;
    }
    x = SAMUS_X;
    y = SAMUS_Y;
    if (m & SG_DRAW) {
        SAMUS_X = SG.x;
        SAMUS_Y = SG.y;
        SG.drawn++;
    } else {
        SAMUS_X = *(volatile u16 *)(s + 4);
        SAMUS_Y = (u16)(*(volatile u16 *)(s + 2) + (prim && X_FLIES(id) ? 0 : HIDE_BELOW));
        SG.hidden++;
    }
    ai();
    SAMUS_X = x;
    SAMUS_Y = y;
}

/* combat.c attack_box, Killer Mantle's hit: sprite slot i is on the lead's list (killed at once whatever its weakness). */
u32 sight_mantle_kills(u32 i)
{
    volatile u8 *s = sa_gSpriteData + i * 0x38;
#ifdef SIGHT_MUT_MANTLE_NONE    /* the soma-sight check's breakage: Killer Mantle deals its ordinary damage only */
    return 0;
#endif
    if (s[0x34] & SP_SECONDARY)
        return 0;
    return in_list(MANTLE_IDS, sizeof(MANTLE_IDS), s[0x1D]);
}

/* combat.c attack_box: a Killer Mantle kill counted (for the checks). */
void sight_mantle_counted(u32 i)
{
    SG.kills++;
    SG.lastKill = sa_gSpriteData[i * 0x38 + 0x1D];
}
