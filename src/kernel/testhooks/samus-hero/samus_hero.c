/* TEST ONLY. Samus as THE player in Aria (docs/design/port-samus-hero.md). Built from samus-proto (Fusion's own Samus
 * code with a narrowed IWRAM swap) and samus-dummy (a third hero through three-entry create and update tables).
 *
 * The first player create (entry 0 of our create table) sets the hero byte 0x02013266 to 2 and runs Soma's create for
 * the default fields of slot 0 (sprite, hitbox, flags); slot 0's update is then shero_update, and Soma's update never
 * runs. shero_update, once a frame, from Aria's entity pass:
 *   - reads slot 0's room position; if the engine moved slot 0 since our last write (a door, a room load), Samus is
 *     put there;
 *   - swaps Fusion's IWRAM ranges in (IME 0), feeds Aria's keys, runs SamusUpdatePhysics, SamusUpdateCollisionData
 *     (clipdata answered from Aria's collision map), SamusCallUpdateGraphics and SamusDraw, swaps back;
 *   - writes her position to slot 0 (+0x40/+0x44 screen 16.16, +0x48/+0x4C velocity), scrolls the camera to her,
 *     moves the entities by the scroll, streams the room, runs Aria's animation step and publishes the hurtbox
 *     (IWRAM 0x03001A50), and hides Soma's sprite (+0x58 |= 0x20).
 * The SoftResetCheck hook (shero_aria_draw) then copies her OAM from her buffer into Aria's OAM, but only on frames
 * where the update ran (so not over the pause menu).
 *
 * Control block CTL (EWRAM 0x0203B000):
 *   +0x00 u8 enable (0 = Samus's update only keeps slot 0 still); the unit sets it to 1 at create
 *   +0x01 u8 flags: bit0 init next update; bit4 keys from +0x18 (test) instead of Aria's
 *   +0x04 u32 updates run   +0x08 u16 cost (scanlines)   +0x0A max cost   +0x0C keys fed
 *   +0x10 u32 resyncs (the engine moved slot 0)   +0x14 u8 oam entries   +0x15 u8 updates since the last draw
 *   +0x16 u8 breadcrumb   +0x18 u16 test keys  +0x1A previous   +0x20 s16 last room x written  +0x22 last room y
 *   +0x28 u32 creates   +0x2C u32 updates skipped (not in play)   +0x34 u16 HP last update   +0x38 u32 hurt poses
 *   +0x3C u32 zero word (DMA fill source) */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef signed short s16;
typedef int s32;
typedef void (*entity_fn)(u8 *e);

#define IWRAM_WIN      0x03000000u
#define ARIA_SAVE      0x02030000u
#define SAMUS_BUF      0x02035800u
#define CTL            ((volatile u8 *)0x0203B000u)
#define CTL16(o)       (*(volatile u16 *)(0x0203B000u + (o)))
#define CTLS16(o)      (*(volatile s16 *)(0x0203B000u + (o)))
#define CTL32(o)       (*(volatile u32 *)(0x0203B000u + (o)))
#define ZERO_CLIP      0x0203B100u
#define ZERO_TABLE     0x0203D200u

#define REG_VCOUNT     (*(volatile u16 *)0x04000006u)
#define REG_IME        (*(volatile u16 *)0x04000208u)
#define REG_DMA3SAD    (*(volatile u32 *)0x040000D4u)
#define REG_DMA3DAD    (*(volatile u32 *)0x040000D8u)
#define REG_DMA3CNT    (*(volatile u32 *)0x040000DCu)

#define ARIA_HELD      (*(volatile u16 *)0x02000014u)
#define ARIA_NEW       (*(volatile u16 *)0x02000016u)
#define ARIA_OAM       0x03000C58u
#define CAM_X          (*(volatile u16 *)0x0200A09Au)
#define CAM_Y          (*(volatile u16 *)0x0200A09Eu)
#define PLAYER         ((u8 *)0x020004E4u)

#define F8(a)          (*(volatile u8 *)(a))
#define F16(a)         (*(volatile u16 *)(a))
#define F32(a)         (*(volatile u32 *)(a))
#define E32(e, o)      (*(volatile s32 *)((e) + (o)))
#define gBackgroundsData_pClip   0x0300009Cu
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
#define CLIP_SOLID     0x01000001u

