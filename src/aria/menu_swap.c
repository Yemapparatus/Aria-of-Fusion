/* menu_swap.c - R2 playtest, lane SW: "Swap" in Aria's pause menu, for either hero in the castle
 * (docs/design/m15-swap-anywhere.md 3).
 *
 * The lead (2026-11-22): "swap anywhere" replaces "swap at save rooms", asked for from the pause menu ("Pause menu
 * entry"); the refusals confirmed the same day: no swap during boss fights and scenes, besides the window from the
 * mimic's defeat to the Omega's; "save rooms only" stays as a setting. Built into images with the hero units only
 * (AOF_HERO_UNITS), and only in a boot of the kernel's adventure. All addresses are VANILLA Aria addresses.
 *
 * Where. START opens the pause menu (page machine sub_08047764, its state at the update's argument +5, its main-page
 * cursor at gEwramData+0x25553, s8 0..6: SOULSET EQUIP ITEM USE ABILITY SLEEP CONFIG ENEMY). The main page lists the
 * seven labels at BG0 rows 12-18, columns 2-7 (BG0 art tiles 0x340 + 16 i, BG palette row 3 for the one under the hand,
 * row 7 for the others), inside a frame of BG1 whose bottom border is row 19; the hand is at row 12 + cursor
 * (sub_08048AD8(1, row)); the help line under it is string 0x362 + cursor (sub_0804728C). cvaos asm code_08040A38.s,
 * read; the layout measured (tools/spikes/swap-anywhere/menu_probe.py).
 *
 * What changes (menu_swap.s, three entries of the page machine's jump table):
 *  - The list has an eighth entry, SWAP, at row 19 (cursor value 7). The frame's bottom border becomes an interior row
 *    (BG1 row 19 takes row 18's cells), so the frame runs to the screen's edge. The label is composed at run time
 *    from the menu's own letters (S of SLEEP, W the M of ENEMY upside down, A of ABILITY, P of EQUIP) into BG0 tiles
 *    0x1F0-0x1F5, which nothing on the main page names. Drawn at every fade-in of the main page (case 2).
 *  - UP from SOULSET and DOWN from ENEMY reach SWAP; from SWAP, UP goes to ENEMY and DOWN to SOULSET (the list wraps
 *    as vanilla's does). On SWAP the help line is ours.
 *  - Allowed: the label is grey (row 7), white under the hand (row 3); A closes the menu (its own fade out) and the
 *    hero swaps in place (crossing.c aria_menu_swap_leave): the facing kept, nothing committed, nobody healed.
 *  - Refused: the label is dark (row 10, whose colour 1 is a dark grey) and stays dark under the hand; A gives Aria's
 *    refusal sound (0xEF) and nothing else. Refused when (swap_refusal): the rule is "save rooms" and no save statue
 *    stands in the room; the world flags say the mimic is beaten and the flight after the Omega has not happened
 *    (m14-goal-station.md 8); a boss fight is on (gEwramData+0x42C bit 1, set by every boss but Chaos for its fight)
 *    or the room is Chaos's; a scene holds the hero (+0x42C bit 0). The menu itself does not open during a room's
 *    transition, and Aria's own START is refused during its scenes (INFERRED from GameModeInGameUpdate; the bit is
 *    asked anyway).
 *  - Absent: the rule is "never", or the boot is not the adventure: the menu is vanilla's.
 * B on SWAP closes the menu as from any entry (the cursor is put back on SOULSET first, so the close is vanilla's).
 *
 * RAM: none of its own. The cursor byte takes 7 while SWAP is under the hand; state 7 (closing) with the cursor at 7
 * is the swap's close. VRAM while the main page shows: BG0 tiles 0x1F0-0x1F5 (VRAM 0x06007E00-0x06007EBF), BG0 map
 * row 19 columns 2-7, BG1 map row 19 columns 0-8; the room's graphics are reloaded when the menu closes, as always.
 *
 * Breakages for the check (tools/emu_checks/swap_menu.py): ARIA_MUT_MENU_NO_SWAP (no eighth entry), ARIA_MUT_MENU_NO
 * _REFUSAL (never refused), ARIA_MUT_MENU_SAME_HERO (crossing.c: the swap re-enters with the same hero). */
#include "kernel.h"

#if AOF_HERO_UNITS

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned u32;
typedef int s32;
typedef signed char s8;
typedef signed short s16;

