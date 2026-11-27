/* front.c - the kernel's new/continue screen and the kernel's "no engine alive" context.
 *
 * kfront_main runs after kernel_front_entry (handover.s) has quiesced the machine exactly as a hand-over does
 * (interrupts off, DMA, sound and timers stopped, display black without forced blank, palette, VRAM and OAM zeroed,
 * the IWRAM top zeroed) and given it a stack in the top of EWRAM. No engine is alive, so it uses the top 4 KiB of
 * EWRAM freely (KFRONT_RAM); kernel_launch zeroes that area again and leaves through kernel_handover, so an engine
 * entered from here starts from the same machine state as after a crossing.
 *
 * Requests:
 *   KFRONT_POWER_ON, KFRONT_RESET  the screen (front-end images only: kernel_boot and kernel_reset_entry of other
 *                                  images never come here)
 *   KFRONT_RESTORE                 death: restore the active file's checkpoint and enter it, no screen
 *
 * The screen (docs/design/m6-title-screen.md): first the title -- the lead's art, its PRESS START blinking -- and
 * START (or A) goes on to the files; B there goes back. Mode 0, three layers:
 *   BG1  the art: 8bpp tiles from the title-art blob at AOF_FRONT_ART (tools/title_art.py) in character block 1,
 *        map in screen block 30, palette entries 64 and up; priority 2. On the title at full brightness, behind
 *        the files at DIM/16 (a palette write). The PRESS START box swaps between the art's own tiles and the
 *        blob's box tiles (the art without it): on for 40 frames and off for 24 on the title, off behind the files.
 *   BG2  the panels behind the files and the choices: nine 4bpp frame tiles made at run time (character block 0,
 *        after the font), map in screen block 29, palette bank 3, scrolled 4 pixels right and down so a frame runs
 *        between the text rows; priority 1; alpha-blended over BG1 (EVA/EVB below). Off on the title.
 *   BG0  the text: the kernel's own font (font.c) made bold with a shadow, 4bpp in character block 0, tile n the
 *        character 32 + n, map in screen block 31; palette bank 0 normal, 1 selected (and the heading), 2 dim.
 * Without a valid blob (never in a front-end image) the screen is the text on black, as before the title.
 * Frame pacing: BIOS Halt until VBlank with IME = 0 (kfront_wait_vblank, front_core.s); no interrupt handler is
 * installed. Keys: KEYINPUT sampled once a frame; a key counts when it goes down, keys held when the screen starts
 * are ignored until released; the d-pad repeats after 20 frames, then every 6. Design and tests:
 * docs/design/m1-front-end.md, "The screen", and docs/design/m6-title-screen.md. */
#include "kernel_front.h"

#define REG16(a) (*(volatile u16 *)(a))
#define REG_DISPCNT 0x04000000u
#define REG_BG0CNT 0x04000008u
#define REG_BG1CNT 0x0400000Au
#define REG_BG2CNT 0x0400000Cu
#define REG_BG2HOFS 0x04000018u
#define REG_BG2VOFS 0x0400001Au
#define REG_BLDCNT 0x04000050u
#define REG_BLDALPHA 0x04000052u
#define REG_KEYINPUT 0x04000130u
#define PALRAM ((volatile u16 *)0x05000000u)
#define VRAM16 ((volatile u16 *)0x06000000u)
#define VRAM32 ((volatile u32 *)0x06000000u)
#define SCREEN_BLOCK 31u
#define MAP_VRAM ((volatile u16 *)(0x06000000u + SCREEN_BLOCK * 0x800u))
#define DISPCNT_BG0 0x0100u
#define DISPCNT_BG1 0x0200u
#define DISPCNT_BG2 0x0400u
#define BGCNT_8BPP 0x0080u

/* m6: the art (BG1) and the panels (BG2). */
#define ART_CHAR_BLOCK 1u
#define ART_SCREEN_BLOCK 30u
#define PANEL_SCREEN_BLOCK 29u
#define ART_TILES32 ((volatile u32 *)(0x06000000u + ART_CHAR_BLOCK * 0x4000u))
#define ART_MAP ((volatile u16 *)(0x06000000u + ART_SCREEN_BLOCK * 0x800u))
#define PANEL_MAP ((volatile u16 *)(0x06000000u + PANEL_SCREEN_BLOCK * 0x800u))
#define PANEL_TILE0 KFONT_GLYPHS          /* the nine frame tiles follow the font in character block 0 */
#define PANEL_SCROLL 4u                   /* BG2 scrolled right and down: a frame runs between the text rows */
#define PANEL_ROWS 21u                    /* map rows BG2 shows, scrolled */
#define DIM 5u                            /* the art behind the files: each channel times 5/16 */
#define BLEND_EVA 12u                     /* the panels over the art: 12/16 of the panel, 5/16 of the art */
#define BLEND_EVB 5u
#define BLINK_PERIOD 64u                  /* PRESS START: on for BLINK_ON frames of every 64 */
#define BLINK_ON 40u
#define FRONT_ART_MAGIC 0x54464F41u       /* "AOFT" (tools/title_art.py) */
#define FRONT_ART_VERSION 1u

