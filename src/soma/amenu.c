/* amenu.c - his menu on the station in Aria's look (docs/design/m9-soma-menu.md; the lead, 2026-11-19: START opens
 * it while Soma is the hero, SELECT the station's map; its first version has Aria's main page, SOULSET, EQUIP, ITEM
 * USE and ABILITY, "as similar to the Aria menu as possible").
 *
 * How it runs. In play the pause button goes through Fusion's InGameHandler: ProcessPauseButtonPress accepts it and
 * fades the room out, then the main loop runs game mode MAP_SCREEN with gPauseScreenFlag 2, whose handler
 * (PauseScreenHandler) is Fusion's map. While Soma is the hero, soma_pause_press (in place of ProcessPauseButtonPress)
 * notes that START asked, soma_pause_screen (in place of PauseScreenHandler) runs his menu instead of the map when it
 * did, and soma_select_pause starts Fusion's own pause, the map, for SELECT. His menu does what Fusion's pause screen
 * does to leave the room intact (mf pause_screen.c PauseScreenInit, in_game.c InitAndLoadGenerics, read): the sprite
 * graphics (all 32 KiB of OBJ VRAM) are copied to gSpriteGfxBackup first; it leaves with gPauseScreenFlag still
 * 2 and TRUE returned, and the in-game init copies them back and reloads the room's graphics and the clipdata code in
 * gNonGameplayRam, which the menu uses as its working RAM meanwhile.
 *
 * What is drawn is Aria's own (m9-soma-menu.md 3, the survey): its menu graphics, page maps, palettes, fonts and
 * strings read from Aria's ROM in the image at run time (the BIOS's LZ77 for the packed ones), laid out by Aria's
 * cells, with Aria's controls, key repeat and sounds. The text is drawn here, by Aria's rule (1bpp proportional glyphs,
 * colour index 1, the BG0 map entry's palette row the colour), into fields of BG0 tiles 0x200-0x2FF.
 *
 * Item icons (m9 7) are Aria's common icon system, decoded: an item, weapon or armour record's +2 is its icon (1 on),
 * +3 its OBJ palette row (6 in every record); icon n is 16 x 16 in sheet (n - 1) / 64, drawn into Aria's icon cache
 * cells (OBJ tiles 0x1C0 + 2 k over 0x1E0 + 2 k), with OBJ row 6 from the common palette record's row 2, at Aria's
 * places (EQUIP's three slots, the description box).
 *
 * RAM: 0x03006780-0x0300678F (lane W's unused round-3 reserve, m3-heroes.md 6) `struct Am`; gNonGameplayRam
 * 0x03001484 (1344 B) `struct Wk` while the menu is up; while it is up all of OBJ VRAM (backed up) and OBJ rows 6 and
 * 10-14 are its. SOMA_MUT_NO_AMENU (the soma-menu check's breakage): START opens Fusion's map for him, as before. */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned u32;
typedef signed short s16;
typedef signed char s8;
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
#define SOMA_HP    (*(volatile u16 *)0x03006030)
#define SOMA_MP    (*(volatile u16 *)0x03006032)
#define SH_RECVALID (*(volatile u8 *)0x03006122)    /* hero.c SomaHero +2 */
#define SH_MAXHP   (*(volatile u16 *)0x03006128)
#define SH_MAXMP   (*(volatile u16 *)0x0300612A)
#define REC        ((volatile u8 *)0x0203E800)      /* hero.c: his record; +0x10 Aria's player block */
#define PB         (REC + 0x10)
#define HELD       (*(volatile u16 *)0x030011E8)    /* gButtonInput */
#define CHANGED    (*(volatile u16 *)0x030011EC)    /* gChangedInput */
#define SUBMODE    (*(volatile s16 *)0x03000BE0)    /* gSubGameMode1: 2 in play */
#define PAUSE_FLAG (*(volatile u8 *)0x03000B84)     /* gPauseScreenFlag: 2 for a pause from play */
#define IGT        ((volatile u8 *)0x03000138)      /* gInGameTimer: hours, minutes, seconds, frames */
#define VBLANK_CB  (*(void (*volatile *)(void))0x030019C4)   /* gVBlankCallback */
#define NEXT_OAM   (*(volatile u8 *)0x030011EE)     /* gNextOamSlot */
#define OAM_BUF    ((volatile u16 *)0x03000DE8)     /* gOamData */
#define GFX_BACKUP 0x0201C000u                      /* gSpriteGfxBackup, 0x8000 B */
#define MAGIC 0xA5          /* this RAM is not cleared at boot: a flag counts only with this value */

#define REG_DISPCNT  (*(volatile u16 *)0x04000000)
#define REG_BG0CNT   (*(volatile u16 *)0x04000008)
#define REG_BG1CNT   (*(volatile u16 *)0x0400000A)
#define REG_BG0HOFS  (*(volatile u32 *)0x04000010)
#define REG_BG1HOFS  (*(volatile u32 *)0x04000014)
#define REG_BLDCNT   (*(volatile u16 *)0x04000050)
#define REG_BLDY     (*(volatile u16 *)0x04000054)
#define DMA3SAD      (*(volatile u32 *)0x040000D4)
#define DMA3DAD      (*(volatile u32 *)0x040000D8)
#define DMA3CNT      (*(volatile u32 *)0x040000DC)

#define VRAM       0x06000000u
#define TEMP       (VRAM + 0xC000)                  /* unpacking room: free on the menu's screens (m9 3) */
#define MAP0       ((volatile u16 *)(VRAM + 0xE000))   /* BG0: screen block 28, char base 1 */
#define MAP1       ((volatile u16 *)(VRAM + 0xE800))   /* BG1: screen block 29, char base 0 */
#define CANVAS     ((volatile u16 *)(VRAM + 0x8000))   /* BG0 tiles 0x200-0x2FF: the text fields */
#define BLOCKS     ((const volatile u16 *)(TEMP + 4))  /* BG1's block set, unpacked, kept while the menu is up */
#define BLANK      0x30D                            /* BG0's blank art tile */

/* Aria's menu data (symbols.txt; vanilla addresses there, m9-soma-menu.md 3). */
extern const u8 soma_am_bg_gfx[], soma_am_art_gfx[], soma_am_obj_gfx[];   /* graphics records: +4 the LZ77 data */
extern const u8 soma_am_pal[], soma_am_obj_pal[];                          /* palette records: rows from +4 */
extern const u8 soma_am_page_main[], soma_am_page_soul[], soma_am_page_equip[], soma_am_page_item[],
    soma_am_page_abil[];                                                   /* BG1 page maps */
extern const u8 soma_am_font_l[], soma_am_font_lw[], soma_am_font_s[], soma_am_font_sw[];
extern const u8 soma_am_blue_souls[];       /* 12 B a blue soul: +4 its MP use */
extern u32 sc_red_cost(u32 soul);           /* combat.c: a red soul's MP use (its record's +6; Lane O3) */
extern const u8 sa_aria_weapons[];          /* 28 B: +0xA ATK, +0xB DEF, +0xC four stat bonuses */
extern const u8 soma_a_armour[];            /* 20 B, the same fields */
extern const u8 soma_a_items[];             /* 16 B: +8 type, +0xA amount */
extern const u32 soma_aria_strings[];
extern const u8 soma_am_icons0[], soma_am_icons1[], soma_am_icons2[];   /* icon sheets: icons 1-64, 65-128, 129-192 */
extern const u8 soma_am_icon_pal[];         /* the common OBJ palette record: its row 2 is OBJ row 6 */

extern void sa_ResetFreeOam(void);
extern u32 sa_ProcessPauseButtonPress_orig(void);
extern u32 sa_PauseScreenHandler_orig(void);
extern void soma_hero_rec_commit(void);
extern void soma_hero_abilities(void);
extern void sc_resolve(void);
extern void sc_bal(void);
extern u32 souls_yellow_stat(u32 yellow, u32 stat);
extern void soma_snd_menu(u32 id);
extern void soma_snd_voice(u32 id);     /* round 5, lane M2 (sound.c): on its own Aria player's group */
extern u32 soma_dg_set(void);          /* Lane D (doppel.c) */
extern u32 soma_dg_menu_swap(void);
extern u32 soma_dg_equip_swap(void);    /* round 5, lane M2 (doppel.c) */
/* R2 playtest, lane SW (swapmenu.c; docs/design/m15-swap-anywhere.md 4): SWAP, the fifth entry of the main page */
extern u32 soma_swap_entry(void);
extern u32 soma_swap_refusal(void);
extern void soma_swap_leave(void);
/* R2 playtest batch 14, lane SW (swapmenu.c; m15-swap-anywhere.md 14): WARP shares the fifth row with SWAP */
extern u32 soma_warp_entry(void);
extern u32 soma_warp_refusal(void);
extern void soma_row_label(u32 row, u32 warp, u32 refused, u32 selected);
extern const u8 *soma_row_help(u32 warp, u32 ask, u32 refused);
extern void soma_warp_leave(void);

