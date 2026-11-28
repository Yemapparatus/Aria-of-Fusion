/* swap.c - lane S of round R1: the save statue's dialogue, "Save, or swap characters?" (docs/design/m14-swap.md).
 *
 * The lead (2026-11-21): a swap is possible only in a save room, in either game; every save room gets a dialogue:
 * save, or swap characters; whether a swap is allowed is seed data. Built into images with the hero units only
 * (AOF_HERO_UNITS: both heroes exist), and only in a boot of the kernel's adventure. All addresses are VANILLA Aria
 * addresses; every engine symbol is named in symbols.txt.
 *
 * Where. Aria's save statue (special object 0x1C, Object1CUpdate 0x0805474C) opens its prompt in state 0 once the hero
 * has touched it (UP inside its box): it heals him, takes the hold (gEwramData+0x42C bit 0) and calls sub_08054280,
 * which draws "Save the game?", "Yes" and "No" with the text engine and loads the prompt's BG palette rows 13 and 14.
 * State 1 shows the statue's box child (OBJ sprites in OBJ row 14), state 2 answers: A on Yes is the save (the
 * summary, SaveData_SaveSlotToSram, which hook A5 makes a kernel commit, then the "saved" sequence from state 0x14),
 * B or No ends it (sound 0xF0, state 3 closes, state 0 lifts the hold). cvaos asm code_08050A3C.s, VERIFIED by reading
 * and by disassembling the vanilla ROM.
 *
 * What changes (swap_hooks.s, three sites). When the seed's swap rule allows a swap in a save room
 * (kernel_swap_rule() == KERNEL_SWAP_SAVE_ROOMS) the prompt is ours: the question "Save, or swap characters?" over
 * three boxes, "Save", "Swap" and "Cancel", drawn like the Samus playtest mode's question (mode.c): Aria's own text
 * engine into the statue's glyph area (0x06005000), BG0 map cells in the statue's palette rows (13 dark, 14 red: an
 * option is highlighted by moving its cells to row 14), the statue's box child left hidden. LEFT and RIGHT move (sound
 * 0xF1), A answers, B is Cancel. The cursor starts on Save, where the statue's own starts (on Yes), so a player who
 * presses A as before saves as before.
 *  - Save: the boxes are cleared and the statue's own yes path runs, exactly vanilla's save (and the kernel's commit).
 *  - Cancel: the boxes are cleared and the statue's own no path runs.
 *  - Swap: the boxes are cleared, the picture darkens over 16 frames (as mode.c's Yes), and on the frame after the
 *    black one was shown crossing.c aria_swap_leave() hands the place to the other hero: the hero's spot is recorded
 *    as the statue's own save records it, the outgoing hero's record and Aria's live copy are written (as an exit
 *    writes them; nothing is committed), the kernel's active hero becomes the other one, and Aria is entered again
 *    with KERNEL_LOCAL_RESUME, which loads that live copy at that spot. The incoming hero is then built from his or
 *    her record by the same code as at an arrival (the Samus unit's create; Soma's record applied, crossing.c).
 * When the rule says never, or outside the adventure, the statue is vanilla's.
 *
 * RAM: aria_swap_state, EWRAM 0x0203F2E8-0x0203F2EF (granted in R1, R1-ram.md; zero at every boot): +0 phase (0
 * closed, 1 up, 2 darkening for a swap), +1 cursor (0 Save, 1 Swap, 2 Cancel), +2 frames of the darkening, +3 swaps
 * begun in this boot (diagnostic), +4 1 = the incoming hero faces left (crossing.c: set by the re-entry
 * KERNEL_LOCAL_RESUME_LEFT, read and cleared at the player's create), +5..+7 spare. VRAM while it is
 * up: the statue's glyph tiles 0x06005000-0x060067FF and the map cells of the four boxes, zeroed when it closes. No
 * OBJ tile and no OBJ palette row.
 *
 * Breakages for the check (tools/emu_checks/swap_statue.py): ARIA_MUT_SWAP_NO_DIALOGUE (the vanilla prompt always),
 * ARIA_MUT_SWAP_SAME_HERO and ARIA_MUT_SWAP_COMMITS (crossing.c), ARIA_MUT_SWAP_NO_APPLY (crossing.c). */
