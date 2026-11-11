/* kernel.h - the kernel API for C code in any unit (kernel, src/fusion, src/aria, test hooks).
 *
 * Every kernel entry point is ARM code in the kernel region (0x09000000+), out of Thumb BL range of both engines
 * and of the hook units, so the declarations carry long_call: gcc then calls through a register (bx), which also
 * switches to ARM and back. Units are compiled with -mlong-calls anyway; the attribute keeps this header correct
 * if a file is not.
 *
 * Arrival ids (16 bit):  engine << 15 | local index.  Local 0 = "normal boot of that engine" (no arrival point);
 * 1..N index that engine's arrival table (crossings/<engine>.json, generated into <engine>_arrivals[local - 1]).
 * KERNEL_NO_ARRIVAL (0xFFFF) is never a valid id.
 *
 * Contract details: docs/design/m1-crossing-prototype.md, "Contract for the engine tracks".
 */
#ifndef AOF_KERNEL_H
#define AOF_KERNEL_H

#define KERNEL_ENGINE_FUSION 0u
#define KERNEL_ENGINE_ARIA 1u
#define KERNEL_ARRIVAL(engine, local) ((((unsigned)(engine)) << 15) | ((unsigned)(local) & 0x7FFFu))
#define KERNEL_ARRIVAL_ENGINE(id) (((unsigned)(id) >> 15) & 1u)
#define KERNEL_ARRIVAL_LOCAL(id) ((unsigned)(id) & 0x7FFFu)
#define KERNEL_NO_ARRIVAL 0xFFFFu

/* Hand the machine to the engine that owns `arrival` and never return.
 * Callable from ARM or Thumb, from System or IRQ mode (not User mode). Masks interrupts, blanks the display to
 * black, silences sound, stops DMA and timers, writes the pending-arrival token, resets the hardware the target's
 * start-up expects, and enters the target's crt0. An unknown local index degrades to local 0 (normal boot).
 * The caller should have faded to black first; nothing is saved. */
void kernel_handover(unsigned arrival) __attribute__((noreturn, long_call));

/* The pending arrival id, or KERNEL_NO_ARRIVAL. Does not clear it. Clobbers r0-r3 and r12 only. */
unsigned kernel_peek_arrival(void) __attribute__((long_call));

/* For an engine's entry hook: if an arrival into `engine` is pending, clear it and return its LOCAL index
 * (0 = normal boot, 1..N = arrival table index + 1). Otherwise return KERNEL_NO_ARRIVAL and leave the token alone.
 * Clobbers r0-r3 and r12 only. */
unsigned kernel_take_arrival(unsigned engine) __attribute__((long_call));

/* Clear any pending arrival. Clobbers r0-r3 and r12 only. */
void kernel_clear_arrival(void) __attribute__((long_call));

#endif