/* Kept across the pause. */
struct Am {                 /* at 0x03006780 */
    u8 want;                /* +0 MAGIC: the next MAP_SCREEN of a pause from play runs his menu */
    u8 step;                /* +1 0 opening, then running */
    u16 opened;             /* +2 menus opened (diagnostic) */
    u16 dispcnt;            /* +4 DISPCNT written at V-blank */
    u8 bldy;                /* +6 the fade's brightness (16 black) */
    u8 page;                /* +7 the page shown (diagnostic and checks): 0 main, 1 SOULSET, 2 EQUIP, 3 ITEM, 4 ABILITY */
    u16 frames;             /* +8 frames shown */
    u8 changed;             /* +A his record changed in this menu */
    u8 used;                /* +B items used (diagnostic) */
    u8 cur;                 /* +C the list cursor (checks) */
    u8 slot;                /* +D the slot column (checks) */
    u8 inList;              /* +E a list is open (checks) */
    u8 mainCur;             /* +F the main page's cursor (checks) */
};
#define AM (*(volatile struct Am *)0x03006780)

#define LIST_MAX 64
struct Wk {                 /* in gNonGameplayRam, while the menu is up */
    u8 phase;               /* 0 shown, 1 fading out to another page, 2 fading in, 3 closing, 4 the black frames */
    u8 next;                /* the page the fade out leads to */
    u8 t;                   /* frames in the phase */
    u8 orbT;                /* SOULSET: frames of the carousel's turn left (0 still) */
    u8 orbFrom;             /* the slot the turn started from */
    u8 count;               /* entries in the list */
    u8 top;                 /* the list's first row shown, in entries (even) */
    u8 oamN;                /* OBJ entries written this frame */
    u16 rep;                /* Aria's repeated input this frame */
    u16 repT;               /* its timer */
    u32 blockSrc;           /* the block set unpacked in TEMP */
    u8 list[LIST_MAX];      /* the entries: 0xFF "---", else the soul byte, item or equipment index */
    u8 icon[4];             /* the icon in each cache cell (0 none): EQUIP's HAND, BODY, ACCESSORY, the description */
    u8 vbl;                 /* V-blanks while the menu is up (its V-blank counts them) */
    u8 v0;                  /* vbl when the black frames began */
    u8 swap;                /* R2 playtest, lane SW: SWAP chosen, the close leads to the swap (swapmenu.c); batch 14:
                               ROW_WARP, ROW_ASK and WARP_CHOSEN below */
};
#define SWAP_CHOSEN 1u      /* the close leads to the swap */
#define WARP_CHOSEN 2u      /* batch 14: the close leads to the warp */
#define ROW_WARP 0x10u      /* batch 14: the fifth row shows WARP (RIGHT on SWAP; LEFT back) */
#define ROW_ASK 0x20u       /* batch 14: A was pressed on WARP once: the next A warps */
#define W (*(struct Wk *)0x03001484)

enum { P_MAIN, P_SOUL, P_EQUIP, P_ITEM, P_ABIL };
#define MAIN_ROWS 4         /* SOULSET, EQUIP, ITEM USE, ABILITY; SLEEP, CONFIG and ENEMY left out (the lead) */
#define E_SWAP MAIN_ROWS    /* R2 lane SW: SWAP, row 16, when the swap rule is not "never" (swapmenu.c) */
#define MAIN_N (MAIN_ROWS + (soma_swap_entry() || soma_warp_entry()))
#define ROW_IS_WARP ((W.swap & ROW_WARP) || !soma_swap_entry())   /* batch 14: WARP on the fifth row */
#define FADE 3              /* Aria's fade, 3/16 a frame (m9 3) */
#define NONE 0xFF

/* ---- small helpers ---- */

static void dma32(u32 src, u32 dst, u32 bytes)
{
    DMA3SAD = src;
    DMA3DAD = dst;
    DMA3CNT = (bytes / 4) | 0x84000000u;
}

static void fill32(u32 dst, u32 bytes)
{
    volatile u32 *p = (volatile u32 *)dst;
    u32 i;
    for (i = 0; i < bytes / 4; i++)
        p[i] = 0;
}

static void lz77_vram(const void *src, u32 dst)
{
    register const void *r0 asm("r0") = src;
    register u32 r1 asm("r1") = dst;
    asm volatile("swi 0x12" : "+r"(r0), "+r"(r1) : : "r2", "r3", "memory");
}

static const u8 *ptr_at(const u8 *p)
{
    return (const u8 *)((u32)p[0] | (u32)p[1] << 8 | (u32)p[2] << 16 | (u32)p[3] << 24);
}

static u32 rd16(u32 off) { return PB[off] | (u32)PB[off + 1] << 8; }
static u32 rd32(u32 off) { return rd16(off) | rd16(off + 2) << 16; }

/* A graphics record's 0x2000 bytes (unpacked behind its 4-byte header) to dst. */
static void gfx(const u8 *rec, u32 dst)
{
    lz77_vram(ptr_at(rec + 4), TEMP);
    dma32(TEMP + 4, dst, 0x2000);
}

static void pal_rows(const u8 *rec, u32 from, u32 n, u32 dst)
{
    dma32((u32)(rec + 4 + 32 * from), dst, 32 * n);
}

/* Aria's string by id: past its `01 00`, to 0x0A. */
static const u8 *str(u32 id)
{
    extern const u8 *soma_text_override(u32 id);    /* Lane P (r4): texts.c, the lead's own texts (Galamoth's) */
    const u8 *p = soma_text_override(id);
    if (p)
        return p;
    p = (const u8 *)soma_aria_strings[id];
    if (p[0] == 1)
        p += 2;
    return p;
}

/* ---- BG0: numbers, art tiles, text fields ---- */

static void cell(u32 x, u32 y, u32 tile, u32 pal) { MAP0[y * 32 + x] = (u16)(pal << 12 | tile); }

static void cells(u32 x, u32 y, u32 tile, u32 n, u32 pal)
{
    u32 i;
    for (i = 0; i < n; i++)
        cell(x + i, y, tile + i, pal);
}

static void blank(u32 x, u32 y, u32 n)
{
    u32 i;
    for (i = 0; i < n; i++)
        cell(x + i, y, BLANK, 3);
}

/* Aria's sub_08046FFC: right-aligned with its last digit in column x, at least `places` cells, blanks before. */
static void num(u32 x, u32 y, u32 v, u32 places, u32 pal, u32 zero)
{
    u32 i = 0;
    do {
        cell(x - i, y, 0x300 + v % 10, pal);
        v /= 10;
        i++;
    } while (v);
    for (; i < places; i++)
        cell(x - i, y, zero ? 0x300 : BLANK, pal);
}

/* A text field: w x h BG0 tiles from `tile`, mapped at cell (x, y) in palette `pal`, its pixels cleared. */
static void field(u32 tile, u32 x, u32 y, u32 w, u32 h, u32 pal)
{
    u32 i, j;
    for (j = 0; j < h; j++)
        for (i = 0; i < w; i++)
            cell(x + i, y + j, tile + j * w + i, pal);
    fill32(VRAM + 0x4000 + tile * 32, w * h * 32);
}

/* One glyph g of a font into field (tile, w tiles wide) at pixel (px, py); returns its width. */
static u32 glyph(u32 tile, u32 w, u32 h, u32 px, u32 py, u32 g, u32 large)
{
    const u8 *gl = large ? soma_am_font_l + 14 * g : soma_am_font_s + 10 * g;
    const u8 *wd = (large ? soma_am_font_lw : soma_am_font_sw) + 4 * g;
    u32 rows = large ? 12 : 8, shift = wd[0], width = wd[1], r, c;
    for (r = 0; r < rows; r++) {
        u32 bits = (u32)gl[r] << shift, y = py + r;
        for (c = 0; c < width; c++) {
            u32 x = px + c, t, i, nib;
            volatile u16 *hw;
            if (!(bits & (0x80u >> c)) || x >= w * 8 || y >= h * 8)
                continue;
            t = tile + (y >> 3) * w + (x >> 3);
            i = (t - 0x200) * 16 + (y & 7) * 2 + ((x & 7) >> 2);
            nib = (x & 3) * 4;
            hw = &CANVAS[i];
            *hw = (u16)((*hw & ~(0xFu << nib)) | (1u << nib));
        }
    }
    return width;
}