/* The title-art blob (tools/title_art.py, which documents it), at the start of layout.json region front_art. */
struct front_art {
    u32 magic;
    u16 version, colours, first, tiles;
    u8 box_x, box_y, box_w, box_h;
    u32 off_palette, off_tiles, off_box, size;
};
#define ART ((const struct front_art *)AOF_FRONT_ART)

/* m6: the title's music (docs/design/m6-title-screen.md section 6). Each game's own sound driver, started and run
 * by the screen while no engine is alive: its RAM (IWRAM below 0x03007E00) is free then. Which one is rolled. */
extern void kf_fusion_audio_init(void);               /* mf InitializeAudio */
extern void kf_fusion_play_music(u32 track, u32 prio); /* mf PlayMusic */
extern void kf_fusion_update_audio(void);             /* mf UpdateAudio */
extern void kf_aria_audio_init(void);                 /* cvaos InitializeAudio */
extern void kf_aria_play_song(u32 song);              /* cvaos PlaySong */
extern void kf_aria_audio_frame(void);                /* cvaos AudioVSync: m4aSoundMain, the players' volumes */
extern void kf_aria_sound_vsync(void);                /* cvaos m4aSoundVSync */
extern const u32 kf_aria_mplay_table[];               /* cvaos gMPlayTable: info, tracks, count, 12 B a player */
#define THEME_NONE 0u
#define THEME_FUSION 1u
#define THEME_ARIA 2u
#define FUSION_TITLE_MUSIC 0x4Au          /* mf MUSIC_TITLE, as its title screen plays it (title_screen.c) */
#define FUSION_TITLE_PRIORITY 16u
#define ARIA_TITLE_SONG 27u               /* cvaos MUS_27, as its title screen plays it (GameModeTitleScreenUpdate) */
#define FUSION_FRAME16 0x03000002u        /* mf gFrameCounter16Bit (IWRAM), left by Fusion before a soft reset */
#define ARIA_FRAME 0x02000000u            /* cvaos gEwramData->frameCounter, left by Aria before one */
#define IWRAM_FREE_END 0x03007E00u        /* the IWRAM below the stacks and the BIOS words */
#define IE_VBLANK 0x0001u
#define IE_DMA2 0x0400u
#define REG_SOUNDCNT_L 0x04000080u
#define REG_SOUNDCNT_H 0x04000082u
#define REG_SOUNDCNT_X 0x04000084u
#define REG_DMA1CNT_H 0x040000C6u
#define REG_DMA2CNT_H 0x040000D2u
#define REG_TM0CNT_H 0x04000102u

#define KEY_A 0x0001u
#define KEY_B 0x0002u
#define KEY_START 0x0008u
#define KEY_RIGHT 0x0010u
#define KEY_LEFT 0x0020u
#define KEY_UP 0x0040u
#define KEY_DOWN 0x0080u
#define KEY_DPAD 0x00F0u
#define KEY_ALL 0x03FFu
#define REPEAT_FIRST 20u
#define REPEAT_NEXT 6u

#define COLS 30u
#define ROWS 20u
#define MAP_W 32u

#define PAL_TEXT 0u
#define PAL_SELECTED 1u
#define PAL_DIM 2u
#define PAL_PANEL 3u

enum { LEVEL_FILES, LEVEL_ACTIONS, LEVEL_CONFIRM, LEVEL_HERO, LEVEL_TITLE };
enum { ACT_NONE, ACT_CONTINUE, ACT_NEW, ACT_ERASE };
enum { NOTE_NONE, NOTE_ERASED };

