/* TEST ONLY. Replaces Fusion's SoftresetCheck (vanilla 0x080008B4, mf src/softreset.c), which AgbMain calls once
 * per frame, with a version that first hands over to Aria's normal boot after AOF_TEST_HANDOVER_FRAME frames.
 * patches.json writes a long jump (through r3) over the first 8 bytes of SoftresetCheck; we arrive with Fusion's lr,
 * so returning from here returns to AgbMain. The rest re-implements SoftresetCheck exactly. */
#include "kernel.h"

#ifndef AOF_TEST_HANDOVER_FRAME
#define AOF_TEST_HANDOVER_FRAME 120
#endif

extern volatile short gMainGameMode;
extern volatile unsigned char gDisableSoftReset;
extern volatile unsigned short gButtonInput;
extern volatile unsigned short gFrameCounter16Bit;

#define GAME_MODE_SOFT_RESET 2
#define SOFTRESET_KEYS 0x000F /* A, B, SELECT, START */

void test_fusion_softreset_check(void)
{
    if (gFrameCounter16Bit >= AOF_TEST_HANDOVER_FRAME)
        kernel_handover(KERNEL_ARRIVAL(KERNEL_ENGINE_ARIA, 0));

    if (gMainGameMode != GAME_MODE_SOFT_RESET && !gDisableSoftReset
        && (gButtonInput & SOFTRESET_KEYS) == SOFTRESET_KEYS)
        gMainGameMode = GAME_MODE_SOFT_RESET;
}
