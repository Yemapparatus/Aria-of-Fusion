/* TEST ONLY. samus-slopes: a copy of the samus-proto unit (docs/design/port-samus-proto.md) whose collision answers are
 * exact on Aria's 8 px cells (docs/design/port-samus-slopes.md). Two Fusion functions are replaced through
 * trampolines in patches.json, by the bridge of tools/spikes/samus-collision/aria_clip.c brought onto the target:
 *   ClipdataProcessForSamus(y, x)        -> sslp_clip_for_samus  (clip type and solid flag from Aria's cell)
 *   SamusCheckCollisionAtPosition(...)   -> sslp_check_collision_at (exact floor top, exact slope surface and x)
 * Aria's cells are read through Aria's own sub_08001A00 (vanilla 0x08001A00), which reads the collision tileset from
 * EWRAM 0x0200E0D0 (4 bytes after where it is decompressed) and ORs in the breakable-wall overlay; so the off-by-4 the
 * collision research found is handled by Aria's code itself.
 * Extra control: CTL+0x2A bit0 slope height under her centre instead of the probe edge; CTL+0x26 u16 scanlines of physics + collision last frame, CTL+0x28 their maximum; CTL+0x20 u16 log index (frames logged), CTL+0x22 u8 log on; CTL+0x24 u16 bridge calls last frame.
 * Log at LOG: 12 bytes a frame (u16 x sub-px, u16 y sub-px, u16 true floor px under her centre or 0xFFFF,
 * u8 pose, u8 Aria cell byte under her feet, u16 ceiling bottom face px over her centre or 0xFFFF, u16 0),
 * LOG_N entries (to 0x0203F200), then it stops. */

/* Original samus-proto header follows. The first Samus in Aria (architecture AD-12 option d; docs/design/port-samus-proto.md).
 *
 * Fusion's own Samus code is in the combined image at its vanilla address. Once a frame, from Aria's soft-reset
 * check, this unit swaps Fusion's IWRAM globals in, calls Fusion's Samus routines, and swaps Aria's IWRAM back:
 *
 *   IME = 0                                   (Aria's IRQ handler at 0x03003CD0 is inside the window)
 *   window -> ARIA_SAVE                       (Aria's bytes at Fusion's addresses)
 *   SAMUS_BUF -> window                       (Samus's IWRAM, as her last call left it)
 *   feed keys, call Fusion code
 *   window -> SAMUS_BUF, ARIA_SAVE -> window
 *   IME restored
 *
 * The window is IWRAM 0x03000000-0x0300562F: every Fusion IWRAM global in mf linker.ld below the music track data
 * end (gTrackData5 + 0x40). Aria's stacks (0x03007F00 down, IRQ 0x03007FA0) are above it and are not touched.
 *
 * Control block (EWRAM, written by the test through the tracer):
 *   CTL+0x00 u8  enable: 0 = do nothing; 1 = run
 *   CTL+0x01 u8  flags: bit0 call SamusInit next frame (and set the start state); bit1 steal Aria's keys (Soma sees
 *                none); bit2 draw (SamusCallUpdateGraphics + SamusDraw); bit3 copy her OAM into Aria's shadow OAM;
 *                bit4 keys from CTL+0x18 instead of Aria's
 *   CTL+0x02 u16 floor block row for the flat-floor collision stub (0 = no floor: everything is air)
 *   CTL+0x04 u32 frames run
 *   CTL+0x08 u16 last cost (scanlines, VCOUNT delta, wraps at 228)   CTL+0x0A u16 max cost
 *   CTL+0x0C u16 keys fed last (held)   CTL+0x0E u16 start x block   CTL+0x10 u16 start y block
 *   CTL+0x12 u16 number of collision queries last frame
 *   CTL+0x14 u8  oam entries copied last frame
 *   CTL+0x18 u16 test keys (KEYINPUT bits, 1 = pressed) when flags bit4 is set; CTL+0x1A u16 the previous ones
 *   CTL+0x1C u8  last Aria collision byte read (flags bit5)
 *   flags bit5: collision from Aria's map; bit6: start where Soma stands; bit7: Soma's entity follows her
 *   CTL+0x1E u8  0 = swap the whole window; 1 = swap only the narrowed ranges (narrow[] below)
 *   CTL+0x16 u8  breadcrumb: which Fusion call is running (1 physics, 2 collision, 3 graphics, 4 draw; 0 = none)
 * Samus's state is read straight from SAMUS_BUF (+ Fusion's IWRAM offset), e.g. gSamusData = SAMUS_BUF + 0x1244. */

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef signed short s16;