#include "kernel.h"

#if AOF_HERO_UNITS

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned u32;
typedef int s32;

/* Engine code (symbols.txt). */
void aria_text_base(void *vram);
void aria_text_fg(s32 colour);
void aria_text_bg(s32 colour);
void aria_text_window(u32 x, u32 y, u32 w, u32 h);
void aria_text_pen_px(u32 px, u32 row);
s32 aria_text_draw(const void *text, s32 start);
void aria_play_song(u32 song);
void aria_bg_palette_load(const void *set, s32 first, s32 count, s32 row);
void aria_swap_leave(void) __attribute__((noreturn));   /* crossing.c */

/* Engine data (symbols.txt). */
extern const u8 aria_font_widths[];
extern const u8 aria_statue_palette[];
extern volatile u16 aria_input_new;
extern volatile u16 aria_disp_bldcnt, aria_disp_bldy;
extern u32 aria_text_state[];
extern volatile u8 aria_swap_state[];
extern volatile u32 aria_adventure_word;

#define PHASE  aria_swap_state[0]
#define CURSOR aria_swap_state[1]
#define FADE   aria_swap_state[2]
#define SWAPS  aria_swap_state[3]

#define ARIA_ADVENTURE_MAGIC 0x41466F41u   /* crossing.c, hooks.s */
#define KEY_A 0x01
#define KEY_B 0x02
#define KEY_RIGHT 0x10
#define KEY_LEFT 0x20
#define SONG_MOVE 0xF1
#define SONG_SWAP 0xF3
#define OPT_SAVE 0
#define OPT_SWAP 1
#define OPT_CANCEL 2
#define N_OPT 3

enum { R_VANILLA = 0, R_STAY = 1, R_SAVE = 2, R_CANCEL = 3 };   /* swap_hooks.s aria_swap_case2 */

/* Where it is drawn (mode.c's layout): the statue's glyph area, 256 pixels wide, 32 tiles to a tile row; text row r
 * covers pixels 12r..12r+11; the map shows tile rows 1-2 (the question, text row 1) and 4-5 (the options, text row 3).
 * BG0 in a room: char base 0x06000000, map 0x0600E000. */
#define GLYPHS 0x06005000u
#define GLYPH_TILE0 0x280u
#define GLYPH_BYTES (6u * 0x400u)
#define BG0_MAP ((volatile u16 *)0x0600E000)
#define PAL_ON 14u
#define PAL_OFF 13u
#define FG 15
#define BG_BOX 2
#define BG_OPTION 1
#define Q_COL 5
#define Q_COLS 20
#define Q_ROW 5
#define O_ROW 8
#define O_COLS 6
static const u8 OPT_COL[N_OPT] = { 4, 12, 20 };

static const char QUESTION[] = "\x01\x00" "Save, or swap characters?" "\x0A";
static const char *const OPTS[N_OPT] = { "\x01\x00" "Save" "\x0A", "\x01\x00" "Swap" "\x0A", "\x01\x00" "Cancel" "\x0A" };

static unsigned text_width(const char *s)
{
    unsigned w = 0;
    const u8 *p = (const u8 *)s + 2;

    for (; *p >= 0x20; p++)
        w += aria_font_widths[(*p - 0x20) * 4 + 1];
    return w;
}

static void fill(unsigned x0, unsigned x1, unsigned row)
{
    char buf[2 + 64 + 1];
    unsigned n = 0, w = aria_font_widths[1];

    buf[0] = 1;
    buf[1] = 0;
    while (x0 + n * w < x1 && n < 64)
        buf[2 + n++] = ' ';
    buf[2 + n] = 0x0A;
    aria_text_pen_px(x0, row);
    aria_text_draw(buf, 0);
}

static void box(unsigned col, unsigned cols, unsigned row, const char *text, s32 bg)
{
    unsigned x0 = col * 8, x1 = (col + cols) * 8;

    aria_text_bg(bg);
    fill(x0, x1, row - 1);
    fill(x0, x1, row);
    aria_text_pen_px(x0 + (x1 - x0 - text_width(text)) / 2, row);
    aria_text_draw(text, 0);
}

