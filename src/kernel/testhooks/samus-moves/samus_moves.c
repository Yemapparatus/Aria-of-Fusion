/* TEST ONLY. Samus in Aria, the rest of her moves and her shots (copy of samus-proto; docs/design/port-samus-moves.md;
 * the base is docs/design/port-samus-proto.md).
 *
 * Added over samus-proto: CTL+0x1F flags: bit0 run Fusion's ProjectileUpdate and ProjectileDrawAll_* inside the swap;
 * bit1 (one-shot) load her beam and missile tiles (Fusion's own loaders, run with Aria's VRAM saved and restored
 * around them) into Aria OBJ tiles 0x340-0x37F and her beam palette into OBJ palette row 7. The narrowed window now
 * swaps 0x0000-0x0C00 whole (gSpriteData, particles, power bomb and projectiles travel with her: her projectile code
 * walks gSpriteData itself, so it must see her own, empty, table and not Aria's bytes).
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

extern void spro_SamusInit(void);
extern void spro_SamusUpdatePhysics(void);
extern void spro_SamusUpdateCollisionData(void);
extern void spro_SamusCallUpdateGraphics(void);
extern void spro_SamusDraw(void);
extern unsigned spro_aria_collision_at(int x, int y);
extern void spro_ProjectileUpdate(void);
extern int spro_aria_damage_enemy(u32 enemy, u32 attacker, const u16 *hit);   /* cvaos sub_0806E218 */
extern void spro_ProjectileDrawAll_False(void);
extern void spro_ProjectileDrawAll_True(void);
extern void spro_ProjectileLoadBeamGraphics(void);
extern void spro_ProjectileLoadMissileGraphics(void);     /* Aria: collision byte at room pixel (x, y) */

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
u32 sproto_clip(struct CollisionData *c)
{
    u16 row = CTL16(0x02);
    unsigned b;
    CTL16(0x12)++;
    if (CTL[1] & 0x20) {
        /* Rung 3b: Aria's own collision map. One Fusion sub-pixel = 1/4 px; Aria's cells are 8 px. Solid when the
         * cell has a top or is full (low bits 0-1), as in tools/spikes/samus-in-aria/collision_census.py; slope
         * shapes count as solid too (prototype). Aria's lookup also writes IWRAM 0x03003CBC (cvaos sub_08001800,
         * gUnk_03002CB0.unk_100C), which here lands in Samus's swapped-in IWRAM. */
        b = spro_aria_collision_at(c->tileX * 16 + (c->subPixelX >> 2), c->tileY * 16 + (c->subPixelY >> 2));
        CTL[0x1C] = (u8)b;
        return (b & 3) ? CLIP_SOLID : 0;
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
#define PROJ_TILE      0x340u           /* Aria OBJ tiles 0x340-0x37F: ASSUMED free, like 0x380+ */
#define PROJ_PAL       7u
#define PROJ_SAVE      0x0203D400u      /* 2 KiB + 32: Aria VRAM/palette saved around Fusion's loaders; ASSUMED free */
#define PROJ_PALBUF    0x0203DC40u      /* her beam palette row (32 bytes), re-written each frame */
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
    if (n > 32)
        n = 32;
    src = (volatile u16 *)SB(gOamData);
    shadow = (volatile u16 *)(ARIA_OAM + DRAW_OAM * 8);
    oam = (volatile u16 *)(0x07000000u + DRAW_OAM * 8);
    for (i = 0; i < n * 4; i += 4) {
        u16 t = src[i + 2] & 0x3FF, pal = src[i + 2] >> 12;
        u16 a2;
        /* Her body tiles 0-0x7F -> 0x380+; projectile tiles 0x80-0xBF -> PROJ_TILE+ (loaded by load_proj_gfx). */
        t = t < 0x80 ? (u16)(t + DRAW_TILE) : (u16)((t - 0x80 + PROJ_TILE) & 0x3FF);
        a2 = (u16)(t | (src[i + 2] & 0x0C00) | ((pal ? PROJ_PAL : DRAW_PAL) << 12));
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
    {0x0000, 0x0C00}, {0x0DE8, 0x1500}, {0x4D00, 0x4E00}, {0x5300, 0x5400},
};

/* Runs inside the swap. Fusion's loaders DMA to OBJ tiles 0x80-0xBF and OBJ palette row 2; those are Aria's, so they
 * are saved first, the loaded tiles and palette copied to PROJ_TILE and PROJ_PALBUF, and Aria's restored. */
static void load_proj_gfx(void)
{
    dma32(0x06010000u + 0x80 * 32, PROJ_SAVE, 0x800);
    dma32(0x05000200u + 2 * 32, PROJ_SAVE + 0x800, 32);
    spro_ProjectileLoadBeamGraphics();
    spro_ProjectileLoadMissileGraphics();
    dma32(0x06010000u + 0x80 * 32, 0x06010000u + PROJ_TILE * 32, 0x800);
    dma32(0x05000200u + 2 * 32, PROJ_PALBUF, 32);
    dma32(PROJ_SAVE, 0x06010000u + 0x80 * 32, 0x800);
    dma32(PROJ_SAVE + 0x800, 0x05000200u + 2 * 32, 32);
}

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
    F32(gClipdataCodePointer) = (u32)sproto_clip;      /* Thumb: bit 0 set by the compiler */
    F16(gSubGameMode1) = 2;                            /* SUB_GAME_MODE_PLAYING */
    F16(gPreventMovementTimer) = 0;
    spro_SamusInit();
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

/* Step 3 (CTL+0x1F bit2): her live projectiles against Aria's room entities (slots 0x1B-0x48, 0x84 bytes each from
 * 0x020004E4; diamondsoul aos-kb.md section 2). An entity counts when its update pointer is set and HP (+0x34) > 0. Its
 * box is ASSUMED: 16 px wide around its x (+0x42) and 32 px up from its y (+0x46), screen pixels + camera = room
 * pixels. On overlap, and when its white-flash counter (+0x2D) is 0, Aria's own DamageEnemy (vanilla 0x0806E218,
 * cvaos sub_0806E218: GetPlayerDamage(hit[2]), weakness/resistance, flash 8, HP -= damage, returns 1 when HP <= 0)
 * is called with Soma's entity as the attacker and a hit record {elements 0, 0, attack type CTL+0x26} at CTL+0x28; the
 * projectile is then removed. CTL+0x20 u16 hits so far, CTL+0x22 s16 HP after the last hit, CTL+0x24 u8 last
 * return, CTL+0x25 u8 last entity slot. Death handling (the caller's follow-up in Aria's hit pass) is not done. */
static void hit_aria_enemies(void)
{
    u32 i, e;
    volatile u16 *hit = (volatile u16 *)(0x0203B000u + 0x28);   /* CTL+0x28: the hit record */
    for (i = 0; i < 16; i++) {
        volatile u8 *pr = (volatile u8 *)(SAMUS_BUF + 0x960 + i * 0x20);
        int px, py;
        if (!(pr[0] & 1))
            continue;
        px = *(volatile u16 *)(pr + 0xA) / 4;
        py = *(volatile u16 *)(pr + 0x8) / 4;
        for (e = 0x1B; e <= 0x48; e++) {
            u32 ent = 0x020004E4u + e * 0x84;
            int ex, ey;
            if (!*(volatile u32 *)ent || *(volatile s16 *)(ent + 0x34) <= 0)
                continue;
            ex = *(volatile s16 *)(ent + 0x42) + CAM_X;
            ey = *(volatile s16 *)(ent + 0x46) + CAM_Y;
            if (px < ex - 8 || px > ex + 8 || py < ey - 32 || py > ey)
                continue;
            if (*(volatile u8 *)(ent + 0x2D))
                continue;
            hit[0] = 0; hit[1] = 0; hit[2] = CTL[0x26]; hit[3] = 0;
            CTL[0x24] = (u8)spro_aria_damage_enemy(ent, 0x020004E4u, (const u16 *)hit);
            CTL16(0x20)++;
            CTL16(0x22) = *(volatile u16 *)(ent + 0x34);
            CTL[0x25] = (u8)e;
            pr[0] = 0;
            break;
        }
    }
}

void sproto_aria_step(void)
{
    u16 ime, v0, v1, cost, keys, newk;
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
    if (CTL[1] & 1) {
        CTL[1] &= ~1;
        set_start_state();
    }
    F16(gButtonInput) = keys;
    F16(gChangedInput) = newk;
    CTL16(0x0C) = keys;
    CTL[0x16] = 1;
    spro_SamusUpdatePhysics();
    CTL[0x16] = 2;
    spro_SamusUpdateCollisionData();
    if (CTL[0x1F] & 2) {
        CTL[0x1F] &= ~2;
        load_proj_gfx();
    }
    F16(0x03001228u) = (u16)(CAM_X * 4);               /* gBg1XPosition: SamusDraw and ProjectileDraw subtract it */
    F16(0x0300122Au) = (u16)(CAM_Y * 4);               /* gBg1YPosition */
    if (CTL[1] & 4) {
        CTL[0x16] = 3;
        F8(gNextOamSlot) = 0;
        spro_SamusCallUpdateGraphics();
    }
    if (CTL[0x1F] & 1) {
        /* Fusion's order (mf src/in_game.c): graphics, ProjectileUpdate, draw-false, SamusDraw, draw-true. */
        CTL[0x16] = 5;
        spro_ProjectileUpdate();
        if (CTL[1] & 4)
            spro_ProjectileDrawAll_False();
    }
    if (CTL[1] & 4) {
        CTL[0x16] = 4;
        spro_SamusDraw();
        if (CTL[0x1F] & 1)
            spro_ProjectileDrawAll_True();
    }
    CTL[0x16] = 0;

    swap_out();
    REG_IME = ime;

    if (CTL[1] & 0x80) {
        /* Rung 4: Soma's entity follows her (screen position = her room position - camera), so Aria's camera,
         * which follows the player entity, follows her. */
        SOMA_X = (s16)(*(volatile u16 *)(SAMUS_BUF + 0x1244 + 0x16) / 4 - CAM_X);
        SOMA_Y = (s16)(*(volatile u16 *)(SAMUS_BUF + 0x1244 + 0x18) / 4 - CAM_Y);
    }
    if (CTL[0x1F] & 4)
        hit_aria_enemies();
    if (CTL[1] & 8) {
        draw_into_aria();
        dma32(PROJ_PALBUF, 0x020121DCu + PROJ_PAL * 32, 32);
        dma32(PROJ_PALBUF, 0x05000200u + PROJ_PAL * 32, 32);
    }

    v1 = REG_VCOUNT;
    cost = (u16)(v1 >= v0 ? v1 - v0 : v1 + 228 - v0);
    CTL16(0x08) = cost;
    if (cost > CTL16(0x0A))
        CTL16(0x0A) = cost;
    CTL32(0x04)++;
}

/* Called by nothing in the image: the test clears the buffers through the tracer instead. Kept so the fill helper
 * is not dead code if a later rung wants it. */
void sproto_clear_buffers(void)
{
    dma32_fill0(SAMUS_BUF, WIN_BYTES);
    dma32_fill0(ZERO_CLIP, 0x2200);
}
