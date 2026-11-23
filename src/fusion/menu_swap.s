@ menu_swap.s - R2 playtest, lane SW (docs/design/m15-swap-anywhere.md 4): "Swap" in Fusion's pause screen, as L's
@ dialogue with three answers. Two entries into menu_swap.c; vanilla addresses, the same bytes on vanilla, mars and
@ mars-demo (granted 2026-11-22, R2-ram.md); patches.json "menu-swap-sleep-init" and "menu-swap-sleep-keys", both with
@ "define": "AOF_HERO_UNITS".

    .syntax unified
    .thumb

    .section .text.fusion_menu_swap, "ax", %progbits

.if AOF_HERO_UNITS && AOF_SAVE_LAYER
@ fusion_sleep_init_hook: EasySleepMenuInit (0x08077500, no arguments; mf pause_screen.c PauseScreenEasySleepMenuInit),
@ a long jump through r3 over its first 8 bytes:
@     push {r4, r5, lr} / sub sp, #4 / movs r5, #0 / ldr r0, [pc, #20]
@ (the literal at 0x0807751C is gNonGameplayRam, 0x03001484: the guard covers it). menu_swap.c fusion_sleep_menu_draw
@ runs first; then the displaced instructions and on at 0x08077508 (r3 is not read before it is written: a callee's
@ scratch register at the entry).
    .global fusion_sleep_init_hook
    .type fusion_sleep_init_hook, %function
    .thumb_func
fusion_sleep_init_hook:
    push    {lr}
    ldr     r3, =fusion_sleep_menu_draw
    bl      .Lcall_r3
    pop     {r3}
    mov     lr, r3
    push    {r4, r5, lr}                @ displaced
    sub     sp, #4                      @ displaced
    movs    r5, #0                      @ displaced
    ldr     r0, =0x03001484             @ displaced: gNonGameplayRam (the literal it loaded)
    ldr     r3, =fusion_sleep_init_resume
    bx      r3
    .size fusion_sleep_init_hook, . - fusion_sleep_init_hook

@ fusion_sleep_keys_hook: EasySleepMenuSubroutine (0x0807ED20, no arguments, returns TRUE when the dialogue closes;
@ mf pause_screen.c calls it EasySleepMenuHandler), a long jump through r3 over its first 8 bytes:
@     push {r4, r5, r6, r7, lr} / mov r7, r9 / mov r6, r8 / push {r6, r7}
@ menu_swap.c fusion_sleep_menu: 0 the routine as Fusion's (the displaced instructions, on at 0x0807ED28); 1 handled,
@ FALSE returned; 2 handled, TRUE returned.
    .global fusion_sleep_keys_hook
    .type fusion_sleep_keys_hook, %function
    .thumb_func
fusion_sleep_keys_hook:
    push    {lr}
    ldr     r3, =fusion_sleep_menu
    bl      .Lcall_r3
    pop     {r3}
    mov     lr, r3
    cmp     r0, #0
    beq     1f
    subs    r0, #1                      @ 1 -> FALSE, 2 -> TRUE
    bx      lr
1:  push    {r4, r5, r6, r7, lr}        @ displaced
    mov     r7, r9                      @ displaced
    mov     r6, r8                      @ displaced
    push    {r6, r7}                    @ displaced
    ldr     r3, =fusion_sleep_keys_resume
    bx      r3
    .size fusion_sleep_keys_hook, . - fusion_sleep_keys_hook

.Lcall_r3:
    bx      r3

    .pool
.endif