static void cells(unsigned mrow, unsigned trow, unsigned col, unsigned cols, unsigned pal)
{
    unsigned r, c;

    for (r = 0; r < 2; r++)
        for (c = col; c < col + cols; c++)
            BG0_MAP[(mrow + r) * 32 + c] = (u16)(pal << 12 | (GLYPH_TILE0 + (trow + r) * 32 + c));
}

static void uncells(unsigned mrow, unsigned col, unsigned cols)
{
    unsigned r, c;

    for (r = 0; r < 2; r++)
        for (c = col; c < col + cols; c++)
            BG0_MAP[(mrow + r) * 32 + c] = 0;
}

static void glyphs_clear(void)
{
    volatile u32 *p = (volatile u32 *)GLYPHS;
    unsigned i;

    for (i = 0; i < GLYPH_BYTES / 4; i++)
        p[i] = 0;
}

static void highlight(void)
{
    unsigned i;

    for (i = 0; i < N_OPT; i++)
        cells(O_ROW, 4, OPT_COL[i], O_COLS, CURSOR == i ? PAL_ON : PAL_OFF);
}

static void dialogue_close(void)
{
    unsigned i;

    uncells(Q_ROW, Q_COL, Q_COLS);
    for (i = 0; i < N_OPT; i++)
        uncells(O_ROW, OPT_COL[i], O_COLS);
    glyphs_clear();
}

/* R2 (lane GF, docs/design/m14-goal-station.md 8; the lead, 2026-11-22: "You shouldn't be able to swap characters
 * between the SA-X/SO-X and Omega fights"): the statue offers the swap only while the seed's rule allows it and the
 * world flags do not say the mimic is beaten (bit 3, set on the station) with the Omega still to come (bit 2, the
 * flight after it, not yet set). kernel_world_flags answers 0 in images without the world row. ARIA_MUT_MIMIC_SWAP
 * is the check's breakage (the world flags not asked). */
static u32 swap_offered(void)
{
#ifndef ARIA_MUT_MIMIC_SWAP
    u32 w;
#endif
    if (kernel_swap_rule() == KERNEL_SWAP_NEVER)   /* R2 lane SW: "save rooms" and "anywhere" both offer it here */
        return 0;
#ifndef ARIA_MUT_MIMIC_SWAP
    w = kernel_world_flags();
    if ((w & KERNEL_WORLD_MIMIC) && !(w & KERNEL_WORLD_FLOWN))
        return 0;
#endif
    return 1;
}

/* sub_08054280's replacement (swap_hooks.s aria_swap_prompt_hook): 1 = the dialogue is drawn; 0 = draw the vanilla
 * prompt. The statue's own prompt loads its palette rows first; so does this. The text engine's state is put back. */
void aria_heal_other(void);                     /* crossing.c (lane SW, 2026-11-24) */
u32 aria_swap_prompt(void)
{
    u32 keep[0x30 / 4];
    unsigned i;

    aria_heal_other();                           /* R2 lane SW: a save room heals both heroes (the lead, 2026-11-24) */
#ifdef ARIA_MUT_SWAP_NO_DIALOGUE
    return 0;
#endif
    if (aria_adventure_word != ARIA_ADVENTURE_MAGIC || !swap_offered())
        return 0;
    PHASE = 1;
    CURSOR = OPT_SAVE;
    FADE = 0;
    aria_bg_palette_load(aria_statue_palette, 0, 2, 13);
    for (i = 0; i < 0x30 / 4; i++)
        keep[i] = aria_text_state[i];
    glyphs_clear();
    aria_text_base((void *)GLYPHS);
    aria_text_window(0, 0, 0x29, 5);
    aria_text_fg(FG);
    box(Q_COL, Q_COLS, 1, QUESTION, BG_BOX);
    for (i = 0; i < N_OPT; i++)
        box(OPT_COL[i], O_COLS, 3, OPTS[i], BG_OPTION);
    for (i = 0; i < 0x30 / 4; i++)
        aria_text_state[i] = keep[i];
#ifndef ARIA_MUT_SWAP_ROOM_WINDOW
    /* Lane PA (the playtest batch after R2; docs/design/m15-playtest-castle.md 1): leave the text engine's window and
     * background colour as the statue's own prompt leaves them (sub_08054280: sub_08041304(0), sub_08040748(0, 0,
     * 0x29, 2)). The statue clears that window (sub_08040FE0) in its save path, its state 3 (Cancel) and its case 99;
     * with the room's window put back (in a save room the whole screen, 0..40 x 0..20 cells from 0x06005000) those
     * clears wiped VRAM 0x06005000-0x0600CFFF, the room's BG tiles among it: the lead's "graphics broke" after a save.
     * VERIFIED (tools/spikes/pa-castle/statue_twice.py: the tracer's watch on 0x06008800 caught sub_08040E90's clear
     * from sub_08040FE0 in the save's frame). ARIA_MUT_SWAP_ROOM_WINDOW is the check's breakage (the room's window). */
    aria_text_bg(0);
    aria_text_window(0, 0, 0x29, 2);
#endif
    cells(Q_ROW, 1, Q_COL, Q_COLS, PAL_ON);
    highlight();
    return 1;
}

