/* amenu.c - his menu on the station in Aria's look (docs/design/m9-soma-menu.md; the lead, 2026-11-19: START opens
 * it while Soma is the hero, SELECT the station's map; its first version has Aria's main page, SOULSET, EQUIP, ITEM
 * USE and ABILITY).
 *
 * How it runs. In play the pause button goes through Fusion's InGameHandler: ProcessPauseButtonPress accepts it and
 * fades the room out, then the main loop runs game mode MAP_SCREEN with gPauseScreenFlag 2, whose handler
 * (PauseScreenHandler) is Fusion's map. While Soma is the hero, soma_pause_press (in place of ProcessPauseButtonPress)
 * notes that START asked, soma_pause_screen (in place of PauseScreenHandler) runs his menu instead of the map when it
 * did, and soma_select_pause starts Fusion's own pause, the map, for SELECT. His menu does what
 * Fusion's pause screen does to leave the room intact (mf pause_screen.c PauseScreenInit, in_game.c
 * InitAndLoadGenerics, read): the sprite graphics (the first 16 KiB of OBJ VRAM) are copied to gSpriteGfxBackup
 * first; it leaves with gPauseScreenFlag still 2 and TRUE returned, and the in-game init copies them back and reloads
 * the room's graphics and the clipdata code in gNonGameplayRam, which the menu uses as its working RAM meanwhile.
 *
 * RAM: 0x03006780-0x0300678F (lane W's unused round-3 reserve, m3-heroes.md 6) `struct Am`; gNonGameplayRam
 * 0x03001484 (1344 B) while the menu is up. SOMA_MUT_NO_AMENU (the soma-menu check's breakage): START opens Fusion's
 * map for him, as before. */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned u32;
typedef signed short s16;
typedef int s32;

#define KEY_A      0x0001
#define KEY_B      0x0002
#define KEY_SELECT 0x0004
#define KEY_START  0x0008
#define KEY_RIGHT  0x0010
#define KEY_LEFT   0x0020
#define KEY_UP     0x0040
#define KEY_DOWN   0x0080
#define KEY_R      0x0100
#define KEY_L      0x0200

#define SOMA_ON    (*(volatile u8 *)0x03006000)
#define HELD       (*(volatile u16 *)0x030011E8)    /* gButtonInput */
#define CHANGED    (*(volatile u16 *)0x030011EC)    /* gChangedInput */
#define SUBMODE    (*(volatile s16 *)0x03000BE0)    /* gSubGameMode1: 2 in play */
#define VBLANK_CB  (*(void (*volatile *)(void))0x030019C4)   /* gVBlankCallback */
#define NEXT_OAM   (*(volatile u8 *)0x030011EE)     /* gNextOamSlot */
#define OAM_BUF    ((volatile u16 *)0x03000DE8)     /* gOamData */
#define GFX_BACKUP 0x0201C000u                      /* gSpriteGfxBackup, 0x4000 B */
#define PAUSE_FLAG (*(volatile u8 *)0x03000B84)     /* gPauseScreenFlag: 2 for a pause from play */
#define MAGIC 0xA5          /* this RAM is not cleared at boot: a flag counts only with this value */

#define REG_DISPCNT  (*(volatile u16 *)0x04000000)
#define REG_BG0CNT   (*(volatile u16 *)0x04000008)
#define REG_BG0HOFS  (*(volatile u16 *)0x04000010)
#define REG_BG0VOFS  (*(volatile u16 *)0x04000012)
#define REG_BLDCNT   (*(volatile u16 *)0x04000050)
#define REG_BLDALPHA (*(volatile u16 *)0x04000052)
#define REG_BLDY     (*(volatile u16 *)0x04000054)
#define DMA3SAD      (*(volatile u32 *)0x040000D4)
#define DMA3DAD      (*(volatile u32 *)0x040000D8)
#define DMA3CNT      (*(volatile u32 *)0x040000DC)

extern void sa_ResetFreeOam(void);
extern u32 sa_ProcessPauseButtonPress_orig(void);
extern u32 sa_PauseScreenHandler_orig(void);

/* Kept across the pause: whether START opened it for him. */
struct Am {                 /* at 0x03006780 */
    u8 want;                /* +0 MAGIC: the next MAP_SCREEN of a pause from play runs his menu */
    u8 step;                /* +1 the menu's step (0 opening, 1 fading in, 2 shown, 3 fading out) */
    u16 spare2;             /* +2 */
    u8 spare4;              /* +4 */
    u8 bldy;                /* +5 the fade's brightness (16 black) */
    u16 opened;             /* +6 menus opened (diagnostic) */
    u16 dispcnt;            /* +8 DISPCNT written at V-blank */
    u16 frames;             /* +A frames shown */
};
#define AM (*(volatile struct Am *)0x03006780)