/* Aria's string drawing (sub_08046BC8 and sub_08041318): the text to 0x0A; 0x06 a new line; 0x0B-0x0E the button the
 * player has set for that action (two glyphs from 0x80); 0x0F-0x12 Aria's pad pictures; other codes skipped. A name
 * (names = 1) ends at its first code. */
static void text(u32 tile, u32 w, u32 h, u32 px, u32 py, const u8 *s, u32 large, u32 names)
{
    u32 x = px, lh = large ? 12 : 8, c;
    while ((c = *s++) != 0x0A && c) {
        if (c < 0x20) {
            u32 g = 0;
            if (names)
                break;
            if (c == 0x06) {
                x = px;
                py += lh;
                continue;
            }
            if (c >= 0x0B && c <= 0x0E) {
                u32 b = PB[0x13C + c - 0x0B];
                g = 0x80 + 2 * (b ? b - 1 : 0);
            } else if (c == 0x0F || c == 0x10) {
                x++;
                g = c == 0x0F ? 0x88 : 0x89;
                x += glyph(tile, w, h, x, py, g - 0x20, large);
                continue;
            } else if (c == 0x11) {
                g = 0x8C;
            } else if (c == 0x12) {
                g = 0x8A;
            } else {
                continue;
            }
            x += glyph(tile, w, h, x, py, g - 0x20, large);
            x += glyph(tile, w, h, x, py, g + 1 - 0x20, large);
            continue;
        }
        x += glyph(tile, w, h, x, py, c - 0x20, large);
    }
}

/* ---- his record: souls, equipment, figures ---- */

static const u16 OWN0[4] = {0xC0, 0xF8, 0x112, 0x136}, OWN1[4] = {0xDC, 0x105, 0x124, 0x136};
static const u8 SOULS[3] = {0x38, 0x19, 0x24};      /* red, blue, yellow bytes 1.. below these (Aria's list sizes) */
static const u8 SLOT_BYTE[3] = {0x0D, 0x0E, 0x0F};
static const u16 SOUL_NAME[3] = {0xE2, 0x11A, 0x132}, SOUL_DESC[3] = {0x1E3, 0x21B, 0x233};

/* Aria's SoulInventory_GetSoulTotal (0x080326B8): the nibble of both groups, index byte - 1 for every kind (its list
 * builder sub_08049148 and its equip sub_080498A0 pass byte - 1, read; the survey's castle list showed bytes 3, 4, 5
 * for nibbles 2, 3, 4 set). The first version read blue byte b at nibble b, as the station's pickups wrote it. */
static u32 soul_count(u32 kind, u32 b)
{
    u32 i = b - 1, n0 = PB[OWN0[kind] + i / 2], n1 = PB[OWN1[kind] + i / 2];
    u32 s = (i & 1) ? 4 : 0;
    if (kind == 3)
        return (n0 >> s) & 0xF;
    return ((n0 >> s) & 0xF) + ((n1 >> s) & 0xF);
}

/* The six figures Aria's menu shows (ATT DEF STR CON INT LCK) for a weapon, armour, accessory and yellow soul: the
 * station's rule (combat.c sc_bal, souls.c): the stats are his record's with the equipment's and the yellow stat
 * soul's; ATT = STR + the equipment's ATK, DEF = CON / 2 + its DEF (Aria's). */
static void figures(u32 weapon, u32 armour, u32 acc, u32 yellow, s32 out[6])
{
    s32 st[4], a = 0, d = 0, i, j;
    u32 eq[3];
    eq[0] = weapon;
    eq[1] = armour;
    eq[2] = acc;
    for (i = 0; i < 4; i++)
        st[i] = (s32)rd16(0x26 + 2 * i);
    for (i = 0; i < 3; i++) {
        const u8 *r;
        if (eq[i] == NONE || eq[i] >= (i ? 45u : 59u))
            continue;
        r = i ? soma_a_armour + eq[i] * 20 : sa_aria_weapons + eq[i] * 28;
        a += r[0xA];
        d += r[0xB];
        for (j = 0; j < 4; j++)
            st[j] += (s8)r[0xC + j];
    }
    for (j = 0; j < 4; j++)
        st[j] += (s32)souls_yellow_stat(yellow, (u32)j);
    {
        extern void souls_yellow_more(u32 e, s32 *st);
        souls_yellow_more(yellow, st);  /* Lane O2, round 6's batch (souls.c, m8-soma-souls.md 51.5): Lubicant, Headhunter */
    }
    out[0] = a + st[0];
    out[1] = d + st[1] / 2;
    for (j = 0; j < 4; j++)
        out[2 + j] = st[j];
    for (j = 0; j < 6; j++)
        if (out[j] < 0)
            out[j] = 0;
}

static void figures_now(s32 out[6])
{
    figures(PB[0x0C], PB[0x10], PB[0x11], PB[0x0F], out);
}

/* ---- OBJ ---- */

/* One OBJ entry; m < 32 an affine matrix (no double size), else none. */
static void obj(s32 x, s32 y, u32 shape, u32 size, u32 tile, u32 pal, u32 m)
{
    volatile u16 *o = OAM_BUF + 4 * W.oamN++;
    o[0] = (u16)((y & 0xFF) | shape << 14 | (m < 32 ? 0x0100 : 0));
    o[1] = (u16)((x & 0x1FF) | size << 14 | (m < 32 ? m << 9 : 0));
    o[2] = (u16)(tile | pal << 12);
}
#define NOM 32

/* Aria's hand (sub_08048AD8 and sub_08048018): anchor (tx * 8 + 6, ty * 8 + 3), drawn at (-15 + w, -10), w swinging
 * from 3 to -4 and back over 32 frames, two frames a pixel. */
static void hand(u32 tx, u32 ty)
{
    u32 t = AM.frames >> 1;
    s32 w = (t & 8) ? 3 - (s32)(t & 7) : (s32)(t & 7) - 3;
    obj((s32)(tx * 8 + 6) - 15 + w, (s32)(ty * 8 + 3) - 10, 0, 1, 30, 13, NOM);
}

/* Item icons, Aria's (sub_08048804 and sub_080488FC -> sub_08044E94 the record, sub_0801232C the graphics,
 * sub_080124F4 the palette; read in cvaos): the record of an item (kind 2), weapon (0) or armour or accessory (1); its
 * +2 is the icon (0 none), +3 the OBJ palette row, 6 in every record (read in the ROM), whose colours Aria's play keeps
 * in OBJ row 6 (sub_0800C5D8: the common palette record's row 2). */
#define ICON_TILE 0x1C0     /* Aria's icon cache: cell k at OBJ tiles 0x1C0 + 2 k (top) and 0x1E0 + 2 k (bottom) */
#define ICON_PAL 6
#define I_DESC 3            /* the description box's cell; 0-2 EQUIP's HAND, BODY, ACCESSORY */

static u32 icon_of(u32 kind, u32 id)
{
    if (id == NONE)
        return 0;
    return kind == 0 ? sa_aria_weapons[28 * id + 2] : kind == 1 ? soma_a_armour[20 * id + 2] : soma_a_items[16 * id + 2];
}

/* sub_0801232C: icon n is 16 x 16 in sheet (n - 1) / 64 (raw tiles from its +4), eight icons a row of 0x400 bytes, the
 * top two tiles at (i & 7) * 0x40 and the bottom two 0x200 on; into cell k. */
static void icon_set(u32 k, u32 n)
{
    static const u8 *const SHEET[3] = {soma_am_icons0, soma_am_icons1, soma_am_icons2};
    const u8 *s;
    u32 i;
#ifdef SOMA_MUT_NO_ICONS            /* the soma-menu check's breakage: no icons, as before */
    n = 0;
#endif
    if (n > 192)
        n = 0;
    if (W.icon[k] == n)
        return;
    W.icon[k] = (u8)n;
    if (!n)
        return;
    i = (n - 1) & 63;
    s = SHEET[(n - 1) >> 6] + 4 + (i >> 3) * 0x400 + (i & 7) * 0x40;
    dma32((u32)s, 0x06010000u + (ICON_TILE + 2 * k) * 32, 0x40);
    dma32((u32)s + 0x200, 0x06010000u + (ICON_TILE + 32 + 2 * k) * 32, 0x40);
}

