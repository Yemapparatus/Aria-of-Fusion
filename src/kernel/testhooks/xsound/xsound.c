/* TEST ONLY. Cross-engine sound prototype (docs/design/port-xsound-proto.md, research: port-cross-sound.md).
 *
 * In Aria, xs_play(n) starts one of three Fusion sounds through Aria's own MPlayStart; in Fusion, xs_play(n) starts
 * one of three Aria (Soma) sounds through Fusion's own InitTrack. The foreign song header is used where it sits in the
 * other half of the image; only a small RAM copy of the header is made, with the priority byte rescaled to the host's
 * scale. Nothing of either game is copied into this file: the headers are read at run time.
 *
 * Mailbox: EWRAM 0x0203FF00-0x0203FF0F (top 4 KiB of EWRAM, which only the kernel front end uses, and only while no
 * engine runs). Header copies: 0x0203FF10 + 16 * slot (8 slots, up to 2 track pointers each).
 *   [0] command, written last by the check:
 *         1  xs_play([1])              built-in sound n = 0, 1, 2 (see the tables below)
 *         2  play foreign id [1] | [2] << 8 from the foreign game's own sound table on host slot [3]
 *   [4] status 1 started, 2 lost on priority, 3 refused (track count), 4 bad argument
 *   [5] host priority written into the header copy, [6] tracks in the foreign header, [7] slot's track capacity,
 *   [8..11] header copy address, [12] must be 0x58 ('X') for a command to run, [13] engine (0xF0 Fusion, 0xA0 Aria)
 *   [3] holds the slot used. Then [12] = 0 and last [0] = 0: the check polls [0] == 0. */

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;

#define BOX ((volatile u8 *)0x0203FF00u)
#define COPY(slot) ((u8 *)(0x0203FF10u + 16u * (slot)))
#define COPY_MAX_TRACKS 2u

/* ---- Fusion engine symbols (vanilla, symbols.txt) ---- */
extern volatile short xs_f_gMainGameMode;
extern volatile u8 xs_f_gDisableSoftReset;
extern volatile u16 xs_f_gButtonInput;
extern const u32 xs_f_sMusicTrackDataRom[];   /* 8 x 12 B: pTrack, pVariables, u16 maxAmountOfTracks, u16 */
extern const u32 xs_f_sSoundDataEntries[];    /* 745 x 8 B: header, u16 group, u16 group */
extern void xs_f_InitTrack(void *track, const u8 *header);
/* Fusion headers, played by Aria (Fusion half, vanilla = combined address). */
extern const u8 xs_f_hdr_beam[], xs_f_hdr_jump[], xs_f_hdr_hurt[];

/* ---- Aria engine symbols (vanilla, translated by the build) ---- */
extern const u32 xs_a_gMPlayTable[];          /* 8 x 12 B: info, tracks, u8 numTracks, ... */
extern const u32 xs_a_gSongTable[];           /* 495 x 8 B: header, u16 ms, u16 me */
extern void xs_a_MPlayStart(void *info, const u8 *header);
/* Aria headers, played by Fusion (relocated Aria half). */
extern const u8 xs_a_hdr_swing[], xs_a_hdr_jump[], xs_a_hdr_voice402[];

#define FUSION_SOUNDS 745u
#define ARIA_SONGS 495u

/* Priority scales (port-cross-sound.md section 2): Aria effects 40-100, Fusion effects 128-255. Linear map. */
static u32 aria_prio_from_fusion(u32 p)
{
    if (p < 128)
        p = 128;
    return 40 + (p - 128) * 60 / 127;
}

static u32 fusion_prio_from_aria(u32 a)
{
    u32 p;
    if (a < 40)
        a = 40;
    if (a > 100)
        a = 100;
    p = 128 + (a - 40) * 127 / 60;
    return p > 255 ? 255 : p;
}

static void put32(volatile u8 *b, u32 v)
{
    b[0] = (u8)v; b[1] = (u8)(v >> 8); b[2] = (u8)(v >> 16); b[3] = (u8)(v >> 24);
}

/* Copy a song header (8 + 4 * ntracks bytes) to the slot's buffer with a new priority. */
static u8 *header_copy(unsigned slot, const u8 *h, u32 ntracks, u32 prio)
{
    u8 *c = COPY(slot);
    u32 i;
    for (i = 0; i < 8 + 4 * ntracks; i++)
        c[i] = h[i];
    c[0] = (u8)ntracks;
    c[2] = (u8)prio;
    return c;
}

#define XS_MAGIC 0x58 /* 'X' in [12]: a command counts only with it (Fusion boots with this area 0xFF-filled) */

static void finish(u32 status, u32 engine)
{
    BOX[12] = 0;
    BOX[4] = (u8)status;
    BOX[13] = (u8)engine;
    BOX[0] = 0;
}

/* ================= Aria host: Fusion sounds through MPlayStart ================= */
/* Built-in table: Fusion beam 0xC8, jump 0x7E, hurt 0x88 on the players Soma uses for swing (2), jump (4), voice (6). */
static const u8 *aria_builtin_header(unsigned n)
{
    return n == 0 ? xs_f_hdr_beam : n == 1 ? xs_f_hdr_jump : xs_f_hdr_hurt;
}
static const u8 aria_builtin_player[3] = {2, 4, 6};