#define IWRAM_WIN      0x03000000u
#define WIN_BYTES      0x5630u
#define ARIA_SAVE      0x02030000u
#define SAMUS_BUF      0x02035800u
#define CTL            ((volatile u8 *)0x0203B000u)
#define CTL16(o)       (*(volatile u16 *)(0x0203B000u + (o)))
#define CTL32(o)       (*(volatile u32 *)(0x0203B000u + (o)))
#define ZERO_CLIP      0x0203B100u      /* 64 x 64 u16 clip blocks, all 0 (8 KiB) */
#define ZERO_TABLE     0x0203D200u      /* clip collision and behaviour tables, all 0 */
#define CLIP_W         64
#define CLIP_H         64

#define REG_VCOUNT     (*(volatile u16 *)0x04000006u)
#define REG_IME        (*(volatile u16 *)0x04000208u)
#define REG_DMA3SAD    (*(volatile u32 *)0x040000D4u)
#define REG_DMA3DAD    (*(volatile u32 *)0x040000D8u)
#define REG_DMA3CNT    (*(volatile u32 *)0x040000DCu)

/* Aria (cvaos / architecture 3.3): held and new keys, gEwramData + 0x14 / 0x16. */
#define ARIA_HELD      (*(volatile u16 *)0x02000014u)
#define ARIA_NEW       (*(volatile u16 *)0x02000016u)
#define ARIA_OAM       0x03000C58u      /* Aria shadow OAM (architecture 3.3) */

/* Fusion IWRAM (mf linker.ld), valid only while swapped in. */
#define F8(a)          (*(volatile u8 *)(a))
#define F16(a)         (*(volatile u16 *)(a))
#define F32(a)         (*(volatile u32 *)(a))
#define gBackgroundsData_pClip   0x0300009Cu  /* 0x84 + 3*8 */
#define gBackgroundsData_clipW   0x030000A0u
#define gBackgroundsData_clipH   0x030000A2u
#define gSubGameMode1            0x03000BE0u
#define gOamData                 0x03000DE8u
#define gButtonInput             0x030011E8u
#define gChangedInput            0x030011ECu
#define gNextOamSlot             0x030011EEu
#define gSamusData               0x03001244u
#define gPreventMovementTimer    0x03001348u
#define gTilemapAndClipPointers  0x03004DDCu
#define gClipdataCodePointer     0x03005318u

#define CLIP_SOLID     0x01000001u      /* CLIPDATA_TYPE_SOLID_FLAG | CLIPDATA_TYPE_SOLID */

extern void sslp_SamusInit(void);
extern void sslp_SamusUpdatePhysics(void);
extern void sslp_SamusUpdateCollisionData(void);
extern void sslp_SamusCallUpdateGraphics(void);
extern void sslp_SamusDraw(void);
extern unsigned sslp_aria_collision_at(int x, int y);     /* Aria: collision byte at room pixel (x, y) */

/* Aria player entity (slot 0) and camera (architecture 3.3; tools/emu_checks/aria_crossing.py). */
#define SOMA_X         (*(volatile s16 *)0x02000526u)   /* entity + 0x42: screen pixel x (integer part) */
#define SOMA_Y         (*(volatile s16 *)0x0200052Au)   /* entity + 0x46 */
#define CAM_X          (*(volatile u16 *)0x0200A09Au)
#define CAM_Y          (*(volatile u16 *)0x0200A09Eu)

struct CollisionData {
    u32 type; int subPixelX; int subPixelY; u32 unk_C; u16 unk_10; u16 unk_12; int actor; u16 tileX; u16 tileY;
};

static void dma32(u32 src, u32 dst, u32 bytes)
{
    REG_DMA3SAD = src;
    REG_DMA3DAD = dst;
    REG_DMA3CNT = (bytes >> 2) | 0x84000000u;   /* enable, 32-bit, immediate */
    (void)REG_DMA3CNT;
}