static void icon_obj(u32 k, s32 x, s32 y)
{
    if (W.icon[k])
        obj(x, y, 0, 1, ICON_TILE + 2 * k, ICON_PAL, NOM);
}

static void title(u32 page)
{
    static const u8 T[5][3] = {{0, 0, 0}, {16, 20, 22}, {23, 27, 0}, {48, 52, 54}, {55, 59, 61}};
    if (!page)
        return;
    obj(page == P_EQUIP ? 26 : 25, 5, 1, 1, T[page][0], 14, NOM);
    obj(page == P_EQUIP ? 58 : 57, 5, 1, 0, T[page][1], 14, NOM);
    if (T[page][2])
        obj(73, 5, 0, 0, T[page][2], 14, NOM);
}

/* SOULSET's orbs (OAM measured, m9 3): the selected soul's at the top (13, 24) at full size, the next at (3, 40) at
 * 3/4 (matrix 25: 341), the last at (23, 52) at 1/2 (matrix 26: 512); a turn moves them over 8 frames. The bracket
 * and the line in the selected soul's colour point at its name's row. */
static void affine(u32 m, u32 inv)
{
    OAM_BUF[(m * 4 + 0) * 4 + 3] = (u16)inv;
    OAM_BUF[(m * 4 + 1) * 4 + 3] = 0;
    OAM_BUF[(m * 4 + 2) * 4 + 3] = 0;
    OAM_BUF[(m * 4 + 3) * 4 + 3] = (u16)inv;
}

static void orbs(void)
{
    static const s16 PX[3] = {13, 3, 23}, PY[3] = {24, 40, 52}, PS[3] = {256, 341, 512};
    u32 k, sel = AM.slot;
    for (k = 0; k < 3; k++) {
        u32 pos = (k + 3 - sel) % 3, from = (k + 3 - W.orbFrom) % 3, f = W.orbT;
        s32 x = PX[pos], y = PY[pos], s = PS[pos];
        u32 tile = k == 0 ? (pos == 0 ? ((AM.frames >> 3) & 1 ? 150 : 148) : 158) : 94;
        if (f) {                            /* a turn: from the old place towards the new */
            x = (PX[from] * (s32)f + x * (s32)(8 - f)) / 8;
            y = (PY[from] * (s32)f + y * (s32)(8 - f)) / 8;
            s = (PS[from] * (s32)f + s * (s32)(8 - f)) / 8;
        }
        if (s == 256) {
            obj(x, y, 0, 1, tile, 10 + k, NOM);
        } else {
            affine(24 + k, (u32)s);
            obj(x, y, 0, 1, tile, 10 + k, 24 + k);
        }
    }
    {
        u32 pal = 10 + sel, y = 30 + 16 * sel, v;
        obj(5, 24, 2, 0, 208, pal, NOM);
        obj(29, 24, 2, 0, 209, pal, NOM);
        if (sel == 0) {
            obj(37, 30, 1, 0, 210, pal, NOM);
            obj(53, 30, 1, 1, 210, pal, NOM);
        } else {
            for (v = 32; v + 8 < y - 6 + 8; v += 8)
                obj(37, (s32)v, 0, 0, 243, pal, NOM);
            obj(37, (s32)(y - 6), 0, 0, 244, pal, NOM);
            obj(42, (s32)y, 1, 0, 210, pal, NOM);
            obj(53, (s32)y, 1, 1, 214, pal, NOM);
        }
        obj(85, (s32)y, 1, 1, 214, pal, NOM);
    }
}

/* ---- the pages ---- */

static void bg1_page(const u8 *rec)
{
    const u16 *bm = (const u16 *)ptr_at(rec + 0xC);     /* +0xC points at the 8 x 8 block map */
    u32 src = (u32)ptr_at(rec + 4), bx, by, tx, ty;
    if (W.blockSrc != src) {
        lz77_vram((const void *)src, TEMP);
        W.blockSrc = src;
    }
    for (by = 0; by < 8; by++)
        for (bx = 0; bx < 8; bx++) {
            u32 e = bm[by * 8 + bx], hf = e >> 14 & 1, vf = e >> 15 & 1;
            const volatile u16 *b = BLOCKS + (((e & 0x3FFF) - 1) * 16);
            for (ty = 0; ty < 4; ty++)
                for (tx = 0; tx < 4; tx++) {
                    u32 v = 0;
                    if (e & 0x3FFF)
                        v = b[(vf ? 3 - ty : ty) * 4 + (hf ? 3 - tx : tx)] ^ (hf << 10) ^ (vf << 11);
                    MAP1[(by * 4 + ty) * 32 + bx * 4 + tx] = (u16)v;
                }
        }
}

static void clear0(void)
{
    u32 i;
    for (i = 0; i < 32 * 32; i++)
        MAP0[i] = 0x3000 | BLANK;
}

/* HP and MP: "cur / max" and the bars (sub_080463A8): cur right col c, max right col c + 5, bars of 7 cells from bx. */
static void bars(u32 c, u32 y, u32 bx)
{
    u32 k;
    for (k = 0; k < 2; k++) {
        u32 v = k ? SOMA_MP : SOMA_HP, m = k ? SH_MAXMP : SH_MAXHP, px = m ? v * 56 / m : 0, i;
        if (v && !px)
            px = 1;
        num(c, y + k, v, 3, 3, 0);
        num(c + 5, y + k, m, 3, 3, 0);
        for (i = 0; i < 7; i++) {
            u32 f = px > 8 * i ? (px - 8 * i > 8 ? 8 : px - 8 * i) : 0;
            cell(bx + i, y + k, 0x330 + 8 - f, k ? 4 : 3);
        }
    }
}

/* Aria's sub_080471E4: the word for his ailments (player block +0x14: bit 0 word 2, else bit 1 word 3, else bit 2 word
 * 1, else GOOD), four BG0 art cells from 0x30A + 16 * word. The station gives him none; one he brings from the castle
 * shows, and a cure item on ITEM USE clears it. */
static void status_word(u32 x, u32 y)
{
    u32 st = PB[0x14], k = st & 1 ? 2 : st & 2 ? 3 : st & 4 ? 1 : 0;
#ifdef SOMA_MUT_STATUS_GOOD         /* the soma-menu check's breakage: always GOOD, as before */
    k = 0;
#endif
    cells(x, y, 0x30A + 16 * k, 4, 3);
}

static void stats_col(u32 col, u32 y0, const s32 *f, u32 first, u32 n, u32 gap)
{
    u32 i;
    for (i = 0; i < n; i++)
        num(col, y0 + i * gap, (u32)(f[first + i] > 999 ? 999 : f[first + i]), 3, 3, 0);
}

static void draw_main(void)
{
    s32 f[6];
    u32 lv = PB[0x1D], xp = rd32(0x30), next = 0, i;
    figures_now(f);
    cell(4, 9, 0x310 + lv / 10 % 10, 3);
    cell(5, 9, 0x310 + lv % 10, 3);
    cell(4, 10, 0x320 + lv / 10 % 10, 3);
    cell(5, 10, 0x320 + lv % 10, 3);
    bars(14, 2, 21);
    stats_col(14, 5, f, 2, 4, 1);
    stats_col(24, 5, f, 0, 2, 1);
    status_word(12, 9);
    num(22, 8, IGT[0], 2, 3, 1);
    num(25, 8, IGT[1], 2, 3, 1);
    num(28, 8, IGT[2], 2, 3, 1);
    num(26, 10, rd32(0x34), 6, 6, 0);
    num(25, 12, xp, 8, 3, 0);
    if (lv < 99) {
        u32 need = (lv + 1) * (lv + 2) * (3 * lv + 11);  /* hero.c level_up's rule, f(level + 1) */
        next = need > xp ? need - xp : 0;
    }
    num(25, 13, next, 8, 3, 0);
    for (i = 0; i < MAIN_ROWS; i++)
        cells(2, 12 + i, 0x340 + 0x10 * i, 6, i == AM.mainCur ? 3 : 7);
    field(0x200, 10, 15, 19, 3, 3);
    if (soma_swap_entry() || soma_warp_entry()) {   /* R2 lane SW: SWAP (batch 14: or WARP), its own help line */
        u32 warp = ROW_IS_WARP, refused = warp ? soma_warp_refusal() : soma_swap_refusal();
        soma_row_label(12 + E_SWAP, warp, refused, AM.mainCur == E_SWAP);
        if (AM.mainCur == E_SWAP) {
            text(0x200, 19, 3, 0, 0, soma_row_help(warp, W.swap & ROW_ASK, refused), 1, 0);
            return;
        }
    }
    text(0x200, 19, 3, 0, 0, str(0x362 + AM.mainCur), 1, 0);
}