/* The state block at KFRONT_RAM. Offsets are part of the test contract (tools/emu_checks/frontend_common.py). */
struct kfront {
    u32 magic;              /* 0x00 KFRONT_MAGIC once the screen is up */
    u8 request;             /* 0x04 KFRONT_* */
    u8 level;               /* 0x05 LEVEL_* */
    u8 file;                /* 0x06 file the cursor is on (0, 1) */
    u8 cursor;              /* 0x07 cursor in the action list or the confirmation (0 = NO, 1 = YES) */
    u8 confirm;             /* 0x08 the action being confirmed */
    u8 nopts;               /* 0x09 */
    u8 opts[3];             /* 0x0A ACT_* */
    u8 note;                /* 0x0D NOTE_* */
    u8 dirstate;            /* 0x0E directory state bits when the screen was drawn */
    u8 shown;               /* 0x0F 1 once the screen has been switched on */
    u16 held;               /* 0x10 keys this frame */
    u16 prev;               /* 0x12 keys last frame */
    u16 rep;                /* 0x14 d-pad repeat counter */
    u8 hero;                /* 0x16 the hero chosen for New (0 Samus, 1 Soma; 0xFF until chosen) */
    u8 pad;                 /* 0x17 */
    u32 frames;             /* 0x18 frames since the screen was switched on */
    u32 entry;              /* 0x1C the entry id handed to kernel_launch (0 until then) */
    struct ksave_view files[KERNEL_SAVE_FILES];   /* 0x20, 6 bytes each */
    u8 drawn;               /* 0x2C m6: the level the layers, the panels and the art's palette are set for, + 1 */
    u8 box_on;              /* 0x2D m6: PRESS START is shown (the art's own tiles in the box) */
    u8 theme;               /* 0x2E m6: THEME_* rolled for this screen */
    u8 playing;             /* 0x2F m6: its driver runs (0 again once the choice has stopped it) */
    u32 roll;               /* 0x30 m6: the roll's value; its top bit chose the theme */
    u32 seq;                /* 0x34 m6: the directory's write counter it started from */
};
_Static_assert(sizeof(struct kfront) <= 0x80, "state block");
#define KF ((struct kfront *)KFRONT_RAM)
#define MAPBUF ((u16 *)(KFRONT_RAM + 0x80u))   /* 32 x 20 entries, 0x500 bytes */
#define FRONT_AREA_END (KFRONT_RAM + 0x80u + MAP_W * ROWS * 2u)


/* m6: the roll. The GBA has no source of chance at power-on (an emulator starts every power-on alike), so it starts
 * from what changes as the adventure is played: the directory's write counter, and the frame counters a game left in
 * RAM before a soft reset (0 at power-on in mGBA; whatever the RAM holds on hardware). Mixed, then the top bit. */
static u32 theme_roll(void)
{
    struct kfront *k = KF;
    u32 x;
    k->seq = ksave_seq();
    x = k->seq * 0x9E3779B1u;
    x ^= *(volatile u32 *)ARIA_FRAME;
    x ^= (u32)*(volatile u16 *)FUSION_FRAME16 << 8;
    x ^= x >> 15;
    x *= 0x2C1B3C6Du;
    x ^= x >> 12;
    x *= 0x297A2D39u;
    x ^= x >> 15;
    k->roll = x;
    return (x >> 31) ? THEME_ARIA : THEME_FUSION;
}

/* m6: start the rolled game's driver and its title music. IWRAM below the stacks is cleared first, as each game's
 * own start-up clears it, so the driver starts from what it finds at power-on whatever ran before. Fusion's driver
 * then needs the DMA 2 interrupt (its handler restarts the PCM DMA; front_core.s kfront_irq); Aria's m4a needs none
 * (m4aSoundVSync restarts it, called below at every VBlank). */
static void sound_start(void)
{
    struct kfront *k = KF;
    volatile u32 *w;
    k->theme = (u8)theme_roll();
#ifdef AOF_KFRONT_TEST_THEME                    /* TEST ONLY: the theme forced (1 Fusion, 2 Aria) */
    k->theme = AOF_KFRONT_TEST_THEME;
#endif
#ifdef AOF_KFRONT_TEST_NO_MUSIC                 /* TEST ONLY: the screen as it was before its music (m6) */
    return;
#endif
    for (w = (volatile u32 *)0x03000000u; (u32)w < IWRAM_FREE_END; w++)
        *w = 0;
    if (k->theme == THEME_FUSION) {
        kf_fusion_audio_init();
        kf_fusion_play_music(FUSION_TITLE_MUSIC, FUSION_TITLE_PRIORITY);
        kfront_irq_on(IE_VBLANK | IE_DMA2);
    } else {
        kf_aria_audio_init();
        kf_aria_play_song(ARIA_TITLE_SONG);
    }
    k->playing = 1;
}

/* m6: the frame's sound work. At the VBlank, before anything else: Aria's DMA restart. After the VRAM work: the
 * driver's frame (Fusion's tracks and mixer; Aria's mixer and volumes). */
static void sound_vblank(void)
{
    if (KF->playing && KF->theme == THEME_ARIA)
        kf_aria_sound_vsync();
}

static void sound_frame(void)
{
    if (!KF->playing)
        return;
    if (KF->theme == THEME_FUSION)
        kf_fusion_update_audio();
    else {
        kf_aria_audio_frame();
#ifndef AOF_KFRONT_TEST_NO_LOOP
        /* The lead, 2026-11-16: "Music doesn't loop on title screen". Aria's song 27 ends: its seven tracks reach
         * FINE with no GOTO back (read from the image), and Aria's own title moves on before it ends. Fusion's title
         * song loops by itself (each track's GOTO before its FINE). So when Aria's player 0, having run (its clock
         * above 0), has no track left alive, the song starts again. AOF_KFRONT_TEST_NO_LOOP is the check's breakage. */
        {
            volatile u8 *info = (volatile u8 *)kf_aria_mplay_table[0];
            u32 st = *(volatile u32 *)(info + 4);
            if (*(volatile u32 *)(info + 0x0C) && (!(st & 0xFFFFu) || (st & 0x80000000u)))
                kf_aria_play_song(ARIA_TITLE_SONG);
        }
#endif
    }
}