/* State 99 (swap_hooks.s aria_swap_case99), after a save's "saved" sequence. Vanilla's case 99 retires the statue:
 * the boxes' palette row put back (sub_0803C7B4(0x082099FC, 5, 1, 14)), the box child hidden, the text area cleared
 * (sub_08040FE0), entity +0x59 bit 3 (the statue then goes: measured, tools/spikes/swap/statue_retire.py) and
 * gEwramData+0xA074 bit 1. The lead (2026-11-21, answer 2): "Keep swap available": with the swap rule on, the same
 * steps without +0x59 bit 3, and the statue back to state 0, so UP opens the dialogue again (and Save saves again:
 * allowed, "saving again may stay as vanilla"). Returns 1 when it kept the statue, 0 for vanilla's case 99.
 * ARIA_MUT_SWAP_RETIRE is the check's breakage (vanilla's case always). */
void aria_obj_palette_load(const void *set, s32 first, s32 count, s32 row);
void aria_text_clear(void);
void aria_statue_children(void *statue);
extern const u8 aria_statue_box_palette[];
#define ENTITY_BASE 0x020004E4u
#define ENTITY_SIZE 0x84u
#define EWRAM_A074 (*(volatile u8 *)0x0200A074)

u32 aria_swap_keep(volatile u8 *statue)
{
#ifdef ARIA_MUT_SWAP_RETIRE
    return 0;
#endif
    if (aria_adventure_word != ARIA_ADVENTURE_MAGIC || !swap_offered())
        return 0;
    aria_obj_palette_load(aria_statue_box_palette, 5, 1, 14);
    *(volatile u8 *)(ENTITY_BASE + ENTITY_SIZE * statue[0x35] + 0x58) |= 0x20;
    aria_text_clear();
    EWRAM_A074 |= 2;
    statue[0xA] = 0;
    statue[0xB] = 0;
    statue[0xD] = 0;
#ifndef ARIA_MUT_SWAP_STALE_STATUE
    /* Lane PA (docs/design/m15-playtest-castle.md 1): the statue as Object1CCreate leaves it, so that its "saved"
     * sequence runs again. That sequence waits on flags its two children set in the statue (+0x31 in state 20, +0x32
     * and +0x33 in state 21; cvaos sub_08055070) and starts them through +0x24 bit 1; the children end with the first
     * sequence. Kept with the flags still set, a second save stuck in state 21 with sub-state 0 and the hero held
     * (SetPlayerInput every frame): the lead's "saved again ... and it crashed". VERIFIED (statue_twice.py: state 21,
     * the hold 4, no child left). So the glow (+0x1C), the save's flag (+0x24 bit 1), the prompt's (+0x16) and the
     * children's (+0x30..+0x33) are cleared and the children made again by the create's own sub_08054E38.
     * ARIA_MUT_SWAP_STALE_STATUE is the check's breakage (none of it). */
    *(volatile u32 *)(statue + 0x1C) = 0;
    *(volatile u16 *)(statue + 0x24) &= (u16)~2u;
    statue[0x16] = 0;
    statue[0x30] = 0;
    statue[0x31] = 0;
    statue[0x32] = 0;
    statue[0x33] = 0;
    aria_statue_children((void *)statue);
#endif
    return 1;
}