/* The two-column list (sub_080461BC's numbering: even entries left, odd right; four rows shown). */
static void list_rows(u32 y0, u32 lx, u32 lw, u32 lc, u32 rx, u32 rw, u32 rc, u32 page)
{
    u32 r, k;
    for (r = 0; r < 4; r++)
        for (k = 0; k < 2; k++) {
            u32 e = W.top + r * 2 + k, x = k ? rx : lx, w = k ? rw : lw, tile = 0x240 + (r * 2 + k) * 12;
            field(tile, x, y0 + r, w, 1, 3);
            blank((k ? rc : lc) - 1, y0 + r, 2);
            if (e >= W.count)
                continue;
            {
                u32 v = W.list[e], id = 0x34F, n = 0;
                if (v != NONE) {
                    if (page == P_SOUL) {
                        id = SOUL_NAME[AM.slot] + v;
                        n = soul_count(AM.slot, v);
                    } else if (page == P_EQUIP) {
                        id = (AM.slot ? 0xB6 : 0x7B) + v;
                        n = PB[(AM.slot == 0 ? 0x58 : AM.slot == 1 ? 0x93 : 0xAC - 0x19) + v];
                    } else {
                        id = 0x5B + v;
                        n = PB[0x38 + v];
                    }
                }
                text(tile, w, 1, 0, 0, str(id), 0, 1);
                if (n)
                    num(k ? rc : lc, y0 + r, n, 2, 3, 0);
            }
        }
    /* scroll arrows (sub_080462F0) */
    cell(29, y0, W.top >= 2 ? 0x34D : BLANK, 11);
    cell(29, y0 + 3, W.top + 8 < W.count ? 0x34E : BLANK, 11);
}

/* SOULSET, EQUIP: the six figures before and, while a list is open, after (palette 9 rises, 8 falls). */
static void preview(u32 col, const u32 *rows, u32 candidate, u32 show)
{
    s32 now[6], then[6];
    u32 i;
    u32 w = PB[0x0C], a = PB[0x10], c = PB[0x11], y = PB[0x0F];
    figures(w, a, c, y, now);
    if (show) {
        if (AM.page == P_SOUL) {
            if (AM.slot == 2)
                y = candidate == NONE ? 0 : candidate;
        } else if (AM.slot == 0) {
            w = candidate;
        } else if (AM.slot == 1) {
            a = candidate;
        } else {
            c = candidate;
        }
        figures(w, a, c, y, then);
    }
    for (i = 0; i < 6; i++) {
        num(col, rows[i], (u32)(now[i] > 999 ? 999 : now[i]), 3, 3, 0);
        if (show) {
            u32 p = then[i] > now[i] ? 9 : then[i] < now[i] ? 8 : 3;
            cell(24, rows[i], then[i] > now[i] ? 0x34A : then[i] < now[i] ? 0x34B : 0x34C, p);
            num(27, rows[i], (u32)(then[i] > 999 ? 999 : then[i]), 3, p, 0);
        } else {
            blank(24, rows[i], 1);
            blank(25, rows[i], 3);
        }
    }
}

/* Aria's four recently used of each kind (player block +0x174 HAND, +0x178 BODY, +0x17C ACCESSORY, +0x180 red,
 * +0x184 blue, +0x188 yellow; 0xFF empty): its lists show them first, after "---" (sub_08049148, read; the lead,
 * 2026-11-19: "category ordering should have a basis in the most recent soul or item used before"). */
#define RECENT_EQUIP 0x174
#define RECENT_SOUL 0x180

static u32 listed(u32 v)
{
    u32 i;
    for (i = 0; i < W.count; i++)
        if (W.list[i] == v)
            return 1;
    return 0;
}

static u32 equip_count(u32 s, u32 i)
{
    return s == 0 ? (i < 59 ? PB[0x58 + i] : 0) : i < 0x19 ? PB[0x93 + i] : i < 45 ? PB[0xAC + i - 0x19] : 0;
}

static void soul_list_build(void)
{
    u32 k = AM.slot, b, j;
    W.count = 0;
    W.list[W.count++] = NONE;
#ifndef SOMA_MUT_NO_RECENT          /* the soma-menu check's breakage: index order only, as before */
    for (j = 0; j < 4; j++) {
        b = PB[RECENT_SOUL + 4 * k + j];
        if (b && b < SOULS[k] && soul_count(k, b) && !listed(b))
            W.list[W.count++] = (u8)b;
    }
#else
    (void)j;
#endif
    for (b = 1; b < SOULS[k] && W.count < LIST_MAX; b++)
        if (soul_count(k, b) && !listed(b))
            W.list[W.count++] = (u8)b;
}

static void equip_list_build(void)
{
    u32 s = AM.slot, i, j, first = s == 2 ? 0x19 : 0, n = s == 0 ? 59 : s == 1 ? 25 : 45;
#ifdef SOMA_MUT_EQUIP_LIST_CAP      /* gomode_save.py's menu step's breakage (m8-soma-pickups.md 51): nothing from
                                     * index 36 on listed, which hides eight of the Hard Mode, Boss Rush and Chaos
                                     * Ring things */
    if (n > 36)
        n = 36;
#endif
    W.count = 0;
    W.list[W.count++] = NONE;
#ifndef SOMA_MUT_NO_RECENT
    for (j = 0; j < 4; j++) {
        i = PB[RECENT_EQUIP + 4 * s + j];
        if (i >= first && i < n && equip_count(s, i) && !listed(i))
            W.list[W.count++] = (u8)i;
    }
#else
    (void)j;
#endif
    for (i = first; i < n && W.count < LIST_MAX; i++)
        if (equip_count(s, i) && !listed(i))
            W.list[W.count++] = (u8)i;
}

/* Aria's update of a four-entry list on equipping `now` in place of `was` (sub_0804AED4 for equipment, sub_080498A0
 * for souls, read): `now` leaves it when it was his last one, `was` leaves it, the rest are pushed to its end in their
 * order, and `was` goes in front of them (the oldest dropped when all four were taken). Nothing for "none". */
static void recent_update(u32 off, u32 was, u32 now, u32 now_last, u32 none)
{
    u8 keep[4];
    u32 i, n = 0;
    volatile u8 *l = PB + off;
    for (i = 0; i < 4; i++) {
        u32 v = l[i];
        if (v == 0xFF || (v == now && now_last) || v == was)
            continue;
        keep[n++] = (u8)v;
    }
    if (was == none) {
        for (i = 0; i < 4; i++)
            l[i] = (u8)(i + n >= 4 ? keep[i + n - 4] : 0xFF);
        return;
    }
    if (n == 4)
        n = 3;                          /* full: the oldest goes */
    for (i = 0; i < 4; i++)
        l[i] = 0xFF;
    l[3 - n] = (u8)was;
    for (i = 0; i < n; i++)
        l[4 - n + i] = keep[i];
}

static void item_list_build(void)
{
    u32 i;
    W.count = 0;
    for (i = 0; i < 32; i++)
        if (PB[0x38 + i])
            W.list[W.count++] = (u8)i;
}

static u32 cur_entry(void) { return AM.cur < W.count ? W.list[AM.cur] : NONE; }

static void desc(u32 tile, u32 x, u32 y, u32 w, u32 h, u32 id)
{
    field(tile, x, y, w, h, 3);
    text(tile, w, h, 0, 0, str(id), 1, 0);
}

/* Lane D (doppel.c): "A" and "B" on the title band of the soul page (cells (16, 0..1) and (18, 0..1)), the set he
 * wears white (row 3), the other grey (row 7), in BG0 tiles 0x2F8-0x2FB, which no field of the page takes; the
 * castle's page shows the same (src/aria/doppel.c). Round 5 (m10 10): on the EQUIP page too, whose fields end at
 * 0x2E7 (the description, 0x2A0 + 24 x 3). */
static void dg_mark(void)
{
    static const u8 L[2][2] = {{'A', 0x0A}, {'B', 0x0A}};
    u32 k, set = soma_dg_set();
    for (k = 0; k < 2; k++) {
        field(0x2F8 + 2 * k, 16 + 2 * k, 0, 1, 2, set == k ? 3 : 7);
        text(0x2F8 + 2 * k, 1, 2, 1, 2, L[k], 1, 0);
    }
}

