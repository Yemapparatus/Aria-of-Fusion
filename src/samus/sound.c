/* The Samus unit's sounds in the castle (docs/design/m4-sound.md): her own Fusion sound effects, played by Aria's
 * sound driver from Fusion's sound data where it lies in the image.
 *
 * How a sound gets here. Her update runs Fusion's own Samus and projectile code inside the swap (samus.c sm_update),
 * and that code asks for its sounds through Fusion's wrappers: SoundPlay (0x0800270C), SoundStop (0x08002738), the
 * stop-everything routine (0x08002774) and the wrapper her hurt pose uses (mf music_wrappers.c unk_3b78, 0x08003B78).
 * Fusion's sound state is not in her swap, so each wrapper is gated (hook.s): inside the swap it calls one of the
 * request routines below instead of Fusion's driver. A request is only written down (Aria's own music players lie
 * partly inside the swap window, so nothing of Aria's driver may run there); sm_snd_frame(), called by sm_update
 * right after the swap is undone, starts or stops the sounds through Aria's own MPlayStart and MPlayStop.
 *
 * Which sound: the id's entry in Fusion's own table (sSoundDataEntries, read at run time from the image: header
 * address and track group). Nothing of either game is copied into this file.
 *
 * Which Aria player: by Fusion's track group, on the players Soma's own effects use (he is not there: one body):
 *   group 2 (her movement) -> player 4 (Soma's jump), group 3 (her weapons) -> player 2 (his swing), group 4
 *   (explosions) -> player 5 (his landing), group 5 -> player 6, groups 6 and 7 -> player 7; her hurt sound -> player
 *   6 (his voice); any sound of two or more tracks, and group 0 (her dying sound, five tracks) -> player 1, Aria's
 *   five-track effect player, because players 2-7 hold one track and MPlayStart would drop the others.
 *
 * The header copy. Aria's StartSong compares the priority byte of the header a player holds (40-100 on Aria's
 * scale) with the new song's; Fusion's bytes are 128-255 and would shut Aria's own effects out of the player. And a
 * reverb byte with bit 7 set makes MPlayStart change the whole mixer's reverb for good (port-cross-sound.md). So
 * the 8 + 4n header bytes are copied to RAM with the priority put on Aria's scale and bit 7 of the reverb cleared;
 * voice group, tracks and samples are used where they lie. One copy buffer per player.
 *
 * Fusion's own rule between two of her sounds is kept: on a priority-checked group a sound does not replace a
 * playing one of higher priority; on the others it always does (mf InitTrack). Against one of Aria's own effects on
 * the same player Aria's rule (StartSong) is used with the rescaled priority.
 *
 * RAM: EWRAM 0x0203F300-0x0203F3DF, inside the kernel front end's area that no engine uses in play and that Aria's
 * start-up clears at every boot (the Samus unit's VIS block and the Aria unit's hook word are the same case).
 * Integration: the sound builder had it at 0x0203F700-0x0203F7DF, where life.c keeps the pause screen's six tiles
 * (0x0203F6A0-0x0203F75F); it is now below the unit's other blocks (the map: docs/design/m3-heroes.md). */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;

#ifndef SAMUS_SND_MUTATE
#define SAMUS_SND_MUTATE 0      /* check mutations only: 1 = no request is taken (she is silent, as before this file);
                                   2 = every sound plays the header of id + 1 (a wrong table) */
#endif