/* Engine code (symbols.txt). */
void aria_play_song(u32 song);
void aria_text_clear(void);
s32 aria_text_draw(const void *text, s32 start);
void aria_menu_hand(s32 kind, s32 row);
void aria_menu_cells(s32 x, s32 y, u32 cell, s32 n);
void aria_menu_help(s32 id);
void aria_menu_swap_leave(void) __attribute__((noreturn));   /* crossing.c */
extern volatile u16 aria_disp_bldy;
extern volatile u32 aria_adventure_word;
extern volatile u32 aria_scene_flags;
extern const u8 aria_statue_update[];

#define ARIA_ADVENTURE_MAGIC 0x41466F41u
#define CURSOR (*(volatile s8 *)0x02025553)
#define ROOM_AREA (*(volatile u8 *)0x0200009E)        /* gEwramData->unk_60 currentArea, currentRoom (the checks' a_room) */
#define ROOM_ROOM (*(volatile u8 *)0x0200009F)
#define ENTITY_BASE 0x020004E4u
#define ENTITY_SIZE 0x84u
#define ENTITY_COUNT 0x80u
#define BG0_MAP ((volatile u16 *)0x0600E000)
#define BG1_MAP ((volatile u16 *)0x0600E800)
#define BG0_TILES 0x06004000u
#define SWAP_TILE 0x1F0u
#define LABEL_X 2
#define LABEL_N 6
#define ROW0 12
#define N_VANILLA 7
#define E_SWAP 7
#define PAL_ON 3u
#define PAL_OFF 7u
#define PAL_DIM 10u
#define FRAME_COLS 9
#define KEY_A 0x01
#define KEY_B 0x02
#define KEY_UP 0x40
#define KEY_DOWN 0x80
#define SONG_MOVE 0xF1
#define SONG_OPEN 0xF3
#define SONG_REFUSED 0xEF
#define HELP_BASE 0x362
#define CHAOS_AREA 0x0B                                /* Chaos's room (Reading; m15-swap-anywhere.md 3) */
#define CHAOS_ROOM 0x14

enum { R_NONE = 0, R_ROOMS, R_WINDOW, R_FIGHT, R_SCENE, R_WALL };

/* R2 playtest batch 14, lane SW (the lead, 2026-11-26: a swap keeps the room's broken blocks; confirmed: "a block that
 * can't be kept broken must at least never leave the hero inside solid ground"; m15-swap-anywhere.md 14). The castle's
 * breakable walls (special objects 0x08 and 0x09) are kept broken by Aria's own save flags (gEwramData+0x344, bit var
 * B: Object08Create and Object09Create delete a wall whose bit is set), and the swap's live copy holds them, so a swap
 * leaves them broken. Of the 18, only two have no flag (special 0x08 with var B 0: 05-14's two; measured,
 * tools/spikes/swap-anywhere/walls_census.py), and are rebuilt by every load of their room. While one of those is
 * broken (its room's entity list in ROM names it, no live wall has its var A), the swap is refused in that room, so no
 * swap can rebuild it around the hero. ARIA_MUT_WALL_REFUSAL_OFF (a check's breakage) leaves this out. */
u32 *aria_room_pointer(s32 area, s32 room);
extern const u8 aria_wall_update[];
static u32 unflagged_wall_broken(void)
{
    const u8 *hdr = (const u8 *)aria_room_pointer(ROOM_AREA, ROOM_ROOM), *e;
    u32 i, k, up = (u32)aria_wall_update | 1;

#ifdef ARIA_MUT_WALL_REFUSAL_OFF
    return 0;
#endif
    if (!hdr)
        return 0;
    e = *(const u8 *const *)(hdr + 0x14);              /* the room's entity list: 12-byte records, x 0x7FFF ends it */
    if ((u32)e < 0x08000000u || (u32)e >= 0x0A000000u)
        return 0;
    for (k = 0; k < 80; k++, e += 12) {
        s32 va;
        if ((e[0] | e[1] << 8) == 0x7FFF)
            break;
        if (e[5] != 2 || e[6] != 8 || (e[10] | e[11]) != 0)
            continue;
        va = (s16)(e[8] | e[9] << 8);
        for (i = 0; i < ENTITY_COUNT; i++) {
            volatile u8 *x = (volatile u8 *)(ENTITY_BASE + ENTITY_SIZE * i);
            if ((*(volatile u32 *)x | 1) == up && *(volatile s16 *)(x + 0x30) == va)
                break;
        }
        if (i == ENTITY_COUNT)
            return 1;                                  /* an unflagged wall of this room is gone: broken */
    }
    return 0;
}