/* State 1 (swap_hooks.s aria_swap_case1): is ours up? Then the statue's boxes are not shown. */
u32 aria_swap_open(void)
{
    return PHASE != 0;
}

/* State 2 (swap_hooks.s aria_swap_case2): one frame of the dialogue or of the darkening before a swap. */
u32 aria_swap_frame(void *statue)
{
    u32 pressed = aria_input_new;

    (void)statue;
    if (PHASE == 0)
        return R_VANILLA;
    if (PHASE == 2) {
        /* BLDY 1..16, a step a frame; the shadow registers reach the hardware at the frame's end, so the swap waits
         * for the frame after the black one was shown (mode.c's measurement). */
        if (FADE > 16)
            aria_swap_leave();
        aria_disp_bldcnt = 0x00FF;
        aria_disp_bldy = FADE++;
        return R_STAY;
    }
    if (pressed & KEY_RIGHT) {
        CURSOR = (u8)(CURSOR + 1 < N_OPT ? CURSOR + 1 : 0);
        aria_play_song(SONG_MOVE);
        highlight();
    } else if (pressed & KEY_LEFT) {
        CURSOR = (u8)(CURSOR ? CURSOR - 1 : N_OPT - 1);
        aria_play_song(SONG_MOVE);
        highlight();
    }
    if (pressed & KEY_B || (pressed & KEY_A && CURSOR == OPT_CANCEL)) {
        dialogue_close();
        PHASE = 0;
        return R_CANCEL;
    }
    if (pressed & KEY_A && CURSOR == OPT_SAVE) {
        dialogue_close();
        PHASE = 0;
        return R_SAVE;
    }
    if (pressed & KEY_A && CURSOR == OPT_SWAP) {
        dialogue_close();
        aria_play_song(SONG_SWAP);
        SWAPS++;
        PHASE = 2;
        FADE = 1;
    }
    return R_STAY;
}

#if AOF_SAVE_LAYER
/* ---- Lane S2 of R1: the ship's landing after the Omega (docs/design/m14-swap.md 10) ----
 * The lead (2026-11-21, option B): "give the player an option to swap characters when they get in the ship after
 * beating the Omega, and treat that moment as a save, so if the player dies to Julius, they don't have to do the
 * whole escape sequence again". The ship that takes the hero up after the Omega has no prompt and the Omega's room no
 * free OBJ slot for one (src/fusion/crossing.c), so the question is asked where the flight lands (the coordinating
 * session's option A, 2026-11-22: ask first, then commit, so that the save holds the hero the player chose).
 *  - The landing's arrival record says "commit" (crossings/aria.json ship-landing; crossing.c aria_arrive sets
 *    LANDING to L_PENDING). Once the room is in play (game mode 4, gEwramData+0x64 1, as the checks read it) and
 *    L_WAIT frames have passed, "Swap characters?" opens over "Swap" and "Stay", drawn as the statue's dialogue is
 *    (the same glyph area, rows and palette rows), the cursor on Stay. The player is held (gEwramData+0x42C bit 0:
 *    slot 0's update is not called) while it is up. LEFT and RIGHT move (sound 0xF1); A answers after the first
 *    L_QUIET frames (a player pressing on through the flight's last frames does not answer it); B does nothing (the
 *    question must be answered: it is the save).
 *  - Stay: the boxes go, the hold is lifted, crossing.c aria_landing_commit makes the save there, with the hero
 *    standing there: the spot as a statue records it, the hero healed (the ship is a recharge room), the kernel's
 *    commit (aria_native_save, hook A5's path). A death later in the finale restores it: the hero comes back here.
 *  - Swap: the picture darkens as at a statue, then crossing.c aria_landing_swap: the statue's swap, but its re-entry
 *    is this arrival again with the other hero active (the record's place and facing), so the question is asked
 *    again of the hero who now stands there. Nothing is committed until Stay.
 * Called from the HP display's draw (src/aria/doppel.s aria_dg_hud_hook, every frame in play; the Samus unit's HUD
 * draw calls that draw up to three times a frame, so a frame is taken once: LKEY, the frame counter's low byte,
 * gEwramData+0 as cvaos main.c counts it).
 * RAM (aria_swap_state, lane S's 8 bytes; its spare +5..+7): +5 LANDING (0 none or answered, L_PENDING, L_UP, L_FADE),
 * +6 LCURSOR (0 Swap, 1 Stay), +7 LKEY; and +2 (FADE, the statue's darkening counter: never both up, the landing holds
 * the player and its room has no statue) counts the frames before it opens, since it opened, and of its darkening.
 * Breakages (tools/emu_checks/ship_landing.py): ARIA_MUT_LANDING_NO_COMMIT (Stay saves nothing), ARIA_MUT_COMMIT
 * _ORDINARY (crossing.c: every arrival asks). */
