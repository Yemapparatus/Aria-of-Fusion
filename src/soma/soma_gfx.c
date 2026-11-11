/* Soma unit (copied from the test unit soma-all). soma-all: copied from soma-hero, driven by soma-all's soma.c (moves, weapon classes). Slide draws the
 * crouch animation and back-dash the walk-stop animation (nearest found; Aria's own ones not located). Every weapon
 * class draws the swing animation and the short-sword sheet. Original header follows.
 * Soma on the station drawn as himself (docs/design/port-soma-hero.md). Built from soma-gfx (the frame
 * format, the two 64 x 32 OAM parts) and driven by soma-proto's state (soma.c in this unit), not by Samus's pose.
 *
 * Animation numbers are indices into Aria's animation list (vanilla 0x08639660), measured by watching Aria play each
 * move (tools/spikes/soma-hero/aria_anims.py): 0 stand, 1 walk, 26 walk start, 25 walk stop, 24 turn, 50 jump
 * take-off, 12 rising, 13 falling, 4 swing, 5 swing recovery, 9 crouch down, 2 crouching, 10 stand up.
 * An animation is {u16 count, u16 flags} then count x {u8 frame, u8 duration, u16 flags}.
 *
 * The starting short sword (tools/spikes/soma-hero/aria_weapon.py): Aria loads a 16 x 4 tile sheet once into OBJ tiles
 * 0x310-0x37F and draws one OAM entry per swing step with palette row 1. The sheet is the 2 KiB blob at vanilla
 * 0x081AC550 (blob 4 of report 10's list, after its 4-byte header); its palette is 16 colours at vanilla 0x082098BC.
 * Columns 0-7 of the sheet are copied to OBJ tiles 0x18-0x1F, 0x38-0x3F (sheet rows 0-1) and, since soma-fix,
 * 0x10-0x17, 0x30-0x37 (rows 2-3; see sheet_tile). The HUD's tiles 0x50-0x7F are left alone. */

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
extern const u8 sa_aria_sword_sheet[];
extern const u16 sa_aria_sword_palette[];
extern volatile u16 sa_gSamusPalette[48];
extern volatile u16 sa_gSamusPaletteLength;
extern volatile u8 sa_gFrameCounter8Bit;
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
#define W_CLS (*(volatile u8 *)0x03006041)
#define S_CROUCH (S_MOVE == 1 || S_MOVE == 2)

struct Anim {               /* soma-all: at 0x03006070 (0x03006040 is the weapon state), after soma.c's state; same ASSUMED-free range */
    u8 anim, entry, timer, frame;
    u8 wasGrounded, lastDir, airTime, crouched;
    u16 drawn;              /* frames drawn (debug) */
    u8 lastAnim, pad;
    u8 copied;              /* +0C soma-fix: frame number whose tiles are in VRAM, 0xFF none */
    u8 sheet;               /* +0D soma-fix: 1 while the sword sheet is in VRAM */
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
       AN_RISE = 12, AN_FALL = 13, AN_HURT = 14, AN_TURN = 24, AN_STOP = 25, AN_START = 26, AN_TAKEOFF = 50 };

static const u8 *anim_ptr(unsigned n)
{
    /* In the combined image the list's pointers are already relinked to the Aria half (read at run time:
     * tools/spikes/soma-hero/aria_anims.py found the entity's pointer 0x08A2A7B8 in the list as stored). */
    return (const u8 *)sa_aria_anim_list[n];
}

static unsigned anim_count(unsigned n) { const u8 *a = anim_ptr(n); return a[0] | a[1] << 8; }
static unsigned anim_done(void) { return A.entry >= anim_count(A.anim); }

static void play(unsigned n)
{
    if (A.anim == n)
        return;
    A.anim = n;
    A.entry = 0;
    A.timer = 0;
}

/* Choose the animation from Soma's own state. One-shot animations (start, stop, turn, take-off, swing, crouch down,
 * stand up) run to their end and then hand over; stand and walk loop. */
#define S_FORCE (SOMA[0x3C])     /* soma-fix, test only: non-zero = draw Aria animation S_FORCE - 1 (survey) */