#define FADE_STEP 2         /* ASSUMED: the fade's brightness a frame; Aria's own to be measured (m9-soma-menu.md) */

static void dma32(u32 src, u32 dst, u32 bytes)
{
    DMA3SAD = src;
    DMA3DAD = dst;
    DMA3CNT = (bytes / 4) | 0x84000000u;
}

/* soma_update, on a frame SELECT was pressed while he is the hero: Fusion's pause on its map, as InGameHandler starts
 * it for the pause button (mf in_game.c: ProcessPauseButtonPress accepts it and fades, then the sub-mode moves on to
 * the fade and gPauseScreenFlag is 2). Only in play: the sub-mode is 2 (not a door, a room load or a death). Fusion's
 * pause button itself is left alone: its map screen closes on that button too (pause_screen.c), and MARS's map
 * changes maps on SELECT. Nothing is added to an ordinary frame but soma_update's test of the key. */
void soma_select_pause(void)
{
    if (SUBMODE != 2)
        return;
    if (sa_ProcessPauseButtonPress_orig()) {
        AM.want = 0;
        AM.step = 0;
        SUBMODE = 3;                        /* SUB_GAME_MODE_LOADING_ROOM: the fade, then MAP_SCREEN */
        PAUSE_FLAG = 2;
    }
}

/* In place of ProcessPauseButtonPress (patch soma-menu-press). */
u32 soma_pause_press(void)
{
    u32 r = sa_ProcessPauseButtonPress_orig();
    if (r) {
#ifndef SOMA_MUT_NO_AMENU
        AM.want = (u8)(SOMA_ON && (CHANGED & KEY_START) ? MAGIC : 0);
#else
        AM.want = 0;
#endif
        AM.step = 0;
    }
    return r;
}

static void vblank(void)
{
    dma32(0x03000DE8u, 0x07000000u, 0x400);
    REG_DISPCNT = AM.dispcnt;
    REG_BLDCNT = 0x00FF;                    /* every layer and the backdrop, brightness down (a fade to black) */
    REG_BLDY = AM.bldy;
    REG_BG0HOFS = 0;
    REG_BG0VOFS = 0;
}

static void open(void)
{
    volatile u16 *pal = (volatile u16 *)0x05000000;
    volatile u32 *tile = (volatile u32 *)(0x06000000 + 0x20);    /* tile 1 of char block 0 */
    volatile u16 *map = (volatile u16 *)(0x06000000 + 0xF800);   /* screen block 31 */
    u32 i;
    dma32(0x06010000u, GFX_BACKUP, 0x4000); /* as PauseScreenInit: the room's sprite graphics, put back on leaving */
    AM.dispcnt = 0x0080;                    /* forced blank while it is drawn */
    REG_DISPCNT = 0x0080;
    VBLANK_CB = vblank;
    pal[0] = 0;
    pal[1] = 0x0C46;                        /* placeholder until Aria's art (m9-soma-menu.md) */
    for (i = 0; i < 8; i++)
        tile[i] = 0x11111111u;
    for (i = 0; i < 32 * 32; i++)
        map[i] = (u16)((i / 32) >= 1 && (i / 32) < 19 && (i % 32) >= 1 && (i % 32) < 29 ? 1 : 0);
    REG_BG0CNT = (u16)(31u << 8);           /* char block 0, screen block 31, 256 x 256, priority 0 */
    AM.bldy = 16;
    AM.frames = 0;
    AM.opened++;
    AM.dispcnt = 0x1100;                    /* BG0 and OBJ */
}

/* In place of PauseScreenHandler (patch soma-menu-screen): TRUE when the pause is over. */
u32 soma_pause_screen(void)
{
    u32 leaving = 0;
    if (AM.want != MAGIC || !SOMA_ON || PAUSE_FLAG != 2) {
        AM.want = 0;                        /* (MAP_SCREEN also runs a new file's intro and the story's map stops) */
        return sa_PauseScreenHandler_orig();
    }
    NEXT_OAM = 0;
    switch (AM.step) {
    case 0:
        open();
        AM.step = 1;
        break;
    case 1:
        AM.bldy = AM.bldy > FADE_STEP ? (u8)(AM.bldy - FADE_STEP) : 0;
        if (!AM.bldy)
            AM.step = 2;
        break;
    case 2:
        AM.frames++;
        if (CHANGED & (KEY_B | KEY_START))
            AM.step = 3;
        break;
    default:
        AM.bldy = AM.bldy + FADE_STEP < 16 ? (u8)(AM.bldy + FADE_STEP) : 16;
        if (AM.bldy == 16) {
            AM.want = 0;
            AM.step = 0;
            leaving = 1;
        }
        break;
    }
    sa_ResetFreeOam();
    return leaving;
}
