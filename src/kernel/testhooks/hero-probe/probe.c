/* TEST ONLY. The hero probe (build_combined.py --test-hooks hero-probe; tools/emu_checks/hero_kernel.py): the front-end
 * probe (testhooks/front-probe, copied: the two cannot be combined) plus commands for the kernel's hero API
 * (docs/design/m3-hero-kernel.md):
 *   7 HERO_STATE    [4..7] = kernel_hero_state() little-endian, [8] = kernel_hero_active()
 *   8 HERO_READ     kernel_hero_read([1], HBUF): [4] = result; the record is in HBUF (EWRAM 0x0203E800)
 *   9 HERO_WRITE    kernel_hero_write(this engine, [1], HBUF): [4] = result (the check fills HBUF first)
 *  10 HERO_ACTIVE   kernel_hero_set_active(this engine, [1]): [4] = result
 *  0x30 CALL       (R2, lane D) the function at EWRAM 0x0203E980 called with the five words after it; [4..7] its result
 *  11 HERO_EXIT     an exit as the engine contract has it: kernel_hero_write(this engine, [1], HBUF), then
 *                   kernel_handover([2] | [3] << 8) (no engine live copy is written: a test of the kernel alone)
 * HBUF: EWRAM 0x0203E800-0x0203E9AF, left alone by both games over 60 frames of play (port-hero-records.md).
 *
 * The front-end probe as copied: lets an emulator check drive the kernel's checkpoint API, reset entry and restore
 * entry from inside either engine, before the engine tracks' own hooks exist (docs/design/m1-front-end.md, "Proofs").
 *
 * Mailbox: IWRAM 0x03007FE0-0x03007FEF (unused by both games and the BIOS; zeroed by every hand-over and by the
 * kernel's quiesce). The check writes [1..3] arguments, then [0] a command; the probe runs it in the engine's next
 * soft-reset check (once a frame, every game mode), writes results to [4..13], [14] = the engine (0xF0 Fusion,
 * 0xA0 Aria) and last [15] = command | 0x80, and clears [0].
 *   1 SAVE      a save point in the running engine, on the kernel's active file f:
 *                 Fusion: gMostRecentSaveFile = f; kernel_save_commit_begin; Fusion's own save code builds the save
 *                 in its EWRAM main copy (SramWrite_WorldData, SramWrite_ToEwram) and writes it to file f's main slot
 *                 with SramWrite (the F1 firewall), then SramCheck; commit, or abort if it differs.
 *                 Aria: kernel_save_commit_begin; SaveData_SaveSlotToSram(2f); commit, or abort on an error.
 *               [4] 1 committed / 2 aborted, [5] the engine's own write result (0 = good).
 *               [1] = 1: begin only (the save and the commit are not made: the commit stays pending).
 *   2 DEATH     kernel_restore_entry()
 *   3 RESET     kernel_reset_entry()
 *   4 ACCEPT    does the game accept file f's committed and live copies?  Fusion: read both slots into its EWRAM
 *               copies with its own reader and run its own test (unk_7fdb0): [4] main, [5] backup (0 = valid).
 *               Aria: SaveData_LoadSlotFromSram(2f) and (2f + 1): [4], [5] (1 = loaded). Changes the game's RAM.
 *   5 HANDOVER  kernel_handover([1] | [2] << 8)
 *   6 STATE     [4..7] = kernel_save_file_state(f) little-endian, [8] = kernel_save_active_file()
 * Fusion's SoftresetCheck is re-done exactly (mf src/softreset.c); Aria's resumes after its displaced instructions. */
#include "kernel.h"

#define BOX ((volatile unsigned char *)0x03007FE0)
#define SRAM_CHIP 0x0E000000u
#define FUSION_SLOT 0x1200u

extern volatile short fp_gMainGameMode;
extern volatile unsigned char fp_gDisableSoftReset, fp_gMostRecentSaveFile;
extern volatile unsigned short fp_gButtonInput;
extern void *const fp_sSaveDataEwramPointers[3];
extern void *const fp_sSaveDataEwramBackupPointers[3];
extern void fp_SramWrite_WorldData(void);
extern void fp_SramWrite_ToEwram(void);
extern void fp_SramWrite(const void *src, void *dst, unsigned n);
extern void fp_SramWriteUnchecked(const void *src, void *dst, unsigned n);
extern void *fp_SramCheck(const void *src, const void *dst, unsigned n);
extern unsigned fp_unk_7fdb0(unsigned backup);
extern unsigned fp_aria_save_slot(int slot);
extern int fp_aria_load_slot(int slot);

#define GAME_MODE_SOFT_RESET 2
#define SOFTRESET_KEYS 0x000F

enum { CMD_SAVE = 1, CMD_DEATH, CMD_RESET, CMD_ACCEPT, CMD_HANDOVER, CMD_STATE,
       CMD_HERO_STATE, CMD_HERO_READ, CMD_HERO_WRITE, CMD_HERO_ACTIVE, CMD_HERO_EXIT };
/* R2 (lane D, tools/emu_checks/drops.py): 0x30 CALL: the function at CALL_ARGS[0] (an address with the Thumb bit)
 * called with CALL_ARGS[1..5] (the fifth on the stack, as a five-argument routine takes it; the check writes them
 * first), its result in [4..7]. A number apart from the others', so that other lanes' new commands do not meet it. */
#define CMD_CALL 0x30
#define CALL_ARGS 0x0203E980u
#define HBUF ((void *)0x0203E800)

static void done(unsigned cmd, unsigned engine_tag)
{
    BOX[14] = (unsigned char)engine_tag;
    BOX[0] = 0;
    BOX[15] = (unsigned char)(cmd | 0x80);
}