#define SB(a)          (SAMUS_BUF + ((a) - IWRAM_WIN))
#define S_X            (*(volatile u16 *)SB(gSamusData + 0x16))
#define S_Y            (*(volatile u16 *)SB(gSamusData + 0x18))
#define S_DIR          (*(volatile u16 *)SB(gSamusData + 0x12))
/* Samus's feet (sub-pixel y / 4) sit 1 px above the floor; slot 0's y sits 3 px above it (samus-dummy FEET). */
#define Y_OFF          2
/* Her x is Aria's room x + X_OFF (4 Fusion blocks): Fusion's own code kept her 7 px from the room's left edge
 * (measured at 03-21's left door), so the room is shifted right in her coordinates. */
#define X_OFF          64

extern void shero_SamusInit(void);
extern void shero_SamusUpdatePhysics(void);
extern void shero_SamusUpdateCollisionData(void);
extern void shero_SamusCallUpdateGraphics(void);
extern void shero_SamusDraw(void);
extern void shero_SamusSetPose(u32 pose);
#define ARIA_HP        (*(volatile u16 *)0x0201327Au)
#define SPOSE_HURT_REQUEST 0xFA
extern unsigned shero_aria_collision_at(int x, int y);
extern entity_fn const shero_create_orig[2];
extern void shero_soma_update(u8 *e);
extern void shero_julius_update(u8 *e);
extern s16 shero_room_x(u8 *e);
extern s16 shero_room_y(u8 *e);
extern void shero_bg_scroll(s32 bg, s32 dx, s32 dy);
extern void shero_entities_scroll(s32 bg);
extern void shero_room_stream(void);
extern void shero_animate(u8 *e);
extern void shero_player_hurtbox(void);
extern volatile u8 shero_hero;

struct CollisionData {
    u32 type; int subPixelX; int subPixelY; u32 unk_C; u16 unk_10; u16 unk_12; int actor; u16 tileX; u16 tileY;
};

static void create0(u8 *e);
static void create1(u8 *e);
static void hero_create(u8 *e);
void shero_update(u8 *e);

entity_fn const shero_create_table[3] = {create0, create1, hero_create};
entity_fn const shero_update_table[3] = {shero_soma_update, shero_julius_update, shero_update};

static void dma32(u32 src, u32 dst, u32 bytes)
{
    REG_DMA3SAD = src;
    REG_DMA3DAD = dst;
    REG_DMA3CNT = (bytes >> 2) | 0x84000000u;
    (void)REG_DMA3CNT;
}

static void dma32_fill0(u32 dst, u32 bytes)
{
    /* Source: a zero word in the control block (a static const here read as 0xFFFF words: measured). */
    CTL32(0x3C) = 0;
    REG_DMA3SAD = 0x0203B03Cu;
    REG_DMA3DAD = dst;
    REG_DMA3CNT = (bytes >> 2) | 0x85000000u;
    (void)REG_DMA3CNT;
}

/* As samus-proto rung 3b: Fusion's clipdata queries answered from Aria's collision map (low bits 0-1 = solid). */
u32 shero_clip(struct CollisionData *c)
{
    int x = c->tileX * 16 + (c->subPixelX >> 2), y = c->tileY * 16 + (c->subPixelY >> 2);
    unsigned b;
    /* Left of the room's first column is air (Aria's lookup clamps to the room, which kept her 7 px from the left
     * door of 03-21: measured). Fusion's tile x of a negative position wraps to a large unsigned value. */
    x -= X_OFF;
    if (x < 0)
        return 0;
    b = shero_aria_collision_at(x, y);
    return (b & 3) ? CLIP_SOLID : 0;
}

/* The narrowed IWRAM window of samus-proto (CTL+0x1E = 1 there), about 3 KiB. */
static const u16 narrow[][2] = {
    {0x0000, 0x0100}, {0x0960, 0x0C00}, {0x0DE8, 0x1500}, {0x4D00, 0x4E00}, {0x5300, 0x5400},
};

static void swap(int in)
{
    u32 i, a, n;
    for (i = 0; i < sizeof narrow / sizeof narrow[0]; i++) {
        a = narrow[i][0];
        n = narrow[i][1] - a;
        if (in) {
            dma32(IWRAM_WIN + a, ARIA_SAVE + a, n);
            dma32(SAMUS_BUF + a, IWRAM_WIN + a, n);
        } else {
            dma32(IWRAM_WIN + a, SAMUS_BUF + a, n);
            dma32(ARIA_SAVE + a, IWRAM_WIN + a, n);
        }
    }
}

static void create0(u8 *e)
{
    shero_hero = 2;
    *(entity_fn *)e = (entity_fn)shero_update;
    hero_create(e);
}

static void create1(u8 *e)
{
    shero_create_orig[1](e);
}

