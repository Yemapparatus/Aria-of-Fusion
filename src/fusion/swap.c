/* swap.c - lane S of round R1: the save station's swap and saving during the escape (docs/design/m14-swap.md 5).
 *
 * The lead (2026-11-21): a swap is possible only in a save room, in either game; every save room gets a dialogue,
 * save or swap characters; save rooms stay usable during the escape; whether a swap is allowed is seed data. Built
 * into images with the hero units only (AOF_HERO_UNITS) and the save layer. All addresses are VANILLA Fusion
 * addresses (the same bytes on vanilla, mars and mars-demo at every site used here: guards compared per base).
 *
 * The station's answer. Fusion's save station (mf sprites_AI/save_pad.c) takes the hero on its pad and spawns the
 * message banner type 0xC, "Save?" with Yes and No; when the banner has closed, SavePlatformSpawnSavePrompt
 * (0x0801F628) reads its answer (the banner's work2, 1 = Yes) and either saves (SPOSE_SAVING, then Sram_QuickSave,
 * which hook F4 makes a kernel commit) or lets the hero go. swap_hooks.s puts a long jump over that read
 * (0x0801F68C) and asks fusion_station_answer() instead, so that one function decides Save, Cancel or Swap.
 *
 * What the prompt looks like is the lead's question 3 (m14-swap.md 8: one banner with three answers, or Fusion's
 * Yes/No asked twice). Until it is answered fusion_station_answer() is Fusion's own Yes/No: Yes saves, No leaves; the
 * swap is reached only in test images (FUSION_TEST_STATION_ANSWER: the check writes the answer into STATE[1]). The
 * prompt's code will change this one function and add its drawing; the swap itself does not change.
 *
 * The swap (fusion_station_swap): the exit of a crossing with the kernel's resume entry as its target. Fusion's own
 * black fade (ColorFadingStart, as fusion_try_exit), then InGameHandler's case 0 (hooks.s) calls fusion_leave, which
 * writes the live copy and the outgoing hero's record as an exit does, makes the other hero active and hands over to
 * KERNEL_LOCAL_RESUME; Fusion starts again and fusion_resume_swap (crossing.c) loads that live copy: the incoming hero
 * stands on the pad. Nothing is committed: the checkpoint stays the last save.
 *
 * Saving during the escape: not built. SavePadInit asks EventCheckWith_SaveDisabled (0x08060DC8, mf event_checks.c),
 * which disables every save pad from event 103 (the orbit change) on (measured, tools/spikes/swap/escape_save.py). The
 * site is granted, but the lead (2026-11-21) asked for saving to stay off between the destruct sequence and the Omega
 * on "the ship" and is asked what that covers; until then vanilla's answer stands (m14-swap.md 5.4).
 *
 * RAM: STATE, Fusion IWRAM 0x03006FDC-0x03006FDF (lane S's, r6-ram.md; Fusion's start-up clears it; in Aria the same
 * addresses are the Samus unit's IWRAM code, so nothing here runs there): +0 1 while a swap's fade runs, +1 the test
 * answer (test images only: 0 none, 1 + STATION_*), +2 swaps begun (diagnostic), +3 1 = Samus is the hero of this
 * start-up's fresh MARS arrival (crossing.c fusion_arrive, read by fusion_mars_exit_pos).
 *
 * Breakages for the checks (tools/emu_checks/swap_station.py): FUSION_MUT_SWAP_SAME_HERO and FUSION_MUT_SWAP_NO_APPLY
 * (crossing.c). */
#include "kernel.h"
#include "crossings.h"

#if AOF_HERO_UNITS && AOF_SAVE_LAYER

extern void ColorFadingStart(u32 type);
extern void ColorEffectCopyPalramToEwramPal2And1(void);
extern void FadeAllSounds(u32 timer);
extern volatile s16 gSubGameMode1;
extern volatile u32 fusion_xing_exit;

#define STATE ((volatile u8 *)0x03006FDC)
#define SUB_GAME_MODE_LOADING_ROOM 3
#define COLOR_FADING_BLACK 2
#define SWAP_SOUND_FADE 16

enum { STATION_SAVE = 0, STATION_CANCEL = 1, STATION_SWAP = 2 };   /* swap_hooks.s fusion_station_answer_hook */

/* The save station's question, answered. `yes` is the banner's own answer (1 = Yes). The one function the lead's
 * question 3 changes. */
static u32 station_question(u32 yes)
{
#ifdef FUSION_TEST_STATION_ANSWER
    u32 a = STATE[1];

    if (a != 0) {
        STATE[1] = 0;
        return a - 1;
    }
#endif
    return yes == 1 ? STATION_SAVE : STATION_CANCEL;
}

/* Start the swap: an exit's fade, with the resume entry as the exit's target (fusion_leave does the rest). */
static void fusion_station_swap(void)
{
    STATE[0] = 1;
    STATE[2]++;
    fusion_xing_exit = 0x10000u | KERNEL_ARRIVAL(KERNEL_ENGINE_FUSION, KERNEL_LOCAL_RESUME);
    gSubGameMode1 = SUB_GAME_MODE_LOADING_ROOM;
    ColorFadingStart(COLOR_FADING_BLACK);
    ColorEffectCopyPalramToEwramPal2And1();
    FadeAllSounds(SWAP_SOUND_FADE);
}

/* swap_hooks.s, at SavePlatformSpawnSavePrompt's read of the banner's answer: STATION_SAVE (the vanilla yes path),
 * STATION_CANCEL (the vanilla no path) or STATION_SWAP (the swap has begun; the no path then lets the pad go while the
 * picture darkens). A swap the seed's rule does not allow is a Cancel. */
u32 fusion_station_answer(u32 yes)
{
    u32 a = station_question(yes);

    if (a == STATION_SWAP) {
        if (kernel_swap_rule() != KERNEL_SWAP_SAVE_ROOMS)
            return STATION_CANCEL;
        fusion_station_swap();
    }
    return a;
}

#endif
