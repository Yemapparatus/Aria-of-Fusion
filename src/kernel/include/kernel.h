/* kernel.h - the kernel API for C code in any unit (kernel, src/fusion, src/aria, test hooks).
 *
 * Every kernel entry point is ARM code in the kernel region (0x09000000+), out of Thumb BL range of both engines
 * and of the hook units, so the declarations carry long_call: gcc then calls through a register (bx), which also
 * switches to ARM and back. Units are compiled with -mlong-calls anyway; the attribute keeps this header correct
 * if a file is not.
 *
 * Entry ids (16 bit):  engine << 15 | local index.  Local 0 = "normal boot of that engine" (no arrival point; test
 * images only); 1..N index that engine's arrival table (crossings/<engine>.json, generated into
 * <engine>_arrivals[local - 1]); KERNEL_LOCAL_CONTINUE = "continue from the checkpoint" (load your committed copy,
 * at the position the save holds). KERNEL_NO_ARRIVAL (0xFFFF) is never a valid id.
 *
 * Build defines every unit gets (tools/build_combined.py): AOF_FRONT_END (1 in an image that powers on to the kernel's
 * new/continue screen, 0 in a test image with a cold-boot arrival or the v0 selector), AOF_START_ARRIVAL (the entry
 * id where a new adventure begins), AOF_LOCAL_CONTINUE, AOF_SAVE_LAYER.
 *
 * Contract details: docs/design/m1-crossing-prototype.md, "Contract for the engine tracks" (crossings),
 * docs/design/m1-shared-save.md section 12 (live copies) and docs/design/m1-front-end.md, "Contract for the engine
 * tracks" (checkpoints, entry kinds, reset and death).
 */
#ifndef AOF_KERNEL_H
#define AOF_KERNEL_H

#define KERNEL_ENGINE_FUSION 0u
#define KERNEL_ENGINE_ARIA 1u
#define KERNEL_ARRIVAL(engine, local) ((((unsigned)(engine)) << 15) | ((unsigned)(local) & 0x7FFFu))
#define KERNEL_ARRIVAL_ENGINE(id) (((unsigned)(id) >> 15) & 1u)
#define KERNEL_ARRIVAL_LOCAL(id) ((unsigned)(id) & 0x7FFFu)
#define KERNEL_NO_ARRIVAL 0xFFFFu
#define KERNEL_LOCAL_CONTINUE ((unsigned)AOF_LOCAL_CONTINUE)   /* 0x7FFE (layout.json front_end.local_continue) */

/* Hand the machine to the engine that owns `arrival` and never return.
 * Callable from ARM or Thumb, from System or IRQ mode (not User mode). Masks interrupts, blanks the display to
 * black, silences sound, stops DMA and timers, writes the pending-arrival token, resets the hardware the target's
 * start-up expects, and enters the target's crt0. An unknown local index degrades to local 0 (normal boot).
 * The caller should have faded to black first; nothing is saved. */
void kernel_handover(unsigned arrival) __attribute__((noreturn, long_call));

/* The pending arrival id, or KERNEL_NO_ARRIVAL. Does not clear it. Clobbers r0-r3 and r12 only. */
unsigned kernel_peek_arrival(void) __attribute__((long_call));

/* For an engine's entry hook: if an entry into `engine` is pending, clear it and return its LOCAL index
 * (0 = normal boot, 1..N = arrival table index + 1, KERNEL_LOCAL_CONTINUE = continue from the checkpoint).
 * Otherwise return KERNEL_NO_ARRIVAL and leave the token alone. Clobbers r0-r3 and r12 only. */
unsigned kernel_take_arrival(unsigned engine) __attribute__((long_call));

/* Clear any pending arrival. Clobbers r0-r3 and r12 only. */
void kernel_clear_arrival(void) __attribute__((long_call));

/* ---- The save layer (docs/design/m1-shared-save.md, "Contract for the engine tracks") ----
 * The kernel directory on the save chip records the active adventure file and, per file and per engine, whether
 * that engine's live copy is valid. These routines are Thumb C in the kernel region: call them like the routines
 * above, through a register (gcc does it for C; kernel.inc shows the assembly idiom). AAPCS: r0-r3, r12 and lr
 * clobbered, r4-r11 kept. They use up to about 200 bytes of the caller's stack, read the chip from a loop copied
 * to that stack, write it from ROM, and set the save-chip wait field of WAITCNT (bits 0-1 = 3), leaving it set.
 * Call them from engine code (System mode), not from an interrupt handler. Live copies themselves are written and
 * read by each engine's own save code: Fusion file f's live copy is its backup slot (chip 0x1400 + 0x2400 f), Aria
 * file f's live copy is its slot 2f + 1. */
