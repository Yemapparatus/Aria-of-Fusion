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
 * The screen: mode 0, BG0 only, 4bpp tiles of the kernel's own font (font.c) in character block 0, map in screen
 * block 31; palette bank 0 white text, bank 1 yellow (selected), bank 2 grey. Frame pacing: BIOS Halt until VBlank
 * with IME = 0 (kfront_wait_vblank, front_core.s); no interrupt handler is installed. Keys: KEYINPUT sampled once a
 * frame; a key counts when it goes down, keys held when the screen starts are ignored until released; the d-pad
 * repeats after 20 frames, then every 6. Design and tests: docs/design/m1-front-end.md, "The screen". */
#include "kernel_front.h"

#define REG16(a) (*(volatile u16 *)(a))
#define REG_DISPCNT 0x04000000u
#define REG_BG0CNT 0x04000008u
#define REG_KEYINPUT 0x04000130u
#define PALRAM ((volatile u16 *)0x05000000u)
#define VRAM16 ((volatile u16 *)0x06000000u)
#define VRAM32 ((volatile u32 *)0x06000000u)
#define SCREEN_BLOCK 31u
#define MAP_VRAM ((volatile u16 *)(0x06000000u + SCREEN_BLOCK * 0x800u))
#define DISPCNT_BG0 0x0100u

#define KEY_A 0x0001u
#define KEY_B 0x0002u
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

enum { LEVEL_FILES, LEVEL_ACTIONS, LEVEL_CONFIRM, LEVEL_HERO };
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
};
_Static_assert(sizeof(struct kfront) <= 0x80, "state block");
#define KF ((struct kfront *)KFRONT_RAM)
#define MAPBUF ((u16 *)(KFRONT_RAM + 0x80u))   /* 32 x 20 entries, 0x500 bytes */
#define FRONT_AREA_END (KFRONT_RAM + 0x80u + MAP_W * ROWS * 2u)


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
    put(8, 1, "ARIA OF FUSION", PAL_TEXT);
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
        put(4, 14, "ITS ADVENTURE WILL BE LOST", PAL_DIM);   /* 26 columns: fits columns 4-29 */
        put(6, 16, k->cursor == 0 ? ">" : " ", PAL_SELECTED);
        put(8, 16, "NO", k->cursor == 0 ? PAL_SELECTED : PAL_TEXT);
        put(13, 16, k->cursor == 1 ? ">" : " ", PAL_SELECTED);
        put(15, 16, "YES", k->cursor == 1 ? PAL_SELECTED : PAL_TEXT);
    }
    put(4, 19, k->level == LEVEL_FILES ? "A: CHOOSE" : "A: CHOOSE    B: BACK", PAL_DIM);
}

static void show(void)
{
    u32 i;
    for (i = 0; i < MAP_W * ROWS; i++)
        MAP_VRAM[i] = MAPBUF[i];
}

static void display_init(void)
{
    u32 g, r, x;
    REG16(REG_DISPCNT) = 0;                   /* nothing drawn: black backdrop (already so after the quiesce) */
    PALRAM[0] = kfront_palette[0];
    PALRAM[1 + 16 * PAL_TEXT] = kfront_palette[1];
    PALRAM[1 + 16 * PAL_SELECTED] = kfront_palette[2];
    PALRAM[1 + 16 * PAL_DIM] = kfront_palette[3];
    for (g = 0; g < KFONT_GLYPHS; g++) {
        for (r = 0; r < 8; r++) {
            u32 w = 0;
            if (r < 7)
                for (x = 0; x < 5; x++)
                    if (kfont_rows[g][r][x] == '#')
                        w |= 1u << (4 * (x + 1));   /* columns 1-5 of the 8-pixel cell, colour 1 */
            VRAM32[g * 8 + r] = w;
        }
    }
    REG16(REG_BG0CNT) = (u16)(SCREEN_BLOCK << 8);   /* character block 0, 16 colours, 256x256, priority 0 */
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
    case LEVEL_FILES:
        if (p & KEY_UP)
            k->file = 0;
        else if (p & KEY_DOWN)
            k->file = KERNEL_SAVE_FILES - 1;
        else if (p & KEY_A)
            choose_file();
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
    while ((u32)w < FRONT_AREA_END)
        *w++ = 0;
    k->request = (u8)request;
    k->hero = 0xFFu;
    ksave_recover();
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
    render();
    kfront_wait_vblank();
    show();
    REG16(REG_DISPCNT) = DISPCNT_BG0;
    k->shown = 1;
    k->magic = KFRONT_MAGIC;
    for (;;) {
        u32 p;
        kfront_wait_vblank();
        show();
        k->frames++;
        p = poll();
        step(p);
        render();
    }
}
