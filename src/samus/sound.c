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
typedef int s32;

#ifndef SM_MUT_GROUP_SPLIT
#define SM_MUT_GROUP_SPLIT 0    /* check mutation: a sound does not end her group's sound on her other player */
#endif
#ifndef SM_MUT_PSG_FULL
#define SM_MUT_PSG_FULL 0       /* check mutation: her PSG notes at Aria's full PSG level */
#endif
#ifndef SM_MUT_NOISE_PITCH
#define SM_MUT_NOISE_PITCH 0    /* check mutation: her noise notes keep Aria's pitch */
#endif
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
#define HERS           (*(volatile u16 *)(SND + 0x5C))           /* the PSG channels 1-4 (bits 0-3) that played her
                                                                    tracks at the last sound frame */
#define GRP1           (*(volatile u8 *)(SND + 0x5E))            /* the Fusion group of her sound on player 1 */
#define NOISE_LFO      (*(volatile u8 *)(SND + 0x5F))            /* her noise note's LFO phase, Fusion's steps */
#define NOISE_SPEED    (*(volatile u8 *)(SND + 0x6D))            /* its step as Fusion keeps it (in player 2's copy */
#define NOISE_CLOCK    (*(volatile u8 *)(SND + 0x6E))            /* buffer's spare bytes 13-15): the step, the */
#define NOISE_VIB      (*(volatile u8 *)(SND + 0x6F))            /* player's tick when last seen, vibrato in pitch */
#define SOUND_INFO     (*(u8 *volatile *)0x03007FF0u)            /* Aria's SoundInfo (cvaos SoundMixerState) */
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
extern void sm_a_CgbSound(void);             /* Aria: SoundMain's PSG step, reached through SoundInfo +0x28 */
extern const u8 sm_f_sNoiseTable[];          /* Fusion: key - 21 -> NR43, 60 B (and what lies after it) */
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

/* Where the Fusion group of her sound on a player is kept: player 1's in GRP1, players 2-7's in the spare byte of
 * their copy buffer (8 + 4 bytes used of 16). 8: her hurt sound (OP_VOICE, no group of hers). */
static volatile u8 *group_of(u32 player)
{
    return player == PLAYER_MULTI ? &GRP1 : COPYN(player) + 12;
}

static u32 player_for(u32 op, const u8 *h, u32 group)
{
    if (h[0] >= 2 || group == 0)
        return PLAYER_MULTI;
    if (op == OP_VOICE)
        return PLAYER_VOICE;
    return player_of_group[group & 7];
}

static void stop_player(u32 player);

