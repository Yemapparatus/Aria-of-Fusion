/* swapmenu.c - R2 playtest, lane SW: "SWAP" in Soma's menu on the station (docs/design/m15-swap-anywhere.md 4).
 *
 * The lead (2026-11-22): "swap anywhere", asked for from the pause menu; the menu each hero opens in each world gets a
 * "Swap" entry. On the station Soma's pause menu is his Aria-style menu (amenu.c, m9-soma-menu.md), whose main page
 * lists SOULSET, EQUIP, ITEM USE and ABILITY at rows 12-15 of Aria's frame. SWAP is a fifth entry at row 16, drawn as
 * the castle's is (src/aria/menu_swap.c: the label composed at run time from the menu's own letters into BG0 tiles
 * 0x1F0-0x1F5; grey, white under the hand, dark when refused), with its own help line.
 *
 * Choosing it (amenu.c, marked): the menu closes with its own fade out (his record committed first if changed, as at
 * every close); as it leaves, the swap's exit is made pending (fusion_xing_exit = the kernel's resume entry), so the
 * first in-game step after the pause, InGameHandler's case 0, hands over (src/fusion/hooks.s fusion_hook_ingame_case0,
 * fusion_leave): the live copy and his record written, Samus made the active hero, Fusion entered again with
 * KERNEL_LOCAL_RESUME (crossing.c fusion_resume_swap). Nothing is committed, nobody healed. The screen stays black from
 * the menu's fade to the re-entry.
 *
 * Refused (the label dark, A gives Aria's refusal sound): the rule "save rooms" outside a room with a save pad or the
 * gunship; from the mimic's defeat to the Omega's (MARS's SaxDefeated story flag with the event counter below 0x6C,
 * as src/fusion/gomode.c fusion_goal_swap_locked, in images with the station's goal; and the kernel's world flags, as
 * in the castle); a fight: the room's hatches locked and not yet unlocking (gLockedHatches != 0 with gDoorUnlockTimer
 * >= 0: Fusion locks them for a boss and for an ambush); an elevator ride (R2 batch 16, lane K; the lead, 2026-11-27:
 * "I swapped characters mid elevator ride and got stuck, so forbid that"): gSamusData.pose SPOSE_USING_ELEVATOR, which
 * Fusion's code holds from the press on the platform to the stop on the other one, for either hero (his body is Samus's
 * code's while it rides: soma.c), the ride-in of an arrival too. Fusion's own pause refuses scenes and room transitions
 * (ProcessPauseButtonPress: gDisablePauseFlag, gPreventMovementTimer, the pads' poses; not the elevator's pose, which
 * is why the ride is refused here). Absent: the rule "never".
 *
 * RAM: none new (W.swap, a byte of amenu.c's struct Wk in gNonGameplayRam, the menu's own while it is up). Breakages
 * (tools/emu_checks/swap_menu.py): SOMA_MUT_SWAP_NO_ENTRY (no fifth entry), SOMA_MUT_SWAP_NO_REFUSAL (never refused),
 * SOMA_MUT_SWAP_NO_EXIT (the menu closes, no swap). */
#include "kernel.h"

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned u32;
typedef signed char s8;
typedef signed short s16;

#define XING_EXIT (*(volatile u32 *)0x020334F0)          /* the Fusion unit's fusion_xing_exit (its symbols.txt) */
#define EVENT_COUNTER (*(volatile u8 *)0x03000B87)       /* gEventCounter */
#define LOCKED_HATCHES (*(volatile u8 *)0x03004E3B)      /* gLockedHatches (mf linker.ld) */
#define DOOR_UNLOCK_TIMER (*(volatile s8 *)0x03000046)   /* gDoorUnlockTimer */
#define SAMUS_POSE (*(volatile u8 *)0x03001245)          /* gSamusData.pose (mf linker.ld 0x03001244 + 1) */
#define SPOSE_USING_ELEVATOR 0x17                        /* mf include/constants/samus.h */
#define SPRITES 0x03000140u                              /* gSpriteData[24], 0x38 bytes each */
#define SPRITE_SIZE 0x38u
#define SPRITE_COUNT 24u
#define PSPRITE_GUNSHIP 0x1A
#define PSPRITE_SAVE_PAD 0x1F
#define EVENT_OMEGA_DEFEATED 0x6C
#if AOF_GOAL_FUSION
#define MARS_STORY_FLAGS (*(volatile u16 *)(0x030006AC + 0x0C))   /* MARS MiscProgress_StoryFlags (gomode.c) */
#define MARS_STORY_SAX_DEFEATED (1u << 8)
#endif

