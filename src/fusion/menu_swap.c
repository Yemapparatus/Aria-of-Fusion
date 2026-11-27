/* menu_swap.c - R2 playtest, lane SW: "Swap" in Fusion's pause screen, for Samus on the station
 * (docs/design/m15-swap-anywhere.md 4).
 *
 * The lead (2026-11-22): "swap anywhere", asked for from the pause menu; the menu each hero opens in each world gets a
 * "Swap" entry. Samus's pause on the station is Fusion's own: its map, with L for the dialogue that MARS made "Warp to
 * start?" (vanilla: Fusion's Easy Sleep, "Sleep mode?"), R for the status page, SELECT for MARS's map change and A for
 * the room's name. Every key is taken, so the entry is in L's dialogue, which becomes a prompt with three answers as the
 * save stations' (m14-swap.md 10.1): "Warp, or swap characters?" over Warp, Swap and No (vanilla: "Sleep, or swap
 * characters?" over Sleep, Swap and No), the cursor on No, where MARS's starts.
 *  - Warp (Sleep): the dialogue's own Yes path (EasySleepMenuSubroutine's state 2 and on: Fusion's sleep on the vanilla
 *    base; on MARS, since batch 14, the kernel's warp to start instead of MARS's: fusion_sleep_menu below).
 *  - Swap: the pause closes (its state 2), the swap's exit pending (fusion_xing_exit = the kernel's resume entry), so
 *    the first in-game step after the pause hands over (hooks.s fusion_hook_ingame_case0, crossing.c fusion_leave): the
 *    live copy and the heroes' records written, Soma made the active hero, Fusion entered again (fusion_resume_swap,
 *    the pose saved kept). Nothing is committed, nobody healed.
 *  - No, B, L, R: the dialogue closes, as Fusion's.
 * Refused, the dialogue is Fusion's (MARS's) own, unchanged (the entry is absent): the swap rule "never"; the rule
 * "save rooms" outside a room with a save pad or the gunship; from the mimic's defeat to the Omega's
 * (gomode.c fusion_goal_swap_locked; the kernel's world flags in images without the station's goal); a fight: the
 * room's hatches locked and not yet unlocking (gLockedHatches != 0, gDoorUnlockTimer >= 0); an elevator ride
 * (R2 batch 16, lane K; the lead, 2026-11-27: "I swapped characters mid elevator ride and got stuck, so forbid that"):
 * gSamusData.pose SPOSE_USING_ELEVATOR, from the press on the platform to the stop. Fusion's pause itself is refused in
 * scenes and room transitions (ProcessPauseButtonPress), but not during a ride.
 *
 * Where (vanilla addresses; the same bytes on vanilla, mars and mars-demo; read in mf's src/menus/pause_screen.c and
 * the disassembly, measured with tools/spikes/swap-anywhere/station_look.py): the dialogue is BG0 (char base 0, map at
 * 0x0600C000, palette row 15): its question is text line tiles 0x300-0x31B over 0x320-0x33B (map rows 4-5, columns
 * 1-28), its answers 4-tile pieces at the rows' ends (0x31C, 0x35C, 0x39C, 0x3DC over 0x33C, 0x37C, 0x3BC, 0x3FC; map
 * rows 8-9), its cursor the pause screen's OAM entry whose x is gNonGameplayRam + 0x3A (60 Yes, 140 No), its state
 * gNonGameplayRam + 7 (0 No, 1 Yes, 2.. the Yes path), the pause screen's own state gNonGameplayRam + 0x28 (5 this
 * dialogue, 2 close). The text is Fusion's own font (TextDrawCharacter, colour 0: pixels 2 and 3, as the dialogue's).
 *  - fusion_sleep_menu_draw (menu_swap.s, EasySleepMenuInit's entry, 0x08077500): at its stage 7, before BG0 shows,
 *    our question and answers replace the dialogue's.
 *  - fusion_sleep_menu (EasySleepMenuSubroutine's entry, 0x0807ED20): our keys while ours is drawn (the map cell
 *    (13, 8) left empty marks it); Fusion's handler otherwise and from the Yes path on.
 * RAM: none (the cursor's x is the answer). Breakages (tools/emu_checks/swap_menu.py): FUSION_MUT_MENU_NO_SWAP (the
 * dialogue is never ours), FUSION_MUT_MENU_NO_REFUSAL (never refused), FUSION_MUT_MENU_LOADING_POSE (crossing.c). */
