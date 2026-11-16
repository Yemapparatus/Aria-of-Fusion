/* Code that runs from IWRAM (m5, the castle's slow motion: docs/design/m5-samus-speed.md 9).
 *
 * unit.json "iwram" names the range; tools/units.py links the sections .iwram_head, .iwram, .iwram_tail there and loads
 * them right after the unit's .text. samus.c sm_iw_ready() copies them in when the range is all zero (as Aria's
 * start-up leaves IWRAM) and checks the two sentinel words at the ends every frame before anything there is called.
 * Nothing in the range may call out of it: a BL cannot reach the cartridge from IWRAM, so such a call fails the link.
 *
 * Each routine is one body (IW_BODY, always inlined) built twice: a Thumb copy in the cartridge, the fallback, and an
 * ARM copy for IWRAM (IW_FN). Call the IWRAM copy only through a pointer (IW_PICK), so that no direct call is made. */
#ifndef SAMUS_IWRAM_H
#define SAMUS_IWRAM_H

#define IW_FN    __attribute__((target("arm"), section(".iwram"), noinline))
#define IW_BODY  static inline __attribute__((always_inline))
#define IW_MAGIC 0x49574D53u                     /* "SMWI": .iwram_head; .iwram_tail holds its complement */

/* fast ? iwram_fn : rom_fn, as an opaque pointer: the call is always made through a register. */
#define IW_PICK(fast, iw, rom) ({ __typeof__(&(rom)) f_ = (fast) ? (iw) : (rom); __asm__("" : "+r"(f_)); f_; })

IW_BODY void iw_dma32(unsigned int src, unsigned int dst, unsigned int bytes)
{
    *(volatile unsigned int *)0x040000D4u = src;
    *(volatile unsigned int *)0x040000D8u = dst;
    *(volatile unsigned int *)0x040000DCu = (bytes >> 2) | 0x84000000u;
    (void)*(volatile unsigned int *)0x040000DCu;
}

IW_BODY void iw_fill0(unsigned int zero_word, unsigned int dst, unsigned int bytes)
{
    *(volatile unsigned int *)0x040000D4u = zero_word;
    *(volatile unsigned int *)0x040000D8u = dst;
    *(volatile unsigned int *)0x040000DCu = (bytes >> 2) | 0x85000000u;
    (void)*(volatile unsigned int *)0x040000DCu;
}

unsigned int sm_iw_ready(void);                  /* samus.c: 1 when the IWRAM copies may be called this frame */
unsigned int sm_iw_ok(void);                     /* samus.c: the same without copying in or counting (m5 48) */

#endif
