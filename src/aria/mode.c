/* mode.c - the Samus playtest mode's way back to the station (docs/design/m7-samus-mode.md section 8).
 *
 * The lead (2026-11-15): "Would it be possible to add an option to return to the station via a dialogue interaction
 * with Arikado or Mina?" Built only into the mode's images until R2 (AOF_SAMUS_MODE; the patch "mode-scene-script" was
 * of group samus-mode), now AOF_WAY_BACK (below). All addresses are VANILLA Aria addresses; every engine symbol is
 * named in symbols.txt.
 *
 * Where. The castle's start, room 00-00, holds Aria's story scene object (special object 0x20, update Object20Update
 * 0x0805B510), which runs one step of its script each frame through the table at 0x085266D8, indexed by the entity's
 * +0x30 (m5-samus-castle.md 16). Two of its scripts talk:
 *  - script 3, the opening, which also keeps Mina and Arikado talkable for the rest of that visit: its state 10 waits
 *    for UP or B beside one of them and starts that one's dialogue (sub_08067934; Mina 0xD, Arikado 0xE), state 11
 *    waits for the dialogue to end (sub_08067A04) and goes back to 10 through sub_0805B66C, which closes the box and
 *    lifts the hold. Once the opening has been seen (event flag 0x20) the script deletes itself at its create, so Mina
 *    is not in the room on any later visit (measured: tools/spikes/samus-mode/mina_later.py);
 *  - script 27, Arikado at the castle's start on every later visit (flag 0x20 set): state 1 waits for UP or B beside
 *    him, state 2 for the dialogue's end, state 3 (when his talk is followed by a walk) for that; both end in state 1
 *    through sub_0805B66C.
 * The hook (hooks.s aria_hook_scene_script, a long jump over Object20Update's call of the script) calls
 * aria_mode_scene() in its place: the script runs as before, and when one of these talks has just ended in 00-00
 * (script 3 from 11 to 10, script 27 from 2 or 3 to 1) the question opens. Reading: the lead named Mina or Arikado, so
 * every conversation with either of them there ends with it; and whichever hero is in play is asked (a crossing keeps
 * its hero; nothing here looks at who the hero is).
 *
 * Round R2 (lane GF, docs/design/m14-goal-station.md 6): in every image with AOF_WAY_BACK (--ship-depart, which the
 * randomizer's images have, or --samus-mode), no longer the playtest mode's alone; the patch "mode-scene-script" names
 * that define. The question is not offered once the station's destruct sequence has begun (world flag bit 1).
 *
 * The question is Aria's own save-statue prompt (Object1CUpdate 0x0805474C, its text sub_08054280) with a text of
 * ours: three boxes on BG0 -- "Return to the station?" over "Yes" and "No" -- drawn by Aria's own text engine into the
 * statue's glyph area (0x06005000) with the statue's palette rows (BG rows 13 and 14, which every room already holds:
 * measured in 00-00 and 00-14), and the statue's keys and sounds: LEFT for yes, RIGHT for no (held, as the statue reads
 * them), A to answer, B for no; 0xF1 on a move, 0xF0 for no, 0xF3 for yes. Two things differ, and why:
 *  - The statue's boxes are OBJ sprites from its own graphics set, in OBJ palette row 14 (measured), drawn by a child
 *    entity. OBJ VRAM is short while she plays in the castle (m5-samus-castle.md 11) and row 14 is given to the
 *    freezing stream (m7 section 6). So the boxes here are the text's own cells: the text engine draws every glyph
 *    with a background colour, and a row of spaces above each line gives the box its top. The highlight is the
 *    palette row of an option's cells: index 1 is red in row 14 and dark in row 13.
 *  - The cursor starts on No (the statue's on Yes): the conversation ends with A, and a second A should not send her
 *    across the world. For the same reason A and B do not answer in the question's first 10 frames (Arikado's talk
 *    closes its box a few frames after its last A, so a player pressing on through it met the question already
 *    answered: measured with the spike tools/spikes/samus-mode/way_back.py, WHO=later).
 * While the question is up the scene's script does not run (its state still says "talk ended", and its own trigger
 * would answer UP or B), and the player is held through the scene's own hold (gEwramData+0x42C bit 0, which
 * Object20Update turns into SetPlayerInput(1, 0) every frame). No closes the boxes and ends the talk again with
 * sub_0805B66C, exactly as the talk's own end did. Yes fades the picture to black over 16 frames and leaves through
 * aria_leave (crossing.c), as an exit does: the live copy and the records are written, nothing is committed, and the
 * kernel hands over to AOF_MODE_RETURN_ARRIVAL (layout.json samus_mode.return_arrival: fusion:md-docking-bay-ship).
 *
 * RAM: four bytes of this unit's own, EWRAM 0x0203F7F8 (between the visitor hook and the adventure word; zero at every
 * boot): +0 phase (0 nothing, 1 the question is up, 2 leaving), +1 cursor (1 yes, 0 no), +2 frames since the question
 * opened (up to 10) and then of the fade, +3 the scene's entity slot. VRAM while the question is up: BG0 glyph tiles
 * 0x06005000-0x060067FF (the statue's area) and the map cells of the three boxes; both are zeroed when it closes.
 *
 * Breakages for the check (tools/emu_checks/samus_mode.py): ARIA_MUT_NO_QUESTION (the talk ends as in vanilla Aria)
 * and ARIA_MUT_NO_RETURN (yes answers as no does); for soma-mode, ARIA_MUT_ALWAYS_RETURN (the return's text even
 * before the station has been visited). */
