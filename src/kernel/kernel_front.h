/* kernel_front.h - declarations shared inside the kernel unit by save.c, front.c and font.c (not an API for the
 * engine units: that is include/kernel.h). docs/design/m1-front-end.md. */
#ifndef AOF_KERNEL_FRONT_H
#define AOF_KERNEL_FRONT_H

#include "kernel.h"

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;

/* What kernel_front_entry (handover.s) was asked to do. */
#define KFRONT_POWER_ON 1u   /* power-on or BIOS soft reset into kernel_boot (front-end image) */
#define KFRONT_RESET 2u      /* kernel_reset_entry: back to the screen */
#define KFRONT_RESTORE 3u    /* kernel_restore_entry: restore the checkpoint and enter (death) */
#define KFRONT_WARP 4u       /* kernel_warp_entry: a warp to start; the arrival in the request's bits 16-31 (R2 lane SW) */

/* The front end's RAM. No engine is alive while it runs, so it takes the top 4 KiB of EWRAM: its state and map
 * buffer at the bottom, its stack (System mode, set by kernel_front_entry) growing down from the top. kernel_launch
 * zeroes the whole area before the hand-over. Tests read the state block (tools/emu_checks/frontend_*.py). */
#define KFRONT_RAM 0x0203F000u
#define KFRONT_RAM_END 0x02040000u
#define KFRONT_MAGIC 0x4E52464Bu    /* "KFRN" */

/* The font: tile n is character 32 + n. */
#define KFONT_FIRST 32u
#define KFONT_GLYPHS 64u
extern const char kfont_rows[KFONT_GLYPHS][7][6];
#define KFRONT_COLOURS 14u
extern const u16 kfront_palette[KFRONT_COLOURS];   /* font.c */
extern const u8 kfront_confirm_default;  /* font.c */

/* save.c: the front end's view of the directory (docs/design/m1-front-end.md, "The directory"). */
struct ksave_view {
    u8 flags;       /* KERNEL_FILE_* */
    u8 committed;   /* bit (1 << engine) */
    u8 live;        /* bit (1 << engine); bit 2 the shared block */
    u8 hero;        /* the file's hero + 1 (what Continue resumes, or New chose); 0 for an empty file */
    u16 saves;      /* checkpoints made in this adventure */
};
u32 ksave_view(u32 file, struct ksave_view *v);   /* returns the directory state bits (kernel_save_dir_state) */
void ksave_recover(void);                         /* finish or undo a commit a power cut interrupted */
u32 ksave_continue(u32 file);                     /* restore the file's checkpoint; returns the entry id */
u32 ksave_resume(u32 file);                       /* use the file's one-shot suspend (m5 39); returns the entry id */
u32 ksave_new(u32 file, u32 hero);                /* reset the file to a new adventure with that hero; returns
                                                     the hero's start arrival */
void ksave_erase(u32 file);                       /* reset the file to empty */
u32 ksave_seq(void);                              /* m6: the directory's write counter (0 without one) */
void ksave_copy_shared(u32 file, u32 to_live);    /* the shared block's committed <-> live copy (global for tests) */
void ksave_sb_seal(u32 row, u32 seq);             /* seal a shared block: header and CRC, last (global for tests) */

/* handover.s / front_core.s */
void kernel_launch(u32 entry) __attribute__((noreturn, long_call));
void kfront_wait_vblank(void);
void kfront_wait_vblank_irq(void);                /* m6: VBlankIntrWait, once kfront_irq_on has run */
void kfront_irq_on(u32 ie);                       /* m6: our IRQ handler, IE = ie, IME = 1, CPSR.I clear (ARM) */
void kfront_irq_off(void);                        /* m6: IME = 0, IE = 0, CPSR.I set again (ARM) */

#endif