/* The refusals a swap and a warp share: the mimic's window, a boss fight, a scene. */
static u32 play_refusal(void)
{
    u32 w = kernel_world_flags();

    if ((w & KERNEL_WORLD_MIMIC) && !(w & KERNEL_WORLD_FLOWN))
        return R_WINDOW;
    if ((aria_scene_flags & 2) || (ROOM_AREA == CHAOS_AREA && ROOM_ROOM == CHAOS_ROOM))
        return R_FIGHT;
    if (aria_scene_flags & 1)
        return R_SCENE;
    return R_NONE;
}

/* Why the swap is refused here, or R_NONE. Called with the rule already known not to be "never". */
static u32 swap_refusal(void)
{
    u32 r, i;

#ifdef ARIA_MUT_MENU_NO_REFUSAL
    return R_NONE;
#endif
    r = play_refusal();
    if (r != R_NONE)
        return r;
    if (unflagged_wall_broken())
        return R_WALL;
    if (kernel_swap_rule() == KERNEL_SWAP_SAVE_ROOMS) {
        u32 statue = (u32)aria_statue_update;
        for (i = 0; i < ENTITY_COUNT; i++)
            if ((*(volatile u32 *)(ENTITY_BASE + ENTITY_SIZE * i) | 1) == (statue | 1))
                return R_NONE;
        return R_ROOMS;
    }
    return R_NONE;
}

/* Is the eighth entry there at all? */
static u32 swap_entry(void)
{
#ifdef ARIA_MUT_MENU_NO_SWAP
    return 0;
#endif
    return aria_adventure_word == ARIA_ADVENTURE_MAGIC && kernel_swap_rule() != KERNEL_SWAP_NEVER;
}

/* ---- R2 playtest batch 14, lane SW (the lead, 2026-11-26: "Add an option to warp to the start of the castle from
 * inside the castle"; m15-swap-anywhere.md 14): WARP, for either hero, in every boot of the kernel's adventure with the
 * save layer, whatever the swap rule. It shares row 19 with SWAP (the frame has no ninth row, and the two words side by
 * side do not fit inside it): RIGHT on SWAP shows WARP (cursor 8), LEFT goes back; the label is recomposed in the same
 * tiles. A on WARP asks (cursor 9, its own help line), a second A closes the menu and warps (aria_menu_warp_leave):
 * the lead, 2026-11-26, "Warp to start loses anything not done since the last save": the checkpoint restored as at a
 * death, the hero kept, the castle's start arrival, nothing committed; B, LEFT, UP or DOWN take the question back.
 * Never refused here (the Reading recorded with the lead's answer): a restore leaves no fight or sequence half done,
 * and the menu itself does not open in scenes or transitions. Breakage: ARIA_MUT_WARP_NO_ENTRY (no WARP). */
#define E_WARP 8
#define E_WARP_ASK 9
#define KEY_RIGHT 0x10
#define KEY_LEFT 0x20

static u32 warp_entry(void)
{
#ifdef ARIA_MUT_WARP_NO_ENTRY
    return 0;
#endif
    return AOF_SAVE_LAYER && aria_adventure_word == ARIA_ADVENTURE_MAGIC;
}

static u32 warp_refusal(void)
{
    return R_NONE;                                     /* the menus' own refusals only (scenes, transitions) */
}

/* Row 19 at all; WARP on it (under the hand, or the only one there); why its entry is refused. */
static u32 row_entry(void)
{
    return swap_entry() || warp_entry();
}

static u32 row_warp(void)
{
    return CURSOR == E_WARP || CURSOR == E_WARP_ASK || !swap_entry();
}

static u32 row_refusal(void)
{
    return row_warp() ? warp_refusal() : swap_refusal();
}

/* A pixel of a 4bpp BG0 tile in VRAM. */
static u32 px_get(u32 tile, u32 x, u32 y)
{
    u32 a = BG0_TILES + tile * 32 + (x >> 3) * 32 + y * 4 + ((x & 7) >> 1);
    u32 b = *(volatile u8 *)a;
    return (x & 1) ? b >> 4 : b & 15;
}

/* VRAM takes 16-bit stores only: a pixel written through its halfword. */
static void px_put(u32 tile, u32 x, u32 y, u32 v)
{
    u32 a = BG0_TILES + tile * 32 + (x >> 3) * 32 + y * 4 + ((x & 7) >> 1);
    volatile u16 *h = (volatile u16 *)(a & ~1u);
    u32 sh = ((a & 1) << 3) + ((x & 1) << 2);
    *h = (u16)((*h & ~(15u << sh)) | (v << sh));
}