static void choose(void)
{
    unsigned dir = DIR & 0x30, moving = S_VX != 0 && !S_KNOCK, a = A.anim;
    int oneshot_running = (a == AN_START || a == AN_STOP || a == AN_TURN || a == AN_TAKEOFF || a == AN_SWING
                           || a == AN_SWING_END || a == AN_CROUCH_DOWN || a == AN_STAND_UP) && !anim_done();
    if (S_FORCE) {
        play(S_FORCE - 1u);
    } else if (POSE == SPOSE_DYING) {
        play(AN_STAND);                      /* dying: standing while Fusion's sequence runs (the falling frames
                                              * show a stray piece at his feet in this layout; see port-soma-all.md) */
    } else if (S_KNOCK || (a == AN_HURT && !anim_done())) {
        play(AN_HURT);                       /* soma-fix: Aria's own hurt animation (14, measured: tools/spikes/
                                              * soma-all/aria_hurt.py), played to its end (27 frames in Aria) */
    } else if (S_MOVE == 3) {
        play(AN_STOP);                       /* back-dash: nearest animation (walk stop) */
    } else if (S_ATTACK) {
        play(AN_SWING);
    } else if (a == AN_SWING && anim_done()) {
        play(AN_SWING_END);
    } else if (!S_GROUNDED) {
        if (A.wasGrounded && S_VY < 0)
            play(AN_TAKEOFF);
        else if (!(a == AN_TAKEOFF && !anim_done()))
            play(S_VY < 0 ? AN_RISE : AN_FALL);
    } else if (S_CROUCH) {
        if (a != AN_CROUCH && a != AN_CROUCH_DOWN)
            play(AN_CROUCH_DOWN);
        else if (a == AN_CROUCH_DOWN && anim_done())
            play(AN_CROUCH);
    } else if (a == AN_CROUCH || a == AN_CROUCH_DOWN) {
        play(AN_STAND_UP);
    } else if (moving && dir != A.lastDir && A.lastDir) {
        play(AN_TURN);
    } else if (oneshot_running && a != AN_TAKEOFF && a != AN_SWING) {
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
    A.lastDir = dir;
}

static void step(void)
{
    const u8 *p = anim_ptr(A.anim);
    unsigned n = p[0] | p[1] << 8, e;
    if (n == 0)
        return;
    if (A.entry >= n)
        A.entry = (A.anim == AN_STAND || A.anim == AN_WALK || A.anim == AN_CROUCH) ? 0 : n;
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
 * each of the 8 rows is compared with the source. The sword sheet is copied once per take-over and re-checked the
 * same way. The palette is written only when Fusion asks (update_palette), from gSamusPalette, which
 * soma_update_graphics fills with his colours and Fusion's effects: so Fusion's door fades (which run with
 * update_palette 0 and fade the palette RAM) now reach him. */
static const u32 *frame_src(unsigned n)
{
    return (const u32 *)(sa_aria_soma_pages + (n >> 2) * 0x2004 + 4 + (n & 1) * 0x100 + ((n >> 1) & 1) * 0x1000);
}

static unsigned frame_tile(unsigned r) { return r < 4 ? 32 * r : 8 + 32 * (r - 4); }

/* soma-fix: where row r, column c of the sword sheet lives in OBJ VRAM. soma-hero put rows 2-3 at tiles 0x58 and 0x78,
 * which are the HUD's missile counter (0x58-0x59 icon, 0x78-0x79 digits): the HUD and the blade overwrote each other.
 * Rows 0-1 stay at 0x18 and 0x38 (columns 24-31 of rows 0-1); rows 2-3 move to 0x10 and 0x30 (columns 16-23 of rows
 * 0-1, where Samus's legs go: not written while he is the hero). Every blade piece lies in one sheet row or in rows
 * 0-1, so the OAM tile number is sheet_tile of the piece's top-left tile. */
static unsigned sheet_tile(unsigned r, unsigned c) { return r < 2 ? 0x18 + 32 * r + c : 0x10 + 32 * (r - 2) + c; }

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
        for (r = 0; r < 8; r++) {
            volatile u32 *dst = VRAM_OBJ + frame_tile(r) * 8;
            const u32 *s = src + r * (0x200 / 4);
            for (w = 0; w < 0x100 / 4; w++)
                dst[w] = s[w];
        }
        A.copied = n;
        A.copies++;
    }
    ok = A.sheet;
    for (r = 0; ok && r < 4; r++)
        ok = VRAM_OBJ[sheet_tile(r, 0) * 8] == ((const u32 *)(sa_aria_sword_sheet + r * 0x200))[0];
    if (!ok) {
        for (r = 0; r < 4; r++) {                  /* sword sheet columns 0-7, row r -> sheet_tile(r, 0) */
            volatile u32 *dst = VRAM_OBJ + sheet_tile(r, 0) * 8;
            const u32 *s = (const u32 *)(sa_aria_sword_sheet + r * 0x200);
            for (w = 0; w < 0x100 / 4; w++)
                dst[w] = s[w];
        }
        A.sheet = 1;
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
 * over the counter's 60 frames. Row 1 holds the sword's palette. Colours of the effects are ours (ASSUMED look). */
extern void soma_resolve(void);

void soma_update_graphics(void)
{
    unsigned i, pose = sa_gSamusData[1], k = 0;
    u16 to = 0x7FFF;
    sa_SamusUpdateGraphics();
    soma_resolve();             /* hero.c: the first room load of a start-up decides the hero before any drawing */
    if (!S_ON)
        return;
    if (pose == SPOSE_DYING) {
        k = COUNTER >= 60 ? 32 : (COUNTER * 32) / 60;
        if (!COUNTER && INVINC && (sa_gFrameCounter8Bit & 3) <= 1)
            k = 20;
    } else if (pose == SPOSE_FROZEN || pose == SPOSE_FROZEN_AND_FALLING) {
        to = 0x7F94;          /* pale ice blue */
        k = 18;
    } else if (INVINC && (sa_gFrameCounter8Bit & 3) <= 1) {
        k = 20;
    }
    for (i = 0; i < 16; i++) {
        sa_gSamusPalette[i] = k ? blend(sa_aria_soma_palette[i], to, k) : sa_aria_soma_palette[i];
        sa_gSamusPalette[16 + i] = k ? blend(sa_aria_sword_palette[i], to, k) : sa_aria_sword_palette[i];
    }
    sa_gSamusPalette[0] = sa_aria_soma_palette[0];
    sa_gSamusPalette[16] = sa_aria_sword_palette[0];
    sa_gSamusPaletteLength = 64;
}

/* The sword's OAM per swing frame, measured in Aria facing left (aria_weapon.py): from frame `from` on, tile (in the
 * Aria sheet: column + 32 * row), shape, size, width, and the offset of its top-left corner from Soma's top part. */
static const struct { u8 from, tile, shape, size, w; signed char dx, dy; } SWING[] = {
    {0, 0x00, 0, 1, 16, 42, 11},    /* 0x310 16 x 16 */
    {1, 0x42, 1, 1, 32, 28, 17},    /* 0x352 32 x 8 */
    {3, 0x02, 1, 1, 32, -10, 15},   /* 0x312 */
    {6, 0x22, 1, 1, 32, -15, 17},   /* 0x332 */
    {12, 0x40, 1, 0, 16, 11, 20},   /* 0x350 16 x 8 */
    {17, 0x60, 1, 0, 16, 33, 20},   /* 0x370 */
};
#define SWING_LEN 24

void sa_hero_draw(void)
{
    unsigned slot, prio, p, need;
    if (!S_ON) {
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
    int y = (YPOS >> 2) - (sa_gBg1YPosition >> 2) + 2 - 64 + SOMA_FEET_DROP;
    unsigned left = (DIR & 0x20) != 0, hflip = left ? 1u << 12 : 0;
    choose();
    step();
    A.drawn++;
    /* soma-fix: OAM rule. Fusion's OAM buffer has 128 entries; he needs 2 (3 with the blade). Nothing is written past
     * entry 127: without room for his body he is not drawn this frame, without room for the blade it is left out.
     * soma-fix: no blink; the invincibility flash is in his palette (soma_update_graphics), as Fusion does it. */
    need = 2;
    if (slot + need > 128)
        return;
    for (p = 0; p < 2; p++) {
        u16 *o = sa_gOamData + 4 * (slot + p);
        o[0] = ((y + 32 * p) & 0xFF) | (1u << 14);
        o[1] = (x & 0x1FF) | hflip | (3u << 14);
        o[2] = (8 * p) | (prio << 10);
    }
    slot += 2;
    if (S_ATTACK && slot < 128) {
        /* Swing clock from soma.c's attack counter (24 frames, counting down). */
        static const u8 total[3] = { 30, 34, 36 };      /* soma.c sProf[].total per class */
        unsigned t = (S_ATTACK - 1) * SWING_LEN / total[W_CLS < 3 ? W_CLS : 0], i, k = 0;
        if (t < SWING_LEN) {
            for (i = 0; i < sizeof SWING / sizeof SWING[0]; i++)
                if (t >= SWING[i].from)
                    k = i;
            {
                int wx = left ? x + SWING[k].dx : x + 64 - SWING[k].dx - SWING[k].w;
                int wy = y + SWING[k].dy;
                u16 *o = sa_gOamData + 4 * slot;
                o[0] = (wy & 0xFF) | (SWING[k].shape << 14);
                o[1] = (wx & 0x1FF) | hflip | (SWING[k].size << 14);
                o[2] = sheet_tile(SWING[k].tile >> 5, SWING[k].tile & 31) | (prio << 10) | (1u << 12);
                slot++;
            }
        }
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