static void dma32_fill0(u32 dst, u32 bytes)
{
    static const u32 zero = 0;
    REG_DMA3SAD = (u32)&zero;
    REG_DMA3DAD = dst;
    REG_DMA3CNT = (bytes >> 2) | 0x85000000u;   /* enable, 32-bit, source fixed */
    (void)REG_DMA3CNT;
}

/* Fusion's clipdata "code" (normally ClipdataConvertToCollision copied to IWRAM, reached through
 * gClipdataCodePointer). Rung 3: a flat floor at block row CTL+2; everything else is air. */
u32 sslp_clip_for_samus(u16 ySub, u16 xSub);
u32 sslp_clip(struct CollisionData *c)
{
    u16 row = CTL16(0x02);
    unsigned b;
    CTL16(0x12)++;
    if (CTL[1] & 0x20) {
        /* Rung 3b: Aria's own collision map. One Fusion sub-pixel = 1/4 px; Aria's cells are 8 px. Solid when the
         * cell has a top or is full (low bits 0-1), as in tools/spikes/samus-in-aria/collision_census.py; slope
         * shapes count as solid too (prototype). Aria's lookup also writes IWRAM 0x03003CBC (cvaos sub_08001800,
         * gUnk_03002CB0.unk_100C), which here lands in Samus's swapped-in IWRAM. */
        b = sslp_aria_collision_at(c->tileX * 16 + (c->subPixelX >> 2), c->tileY * 16 + (c->subPixelY >> 2));
        CTL[0x1C] = (u8)b;
        return sslp_clip_for_samus((u16)(c->tileY * 64 + c->subPixelY), (u16)(c->tileX * 64 + c->subPixelX));
    }
    if (row && c->tileY >= row)
        return CLIP_SOLID;
    return 0;
}

/* Rung 5: what Fusion's TransferSamusGraphics (mf src/in_game.c) and its OAM copy would do, into Aria's machine:
 * her tiles go to OBJ tiles 0x380-0x3FF (rows 28-31, Aria's OBJ slots B and F; review-samus-in-aria C4) instead of
 * Fusion's 0-127, her palette (gSamusPalette) to OBJ palette row DRAW_PAL, and her OAM entries (Fusion gOamData,
 * tile + 0x380, palette DRAW_PAL) to Aria's shadow OAM from entry DRAW_OAM, and to OAM itself. */
#define DRAW_TILE      0x380u
#define DRAW_PAL       6u
#define DRAW_OAM       96u
#define SB(a)          (SAMUS_BUF + ((a) - IWRAM_WIN))
#define GFX            SB(0x0300129Cu)                  /* gSamusGraphicsInfo in her buffer */

static void gfx_part(u32 ptr_off, u32 len_off, u32 fusion_tile)
{
    u32 src = *(volatile u32 *)(GFX + ptr_off);
    u32 len = *(volatile u16 *)(GFX + len_off);
    if (src && len && len <= 0x400)
        dma32(src, 0x06010000u + (DRAW_TILE + fusion_tile) * 32, len);
}

static void draw_into_aria(void)
{
    u32 n, i, len;
    volatile u16 *src, *shadow, *oam;
    gfx_part(0x04, 0x08, 0);
    gfx_part(0x0C, 0x10, 32);
    gfx_part(0x14, 0x18, 20);
    gfx_part(0x1C, 0x20, 52);
    gfx_part(0x30, 0x34, 64);
    gfx_part(0x38, 0x3C, 96);
    len = *(volatile u16 *)SB(0x03004D88u);           /* gSamusPaletteLength (bytes) */
    if (len > 32)
        len = 32;
    if (len) {
        dma32(SB(0x03004D28u), 0x020121DCu + 0x200 * 0 + DRAW_PAL * 32, len & ~3u);
        dma32(SB(0x03004D28u), 0x05000200u + DRAW_PAL * 32, len & ~3u);
    }
    n = *(volatile u8 *)SB(gNextOamSlot);
    if (n > 24)
        n = 24;
    src = (volatile u16 *)SB(gOamData);
    shadow = (volatile u16 *)(ARIA_OAM + DRAW_OAM * 8);
    oam = (volatile u16 *)(0x07000000u + DRAW_OAM * 8);
    for (i = 0; i < n * 4; i += 4) {
        u16 a2 = (u16)((((src[i + 2] & 0x3FF) + DRAW_TILE) & 0x3FF) | (src[i + 2] & 0x0C00) | (DRAW_PAL << 12));
        shadow[i] = oam[i] = src[i];
        shadow[i + 1] = oam[i + 1] = src[i + 1];
        shadow[i + 2] = oam[i + 2] = a2;
    }
    CTL[0x14] = (u8)n;
}