static void wait_vblank(void)
{
    if (KF->playing && KF->theme == THEME_FUSION)
        kfront_wait_vblank_irq();
    else
        kfront_wait_vblank();
}

/* m6: silence, before the choice's save work (which may take frames, while nothing would restart the PCM DMA) and
 * the hand-over (which stops it all again), in the hand-over's own order (handover.s step 3): the DMAs, then both
 * FIFOs reset and the routing cleared while the master enable is still on, then the master. go_black calls it at
 * the start of a VBlank: stopped at whatever cycle a kernel's code happened to reach it, Fusion's driver left the
 * sound hardware so that the next game's own mixer ran one step differently (measured: soma-native's two images,
 * whose kernels differ, ended with Fusion's mixer write position 54 and 55; stopped at the VBlank, 55 in both, and
 * the same after a title of any length, 0 to 8 frames longer). Then the IWRAM the driver used is cleared again, so
 * what a game finds there does not depend on how long the title ran: Fusion's own start-up keeps parts of
 * gMusicInfo. */
static void sound_stop(void)
{
    struct kfront *k = KF;
    volatile u32 *w;
    if (!k->playing)
        return;
#ifdef AOF_KFRONT_TEST_NO_SOUND_STOP            /* TEST ONLY: the driver left running into the save work */
    return;
#endif
    if (k->theme == THEME_FUSION)
        kfront_irq_off();
    REG16(REG_DMA1CNT_H) = 0;
    REG16(REG_DMA2CNT_H) = 0;
    REG16(REG_SOUNDCNT_H) = 0x8800u;            /* reset FIFO A and FIFO B */
    REG16(REG_SOUNDCNT_H) = 0;
    REG16(REG_SOUNDCNT_L) = 0;
    REG16(REG_SOUNDCNT_X) = 0;                  /* master off */
    REG16(REG_TM0CNT_H) = 0;
    for (w = (volatile u32 *)0x03000000u; (u32)w < IWRAM_FREE_END; w++)
        *w = 0;
    k->playing = 0;
}

static void put(u32 x, u32 y, const char *s, u32 pal)
{
    u16 *m = MAPBUF + y * MAP_W;
    while (*s && x < COLS) {
        u32 c = (u8)*s++;
        if (c < KFONT_FIRST || c >= KFONT_FIRST + KFONT_GLYPHS)
            c = ' ';
        m[x++] = (u16)((c - KFONT_FIRST) | (pal << 12));
    }
}

/* Decimal, without a division routine (the unit links no libgcc division). */
static void put_num(u32 x, u32 y, u32 n, u32 pal)
{
    static const u32 pow10[5] = {10000, 1000, 100, 10, 1};
    char b[6];
    u32 i, j = 0;
    for (i = 0; i < 5; i++) {
        u32 d = 0;
        while (n >= pow10[i]) {
            n -= pow10[i];
            d++;
        }
        if (d || j || i == 4)
            b[j++] = (char)('0' + d);
    }
    b[j] = 0;
    put(x, y, b, pal);
}

static const char *summary(const struct ksave_view *v)
{
    if (!(v->flags & KERNEL_FILE_ADVENTURE))
        return "EMPTY";
    if (v->flags & KERNEL_FILE_SUSPEND)                /* m5 39: Continue picks this up, once */
        return "SUSPENDED";
    if (!(v->flags & KERNEL_FILE_CHECKPOINT))
        return "NOT SAVED YET";
    return (v->flags & KERNEL_FILE_CK_ARIA) ? "SAVED IN THE CASTLE" : "SAVED AT A STATION";
}

static const char *hero_name(u32 h)
{
    return h == KERNEL_HERO_SOMA ? "SOMA" : "SAMUS";
}

static const char *act_name(u32 a)
{
    return a == ACT_CONTINUE ? "CONTINUE" : a == ACT_NEW ? "NEW" : a == ACT_ERASE ? "ERASE" : "";
}

