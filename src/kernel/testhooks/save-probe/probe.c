/* TEST ONLY. The save probe: calls the kernel's save API from both engines and records what it sees.
 *
 * Results: IWRAM 0x03007FE0-0x03007FEF (PROBE_OUT), bytes:
 *   Fusion at its frame counter 60:
 *     [0] active file   [1] live_valid(Fusion)   [2] live_valid(Aria)        (as found)
 *     [3] set_active_file(1)   [4] live_valid(Fusion) after mark_live(Fusion)   [5] active file after
 *     [6] set_active_file(2) (must refuse: 0)   [7] dir_state before   [8] dir_state after   [15] 0xF1
 *   Aria at its frame counter 60:
 *     [0] active file   [1] live_valid(Fusion)   [2] live_valid(Aria)        (as found)
 *     [3] live_valid(Aria) after mark_live(Aria)   [4] live_valid(2) (unknown engine: 0)
 *     [7] dir_state before   [8] dir_state after   [15] 0xA1
 * At frame counter 120 each engine hands over to the other's normal boot. Fusion's SoftresetCheck is re-done
 * exactly (mf src/softreset.c); Aria's resumes after its displaced instructions (probe_hook.s). */
#include "kernel.h"

#define PROBE_OUT ((volatile unsigned char *)0x03007FE0)

extern volatile short gMainGameMode;
extern volatile unsigned char gDisableSoftReset;
extern volatile unsigned short gButtonInput;
extern volatile unsigned short gFrameCounter16Bit;

#define GAME_MODE_SOFT_RESET 2
#define SOFTRESET_KEYS 0x000F

void probe_fusion_softreset_check(void)
{
    unsigned f = gFrameCounter16Bit;
    if (f == 60) {
        volatile unsigned char *o = PROBE_OUT;
        o[7] = (unsigned char)kernel_save_dir_state();
        o[0] = (unsigned char)kernel_save_active_file();
        o[1] = (unsigned char)kernel_save_live_valid(KERNEL_ENGINE_FUSION);
        o[2] = (unsigned char)kernel_save_live_valid(KERNEL_ENGINE_ARIA);
        o[3] = (unsigned char)kernel_save_set_active_file(1);
        kernel_save_mark_live(KERNEL_ENGINE_FUSION);
        o[4] = (unsigned char)kernel_save_live_valid(KERNEL_ENGINE_FUSION);
        o[5] = (unsigned char)kernel_save_active_file();
        o[6] = (unsigned char)kernel_save_set_active_file(2);
        o[8] = (unsigned char)kernel_save_dir_state();
        o[15] = 0xF1;
    }
    if (f >= 120)
        kernel_handover(KERNEL_ARRIVAL(KERNEL_ENGINE_ARIA, 0));
    if (gMainGameMode != GAME_MODE_SOFT_RESET && !gDisableSoftReset
        && (gButtonInput & SOFTRESET_KEYS) == SOFTRESET_KEYS)
        gMainGameMode = GAME_MODE_SOFT_RESET;
}

void probe_aria_step(unsigned frame)
{
    if (frame == 60) {
        volatile unsigned char *o = PROBE_OUT;
        o[7] = (unsigned char)kernel_save_dir_state();
        o[0] = (unsigned char)kernel_save_active_file();
        o[1] = (unsigned char)kernel_save_live_valid(KERNEL_ENGINE_FUSION);
        o[2] = (unsigned char)kernel_save_live_valid(KERNEL_ENGINE_ARIA);
        kernel_save_mark_live(KERNEL_ENGINE_ARIA);
        o[3] = (unsigned char)kernel_save_live_valid(KERNEL_ENGINE_ARIA);
        o[4] = (unsigned char)kernel_save_live_valid(2);
        o[8] = (unsigned char)kernel_save_dir_state();
        o[15] = 0xA1;
    }
    if (frame >= 120)
        kernel_handover(KERNEL_ARRIVAL(KERNEL_ENGINE_FUSION, 0));
}