#include "kernel.h"
#include "crossings.h"

#if AOF_WAY_BACK

/* Engine code (symbols.txt). */
void aria_text_base(void *vram);
void aria_text_fg(s32 colour);
void aria_text_bg(s32 colour);
void aria_text_window(u32 x, u32 y, u32 w, u32 h);
void aria_text_pen_px(u32 px, u32 row);
s32 aria_text_draw(const void *text, s32 start);
void aria_play_song(u32 song);
void aria_scene_end_talk(void *entity, s32 keep);
void aria_leave(unsigned target) __attribute__((noreturn));

/* Engine data (symbols.txt). */
extern const u32 aria_scene_scripts[];        /* ROM: the scene scripts' update functions */
extern const u8 aria_font_widths[];           /* ROM: 4 bytes per glyph from 0x20, +1 its width in pixels */
extern volatile u16 aria_input_held, aria_input_new;
extern volatile u32 aria_scene_flags;         /* gEwramData+0x42C: bit 0 = a scene holds the player */
extern volatile u8 aria_cur_sector, aria_cur_room;
extern volatile u16 aria_disp_bldcnt, aria_disp_bldy;
extern u32 aria_text_state[];                 /* the text engine's state, 0x30 bytes */
extern volatile u8 aria_mode_state[];

#define PHASE  aria_mode_state[0]
#define CURSOR aria_mode_state[1]
#define FADE   aria_mode_state[2]
#define SLOT   aria_mode_state[3]

#define ENTITY_BASE 0x020004E4u
#define ENTITY_SIZE 0x84u
#define KEY_A 0x01
#define KEY_B 0x02
#define KEY_RIGHT 0x10
#define KEY_LEFT 0x20
#define SONG_MOVE 0xF1
#define SONG_NO 0xF0
#define SONG_YES 0xF3
#define ANSWER_AFTER 10                             /* frames before A or B answer (a talk ends on an A press) */
#define SCRIPT_OPENING 3
#define SCRIPT_ARIKADO 27

/* Where the question is drawn: the statue's glyph area and BG0's map (BG0CNT 0x1C00 in rooms: char base 0x06000000,
 * map 0x0600E000). The text engine draws into a 256-pixel-wide area of tiles, 32 to a tile row (0x400 bytes); a text
 * row is 12 pixels, so text row r covers pixels 12r..12r+11. The map shows tile rows 1-2 (the question, text row 1,
 * under text row 0's last four pixels) and 4-5 (the options, text row 3, under text row 2's). */