void aria_landing_commit(void);                 /* crossing.c */
void aria_landing_swap(void) __attribute__((noreturn));
extern volatile u32 aria_scene_flags;
u32 aria_set_player_input(s32 priority, s32 keys);    /* SetPlayerInput (R2 lane GA: the landing's own hold) */
extern volatile u8 aria_game_mode;
#define LANDING  aria_swap_state[5]
#define LCURSOR  aria_swap_state[6]
#define LKEY     aria_swap_state[7]
#define FRAME_COUNTER (*(volatile u8 *)0x02000000)
#define IN_PLAY  (*(volatile u8 *)0x02000064)
enum { L_NONE = 0, L_PENDING = 1, L_UP = 2, L_FADE = 3 };
#define L_WAIT 30
#define L_QUIET 10
/* Lane S of batch 16 (the lead, 2026-11-27: "have the tractor beam underneath function for the save/swap function just
 * as it did in the docking bay", "Make sure there's an option to save progress"; m14-ship-garden.md 9): the question is
 * the docking bay's (src/fusion/swap.c PROMPTS, the ship's without its flight): "Save, or swap characters?" over Save,
 * Swap and, when the beam asks it (ship.c aria_ship_asking: the hero taken up from under the ship), Cancel; "Save the
 * game?" when no swap is offered (swap_offered, the station's SWAP_OFFERED). The landing's own question (its arrival,
 * the first time and after a swap) has no Cancel: it is the checkpoint the lead asked for (2026-11-21), Save as Stay
 * was. The cursor starts on Save. Drawn as the statue's question (Q_COL, Q_COLS; OPT_COL's places by the count). */
#if AOF_SHIP_DEPART
extern u32 aria_ship_asking(void);              /* ship.c */
#else
static u32 aria_ship_asking(void) { return 0; }
#endif
enum { LA_SAVE = 0, LA_SWAP = 1, LA_CANCEL = 2 };
static const char LQ_SAVE[] = "\x01\x00" "Save the game?" "\x0A";
static const u8 LCOL[3][3] = { { 12 }, { 8, 16 }, { 4, 12, 20 } };   /* the answers' places by their count */
#define EWRAM_A074_PAUSE (*(volatile u8 *)0x0200A074)   /* gEwramData+0xA074 bit 1: the pause (and the map) may open */

/* The answers offered now, in order (LA_*); returns their count. */
static unsigned landing_answers(u8 a[3])
{
    unsigned n = 0;

    a[n++] = LA_SAVE;
    if (swap_offered())
        a[n++] = LA_SWAP;
    if (aria_ship_asking())
        a[n++] = LA_CANCEL;
    return n;
}

static void landing_highlight(void)
{
    u8 a[3];
    unsigned i, n = landing_answers(a);

    for (i = 0; i < n; i++)
        cells(O_ROW, 4, LCOL[n - 1][i], O_COLS, LCURSOR == i ? PAL_ON : PAL_OFF);
}

static void landing_open(void)
{
    u32 keep[0x30 / 4];
    u8 a[3];
    unsigned i, n = landing_answers(a);

    for (i = 0; i < 0x30 / 4; i++)
        keep[i] = aria_text_state[i];
    glyphs_clear();
    aria_text_base((void *)GLYPHS);
    aria_text_window(0, 0, 0x29, 5);
    aria_text_fg(FG);
    box(Q_COL, Q_COLS, 1, a[n > 1 ? 1 : 0] == LA_SWAP ? QUESTION : LQ_SAVE, BG_BOX);
    for (i = 0; i < n; i++)
        box(LCOL[n - 1][i], O_COLS, 3, OPTS[a[i]], BG_OPTION);
    for (i = 0; i < 0x30 / 4; i++)
        aria_text_state[i] = keep[i];
    cells(Q_ROW, 1, Q_COL, Q_COLS, PAL_ON);
    landing_highlight();
}