#include "kernel.h"
#include "crossings.h"

#if AOF_HERO_UNITS && AOF_SAVE_LAYER

typedef unsigned short u16_t;
typedef signed char s8_t;

extern void SoundPlay(u32 sound);
extern u32 TextGetCharacterWidth(u32 code);
extern void TextDrawCharacter(u32 code, u32 *dst, u32 width, u32 indent, u32 color);
extern volatile u16_t gChangedInput;
extern volatile u8 gEventCounter;
#if AOF_GOAL_FUSION
extern u32 fusion_goal_swap_locked(void);                /* gomode.c */
#endif

#define NGR ((volatile u8 *)0x03001484)                  /* gNonGameplayRam: the pause screen's data */
#define STAGE NGR[7]                                     /* the dialogue's state; EasySleepMenuInit's stage */
#define CURSOR_X (*(volatile u16_t *)(NGR + 0x3A))
#define PAUSE_STATE NGR[0x28]
#define PAUSE_CLOSE 2
#define XING_EXIT (*(volatile u32 *)0x020334F0)          /* fusion_xing_exit (symbols.txt) */
#define DISABLE_SOFT_RESET (*(volatile u8 *)0x03000025)  /* gDisableSoftReset: EasySleepMenuInit's stage 8 sets it */
#define LOCKED_HATCHES (*(volatile u8 *)0x03004E3B)      /* gLockedHatches (mf linker.ld) */
#define DOOR_UNLOCK_TIMER (*(volatile s8_t *)0x03000046)  /* gDoorUnlockTimer */
#define SAMUS_POSE (*(volatile u8 *)0x03001245)          /* gSamusData.pose (mf linker.ld 0x03001244 + 1) */
#define SPOSE_USING_ELEVATOR 0x17                        /* mf include/constants/samus.h */
#define SPRITES 0x03000140u                              /* gSpriteData[24] */
#define PSPRITE_GUNSHIP 0x1A
#define PSPRITE_SAVE_PAD 0x1F
#define TILES 0x06000000u                                /* BG0, char base 0 */
#define MAP ((volatile u16_t *)0x0600C000)
#define PAL 0xF000u
#define Q_TILE 0x300u
#define Q_COLS 25                                        /* our question: 200 px, map columns 2-26 */
#define Q_COL0 2
#define MARK_CELL (8 * 32 + 24)                          /* vanilla: a piece of No (0xF3DD); ours: empty */
#define KEY_A 0x0001
#define KEY_B 0x0002
#define KEY_RIGHT 0x0010
#define KEY_LEFT 0x0020
#define KEY_R 0x0100
#define KEY_L 0x0200
#define SOUND_MOVE 0x1FA
#define SOUND_ANSWER 0x1FB
#define F_QUESTION 0x041F

enum { R_NONE = 0, R_ROOMS, R_WINDOW, R_FIGHT, R_RIDE };
enum { A_STAY = 0, A_VANILLA_YES, A_SWAP, A_NO };

/* The answers: their tile groups (top tiles; the bottoms 0x20 on), their map columns, their cursor x (12 px before). */
static const u16_t A_TILE[3] = { 0x319, 0x35C, 0x39C };   /* the first: the 7 tiles after our question */
static const u8 A_CELLS[3] = { 6, 4, 4 };                  /* "Sleep" is wider than 4 tiles (measured) */
static const u8 A_COL[3] = { 7, 13, 19 };
#define CURSOR_OF(i) ((u16_t)(A_COL[i] * 8 - 12))
#ifdef AOF_FUSION_MARS
static const char QUESTION[] = "Warp, or swap characters?";
static const char FIRST[] = "Warp";
#else
static const char QUESTION[] = "Sleep, or swap characters?";
static const char FIRST[] = "Sleep";
#endif
static const char *const ANSWER[3] = { FIRST, "Swap", "No" };