#define GLYPHS 0x06005000u
#define GLYPH_TILE0 0x280u                          /* GLYPHS as a tile number of char base 0 */
#define GLYPH_BYTES (6u * 0x400u)                   /* tile rows 0-5 */
#define BG0_MAP ((volatile u16 *)0x0600E000)
#define PAL_ON 14u                                  /* BG rows of the statue's palette: index 1 red in row 14, */
#define PAL_OFF 13u                                 /* dark in row 13; index 2 near black and 15 white in both */
#define FG 15
#define BG_BOX 2
#define BG_OPTION 1
#define Q_COL 6                                     /* the question's box: map columns 6-23, rows 5-6 */
#define Q_COLS 18
#define Q_ROW 5
#define O_ROW 8                                     /* the options' boxes: map rows 8-9 */
#define YES_COL 8                                   /* columns 8-12 */
#define NO_COL 17                                   /* columns 17-21 */
#define O_COLS 5

static const char QUESTION[] = "\x01\x00" "Return to the station?" "\x0A";
/* m8 (the lead, 2026-11-17, the Soma mode: "Go to the station?" on his first trip). The station has not been visited
 * in this adventure while Fusion's live copy of the active file is not valid (kernel_save_live_valid: New as SOMA
 * starts in the castle with none; the ship's departure, a Fusion exit, writes it). Samus starts on the station, so
 * hers is always the return. ARIA_MUT_ALWAYS_RETURN is the soma-mode check's breakage: the return's text always. */
static const char QUESTION_GO[] = "\x01\x00" "Go to the station?" "\x0A";
static const char YES[] = "\x01\x00" "Yes" "\x0A";
static const char NO[] = "\x01\x00" "No" "\x0A";

static unsigned text_width(const char *s)
{
    unsigned w = 0;
    const u8 *p = (const u8 *)s + 2;

    for (; *p >= 0x20; p++)
        w += aria_font_widths[(*p - 0x20) * 4 + 1];
    return w;
}

/* A run of spaces from pixel x0 to at least x1 on a text row: the box's fill in the background colour. */
static void fill(unsigned x0, unsigned x1, unsigned row)
{
    char buf[2 + 64 + 1];
    unsigned n = 0, w = aria_font_widths[1];       /* the space's width */

    buf[0] = 1;
    buf[1] = 0;
    while (x0 + n * w < x1 && n < 64)
        buf[2 + n++] = ' ';
    buf[2 + n] = 0x0A;
    aria_text_pen_px(x0, row);
    aria_text_draw(buf, 0);
}

/* One box: its fill on the text row above (the top four pixels the map shows) and on its own, then the text centred. */
static void box(unsigned col, unsigned cols, unsigned row, const char *text, s32 bg)
{
    unsigned x0 = col * 8, x1 = (col + cols) * 8;

    aria_text_bg(bg);
    fill(x0, x1, row - 1);
    fill(x0, x1, row);
    aria_text_pen_px(x0 + (x1 - x0 - text_width(text)) / 2, row);
    aria_text_draw(text, 0);
}

/* Map cells: `rows` rows from map row `mrow`, columns col..col+cols-1, showing glyph tile rows from `trow`. */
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
    cells(O_ROW, 4, YES_COL, O_COLS, CURSOR ? PAL_ON : PAL_OFF);
    cells(O_ROW, 4, NO_COL, O_COLS, CURSOR ? PAL_OFF : PAL_ON);
}

/* Draw the three boxes with Aria's text engine; its state is put back as it was, so whoever draws next finds it. */
static void question_open(unsigned slot)
{
    u32 keep[0x30 / 4];
    unsigned i;

    PHASE = 1;
    CURSOR = 0;
    FADE = 0;
    SLOT = (u8)slot;
    aria_scene_flags |= 1;                          /* the scene's hold, as its talk state sets it */
    for (i = 0; i < 0x30 / 4; i++)
        keep[i] = aria_text_state[i];
    glyphs_clear();
    aria_text_base((void *)GLYPHS);
    aria_text_window(0, 0, 0x29, 5);
    aria_text_fg(FG);
#ifdef ARIA_MUT_ALWAYS_RETURN
    box(Q_COL, Q_COLS, 1, QUESTION, BG_BOX);
#else
    box(Q_COL, Q_COLS, 1, kernel_save_live_valid(KERNEL_ENGINE_FUSION) ? QUESTION : QUESTION_GO, BG_BOX);
#endif
    box(YES_COL, O_COLS, 3, YES, BG_OPTION);
    box(NO_COL, O_COLS, 3, NO, BG_OPTION);
    for (i = 0; i < 0x30 / 4; i++)
        aria_text_state[i] = keep[i];
    cells(Q_ROW, 1, Q_COL, Q_COLS, PAL_ON);
    highlight();
}

