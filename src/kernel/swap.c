/* swap.c - the seed's swap rule (docs/design/m14-swap.md section 4).
 *
 * The lead (2026-11-21): a swap of hero is possible only in a save room, in either game, and whether a swap is allowed
 * is seed data, never hard-coded in an engine (CLAUDE.md). The rule is one byte of the seed region's header (round R2,
 * lane P: docs/design/m14-patcher.md; tools/rando/patch/header.py), written after the image is assembled from the
 * seed's SeedSpec or from build_combined.py --swap-rule; its address is the build define AOF_SEED_HEADER_SWAP_RULE
 * (combined.json "swap_rule" names it). Every engine asks kernel_swap_rule(); nothing else reads the byte.
 *
 * Values (KERNEL_SWAP_*, kernel.h): 0 never, 1 in save rooms (the images' default), 2 anywhere (R2 playtest, lane SW:
 * the pause menu's Swap; the randomizer's default; docs/design/m15-swap-anywhere.md). The read is volatile: the byte is
 * what the image holds, never a value the compiler knew. */
#include "kernel.h"

unsigned kernel_swap_rule(void)
{
    return *(const volatile unsigned char *)AOF_SEED_HEADER_SWAP_RULE;
}
