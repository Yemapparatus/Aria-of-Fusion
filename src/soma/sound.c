/* The Soma unit's sounds on the station (docs/design/m4-sound.md): Aria's own sound effects for his actions, played by
 * Fusion's sound driver from Aria's sound data where it lies in the image.
 *
 * soma.c calls soma_snd(event) at the frame of the action (a swing starts, a jump, a landing, a hit taken) and
 * soma_snd_frame() once a frame while he is the hero. Each sound is an Aria song id; its header and Aria music
 * player come from Aria's own song table (gSongTable, read at run time from the image), and it is started through
 * Fusion's own InitTrack on the track group that does the same job for Samus (she is not there: one body):
 *   Aria player 2 (his swing)            -> Fusion group 3 (her weapons); player 1 too (round 6, below)
 *   Aria players 4, 5 (jump, hit, landing) -> Fusion group 2 (her movement)
 *   Aria player 6 (his voice)            -> Fusion group 7 (Fusion's voice group)
 * Which ids: measured in vanilla Aria with Soma in the castle (m4-sound.md 4): B starts the weapon's swing sound
 * (weapon record +0x18) on player 2 at every swing and, at some swings only (2 of 12 measured), one of his attack
 * voices 402-404 on player 6; a jump starts 185 on player 4; a landing 187 on player 5; an enemy hit 179 on player 4 and, one frame later, his voice 411 on player 6; the killing hit 179 and, one
 * frame later, his voice 407.
 *
 * The header copy: an Aria header's priority byte (40-100) would lose to every Fusion sound on a priority-checked
 * group, so the 8 + 4n header bytes are copied to RAM with the priority put on Fusion's scale (128-255) and bit 7 of
 * the reverb byte cleared; voice group, tracks and samples are used where they lie. One buffer per group.
 * The track count is guarded: InitTrack zero-fills 0x50 bytes per track and never reads the group's capacity
 * (port-cross-sound.md), so a header with more tracks than the group holds is refused.
 *
 * His death: Fusion's own death runs on Samus's code (soma.c), whose pose handler (mf SamusDying) stops every sound on
 * its first frame and plays Samus's dying sound on its second, counting in gSamusData.lastWallTouchedMidAir. On that
 * second frame soma_snd_frame() moves the counter on itself, so her sound is never started, and starts his.
 *
 * RAM: IWRAM 0x030062C0-0x0300636F, beyond the unit's other state, inside the range measured free in vanilla Fusion
 * and that MARS does not allocate (soma.c header); ASSUMED free on the same evidence. Fusion's start-up clears it.
 * Integration: the sound builder had it at 0x03006180-0x0300623F, which life.c (0x03006180) and combat.c (0x03006200)
 * also took; it now follows them (the map: docs/design/m3-heroes.md). Nothing of either game is copied into this
 * file. */
#include "numbers.h"

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;

#ifndef SOMA_SND_MUTATE
#define SOMA_SND_MUTATE 0       /* check mutations only: 1 = no sound of his is started (as before this file);
                                   2 = every sound plays the header of id + 1 (a wrong table);
                                   3 = his sounds at the volume they were recorded at (m5: as before) */
#endif

#define SND            0x030062C0u
#define COPY(g)        ((u8 *)(SND + 16 * (g)))                   /* 8 groups x 16 B: up to 2 track pointers */
#define SRC(g)         (*(volatile u32 *)(SND + 0x80 + 4 * (g)))   /* the Aria header group g last got from us */
#define SND_STARTED    (*(volatile u16 *)(SND + 0xA0))
#define SND_REFUSED    (*(volatile u8 *)(SND + 0xA2))             /* bad id, no group, too many tracks */
#define SND_LOST       (*(volatile u8 *)(SND + 0xA3))             /* InitTrack's priority rule, or the track busy */
#define SND_LATER      (*(volatile u16 *)(SND + 0xA4))            /* the voice to start on the next frame, 0 none */
#define SND_LAST       (*(volatile u16 *)(SND + 0xA6))            /* the last id started */
#define SND_DEATHS     (*(volatile u8 *)(SND + 0xA8))             /* her dying sound replaced by his */
#define SND_SWINGS     (*(volatile u8 *)(SND + 0xA9))             /* swings so far (chooses the attack voice) */
#define SND_MINE       (*(volatile u8 *)(SND + 0xAA))             /* m5: groups playing a sound of his (volume held) */

