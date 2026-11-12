/* The Samus unit: the castle's speed while she plays (docs/design/m5-samus-speed.md). Cost counters for the parts of
 * her frame the stage 5 speed pass measured, read by tools/emu_checks/samus_speed.py and the spike scripts.
 *
 * RAM: EWRAM 0x0203F3E0-0x0203F3FF (between the sound block, which ends at 0x0203F3DF, and the visitor block at
 * 0x0203F400: inside the kernel front end's area that no engine uses in play; Aria's start-up clears it at every
 * boot, as the neighbouring blocks rely on):
 *   +0x00..+0x0B u8  the last cost of each lap, scanlines of 228 (sp_lap): 0 her projectile scan, 1 Fusion's
 *                    ProjectileUpdate, 2 the flare's tiles, 3 Fusion's ParticleUpdate, 4 ProjectileDrawAll_False,
 *                    5 SamusDraw, 6 ProjectileDrawAll_True, 9 her missile count, 8 her power bomb count (life.c;
 *                    lap 8 also holds Aria's VBlank interrupt when the HUD's draw straddles scanline 160)
 *   +0x0C u16 the scanline at which her HUD counts began to be drawn (life.c)
 *   +0x10 u16 Fusion's clipdata queries (sm_clip) in her last update   +0x12 u16 the same, counting
 *   +0x1E u16 the scanline of the last lap */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;

#define SPD            0x0203F3E0u
#define SPD8(o)        (*(volatile u8 *)(SPD + (o)))
#define SPD16(o)       (*(volatile u16 *)(SPD + (o)))
#define REG_VCOUNT     (*(volatile u16 *)0x04000006u)

void sp_start(void)
{
    SPD16(0x1E) = REG_VCOUNT;
}

void sp_lap(u32 i)
{
    u16 v = REG_VCOUNT, p = SPD16(0x1E);
    SPD8(i) = (u8)(v >= p ? v - p : v + 228 - p);
    SPD16(0x1E) = v;
}

/* Her update starts and ends: the clipdata query count of the update is kept. */
void sp_update_begin(void)
{
    SPD16(0x12) = 0;
}

void sp_update_end(void)
{
    SPD16(0x10) = SPD16(0x12);
}

void sp_clip_count(void)
{
    SPD16(0x12)++;
}
