/* kernel.h - the kernel API for C code in any unit (kernel, src/fusion, src/aria, test hooks).
 *
 * Every kernel entry point is ARM code in the kernel region (0x09000000+), out of Thumb BL range of both engines
 * and of the hook units, so the declarations carry long_call: gcc then calls through a register (bx), which also
 * switches to ARM and back. Units are compiled with -mlong-calls anyway; the attribute keeps this header correct
 * if a file is not.
 *
 * Entry ids (16 bit):  engine << 15 | local index.  Local 0 = "normal boot of that engine" (no arrival point; test
 * images only); 1..N index that engine's arrival table (crossings/<engine>.json, generated into
 * <engine>_arrivals[local - 1]); KERNEL_LOCAL_RESUME = "resume the suspend" (load your live copy);
 * KERNEL_LOCAL_CONTINUE = "continue from the checkpoint" (load your committed copy,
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
#define KERNEL_LOCAL_RESUME ((unsigned)AOF_LOCAL_RESUME)       /* 0x7FFD: resume a one-shot suspend (m5 39): load
                                                                * your LIVE copy, which your own suspend wrote, at
                                                                * the position that save holds; also a swap's
                                                                * re-entry, docs/design/m14-swap.md) */
#define KERNEL_LOCAL_RESUME_LEFT ((unsigned)AOF_LOCAL_RESUME_LEFT) /* 0x7FFC (R1, lane S): as KERNEL_LOCAL_RESUME, the
                                                                * hero facing left (a swap's re-entry) */
#define KERNEL_LOCAL_WARP ((unsigned)AOF_LOCAL_WARP)           /* 0x7FFB (R2 batch 14, lane SW): Fusion's warp to
                                                                * start (load your live copy, which the warp has
                                                                * made the committed one, at MARS's start location;
                                                                * m15-swap-anywhere.md 14) */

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

/* Directory bit 2 of a file's live and committed bytes (kernel_save_file_state bits 10 and 18): the shared block. */
#define KERNEL_SAVE_SHARED_BIT 0x04u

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
#define KERNEL_FILE_SUSPEND 0x08u       /* the file holds a one-shot suspend: Continue resumes it and clears it (m5 39) */
#define KERNEL_FILE_SU_ARIA 0x10u       /* the suspend was made in Aria; clear: Fusion */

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

/* A suspend (Aria's SLEEP, m5 39): call after your own save has written and verified your **live** copy of the
 * active file. The kernel records a one-shot suspend made in your engine and flags your live copy valid; the
 * screen's Continue then enters your engine with KERNEL_LOCAL_RESUME and clears the record, so it is used once.
 * A checkpoint is not touched: a player who dies later, or chooses Continue after resuming, goes to it as before.
 * Returns 1 (0 for an unknown engine or no adventure in the active file). */
unsigned kernel_save_suspend(unsigned engine) __attribute__((long_call));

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

/* A warp to start (R2 batch 14, lane SW; docs/design/m15-swap-anywhere.md 14; the lead, 2026-11-26: "Warp to start
 * loses anything not done since the last save"): restore the active file's checkpoint as kernel_restore_entry does
 * (or begin it again as New if it has none), keep the hero who warped, and enter `arrival` (the castle's start arrival
 * AOF_WARP_ARRIVAL_CASTLE, or KERNEL_ARRIVAL(KERNEL_ENGINE_FUSION, KERNEL_LOCAL_WARP)). Call with the screen black;
 * write nothing first (the restore replaces every live copy). Nothing is committed. ARM; through a register; never
 * returns. */
void kernel_warp_entry(unsigned arrival) __attribute__((noreturn, long_call));

/* ---- Who the hero is: the shared block (docs/design/m3-hero-kernel.md, "Contract for the engine agents") ----
 * Per adventure file the kernel keeps one shared block with a live and a committed copy, like an engine's slots: the
 * active hero (the one standing in the world) and one record per hero with a valid flag. It joins the checkpoint
 * (commit copies live to committed, death and Continue copy back, New makes it fresh with the chosen hero, Erase
 * clears it). Records are opaque to the kernel: KERNEL_HERO_*_SIZE bytes in the format of
 * docs/design/port-hero-records.md (a 0x10-byte header with its own CRC-16, then the payload), made and checked by
 * the engine's serializers. All Thumb C, AAPCS, called like the save API above (engine code in System mode, not an
 * interrupt handler); they read the chip from a stack loop and write it from ROM. Stack: kernel_hero_write and
 * _set_active about 430 bytes, _read, _active and _state about 320 (deepest frames summed from the disassembly).
 * Time: not measured; a write reads the block's 0x21C bytes twice for its CRC and stores about 0x260 bytes, INFERRED
 * a few milliseconds (a fraction of a frame): call the hero API at an exit, an arrival or a save, not every frame. */
#define KERNEL_HERO_SAMUS 0u
#define KERNEL_HERO_SOMA 1u
#define KERNEL_HERO_SAMUS_SIZE 0x30u
#define KERNEL_HERO_SOMA_SIZE 0x1B0u
#define KERNEL_HERO_NATIVE(engine) ((unsigned)(engine))   /* Fusion's own hero is Samus (0), Aria's Soma (1) */
/* m14 (docs/design/m14-foreign-items.md), images built with --one-pool only (AOF_ONE_POOL): a third record, the
 * foreign record, which kernel_hero_read and kernel_hero_write take as id 2 like a hero's (opaque to the kernel, its
 * valid flag hero-state bit 2, in the checkpoint as the records are); kernel_hero_set_active refuses it. In every
 * other image id 2 is refused (0). Its format is the units' (src/kernel/include/foreign.h). */
#define KERNEL_HERO_FOREIGN 2u
#define KERNEL_HERO_FOREIGN_SIZE 0x40u

/* R2 (lane D, docs/design/m14-drops.md), --one-pool images only (block version 3): the drops row, a bit per drop slot
 * (KERNEL_DROP_SLOTS, 0x40 bytes at block offset 0x260), set when a Samus item at that enemy's drop is taken (the
 * lead, 2026-11-22: once only; Aria's own drops repeat as in vanilla). kernel_drop_taken: 1 if bit i is set in the
 * copy the hero calls read (live if valid, else committed), 0 without a block or for i out of range.
 * kernel_drop_take: sets bit i in the live block as kernel_hero_write writes (it joins the checkpoint at the next
 * commit; a death drops it); 1, or 0 for an unknown engine or i out of range. Both 0 in every other image. Each reads
 * the chip (the block's CRC): call them at a kill or a take, never every frame. */
#define KERNEL_DROP_SLOTS 512u
unsigned kernel_drop_taken(unsigned i) __attribute__((long_call));
unsigned kernel_drop_take(unsigned engine, unsigned i) __attribute__((long_call));

/* The hero who walks in: the active hero of the active file. Ask at every arrival (a crossing, Continue, New). */
unsigned kernel_hero_active(void) __attribute__((long_call));

/* Copy `hero`'s record of the active file into buf (KERNEL_HERO_*_SIZE bytes). Returns 1 if the record is valid,
 * else 0 with buf zero-filled (that hero has not been in play in this adventure since New: build him or her fresh
 * from the host's own new-game state). 0 also for an unknown hero. */
unsigned kernel_hero_read(unsigned hero, void *buf) __attribute__((long_call));

/* Store `hero`'s record from buf into the active file's live block and mark it valid; `engine` is the caller
 * (KERNEL_ENGINE_*), recorded as the block's writer. Call at an exit before kernel_handover, and at a save point
 * before kernel_save_commit_begin. Returns 1 (0 for an unknown engine or hero). Torn-write safe: until it returns, the
 * hero calls read the previous valid copy or, if a power cut interrupts it, the checkpoint's. */
unsigned kernel_hero_write(unsigned engine, unsigned hero, const void *buf) __attribute__((long_call));

/* Make `hero` the active hero of the active file. Same rules as kernel_hero_write. Returns 1, or 0 for an unknown
 * engine or hero. Called by a swap (docs/design/m14-swap.md): after the outgoing hero's record and the engine's live
 * copy are written, before the hand-over that re-enters the engine with KERNEL_LOCAL_RESUME. */
unsigned kernel_hero_set_active(unsigned engine, unsigned hero) __attribute__((long_call));

/* ---- The world flags (round R2, the shared notes' R2-ram.md; docs/design/m14-goal-station.md 3) ----
 * Byte 0 of the shared block's world row (version 3, images built with --one-pool only): the finale's milestones,
 * which both engines read. Joined to the checkpoint as the records are (a commit keeps them, a death or Continue
 * returns the checkpoint's, New clears them). Same rules as kernel_hero_write (engine code, not every frame). */
#define KERNEL_WORLD_GRAHAM 0x01u      /* Graham defeated with the seed's souls (lane GA sets it, in the castle) */
#define KERNEL_WORLD_DESTRUCT 0x02u    /* the station's destruct sequence has begun (lane GF, at its banner) */
#define KERNEL_WORLD_FLOWN 0x04u       /* the ship has flown to the castle after the Omega (lane GF, at the flight) */
#define KERNEL_WORLD_MIMIC 0x08u       /* the mimic (SA-X or SO-X) is beaten (lane GF): no swap until the Omega */
#define KERNEL_WORLD_LANDED 0x10u      /* the ship has landed in the castle, in 05-07 (lane X2, src/aria/ship.c) */

/* The world flags of the active file, from the copy the hero calls read (live if valid, else committed); 0 with no
 * block, or in an image without the world row.
 * kernel_world_set: OR `bits` into the active file's live block (made whole first, as kernel_hero_write does); `engine`
 * is the caller. Returns 1, or 0 for an unknown engine or an image without the world row.
 * Only --one-pool images have the row; in every other image both are inline answers (0) and the kernel holds no code
 * for them, so callers need no test of their own. */
#if AOF_ONE_POOL
unsigned kernel_world_flags(void) __attribute__((long_call));
unsigned kernel_world_set(unsigned engine, unsigned bits) __attribute__((long_call));
#else
static inline unsigned kernel_world_flags(void)
{
    return 0;
}
static inline unsigned kernel_world_set(unsigned engine, unsigned bits)
{
    (void)engine;
    (void)bits;
    return 0;
}
#endif

/* The seed's swap rule (src/kernel/swap.c; docs/design/m14-swap.md 4, m15-swap-anywhere.md): KERNEL_SWAP_NEVER,
 * KERNEL_SWAP_SAVE_ROOMS (a save room's dialogue offers the swap, and the pause menu's Swap in a save room) or
 * KERNEL_SWAP_ANYWHERE (R2 playtest, lane SW: the pause menu's Swap anywhere, besides the save rooms' dialogues; the
 * randomizer's default). Ask it, never the byte: the patcher may move the byte. Whether a save room's dialogue
 * offers the swap: kernel_swap_rule() != KERNEL_SWAP_NEVER. */
#define KERNEL_SWAP_NEVER 0u
#define KERNEL_SWAP_SAVE_ROOMS 1u
#define KERNEL_SWAP_ANYWHERE 2u
unsigned kernel_swap_rule(void) __attribute__((long_call));

/* Diagnostics: bits 0-7 active hero, 8-9 valid records (bit hero), 16-23 where it was read (1 live, 2 committed),
 * 24-31 the engine that last wrote the block (0xFF the kernel). With no valid block: the hero recorded at New and
 * 0xFF in bits 24-31, everything else 0. */
unsigned kernel_hero_state(void) __attribute__((long_call));

#endif
