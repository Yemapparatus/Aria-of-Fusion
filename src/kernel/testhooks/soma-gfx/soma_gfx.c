/* TEST ONLY. Soma drawn in place of Samus in Fusion (docs/design/port-soma-gfx.md). A cosmetic skin: Samus's pose,
 * physics and position are untouched; only her sprite is replaced.
 *
 * Aria's format (measured in tools/spikes/soma-gfx/): Soma's art is 37 pages from vanilla 0x081604A8, stride 0x2004,
 * each a 4-byte header and a 128 x 128 px sheet (16 tiles wide, 4bpp: a tile row is 0x200 bytes) holding four 64 x 64
 * frames. Frame n is page n >> 2, quadrant n & 3 (bit 0 = right half, +0x100; bit 1 = lower half, +0x1000). Aria
 * copies a frame as 8 rows of 8 tiles into a 16 x 4 tile block of OBJ VRAM and shows it as two 64 x 32 OAM parts:
 * rows 0-3 the top part, rows 4-7 the bottom part. An animation is {u16 count, u16 flags} then count entries of
 * {u8 frame, u8 duration, u16 flags}.
 *
 * Here: top part in OBJ tiles 0x00-0x07 / 0x20-0x27 / 0x40-0x47 / 0x60-0x67 (2D mapping, as Fusion uses), bottom part
 * in tiles 0x08-0x0F and its rows: inside Samus's own block 0x00-0x7F. Palette row 0 (Samus's). */

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef signed short s16;

extern volatile u16 sg_gFrameCounter16Bit;
extern volatile u8 sg_gSamusOnTopOfBackgrounds;
extern u16 sg_gOamData[];
extern volatile u8 sg_gNextOamSlot;
extern volatile u16 sg_gBg1XPosition, sg_gBg1YPosition;
extern volatile u8 sg_gSamusData[];
extern const u8 sg_aria_soma_pages[];
extern const u16 sg_aria_soma_palette[];
extern const u8 sg_aria_anim_stand[], sg_aria_anim_walk[];

#define POSE (sg_gSamusData[1])
#define DIR (*(volatile u16 *)(sg_gSamusData + 0x12))
#define XPOS (*(volatile u16 *)(sg_gSamusData + 0x16))
#define YPOS (*(volatile u16 *)(sg_gSamusData + 0x18))
#define SPOSE_RUNNING 3
/* Soma's feet are not at the bottom row of his 64 x 64 frame: measured 15 px higher than Samus's lowest pixel when the
 * frame's bottom is placed at her position (tools/spikes/soma-gfx/, standing frame, docking hall). */
#define SOMA_FEET_DROP 15
#define VRAM_OBJ ((volatile u32 *)0x06010000)
#define PAL_OBJ ((volatile u16 *)0x05000200)

static unsigned frame_now(void)
{
    const u8 *a = (POSE == SPOSE_RUNNING) ? sg_aria_anim_walk : sg_aria_anim_stand;
    unsigned n = a[0] | a[1] << 8, total = 0, i, t;
    for (i = 0; i < n; i++)
        total += a[4 + 4 * i + 1];
    if (total == 0)
        return a[4];
    t = sg_gFrameCounter16Bit % total;
    for (i = 0; i < n; i++) {
        unsigned d = a[4 + 4 * i + 1];
        if (t < d)
            return a[4 + 4 * i];
        t -= d;
    }
    return a[4];
}

void sgfx_transfer(int update_palette)
{
    unsigned n = frame_now(), r, w, i;
    const u32 *src = (const u32 *)(sg_aria_soma_pages + (n >> 2) * 0x2004 + 4 + (n & 1) * 0x100 + ((n >> 1) & 1) * 0x1000);
    (void)update_palette;
    for (r = 0; r < 8; r++) {
        /* frame row r -> top part (tiles 0x00 + 32 * r) or bottom part (tiles 0x08 + 32 * (r - 4)) */
        unsigned tile = r < 4 ? 32 * r : 8 + 32 * (r - 4);
        volatile u32 *dst = VRAM_OBJ + tile * 8;
        const u32 *s = src + r * (0x200 / 4);
        for (w = 0; w < 0x100 / 4; w++)
            dst[w] = s[w];
    }
    for (i = 0; i < 16; i++)
        PAL_OBJ[i] = sg_aria_soma_palette[i];
}

void sgfx_draw(void)
{
    unsigned slot = sg_gNextOamSlot, prio = sg_gSamusOnTopOfBackgrounds ? 1 : 2, p;
    int x = (XPOS >> 2) - (sg_gBg1XPosition >> 2) - 32;      /* positions are in 1/4 px */
    int y = (YPOS >> 2) - (sg_gBg1YPosition >> 2) + 2 - 64 + SOMA_FEET_DROP;  /* +2 as SamusDraw */
    unsigned hflip = (DIR & 0x20) ? 1u << 12 : 0;   /* KEY_LEFT: Soma's art faces right */
    if (slot > 126)
        return;
    for (p = 0; p < 2; p++) {
        u16 *o = sg_gOamData + 4 * (slot + p);
        o[0] = ((y + 32 * p) & 0xFF) | (1u << 14);                    /* shape: horizontal */
        o[1] = (x & 0x1FF) | hflip | (3u << 14);                       /* size 3: 64 x 32 */
        o[2] = (8 * p) | (prio << 10);                                 /* tile 0 or 8, palette 0 */
    }
    sg_gNextOamSlot = slot + 2;
}
