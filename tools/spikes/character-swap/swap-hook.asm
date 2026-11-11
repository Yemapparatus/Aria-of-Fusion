; swap-hook.asm - character-swap spike (test build only, never shipped).
; In-place swap of Aria's two existing player characters (Soma <-> Julius) mid-room, using the engine's own
; Init_Player_Entity (0x0801487C) as the "bring up" step.
;
; Trigger, checked once per frame from the HP-display update (the proven per-frame hook: pointer literal at
; 0x08043104, default 0x0804306D):
;   * mailbox: the harness writes a non-zero byte to SW_MAIL (0x0203F810); the hook clears it and swaps; or
;   * chord: L+R held and SELECT newly pressed (the SELECT press is consumed in the pressed word).
; Guard: MenuState 0x02000064 == 1 (normal play). Nothing else is checked: this spike measures what breaks.
;
; Swap sequence (VARIANT selects the extra steps, see below):
;   1. save slot 0 screen position (+0x40/+0x44, 16.16) and the h-flip bit (+0x58 bit 6)
;   2. if the outgoing hero is Soma: Clear_Blue_Soul_Entities 0x0802DFF0 (it only acts while JuliusMode == 0)
;   3. DeleteEntity(HUD entity) - Init_Player_Entity creates a new one (CreatePlayerHPDisplay, slots 0x16-0x19)
;   4. DeleteEntity(slot 0)
;   5. JuliusMode 0x02013266 ^= 1
;   6. Init_Player_Entity 0x0801487C (deletes weapon entities, GetEntitySlot(0,0,update), create[mode], player
;      pointers 0x02013110/0x02013168, Reset_Player_Statuses, HUD)
;   7. restore position and facing; count the swap
; VARIANT 1 additionally saves the player save block 0x0201325C-0x020133EB (0x190 B) before step 4 and puts it back
; after step 6, except the JuliusMode byte (so a create cannot overwrite the other hero's loadout or stats).
; VARIANT 1 also purges entity slots 0x01-0x11 (weapon, soul and Julius whip/helper entities) before step 6.
;
; Debug block SW_BASE 0x0203F800 (EWRAM, above diamondsoul's 0x0203F000-0x0203F7FF, statically unreferenced):
;   +0 u16 swaps done, +2 u16 frames the hook ran, +4 x, +8 y, +0xC flags58, +0x10 mailbox,
;   +0x14/+0x16 u16 REG_VCOUNT before/after the last swap
;   +0x100.. 0x190 B save-block copy (VARIANT 1)
; Build: cwd = build/character-swap, with aria.gba (a copy of the lead's dump) there:
;   armips -strequ OUTROM aria-swap.gba -equ VARIANT 0 ../../tools/spikes/character-swap/swap-hook.asm
.gba
.thumb
.open "aria.gba",OUTROM,0x08000000

SW_BASE  equ 0x0203F800
SW_MAIL  equ 0x0203F810
SW_SAVE  equ 0x0203F900
PLAYER   equ 0x020004E4
JMODE    equ 0x02013266
SAVEBLK  equ 0x0201325C
SAVELEN  equ 0x190

.org 0x08043104
    .word SwapHook|1

.org 0x08700000
SwapHook:                       ; r0 = HUD entity (its update is HPDisplayUpdate)
    push {r4,lr}
    mov  r4,r0
    ldr  r1,=0x0804306D
    bl   bx_r1                  ; original HPDisplayUpdate(r0)
    ldr  r2,=SW_BASE
    ldrh r0,[r2,#2]
    add  r0,#1
    strh r0,[r2,#2]
    ldr  r2,=SW_MAIL
    ldrb r0,[r2]
    cmp  r0,#0
    beq  @@chord
    mov  r0,#0
    strb r0,[r2]
    b    @@guard
@@chord:
    ldr  r2,=0x02000014         ; held; pressed at +2
    ldrh r0,[r2]
    ldr  r1,=0x304              ; L|R|SELECT
    and  r0,r1
    cmp  r0,r1
    bne  @@done
    ldrh r0,[r2,#2]
    mov  r1,#4
    tst  r0,r1
    beq  @@done
    bic  r0,r1
    strh r0,[r2,#2]
@@guard:
    ldr  r2,=0x02000064
    ldrb r0,[r2]
    cmp  r0,#1
    bne  @@done
    ldr  r2,=0x04000006         ; REG_VCOUNT before and after the swap work
    ldrh r0,[r2]
    ldr  r1,=SW_BASE
    strh r0,[r1,#0x14]
    mov  r0,r4
    bl   DoSwap
    ldr  r2,=0x04000006
    ldrh r0,[r2]
    ldr  r1,=SW_BASE
    strh r0,[r1,#0x16]
@@done:
    pop  {r4}
    pop  {r0}
    bx   r0

DoSwap:                         ; r0 = HUD entity
    push {r4-r7,lr}
    mov  r4,r0
    ldr  r5,=PLAYER
    ldr  r7,=SW_BASE
    ldr  r0,[r5,#0x40]
    str  r0,[r7,#4]
    ldr  r0,[r5,#0x44]
    str  r0,[r7,#8]
    mov  r0,r5
    add  r0,#0x58
    ldrb r0,[r0]
    strb r0,[r7,#0xC]
    ldr  r6,=JMODE
    ldrb r0,[r6]
    cmp  r0,#0
    bne  @@noblue
    ldr  r3,=0x0802DFF1         ; Clear_Blue_Soul_Entities
    bl   bx_r3
@@noblue:
.if VARIANT == 1
    ldr  r0,=SAVEBLK
    ldr  r1,=SW_SAVE
    ldr  r2,=SAVELEN
    bl   memcpy8
.endif
    mov  r0,r4
    ldr  r3,=0x08000E15         ; DeleteEntity(HUD)
    bl   bx_r3
    mov  r0,r5
    ldr  r3,=0x08000E15         ; DeleteEntity(player)
    bl   bx_r3
.if VARIANT == 1
    bl   PurgePlayerSlots       ; slots 0x01-0x11: weapons, souls, Julius whip and helpers
.endif
    ldrb r0,[r6]
    mov  r1,#1
    eor  r0,r1
    strb r0,[r6]
    ldr  r3,=0x0801487D         ; Init_Player_Entity
    bl   bx_r3
.if VARIANT == 1
    ldrb r0,[r6]                ; keep the new mode byte
    push {r0}
    ldr  r0,=SW_SAVE
    ldr  r1,=SAVEBLK
    ldr  r2,=SAVELEN
    bl   memcpy8
    pop  {r0}
    strb r0,[r6]
.endif
    ldr  r0,[r7,#4]
    str  r0,[r5,#0x40]
    ldr  r0,[r7,#8]
    str  r0,[r5,#0x44]
    mov  r2,r5
    add  r2,#0x58
    ldrb r0,[r2]
    mov  r1,#0x40
    bic  r0,r1
    ldrb r3,[r7,#0xC]
    and  r3,r1
    orr  r0,r3
    strb r0,[r2]
    ldrh r0,[r7]
    add  r0,#1
    strh r0,[r7]
    pop  {r4-r7}
    pop  {r0}
    bx   r0

PurgePlayerSlots:               ; as Clear_Blue_Soul_Entities does per entity: ClearSpriteGFX?(+0x58 & 0x1F) if
    push {r4,r5,lr}             ; (u16 +0x58 & 0x101F), then DeleteEntity
    ldr  r4,=PLAYER+0x84
    mov  r5,#0x11
@@ploop:
    ldr  r0,[r4]
    cmp  r0,#0
    beq  @@pnext
    mov  r0,r4
    add  r0,#0x58
    ldrh r1,[r0]
    ldr  r2,=0x101F
    tst  r1,r2
    beq  @@pdel
    mov  r0,#0x1F
    and  r0,r1
    ldr  r3,=0x0803E6BD
    bl   bx_r3
@@pdel:
    mov  r0,r4
    ldr  r3,=0x08000E15
    bl   bx_r3
@@pnext:
    add  r4,#0x84
    sub  r5,#1
    bne  @@ploop
    pop  {r4,r5}
    pop  {r0}
    bx   r0

memcpy8:                        ; r0 src, r1 dst, r2 len
    ldrb r3,[r0]
    strb r3,[r1]
    add  r0,#1
    add  r1,#1
    sub  r2,#1
    bne  memcpy8
    bx   lr

bx_r1:
    bx   r1
bx_r3:
    bx   r3
.pool
.close