#define ARIA_SONGS     495u
#define COPY_TRACKS    2u

#define SONG_JUMP      185u     /* Aria ids (m4-sound.md 4) */
#define SONG_LAND      187u
#define SONG_HIT       179u
#define SONG_VOICE_ATTACK 402u  /* 402, 403, 404: his three attack voices */
#define VOICE_EVERY    6u       /* a voice on every sixth swing, the first included: a design value. Aria's own rule
                                   was not read; 2 of 12 swings had a voice in the castle (m4-sound.md 4) */
#define SONG_VOICE_HURT 411u
#define SONG_VOICE_DEATH 407u
#define SONG_BACKDASH  169u     /* m5: measured in vanilla Aria (every ability soul given), each on player 4 on the */
#define SONG_SLIDE     189u     /* press frame: back-dash, slide (DOWN+A), Hippogryph (UP+L or L in the air) */
#define SONG_HIPPO     186u
#define SONG_BAT       143u     /* m8 38: measured in vanilla Aria (tools/spikes/soma-mode/sound_probe.py), player 4: */
#define SONG_DASH      154u     /* the Giant Bat's change (0x8F, one frame after R), Black Panther's dash (0x9A, once
                                   each time his dash begins: SkillBlackPantherUse 0x0802E3DC, read) */
#define SONG_GHOST     141u     /* m8-soma-engine-r3 7: the Giant Ghost's coming out (0x8D: Skill_Witch_GiantGhost_Use
                                   0x0802F96C plays it once, as it sets itself up; player 2) and Mandragora's throw */
#define SONG_MANDRAGORA 223u    /* (0xDF: SkillMandragoraUse 0x0802AD78, once, as it sets itself up; player 2); both
                                   measured on the frame after the press (tools/spikes/soma-mode/sound_probe.py) */