static void landing_close(void)
{
    unsigned i;

    uncells(Q_ROW, Q_COL, Q_COLS);
    for (i = 0; i < 3; i++)
        uncells(O_ROW, OPT_COL[i], O_COLS);
    for (i = 0; i < 2; i++)
        uncells(O_ROW, LCOL[1][i], O_COLS);
    glyphs_clear();
}

/* The hold's end, when the landing's own question is answered (the beam's is lifted by ship.c once it has lowered the
 * hero): the scene's bit, and the pause open again (Object20Update's sub_0800C5A8(1)). */
static void landing_release(void)
{
    aria_scene_flags &= ~1u;
    EWRAM_A074_PAUSE |= 2;
}

void aria_landing_frame(void)
{
    u32 pressed;

    if (LANDING == L_NONE || LKEY == FRAME_COUNTER)
        return;
#if AOF_SHIP_DEPART
    {
        extern u32 aria_ship_busy(void);    /* lane X2 (ship.c): not while the ship comes down and lowers the hero */
        if (aria_ship_busy())
            return;
    }
#endif
    LKEY = FRAME_COUNTER;
    if (LANDING == L_PENDING) {
        if (aria_game_mode != 4 || IN_PLAY != 1 || ++FADE < L_WAIT)
            return;
        LANDING = L_UP;
        LCURSOR = LA_SAVE;
        FADE = 0;
        landing_open();
    }
    aria_scene_flags |= 1;                       /* held while it is up and while it darkens */
    /* R2 lane GA (docs/design/m14-goal-castle.md): the landing is now 05-07, which holds no story scene (special
     * object 0x20), and only a scene turns the bit above into a hold (Object20Update's SetPlayerInput): measured, the
     * hero walked 28 px under the question there. So the landing holds him itself, as a scene does, every frame.
     * Lane S: and shuts the pause meanwhile, as Object20Update does while a scene holds (sub_0800C5A8(0)). */
    aria_set_player_input(1, 0);
#ifndef ARIA_MUT_SHIP_PAUSE
    EWRAM_A074_PAUSE &= (u8)~2u;
#endif
    if (LANDING == L_FADE) {
        if (FADE > 16)
            aria_landing_swap();
        aria_disp_bldcnt = 0x00FF;
        aria_disp_bldy = FADE++;
        return;
    }
    if (FADE < L_QUIET) {
        FADE++;
        return;
    }
    pressed = aria_input_new;
    {
        u8 a[3];
        unsigned n = landing_answers(a), answer;

        if (LCURSOR >= n)
            LCURSOR = 0;
        if (pressed & (KEY_LEFT | KEY_RIGHT)) {     /* no wrap, as Fusion's */
            u32 c = pressed & KEY_LEFT ? (LCURSOR ? LCURSOR - 1u : 0u) : (LCURSOR + 1u < n ? LCURSOR + 1u : LCURSOR);
            if (c != LCURSOR) {
                LCURSOR = (u8)c;
                aria_play_song(SONG_MOVE);
                landing_highlight();
            }
            return;
        }
        if (pressed & KEY_A)
            answer = a[LCURSOR];
        else if ((pressed & KEY_B) && a[n - 1] == LA_CANCEL)
            answer = LA_CANCEL;                 /* B is Cancel where Cancel is an answer (Fusion's rule) */
        else
            return;
        landing_close();
        if (answer == LA_SWAP) {
            aria_play_song(SONG_SWAP);
            SWAPS++;
            LANDING = L_FADE;
            FADE = 1;
            return;
        }
        aria_play_song(answer == LA_SAVE ? SONG_SWAP : SONG_MOVE);
        if (!aria_ship_asking())
            landing_release();                  /* the beam's: held until ship.c has lowered the hero */
        LANDING = L_NONE;                       /* answered: the HUD hook no longer calls here (doppel.s) */
#ifndef ARIA_MUT_LANDING_NO_COMMIT
        if (answer == LA_SAVE)
            aria_landing_commit();
#endif
    }
}
#endif

#endif