/* The letters: {source label's first tile, first column, width, upside down}. The labels are index-1 pixels in their
 * rows 0-5 (measured: menu_probe.py), each letter 6 or 7 columns wide with one column between. */
struct Letter { u16 tile; u8 col, w, flip; };
static const struct Letter SWAP[4] = {
    { 0x380, 0, 6, 0 },     /* S of SLEEP */
    { 0x3A0, 21, 7, 1 },    /* M of ENEMY, upside down: W */
    { 0x370, 0, 6, 0 },     /* A of ABILITY */
    { 0x350, 26, 6, 0 },    /* P of EQUIP */
};

/* WARP (batch 14): W, A, R and P; the R is EQUIP's P with a leg drawn in its rows 4 and 5 (the art has no R). */
static const struct Letter WARP[4] = {
    { 0x3A0, 21, 7, 1 },    /* M of ENEMY, upside down: W */
    { 0x370, 0, 6, 0 },     /* A of ABILITY */
    { 0x350, 26, 6, 0 },    /* P of EQUIP, and its leg below: R */
    { 0x350, 26, 6, 0 },    /* P of EQUIP */
};

static void compose_label(u32 warp)
{
    volatile u32 *t = (volatile u32 *)(BG0_TILES + SWAP_TILE * 32);
    u32 i, x, y, at = 0;

    for (i = 0; i < LABEL_N * 8; i++)
        t[i] = 0;
    for (i = 0; i < 4; i++) {
        const struct Letter *L = warp ? &WARP[i] : &SWAP[i];
        for (x = 0; x < L->w; x++)
            for (y = 0; y < 6; y++)
                if (px_get(L->tile, L->col + x, L->flip ? 5 - y : y))
                    px_put(SWAP_TILE, at + x, y, 1);
        if (warp && i == 2) {               /* R's leg: "##.##." and "##..##" under the bowl */
            px_put(SWAP_TILE, at + 3, 4, 1);
            px_put(SWAP_TILE, at + 4, 4, 1);
            px_put(SWAP_TILE, at + 4, 5, 1);
            px_put(SWAP_TILE, at + 5, 5, 1);
        }
        at += L->w + 1;
    }
}

static void label(u32 refused)
{
    u32 pal = refused ? PAL_DIM : (CURSOR >= E_SWAP ? PAL_ON : PAL_OFF);

    aria_menu_cells(LABEL_X, ROW0 + E_SWAP, pal << 12 | SWAP_TILE, LABEL_N);
}

static const char HELP_OK[] = "\x01\x00" "Swap characters." "\x0A";
static const char HELP_ROOMS[] = "\x01\x00" "Swap only in a save room." "\x0A";
static const char HELP_NOW[] = "\x01\x00" "Cannot swap characters now." "\x0A";
/* Batch 14: two lines (0x06, Aria's line break; m9-soma-menu.md) when WARP shares the row. */
static const char HELP_OK_W[] = "\x01\x00" "Swap characters." "\x06" "RIGHT: warp to the start." "\x0A";
static const char HELP_ROOMS_W[] = "\x01\x00" "Swap only in a save room." "\x06" "RIGHT: warp to the start." "\x0A";
static const char HELP_NOW_W[] = "\x01\x00" "Cannot swap characters now." "\x06" "RIGHT: warp to the start." "\x0A";
static const char HELP_WARP[] = "\x01\x00" "Warp to the castle's start." "\x06" "What is not saved is lost." "\x0A";
static const char HELP_WARP_S[] = "\x01\x00" "Warp to the castle's start." "\x06" "LEFT: swap characters." "\x0A";
static const char HELP_WARP_NOW[] = "\x01\x00" "Cannot warp now." "\x0A";
static const char HELP_WARP_ASK[] = "\x01\x00" "Lose what is not saved and" "\x06" "warp?   A: yes   B: no" "\x0A";

static void help(u32 refused)
{
    const char *s;

    if (row_warp())
        s = refused != R_NONE ? HELP_WARP_NOW : CURSOR == E_WARP_ASK ? HELP_WARP_ASK
            : swap_entry() ? HELP_WARP_S : HELP_WARP;
    else if (warp_entry())
        s = refused == R_NONE ? HELP_OK_W : refused == R_ROOMS ? HELP_ROOMS_W : HELP_NOW_W;
    else
        s = refused == R_NONE ? HELP_OK : refused == R_ROOMS ? HELP_ROOMS : HELP_NOW;
    aria_text_clear();
    aria_text_draw(s, 0);
}