#define SONG_BUER      421u     /* 0x1A5 and 0x92: SkillBuerUse (cvaos 0x0802FF40, read) plays both as its wheels are
                                 * set up; started on the press frame here (Aria's frame not measured) */
#define SONG_BUER2     146u
#define SONG_BONK      184u     /* round 5 (m8-soma-engine-r5.md 11): 0xB8, cvaos sub_08017CC8's PlaySong at the rise's
                                   ceiling (read), on player 4 the frame of the stop (tools/spikes/soma-mode/hippo_bonk.py) */
#define SONG_LEVELUP   188u     /* m8-soma-engine-r3 8: Aria's LEVEL UP (0xBC: sub_080455BC plays it as the sign is
                                   made, on the kill's frame; player 2; tools/spikes/soma-mode/levelup.py) */

#define SOMA_SND_SWING 0u
#define SOMA_SND_JUMP  1u
#define SOMA_SND_LAND  2u
#define SOMA_SND_HURT  3u
#define SOMA_SND_BACKDASH 4u
#define SOMA_SND_SLIDE 5u
#define SOMA_SND_HIPPO 6u
#define SOMA_SND_BAT   7u       /* m8 38 */
#define SOMA_SND_DASH  8u
#define SOMA_SND_GHOST 9u       /* m8-soma-engine-r3 7 (combat.c: the ghost comes out; a Mandragora is thrown) */
#define SOMA_SND_MANDRAGORA 10u
#define SOMA_SND_LEVELUP 11u    /* m8-soma-engine-r3 8 (combat.c lv_begin) */
#define SOMA_SND_BUER  12u      /* the lead, 2026-11-18: "Buer doesn't have a sound effect when activated" (combat.c) */
#define SOMA_SND_ELEMENT 13u    /* the lead, 2026-11-19: a weapon's element sound as it hits (soma.c swing_hit) */
#define SOMA_SND_BONK  20u      /* round 5 (bonk.c): the Hippogryph's rise meets a ceiling */
#define SOMA_SND_CHARGED 21u    /* lane C, round 6 (soma.c swing_start, charge.c): the charged swing: Fusion's charged
                                   shot (0xED, its own group 3) in place of the weapon's swing sound; his voice as at
                                   every swing */

extern const u32 sa_a_gSongTable[];          /* Aria: 495 x 8 B: header, u16 music player, u16 */
extern const u32 sa_f_sMusicTrackDataRom[];  /* Fusion: 8 x 12 B: track RAM, variables RAM, u16 max tracks, u16 */
extern void sa_f_InitTrack(void *track, const u8 *header);
extern const u8 sa_aria_weapons[];           /* Aria weapon records, 28 B: +0x10 u16 elements, +0x18 u16 swing sound */
extern const u16 sa_aria_hit_songs[];        /* Aria's hit sounds, 4 B each: the u16 at +2 the song, by element index */

/* soma.c's state: the weapon selector, the dying mark, Samus's pose and SamusDying's counter. */
#define W_WEAPON       (*(volatile u8 *)0x03006040u)
#define S_DYING        (*(volatile u8 *)0x03006039u)
#define F_SAMUS_POSE   (*(volatile u8 *)0x03001245u)             /* gSamusData.pose */
#define F_DYING_STEP   (*(volatile u16 *)0x03001254u)            /* gSamusData.lastWallTouchedMidAir */
#define SPOSE_DYING    0x3E

/* Aria player -> Fusion group; 0xFF: not one of his effects (player 0 is Aria's music).
 * Round 6 (lane E, m8-soma-engine-r6.md 5; the lead, 2026-11-20: "Souls don't make sounds like they are supposed to"):
 * player 1 had no group, so every song of his on it was refused. Surveyed (tools/spikes/soma-mode/player1_survey.py:
 * every id the unit names, every weapon's swing sound, the hit songs, the thrower's variant songs and the Siren's, by
 * Aria's song table): three of his 114 songs are on player 1: the Gladiator's 0x15F (its landing and its bounce), Great
 * Armor's 0x94 and Alura Une's heal 0x140. **Reading** (lane O2's for the last two, round 5, m8-soma-souls.md 26, now
 * for all three here): player 1 takes player 2's group, Fusion's group 3 (her weapons, his swing), the one the other
 * souls' songs use; Fusion's group 1 is its second music group and group 5 its sprites' and pause sounds'. */
#ifdef SOMA_SND_MUT_PLAYER1_NONE    /* the soma-reds5e and soma-souls-blue checks' breakage: refused, as before round 6 */
static const u8 group_of_player[8] = {0xFF, 0xFF, 3, 4, 2, 2, 7, 6};
#else
static const u8 group_of_player[8] = {0xFF, 3, 3, 4, 2, 2, 7, 6};
#endif

/* m5: his sounds' volume (numbers.h SOMA_SND_VOL): Fusion's per-track volume byte (TrackVariables +5, 0x40 = as
 * recorded; mf audio_wrappers.c unk_2d90 is Fusion's own way of setting it), with the recompute flag (+0 bit 2), on
 * every track of group g while the group plays the header copy he started. 1 = still his. */
static u32 vol_hold(u32 g)
{
    u8 *track = (u8 *)sa_f_sMusicTrackDataRom[g * 3], *v;
    u32 i, n;
    if (*(u8 *volatile *)(track + 0x10) != COPY(g) || !(track[0] & 2))
        return 0;                                  /* another sound took the group, or it ended */
    n = track[1];
    v = *(u8 *volatile *)(track + 0x18);
    for (i = 0; i < n; i++, v += 0x50) {
        if (v[5] != SOMA_SND_VOL) {
            v[5] = SOMA_SND_VOL;
            v[0] |= 4;
        }
    }
    return 1;
}

/* Aria's effect priorities 40-100 on Fusion's scale 128-255, order kept (port-xsound-proto.md). */
static u32 fusion_prio(u32 a)
{
    u32 p;
    if (a < 40)
        a = 40;
    if (a > 100)
        a = 100;
    p = 128 + (a - 40) * 127 / 60;
    return p > 255 ? 255 : p;
}

/* id on its Aria player's group, or on group `to` when it is not 0xFF (his menu's sounds: soma_snd_menu). */
static void play_on(u32 id, u32 to)
{
#if SOMA_SND_MUTATE != 1
    const u8 *h;
    u8 *track, *c;
    u32 g, cap, n, prio, i;

    if (SOMA_SND_MUTATE == 2)
        id++;
    if (!id || id >= ARIA_SONGS) {
        SND_REFUSED++;
        return;
    }
    h = (const u8 *)sa_a_gSongTable[id * 2];
    g = to != 0xFF ? to : group_of_player[sa_a_gSongTable[id * 2 + 1] & 7];
    if (g == 0xFF) {
        SND_REFUSED++;
        return;
    }
    track = (u8 *)sa_f_sMusicTrackDataRom[g * 3];
    cap = sa_f_sMusicTrackDataRom[g * 3 + 2] & 0xFFFF;
    n = h[0];
    if (!n || n > cap || n > COPY_TRACKS) {
        SND_REFUSED++;                             /* never more tracks than the group holds */
        return;
    }
    prio = fusion_prio(h[2]);
    /* InitTrack's own tests (mf asm/audio_internal.s 0x080045A8), made here first so that the copy a playing sound
     * was started from is not written over when InitTrack would not start the new one. */
    if (track[0x1C] || (track[0x1E] & 1) || ((track[0] & 2) && track[0x1D] && track[3] > prio)) {
        SND_LOST++;
        return;
    }
    c = COPY(g);
    for (i = 0; i < 8 + 4 * n; i++)
        c[i] = h[i];
    c[2] = (u8)prio;
    c[3] = (u8)(h[3] & 0x7F);
    SRC(g) = (u32)h;
    sa_f_InitTrack(track, c);
#if SOMA_SND_MUTATE != 3        /* check mutation only: his sounds as recorded (as before m5) */
    if (vol_hold(g))
        SND_MINE |= (u8)(1u << g);
#endif
    SND_STARTED++;
    SND_LAST = (u16)id;
#else
    (void)id;
    (void)to;
#endif
}

static void play(u32 id)
{
    play_on(id, 0xFF);
}

/* Lane R, round 5 (elements.c, docs/design/m11-soma-elements.md): a hit's song, by the effect index n that Aria's rule
 * gave it on the station's table (cvaos sub_0806B7D8 plays entry n of 0x08526D0C for every hit). soma.c swing_hit (his
 * weapon) and combat.c attack_box (his souls), once a frame with hits.
 * The lead, 2026-11-20: "The sound effect of a sword (like the ice puff) should be on hit, not on kill". Until then n
 * below 2 played nothing (m8-soma-mode.md 63: "plain hits keeping the station's own sounds"), but the station has none
 * for his hits (Fusion's hit sounds are her projectiles' own), so a plain sword's hit was silent and only the kill was
 * heard (the sprite's own death). Measured on this branch (tools/spikes/soma-elements/hit_sound.py, both bases): an
 * element song (n 2-6) starts on the frame of a hit that leaves the enemy alive and plays on (25 frames of 25 watched,
 * nothing refused or cut), as on a killing hit. So every hit now plays Aria's song of its index, as Aria does: 164 the
 * plain hit (and a resisted one), 158 a Slash weakness, 160-168 the elements (m11-soma-elements.md 11). */
#define EL_ASKED (*(volatile u16 *)0x03006D54)  /* elements.c struct El +0x14: the hit song asked last, 0 none */
#define EL_ASKS (*(volatile u8 *)0x03006D56)    /* +0x16: hits that asked (for the checks: a song may be refused by
                                                 * InitTrack's priority test while another plays on its player) */
void soma_snd_hit(u32 n)
{
#ifdef SOMA_SND_MUT_ELEMENT     /* the soma-fixes-1119b check's breakage: no element sound, as before 2026-11-19 */
    return;
#endif
#ifdef SOMA_EL_MUT_SND_WEAPON   /* the soma-elements check's breakage: the weapon's own element, as before round 5 */
    {
        const u8 *rec = sa_aria_weapons + (u32)(W_WEAPON < 59 ? W_WEAPON : 0) * 28;
        u32 el = (rec[0x10] | (u32)rec[0x11] << 8) & 0x3F, b;
        n = 0;
        if (el & 0x20)
            n = 6;
        else
            for (b = 4; b >= 1 && !n; b--)
                if (el & (1u << b))
                    n = b + 1;
    }
#endif
#ifdef SOMA_SND_MUT_HIT_ELEMENT_ONLY    /* the soma-shells check's breakage (hitsound): n below 2 silent, as before */
    if (n < 2)
        n = 7;
#endif
    EL_ASKED = (u16)(n <= 6 ? sa_aria_hit_songs[2 * n + 1] : 0);
    EL_ASKS++;
    if (n <= 6)
        play(sa_aria_hit_songs[2 * n + 1]);
}

/* An action of his, on the frame it happens (soma.c). */
void soma_snd(u32 ev)
{
    if (ev == SOMA_SND_SWING || ev == SOMA_SND_CHARGED) {
        const u8 *rec = sa_aria_weapons + (u32)(W_WEAPON < 59 ? W_WEAPON : 0) * 28;
        u32 n = SND_SWINGS;
        if (ev == SOMA_SND_CHARGED) {
            extern u32 soma_chg_fire_sound(void);
            extern void sa_SoundPlay(u16 sound);
            u32 f = soma_chg_fire_sound();
            if (f)
                sa_SoundPlay((u16)f);
        } else {
            play(rec[0x18] | (u32)rec[0x19] << 8);
        }
        if (n % VOICE_EVERY == 0)
            play(SONG_VOICE_ATTACK + (n / VOICE_EVERY) % 3);
        SND_SWINGS = (u8)(n + 1 < 3 * VOICE_EVERY ? n + 1 : 0);
#ifndef SOMA_SND_MUT_ELEMENT    /* the soma-fixes-1120 check's breakage: no element sound, as before */
    } else if (ev == SOMA_SND_ELEMENT) {
        /* The lead's fourth notes (2026-11-19): "Rahab is an ice element weapon that makes an icy sound when hitting
         * enemies (unless they resist ice) ... Mysteltain is a holy element weapon that makes a holy sound cue".
         * Aria's rule (cvaos sub_0806B7D8, 0x0806B956-0x0806BA1C, read; measured with tools/spikes/soma-mode/
         * elem_sound.py: Mystletain 166, the Short Sword on a zombie weak to Slash 158, all on player 3): the hit's
         * song is entry n of 0x08526D0C, n from the elements (the weapon's +0x10): Holy 6, else the highest of Dark 5,
         * Thunder 4, Water 3, Flame 2; Slash alone or none 0 (its 164). Aria takes the enemy's weak elements first and
         * a hit all of whose elements are resisted keeps 0; the station's enemies have neither yet (the lead: "We
         * will discuss enemy resistances later"), so the weapon's own elements choose. n below 2 plays nothing here:
         * a plain hit keeps the station's own sounds, as before. */
        /* Lane R, round 5 (elements.c, m11-soma-elements.md): the index is now the one Aria's rule gives the hit on the
         * station's table (soma_el_n): a resisted hit's 0 plays nothing ("unless they resist ice"). */
        extern u32 soma_el_n(void);
        soma_snd_hit(soma_el_n());
#endif
    } else if (ev == SOMA_SND_JUMP) {
        play(SONG_JUMP);
    } else if (ev == SOMA_SND_LAND) {
        play(SONG_LAND);
    } else if (ev == SOMA_SND_BACKDASH) {
        play(SONG_BACKDASH);
    } else if (ev == SOMA_SND_SLIDE) {
        play(SONG_SLIDE);
    } else if (ev == SOMA_SND_HIPPO) {
        play(SONG_HIPPO);
#ifndef SOMA_SND_MUT_SOULS      /* the soma-sounds check's breakage: the souls' sounds are not played (as before m8 38) */
    } else if (ev == SOMA_SND_BAT) {
        play(SONG_BAT);
    } else if (ev == SOMA_SND_DASH) {
        if (SND_LATER)                             /* (a voice waits: now, a frame early) */
            play(SONG_DASH);
        else
            SND_LATER = SONG_DASH;                 /* Aria's starts the frame after his dash begins (measured) */
    } else if (ev == SOMA_SND_GHOST || ev == SOMA_SND_MANDRAGORA) {
        /* m8-soma-engine-r3 7: Aria's soul entity plays its song in its first update, the frame after the press
         * (measured); the station makes them on the press frame, so the song waits a frame, as the dash's */
        u32 id = ev == SOMA_SND_GHOST ? SONG_GHOST : SONG_MANDRAGORA;
#ifndef SOMA_SND_MUT_NOW        /* the soma-sounds check's second breakage: on the press frame, a frame early */
        if (SND_LATER)
            play(id);
        else
            SND_LATER = (u16)id;
#else
        play(id);
#endif
#endif
#ifndef SOMA_SND_MUT_BUER       /* the soma-fixes-1118 check's breakage: Buer silent, as before */
    } else if (ev == SOMA_SND_BUER) {
        play(SONG_BUER);
        play(SONG_BUER2);
#endif
    } else if (ev == SOMA_SND_LEVELUP) {
        play(SONG_LEVELUP);                        /* on the frame the sign is made, as Aria's */
    } else if (ev == SOMA_SND_BONK) {
        play(SONG_BONK);
    } else if (ev == SOMA_SND_HURT) {
        play(SONG_HIT);
        SND_LATER = SONG_VOICE_HURT;               /* Aria starts his voice one frame after the hit sound */
    }
}

#ifdef SOMA_PICKUPS
/* Lane P, round 3 (P7, m8-soma-pickups.md 16): one of Aria's songs by its id, as his own sounds are played (pickups.c:
 * a canister's break and its souls taken). */
void soma_snd_id(u32 id)
{
    play(id);
}
#endif

/* m9 his menu (amenu.c): one of Aria's songs by its id (the menu's 0xEF-0xF8, on Aria's player 5).
 * Round 5 (the lead, 2026-11-20: "If you access the pause menu in Soma's landing pose, the sound doesn't work";
 * m8-soma-engine-r5.md 9). Aria's player 5 is Fusion's group 2, his movement's (his landing's 187 among them), and
 * Fusion's pause freezes the groups of mask 0x4D (0, 2, 3, 6: mf music_wrappers.c, read) that are playing, marking
 * them (+0x1E bit 0) so that nothing starts on them until it resumes: a pause during his landing sound left every
 * sound of his menu refused (measured: tools/spikes/soma-mode/land_pause.py, four presses, four refused). His menu's
 * sounds now go to group 5, the one Fusion's own pause screen plays its sounds on (its map cursor 0x11B, its 0x202;
 * mf sound_entries.s, read), which the pause never freezes. */
#define MENU_GROUP 5
void soma_snd_menu(u32 id)
{
#ifdef SOMA_MUT_MENU_SND_GROUP2     /* the soma-fixes-1118 check's breakage: on his movement's group, as before */
    play(id);
#else
    play_on(id, MENU_GROUP);
#endif
}

/* Round 5's integration (m8-soma-mode.md 67.8): one of Aria's songs on its own Aria player's group, as play() does, for
 * the blue souls' songs (blues.c, souls.c). They went through soma_snd_menu on their lane's branch, which lane E's
 * routing (above) now sends to his menu's group 5: Medusa Head's 0x8C was lost there on the MARS demo base. */
void soma_snd_song(u32 id)
{
    play(id);
}

/* Lane O2, round 5 (m8-soma-souls.md 26): one of Aria's songs on the group of Aria's player `as` (1-7). It served the
 * blue souls' songs on Aria's player 1 while group_of_player gave that player no group; since round 6 it does (above),
 * so blues.c plays them through soma_snd_song and nothing calls this; kept for a song wanted on another player's group. */
void soma_snd_as(u32 id, u32 as)
{
    play_on(id, group_of_player[as & 7]);   /* (round 5's integration: lane E's play_on, which takes the group) */
}

/* Once a frame while he is the hero, before anything of the frame's update (soma.c soma_update). */
void soma_snd_frame(void)
{
#if SOMA_SND_MUTATE == 1
    return;
#endif
    if (SND_MINE) {
        u32 g;
        for (g = 0; g < 8; g++)
            if ((SND_MINE >> g & 1) && !vol_hold(g))
                SND_MINE &= (u8)~(1u << g);
    }
    if (SND_LATER) {
        u32 id = SND_LATER;
        SND_LATER = 0;
        play(id);
    }
    /* mf SamusDying: counter 0 = stop every sound (left to run: the station's death), 1 = SoundPlay(her dying sound).
     * At 1 the counter is moved on here, so her sound is not started, and his death sounds are: the hit, then his
     * voice a frame later, as Aria plays them. */
    if (S_DYING && F_SAMUS_POSE == SPOSE_DYING && F_DYING_STEP == 1) {
        F_DYING_STEP = 2;
        SND_DEATHS++;
        play(SONG_HIT);
        SND_LATER = SONG_VOICE_DEATH;
    }
}

/* Lane O, round 5 (reds.c, m8-soma-souls.md 14): a red soul's own song (Aria's id, read in its routine), now or, when
 * `later`, on the next frame: Aria's soul entity plays it in its first update, the frame after the press (as the
 * Giant Ghost's and Mandragora's above). Its player is the song's own (Aria's table), as every sound of his. */
void soma_snd_soul(u32 id, u32 later)
{
#ifdef SOMA_SND_MUT_REDS        /* the soma-reds5 check's breakage: the red souls are silent, as before round 5 */
    return;
#endif
    if (later && !SND_LATER)
        SND_LATER = (u16)id;
    else
        play(id);
}

/* Lane O, round 5 (reds.c): a looped song of a red soul stopped as Aria stops it (cvaos sub_08013E18: PlaySong(id |
 * STOP_SONG)): its group's track is stopped (Fusion's StopMusicOrSound, as mf SoundStop) when that track is the one
 * started from the song's header. */
extern void sa_f_StopMusicOrSound(void *track);
void soma_snd_soul_stop(u32 id)
{
    const u8 *h;
    u32 g;
    if (!id || id >= ARIA_SONGS)
        return;
    h = (const u8 *)sa_a_gSongTable[id * 2];
    g = group_of_player[sa_a_gSongTable[id * 2 + 1] & 7];
    if (g == 0xFF || SRC(g) != (u32)h)
        return;
    {
        u8 *track = (u8 *)sa_f_sMusicTrackDataRom[g * 3];
        if (track[0] & 2)
            sa_f_StopMusicOrSound(track);
    }
}

/* Round 5, lane M2 (amenu.c item_use; m9-soma-menu.md 9.3): one of Aria's songs on its own Aria player's group, beside
 * a menu sound: Aria's voice 0x198 (player 6, his voice group 7) as he eats Rotten Meat or drinks Spoiled Milk, heard
 * with the menu's 0xEF as Aria plays both (sub_0804B36C, read). */
void soma_snd_voice(u32 id)
{
    play(id);
}