static void render(void)
{
    struct kfront *k = KF;
    u32 i, f;
    for (i = 0; i < MAP_W * ROWS; i++)
        MAPBUF[i] = 0;
    if (k->level == LEVEL_TITLE)                       /* m6: the art says it all */
        return;
    put(8, 1, "ARIA OF FUSION", PAL_SELECTED);
    for (f = 0; f < KERNEL_SAVE_FILES; f++) {
        const struct ksave_view *v = &k->files[f];
        u32 y = 4 + 4 * f, here = k->file == f;
        put(2, y, here ? ">" : " ", PAL_SELECTED);
        put(4, y, f ? "FILE 2" : "FILE 1", here ? PAL_SELECTED : PAL_TEXT);
        if (AOF_HERO_SCREEN && v->hero)
            put(12, y, hero_name(v->hero - 1u), here ? PAL_TEXT : PAL_DIM);
        put(6, y + 1, summary(v), here ? PAL_TEXT : PAL_DIM);
        if (v->flags & KERNEL_FILE_CHECKPOINT) {
            put(6, y + 2, "SAVES", PAL_DIM);
            put_num(12, y + 2, v->saves, PAL_DIM);
        } else if (v->flags & KERNEL_FILE_ADVENTURE) {
            put(6, y + 2, "CONTINUE STARTS AGAIN", PAL_DIM);
        }
    }
    if (k->note == NOTE_ERASED) {
        put(4, 12, k->file ? "FILE 2 ERASED" : "FILE 1 ERASED", PAL_DIM);
    }
    if (k->level == LEVEL_ACTIONS) {
        for (i = 0; i < k->nopts; i++) {
            u32 sel = k->cursor == i;
            put(4, 13 + i, sel ? ">" : " ", PAL_SELECTED);
            put(6, 13 + i, act_name(k->opts[i]), sel ? PAL_SELECTED : PAL_TEXT);
        }
    } else if (k->level == LEVEL_HERO) {
        put(4, 13, "WHICH HERO?", PAL_TEXT);
        for (i = 0; i < 2; i++) {
            u32 sel = k->cursor == i;
            put(4, 14 + i, sel ? ">" : " ", PAL_SELECTED);
            put(6, 14 + i, hero_name(i), sel ? PAL_SELECTED : PAL_TEXT);
        }
    } else if (k->level == LEVEL_CONFIRM) {
        if (k->confirm == ACT_ERASE) {
            put(4, 13, k->file ? "ERASE FILE 2?" : "ERASE FILE 1?", PAL_TEXT);
        } else {
            put(4, 13, k->file ? "NEW ADVENTURE IN FILE 2?" : "NEW ADVENTURE IN FILE 1?", PAL_TEXT);
        }
        put(2, 14, "ITS ADVENTURE WILL BE LOST", PAL_DIM);   /* 26 columns: 2-27, inside the panel */
        put(6, 16, k->cursor == 0 ? ">" : " ", PAL_SELECTED);
        put(8, 16, "NO", k->cursor == 0 ? PAL_SELECTED : PAL_TEXT);
        put(13, 16, k->cursor == 1 ? ">" : " ", PAL_SELECTED);
        put(15, 16, "YES", k->cursor == 1 ? PAL_SELECTED : PAL_TEXT);
    }
    put(4, 19, k->level == LEVEL_FILES ? "A: CHOOSE    B: TITLE" : "A: CHOOSE    B: BACK", PAL_DIM);
}

static void show(void)
{
    u32 i;
    for (i = 0; i < MAP_W * ROWS; i++)
        MAP_VRAM[i] = MAPBUF[i];
}

/* m6: the blob is there and is the version this code reads (always so in a front-end image: build_combined.py
 * places it). */
static u32 art_ok(void)
{
    return ART->magic == FRONT_ART_MAGIC && ART->version == FRONT_ART_VERSION && ART->tiles == COLS * ROWS
        && ART->first >= 64u && ART->first + ART->colours <= 256u;
}

/* The art's palette at dim/16 of its brightness. */
static void art_palette(u32 dim)
{
    const u16 *p = (const u16 *)((const u8 *)ART + ART->off_palette);
    u32 i;
    for (i = 0; i < ART->colours; i++) {
        u32 c = p[i];
        PALRAM[ART->first + i] = (u16)(((c & 31u) * dim >> 4) | ((((c >> 5) & 31u) * dim >> 4) << 5)
                                       | ((((c >> 10) & 31u) * dim >> 4) << 10));
    }
}

/* The PRESS START box: the art's own tiles (on) or the blob's box tiles, which hold the art without it (off). */
static void art_box(u32 on)
{
    u32 x, y;
    for (y = 0; y < ART->box_h; y++)
        for (x = 0; x < ART->box_w; x++) {
            u32 tx = ART->box_x + x, ty = ART->box_y + y;
            ART_MAP[ty * MAP_W + tx] = (u16)(on ? ty * COLS + tx : COLS * ROWS + y * ART->box_w + x);
        }
    KF->box_on = (u8)on;
}

/* One pixel of a panel three tiles square: transparent outside the frame and at its four corners, the lit edge
 * along the top and the left, the shaded one along the bottom and the right, a rim inside, then the fill. The
 * nine tiles of such a panel are its corners, edges and middle, which tile any panel two or more tiles a side. */