static void draw_soul(void)
{
    static const u32 ROWS[6] = {2, 3, 4, 5, 6, 7};
    u32 k, e = cur_entry(), cand = AM.inList ? e : NONE, mp = 0, show;
    for (k = 0; k < 3; k++) {
        u32 b = PB[SLOT_BYTE[k]];
        field(0x200 + k * 10, 6, 3 + 2 * k, 10, 1, k == AM.slot ? (k == 0 ? 8 : k == 1 ? 9 : 6) : 3);
        text(0x200 + k * 10, 10, 1, 0, 0, str(b ? SOUL_NAME[k] + b : 0x34F), 0, 1);
    }
    show = AM.inList;
    preview(22, ROWS, cand, show);
    status_word(21, 8);
    if (AM.inList) {
        list_rows(10, 3, 10, 13, 17, 10, 27, P_SOUL);
        desc(0x2A0, 7, 15, 22, 3, e == NONE ? 0x34F : SOUL_DESC[AM.slot] + e);
    } else {
        /* the slot's list shown before A, as Aria's (the lead, 2026-11-19: "Items in a category aren't shown until
         * the category is selected with A") */
#ifndef SOMA_MUT_LIST_ON_A          /* the soma-menu check's breakage: blank until A, as before */
        soul_list_build();
        W.top = 0;
        list_rows(10, 3, 10, 13, 17, 10, 27, P_SOUL);
#else
        u32 r;
        for (r = 0; r < 4; r++) {
            blank(3, 10 + r, 11);
            blank(17, 10 + r, 11);
        }
#endif
        e = PB[SLOT_BYTE[AM.slot]];
        desc(0x2A0, 7, 15, 22, 3, e ? SOUL_DESC[AM.slot] + e : 0x34F);
        e = e ? e : NONE;
    }
    /* the MP box (sub_08049AAC, sub_08049BA8) */
    blank(1, 16, 4);
    blank(1, 17, 4);
    blank(1, 18, 4);
    if (e != NONE && AM.slot == 0) {
        mp = sc_red_cost(e);                    /* combat.c (Lane O3): its record's, Mandragora's 50 */
        num(4, 16, mp, 3, 3, 0);
        cells(1, 17, 0x3AB, 4, 3);
    } else if (e != NONE && AM.slot == 1) {
        u32 kk = (soma_am_blue_souls[12 * e + 5] >> 1) & 0x7F;
        num(4, 16, soma_am_blue_souls[12 * e + 4], 3, 3, 0);
        cells(1, 17, 0x3BB, 4, 3);
        cells(1, 18, 0x3CB + 16 * kk, 4, 3);
    }
    dg_mark();
}

static void draw_equip(void)
{
    static const u32 ROWS[6] = {2, 3, 5, 6, 7, 8};
    u32 k, e = cur_entry();
    cells(2, 3, 0x3D0 + 0x10 * AM.slot, 11, 3);
    for (k = 0; k < 3; k++) {
        u32 b = PB[k == 0 ? 0x0C : k == 1 ? 0x10 : 0x11];
        field(0x200 + k * 9, 3, 5 + 2 * k, 9, 1, 3);
        text(0x200 + k * 9, 9, 1, 0, 0, str(b == NONE ? 0x34F : (k ? 0xB6 : 0x7B) + b), 0, 1);
    }
    preview(22, ROWS, AM.inList ? e : NONE, AM.inList);
    if (AM.inList) {
        list_rows(11, 3, 9, 13, 17, 9, 27, P_EQUIP);
    } else {
#ifndef SOMA_MUT_LIST_ON_A
        equip_list_build();
        W.top = 0;
        list_rows(11, 3, 9, 13, 17, 9, 27, P_EQUIP);
#else
        u32 r;
        for (r = 0; r < 4; r++) {
            blank(3, 11 + r, 11);
            blank(17, 11 + r, 11);
        }
#endif
        e = PB[AM.slot == 0 ? 0x0C : AM.slot == 1 ? 0x10 : 0x11];
    }
    desc(0x2A0, 5, 16, 24, 3, e == NONE ? 0x350 : (AM.slot ? 0x1B7 : 0x17C) + e);
    /* the icons: each slot's equipped item (sub_0804A0B4), the description's item (none for "---") */
    for (k = 0; k < 3; k++)
        icon_set(k, icon_of(k ? 1 : 0, PB[k == 0 ? 0x0C : k == 1 ? 0x10 : 0x11]));
    icon_set(I_DESC, icon_of(AM.slot ? 1 : 0, e));
#ifndef SOMA_MUT_DG_NO_EQUIP        /* the soma-menu-r5 check's breakage: EQUIP neither swaps nor shows the mark */
    dg_mark();
#endif
}

static void draw_item(void)
{
    u32 e = cur_entry();
    bars(10, 4, 17);
    status_word(20, 7);
    list_rows(11, 2, 10, 13, 17, 10, 28, P_ITEM);
    desc(0x2A0, 5, 16, 24, 3, W.count ? 0x15C + e : 0x34F);
    icon_set(I_DESC, W.count ? icon_of(2, e) : 0);
}

static void draw_abil(void)
{
    u32 n;
    for (n = 0; n < 6; n++) {
        u32 x = (n & 1) ? 17 : 3, y = 4 + 2 * (n / 2), own = soul_count(3, n + 1);
        field(0x200 + n * 10, x, y, 10, 1, 3);
        text(0x200 + n * 10, 10, 1, 0, 0, str(own ? 0x156 + n : 0x34F), 0, 1);
        if (own)
            cells((n & 1) ? 27 : 13, y, (PB[0x13A] >> n & 1) ? 0x31E : 0x30E, 2, 11);
        else
            blank((n & 1) ? 27 : 13, y, 2);
    }
    n = AM.cur;
    desc(0x240, 4, 13, 23, 6, soul_count(3, n + 1) ? 0x257 + n : 0x34F);
}

static void draw(void)
{
    if (AM.page == P_MAIN)
        draw_main();
    else if (AM.page == P_SOUL)
        draw_soul();
    else if (AM.page == P_EQUIP)
        draw_equip();
    else if (AM.page == P_ITEM)
        draw_item();
    else
        draw_abil();
}

static void load_page(u32 page)
{
    static const u8 *const REC_OF[5] = {soma_am_page_main, soma_am_page_soul, soma_am_page_equip, soma_am_page_item,
                                        soma_am_page_abil};
    AM.page = (u8)page;
    AM.inList = 0;
    AM.cur = 0;
    AM.slot = 0;
    W.top = 0;
    W.orbT = 0;
    W.orbFrom = 0;
    W.count = 0;
    bg1_page(REC_OF[page]);
    clear0();
    if (page == P_ITEM) {
        item_list_build();
        AM.inList = 1;
    } else if (page == P_ABIL) {
        W.count = 6;
        AM.inList = 1;
    }
    draw();
}

/* ---- the controls ---- */

static void list_move(u32 rep)
{
    u32 c = AM.cur, n = W.count, last = n ? n - 1 : 0;
    if (!n)
        return;
    if (rep & (KEY_LEFT | KEY_RIGHT)) {
        if (!(c == last && !(c & 1)))
            c ^= 1;
    } else if (rep & KEY_UP) {
        if (c >= 2)
            c -= 2;
    } else if (rep & KEY_DOWN) {
        if (c < last)
            c = c + 2 > last ? last : c + 2;
    } else if (rep & KEY_R) {
        if (W.top + 8u < n) {
            c = c + 8 > last ? last : c + 8;
            W.top += 8;
        } else {
            c = last;
        }
    } else if (rep & KEY_L) {
        if (W.top >= 8) {
            c -= 8;
            W.top -= 8;
        } else {
            W.top = 0;
            c = c >= 8 ? c - 8 : 0;
        }
    }
    if (c > last)
        c = last;
    while (c < W.top)
        W.top -= 2;
    while (c >= W.top + 8u)
        W.top += 2;
    if (c != AM.cur || (rep & (KEY_L | KEY_R))) {
        AM.cur = (u8)c;
        soma_snd_menu(0xF1);
        draw();
    }
}

static void commit(void)
{
    AM.changed = 1;
    sc_bal();
}

/* Aria's item use (menu.c item_use's rule, sub_0804B36C): returns 1 if it was used. Its sounds as Aria's (round 5,
 * the lead, 2026-11-20: "No sound when consuming consumables in the menu"; m9-soma-menu.md 9.3): sub_0804B36C plays
 * 0x198 (his voice) and 0xEF after an item that hurts him (type 3: Rotten Meat, Spoiled Milk), else 0xF8, used or not,
 * and its caller sub_0804B808 plays 0xEF when nothing was used (read). On Aria's player 5 the 0xEF after the 0xF8
 * takes its place, so what is heard is 0xF8 when used and 0xEF when not; his voice is on player 6, heard with them. */
