@ handover.s - kernel_handover: hand the machine from the running engine to the other one (ARM; never returns).
@
@ Call with r0 = arrival id (engine << 15 | local index; local 0 = normal boot of that engine). Reachable from
@ Thumb through a register (bx). Works from System or IRQ mode (any privileged mode; never User mode, which neither
@ engine uses). Uses no stack and no RAM except the hardware it resets and the token.
@
@ Sequence (each step's reason is in docs/design/m1-crossing-prototype.md, section "The hand-over"):
@   1. CPSR: System mode, IRQ and FIQ masked. IME = 0, IE = 0, every pending IF bit acknowledged, DISPSTAT = 0.
@   2. DMA off: the sound FIFO channels (DMA1, DMA2) first, then DMA0 (HBlank effects) and DMA3.
@   3. Sound off: both FIFOs' sample latches run empty (3a, 2026-11-28), both FIFOs reset, DMA sound and PSG
@      routing cleared, master enable off (SOUNDCNT_X = 0, which on hardware also resets the PSG registers).
@      SOUNDBIAS is left alone (both engines expect the BIOS value).
@   4. Timers 0-3 stopped, reload values and counts set to 0 (timer 0/1 clock the sound FIFOs).
@   5. Display black WITHOUT forced blank: backdrop colour = black, DISPCNT = 0 (no layers). Forced blank shows WHITE
@      on hardware, so it is avoided. All other display registers zeroed (blending, windows, mosaic, scroll),
@      affine BG2/BG3 set to identity. KEYCNT = 0.
@   6. Palette, VRAM, OAM zeroed, and the IWRAM top area 0x03007E00-0x03007FF3 (both engines' stacks and the BIOS
@      scratch words) zeroed, so nothing of the outgoing engine is left where the incoming engine does not clear.
@      EWRAM and the rest of IWRAM are NOT cleared: both engines DMA-fill them first thing (Fusion and Aria
@      InitializeGame), before reading them. The BIOS words 0x03007FF8 (IntrCheck) and 0x03007FFA (soft-reset
@      flag, 0 = ROM) are zeroed; 0x03007FFC (IRQ vector) is rewritten by each crt0; 0x03007FF7 is not touched.
@   7. The token is written (check byte last).
@   8. WAITCNT = 0 (its power-on value), so the target starts with the wait states its cold boot sees.
@   9. Halt (BIOS SWI 2) until scanline AOF_HANDOVER_SYNC_LINE (layout.json handover.sync_line, the line at which
@      a cold boot enters the cartridge in mGBA) begins, woken by the VCount-match request with IME = 0, so the
@      target always starts at the same cycle of the frame. A polling loop was tried first: its ~40-cycle jitter was
@      enough to flip a race in Fusion's start-up (first VBlank IRQ against first main-loop pass), which shifts its
@      sound mixer by one step. Costs 0-1 frame (on average half a frame).
@  10. Jump to the target's crt0 in ARM state.
@ The only BIOS call is Halt. RegisterRamReset is not used: its timing and side effects on hardware cannot be checked
@ with the emulator's HLE BIOS, and the RAM it would clear is cleared by the engines themselves.

    .syntax unified
    .arm
    .section .text.kernel_handover, "ax", %progbits
    .global kernel_handover
    .type kernel_handover, %function

    .equ REG_BASE, 0x04000000

@ ZERO_RANGE base, end: zero [base, end) with 8-register stores; (end - base) must be a multiple of 64.
@ Uses r0-r3 and r5-r10 (all zero afterwards except r9 = end, r10 = end).
.macro ZERO_RANGE base, end
    ldr     r9, =\base
    ldr     r10, =\end
    mov     r0, #0
    mov     r1, #0
    mov     r2, #0
    mov     r3, #0
    mov     r5, #0
    mov     r6, #0
    mov     r7, #0
    mov     r8, #0
1:
    stmia   r9!, {r0-r3, r5-r8}
    stmia   r9!, {r0-r3, r5-r8}
    cmp     r9, r10
    blo     1b
.endm

@ FIFO_DRAIN: step 3a (bug desk, 2026-11-28; m1-crossing-prototype.md 11). A FIFO plays each word through a 4-byte
@ latch; a FIFO reset empties the queue but not the latch, and only timer ticks with the FIFO routed and the master on
@ move it (mGBA src/gba/audio.c, timer.c). Aria routes FIFO A only, Fusion both with the same mono signal, so after
@ the castle the station's two FIFOs started up to 3 samples apart and their sum was a comb filter (the beta's
@ "muffled" station, until a power-on). Here both queues are emptied, both FIFOs routed and timer 0 ticks 8 times:
@ each latch runs out and stays empty, as at power-on. Timer 1 counts the ticks (count-up); the wait is bounded,
@ whatever the timers do. Needs r0 = 0, r1 = 0x04000080, r12 = REG_BASE; uses r2, r3, r5; leaves SOUNDCNT_X = 0x80,
@ SOUNDCNT_H routed, timers 0 and 1 stopped.
.macro FIFO_DRAIN
    mov     r2, #0x80
    strh    r2, [r1, #0x04]             @ SOUNDCNT_X = 0x80 (master on: the FIFOs are clocked only then)
    ldr     r2, =0xBB00
    strh    r2, [r1, #0x02]             @ SOUNDCNT_H: reset FIFO A and B (queues empty), both routed, both on timer 0
    FIFO_TICKS 0xFFC0, 8                @ 8 overflows, one every 64 cycles
.endm

@ FIFO_TICKS reload, n: timer 0 from `reload` until timer 1 (count-up) has counted n of its overflows, at most 0x400
@ polls; then both stopped. Needs r0 = 0, r12 = REG_BASE; uses r2, r3, r5.
.macro FIFO_TICKS reload, n
    add     r3, r12, #0x100
    strh    r0, [r3, #0x02]             @ TM0CNT_H = 0
    strh    r0, [r3, #0x06]             @ TM1CNT_H = 0
    strh    r0, [r3, #0x04]             @ TM1CNT_L = 0 (reload)
    mov     r2, #0x84
    strh    r2, [r3, #0x06]             @ TM1CNT_H: on, count-up (timer 0's overflows, from 0)
    ldr     r2, =\reload
    strh    r2, [r3, #0x00]             @ TM0CNT_L = reload
    mov     r2, #0x80
    strh    r2, [r3, #0x02]             @ TM0CNT_H: on
    mov     r5, #0x400                  @ at most 0x400 polls
7:
    ldrh    r2, [r3, #0x04]             @ timer 0's overflows so far
    cmp     r2, #\n
    bhs     8f
    subs    r5, r5, #1
    bne     7b
8:
    strh    r0, [r3, #0x02]             @ TM0CNT_H = 0
    strh    r0, [r3, #0x06]             @ TM1CNT_H = 0 (step 4 zeroes both timers' reload and count)
.endm

@ FIFO_SKEW (test only, AOF_TEST_FIFO_SKEW; tools/emu_checks/fifo_latch.py): both latches emptied, then one word into
@ FIFO A alone, routed alone, for one overflow of 256 cycles: FIFO A's latch keeps 1-3 samples and FIFO B's none, the
@ state the castle left behind. Same registers as FIFO_DRAIN.
.macro FIFO_SKEW
    FIFO_DRAIN
    ldr     r2, =0x8B00
    strh    r2, [r1, #0x02]             @ SOUNDCNT_H: reset both, FIFO A routed alone
    str     r0, [r12, #0xA0]            @ FIFO_A: one word (silence)
    FIFO_TICKS 0xFF00, 1
.endm

@ QUIESCE: steps 1 (after the mode switch) to 6 of the sequence above. No stack, no RAM except what it resets.
@ Uses r0-r3, r5-r10 and r12 (r12 = REG_BASE afterwards); keeps r4 and r11.
.macro QUIESCE
    mov     r12, #REG_BASE
    mov     r0, #0
    add     r1, r12, #0x200
    strh    r0, [r1, #0x08]             @ IME = 0
    strh    r0, [r1, #0x00]             @ IE = 0
    ldr     r2, =0xFFFF
    strh    r2, [r1, #0x02]             @ IF: acknowledge everything pending
    strh    r0, [r12, #0x04]            @ DISPSTAT = 0 (no VBlank/HBlank/VCount IRQ requests)

    strh    r0, [r12, #0xC6]            @ 2. DMA1CNT_H (sound FIFO A)
    strh    r0, [r12, #0xD2]            @    DMA2CNT_H (sound FIFO B)
    strh    r0, [r12, #0xBA]            @    DMA0CNT_H
    strh    r0, [r12, #0xDE]            @    DMA3CNT_H

    add     r1, r12, #0x80              @ 3. sound
    strh    r0, [r1, #0x00]             @ SOUNDCNT_L = 0: no tone channel out while the FIFOs are clocked below
.ifdef AOF_TEST_FIFO_SKEW
    FIFO_SKEW                           @ test only: FIFO A's latch left 1-3 samples ahead of FIFO B's
.endif
.ifndef KERNEL_MUT_NO_FIFO_DRAIN
    FIFO_DRAIN                          @ 3a. both FIFOs' sample latches run empty
.endif
    ldr     r2, =0x8800
    strh    r2, [r1, #0x02]             @ SOUNDCNT_H: reset FIFO A and FIFO B
    strh    r0, [r1, #0x02]             @ SOUNDCNT_H = 0
    strh    r0, [r1, #0x00]             @ SOUNDCNT_L = 0
    strh    r0, [r1, #0x04]             @ SOUNDCNT_X = 0 (master off)

    add     r1, r12, #0x100             @ 4. timers: stop, then reload value 0 and count 0 (as at power-on): a stopped
    mov     r2, #0x80                   @    timer keeps its count and reload, and an engine that only writes the
    mov     r3, #0                      @    control register would otherwise start from the other engine's values
6:
    strh    r0, [r1, #0x02]             @    TMxCNT_H = 0 (stop)
    strh    r0, [r1, #0x00]             @    TMxCNT_L = 0 (reload value)
    strh    r2, [r1, #0x02]             @    start: the count is loaded from the reload value (0)
    strh    r0, [r1, #0x02]             @    stop
    add     r1, r1, #4
    add     r3, r3, #1
    cmp     r3, #4
    blo     6b

    mov     r1, #0x05000000             @ 5. backdrop colour (BG palette 0) = black, then no layers
    strh    r0, [r1]
    strh    r0, [r12, #0x00]            @ DISPCNT = 0: mode 0, nothing enabled, not forced blank
    add     r1, r12, #0x08
    add     r2, r12, #0x4E
2:
    strh    r0, [r1], #2                @ 0x008-0x04D: BGxCNT, scroll, affine, windows, mosaic
    cmp     r1, r2
    blo     2b
    strh    r0, [r12, #0x50]            @ BLDCNT (0x04E is unused and not written)
    strh    r0, [r12, #0x52]            @ BLDALPHA
    strh    r0, [r12, #0x54]            @ BLDY
    mov     r2, #0x100
    strh    r2, [r12, #0x20]            @ BG2PA = 1.0
    strh    r2, [r12, #0x26]            @ BG2PD = 1.0
    strh    r2, [r12, #0x30]            @ BG3PA = 1.0
    strh    r2, [r12, #0x36]            @ BG3PD = 1.0
    add     r1, r12, #0x100
    strh    r0, [r1, #0x32]             @ KEYCNT = 0

    ZERO_RANGE 0x05000000, 0x05000400   @ 6. palette
    ZERO_RANGE 0x06000000, 0x06018000   @    VRAM
    ZERO_RANGE 0x07000000, 0x07000400   @    OAM
    ZERO_RANGE 0x03007E00, 0x03007FC0   @    IWRAM top: both engines' stacks (sys/IRQ) ...
    stmia   r9!, {r0-r3, r5-r8}         @    ... 0x03007FC0-0x03007FDF (IRQ stack top)
    stmia   r9!, {r0-r3}                @    0x03007FE0-0x03007FEF: BIOS-reserved scratch (SVC stack area)
    str     r0, [r9]                    @    0x03007FF0: m4a sound-area pointer (each engine's sound init sets it)
    strh    r0, [r9, #0x08]             @    0x03007FF8: BIOS IntrCheck flags
    strb    r0, [r9, #0x0A]             @    0x03007FFA: BIOS soft-reset flag (0 = restart from ROM)
.endm

@ Test-only build defines (never set in a release image; tools/emu_checks/handover.py and fifo_latch.py use them):
@   AOF_TEST_HANDOVER_STOP  after step 9, record VCOUNT and spin instead of entering the target, so the emulator can
@                           inspect the quiesced machine. VCOUNT at entry, after the reset work (step 8) and after
@                           the sync (step 9) are stored as halfwords at AOF_TEST_HANDOVER_STOP (an EWRAM address),
@                           +2 and +4. Uses r10 and r11, which the normal path leaves alone.
@   AOF_TEST_FIFO_SKEW      before step 3a, leave FIFO A's sample latch 1-3 samples ahead of FIFO B's (FIFO_SKEW).
@   KERNEL_MUT_NO_FIFO_DRAIN  the breakage: step 3a left out.

kernel_handover:
    msr     cpsr_c, #0xDF               @ 1. System mode, I and F set
.ifdef AOF_TEST_HANDOVER_STOP
    mov     r12, #REG_BASE
    ldrh    r11, [r12, #0x06]           @ test only: VCOUNT at entry
.endif
    @ Keep the id in r4. A local index beyond the engine's arrival count becomes a normal boot of that engine,
    @ except AOF_LOCAL_CONTINUE (continue from the checkpoint), AOF_LOCAL_RESUME (resume a suspend; a swap's re-entry),
    @ AOF_LOCAL_RESUME_LEFT (a swap's re-entry with the hero facing left; round R1, lane S) and AOF_LOCAL_WARP (Fusion's
    @ warp to start; R2 batch 14, lane SW).
    ldr     r1, =0xFFFF
    and     r4, r0, r1
    bic     r2, r4, #0x8000
    tst     r4, #0x8000
    ldreq   r1, =AOF_ARRIVALS_FUSION
    ldrne   r1, =AOF_ARRIVALS_ARIA
    ldr     r3, =AOF_LOCAL_CONTINUE
    cmp     r2, r3
    ldrne   r3, =AOF_LOCAL_RESUME       @ (m5 39) and the suspend's own entry
    cmpne   r2, r3
    ldrne   r3, =AOF_LOCAL_RESUME_LEFT  @ (R1, lane S) the swap's re-entry with the hero facing left
    cmpne   r2, r3
    ldrne   r3, =AOF_LOCAL_WARP         @ (R2 batch 14, lane SW) Fusion's warp to start
    cmpne   r2, r3
    cmpne   r2, r1
    andhi   r4, r4, #0x8000

    QUIESCE                             @ steps 1-6 (r4 kept)

    mov     r0, r4                      @ 7. the token (uses r1-r3)
    bl      kernel_token_write

    mov     r0, #0                      @ 8. WAITCNT = 0
    add     r1, r12, #0x200
    strh    r0, [r1, #0x04]

.ifdef AOF_TEST_HANDOVER_STOP
    ldrh    r10, [r12, #0x06]           @ test only: VCOUNT when the reset work is done
.endif
    msr     cpsr_c, #0xD3               @ 9. start the target at a fixed point of the frame. Stacks for the BIOS
    ldr     sp, =0x03007FE0             @    call at their power-on values (SVC 0x03007FE0, System 0x03007F00), so
    msr     cpsr_c, #0xDF               @    what the BIOS pushes always lands in the same place, whatever stack
    ldr     sp, =0x03007F00             @    the outgoing engine had
    ldr     r2, =(AOF_HANDOVER_SYNC_LINE << 8) | 0x20
    strh    r2, [r12, #0x04]            @    DISPSTAT: VCount match at the sync line, VCount IRQ request enabled
    add     r1, r12, #0x200
    mov     r2, #0x04
    strh    r2, [r1, #0x02]             @    IF: drop a stale VCount request
    strh    r2, [r1, #0x00]             @    IE = VCount. IME = 0 and CPSR.I = 1, so it is never taken as an IRQ,
    swi     0x020000                    @    but BIOS Halt resumes as soon as IE AND IF != 0: at the sync line
    mov     r0, #0
    strh    r0, [r1, #0x00]             @    IE = 0
    strh    r2, [r1, #0x02]             @    IF: acknowledge the VCount request
    strh    r0, [r12, #0x04]            @    DISPSTAT = 0
.ifdef AOF_TEST_HANDOVER_STOP
    ldrh    r2, [r12, #0x06]            @ test only: record VCOUNT at entry, after the reset work and after the
    ldr     r1, =AOF_TEST_HANDOVER_STOP @ sync, then spin instead of entering the target
    strh    r11, [r1]
    strh    r10, [r1, #2]
    strh    r2, [r1, #4]
3:
    b       3b
.endif
    mov     r0, r4                      @ 10. enter the target engine's crt0
    b       kernel_enter_engine

    .ltorg
    .size kernel_handover, . - kernel_handover

@ ---------------------------------------------------------------- the kernel's own entries (docs/design/m1-front-end.md)
@
@ kernel_reset_entry    "back to the kernel screen" (a soft reset, or a native title or file select reached by a route
@                       nobody closed). Callable from ARM or Thumb (bx), from any privileged mode, in any state;
@                       never returns. Quiesces the machine as a hand-over does (steps 1-6 above), forgets a pending
@                       token, then: in a front-end image the screen (kfront_main, KFRONT_RESET); in an image with a
@                       cold-boot arrival or the v0 selector, what a power-on does there (kernel_boot).
@ kernel_restore_entry  "restore the checkpoint and enter" (death). The same quiesce, then kfront_main(KFRONT_RESTORE):
@                       restore the active file's checkpoint (or begin it again at the start arrival when it has
@                       none) and hand over to the engine it names. Any save-layer image; without the save layer it
@                       is kernel_reset_entry.
@ kernel_launch         (kernel-internal, from kfront_main) zero the front end's EWRAM area, then kernel_handover.
@
@ The front end runs in System mode with IRQ and FIQ masked, IME = 0, on a stack at the top of EWRAM
@ (KFRONT_RAM_END, 0x02040000), the SVC and IRQ stacks at their power-on values (0x03007FE0, 0x03007FA0) for the BIOS
@ Halt it uses. Nothing of an engine is alive: its interrupt vector (0x03007FFC) is never taken because IME = 0.

    .equ KFRONT_POWER_ON, 1
    .equ KFRONT_RESET, 2
    .equ KFRONT_RESTORE, 3
    .equ KFRONT_WARP, 4
    .equ KFRONT_RAM, 0x0203F000
    .equ KFRONT_RAM_END, 0x02040000

    .global kernel_reset_entry
    .type kernel_reset_entry, %function
kernel_reset_entry:
.if AOF_FRONT_END
    mov     r0, #KFRONT_RESET
    b       kernel_front_entry
.else
    msr     cpsr_c, #0xDF
    QUIESCE
    bl      kernel_clear_arrival        @ leaf, no stack: r1-r3
    b       kernel_boot                 @ what a power-on does in this image
.endif
    .size kernel_reset_entry, . - kernel_reset_entry

    .global kernel_restore_entry
    .type kernel_restore_entry, %function
kernel_restore_entry:
.if AOF_SAVE_LAYER
    mov     r0, #KFRONT_RESTORE
    b       kernel_front_entry
.else
    b       kernel_reset_entry
.endif
    .size kernel_restore_entry, . - kernel_restore_entry

@ kernel_warp_entry (R2 playtest batch 14, lane SW; docs/design/m15-swap-anywhere.md 14): r0 = an arrival id. A warp
@ to start: the same quiesce, then kfront_main(KFRONT_WARP | arrival << 16), which restores the checkpoint as a death
@ does, keeps the hero, and hands over to `arrival`. The arrival rides in the request's high half because QUIESCE
@ zeroes r5-r8 (only r4 survives it). Any save-layer image; without the save layer it is kernel_reset_entry.
    .global kernel_warp_entry
    .type kernel_warp_entry, %function
kernel_warp_entry:
.if AOF_SAVE_LAYER
    lsl     r0, r0, #16
    orr     r0, r0, #KFRONT_WARP
    b       kernel_front_entry
.else
    b       kernel_reset_entry
.endif
    .size kernel_warp_entry, . - kernel_warp_entry

@ kernel_front_entry: r0 = KFRONT_* request. Never returns.
    .global kernel_front_entry
    .type kernel_front_entry, %function
kernel_front_entry:
    msr     cpsr_c, #0xDF               @ System mode, I and F set
    mov     r4, r0
    QUIESCE                             @ display black (no forced blank), palette/VRAM/OAM and the IWRAM top zeroed
    bl      kernel_clear_arrival        @ leaf, no stack: r1-r3
    msr     cpsr_c, #0xD2               @ IRQ mode: SP at its power-on value (never used: IME = 0)
    ldr     sp, =0x03007FA0
    msr     cpsr_c, #0xD3               @ SVC mode: SP at its power-on value (BIOS Halt pushes there)
    ldr     sp, =0x03007FE0
    msr     cpsr_c, #0xDF               @ System mode: the front end's stack
    ldr     sp, =KFRONT_RAM_END
    mov     r0, r4
    ldr     r1, =kfront_main            @ Thumb C, never returns
    mov     lr, pc
    bx      r1
1:
    b       1b
    .size kernel_front_entry, . - kernel_front_entry

@ kernel_launch: r0 = entry id. Never returns. Called from kfront_main (Thumb, through a register).
    .global kernel_launch
    .type kernel_launch, %function
kernel_launch:
    msr     cpsr_c, #0xDF
    mov     r4, r0
    ZERO_RANGE KFRONT_RAM, KFRONT_RAM_END   @ the front end's state, map buffer and stack (the stack it runs on)
    mov     r0, r4
    b       kernel_handover
    .size kernel_launch, . - kernel_launch

    .ltorg
