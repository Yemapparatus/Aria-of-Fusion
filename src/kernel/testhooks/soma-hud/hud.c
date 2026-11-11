/* TEST ONLY. Soma's HUD on the station (docs/design/port-soma-hud-proto.md, from port-soma-hud-menu.md section 1).
 *
 * Replaces Fusion's HudDraw (vanilla 0x08072768). Mailbox in IWRAM 0x03007FE0 (the front-probe bytes; the two units
 * cannot be combined):
 *   [0]    u8  flag: non-zero = Soma's HUD, 0 = Fusion's HUD unchanged
 *   [1]    u8  state, written by this code: 1 while the last frame drew Soma's HUD
 *   [2..3] u16 HP (shown as up to 4 digits in the energy box, clamped at 9999)
 *   [4..5] u16 MP (shown as up to 3 digits in the missile counter, clamped at 999)
 *
 * Flag clear: Fusion's HudDraw is re-done exactly (mf src/hud.c). On the frame the flag goes from set to clear,
 * Fusion's digit caches are invalidated first, so its own compare-and-copy redraws the energy box and counter.
 * Flag set: HudUpdateGfx (minimap, highlight) runs as before, then Soma's digits are written into the HUD's own
 * OBJ tiles every frame (no cache yet), then the HUD OAM is written with the missile counter always on and the
 * power-bomb counter off. Fusion's gEquipment (Samus's record) is never read or written here. */

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;

#define BOX ((volatile u8 *)0x03007FE0)
#define VRAM_OBJ ((volatile u32 *)0x06010000)

extern void sh_HudDrawOam(void);
extern void sh_HudDrawEnergy(void);
extern void sh_HudDrawMissiles(u8 skip);
extern void sh_HudDrawPowerBombs(u8 skip);
extern void sh_HudUpdateGfx(void);
extern const u8 sh_sEnergyDigitsGfx[];
extern const u8 sh_sAmmoDigitsGfx[];
extern volatile u8 sh_gEnergyDigits[4], sh_gMaxEnergyDigits[4], sh_gMissileDigits[4];
extern volatile u16 sh_gOamData[];
extern volatile u8 sh_gNextOamSlot, sh_gFrameCounter8Bit;

/* Copy one 32-byte 4bpp tile (or zero it when src is 0) to OBJ tile number t. */
static void put_tile(u32 t, const u8 *src)
{
    volatile u32 *d = VRAM_OBJ + t * 8;
    for (u32 i = 0; i < 8; i++)
        d[i] = src ? ((const u32 *)src)[i] : 0;
}

static void oam(u32 slot, u32 a0, u32 a1, u32 a2)
{
    volatile u16 *o = sh_gOamData + slot * 4;
    o[0] = a0;
    o[1] = a1;
    o[2] = a2;
}

/* HP: energy box bottom row is tiles 0x70-0x77 (2D mapping); Fusion's two digits are 0x71-0x72, tank squares
 * 0x53-0x57 and 0x73-0x77. Soma: tank squares cleared, 4 digits in 0x71-0x74, leading zeros blank. */
static void draw_hp(u32 hp)
{
    u32 dig[4], i, lead = 1;
    if (hp > 9999)
        hp = 9999;
    dig[0] = hp / 1000;
    dig[1] = hp / 100 % 10;
    dig[2] = hp / 10 % 10;
    dig[3] = hp % 10;
    for (i = 0x53; i <= 0x57; i++)
        put_tile(i, 0);
    for (i = 0x75; i <= 0x77; i++)
        put_tile(i, 0);
    for (i = 0; i < 4; i++) {
        if (dig[i] || i == 3)
            lead = 0;
        put_tile(0x71 + i, lead ? 0 : sh_sEnergyDigitsGfx + dig[i] * 32);
    }
}

/* MP: the missile counter's bottom cells 0x78 (hundreds | tens) and 0x79 (ones | end piece), built exactly as
 * HudDrawMissiles builds them (4-pixel digits from sAmmoDigitsGfx, 10 = blank, not highlighted). */
static void draw_mp(u32 mp)
{
    u8 buf[64];
    u32 h, t, o, e, i, row;
    if (mp > 999)
        mp = 999;
    h = mp / 100;
    t = mp / 10 % 10;
    o = mp % 10;
    if (h == 0) {
        h = 10;
        if (t == 0)
            t = 10;
    }
    h *= 32;
    t *= 32;
    o *= 32;
    e = 0x160;
    for (row = 0, i = 0; i < 8; i++) {
        buf[row++] = sh_sAmmoDigitsGfx[h++];
        buf[row++] = sh_sAmmoDigitsGfx[h];
        h += 3;
        buf[row++] = sh_sAmmoDigitsGfx[t++];
        buf[row++] = sh_sAmmoDigitsGfx[t];
        t += 3;
    }
    for (row = 32, i = 0; i < 8; i++) {
        buf[row++] = sh_sAmmoDigitsGfx[o++];
        buf[row++] = sh_sAmmoDigitsGfx[o];
        o += 3;
        buf[row++] = sh_sAmmoDigitsGfx[e++];
        buf[row++] = sh_sAmmoDigitsGfx[e];
        e += 3;
    }
    put_tile(0x78, buf);
    put_tile(0x79, buf + 32);
}

/* The HUD's OAM as HudDrawOam writes it (mf src/hud.c), missile counter on, power-bomb counter off. */
static void draw_oam(void)
{
    oam(0, 2 | 1 << 14, 0 | 2 << 14, 0x50 | 3 << 12);           /* energy box left, 32x16 */
    oam(1, 2 | 1 << 14, 32 | 2 << 14, 0x54 | 3 << 12);          /* energy box right, 32x16 */
    oam(2, 2, 0x44 | 1 << 14, 0x58 | 3 << 12);                  /* MP in the missile counter, 16x16 */
    oam(3, 0xA, 0xDE, ((sh_gFrameCounter8Bit & 8) ? 0xC5 : 0xC6) | 6 << 12);  /* minimap blink */
    oam(4, 0xFA, 0xD6 | 2 << 14, 0xDC | 6 << 12);               /* minimap, 32x32 */
    sh_gNextOamSlot = 5;
}

void shud_hud_draw(void)
{
    u32 i;
    if (BOX[0]) {
        BOX[1] = 1;
        sh_HudUpdateGfx();
        draw_hp(BOX[2] | BOX[3] << 8);
        draw_mp(BOX[4] | BOX[5] << 8);
        draw_oam();
        return;
    }
    if (BOX[1]) {           /* back to Samus: force Fusion's own full redraw */
        BOX[1] = 0;
        for (i = 0; i < 4; i++) {
            sh_gEnergyDigits[i] = 0xFF;
            sh_gMaxEnergyDigits[i] = 0xFF;
            sh_gMissileDigits[i] = 0xFF;
        }
    }
    sh_HudDrawEnergy();
    sh_HudDrawMissiles(0);
    sh_HudDrawPowerBombs(0);
    sh_HudUpdateGfx();
    sh_HudDrawOam();
}