static void hero_create(u8 *e)
{
    entity_fn upd = *(entity_fn *)e;
    shero_create_orig[0](e);   /* Soma's defaults (entry 0 may be the Aria unit's arrival wrapper) */
    *(entity_fn *)e = upd;
    E32(e, 0x48) = 0;
    E32(e, 0x4C) = 0;
    CTL32(0x28)++;
    CTL[0] = 1;
    CTL[1] |= 1;
}

void shero_update(u8 *e)
{
    u16 ime, v0, v1, cost, keys, newk;
    s32 rx, ry, nx, ny, sx, sy, ox, oy;

    if (CTL[0] != 1)
        return;
    /* Only in play (Aria's menu/state byte 0x02000064 == 1): not during the arrival's room load. */
    if (*(volatile u8 *)0x02000064u != 1) {
        CTL32(0x2C)++;
        return;
    }
    v0 = REG_VCOUNT;
    keys = ARIA_HELD;
    newk = ARIA_NEW;
    if (CTL[1] & 0x10) {
        keys = CTL16(0x18);
        newk = keys & ~CTL16(0x1A);
        CTL16(0x1A) = keys;
    }
    rx = shero_room_x(e);
    ry = shero_room_y(e);

    if (CTL[1] & 1) {
        /* Her buffers are cleared here, in play, not at create: the arrival's room load uses this EWRAM as scratch
         * (measured: her buffer held 0xFFFF words after the create of a cold-boot arrival). */
        dma32_fill0(SAMUS_BUF, 0x5630);
        dma32_fill0(ZERO_CLIP, 0x2200);
    }
    ime = REG_IME;
    REG_IME = 0;
    swap(1);
    if (CTL[1] & 1) {
        CTL[1] &= ~1;
        F32(gBackgroundsData_pClip) = ZERO_CLIP;
        F16(gBackgroundsData_clipW) = 64;
        F16(gBackgroundsData_clipH) = 64;
        F32(gTilemapAndClipPointers + 0) = ZERO_CLIP;
        F32(gTilemapAndClipPointers + 4) = ZERO_TABLE;
        F32(gTilemapAndClipPointers + 8) = ZERO_TABLE;
        F32(gClipdataCodePointer) = (u32)shero_clip;
        F16(gSubGameMode1) = 2;
        F16(gPreventMovementTimer) = 0;
        shero_SamusInit();
        F8(gSamusData + 1) = 0;
        F16(gSamusData + 0x12) = (PLAYER[0x58] & 0x40) ? 0x20 : 0x10;
        CTLS16(0x20) = (s16)(rx + 100);   /* force the resync below */
    }
    if (rx != CTLS16(0x20) || ry != CTLS16(0x22)) {
        /* The engine moved slot 0 (door, room load, or the first frame): Samus goes where slot 0 is. */
        F16(gSamusData + 0x16) = (u16)((rx + X_OFF) * 4);
        F16(gSamusData + 0x18) = (u16)((ry + Y_OFF) * 4);
        CTL32(0x10)++;
    }
    ox = (F16(gSamusData + 0x16) >> 2) - X_OFF;
    oy = F16(gSamusData + 0x18) >> 2;
    F16(gButtonInput) = keys;
    F16(gChangedInput) = newk;
    CTL16(0x0C) = keys;
    /* Rung 3, HP-word proxy: her energy is Aria's HP word (0x0201327A), which Aria's enemy hit code lowers against the
     * hurtbox we publish. A drop since the last update gives her Fusion's own hurt pose (knockback, and the
     * invincibility timer Fusion's hurt pose sets). */
    if (ARIA_HP < CTL16(0x34)) {
        shero_SamusSetPose(SPOSE_HURT_REQUEST);
        CTL32(0x38)++;
    }
    CTL16(0x34) = ARIA_HP;
    CTL[0x16] = 1;
    shero_SamusUpdatePhysics();
    CTL[0x16] = 2;
    shero_SamusUpdateCollisionData();
    nx = (F16(gSamusData + 0x16) >> 2) - X_OFF;
    ny = (F16(gSamusData + 0x18) >> 2) - Y_OFF;
    CTL[0x16] = 0;
    swap(0);
    REG_IME = ime;

    /* Slot 0 follows her; the camera follows slot 0 as Soma's update would scroll it (samus-dummy). */
    sx = nx - CAM_X;
    sy = ny - CAM_Y;
    E32(e, 0x40) = sx << 16;
    E32(e, 0x44) = sy << 16;
    E32(e, 0x48) = (nx - ox) << 16;
    E32(e, 0x4C) = (ny - oy + Y_OFF) << 16;
    if (S_DIR & 0x20)
        e[0x58] |= 0x40;
    else
        e[0x58] &= ~0x40;
    shero_bg_scroll(1, (sx - 120) << 16, (sy - 112) << 16);
    shero_entities_scroll(1);
    shero_room_stream();
    shero_animate(e);
    shero_player_hurtbox();
    e[0x58] |= 0x20;                                   /* Soma's sprite not drawn */
    CTLS16(0x20) = (s16)shero_room_x(e);
    CTLS16(0x22) = (s16)shero_room_y(e);

    /* Her OAM, built against the camera after this frame's scroll. */
    ime = REG_IME;
    REG_IME = 0;
    swap(1);
    CTL[0x16] = 3;
    F8(gNextOamSlot) = 0;
    F16(0x03001228u) = (u16)((CAM_X + X_OFF) * 4);
    F16(0x0300122Au) = (u16)(CAM_Y * 4);
    shero_SamusCallUpdateGraphics();
    CTL[0x16] = 4;
    shero_SamusDraw();
    CTL[0x16] = 0;
    swap(0);
    REG_IME = ime;
    CTL[0x15]++;

    v1 = REG_VCOUNT;
    cost = (u16)(v1 >= v0 ? v1 - v0 : v1 + 228 - v0);
    CTL16(0x08) = cost;
    if (cost > CTL16(0x0A))
        CTL16(0x0A) = cost;
    CTL32(0x04)++;
}