static u32 panel_px(u32 x, u32 y)
{
    const u32 e = 23;
    if (x == 0 || y == 0 || x == e || y == e)
        return 0;
    if ((x == 1 || x == e - 1) && (y == 1 || y == e - 1))
        return 0;
    if (y == 1 || x == 1)
        return 1;
    if (y == e - 1 || x == e - 1)
        return 2;
    if (y == 2 || x == 2 || y == e - 2 || x == e - 2)
        return 3;
    return 4;
}

/* A panel over map cells cx0..cx1, cy0..cy1 of BG2 (which is scrolled PANEL_SCROLL pixels: cell c starts at
 * screen pixel 8c - 4). */
static void panel(u32 cx0, u32 cy0, u32 cx1, u32 cy1)
{
    u32 x, y;
    for (y = cy0; y <= cy1; y++)
        for (x = cx0; x <= cx1; x++) {
            u32 tx = x == cx0 ? 0u : x == cx1 ? 2u : 1u, ty = y == cy0 ? 0u : y == cy1 ? 2u : 1u;
            PANEL_MAP[y * MAP_W + x] = (u16)((PANEL_TILE0 + ty * 3u + tx) | (PAL_PANEL << 12));
        }
}

static void display_init(void)
{
    u32 g, r, x, i;
    REG16(REG_DISPCNT) = 0;                   /* nothing drawn: black backdrop (already so after the quiesce) */
    PALRAM[0] = kfront_palette[0];
    for (r = 0; r < 3; r++)                   /* banks 0-2: text top, bottom, shadow */
        for (i = 0; i < 3; i++)
            PALRAM[16 * r + 1 + i] = kfront_palette[1 + 3 * r + i];
    for (i = 0; i < 4; i++)                   /* bank 3: the panels */
        PALRAM[16 * PAL_PANEL + 1 + i] = kfront_palette[10 + i];
    /* The font: bold (columns 1-6) in colour 1 over the top four rows and 2 below, a shadow in 3 down and right. */
    for (g = 0; g < KFONT_GLYPHS; g++) {
        u32 ink[8];
        for (r = 0; r < 8; r++) {
            u32 m = 0;
            if (r < 7)
                for (x = 0; x < 5; x++)
                    if (kfont_rows[g][r][x] == '#')
                        m |= 1u << (x + 1);
            ink[r] = m | (m << 1);
        }
        for (r = 0; r < 8; r++) {
            u32 w = 0, sh = r ? (ink[r - 1] << 1) & ~ink[r] : 0u;
            for (x = 0; x < 8; x++) {
                u32 c = (ink[r] >> x & 1u) ? (r < 4 ? 1u : 2u) : (sh >> x & 1u) ? 3u : 0u;
                w |= c << (4 * x);
            }
            VRAM32[g * 8 + r] = w;
        }
    }
    for (g = 0; g < 9; g++)                   /* the panels' nine tiles */
        for (r = 0; r < 8; r++) {
            u32 w = 0;
            for (x = 0; x < 8; x++)
                w |= panel_px((g % 3) * 8 + x, (g / 3) * 8 + r) << (4 * x);
            VRAM32[(PANEL_TILE0 + g) * 8 + r] = w;
        }
    REG16(REG_BG0CNT) = (u16)(SCREEN_BLOCK << 8);   /* character block 0, 16 colours, 256x256, priority 0 */
    if (!art_ok())
        return;
    {   /* the art: its tiles, then the box tiles after them, in character block 1; its map in screen order */
        const u32 *t = (const u32 *)((const u8 *)ART + ART->off_tiles);
        const u32 *b = (const u32 *)((const u8 *)ART + ART->off_box);
        u32 n = ART->tiles * 16u, nb = (u32)ART->box_w * ART->box_h * 16u;
        for (i = 0; i < n; i++)
            ART_TILES32[i] = t[i];
        for (i = 0; i < nb; i++)
            ART_TILES32[n + i] = b[i];
        for (r = 0; r < ROWS; r++)
            for (x = 0; x < COLS; x++)
                ART_MAP[r * MAP_W + x] = (u16)(r * COLS + x);
        KF->box_on = 1;
    }
    for (i = 0; i < 32u * 32u; i++)
        PANEL_MAP[i] = 0;
    REG16(REG_BG1CNT) = (u16)(2u | (ART_CHAR_BLOCK << 2) | BGCNT_8BPP | (ART_SCREEN_BLOCK << 8));
    REG16(REG_BG2CNT) = (u16)(1u | (PANEL_SCREEN_BLOCK << 8));
    REG16(REG_BG2HOFS) = PANEL_SCROLL;
    REG16(REG_BG2VOFS) = PANEL_SCROLL;
    REG16(REG_BLDCNT) = (u16)(0x0004u | 0x0040u | 0x0200u);    /* alpha: BG2 over BG1 */
    REG16(REG_BLDALPHA) = (u16)(BLEND_EVA | BLEND_EVB << 8);
}

/* m6: the layers, the panels and the art's brightness for the level, once per change of level; and the blink.
 * Called in VBlank, after show(). */