static void play(u32 op, u32 id)
{
    const u8 *h;
    u8 *info, *c;
    u32 group, player, cap, n, prio, st, i, checked, other;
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
#ifndef SM_MUT_JINGLE_OPEN
    /* The lead, 2026-11-16: "It seems that a item pickup jingles are interuptted if another sound occurs during it".
     * Fusion plays its item jingle (0x10, seven tracks) on its music track group (0) and her sounds on their own
     * groups, so nothing of hers stops it there. Here the jingle holds Aria's five-track player 1, where her sounds of
     * two or more tracks go too (her beam's and missile's among them): her next shot ended it. While one of her music
     * groups' sounds (0, 1) plays there, a sound of another group goes to its group's own player, with its first
     * track. SM_MUT_JINGLE_OPEN is the check's breakage. */
    if (player == PLAYER_MULTI && group >= 2 && op != OP_VOICE && ours_playing(PLAYER_MULTI) && GRP1 < 2)
        player = player_of_group[group];
#endif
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
    /* The hurt wrapper plays on a music group, which is not checked. */
    checked = op == OP_VOICE ? 0 : *(const u16 *)(sm_f_sMusicTrackDataRom + group * 12 + 0x0A);
    if (cur && !(st & 0x80000000u) && (st & 0xFFFFu)) {
        if (cur == c) {
            /* One of hers: Fusion's rule (InitTrack: only a priority-checked group refuses, when the playing
             * sound's priority is higher), on the priorities of their Fusion headers. */
            if (checked && aria_prio(((const u8 *)SRC(player))[2]) > prio) {
                SND_LOST++;
                return;
            }
        } else if (cur[2] > prio) {
            SND_LOST++;                            /* one of Aria's own, of higher priority: StartSong's rule */
            return;
        }
    }
    /* Fusion has one track group per group number, so a sound replaces whatever its group plays (or yields to it on a
     * checked group, as above). Here one group's sounds lie on two players: the five-track one for sounds of two or
     * more tracks, the group's own for one track. So the other one is asked too (2026-11-16: her landing, 0x74 on
     * player 4, now ends her Space Jump's 0x6F on player 1 as it does in Fusion, where the noise stopped at once). */
    other = 0;
    if (op != OP_VOICE && !SM_MUT_GROUP_SPLIT) {
        u32 o = player == PLAYER_MULTI ? player_of_group[group] : PLAYER_MULTI;
        if (o != player && ours_playing(o) && *group_of(o) == group) {
            if (checked && aria_prio(((const u8 *)SRC(o))[2]) > prio) {
                SND_LOST++;
                return;
            }
            other = o;
        }
    }
    if (other)
        stop_player(other);
    for (i = 0; i < 8 + 4 * n; i++)
        c[i] = h[i];
    c[0] = (u8)n;
    c[2] = (u8)prio;
#ifndef SM_MUT_JINGLE_OPEN
    if (player == PLAYER_MULTI && group < 2 && op != OP_VOICE)
        c[2] = 0xFF;                               /* her music (the jingle) above every effect of Aria's: StartSong
                                                      replaces a song only for one of at least its priority */
#endif
    c[3] = (u8)(h[3] & 0x7F);                      /* never the mixer's reverb (port-cross-sound.md) */
    SRC(player) = (u32)h;
    *group_of(player) = (u8)(op == OP_VOICE ? 8 : group);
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

/* Her noise note's pitch as Fusion's engine sets it (2026-11-16, the lead: "a constant highish pitched scratch behind
 * the normal space jump sound"; m7-sixth-report.md 20). Aria's driver gives the noise channel MidiKeyToCgbFreq of the
 * note's key, clamped to its table's 60 entries, plus its vibrato (16 x the LFO's value over 64 of a semitone): her
 * Space Jump's noise (0x6F, key 0x52) stays on the table's last entry, NR43 0x00, the highest noise there is.
 * Fusion's (mf UpdateTrack, unk_48c0, GetNoteDelay): the same triangle LFO at half the step, times depth + 1 over
 * 128, x 48/256 of a semitone (half as deep again), and the table read at key - 21 with no clamp, into the bytes
 * after it: her Space Jump's noise moves over 0x80, 0x00, 0x15 (measured in the station, about 10 semitones each
 * way). So the channel's value is put right from the track's own state before Aria's step writes NR43. Bend and tune
 * keep Aria's terms (her Space Jump's noise uses neither; her other noise notes were not audited). */
static void noise_pitch(volatile u8 *ch, u32 player, u32 fresh)
{
    const volatile u8 *tr = *(const u8 *volatile *)(ch + 0x2C);
    u32 clock = *(volatile u8 *)(info_of(player) + 0x0C), ticks, f;
    s32 x = (signed char)tr[0x08] * 256 + tr[0x09], key, ph, v;
    /* Fusion's LFO, kept here: LFOS kept as (value + 1) / 2 (mf AudioCommand_LfoSpeed), so her Space Jump's 127
     * steps the phase by 64, onto the triangle's peaks (Aria's by 127, next to its zeros); stepped at the start of
     * each tick with the step in force before that tick's commands, and only then is the pitch worked out again
     * with it; a note's start puts the pitch back without vibrato (unk_13 = 0). Ticks: the player's clock. */
    ticks = fresh ? 0 : (clock - NOISE_CLOCK) & 0xFF;
    NOISE_CLOCK = (u8)clock;
    if (fresh)
        NOISE_VIB = 0;
    while (ticks--)
        if (NOISE_SPEED && tr[0x17] && tr[0x18] == 0) {
            NOISE_LFO = (u8)(NOISE_LFO + NOISE_SPEED);
            NOISE_VIB = 1;
        }
    NOISE_SPEED = (u8)((tr[0x19] + 1) >> 1);
    if (ch[0] & 0x80)
        NOISE_VIB = 0;
    if (tr[0x18] == 0) {
        x -= 16 * (signed char)tr[0x16];
        if (NOISE_VIB) {
            ph = (signed char)NOISE_LFO;
            v = (signed char)(ph - 0x40) < 0 ? ph : 0x80 - (u8)ph;
            x += (signed char)((v * (tr[0x17] + 1)) >> 7) * 48;
        }
    }
    key = ch[8] + (x >> 8);
    if (key > 0x7F)
        key = 0x7F;
    else if (key < 0)
        key = 0;
    f = *(sm_f_sNoiseTable + key - 0x15);
    if (*(volatile u32 *)(ch + 0x20) != f) {
        *(volatile u32 *)(ch + 0x20) = f;
        ch[0x1D] |= 2;                             /* CGB_CHANNEL_MO_PIT */
    }
}

/* Once a sound frame, from inside Aria's SoundMain in the place of its PSG step (SoundInfo +0x28, put there by
 * sm_snd_frame): after the players' tick, before the PSG registers are written and the frame's samples are mixed.
 * For the PSG channels playing a track of one of her sounds: their level, her noise note's pitch. Kept short: it runs
 * in every sound frame (samus-speed-mars-demo's beam every 15 measured it). */
void sm_snd_mixer(void)
{
    u8 *si = SOUND_INFO;
    volatile u8 *ch, *psg = *(u8 *volatile *)(si + 0x1C);
    u32 hers = 0, last = HERS, i, p, n = 8, noise = 0, tr, lo[7], hi[7], pl[7];
    for (i = 0; i < 4; i++) {
        ch = psg + 0x40 * i;
        if (!ch[0])
            continue;
        if (n == 8) {
            /* Her players now, once a frame and only with a PSG channel busy: those holding one of her header copies
             * (a track of player p lies in its track array, 0x50 bytes each). */
            for (n = 0, p = 1; p < 8; p++)
                if (*(u8 *volatile *)info_of(p) == copy_of(p)) {
                    lo[n] = sm_a_gMPlayTable[p * 3 + 1];
                    hi[n] = lo[n] + 0x50 * (sm_a_gMPlayTable[p * 3 + 2] & 0xFF);
                    pl[n++] = p;
                }
        }
        if (!n)
            break;
        tr = *(volatile u32 *)(ch + 0x2C);
        for (p = 0; p < n && !(tr >= lo[p] && tr < hi[p]); p++)
            ;
        if (p < n) {
            hers |= 1u << i;
            if (i == 3)
                noise = pl[p];
            /* Her PSG notes at a quarter: Aria's mixer puts sample channels out at about a quarter of the level
             * Fusion's does (her Screw Attack's sound measured 3.9 times quieter: DMA B off among other things) and
             * PSG notes at the same level, so her noise drowned her own whoosh. Scaled once for each volume Aria's
             * driver computes (a note's start, a change), which CgbModVol then makes the envelope's goal of; the
             * scaled values are kept in the channel's unused bytes 0x0E-0x0F to tell the two apart. */
            if (!SM_MUT_PSG_FULL && ((ch[0] & 0x80) || ch[2] != ch[0x0E] || ch[3] != ch[0x0F])) {
                ch[2] = (u8)(ch[2] >> 2);
                ch[3] = (u8)(ch[3] >> 2);
                ch[0x0E] = ch[2];
                ch[0x0F] = ch[3];
            }
        }
    }
    HERS = (u16)hers;
    if (noise && !SM_MUT_NOISE_PITCH)
        noise_pitch(psg + 0xC0, noise, !(last & 8u));
    sm_a_CgbSound();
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
    {
        /* Her notes' Fusion rules (sm_snd_mixer) in Aria's sound step: put in when the step is Aria's own (after
         * every boot of Aria's engine; with Soma in play it finds none of hers and only does Aria's). */
        u8 *si = SOUND_INFO;
        if (si && *(volatile u32 *)(si + 0x28) == (u32)sm_a_CgbSound)
            *(volatile u32 *)(si + 0x28) = (u32)sm_snd_mixer;
    }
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