/* As samus-proto draw_into_aria: her tiles to OBJ tile 0x380 + n, palette to OBJ row 6, OAM in the last entries. */
#define DRAW_TILE      0x380u
#define DRAW_PAL       6u
#define GFX            SB(0x0300129Cu)

static void gfx_part(u32 ptr_off, u32 len_off, u32 fusion_tile)
{
    u32 src = *(volatile u32 *)(GFX + ptr_off);
    u32 len = *(volatile u16 *)(GFX + len_off);
    if (src && len && len <= 0x400)
        dma32(src, 0x06010000u + (DRAW_TILE + fusion_tile) * 32, len);
}

void shero_aria_draw(void)
{
    u32 n, i, len;
    volatile u16 *src, *shadow, *oam;
    if (CTL[0] != 1 || shero_hero != 2 || CTL[0x15] == 0)
        return;
    CTL[0x15] = 0;
    PLAYER[0x58] |= 0x20;
    /* As samus-gfx: claim Aria's OBJ slot B (tiles 0x380, slot table 0x02012FF0 + 0xB * 8) when it is free, so
     * enemies loaded later do not stream their tiles over hers. */
    if (*(volatile u8 *)(0x02012FF0u + 0xB * 8) == 0) {
        *(volatile u8 *)(0x02012FF0u + 0xB * 8) = 1;
        *(volatile u8 *)(0x02012FF0u + 0xB * 8 + 1) = 1;
        *(volatile u8 *)(0x02012FF0u + 0xB * 8 + 2) = 1;
    }
    gfx_part(0x04, 0x08, 0);
    gfx_part(0x0C, 0x10, 32);
    gfx_part(0x14, 0x18, 20);
    gfx_part(0x1C, 0x20, 52);
    gfx_part(0x30, 0x34, 64);
    gfx_part(0x38, 0x3C, 96);
    len = *(volatile u16 *)SB(0x03004D88u);
    if (len > 32)
        len = 32;
    if (len) {
        dma32(SB(0x03004D28u), 0x020121DCu + DRAW_PAL * 32, len & ~3u);
        dma32(SB(0x03004D28u), 0x05000200u + DRAW_PAL * 32, len & ~3u);
    }
    n = *(volatile u8 *)SB(gNextOamSlot);
    if (n > 24)
        n = 24;
    src = (volatile u16 *)SB(gOamData);
    /* The last n entries (128 - n .. 127): Aria fills OAM from entry 0, so the top end is the last it reaches. */
    shadow = (volatile u16 *)(ARIA_OAM + (128 - n) * 8);
    oam = (volatile u16 *)(0x07000000u + (128 - n) * 8);
    for (i = 0; i < n * 4; i += 4) {
        u16 a2 = (u16)((((src[i + 2] & 0x3FF) + DRAW_TILE) & 0x3FF) | (src[i + 2] & 0x0C00) | (DRAW_PAL << 12));
        shadow[i] = oam[i] = src[i];
        shadow[i + 1] = oam[i + 1] = src[i + 1];
        shadow[i + 2] = oam[i + 2] = a2;
    }
    CTL[0x14] = (u8)n;
}