/* The narrowed window (CTL+0x1E = 1): only these Fusion IWRAM ranges are swapped (offsets from 0x03000000).
 * Chosen from window_census.py (the bytes her code leaves non-zero) widened to the whole globals around them
 * (mf linker.ld): misc and gBackgroundsData; projectiles to gSubGameMode1; OAM, input, Samus block, button
 * assignments; palette, gNotPressingUp and gTilemapAndClipPointers; gClipdataCodePointer. */
static const u16 narrow[][2] = {
    {0x0000, 0x0100}, {0x0960, 0x0C00}, {0x0DE8, 0x1500}, {0x4D00, 0x4E00}, {0x5300, 0x5400},
};

static void swap_in(void)
{
    u32 i;
    if (!CTL[0x1E]) {
        dma32(IWRAM_WIN, ARIA_SAVE, WIN_BYTES);
        dma32(SAMUS_BUF, IWRAM_WIN, WIN_BYTES);
        return;
    }
    for (i = 0; i < sizeof narrow / sizeof narrow[0]; i++) {
        dma32(IWRAM_WIN + narrow[i][0], ARIA_SAVE + narrow[i][0], narrow[i][1] - narrow[i][0]);
        dma32(SAMUS_BUF + narrow[i][0], IWRAM_WIN + narrow[i][0], narrow[i][1] - narrow[i][0]);
    }
}

static void swap_out(void)
{
    u32 i;
    if (!CTL[0x1E]) {
        dma32(IWRAM_WIN, SAMUS_BUF, WIN_BYTES);
        dma32(ARIA_SAVE, IWRAM_WIN, WIN_BYTES);
        return;
    }
    for (i = 0; i < sizeof narrow / sizeof narrow[0]; i++) {
        dma32(IWRAM_WIN + narrow[i][0], SAMUS_BUF + narrow[i][0], narrow[i][1] - narrow[i][0]);
        dma32(ARIA_SAVE + narrow[i][0], IWRAM_WIN + narrow[i][0], narrow[i][1] - narrow[i][0]);
    }
}

static void set_start_state(void)
{
    /* Background and clip pointers her collision code reads: an empty 32 x 32 block room. */
    F32(gBackgroundsData_pClip) = ZERO_CLIP;
    F16(gBackgroundsData_clipW) = CLIP_W;
    F16(gBackgroundsData_clipH) = CLIP_H;
    F32(gTilemapAndClipPointers + 0) = ZERO_CLIP;
    F32(gTilemapAndClipPointers + 4) = ZERO_TABLE;
    F32(gTilemapAndClipPointers + 8) = ZERO_TABLE;
    F32(gClipdataCodePointer) = (u32)sslp_clip;      /* Thumb: bit 0 set by the compiler */
    F16(gSubGameMode1) = 2;                            /* SUB_GAME_MODE_PLAYING */
    F16(gPreventMovementTimer) = 0;
    sslp_SamusInit();
    /* gSamusData: pose standing, facing right, on the floor. Positions in sub-pixels (64 per 16 px block). */
    F8(gSamusData + 1) = 0;                            /* pose = SPOSE_STANDING */
    F16(gSamusData + 0x12) = 0x10;                     /* direction = KEY_RIGHT */
    if (CTL[1] & 0x40) {
        /* Where Soma stands, 8 px higher; she falls onto whatever is below. Sub-pixels = 4 x pixels. */
        F16(gSamusData + 0x16) = (u16)((SOMA_X + CAM_X) * 4);
        F16(gSamusData + 0x18) = (u16)((SOMA_Y + CAM_Y - 8) * 4);
    } else {
        F16(gSamusData + 0x16) = (u16)(CTL16(0x0E) * 64 + 32);
        F16(gSamusData + 0x18) = (u16)(CTL16(0x10) * 64 - 1);
    }
}