#define MUSICPLAYER_STATUS_TRACK 0x0000FFFFu
#define MUSICPLAYER_STATUS_PAUSE 0x80000000u

static u32 aria_start(unsigned player, const u8 *h)
{
    const u32 *e = &xs_a_gMPlayTable[player * 3];
    u8 *info = (u8 *)e[0];
    u32 cap = e[2] & 0xFF;                       /* numTracks */
    u32 ntr = h[0], use = ntr < cap ? ntr : cap; /* MPlayStart clamps the same way */
    u32 prio = aria_prio_from_fusion(h[2]);
    u32 status = *(volatile u32 *)(info + 4);
    const u8 *cur = *(const u8 *const *)info;    /* songHeader */
    u8 *copy;
    BOX[5] = (u8)prio; BOX[6] = (u8)ntr; BOX[7] = (u8)cap;
    put32(BOX + 8, 0);
    if (use > COPY_MAX_TRACKS || use == 0)
        return 3;
    /* StartSong's rule (cvaos code_080D73B8.c): paused, or idle, or playing priority <= new. */
    if (!(status & MUSICPLAYER_STATUS_PAUSE) && (status & MUSICPLAYER_STATUS_TRACK) && cur && cur[2] > prio)
        return 2;
    copy = header_copy(player, h, use, prio);
    put32(BOX + 8, (u32)copy);
    xs_a_MPlayStart(info, copy);
    return 1;
}

void xs_aria_step(void)
{
    u32 cmd = BOX[0], st = 4;
    if (!cmd || BOX[12] != XS_MAGIC)
        return;
    if (cmd == 1 && BOX[1] < 3) {
        BOX[3] = aria_builtin_player[BOX[1]];
        st = aria_start(BOX[3], aria_builtin_header(BOX[1]));
    } else if (cmd == 2) {
        u32 id = BOX[1] | (u32)BOX[2] << 8;
        if (id < FUSION_SOUNDS && BOX[3] < 8)
            st = aria_start(BOX[3], (const u8 *)xs_f_sSoundDataEntries[id * 2]);
    }
    finish(st, 0xA0);
}

/* ================= Fusion host: Aria sounds through InitTrack ================= */
/* Built-in table: Aria swing 201, jump 185, voice 402 on Fusion groups 3 (weapons), 2 (movement), 7 (least used). */
static const u8 *fusion_builtin_header(unsigned n)
{
    return n == 0 ? xs_a_hdr_swing : n == 1 ? xs_a_hdr_jump : xs_a_hdr_voice402;
}
static const u8 fusion_builtin_group[3] = {3, 2, 7};

static u32 fusion_start(unsigned group, const u8 *h)
{
    const u32 *e = &xs_f_sMusicTrackDataRom[group * 3];
    u8 *track = (u8 *)e[0];
    u32 cap = e[2] & 0xFFFF;                     /* maxAmountOfTracks */
    u32 ntr = h[0];
    u32 prio = fusion_prio_from_aria(h[2]);
    u8 *copy;
    BOX[5] = (u8)prio; BOX[6] = (u8)ntr; BOX[7] = (u8)cap;
    put32(BOX + 8, 0);
    /* The hazard (port-cross-sound.md section 1): InitTrack zero-fills 0x50 * tracks bytes of track variables and
     * never reads the group's maxAmountOfTracks. Refuse, do not clamp: a clamped song may need its other tracks. */
    if (ntr == 0 || ntr > cap || ntr > COPY_MAX_TRACKS)
        return 3;
    /* InitTrack's own rule on a checked group (flag at track +0x1D): skip if current priority (track byte 3) > new.
     * Re-done here only to report it; InitTrack applies it itself. */
    if ((track[0] & 2) && track[0x1D] && track[3] > prio)
        return 2;
    copy = header_copy(group, h, ntr, prio);
    put32(BOX + 8, (u32)copy);
    xs_f_InitTrack(track, copy);
    return 1;
}

#define GAME_MODE_SOFT_RESET 2
#define SOFTRESET_KEYS 0x000F

/* Replaces Fusion's SoftresetCheck (mf src/softreset.c), which is re-done exactly at the end. */
void xs_fusion_softreset_check(void)
{
    u32 cmd = BOX[0], st = 4;
    if (cmd && BOX[12] == XS_MAGIC) {
        if (cmd == 1 && BOX[1] < 3) {
            BOX[3] = fusion_builtin_group[BOX[1]];
            st = fusion_start(BOX[3], fusion_builtin_header(BOX[1]));
        } else if (cmd == 2) {
            u32 id = BOX[1] | (u32)BOX[2] << 8;
            if (id < ARIA_SONGS && BOX[3] < 8)
                st = fusion_start(BOX[3], (const u8 *)xs_a_gSongTable[id * 2]);
        }
        finish(st, 0xF0);
    }
    if (xs_f_gMainGameMode != GAME_MODE_SOFT_RESET && !xs_f_gDisableSoftReset
        && (xs_f_gButtonInput & SOFTRESET_KEYS) == SOFTRESET_KEYS)
        xs_f_gMainGameMode = GAME_MODE_SOFT_RESET;
}