#define MAP0 ((volatile u16 *)0x0600E000)
#define BG0_TILES 0x06004000u
#define SWAP_TILE 0x1F0u
#define PAL_ON 3u
#define PAL_OFF 7u
#define PAL_DIM 10u

enum { R_NONE = 0, R_ROOMS, R_WINDOW, R_FIGHT, R_RIDE };
u32 soma_warp_entry(void);

u32 soma_swap_entry(void)
{
#ifdef SOMA_MUT_SWAP_NO_ENTRY
    return 0;
#endif
    return kernel_swap_rule() != KERNEL_SWAP_NEVER;
}

static u32 in_save_room(void)
{
    u32 i;

    for (i = 0; i < SPRITE_COUNT; i++) {
        volatile const u8 *s = (volatile const u8 *)(SPRITES + SPRITE_SIZE * i);
        if ((*(volatile const u16 *)s & 1) && !(s[0x34] & 0x80)          /* exists, a primary sprite */
            && (s[0x1D] == PSPRITE_SAVE_PAD || s[0x1D] == PSPRITE_GUNSHIP))
            return 1;
    }
    return 0;
}

/* The refusals a swap and a warp share: the mimic's window, a fight. */
static u32 play_refusal(void)
{
    u32 w = kernel_world_flags();

    if ((w & KERNEL_WORLD_MIMIC) && !(w & KERNEL_WORLD_FLOWN))
        return R_WINDOW;
#if AOF_GOAL_FUSION
    if ((MARS_STORY_FLAGS & MARS_STORY_SAX_DEFEATED) && EVENT_COUNTER < EVENT_OMEGA_DEFEATED)
        return R_WINDOW;
#endif
    if (LOCKED_HATCHES && DOOR_UNLOCK_TIMER >= 0)
        return R_FIGHT;
    return R_NONE;
}

u32 soma_swap_refusal(void)
{
    u32 r;

#ifdef SOMA_MUT_SWAP_NO_REFUSAL
    return R_NONE;
#endif
    r = play_refusal();
    if (r != R_NONE)
        return r;
#ifndef SOMA_MUT_RIDE_SWAP          /* lane K's breakage (tools/emu_checks/swap_ride.py): a ride is not refused */
    if (SAMUS_POSE == SPOSE_USING_ELEVATOR)
        return R_RIDE;              /* lane K, batch 16: an elevator ride, from the press to the stop */
#endif
    if (kernel_swap_rule() == KERNEL_SWAP_SAVE_ROOMS && !in_save_room())
        return R_ROOMS;
    return R_NONE;
}

static u32 px_get(u32 tile, u32 x, u32 y)
{
    u32 a = BG0_TILES + tile * 32 + (x >> 3) * 32 + y * 4 + ((x & 7) >> 1);
    u32 b = *(volatile u8 *)a;
    return (x & 1) ? b >> 4 : b & 15;
}

static void px_put(u32 tile, u32 x, u32 y, u32 v)
{
    u32 a = BG0_TILES + tile * 32 + (x >> 3) * 32 + y * 4 + ((x & 7) >> 1);
    volatile u16 *h = (volatile u16 *)(a & ~1u);
    u32 sh = ((a & 1) << 3) + ((x & 1) << 2);
    *h = (u16)((*h & ~(15u << sh)) | (v << sh));
}