static u32 fcode(u32 c)                                  /* as swap.c's (the Soma unit's): ASCII to Fusion's codes */
{
    if (c == '?')
        return F_QUESTION;
    if (c >= 0x20 && c < 0x40)
        return c + 0x20;
    if (c >= 'A' && c <= 'Z')
        return c + 0x40;
    if (c >= 'a' && c <= 'z')
        return c + 0x60;
    return 0;
}

static u32 width_of(const char *s)
{
    u32 w = 0, c;

    for (; *s; s++)
        if ((c = fcode((u8)*s)) != 0)
            w += TextGetCharacterWidth(c);
    return w;
}

static void clear_tiles(u32 tile, u32 n)
{
    volatile u32 *p = (volatile u32 *)(TILES + tile * 32);
    u32 i;

    for (i = 0; i < n * 8; i++)
        p[i] = 0;
    p += 0x20 * 8;                                       /* the bottom halves, a tile row (32 tiles) on */
    for (i = 0; i < n * 8; i++)
        p[i] = 0;
}

/* Text s in a line of tiles from `tile` (its bottom half 32 tiles on), starting at pixel x. */
static void draw(u32 tile, u32 x, const char *s)
{
    u32 c, w;

    for (; *s; s++) {
        if ((c = fcode((u8)*s)) == 0)
            continue;
        w = TextGetCharacterWidth(c);
        TextDrawCharacter(c, (u32 *)(TILES + (tile + (x >> 3)) * 32), w, x & 7, 0);
        x += w;
    }
}

static u32 in_save_room(void)
{
    u32 i;

    for (i = 0; i < 24; i++) {
        volatile const u8 *s = (volatile const u8 *)(SPRITES + 0x38 * i);
        if ((*(volatile const u16_t *)s & 1) && !(s[0x34] & 0x80)
            && (s[0x1D] == PSPRITE_SAVE_PAD || s[0x1D] == PSPRITE_GUNSHIP))
            return 1;
    }
    return 0;
}

static u32 refusal(void)
{
    u32 w;

#ifdef FUSION_MUT_MENU_NO_REFUSAL
    return R_NONE;
#endif
    w = kernel_world_flags();
    if ((w & KERNEL_WORLD_MIMIC) && !(w & KERNEL_WORLD_FLOWN))
        return R_WINDOW;
#if AOF_GOAL_FUSION
    if (fusion_goal_swap_locked())
        return R_WINDOW;
#endif
    if (LOCKED_HATCHES && DOOR_UNLOCK_TIMER >= 0)
        return R_FIGHT;
#ifndef FUSION_MUT_RIDE_SWAP        /* lane K's breakage (tools/emu_checks/swap_ride.py): a ride is not refused */
    if (SAMUS_POSE == SPOSE_USING_ELEVATOR)
        return R_RIDE;              /* lane K, batch 16: an elevator ride, from the press to the stop */
#endif
    if (kernel_swap_rule() == KERNEL_SWAP_SAVE_ROOMS && !in_save_room())
        return R_ROOMS;
    return R_NONE;
}

/* Only while Samus is the hero: Soma's pause is his own menu (src/soma/amenu.c), which has its own SWAP. */
static u32 offered(void)
{
#ifdef FUSION_MUT_MENU_NO_SWAP
    return 0;
#endif
    return kernel_swap_rule() != KERNEL_SWAP_NEVER && kernel_hero_active() == KERNEL_HERO_SAMUS
        && refusal() == R_NONE;
}

static u32 ours(void)
{
    return MAP[MARK_CELL] == 0 && MAP[8 * 32 + A_COL[0]] == (u16_t)(PAL | A_TILE[0]);   /* vanilla: (7, 8) empty */
}

/* menu_swap.s, EasySleepMenuInit's entry, every frame of its stages: at stage 7 (BG0 not yet shown), ours replaces the
 * dialogue's question and answers. */