/* ---- The bridge (tools/spikes/samus-collision/aria_clip.c, GPL-3.0-or-later, our own code), on the target ---- */
#define LOG            0x0203D400u
#define LOG_N          640u
#define ARIA_TOP       0x01
#define ARIA_BOTTOM    0x02
#define ARIA_FLIP_EFF  0x04
#define ARIA_SLOPE_MASK 0xC0
#define ARIA_FULL16    0xFF
#define FCLIP_AIR 0
#define FCLIP_SOLID 1
#define FCLIP_LEFT_STEEP 2
#define FCLIP_RIGHT_STEEP 3
#define FCLIP_LEFT_UPPER_SLIGHT 4
#define FCLIP_LEFT_LOWER_SLIGHT 5
#define FCLIP_RIGHT_LOWER_SLIGHT 6
#define FCLIP_RIGHT_UPPER_SLIGHT 7
#define FCLIP_PASS_THROUGH_BOTTOM 12
#define FCLIP_SOLID_FLAG (1u << 24)
#define FSLOPE_NONE 0
#define FSLOPE_STEEP 1
#define FSLOPE_SLIGHT 2
#define FKEY_RIGHT (1 << 4)
#define FKEY_LEFT (1 << 5)

static unsigned cell(int x, int y) { return sslp_aria_collision_at(x, y) & 0xFF; }
static int is_slope(unsigned b) { return (b & ARIA_SLOPE_MASK) != 0; }

static int slope_off(unsigned b, int x)
{
    int base = (b & 0x30) >> 3, xx;
    if (!is_slope(b))
        return base;
    xx = (b & ARIA_FLIP_EFF) ? (7 - (x & 7)) : (x & 7);
    return base + (xx >> ((b >> 6) - 1));
}

static int floor_solid_px(int x, int y)
{
    unsigned b = cell(x, y);
    if (!(b & ARIA_TOP))
        return 0;
    if (b == ARIA_FULL16 || !is_slope(b) || (b & ARIA_BOTTOM))
        return 1;
    return (y & 7) >= slope_off(b, x);
}

static u32 fusion_slope_type(unsigned b)
{
    int upper = ((b & 0x30) >> 3) < 4 || (b >> 6) == 1;
    if ((b >> 6) == 1)
        return (b & ARIA_FLIP_EFF) ? FCLIP_RIGHT_STEEP : FCLIP_LEFT_STEEP;
    if (b & ARIA_FLIP_EFF)
        return upper ? FCLIP_RIGHT_UPPER_SLIGHT : FCLIP_RIGHT_LOWER_SLIGHT;
    return upper ? FCLIP_LEFT_UPPER_SLIGHT : FCLIP_LEFT_LOWER_SLIGHT;
}

static u32 clip_at(int x, int y)
{
    unsigned b = cell(x, y);
    if (b == ARIA_FULL16)
        return FCLIP_SOLID | FCLIP_SOLID_FLAG;
    if (is_slope(b)) {
        if (b & ARIA_BOTTOM)
            return FCLIP_SOLID | ((y & 7) <= slope_off(b, x) ? FCLIP_SOLID_FLAG : 0);
        if (b & ARIA_TOP)
            return fusion_slope_type(b) | ((y & 7) >= slope_off(b, x) ? FCLIP_SOLID_FLAG : 0);
        return FCLIP_AIR;
    }
    if (b & ARIA_BOTTOM)
        return FCLIP_SOLID | FCLIP_SOLID_FLAG;
    if (b & ARIA_TOP)
        return FCLIP_PASS_THROUGH_BOTTOM;
    return FCLIP_AIR;
}

/* Replaces ClipdataProcessForSamus (Fusion 0x08068B1C). No room bounds: Aria's lookup clamps to the layer. */
u32 sslp_clip_for_samus(u16 ySub, u16 xSub)
{
    CTL16(0x24)++;
    return clip_at(xSub >> 2, ySub >> 2);
}

