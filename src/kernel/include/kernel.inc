@ kernel.inc - the kernel API for assembly in any unit (.include "kernel.inc"; units get -I src/kernel/include).
@ See kernel.h for the semantics. All four routines are ARM code: from Thumb, call them through a register:
@       ldr     r3, =kernel_take_arrival
@       bl      1f              @ lr = return address with the Thumb bit set
@       ...
@   1:  bx      r3              @ a local "call via r3" stub, as gcc emits for long calls
@ kernel_handover never returns, so a plain "ldr r3, =kernel_handover; bx r3" is enough.
@ The save-layer routines (kernel_save_live_valid, kernel_save_mark_live, kernel_save_clear_live,
@ kernel_save_active_file, kernel_save_set_active_file, kernel_save_invalidate_file, kernel_save_dir_state) are Thumb
@ and follow the AAPCS (r0-r3, r12, lr clobbered; r4-r11 kept); call them with the same idiom. Semantics: kernel.h.

    .equ KERNEL_ENGINE_FUSION, 0
    .equ KERNEL_ENGINE_ARIA, 1
    .equ KERNEL_NO_ARRIVAL, 0xFFFF
    .equ KERNEL_ARRIVAL_ARIA_BIT, 0x8000
    .equ KERNEL_SAVE_FILES, 2
    .equ KERNEL_LOCAL_CONTINUE, AOF_LOCAL_CONTINUE
    .equ KERNEL_FILE_ADVENTURE, 0x01
    .equ KERNEL_FILE_CHECKPOINT, 0x02
    .equ KERNEL_FILE_CK_ARIA, 0x04
@ Checkpoints (kernel.h, docs/design/m1-front-end.md): kernel_save_commit_begin, kernel_save_commit,
@ kernel_save_commit_abort, kernel_save_file_state are Thumb C (AAPCS), called like the save API. kernel_reset_entry
@ and kernel_restore_entry are ARM and never return: "ldr r3, =kernel_reset_entry; bx r3".
    .equ KERNEL_SAVE_SHARED_BIT, 0x04
@ Who the hero is (kernel.h, docs/design/m3-hero-kernel.md): kernel_hero_active, kernel_hero_read, kernel_hero_write,
@ kernel_hero_set_active, kernel_hero_state are Thumb C (AAPCS), called like the save API.
    .equ KERNEL_HERO_SAMUS, 0
    .equ KERNEL_HERO_SOMA, 1
    .equ KERNEL_HERO_SAMUS_SIZE, 0x30
    .equ KERNEL_HERO_SOMA_SIZE, 0x1B0