static void common(unsigned cmd, unsigned engine)
{
    unsigned f = kernel_save_active_file(), s;
    if (cmd == CMD_DEATH)
        kernel_restore_entry();
    if (cmd == CMD_RESET)
        kernel_reset_entry();
    if (cmd == CMD_HANDOVER) {
        BOX[0] = 0;
        kernel_handover(BOX[1] | (unsigned)BOX[2] << 8);
    }
    if (cmd == CMD_STATE) {      /* if-chain, not a switch: the unit links no libgcc case-table helper */
        s = kernel_save_file_state(f);
        BOX[4] = (unsigned char)s;
        BOX[5] = (unsigned char)(s >> 8);
        BOX[6] = (unsigned char)(s >> 16);
        BOX[7] = (unsigned char)(s >> 24);
        BOX[8] = (unsigned char)f;
    }
    if (cmd == CMD_HERO_STATE) {
        s = kernel_hero_state();
        BOX[4] = (unsigned char)s;
        BOX[5] = (unsigned char)(s >> 8);
        BOX[6] = (unsigned char)(s >> 16);
        BOX[7] = (unsigned char)(s >> 24);
        BOX[8] = (unsigned char)kernel_hero_active();
    }
    if (cmd == CMD_HERO_READ)
        BOX[4] = (unsigned char)kernel_hero_read(BOX[1], HBUF);
    if (cmd == CMD_HERO_WRITE)
        BOX[4] = (unsigned char)kernel_hero_write(engine, BOX[1], HBUF);
    if (cmd == CMD_HERO_ACTIVE)
        BOX[4] = (unsigned char)kernel_hero_set_active(engine, BOX[1]);
    if (cmd == CMD_HERO_EXIT) {
        unsigned to = BOX[2] | (unsigned)BOX[3] << 8;
        kernel_hero_write(engine, BOX[1], HBUF);
        BOX[0] = 0;
        kernel_handover(to);
    }
    if (cmd == CMD_CALL) {
        volatile unsigned *a = (volatile unsigned *)CALL_ARGS;
        unsigned r = ((unsigned (*)(unsigned, unsigned, unsigned, unsigned, unsigned))a[0])(a[1], a[2], a[3], a[4], a[5]);
        BOX[4] = (unsigned char)r;
        BOX[5] = (unsigned char)(r >> 8);
        BOX[6] = (unsigned char)(r >> 16);
        BOX[7] = (unsigned char)(r >> 24);
    }
}

void hprobe_fusion_softreset_check(void)
{
    unsigned cmd = BOX[0];
    if (cmd) {
        unsigned f = kernel_save_active_file();
        unsigned char *main_slot = (unsigned char *)(SRAM_CHIP + 0x0200u + 0x2400u * f);
        unsigned char *backup_slot = (unsigned char *)(SRAM_CHIP + 0x1400u + 0x2400u * f);
        fp_gMostRecentSaveFile = (unsigned char)f;
        if (cmd == CMD_SAVE) {
            kernel_save_commit_begin(KERNEL_ENGINE_FUSION);
            if (BOX[1] != 1) {
                unsigned bad;
                fp_SramWrite_WorldData();
                fp_SramWrite_ToEwram();
                fp_SramWrite(fp_sSaveDataEwramPointers[f], main_slot, FUSION_SLOT);
                bad = fp_SramCheck(fp_sSaveDataEwramPointers[f], main_slot, FUSION_SLOT) != 0;
                BOX[5] = (unsigned char)bad;
                if (bad) {
                    kernel_save_commit_abort(KERNEL_ENGINE_FUSION);
                    BOX[4] = 2;
                } else {
                    kernel_save_commit(KERNEL_ENGINE_FUSION);
                    BOX[4] = 1;
                }
            }
        } else if (cmd == CMD_ACCEPT) {
            fp_SramWriteUnchecked(main_slot, fp_sSaveDataEwramPointers[f], FUSION_SLOT);
            fp_SramWriteUnchecked(backup_slot, fp_sSaveDataEwramBackupPointers[f], FUSION_SLOT);
            BOX[4] = (unsigned char)fp_unk_7fdb0(0);
            BOX[5] = (unsigned char)fp_unk_7fdb0(1);
        } else {
            common(cmd, KERNEL_ENGINE_FUSION);
        }
        done(cmd, 0xF0);
    }
    if (fp_gMainGameMode != GAME_MODE_SOFT_RESET && !fp_gDisableSoftReset
        && (fp_gButtonInput & SOFTRESET_KEYS) == SOFTRESET_KEYS)
        fp_gMainGameMode = GAME_MODE_SOFT_RESET;
}

void hprobe_aria_step(void)
{
    unsigned cmd = BOX[0];
    if (!cmd)
        return;
    {
        unsigned f = kernel_save_active_file();
        if (cmd == CMD_SAVE) {
            kernel_save_commit_begin(KERNEL_ENGINE_ARIA);
            if (BOX[1] != 1) {
                unsigned r = fp_aria_save_slot((int)(2 * f));
                BOX[5] = (unsigned char)(r != 0);
                if (r) {
                    kernel_save_commit_abort(KERNEL_ENGINE_ARIA);
                    BOX[4] = 2;
                } else {
                    kernel_save_commit(KERNEL_ENGINE_ARIA);
                    BOX[4] = 1;
                }
            }
        } else if (cmd == CMD_ACCEPT) {
            BOX[4] = (unsigned char)fp_aria_load_slot((int)(2 * f));
            BOX[5] = (unsigned char)fp_aria_load_slot((int)(2 * f + 1));
        } else {
            common(cmd, KERNEL_ENGINE_ARIA);
        }
        done(cmd, 0xA0);
    }
}
