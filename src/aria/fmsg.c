/* fmsg.c - batch 16, lane C: a Samus item taken in the castle shows vanilla Fusion's message for it, in a two-line box
 * in Aria's dialogue style, and the game waits for A (docs/design/m14-foreign-items.md 14; the lead, 2026-11-27:
 * "Samus item descriptions shouid match vanilla when Soma picks them up", the castle's box his choice "Two-line
 * dialogue box", and "Yes, same box" for Samus's own castle takes). State and layout: src/kernel/include/fmsg.h.
 *
 * The text: the image's own Fusion half. Fusion's MessageTextPtrs (0x0879CDF4, language 2 English) names the English
 * table: MARS's on the MARS bases (its entries 1-22 and 50-52 are vanilla's 0-21 and 39-41, their bytes the vanilla
 * ROM's), vanilla's (0x0879C810) on the vanilla base, where the entry is MARS's less 1 (1-22) or less 11 (50-52). Its
 * two lines are put into Aria's text format: Fusion's codes 0x40-0x5F (space, figures, signs: less 0x20; 0x42 is its
 * closing quote), 0x81-0x9A (A-Z) and 0xC1-0xDA (a-z); its tags (0x80-0x83nn, 0xE1nn, 0x9nnn, 0xAnnn) give nothing;
 * a button (0x300-0x30F, two halves) gives its name ("R", "B", "Down"): Fusion's own glyphs are 16 rows high, more
 * than Aria's 12-pixel text rows hold, and would need a drawing of ours beside Aria's text engine.
 *
 * The box: the statue's question box (swap.c, mode.c): Aria's own text engine into the statue's glyph area
 * (0x06005000-0x060067FF, BG0 tiles 0x280-0x33F of char base 0), text rows 1 and 2 on a box of colour 2 in BG palette
 * row 14 (the statue's question's row; its colours 2 and 15 are the same in every castle room, measured), shown by BG0
 * map rows 5-8 (the glyph area's tile rows 1-4), at most 26 columns from column 3, centred. Granted (R2-ram.md,
 * 2026-11-27): the glyph area and those cells only while the box is up, zeroed when it closes; rows 13-14 read only;
 * EWRAM 0x0203F200-0x0203F26F.
 *
 * While it is up: the hero is held (gEwramData+0x42C bit 0 and SetPlayerInput(1, 0) every frame, as the landing's
 * question holds him; the pad swap refuses while bit 0 is set, menu_swap.c) and cannot be hurt (Aria's invulnerability
 * counter of the player, slot 0 +0x1E, kept at 2 or more: Samus's hits in the castle go through it too, samus.c); the
 * pause menu and the map cannot open (gEwramData+0xA074 bit 1, Aria's own leave for START and SELECT, cvaos main.c and
 * GameModeInGameUpdate: cleared, put back at the close), so neither SWAP nor WARP; and the whole world waits, as
 * Aria's pause makes it wait (gEwramData+0xA074 bit 0: cvaos sub_08000B64 skips every entity's update while it is set
 * and still runs their draws, so this frame, called from a draw, runs on; granted 2026-11-27; put back at the close):
 * nothing moves, falls or hits, and no item box of Aria's can be asked for over this one. ARIA_MUT_FMSG_NO_STOP is the
 * check's breakage (the hero held alone, as first built). It opens only in play with none of
 * the glyph area's other users up (the statue's question and the landing's, aria_swap_state +0 and +5; the playtest
 * mode's, aria_mode_state +0; a scene, gEwramData+0x42C bits 0, 9, 24, 25; Aria's own item box, +0x422 and +0x423:
 * one shown for a take just before is closed by Aria's own count, set to its last frame), and those cannot open while
 * it is up (the hero is held). A closes it after FMSG_QUIET frames.
 * Breakage (the check's): the Samus unit's SM_PK_MUT_FMSG_NAME (Aria's one-line name box, as before). */
#include "kernel.h"
#include "fmsg.h"

#if AOF_ONE_POOL

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned u32;
typedef int s32;

void aria_text_base(void *vram);
void aria_text_fg(s32 colour);
void aria_text_bg(s32 colour);
void aria_text_window(u32 x, u32 y, u32 w, u32 h);
void aria_text_pen_px(u32 px, u32 row);
s32 aria_text_draw(const void *text, s32 start);
u32 aria_set_player_input(s32 priority, s32 keys);
extern const u8 aria_font_widths[];
extern volatile u16 aria_input_new;
extern u32 aria_text_state[];
extern volatile u8 aria_swap_state[];
extern volatile u8 aria_mode_state[];
extern volatile u32 aria_scene_flags;
extern volatile u8 aria_game_mode;

