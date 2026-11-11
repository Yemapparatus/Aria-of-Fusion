; vcount-hook.asm - samus-in-aria spike (measurement build only, never shipped).
; Redirects Aria's Wait4Blank (0x080D815C: movs r2,#0 / swi 5 / bx lr, called once per main-loop pass from
; 0x080D7EEC) through a hook that counts REG_VCOUNT at the moment the frame's work is done, in a 228-entry u16
; histogram at EWRAM 0x0203F800 (static scans and diamondsoul's emulator watch show vanilla never touches 0x0203xxxx).
; Build (cwd = build/samus-in-aria/cpu, short paths for armips):  armips ../../../tools/spikes/samus-in-aria/vcount-hook.asm
.gba
.thumb
.open "aria.gba","aria-vcount.gba",0x08000000

.org 0x080D815C
    ldr r2,[pc,#0]          ; literal at 0x080D8160
    bx  r2
    .word VcountHook|1

.org 0x08700000
VcountHook:
    ldr  r0,=0x04000006
    ldrh r1,[r0]
    lsl  r1,r1,#1
    ldr  r0,=0x0203F800
    add  r0,r0,r1
    ldrh r2,[r0]
    add  r2,#1
    strh r2,[r0]
    mov  r2,#0
    swi  5
    bx   lr
.pool
.close