/* Row 19 under the hand as the cursor now says: its word, its colour, its help line. */
static void show_row(void)
{
    u32 refused = row_refusal();

    compose_label(row_warp());
    label(refused != R_NONE);
    help(refused);
}

/* The seven vanilla labels, none of them under the hand (row 7), as case 3's redraw draws them. */
static void labels_off(void)
{
    u32 i;

    for (i = 0; i < N_VANILLA; i++)
        aria_menu_cells(LABEL_X, ROW0 + i, PAL_OFF << 12 | (0x340 + 16 * i), LABEL_N);
}

/* Case 2 (menu_swap.s aria_menu_case2): the main page fades in; its eighth row is drawn (every frame of the fade: the
 * page's init has just drawn the other seven, and the cost is small). */
void aria_menu_draw(void)
{
    u32 c;

    if (!row_entry())
        return;
    if (CURSOR > E_WARP_ASK || (CURSOR == E_SWAP && !swap_entry()) || (CURSOR > E_SWAP && !warp_entry()))
        CURSOR = 0;                                    /* never seen (B and the closes leave no other); defensive */
    for (c = 0; c < FRAME_COLS; c++)
        BG1_MAP[(ROW0 + E_SWAP) * 32 + c] = BG1_MAP[(ROW0 + E_SWAP - 1) * 32 + c];
    compose_label(row_warp());
    label(row_refusal() != R_NONE);
}

/* Case 3 (menu_swap.s aria_menu_case3): the main page. 0 = vanilla's case 3 runs (the cursor 0..6, no wrap through
 * SWAP); 1 = handled here (the page's common tail runs). rep: repeated keys, pressed: new keys, menu: the page machine's
 * own state (+5 the state). */
u32 aria_menu_main(volatile u8 *menu, u32 rep, u32 pressed)
{
    s32 cur = CURSOR;
    u32 refused;

    if (!row_entry())
        return 0;
    if (cur < E_SWAP) {
        if (rep & KEY_B || pressed & KEY_A)
            return 0;
        if (!((rep & KEY_UP && cur == 0) || (rep & KEY_DOWN && !(rep & KEY_UP) && cur == N_VANILLA - 1)))
            return 0;
        /* onto row 19: SWAP, or WARP when it is alone there */
        aria_play_song(SONG_MOVE);
        CURSOR = (s8)(swap_entry() ? E_SWAP : E_WARP);
        aria_menu_hand(1, ROW0 + E_SWAP);
        labels_off();
        show_row();
        return 1;
    }
    if (rep & KEY_B) {
        if (cur == E_WARP_ASK) {                      /* the question taken back */
            CURSOR = E_WARP;
            aria_play_song(SONG_MOVE);
            show_row();
            return 1;
        }
        CURSOR = 0;                                   /* vanilla's close, not the swap's */
        return 0;
    }
    refused = row_refusal();
    if (pressed & KEY_A) {
        if (refused != R_NONE) {
            aria_play_song(SONG_REFUSED);
            return 1;
        }
        if (cur == E_WARP) {                          /* the question first */
            CURSOR = E_WARP_ASK;
            aria_play_song(SONG_MOVE);
            show_row();
            return 1;
        }
        aria_play_song(SONG_OPEN);
        menu[5] = 7;                                  /* the close; case 7 sees the cursor on SWAP or the question */
        return 1;
    }
    if (rep & (KEY_LEFT | KEY_RIGHT) && !(rep & (KEY_UP | KEY_DOWN))) {
        s8 to = cur;
        if (rep & KEY_RIGHT && cur == E_SWAP && warp_entry())
            to = E_WARP;
        else if (rep & KEY_LEFT && cur != E_SWAP && swap_entry())
            to = E_SWAP;
        if (to != cur) {
            CURSOR = to;
            aria_play_song(SONG_MOVE);
            show_row();
        }
        return 1;
    }
    if (rep & (KEY_UP | KEY_DOWN)) {
        CURSOR = (s8)((rep & KEY_UP) ? N_VANILLA - 1 : 0);
        aria_play_song(SONG_MOVE);
        aria_menu_hand(1, ROW0 + CURSOR);
        compose_label(row_warp());                    /* the row back to its resting word */
        label(row_refusal() != R_NONE);
        aria_menu_cells(LABEL_X, ROW0 + CURSOR, PAL_ON << 12 | (0x340 + 16 * CURSOR), LABEL_N);
        aria_menu_help(HELP_BASE + CURSOR);
    }
    return 1;
}