/* Replaces SamusCheckCollisionAtPosition (Fusion 0x0800A4E0): same contract, exact on Aria's cells. */
u32 sslp_check_collision_at(u16 xSub, u16 ySub, u16 *pNextX, u16 *pNextY, u16 *pKind)
{
    int x = xSub >> 2, y = ySub >> 2;
    unsigned b = cell(x, y);
    u32 clip = clip_at(x, y);
    u32 result = FSLOPE_NONE;

    CTL16(0x24)++;
    *pKind = (clip & FCLIP_SOLID_FLAG) ? FCLIP_SOLID : FCLIP_AIR;
    if ((clip & 0xFF) == FCLIP_PASS_THROUGH_BOTTOM)
        *pKind = 16; /* COLLISION_PASS_THROUGH_BOTTOM */

    if (is_slope(b) && (b & ARIA_TOP) && !(b & ARIA_BOTTOM)) {
        int base = (b & 0x30) >> 3, shift = (b >> 6) - 1, xi;
        *pNextY = (u16)(((y & ~7) + slope_off(b, x)) * 4);
        xi = ((y & 7) - base) << shift;
        xi = xi < 0 ? 0 : (xi > 7 ? 7 : xi);
        if (b & ARIA_FLIP_EFF)
            xi = 7 - xi;
        *pNextX = (u16)(((x & ~7) + xi) * 4);
        result = ((b >> 6) == 1 ? FSLOPE_STEEP : FSLOPE_SLIGHT) | ((b & ARIA_FLIP_EFF) ? FKEY_RIGHT : FKEY_LEFT);
        if (CTL[0x2A] & 1) {
            /* Option (CTL+0x2A bit0): Fusion probes slopes at a foot edge (x +-30 sub-px, mf sSamusCollisionOffsets),
             * so she stands at the edge's height, up to 7.5 px off the surface under her centre on a 1:1 slope.
             * Answer the surface under her centre instead when the probe is within her half-width of it. */
            int cx = F16(gSamusData + 0x16), d = (int)xSub - cx, k;
            if (d >= -32 && d <= 32) {
                cx >>= 2;
                for (k = -10; k <= 10; k++)
                    if (floor_solid_px(cx, y + k)) {
                        *pNextY = (u16)((y + k) * 4);
                        break;
                    }
            }
        }
    } else {
        /* exact top of the floor-solid run holding the point, but never above the top of Fusion's 16 px block
         * that holds it (Fusion's own answer is that block top; walking further lets her climb walls: measured,
         * 480 px up a wall in castle corridor 00-00 with a 64 px limit). Whole flat cells are skipped in one step. */
        int top = y, lim = y & ~15;
        while (top > lim && floor_solid_px(x, top - 1)) {
            unsigned c = cell(x, top - 1);
            if (!is_slope(c) || (c & ARIA_BOTTOM))
                top = (top - 1) & ~7;
            else
                top--;
        }
        if (!floor_solid_px(x, y)) {
            /* An air point. Fusion answers the top of its 16 px block, and callers that probed 16 px above a solid
             * point add 16 px back to get the solid block's top (mf samus.c: nextY + BLOCK_SIZE - ONE_SUB_PIXEL).
             * Answer (the exact floor top within 16 px below) - 16 px, so that sum is the exact step top (measured:
             * without this she walked into a 13 px step in bound-00-07 and stood inside it). */
            int d = 1, found = 0;
            while (d <= 16) {
                if (!(cell(x, y + d) & ARIA_TOP)) {
                    d += 8 - ((y + d) & 7);            /* a cell with no top: skip to the next cell */
                    continue;
                }
                if (floor_solid_px(x, y + d)) {
                    top = y + d - 16;
                    found = 1;
                    break;
                }
                d++;
            }
            if (!found)
                top = y & ~15;
        }
        *pNextY = (u16)(top * 4);
        *pNextX = (u16)((x & ~7) * 4);
    }
    return result;
}