static void apply_level(void)
{
    struct kfront *k = KF;
    u32 title = k->level == LEVEL_TITLE, i;
    if (!art_ok()) {
        REG16(REG_DISPCNT) = DISPCNT_BG0;
        return;
    }
    if (k->drawn != k->level + 1u) {
        for (i = 0; i < MAP_W * PANEL_ROWS; i++)
            PANEL_MAP[i] = 0;
        if (!title) {
            panel(2, 4, 28, 7);                         /* FILE 1: rows 4-6 */
            panel(2, 8, 28, 11);                        /* FILE 2: rows 8-10 */
            if (k->level != LEVEL_FILES)                /* the choices, from row 13 down to their last row */
                panel(2, 13, 28, 14u + (k->level == LEVEL_ACTIONS ? k->nopts - 1u
                                        : k->level == LEVEL_HERO ? 2u : 3u));
        }
        art_palette(title ? 16u : DIM);
        REG16(REG_DISPCNT) = (u16)(DISPCNT_BG0 | DISPCNT_BG1 | (title ? 0u : DISPCNT_BG2));
        k->drawn = (u8)(k->level + 1u);
    }
    {
        u32 on = title && (k->frames & (BLINK_PERIOD - 1u)) < BLINK_ON;
        if (on != k->box_on)
            art_box(on);
    }
}

static u32 keys_now(void)
{
    return ~REG16(REG_KEYINPUT) & KEY_ALL;
}

/* Keys that went down this frame, plus the d-pad repeat. */
static u32 poll(void)
{
    struct kfront *k = KF;
    u32 now = keys_now(), p = now & ~k->prev, dirs = now & KEY_DPAD;
    if (dirs && dirs == (k->prev & KEY_DPAD)) {
        if (++k->rep >= REPEAT_FIRST) {
            p |= dirs;
            k->rep = REPEAT_FIRST - REPEAT_NEXT;
        }
    } else {
        k->rep = 0;
    }
    k->prev = (u16)now;
    k->held = (u16)now;
    return p;
}

static void refresh(void)
{
    struct kfront *k = KF;
    u32 f;
    for (f = 0; f < KERNEL_SAVE_FILES; f++)
        k->dirstate = (u8)ksave_view(f, &k->files[f]);
}

static void launch(u32 entry) __attribute__((noreturn));
static void launch(u32 entry)
{
    KF->entry = entry;
    kernel_launch(entry);
}

/* Black first (the choice is made), then the save work, then the hand-over. */
static void go_black(void)
{
    REG16(REG_DISPCNT) = 0;
    if (KF->playing)                    /* m6: the music stops at a fixed point of the frame, the start of a VBlank, */
        wait_vblank();                  /* whatever this kernel's code took to get here (sound_stop says why) */
    sound_stop();
}

static void choose_file(void)
{
    struct kfront *k = KF;
    const struct ksave_view *v = &k->files[k->file];
    k->nopts = 0;
    if (v->flags & KERNEL_FILE_ADVENTURE) {
        k->opts[k->nopts++] = ACT_CONTINUE;
        k->opts[k->nopts++] = ACT_NEW;
        k->opts[k->nopts++] = ACT_ERASE;
    } else {
        k->opts[k->nopts++] = ACT_NEW;
    }
    k->level = LEVEL_ACTIONS;
    k->cursor = 0;
}

/* New was chosen (and confirmed if the file held an adventure): ask which hero, or, in an image without the hero
 * question (AOF_HERO_SCREEN 0: checks written before it), begin with the default hero. */
static void begin_new(void)
{
    struct kfront *k = KF;
    if (!AOF_HERO_SCREEN) {
        go_black();
        launch(ksave_new(k->file, AOF_DEFAULT_HERO));
    }
    k->level = LEVEL_HERO;
    k->cursor = AOF_DEFAULT_HERO;   /* the hero whose world the start arrival is in */
}

static u32 new_index(void)
{
    return (KF->files[KF->file].flags & KERNEL_FILE_ADVENTURE) ? 1u : 0u;
}