/* Case 7 (menu_swap.s aria_menu_case7): the menu closes. With the cursor on SWAP it is the swap's close: the same fade
 * out as vanilla's (BLDY + 3 a frame); once black, vanilla's own first step of its close, sub_08047B44 (the menu's
 * entity gone, the room's BG1 set back with the camera kept while the menu showed its art at 0, 0, the room's
 * graphics), so that the spot the swap records is the room's: measured, without it the camera read as 0 and the
 * incoming hero stood at the outgoing one's screen x (142 for 414: castle_try.py). Then the swap, which does not
 * return. 0 = vanilla's case 7; 1 = a frame of the fade (the page's tail runs). Batch 14: with the cursor on WARP's
 * question (9) the same close ends in the warp (crossing.c aria_menu_warp_leave). */
void aria_menu_restore(void);
void aria_menu_warp_leave(void) __attribute__((noreturn));   /* crossing.c */
u32 aria_menu_close(void)
{
    if (!((CURSOR == E_SWAP && swap_entry()) || (CURSOR == E_WARP_ASK && warp_entry())))
        return 0;
    aria_disp_bldy = (u16)(aria_disp_bldy + 3);
    if (aria_disp_bldy > 15) {
        aria_disp_bldy = 16;
#ifndef ARIA_MUT_MENU_NO_RESTORE
        aria_menu_restore();
#endif
        if (CURSOR == E_WARP_ASK)
            aria_menu_warp_leave();
        aria_menu_swap_leave();
    }
    return 1;
}

/* ---- The lead, 2026-11-24: "Add a feature to swap characters by holding the two triggers" (docs/design/
 * m15-swap-anywhere.md 13). In play (game mode 4, gEwramData+0x64 = 1), L and R held with nothing else (no direction,
 * no A, B, SELECT or START) for LR_FRAMES frames in a row ask for the swap; the menu's rules decide (absent: nothing;
 * refused: Aria's refusal sound once, until L or R is let go); allowed: the open sound, the hero held, the picture
 * darkened over 16 frames (as the statue's swap), then the menu's swap (crossing.c aria_menu_swap_leave: the spot as
 * every room entry records it, nobody healed, the facing kept). Called once a frame from the HP display's draw
 * (doppel.s aria_dg_hud_hook; the frame counter's low byte in aria_swap_state +7, the landing's, guards the draw's
 * second and third calls). Its count is aria_swap_state +2 (the statue's and the landing's frame count, neither of
 * which is up then: +0 and +5 zero). ARIA_MUT_LR_SHORT (a check's breakage): 4 frames are enough. */
extern volatile u8 aria_swap_state[];
extern volatile u16 aria_input_held;
extern volatile u8 aria_game_mode;
extern volatile u16 aria_disp_bldcnt;
u32 aria_set_player_input(s32 priority, s32 keys);
#ifdef ARIA_MUT_LR_SHORT
#define LR_FRAMES 4
#else
#define LR_FRAMES 60
#endif
#define LR_SPENT 0xFF
#define LR_KEYS 0x3FF
#define KEY_LR 0x300

void aria_lr_frame(void)
{
    volatile u8 *st = aria_swap_state;
    u32 c = st[2];

    if (st[0] || st[5] || st[7] == *(volatile u8 *)0x02000000)
        return;
    st[7] = *(volatile u8 *)0x02000000;
    if (c > LR_FRAMES && c != LR_SPENT) {                /* the darkening: the hero held */
        aria_scene_flags |= 1;
        aria_set_player_input(1, 0);
        if (c - LR_FRAMES > 16)
            aria_menu_swap_leave();
        aria_disp_bldcnt = 0x00FF;
        aria_disp_bldy = (u16)(c - LR_FRAMES);
        st[2] = (u8)(c + 1);
        return;
    }
    if ((aria_input_held & LR_KEYS) != KEY_LR || aria_game_mode != 4 || *(volatile u8 *)0x02000064 != 1) {
        if (c)
            st[2] = 0;
        return;
    }
    if (c == LR_SPENT || !swap_entry())
        return;
    if (++c < LR_FRAMES) {
        st[2] = (u8)c;
        return;
    }
    if (swap_refusal() != R_NONE) {
        aria_play_song(SONG_REFUSED);
        st[2] = LR_SPENT;
        return;
    }
    aria_play_song(SONG_OPEN);
    st[2] = LR_FRAMES + 1;
}

#endif