/* As src/aria/menu_swap.c: S of SLEEP, the M of ENEMY upside down, A of ABILITY, P of EQUIP (Aria's menu art, BG0 tiles
 * 0x340 + 16 i, which his menu loads at the same place). */
struct Letter { u16 tile; u8 col, w, flip; };
static const struct Letter LETTERS[4] = { { 0x380, 0, 6, 0 }, { 0x3A0, 21, 7, 1 }, { 0x370, 0, 6, 0 }, { 0x350, 26, 6, 0 } };
/* Batch 14: WARP, as the castle's (src/aria/menu_swap.c): W, A, EQUIP's P with a leg drawn below (R), P. */
static const struct Letter WLETTERS[4] = { { 0x3A0, 21, 7, 1 }, { 0x370, 0, 6, 0 }, { 0x350, 26, 6, 0 },
                                           { 0x350, 26, 6, 0 } };

/* The fifth row's label (SWAP, or WARP: batch 14) at BG0 row `row`, columns 2-7: composed, then its cells in the row
 * for its state. */
void soma_row_label(u32 row, u32 warp, u32 refused, u32 selected)
{
    volatile u32 *t = (volatile u32 *)(BG0_TILES + SWAP_TILE * 32);
    u32 i, x, y, at = 0, pal = refused ? PAL_DIM : selected ? PAL_ON : PAL_OFF;

    for (i = 0; i < 6 * 8; i++)
        t[i] = 0;
    for (i = 0; i < 4; i++) {
        const struct Letter *L = warp ? &WLETTERS[i] : &LETTERS[i];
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
    for (i = 0; i < 6; i++)
        MAP0[row * 32 + 2 + i] = (u16)(pal << 12 | (SWAP_TILE + i));
}

/* The help line's text (amenu.c's text(): to 0x0A). With WARP there, SWAP's says RIGHT reaches it (batch 14). */
const u8 *soma_row_help(u32 warp, u32 ask, u32 refused)
{
    if (warp)
        return (const u8 *)(refused != R_NONE ? "Cannot warp now.\x0A"
                            : ask ? "Lose what is not saved and\x06warp?   A: yes   B: no\x0A"
                            : soma_swap_entry() ? "Warp to the start.\x06LEFT: swap characters.\x0A"
                            : "Warp to the start.\x06What is not saved is lost.\x0A");
    if (soma_warp_entry())
        return (const u8 *)(refused == R_NONE ? "Swap characters.\x06RIGHT: warp to the start.\x0A" :
                            refused == R_ROOMS ? "Swap only in a save room.\x06RIGHT: warp to the start.\x0A"
                            : "Cannot swap characters now.\x06RIGHT: warp to the start.\x0A");
    return (const u8 *)(refused == R_NONE ? "Swap characters.\x0A" :
                        refused == R_ROOMS ? "Swap only in a save room.\x0A" : "Cannot swap characters now.\x0A");
}

/* As the menu leaves with SWAP chosen: the swap's exit made pending; InGameHandler's case 0 hands over. */
void soma_swap_leave(void)
{
#ifndef SOMA_MUT_SWAP_NO_EXIT
    XING_EXIT = 0x10000u | KERNEL_ARRIVAL(KERNEL_ENGINE_FUSION, KERNEL_LOCAL_RESUME);
#endif
}

/* ---- R2 playtest batch 14, lane SW (the lead, 2026-11-26: "Add an option for Soma in the Station to warp to start
 * without swapping to Samus first"; confirmed Reading: it goes where Samus's warp goes; m15-swap-anywhere.md 14). WARP
 * shares the fifth row with SWAP (amenu.c: RIGHT on SWAP shows it, LEFT goes back; A asks, a second A warps). Only on a
 * MARS base (where Samus has MARS's warp to start) in an image with the save layer. Choosing it, the menu closes as for
 * a swap and the warp's exit is made pending: InGameHandler's case 0 (fusion_leave, which writes nothing for a warp)
 * goes through the kernel's warp (the lead, 2026-11-26: "Warp to start loses anything not done since the last save":
 * the checkpoint restored as at a death, the hero kept) to Fusion's KERNEL_LOCAL_WARP, which loads the restored copy
 * at MARS's StartingLocation (crossing.c fusion_warp_start). Nothing is committed. Never refused here (the Reading
 * recorded with the lead's answer: the menus' own refusals only). Breakage: SOMA_MUT_WARP_NO_ENTRY (no WARP). */
u32 soma_warp_entry(void)
{
#if defined(SOMA_MUT_WARP_NO_ENTRY) || !defined(AOF_FUSION_MARS)
    return 0;
#else
    return AOF_SAVE_LAYER;
#endif
}

u32 soma_warp_refusal(void)
{
    return R_NONE;
}

void soma_warp_leave(void)
{
    XING_EXIT = 0x10000u | KERNEL_ARRIVAL(KERNEL_ENGINE_FUSION, KERNEL_LOCAL_WARP);
}

/* ---- The lead, 2026-11-24: "Add a feature to swap characters by holding the two triggers" (docs/design/
 * m15-swap-anywhere.md 13), on the station, as either hero: L and R held with nothing else for LR_FRAMES frames in a
 * row, in play (sub-mode 2), ask for the swap. Fusion's own pause rules come first (ProcessPauseButtonPress: not on a
 * pad, not while saving or dying, not with gDisablePauseFlag, gPreventMovementTimer or a power bomb; accepted, it
 * starts the black fade and lowers the music), then the menu's refusals (soma_swap_refusal, as his menu's and her
 * dialogue's); refused: nothing happens (as Fusion's own refused pause), until L or R is let go. Allowed: the swap's exit made pending and
 * the room's fade-out begun (as src/fusion/swap.c fusion_station_swap: sub-mode 3, the palette copy, the sounds faded),
 * so the next room load hands over (hooks.s fusion_hook_ingame_case0). Called every in-game frame from his HUD's draw
 * (hud.c sa_hud_draw, either hero). Its count: Fusion EWRAM 0x020334FB (granted 2026-11-24, R2-ram.md). SOMA_MUT_LR
 * _SHORT (a check's breakage): 4 frames are enough. */
#define LR_COUNT (*(volatile u8 *)0x020334FB)
#define HELD (*(volatile u16 *)0x030011E8)         /* gButtonInput */
#define SUBMODE (*(volatile s16 *)0x03000BE0)      /* gSubGameMode1: 2 in play */
#ifdef SOMA_MUT_LR_SHORT
#define LR_FRAMES 4
#else
#define LR_FRAMES 60
#endif
#define LR_SPENT 0xFF
extern u32 sa_ProcessPauseButtonPress_orig(void);
extern void sa_ColorFadingStart(u32 type);
extern void sa_ColorEffectCopyPalramToEwramPal2And1(void);
extern void sa_FadeAllSounds(u32 timer);

void soma_lr_frame(void)
{
    u32 c = LR_COUNT;

    if ((HELD & 0x3FF) != 0x300 || SUBMODE != 2) {
        if (c)
            LR_COUNT = 0;
        return;
    }
    if (c == LR_SPENT || !soma_swap_entry())
        return;
    if (++c < LR_FRAMES) {
        LR_COUNT = (u8)c;
        return;
    }
    LR_COUNT = LR_SPENT;
    if (soma_swap_refusal() || !sa_ProcessPauseButtonPress_orig())
        return;                                   /* refused: nothing, as Fusion's own refused pause */
    XING_EXIT = 0x10000u | KERNEL_ARRIVAL(KERNEL_ENGINE_FUSION, KERNEL_LOCAL_RESUME);
    SUBMODE = 3;                                  /* SUB_GAME_MODE_LOADING_ROOM: the fade, then the room load's hand-over */
    sa_ColorFadingStart(2);
    sa_ColorEffectCopyPalramToEwramPal2And1();
    sa_FadeAllSounds(16);
}