#define S            ((volatile u8 *)FMSG_STATE)
#define LINE(k)      ((u8 *)(FMSG_STATE + ((k) ? FMSG_LINE2 : FMSG_LINE1)))
#define LOOKUP       0x0879CDF4u                     /* Fusion's MessageTextPtrs (mf_u.sym): a list per language */
#define ENGLISH      2u
#define VANILLA_LIST 0x0879C810u                     /* vanilla Fusion's English list */
#define FRAME        (*(volatile u8 *)0x02000000)    /* gEwramData+0: the frame counter (cvaos main.c) */
#define IN_PLAY      (*(volatile u8 *)0x02000064)
#define A074         (*(volatile u8 *)0x0200A074)    /* bit 0 the entities' updates stopped, bit 1 START/SELECT open */
#define ITEM_BOX_T   (*(volatile u8 *)0x02000422)    /* Aria's item box: frames it stays (cvaos sub_0800EFD4) */
#define ITEM_BOX_ASK (*(volatile u8 *)0x02000423)    /* and what is asked of it (sub_0800EF98) */
#define PLAYER       ((volatile u8 *)0x020004E4u)
#define GLYPHS       0x06005000u
#define GLYPH_TILE0  0x280u
#define GLYPH_BYTES  (6u * 0x400u)
#define BG0_MAP      ((volatile u16 *)0x0600E000)
#define PAL          14u
#define FG           15
#define BG_BOX       2
#define MAP_ROW      5                               /* map rows 5-8: the glyph area's tile rows 1-4 */
#define COL0         3
#define COLS_MAX     26
#define FMSG_QUIET   20
#define KEY_A        0x01
#define SCENE_BITS   0x03000201u

static const char *const BUTTON[8] = { "Up", "Down", "Left", "Right", "A", "B", "L", "R" };

static void put(u8 *d, u32 *n, u32 c)
{
    if (*n < FMSG_LINE_BYTES - 2)
        d[(*n)++] = (u8)c;
}

static void end_line(u8 *d, u32 n)
{
    while (n > 2 && d[n - 1] == ' ')
        n--;
    d[n] = 0x0A;
    d[n + 1] = 0;
}

/* The message of `up` into the two lines (FMSG_LINE1, FMSG_LINE2); 0 when the image has no table for it. */
static u32 make_lines(u32 up)
{
    u32 k = fmsg_entry(up), n = 2, line = 0;
    const u32 *list = *(const u32 *const *)(LOOKUP + 4 * ENGLISH);
    const u16 *t;
    u8 *d = LINE(0);
    if (!k)
        return 0;
    S[0x0A] = (u32)list == VANILLA_LIST;
    if (S[0x0A])
        k = k <= 22 ? k - 1 : k - 11;
    S[9] = (u8)k;
    t = (const u16 *)list[k];
    LINE(0)[0] = LINE(1)[0] = 1;
    LINE(0)[1] = LINE(1)[1] = 0;
    end_line(LINE(1), 2);
    for (;; t++) {
        u32 c = *t, hi = c >> 8;
        if (c == 0xFF00)
            break;
        if (c == 0xFE00 || c == 0xFD00) {
            if (line)
                break;
            end_line(d, n);
            line = 1;
            d = LINE(1);
            n = 2;
            continue;
        }
        if ((hi >= 0x80 && hi <= 0x83) || hi == 0xE1 || (c >> 12) == 9 || (c >> 12) == 0xA)
            continue;
        if (c >= 0x300 && c < 0x310) {
            const char *s = BUTTON[(c - 0x300) >> 1];
            if (!(c & 1))
                while (*s)
                    put(d, &n, (u8)*s++);
            continue;
        }
        if (c == 0x42)
            put(d, &n, '"');
        else if (c >= 0x40 && c < 0x60)
            put(d, &n, c - 0x20);
        else if (c >= 0x81 && c <= 0x9A)
            put(d, &n, 'A' + c - 0x81);
        else if (c >= 0xC1 && c <= 0xDA)
            put(d, &n, 'a' + c - 0xC1);
        else
            put(d, &n, '?');
    }
    end_line(d, n);
    return 1;
}

static u32 text_width(const u8 *s)
{
    u32 w = 0;
    for (s += 2; *s >= 0x20; s++)
        w += aria_font_widths[(*s - 0x20) * 4 + 1];
    return w;
}