#define SND            0x0203F300u
#define Q_N            (*(volatile u8 *)(SND + 0x00))            /* requests waiting */
#define Q_DROPPED      (*(volatile u8 *)(SND + 0x01))            /* requests lost to a full queue */
#define SND_REFUSED    (*(volatile u8 *)(SND + 0x02))            /* bad id or no track */
#define SND_LOST       (*(volatile u8 *)(SND + 0x03))            /* lost on priority */
#define Q(i)           (*(volatile u16 *)(SND + 0x04 + 2 * (i)))  /* op << 12 | id */
#define Q_MAX          8u
#define SND_STARTED    (*(volatile u32 *)(SND + 0x14))           /* sounds started */
#define SND_STOPPED    (*(volatile u32 *)(SND + 0x18))           /* players stopped */
#define SND_LAST       (*(volatile u16 *)(SND + 0x1C))           /* the last id started */
#define SND_LASTP      (*(volatile u8 *)(SND + 0x1E))            /* on this player */
#define SRC(p)         (*(volatile u32 *)(SND + 0x20 + 4 * (p)))  /* the Fusion header player p last got from us */
#define COPY1          ((u8 *)(SND + 0x40))                      /* player 1: 8 + 4 * 5 bytes */
#define COPYN(p)       ((u8 *)(SND + 0x60 + 16 * ((p) - 2)))     /* players 2-7: 8 + 4 bytes each */
#define LOG_N          (*(volatile u8 *)(SND + 0x1F))            /* requests taken so far (wraps at 256) */
#define LOG(i)         (*(volatile u16 *)(SND + 0xC0 + 2 * ((i) & 15)))   /* the last 16 requests, op << 12 | id */

#define OP_PLAY        0u
#define OP_VOICE       1u       /* the hurt-pose wrapper: her hurt sound (and Fusion's low-energy beep) */
#define OP_STOP        2u
#define OP_STOPALL     3u
#define OP_ARIA_SONG   4u       /* m5 42: one of Aria's own songs, by Aria's PlaySong (the stone's end) */
#define OP_ARIA_SPLASH 5u       /* m5 42: Aria's own splash at the player (cvaos sub_0803319C, its type) */

#define FUSION_SOUNDS  745u     /* ids in sSoundDataEntries (port-cross-sound.md 1) */
#define PLAYER_MULTI   1u
#define PLAYER_VOICE   6u
#define MULTI_TRACKS   5u

extern const u32 sm_f_sSoundDataEntries[];   /* Fusion: 8 B per id: header, u16 group, u16 group */
extern const u8 sm_f_sMusicTrackDataRom[];   /* Fusion: 8 x 12 B; +0x0A u16 priority-check flag */
extern const u32 sm_a_gMPlayTable[];         /* Aria: 8 x 12 B: info, tracks, u8 track count */
extern void sm_a_MPlayStart(void *info, const u8 *header);
extern void sm_a_MPlayStop(void *info);
#ifdef SM_PICKUPS
extern void sm_pk_sound_frame(u32 jingle_playing);
#endif

static const u8 player_of_group[8] = {PLAYER_MULTI, PLAYER_MULTI, 4, 2, 5, 6, 7, 7};

static void request(u32 op, u32 id)
{
#if SAMUS_SND_MUTATE != 1
    u32 n = Q_N;
    if (n >= Q_MAX) {
        Q_DROPPED++;
        return;
    }
    Q(n) = (u16)(op << 12 | (id & 0x0FFF));
    Q_N = (u8)(n + 1);
    LOG(LOG_N) = Q(n);
    LOG_N++;
#else
    (void)op; (void)id;
#endif
}

/* The gates of hook.s, inside her swap, interrupts off. r0 is the id as Fusion's caller passed it. */
void sm_snd_request(u32 id)      { request(OP_PLAY, id & 0xFFFF); }
void sm_snd_voice_request(u32 id) { request(OP_VOICE, id & 0xFFFF); }
void sm_snd_stop_request(u32 id) { request(OP_STOP, id & 0xFFFF); }
void sm_snd_stopall_request(void) { request(OP_STOPALL, 0); }
/* m5 42: what her unit asks of Aria itself from inside the swap, where three of Aria's music players (0, 1, 7) are
 * swapped out (a PlaySong for a song on one of them would write into her Fusion RAM and be undone by the swap):
 * done in sm_snd_frame, outside it. */