static u32 item_use(u32 i)
{
    u32 type, amount, hp = SOMA_HP, mp = SOMA_MP, used = 0;
    const u8 *it = soma_a_items + i * 16;
    extern u32 souls_flag_bits(void);   /* Lane O2 (souls.c, m8-soma-souls.md 15): the yellow soul he wears now; his */
    u32 flags = souls_flag_bits();      /* record's saved flags word (+4) is only Aria's, stale on the station */
    type = it[8];
    amount = it[10] | (u32)it[11] << 8;
    if (type == 3 && (flags & 0x100000u))   /* Flesh Golem: a harmful food heals (Aria, sub_0804B36C) */
        type = 0;
    if (type == 0 && hp < SH_MAXHP) {
        hp += amount;
        SOMA_HP = (u16)(hp > SH_MAXHP ? SH_MAXHP : hp);
        used = 1;
    } else if (type == 1 && mp < SH_MAXMP) {
        u32 q = amount ? 100 / amount : 0;
        mp += q ? SH_MAXMP / q : SH_MAXMP;
        SOMA_MP = (u16)(mp > SH_MAXMP ? SH_MAXMP : mp);
        used = 1;
    } else if (type == 2 && (rd16(0x14) & amount)) {
        u32 st = rd16(0x14) & ~amount;
        PB[0x14] = (u8)st;
        PB[0x15] = (u8)(st >> 8);
        used = 1;
    } else if (type == 3 && hp > 1) {
        SOMA_HP = (u16)(hp > amount + 1 ? hp - amount : 1);
        used = 1;
    }
    if (used) {
        PB[0x38 + i]--;
        AM.used++;
    }
#ifndef SOMA_MUT_ITEM_SND_F8        /* the soma-menu-r5 check's breakage: 0xF8 for every item used, as before */
    if (type == 3) {
        soma_snd_voice(0x198);
        soma_snd_menu(0xEF);
        return used;
    }
#endif
    soma_snd_menu(used ? 0xF8 : 0xEF);
    return used;
}

static void go(u32 page)
{
    W.next = (u8)page;
    W.phase = 1;
    W.t = 0;
}

static void input(void)
{
    u32 nw = CHANGED, rep = W.rep;
    if (AM.page == P_MAIN) {
        if (rep & (KEY_UP | KEY_DOWN)) {
            u32 n = MAIN_N;
            AM.mainCur = (u8)((AM.mainCur + (rep & KEY_UP ? n - 1 : 1)) % n);
            W.swap = 0;                                    /* batch 14: the fifth row back to its resting word */
            soma_snd_menu(0xF1);
            draw();
        } else if (AM.mainCur == E_SWAP && rep & (KEY_LEFT | KEY_RIGHT)) {   /* batch 14: SWAP <-> WARP */
            u32 to = (rep & KEY_RIGHT) ? (soma_warp_entry() ? ROW_WARP : W.swap) : (soma_swap_entry() ? 0 : W.swap);
            if (to != W.swap) {
                W.swap = (u8)to;
                soma_snd_menu(0xF1);
                draw();
            }
        } else if (nw & KEY_A && AM.mainCur == E_SWAP && ROW_IS_WARP) {  /* batch 14: WARP: ask, then warp */
            if (soma_warp_refusal()) {
                soma_snd_menu(0xEF);
            } else if (!(W.swap & ROW_ASK)) {
                W.swap |= ROW_ASK | ROW_WARP;
                soma_snd_menu(0xF1);
                draw();
            } else {
                soma_snd_menu(0xF3);
                W.swap = ROW_WARP | WARP_CHOSEN;
                W.phase = 3;
                W.t = 0;
            }
        } else if (rep & KEY_B && AM.mainCur == E_SWAP && W.swap & ROW_ASK) {   /* batch 14: the question taken back */
            W.swap = ROW_WARP;
            soma_snd_menu(0xF1);
            draw();
        } else if (nw & KEY_A && AM.mainCur == E_SWAP) {   /* R2 lane SW: SWAP (only there when offered) */
            if (soma_swap_refusal()) {
                soma_snd_menu(0xEF);
            } else {
                soma_snd_menu(0xF3);
                W.swap = SWAP_CHOSEN;
                W.phase = 3;
                W.t = 0;
            }
        } else if (nw & KEY_A && !SH_RECVALID) {           /* R2 lane SW: no record, no page (only SWAP above) */
            soma_snd_menu(0xEF);
        } else if (nw & KEY_A) {
            soma_snd_menu(0xF3);
            go(1 + AM.mainCur);
        } else if (rep & KEY_B) {
            soma_snd_menu(0xF0);
            W.phase = 3;
            W.t = 0;
        }
        return;
    }
    if (AM.page == P_SOUL || AM.page == P_EQUIP) {
        if (!AM.inList) {
            if (rep & (KEY_UP | KEY_DOWN)) {
                W.orbFrom = AM.slot;
                AM.slot = (u8)((AM.slot + (rep & KEY_UP ? 2 : 1)) % 3);
                W.orbT = 8;
                soma_snd_menu(0xF1);
                draw();
            } else if (nw & KEY_A) {
                soma_snd_menu(0xF3);
                if (AM.page == P_SOUL)
                    soul_list_build();
                else
                    equip_list_build();
                AM.inList = 1;
                AM.cur = 0;
                W.top = 0;
                draw();
            } else if (nw & KEY_B) {
                soma_snd_menu(0xF0);
                go(P_MAIN);
            } else if ((nw & (KEY_LEFT | KEY_RIGHT))
                       && (AM.page == P_SOUL ? soma_dg_menu_swap() : soma_dg_equip_swap())) {
                commit();               /* Lane D (doppel.c): LEFT and RIGHT switch between his sets A and B; round 5
                                           (the lead, 2026-11-20): on EQUIP's slot column as well (m10 10) */
                soma_snd_menu(0xF4);
                draw();
            }
            return;
        }
        if (nw & KEY_A) {
            u32 e = cur_entry();
            if (AM.page == P_SOUL) {
                u32 was = PB[SLOT_BYTE[AM.slot]], now = e == NONE ? 0 : e;
                if (now != was)
                    recent_update(RECENT_SOUL + 4 * AM.slot, was, now, now && soul_count(AM.slot, now) == 1, 0);
                PB[SLOT_BYTE[AM.slot]] = (u8)now;
            } else {
                u32 off = AM.slot == 0 ? 0x0C : AM.slot == 1 ? 0x10 : 0x11, was = PB[off];
                if (e != was)
                    recent_update(RECENT_EQUIP + 4 * AM.slot, was, e, e != NONE && equip_count(AM.slot, e) == 1, NONE);
                PB[off] = (u8)e;        /* "---" takes it off (0xFF), as Aria (the station swings the Knife then: sc_resolve) */
            }
            commit();
            soma_snd_menu(0xF4);
            AM.inList = 0;
            draw();
        } else if (nw & KEY_B) {
            soma_snd_menu(0xF0);
            AM.inList = 0;
            draw();
        } else if (rep & (KEY_UP | KEY_DOWN | KEY_LEFT | KEY_RIGHT | KEY_L | KEY_R)) {
            list_move(rep);
        }
        return;
    }
    if (AM.page == P_ITEM) {
        if (nw & KEY_A) {
            u32 e = cur_entry();
            if (W.count && item_use(e)) {           /* (its sounds: item_use) */
                commit();
                item_list_build();
                if (AM.cur >= W.count && AM.cur)
                    AM.cur--;
                while (AM.cur < W.top)
                    W.top -= 2;
                draw();
            } else if (!W.count) {
                soma_snd_menu(0xEF);
            }
        } else if (nw & KEY_B) {
            soma_snd_menu(0xF0);
            go(P_MAIN);
        } else if (rep & (KEY_UP | KEY_DOWN | KEY_LEFT | KEY_RIGHT | KEY_L | KEY_R)) {
            list_move(rep);
        }
        return;
    }
    /* ABILITY */
    if (nw & KEY_A) {
        if (soul_count(3, AM.cur + 1u)) {
            PB[0x13A] ^= (u8)(1u << AM.cur);
            commit();
            soma_snd_menu(0xF4);
            draw();
        } else {
            soma_snd_menu(0xEF);
        }
    } else if (nw & KEY_B) {
        soma_snd_menu(0xF0);
        go(P_MAIN);
    } else if (rep & (KEY_UP | KEY_DOWN | KEY_LEFT | KEY_RIGHT)) {
        list_move(rep);
    }
}