static void fill(u32 x0, u32 x1, u32 row)
{
    char buf[2 + 64 + 1];
    u32 n = 0, w = aria_font_widths[1];
    buf[0] = 1;
    buf[1] = 0;
    while (x0 + n * w < x1 && n < 64)
        buf[2 + n++] = ' ';
    buf[2 + n] = 0x0A;
    aria_text_pen_px(x0, row);
    aria_text_draw(buf, 0);
}

static void glyphs_clear(void)
{
    volatile u32 *p = (volatile u32 *)GLYPHS;
    u32 i;
    for (i = 0; i < GLYPH_BYTES / 4; i++)
        p[i] = 0;
}

static void open_box(void)
{
    u32 keep[0x30 / 4], i, r, c, w0 = text_width(LINE(0)), w1 = text_width(LINE(1)), w = w0 > w1 ? w0 : w1;
    u32 cols = (w + 16 + 7) / 8, col, x0, x1;
    if (cols > COLS_MAX)
        cols = COLS_MAX;
    col = COL0 + (COLS_MAX - cols) / 2;
    x0 = col * 8;
    x1 = (col + cols) * 8;
    for (i = 0; i < 0x30 / 4; i++)
        keep[i] = aria_text_state[i];
    glyphs_clear();
    aria_text_base((void *)GLYPHS);
    aria_text_window(0, 0, 0x29, 5);
    aria_text_fg(FG);
    aria_text_bg(BG_BOX);
    for (r = 0; r < 4; r++)
        fill(x0, x1, r);
    aria_text_pen_px(x0 + (x1 - x0 - w0) / 2, 1);
    aria_text_draw(LINE(0), 0);
    aria_text_pen_px(x0 + (x1 - x0 - w1) / 2, 2);
    aria_text_draw(LINE(1), 0);
    for (i = 0; i < 0x30 / 4; i++)
        aria_text_state[i] = keep[i];
    for (r = 0; r < 4; r++)
        for (c = col; c < col + cols; c++)
            BG0_MAP[(MAP_ROW + r) * 32 + c] = (u16)(PAL << 12 | (GLYPH_TILE0 + (1 + r) * 32 + c));
    S[7] = (u8)col;
    S[8] = (u8)cols;
}

static void close_box(void)
{
    u32 r, c;
    for (r = 0; r < 4; r++)
        for (c = S[7]; c < (u32)S[7] + S[8]; c++)
            BG0_MAP[(MAP_ROW + r) * 32 + c] = 0;
    glyphs_clear();
}

static void hold(void)
{
    aria_scene_flags |= 1;
    aria_set_player_input(1, 0);
    if (PLAYER[0x1E] < 2)
        PLAYER[0x1E] = 2;                            /* no hit lands */
    A074 &= (u8)~2u;                                 /* START and SELECT open nothing */
#ifndef ARIA_MUT_FMSG_NO_STOP
    A074 |= 1u;                                      /* the world stopped, as Aria's pause stops it */
#endif
}

/* From the HP display's draw (doppel.s aria_dg_hud_hook), every frame in play, for either hero. */
void aria_fmsg_frame(void)
{
    if (!S[0] || S[2] == FRAME)
        return;
    S[2] = FRAME;
    if (S[0] == FMSG_ASKED) {
        if (!ITEM_BOX_ASK && ITEM_BOX_T > 1)
            ITEM_BOX_T = 1;                          /* Aria's own item box of a take just before: its own close
                                                      * (sub_0800EFD4's count reaching 0) on its next frame */
        if (aria_game_mode != 4 || IN_PLAY != 1 || aria_swap_state[0] || aria_swap_state[5] || aria_mode_state[0]
            || (aria_scene_flags & SCENE_BITS) || ITEM_BOX_T || ITEM_BOX_ASK) {
            if (S[0x0B] < 0xFF)
                S[0x0B]++;
            return;
        }
        if (!make_lines(S[3])) {
            S[0] = 0;
            return;
        }
        S[6] = A074;
        S[0] = FMSG_UP;
        S[1] = 0;
        S[4]++;
        hold();
        open_box();
        return;
    }
    hold();
    if (S[1] < FMSG_QUIET) {
        S[1]++;
        return;
    }
    if (!(aria_input_new & KEY_A))
        return;
    close_box();
    aria_scene_flags &= ~1u;
    A074 = (u8)((A074 & ~3u) | (S[6] & 3u));         /* the world and START as they were */
    S[5]++;
    if (S[0x0C]) {                                   /* a take that came while it was up: its box next */
        S[3] = S[0x0C];
        S[0x0C] = 0;
        S[0x0B] = 0;
        S[0] = FMSG_ASKED;
        return;
    }
    S[0] = 0;
}

#endif