static void question_close(void)
{
    uncells(Q_ROW, Q_COL, Q_COLS);
    uncells(O_ROW, YES_COL, O_COLS);
    uncells(O_ROW, NO_COL, O_COLS);
    glyphs_clear();
}

/* One frame while the question is up or the picture fades; returns the player's keys (none: she is held). */
static s32 question_frame(void *entity)
{
    u32 held = aria_input_held, pressed = aria_input_new;

    if (PHASE == 2) {
        /* BLDY 1..16, one step a frame; the shadow reaches the hardware at the frame's end, so the hand-over waits
         * for the frame after the black one has been shown. */
        if (FADE > 16)
            aria_leave(AOF_MODE_RETURN_ARRIVAL);    /* the live copy and the records, then the hand-over */
        aria_disp_bldcnt = 0x00FF;                  /* every layer and the backdrop: brightness decrease */
        aria_disp_bldy = FADE++;
        return 0;
    }
    if ((held & KEY_RIGHT) && CURSOR) {
        CURSOR = 0;
        aria_play_song(SONG_MOVE);
        highlight();
    } else if ((held & KEY_LEFT) && !CURSOR) {
        CURSOR = 1;
        aria_play_song(SONG_MOVE);
        highlight();
    }
    if (FADE < ANSWER_AFTER) {                      /* frames since the question opened */
        FADE++;
        return 0;
    }
    if ((pressed & KEY_A) && CURSOR) {
#ifndef ARIA_MUT_NO_RETURN
        aria_play_song(SONG_YES);
        question_close();
        PHASE = 2;
        FADE = 1;
        return 0;
#endif
    }
    if (pressed & (KEY_A | KEY_B)) {
        aria_play_song(SONG_NO);
        question_close();
        PHASE = 0;
        aria_scene_end_talk(entity, 0);             /* the talk's own end again: the hold lifted */
    }
    return 0;
}

/* R2 (lane GF, docs/design/m14-goal-station.md 6): once the station's destruct sequence has begun (world flag bit 1,
 * one-pool images: kernel.h answers 0 in every other) the station is closed and the talk ends as in vanilla Aria. Asked
 * once, when a talk has just ended. ARIA_MUT_WAY_BACK_ALWAYS is the check's breakage: the question regardless. */
static int station_closed(void)
{
#ifdef ARIA_MUT_WAY_BACK_ALWAYS
    return 0;
#else
    return (kernel_world_flags() & KERNEL_WORLD_DESTRUCT) != 0;
#endif
}

static int talk_ended(s32 script, unsigned before, unsigned after)
{
    if (script == SCRIPT_OPENING)
        return before == 11 && after == 10;
    if (script == SCRIPT_ARIKADO)
        return (before == 2 || before == 3) && after == 1;
    return 0;
}

/* Object20Update's call of its scene's script (hooks.s aria_hook_scene_script): returns the script's result, the keys
 * the player gets while the scene holds it. */
s32 aria_mode_scene(volatile u8 *entity)
{
    s32 script = *(volatile s16 *)(entity + 0x30);
    unsigned slot = ((u32)entity - ENTITY_BASE) / ENTITY_SIZE, before = entity[0xA];
    s32 r;

    if (PHASE != 0 && SLOT == slot)
        return question_frame((void *)entity);
#if AOF_ONE_POOL
    extern volatile u8 aria_soul_counts[];
    extern volatile u8 aria_equipped_red_soul;
    extern void aria_opening_soul_undo(u32 n0, u32 w0);  /* crossing.c: lane PB, no red soul from the opening */
    u32 n0 = aria_soul_counts[0], w0 = aria_equipped_red_soul;
#endif
    r = ((s32 (*)(volatile u8 *))aria_scene_scripts[script])(entity);
#if AOF_ONE_POOL
    if (script == SCRIPT_OPENING)
        aria_opening_soul_undo(n0, w0);
#endif
#ifndef ARIA_MUT_NO_QUESTION
    if (PHASE == 0 && aria_cur_sector == 0 && aria_cur_room == 0 && talk_ended(script, before, entity[0xA])
        && !station_closed())
        question_open(slot);
#endif
    return r;
}

#endif