static void objs(void)
{
    W.oamN = 0;
    title(AM.page);
    if (W.phase == 0 || W.phase == 2) {
        if (AM.page == P_MAIN) {
            hand(1, 12u + AM.mainCur);
        } else if (AM.page == P_SOUL) {
            if (AM.inList)
                hand((AM.cur & 1) ? 16 : 2, 10u + (AM.cur - W.top) / 2);
        } else if (AM.page == P_EQUIP) {
            if (AM.inList)
                hand((AM.cur & 1) ? 16 : 2, 11u + (AM.cur - W.top) / 2);
            else
                hand(2, 5u + 2 * AM.slot);
        } else if (AM.page == P_ITEM) {
            if (W.count)
                hand((AM.cur & 1) ? 16 : 1, 11u + (AM.cur - W.top) / 2);
        } else {
            hand((AM.cur & 1) ? 16 : 2, 4u + 2 * (AM.cur / 2));
        }
    }
    if (AM.page == P_SOUL)
        orbs();
    /* the icons at Aria's places (OAM measured in the survey; sub_0804A0B4 puts the slots' at (112, 50 + 16 k), drawn
     * 8 left and 16 up): EQUIP's slots at (104, 34 + 16 k), the description's at (20, 132) */
    if (AM.page == P_EQUIP) {
        u32 k;
        icon_obj(I_DESC, 20, 132);
        for (k = 0; k < 3; k++)
            icon_obj(k, 104, (s32)(34 + 16 * k));
    } else if (AM.page == P_ITEM) {
        icon_obj(I_DESC, 20, 132);
    }
    if (W.orbT)
        W.orbT--;
    NEXT_OAM = W.oamN;
}

/* ---- in and out ---- */

static void vblank(void)
{
    if (AM.want == MAGIC)                   /* W is the menu's only while it is up (want is cleared as it leaves) */
        W.vbl++;
    dma32(0x03000DE8u, 0x07000000u, 0x400);
    REG_DISPCNT = AM.dispcnt;
    REG_BG0CNT = 0x1C04;
    REG_BG1CNT = 0x1D00;
    REG_BG0HOFS = 0;
    REG_BG1HOFS = 0;
    REG_BLDCNT = 0x00FF;                    /* every layer and the backdrop, brightness down: Aria's fades */
    REG_BLDY = AM.bldy;
}

static void open(void)
{
    /* As PauseScreenInit: all of OBJ VRAM into gSpriteGfxBackup (0x8000 B, mf globals.h), which Fusion puts back on
     * leaving. The lead, 2026-11-19: "The Gadora and the ice X disappeared after pausing and unpausing": the first
     * version saved only the first 16 KiB, and the room's sprite graphics above it came back from whatever an earlier
     * pause had left in the buffer (measured: Sector 2 room 20, OBJ VRAM 0x06014000-0x06017FFF changed by his menu,
     * not by Fusion's map). */
#ifndef SOMA_MUT_BACKUP_16K         /* the soma-menu check's breakage: 16 KiB, as before */
    dma32(0x06010000u, GFX_BACKUP, 0x8000);
#else
    dma32(0x06010000u, GFX_BACKUP, 0x4000);
#endif
    /* Black at once while it is drawn, as Aria's frame 0 (BLDY 16 on every layer and the backdrop). The first version
     * used forced blank, which the GBA shows white: the lead's "small flash when entering the menu" (2026-11-19),
     * measured as 4 white frames while the graphics below are unpacked. */
    AM.bldy = 16;
#ifndef SOMA_MUT_OPEN_FLASH         /* the soma-menu check's breakage: forced blank, as before */
    AM.dispcnt = 0;
    REG_BLDCNT = 0x00FF;
    REG_BLDY = 16;
    REG_DISPCNT = 0;
#else
    AM.dispcnt = 0x0080;
    REG_DISPCNT = 0x0080;
#endif
    W.v0 = W.vbl;                           /* Aria's black frames count from here, the unpacking's lag included */
    VBLANK_CB = vblank;
    AM.frames = 0;
    AM.opened++;
    AM.changed = 0;
    AM.mainCur = 0;                         /* Aria opens on SOULSET every time */
    W.swap = 0;
    W.phase = 4;
    W.t = 4;                                /* measured: the menu's first lit frame is then the 6th after this one,
                                               as Aria's (frame 0 and 5 black, m9 3) */
    W.rep = 0;
    W.repT = 0;
    W.blockSrc = 0;
    W.icon[0] = W.icon[1] = W.icon[2] = W.icon[3] = 0;
    fill32(0x06010000u, 0x4000);
    lz77_vram(ptr_at(soma_am_obj_gfx + 4), TEMP);  /* the OBJ sheet: 16 rows of 16 tiles, at OBJ tile 16 of the 2D map */
    {
        u32 r;
        for (r = 0; r < 16; r++)
            dma32(TEMP + 4 + r * 512, 0x06010000u + (16 + r * 32) * 32, 512);
    }
    gfx(soma_am_bg_gfx, VRAM);
    gfx(soma_am_art_gfx, VRAM + 0xA000);
    fill32(VRAM + 0x8000, 0x2000);
    pal_rows(soma_am_pal, 0, 16, 0x05000000u);
    pal_rows(soma_am_obj_pal, 2, 3, 0x05000200u + 10 * 32);   /* OBJ rows 10, 11, 12 from the record's 2, 3, 4 */
    pal_rows(soma_am_obj_pal, 1, 1, 0x05000200u + 13 * 32);
    pal_rows(soma_am_obj_pal, 0, 1, 0x05000200u + 14 * 32);
    pal_rows(soma_am_icon_pal, 2, 1, 0x05000200u + ICON_PAL * 32);    /* the icons' row, as Aria's play keeps it */
    load_page(P_MAIN);
    AM.dispcnt = 0x1300;                    /* BG0, BG1, OBJ; 2D OBJ mapping (Aria's) */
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
    if (!AM.step) {
        open();
        AM.step = 1;
        sa_ResetFreeOam();
        return 0;
    }
    AM.frames++;
    /* Aria's repeated input (UpdateInput 0x080008B0): a new press repeats every held key at once and restarts the
     * timer at 32; then every 6 frames. */
    if (CHANGED) {
        W.rep = HELD;
        W.repT = 32;
    } else if (W.repT && !--W.repT) {
        W.rep = HELD;
        W.repT = 6;
    } else {
        W.rep = 0;
    }
    switch (W.phase) {
    case 4:                                 /* Aria's black frames while it loads: W.t V-blanks from v0 */
        if ((u8)(W.vbl - W.v0) >= W.t) {
            W.phase = 2;
            W.t = 0;
        }
        break;
    case 2:                                 /* fade in: 16, 13, ... 1, 0 */
        AM.bldy = AM.bldy > FADE ? (u8)(AM.bldy - FADE) : 0;
        if (!AM.bldy)
            W.phase = 0;
        break;
    case 1:                                 /* fade out to another page */
        AM.bldy = AM.bldy + FADE < 16 ? (u8)(AM.bldy + FADE) : 16;
        if (AM.bldy == 16) {
            W.v0 = W.vbl;
            load_page(W.next);
            W.phase = 4;
            W.t = 3;                        /* Aria's 2-4 loading frames between pages, the load's own included */
        }
        break;
    case 3:                                 /* close: fade out, then play */
        AM.bldy = AM.bldy + FADE < 16 ? (u8)(AM.bldy + FADE) : 16;
        if (AM.bldy == 16) {
            if (AM.changed && SH_RECVALID) {
                soma_hero_rec_commit();     /* his record, and the unit's weapon, red soul and abilities */
                sc_resolve();
                soma_hero_abilities();
            }
            AM.want = 0;
            AM.step = 0;
            leaving = 1;
            if ((W.swap & 3) == SWAP_CHOSEN)    /* R2 lane SW: the first in-game step after the pause hands over */
                soma_swap_leave();
            if ((W.swap & 3) == WARP_CHOSEN)    /* batch 14: the same, to the warp */
                soma_warp_leave();
        }
        break;
    default:
        if (SH_RECVALID || (AM.page == P_MAIN && (soma_swap_entry() || soma_warp_entry())))   /* R2 lane SW: SWAP
                                                                                                * (WARP) without his
                                                                                                * record too */
            input();
        else if (CHANGED & KEY_B) {
            W.phase = 3;
            W.t = 0;
        }
        break;
    }
    objs();
    sa_ResetFreeOam();
    return leaving;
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
