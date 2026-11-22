/* swap.c - the seed's swap rule (docs/design/m14-swap.md section 4).
 *
 * The lead (2026-11-21): a swap of hero is possible only in a save room, in either game, and whether a swap is allowed
 * is seed data, never hard-coded in an engine (CLAUDE.md). The rule is one byte of the image, written by the build
 * (tools/build_combined.py --swap-rule, define AOF_SWAP_RULE; combined.json "swap_rule" names its address) and later
 * by the patcher from the seed. Every engine asks kernel_swap_rule(); nothing else reads the byte, so the patcher of
 * round R2 may move it into its seed tables by changing this file alone.
 *
 * Values (KERNEL_SWAP_*, kernel.h): 0 never, 1 in save rooms (the default). The read is volatile so that the
 * compiler cannot fold the build's value into the callers: the byte is what the image holds. */
#include "kernel.h"

const unsigned char kernel_swap_rule_byte __attribute__((section(".rodata.kernel_swap_rule"))) = AOF_SWAP_RULE;

unsigned kernel_swap_rule(void)
{
    return *(const volatile unsigned char *)&kernel_swap_rule_byte;
}
