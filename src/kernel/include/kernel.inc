@ kernel.inc - the kernel API for assembly in any unit (.include "kernel.inc"; units get -I src/kernel/include).
@ See kernel.h for the semantics. All four routines are ARM code: from Thumb, call them through a register:
@       ldr     r3, =kernel_take_arrival
@       bl      1f              @ lr = return address with the Thumb bit set
@       ...
@   1:  bx      r3              @ a local "call via r3" stub, as gcc emits for long calls
@ kernel_handover never returns, so a plain "ldr r3, =kernel_handover; bx r3" is enough.

    .equ KERNEL_ENGINE_FUSION, 0
    .equ KERNEL_ENGINE_ARIA, 1
    .equ KERNEL_NO_ARRIVAL, 0xFFFF
    .equ KERNEL_ARRIVAL_ARIA_BIT, 0x8000