void fusion_sleep_menu_draw(void)
{
    u32 i, r;

    if (STAGE != 7 || ours() || !offered())
        return;
    clear_tiles(Q_TILE, 32);                             /* the question's line and the first answer's tiles */
    draw(Q_TILE, (Q_COLS * 8 - width_of(QUESTION)) / 2, QUESTION);
    for (r = 4; r <= 5; r++)
        for (i = 0; i < 32; i++)
            MAP[r * 32 + i] = i >= Q_COL0 && i < Q_COL0 + Q_COLS ? (u16_t)(PAL | (Q_TILE + (r - 4) * 0x20 + i - Q_COL0)) : 0;
    for (r = 8; r <= 9; r++)
        for (i = 0; i < 32; i++)
            MAP[r * 32 + i] = 0;
    for (i = 0; i < 3; i++) {
        u32 c;
        if (i)
            clear_tiles(A_TILE[i], 4);
        draw(A_TILE[i], 0, ANSWER[i]);
        for (c = 0; c < A_CELLS[i]; c++) {
            MAP[8 * 32 + A_COL[i] + c] = (u16_t)(PAL | (A_TILE[i] + c));
            MAP[9 * 32 + A_COL[i] + c] = (u16_t)(PAL | (A_TILE[i] + 0x20 + c));
        }
    }
}

#if defined(AOF_FUSION_MARS) && !defined(FUSION_MUT_WARP_MARS)
/* Batch 14: the pause closes with the warp to start pending (as the swap's, below). */
static void warp_pending(void)
{
    STAGE = 0;
    XING_EXIT = 0x10000u | KERNEL_ARRIVAL(KERNEL_ENGINE_FUSION, KERNEL_LOCAL_WARP);
    DISABLE_SOFT_RESET = 0;
    PAUSE_STATE = PAUSE_CLOSE;
}
#endif

/* menu_swap.s, EasySleepMenuSubroutine's entry: 0 = Fusion's handler; 1 = handled, the dialogue stays; 2 = handled,
 * the dialogue closes (the routine's TRUE). */
u32 fusion_sleep_menu(void)
{
    u32 nw = gChangedInput, cur, i;

#if defined(AOF_FUSION_MARS) && !defined(FUSION_MUT_WARP_MARS)
    /* R2 playtest batch 14, lane SW (the lead, 2026-11-26: "Warp to start loses anything not done since the last save";
     * Samus's L warp to match the new warps; m15-swap-anywhere.md 14). MARS's warp (its dialogue's Yes path, state 2
     * and on: @ReloadAtStart, which reloaded the EWRAM copy of her last arrival or save) is not run: the moment the
     * dialogue, ours or MARS's own, is on its Yes path, the pause closes with the warp's exit pending, and the first
     * in-game step after the pause hands over (fusion_leave: the kernel's warp restores the checkpoint, keeps the hero,
     * and Fusion's KERNEL_LOCAL_WARP sets her down at MARS's StartingLocation). FUSION_MUT_WARP_MARS (a check's
     * breakage): MARS's own warp, as before. */
    if (STAGE == 2) {
        warp_pending();
        return 1;
    }
#endif
    if (STAGE >= 2 || !ours())
        return 0;
    for (cur = 2, i = 0; i < 3; i++)
        if (CURSOR_X == CURSOR_OF(i))
            cur = i;
    if (CURSOR_X != CURSOR_OF(cur))
        CURSOR_X = CURSOR_OF(cur);                       /* the dialogue opens on No (Fusion's x 140 is ours too) */
    if (nw & KEY_A) {
        SoundPlay(SOUND_ANSWER);
        if (cur == 0) {                                  /* Warp (Sleep): the dialogue's own Yes path */
            STAGE = 2;
            NGR[6] = 0;
            return 1;
        }
        if (cur == 1) {                                  /* Swap: the pause closes, the hand-over is pending */
            XING_EXIT = 0x10000u | KERNEL_ARRIVAL(KERNEL_ENGINE_FUSION, KERNEL_LOCAL_RESUME);
            DISABLE_SOFT_RESET = 0;
            PAUSE_STATE = PAUSE_CLOSE;
            return 1;
        }
        return 2;                                        /* No */
    }
    if (nw & KEY_LEFT && cur > 0) {
        CURSOR_X = CURSOR_OF(cur - 1);
        SoundPlay(SOUND_MOVE);
    } else if (nw & KEY_RIGHT && cur < 2) {
        CURSOR_X = CURSOR_OF(cur + 1);
        SoundPlay(SOUND_MOVE);
    } else if (nw & (KEY_B | KEY_L | KEY_R)) {
        return 2;
    }
    return 1;
}

#endif