#define KERNEL_SAVE_FILES 2u

/* 1 if `engine`'s live copy of the active file is valid, else 0 (also 0 for an unknown engine). */
unsigned kernel_save_live_valid(unsigned engine) __attribute__((long_call));

/* Mark / clear `engine`'s live copy of the active file. An exit hook: clear, write the copy, mark, then
 * kernel_handover. Writes the directory only when the flag changes (or a directory copy needs repair). */
void kernel_save_mark_live(unsigned engine) __attribute__((long_call));
void kernel_save_clear_live(unsigned engine) __attribute__((long_call));

/* The active adventure file (0 or 1). A cold boot through the kernel sets 0. */
unsigned kernel_save_active_file(void) __attribute__((long_call));

/* Make `file` active. Returns 1, or 0 (and changes nothing) if file >= KERNEL_SAVE_FILES (Fusion's file C, Aria's
 * third file). Does not touch any live flag. */
unsigned kernel_save_set_active_file(unsigned file) __attribute__((long_call));

/* Clear both engines' live flags of `file` (for example when a game starts or loads that file from its own file
 * select). Returns 1, or 0 for an unknown file. */
unsigned kernel_save_invalidate_file(unsigned file) __attribute__((long_call));

/* Diagnostics: bit 0 primary copy valid, bit 1 backup copy valid, bit 2 both valid and identical. */
unsigned kernel_save_dir_state(void) __attribute__((long_call));

/* ---- Checkpoints, the front end, reset and death (docs/design/m1-front-end.md) ---- */

/* A file's flags (kernel_save_file_state bits 0-7). */
#define KERNEL_FILE_ADVENTURE 0x01u     /* the file holds an adventure (New was chosen; not erased since) */
#define KERNEL_FILE_CHECKPOINT 0x02u    /* it has a checkpoint (a save point was used) */
#define KERNEL_FILE_CK_ARIA 0x04u       /* the checkpoint was made in Aria (a castle statue); clear: Fusion (a station) */

/* A save point in your engine (Thumb C, AAPCS, as the save API above; engine code, not an interrupt handler).
 *   kernel_save_commit_begin(engine)  call after the last store your save makes to anything but your committed copy
 *                                     of the active file and before the first store to it. The kernel copies your
 *                                     current committed copy into your live slot (as a backup) and records that a
 *                                     commit is in progress, so a power cut during your write rolls back to the
 *                                     previous checkpoint. Your live copy is not valid from here on (you are
 *                                     running; your next exit writes it again).
 *   kernel_save_commit(engine)        call after your save wrote and verified your committed copy. The kernel makes
 *                                     the other engine's committed copy equal to its live copy (or records that it
 *                                     has none) and records the checkpoint: made in your engine, a higher number.
 *                                     Returns 1 (0 for an unknown engine). Calling it without begin is allowed; then
 *                                     a power cut during your own write is not protected.
 *   kernel_save_commit_abort(engine)  your save failed after begin: your committed copy is put back as it was.
 * The copies take about a frame (Fusion's 4,608-byte slot) and use under about 400 bytes of your stack. */
void kernel_save_commit_begin(unsigned engine) __attribute__((long_call));
unsigned kernel_save_commit(unsigned engine) __attribute__((long_call));
void kernel_save_commit_abort(unsigned engine) __attribute__((long_call));

/* A file's record: bits 0-7 flags (KERNEL_FILE_*), 8-15 committed copies (bit 1 << engine), 16-23 valid live
 * copies, 24-31 the pending-commit byte if it concerns this file. 0 for an unknown file. */
unsigned kernel_save_file_state(unsigned file) __attribute__((long_call));

/* Back to the kernel's screen, from any state and any privileged mode (soft reset; a native title or file select
 * reached by a route nobody closed). ARM; call through a register. Never returns. In an image without the screen
 * (cold-boot arrival or v0 selector: tests) it does what a power-on does in that image. */
void kernel_reset_entry(void) __attribute__((noreturn, long_call));

/* Death: restore the active file's checkpoint and enter it (the engine it was made in, continuing), or begin the
 * adventure again at the start arrival if it has none. Call after your engine's own death sequence, with the
 * screen black. ARM; through a register; never returns. Nothing but black shows until the engine's first frame. */
void kernel_restore_entry(void) __attribute__((noreturn, long_call));

#endif