/* Measurement (runs while her IWRAM is swapped in, so gSamusData is live): the true floor (first floor-solid pixel) under her centre, scanning from 12 px above her feet. */
static void log_frame(void)
{
    u16 n = CTL16(0x20);
    volatile u16 *e;
    int x, y, d, f = 0xFFFF;
    if (!CTL[0x22] || n >= LOG_N)
        return;
    x = *(volatile u16 *)(gSamusData + 0x16) >> 2;
    y = *(volatile u16 *)(gSamusData + 0x18) >> 2;
    for (d = -12; d <= 40; d++)
        if (floor_solid_px(x, y + d)) {
            f = y + d;
            break;
        }
    e = (volatile u16 *)(LOG + n * 12u);
    /* ceiling: the lowest ceiling-solid pixel at most 4 px below her head top (feet - 31 px) and up to 40 px above */
    e[4] = 0xFFFF;
    e[5] = 0;
    for (d = -4; d <= 40; d++) {
        unsigned cb = cell(x, y - 31 - d);
        if ((cb & ARIA_BOTTOM) && (!is_slope(cb) || ((y - 31 - d) & 7) <= slope_off(cb, x))) {
            e[4] = (u16)(y - 31 - d);
            break;
        }
    }
    e[0] = *(volatile u16 *)(gSamusData + 0x16);
    e[1] = *(volatile u16 *)(gSamusData + 0x18);
    e[2] = (u16)f;
    e[3] = (u16)(*(volatile u8 *)(gSamusData + 1) | (cell(x, y + 1) << 8));
    CTL16(0x20) = n + 1;
}

void sslp_aria_step(void)
{
    u16 ime, v0, v1, cost, keys, newk, c0, c1;
    u32 n;

    if (CTL[0] != 1)
        return;
    v0 = REG_VCOUNT;
    keys = ARIA_HELD;
    newk = ARIA_NEW;
    if (CTL[1] & 0x10) {
        /* Keys from the test (CTL+0x18), so Soma (who reads the real keys) stays put: new = held and not before. */
        keys = CTL16(0x18);
        newk = keys & ~CTL16(0x1A);
        CTL16(0x1A) = keys;
    }
    if (CTL[1] & 2) {
        ARIA_HELD = 0;
        ARIA_NEW = 0;
    }

    ime = REG_IME;
    REG_IME = 0;
    swap_in();

    CTL16(0x12) = 0;
    CTL16(0x24) = 0;
    if (CTL[1] & 1) {
        CTL[1] &= ~1;
        set_start_state();
    }
    F16(gButtonInput) = keys;
    F16(gChangedInput) = newk;
    CTL16(0x0C) = keys;
    CTL[0x16] = 1;
    c0 = REG_VCOUNT;
    sslp_SamusUpdatePhysics();
    CTL[0x16] = 2;
    sslp_SamusUpdateCollisionData();
    c1 = REG_VCOUNT;
    /* CTL+0x26: scanlines of her physics + collision (where every bridge call happens); CTL+0x28: the maximum */
    CTL16(0x26) = (u16)(c1 >= c0 ? c1 - c0 : c1 + 228 - c0);
    if (CTL16(0x26) > CTL16(0x28))
        CTL16(0x28) = CTL16(0x26);
    if (CTL[1] & 4) {
        CTL[0x16] = 3;
        F8(gNextOamSlot) = 0;
        F16(0x03001228u) = (u16)(CAM_X * 4);           /* gBg1XPosition: SamusDraw subtracts it */
        F16(0x0300122Au) = (u16)(CAM_Y * 4);           /* gBg1YPosition */
        sslp_SamusCallUpdateGraphics();
        CTL[0x16] = 4;
        sslp_SamusDraw();
    }
    CTL[0x16] = 0;

    log_frame();
    swap_out();
    REG_IME = ime;

    if (CTL[1] & 0x80) {
        /* Rung 4: Soma's entity follows her (screen position = her room position - camera), so Aria's camera,
         * which follows the player entity, follows her. */
        SOMA_X = (s16)(*(volatile u16 *)(SAMUS_BUF + 0x1244 + 0x16) / 4 - CAM_X);
        SOMA_Y = (s16)(*(volatile u16 *)(SAMUS_BUF + 0x1244 + 0x18) / 4 - CAM_Y);
    }
    if (CTL[1] & 8)
        draw_into_aria();

    v1 = REG_VCOUNT;
    cost = (u16)(v1 >= v0 ? v1 - v0 : v1 + 228 - v0);
    CTL16(0x08) = cost;
    if (cost > CTL16(0x0A))
        CTL16(0x0A) = cost;
    CTL32(0x04)++;
}

/* Called by nothing in the image: the test clears the buffers through the tracer instead. Kept so the fill helper
 * is not dead code if a later rung wants it. */
void sslp_clear_buffers(void)
{
    dma32_fill0(SAMUS_BUF, WIN_BYTES);
    dma32_fill0(ZERO_CLIP, 0x2200);
}