void sm_aria_song_request(u32 id)   { request(OP_ARIA_SONG, id & 0x0FFF); }
void sm_aria_splash_request(u32 type) { request(OP_ARIA_SPLASH, type & 0x0FFF); }
extern void sm_aria_play_song(u32 id);
extern void sm_aria_splash(u32 type);

/* Fusion's effect priorities 128-255 on Aria's scale 40-100, order kept (port-xsound-proto.md). */
static u32 aria_prio(u32 p)
{
    if (p < 128)
        p = 128;
    return 40 + (p - 128) * 60 / 127;
}

static u8 *copy_of(u32 player)
{
    return player == PLAYER_MULTI ? COPY1 : COPYN(player);
}

static u8 *info_of(u32 player)
{
    return (u8 *)sm_a_gMPlayTable[player * 3];
}

/* The player holds one of her sounds and it is still playing (not paused, a track alive). */
static int ours_playing(u32 player)
{
    u8 *info = info_of(player);
    u32 st = *(volatile u32 *)(info + 4);
    return *(u8 *volatile *)info == copy_of(player) && !(st & 0x80000000u) && (st & 0xFFFFu);
}

static u32 player_for(u32 op, const u8 *h, u32 group)
{
    if (h[0] >= 2 || group == 0)
        return PLAYER_MULTI;
    if (op == OP_VOICE)
        return PLAYER_VOICE;
    return player_of_group[group & 7];
}

static void play(u32 op, u32 id)
{
    const u8 *h;
    u8 *info, *c;
    u32 group, player, cap, n, prio, st, i;
    const u8 *cur;

    if (SAMUS_SND_MUTATE == 2)
        id++;
    if (id >= FUSION_SOUNDS) {
        SND_REFUSED++;
        return;
    }
    h = (const u8 *)sm_f_sSoundDataEntries[id * 2];
    group = sm_f_sSoundDataEntries[id * 2 + 1] & 7;
    player = player_for(op, h, group);
    info = info_of(player);
    cap = sm_a_gMPlayTable[player * 3 + 2] & 0xFF;
    n = h[0];
    if (n > cap)
        n = cap;                                   /* as MPlayStart would */
    if (n > MULTI_TRACKS)
        n = MULTI_TRACKS;
    if (!n) {
        SND_REFUSED++;
        return;
    }
    prio = aria_prio(h[2]);
    c = copy_of(player);
    st = *(volatile u32 *)(info + 4);
    cur = *(const u8 *volatile *)info;
    if (cur && !(st & 0x80000000u) && (st & 0xFFFFu)) {
        if (cur == c) {
            /* One of hers: Fusion's rule (InitTrack: only a priority-checked group refuses, when the playing
             * sound's priority is higher). The hurt wrapper plays on a music group, which is not checked. */
            u32 checked = op == OP_VOICE ? 0 : *(const u16 *)(sm_f_sMusicTrackDataRom + group * 12 + 0x0A);
            if (checked && cur[2] > prio) {
                SND_LOST++;
                return;
            }
        } else if (cur[2] > prio) {
            SND_LOST++;                            /* one of Aria's own, of higher priority: StartSong's rule */
            return;
        }
    }
#ifdef SM_SND_TRY_NOBUZZ
    /* A listening trial for the lead (2026-11-16, "a constant highish pitched scratch behind the normal space jump
     * sound"): her spin's sound (Fusion 0x70, the Screw Attack's) without its second track, the looping buzz (voice
     * 49, a sample with its loop flag, bent up as it plays). Built only into the trial image. */
    if (id == 0x70)
        n = 1;
#endif
    for (i = 0; i < 8 + 4 * n; i++)
        c[i] = h[i];
    c[0] = (u8)n;
    c[2] = (u8)prio;
    c[3] = (u8)(h[3] & 0x7F);                      /* never the mixer's reverb (port-cross-sound.md) */
    SRC(player) = (u32)h;
    sm_a_MPlayStart(info, c);
    SND_STARTED++;
    SND_LAST = (u16)id;
    SND_LASTP = (u8)player;
}

