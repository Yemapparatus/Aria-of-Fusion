@ fusion_lr_gate.s - kgate_fusion_lr: keeps Fusion's erase-all-saves prompt out of a crossing (Thumb).
@
@ Fusion's InitializeGame (vanilla 0x08000798, mf src/init_game.c) reads the keys once and opens the erase-all-saves
@ prompt (gMainGameMode = 6) when the newly pressed keys are exactly L+R. Keys held through a hand-over count as newly
@ pressed there. src/kernel/patches.json ("fusion-lr-gate") replaces the 8 bytes of that test at 0x08000824 with a
@ long jump here (r0 is the jump register; r0 is reloaded below). Register state on entry, from the vanilla code:
@   r4 = &gChangedInput, r5 = 0x03000000 (shifted into the L|R mask below), r6 = 0, r7 = 0 (used after the resume).
@ The displaced instructions are re-done here, then:
@   not exactly L+R                -> vanilla normal path (0x08000870)
@   L+R and an arrival into Fusion -> normal path too: no prompt during a crossing
@   L+R and no pending arrival     -> vanilla erase path (0x0800082C): a cold boot behaves as before
@ kernel_peek_arrival clobbers r0-r3 and r12 only, so r4-r7 survive.

    .syntax unified
    .thumb
    .section .text.kernel_gates, "ax", %progbits
    .global kgate_fusion_lr
    .type kgate_fusion_lr, %function
    .thumb_func
kgate_fusion_lr:
    ldrh    r0, [r4]                    @ displaced: gChangedInput
    lsrs    r5, r5, #16                 @ displaced: r5 = KEY_L | KEY_R
    cmp     r0, r5                      @ displaced
    bne     1f
    ldr     r3, =kernel_peek_arrival
    bl      2f                          @ call via r3 (ARM)
    lsrs    r0, r0, #15                 @ 0 = an arrival into Fusion is pending; 1 = Aria or none (0xFFFF)
    beq     1f
    ldr     r0, =fusion_init_lr_erase
    bx      r0
1:
    ldr     r0, =fusion_init_lr_title
    bx      r0
2:
    bx      r3
    .pool
    .size kgate_fusion_lr, . - kgate_fusion_lr