static void step(u32 p)
{
    struct kfront *k = KF;
    if (p)
        k->note = NOTE_NONE;
    switch (k->level) {
    case LEVEL_TITLE:
        if (p & (KEY_START | KEY_A))
            k->level = LEVEL_FILES;
        break;
    case LEVEL_FILES:
        if (p & KEY_UP)
            k->file = 0;
        else if (p & KEY_DOWN)
            k->file = KERNEL_SAVE_FILES - 1;
        else if (p & KEY_A)
            choose_file();
        else if ((p & KEY_B) && art_ok())
            k->level = LEVEL_TITLE;
        break;
    case LEVEL_ACTIONS:
        if (p & KEY_B) {
            k->level = LEVEL_FILES;
        } else if ((p & KEY_UP) && k->cursor > 0) {
            k->cursor--;
        } else if ((p & KEY_DOWN) && k->cursor + 1u < k->nopts) {
            k->cursor++;
        } else if (p & KEY_A) {
            u32 a = k->opts[k->cursor];
            if (a == ACT_CONTINUE) {
                go_black();
                /* m5 39: a one-shot suspend (Aria's SLEEP) is what Continue picks up first; it is consumed as it
                 * is used, and the file's checkpoint stands behind it for the next death. */
                launch((k->files[k->file].flags & KERNEL_FILE_SUSPEND) ? ksave_resume(k->file)
                                                                       : ksave_continue(k->file));
            } else if (a == ACT_NEW && !(k->files[k->file].flags & KERNEL_FILE_ADVENTURE)) {
                begin_new();
            } else {
                k->confirm = (u8)a;
                k->level = LEVEL_CONFIRM;
                k->cursor = kfront_confirm_default;
            }
        }
        break;
    case LEVEL_CONFIRM:
        if (p & KEY_B) {
            k->level = LEVEL_ACTIONS;
            k->cursor = k->confirm == ACT_ERASE ? 2 : 1;
        } else if (p & KEY_DPAD) {
            k->cursor ^= 1;
        } else if (p & KEY_A) {
            if (k->cursor == 0) {
                k->level = LEVEL_ACTIONS;
                k->cursor = k->confirm == ACT_ERASE ? 2 : 1;
            } else if (k->confirm == ACT_ERASE) {
                ksave_erase(k->file);
                refresh();
                k->level = LEVEL_FILES;
                k->note = NOTE_ERASED;
            } else {
                begin_new();
            }
        }
        break;
    case LEVEL_HERO:
        if (p & KEY_B) {
            k->level = LEVEL_ACTIONS;
            k->cursor = (u8)new_index();
        } else if (p & KEY_UP) {
            k->cursor = KERNEL_HERO_SAMUS;
        } else if (p & KEY_DOWN) {
            k->cursor = KERNEL_HERO_SOMA;
        } else if (p & KEY_A) {
            k->hero = k->cursor;
            go_black();
            launch(ksave_new(k->file, k->cursor));
        }
        break;
    }
}

void kfront_main(u32 request) __attribute__((noreturn));
void kfront_main(u32 request)
{
    struct kfront *k = KF;
    u32 *w = (u32 *)KFRONT_RAM;
    u32 arg = request >> 16;
    request &= 0xFFFFu;
    while ((u32)w < FRONT_AREA_END)
        *w++ = 0;
    k->request = (u8)request;
    k->hero = 0xFFu;
    ksave_recover();
    if (request == KFRONT_WARP) {
        /* R2 playtest batch 14, lane SW (docs/design/m15-swap-anywhere.md 14; the lead, 2026-11-26: "Warp to start
         * loses anything not done since the last save"): a warp to start restores the active file's checkpoint as a
         * death does (every live copy := its committed copy, the shared block too; never saved: New in the same file),
         * keeps the hero who warped (the Reading recorded with it), and enters `arg`: the castle's start arrival, or
         * Fusion's KERNEL_LOCAL_WARP (its live copy, now the committed one, at MARS's start location). Nothing is
         * committed. KERNEL_MUT_WARP_NO_RESTORE and KERNEL_MUT_WARP_CHECKPOINT_HERO are checks' breakages. */
        u32 hero = kernel_hero_active();
#ifndef KERNEL_MUT_WARP_NO_RESTORE
        (void)ksave_continue(kernel_save_active_file());
#endif
#ifndef KERNEL_MUT_WARP_CHECKPOINT_HERO
        kernel_hero_set_active(KERNEL_ARRIVAL_ENGINE(arg), hero);
#endif
        launch(arg);
    }
    if (request == KFRONT_RESTORE) {
        /* Death. Room for a short kernel "continue" card here (not decided, not built): it would be drawn now,
         * before the restore, with the same display code as the screen, and must end black. */
        launch(ksave_continue(kernel_save_active_file()));
    }
    refresh();
    {
        u32 act = kernel_save_active_file();   /* the cursor starts on the file last played, if it holds one */
        if (k->files[act].flags & KERNEL_FILE_ADVENTURE)
            k->file = (u8)act;
    }
    k->prev = (u16)keys_now();               /* keys already held (a reset chord, A from play) do not count */
    display_init();
#ifndef AOF_KFRONT_TEST_NO_TITLE                /* TEST ONLY: the screen as it was before the title (m6) */
    if (art_ok())
        k->level = LEVEL_TITLE;
#endif
    render();
    sound_start();
    wait_vblank();
    sound_vblank();
    show();
    apply_level();
    sound_frame();
    k->shown = 1;
    k->magic = KFRONT_MAGIC;
    for (;;) {
        u32 p;
        wait_vblank();
        sound_vblank();
        show();
        apply_level();
        sound_frame();
        k->frames++;
        p = poll();
        step(p);
        render();
    }
}