static void stop_player(u32 player)
{
    if (ours_playing(player)) {
        sm_a_MPlayStop(info_of(player));
        SND_STOPPED++;
    }
}

/* Fusion's SoundStop(id): stop it only if it is what its group plays now. */
static void stop(u32 id)
{
    const u8 *h;
    u32 player;
    if (id >= FUSION_SOUNDS)
        return;
    h = (const u8 *)sm_f_sSoundDataEntries[id * 2];
    for (player = 1; player < 8; player++)
        if (SRC(player) == (u32)h)
            stop_player(player);
}

/* Once a frame from sm_update, after the swap is undone (Aria's RAM is whole again), interrupts as Aria had them. */
void sm_snd_frame(void)
{
    u32 i, n = Q_N, p;
    if (n > Q_MAX)
        n = Q_MAX;
    for (i = 0; i < n; i++) {
        u32 q = Q(i), op = q >> 12, id = q & 0x0FFF;
        if (op == OP_PLAY || op == OP_VOICE)
            play(op, id);
        else if (op == OP_STOP)
            stop(id);
        else if (op == OP_ARIA_SONG)
            sm_aria_play_song(id);
        else if (op == OP_ARIA_SPLASH)
            sm_aria_splash(id);
        else
            for (p = 1; p < 8; p++)                /* Fusion stops everything; here only what is hers: the castle's
                                                      music and effects are the castle's */
                stop_player(p);
    }
    Q_N = 0;
#ifdef SM_SND_TRY_NOREVERB
    /* A listening trial for the lead (as SM_SND_TRY_NOBUZZ): Fusion's own engine has no reverb (mf gMusicInfo.reverb
     * "unused"), Aria's driver mixes every sample channel with its global reverb (SoundInfo +5: 25, measured). While
     * one of her sounds plays on the five-track player (her spin's among them) the reverb is held at 0, and put back
     * after. EWRAM 0x0203DC2E: the value put back, bit 7 set while it is held. Built only into the trial image. */
    {
        volatile u8 *si = *(volatile u8 *volatile *)0x03007FF0u;
        volatile u8 *keep = (volatile u8 *)0x0203DC2Eu;
        if (si && ours_playing(PLAYER_MULTI)) {
            if (!(*keep & 0x80))
                *keep = (u8)(si[5] | 0x80);
            si[5] = 0;
        } else if (si && (*keep & 0x80)) {
            si[5] = (u8)(*keep & 0x7F);
            *keep = 0;
        }
    }
#endif
#ifdef SM_PICKUPS
    /* The playtest mode's pickups (pickups.c): Aria's music waits while Fusion's item jingle plays on player 1. */
    sm_pk_sound_frame(ours_playing(PLAYER_MULTI) && SRC(PLAYER_MULTI) == sm_f_sSoundDataEntries[0x10 * 2]);
#endif
}

/* Her death. Integration (stage 4, samus-life merged with this file): her death is now Fusion's own dying pose run
 * inside her swap (life.c; slot 0 is never handed to Soma's update), so Fusion's SamusDying itself asks for "stop
 * every sound" and then for her dying sound 0x8E through the gates, and both arrive here as ordinary requests
 * (the stop-all stops only what is hers; 0x8E has five tracks and goes to player 1). The sound builder's
 * sm_snd_death(), which stopped her sounds, started 0x8E from outside the swap and put 96 frames of silence on
 * player 6 against Soma's death cry (Aria song 407, which Soma's update played two frames after the hand-over), is
 * gone with the hand-over: measured after the merge on a real zombie kill, no voice of Soma's starts at her death
 * (hero-sound-samus D; its samus-cry mutation brings the hand-over back through life.c's test switch and fails). */
