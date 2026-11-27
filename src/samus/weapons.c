/* The Samus unit, her arsenal in the castle beyond the plain beam (docs/design/m4-samus-weapons.md). Called from
 * samus.c at five places (search "m4:" there): her set-up, the projectile step inside her swap, the hit step after it,
 * the OAM list and the palettes in the draw hook.
 *
 * What was wrong before (measured on the demo of 2026-11-11, m4-samus-weapons.md 2):
 *   - gButtonAssignments (Fusion 0x03001450) was all zero in her swap buffer, so R never armed a missile or a power
 *     bomb and L never aimed: missiles and power bombs could not be fired at all;
 *   - bombs, power bombs and every effect (explosions, the charging glow, hit sparks) use tiles of Fusion's common
 *     sprite sheet (OBJ tiles 0xC0-0x1FF) and Fusion's OBJ palette rows 3 and 4, which were never brought to Aria: the
 *     tile number wrapped into Aria's own tiles and the palette was her beam row;
 *   - Fusion's particle step never ran, so no explosion was ever drawn;
 *   - the hit step treated every projectile as a shot: a bomb "hit" when laid and was removed;
 *   - Fusion's power bomb blast (PowerBombExplosionBegin: a palette copy into EWRAM, the haze code, blend registers)
 *     would have run inside Aria;
 *   - the charged shot's flare copies tiles into Fusion's OBJ tiles 0x94-0x9B and 0xB4-0xBB, which in Aria are an
 *     enemy slot's tiles;
 *   - her arm cannon strips were read from the wrong fields of gSamusGraphicsInfo and her second palette row was never
 *     loaded, so the arm cannon and the Screw Attack's effect were drawn from stale tiles in her beam colours;
 *   - contact in the Screw Attack hurt her and not the enemy.
 *
 * Tiles: Fusion 0x00-0x7F -> Aria 0x380+ (samus.c), 0x80-0xBF -> 0x340+ (samus.c), 0xC0-0x1FF -> a per-frame set
 * of up to 32 single tiles copied from the ROM's common sheet into Aria tiles 0x3D0-0x3DF and 0x3F0-0x3FF (the part
 * of her own window that Fusion uses for its HUD: Fusion tiles 0x50-0x5F and 0x70-0x7F, never written by her body or
 * arm cannon strips), each such OAM entry split into 8x8 entries. Palettes: Fusion row 0 -> Aria 1 (samus.c; 6 before m5), 1 -> 5,
 * 2 -> SAMUS_PROJ_PAL (15), 3 -> 2, 4 -> 3. No ROM bytes here: everything is read from the image at run time. */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef signed short s16;
typedef int s32;
#include "iwram.h"

#define SAMUS_BUF      0x02035800u
#define SB(a)          (SAMUS_BUF + ((a) - 0x03000000u))
#define CTL            ((volatile u8 *)0x0203B000u)
#define CTL16(o)       (*(volatile u16 *)(0x0203B000u + (o)))
#define VIS32(o)       (*(volatile u32 *)(0x0203F400u + 0x1C0 + (o)))
#define F8(a)          (*(volatile u8 *)(a))
#define F16(a)         (*(volatile u16 *)(a))
#define F32(a)         (*(volatile u32 *)(a))
#define REG_DMA3SAD    (*(volatile u32 *)0x040000D4u)
#define REG_DMA3DAD    (*(volatile u32 *)0x040000D8u)
#define REG_DMA3CNT    (*(volatile u32 *)0x040000DCu)
#define REG_BLDCNT     (*(volatile u16 *)0x04000050u)
#define REG_BLDY       (*(volatile u16 *)0x04000054u)
#define CAM_X          (*(volatile u16 *)0x0200A09Au)
#define CAM_Y          (*(volatile u16 *)0x0200A09Eu)
#define X_OFF          64
#define SHOT_S         3                 /* her weapon scale (the lead, 2026-11-13; m5-samus-castle.md 7): a hit
                                          * hands Aria the projectile's own Fusion damage times this. Chosen by
                                          * damage per second against Soma's, not per hit, because she lands about
                                          * six hits a second to his two. Since the lead's sixth play report
                                          * (2026-11-16) it holds only for her bombs, power bombs and contact
                                          * damage: shot_attack below. */
/* The lead, 2026-11-16 (after "Beams need to be like twice as strong", x 6, and "Missiles need to be like half as
 * strong", x 3/2): "Can we scale it so a fully upgraded beam does 20 damage to Chaos core with all eyes down? And a
 * fully upgraded missile does 50". The core's defence with all eyes down is 120 (cvaos sub_080A4C0C: 20 an eye still
 * up plus its own 120, read; 120 measured), MARS's fully upgraded beam is worth 5 and its missile 45 (measured), and
 * Aria's own step gives 20 for an attack of 98 and 50 for 155 against 120: beams x 98/5, missiles x 31/9. */
#define SHOT_BEAM_NUM  98
#define SHOT_BEAM_DEN  5
#define SHOT_MISS_NUM  31
#define SHOT_MISS_DEN  9

/* Fusion RAM (vanilla addresses; inside her swap they are live, outside it they are in her buffer) */
#define gCurrentPowerBomb   0x03000110u
#define gParticleEffects    0x030007F8u
#define gProjectileData     0x03000960u
#define gSamusData          0x03001244u
#define gSamusEnvEffect1    0x03001300u   /* gSamusEnvironmentalEffects[1] (0x030012F0 + 0x10) */
#ifdef SM_MUT_CHARGE_AT_7                 /* check mutation (samus-diffusion): the padding byte again */
#define F_MISSILE_CHARGE    (gSamusEnvEffect1 + 7)
#else
#define F_MISSILE_CHARGE    (gSamusEnvEffect1 + 3)   /* its externalTimer: the diffusion missile's charge
                                          * counter (mf struct SamusEnvironmentalEffect: effect 0,
                                          * animationDurationCounter 1, currentAnimationFrame 2,
                                          * externalTimer 3). It was read at +7, which is the struct's
                                          * padding and always 0 (m4-samus-weapons.md 6, 2026-11-13). */
#endif
#define gEquipment          0x03001310u
#define gButtonAssignments  0x03001450u
#define gSamusPalette       0x03004D28u

/* The weapons block, EWRAM 0x0203DD00-0x0203DFFF (above the unit's other buffers, which end at 0x0203DC60; ASSUMED
 * free like them; cleared with EWRAM by Aria's start-up at every boot):
 *   +0x00 u8  blast phase (0 none, 1 growing, 2 held, 3 shrinking, 4 ending)   +0x01 u8 blast axis (Fusion's
 *   semi-minor axis, 4..159)   +0x02 u8 frames in the phase   +0x03 u8 the blend registers are ours this frame
 *   +0x04 s16 blast x (Aria room px)   +0x06 s16 blast y   +0x08 u16 Aria's BLDCNT as found   +0x0A u8 blend level
 *   +0x0C u32 x2 enemy slots already hit by this blast
 *   +0x14 u32 contact hits (Screw Attack, Speed Booster, shinespark)   +0x18 u32 bomb hits   +0x1C u32 shot hits
 *   +0x20 u32 blast hits   +0x24 u32 blasts started   +0x28 u32 flare tile copies   +0x2C u8 single tiles this frame
 *   +0x2D u8 expanded entries this frame   +0x2E u8 entries dropped (no room)   +0x2F u8 test switches (below)
 *   +0x30 u16 last weapon type that hit   +0x32 s16 enemy HP after the last hit   +0x34 u32 particle steps run
 *   +0x38 u8  Fusion's own projectile code ran this frame (verifier, stage 4)
 *   +0x39 u8  MARS's own beam damage, +0x3A its charged beam, +0x3B its missile (read inside the swap)
 *   +0x3C u16 the attack of the last hit   +0x3E u8 the defence it met
 *   +0x84 u32 boxes published, +0x88 u8 the enemy slot a check wants published, +0x8A s16 x4 its box (m5 36)
 *   +0x94 u32 hits on entities with no HP of their own (objects and parts: enemy_box, 2026-11-16)
 *   +0x98 u8 the pass's tick (once a frame), +0x99 u8 the high slots' walk (HIGH_POS), +0xA0 u8[96] the tick of her last hit on each slot 0x1B-0x7A
 *   (flash_of; slots 0x7B-0xCF at +0x280 u8[85]), +0x2E0 u32[4] the blast's mask for slots 0x5B-0xCF (blast_bits)
 *   +0x40 u16[32] the Fusion tile each single-tile cell holds this frame
 *   +0x100 u16[48 * 4] her OAM list after the split */
#define WPN            0x0203DD00u
#define W8(o)          (*(volatile u8 *)(WPN + (o)))
#define W16(o)         (*(volatile u16 *)(WPN + (o)))
#define WS16(o)        (*(volatile s16 *)(WPN + (o)))
#define W32(o)         (*(volatile u32 *)(WPN + (o)))
#define WPN_OAM        (WPN + 0x100)
#define FLASH_FRAMES   8u                /* enemy_box: Aria's damage flash, as long as a hit sets it */
#define PASS_TICK      W8(0x98)
#define SLOT_LAST      0xCFu             /* Aria makes a room's enemies and their spawn in slots up to 0xCF */
#define LIVE_MAX       48u               /* the pass takes at most this many entities a frame */
#define HIGH_MASK      ((volatile u8 *)0x0203DC2Eu)   /* 17 bytes: slots 0x49-0xCF that held an entity with HP */
#define HIGH_N         (*(volatile u8 *)0x0203DC3Fu)  /* how many of those bits are set */
#define HIGH_POS       W8(0x99)                       /* which six of them the next frame looks at */
#define PSEUDO_HITS    W8(0x2F4)                      /* frames her pseudo Screw Attack hit something */

/* The tick of her last hit on slot e (0x1B-0xCF): enemy_box's flash rule. */
static volatile u8 *flash_of(u32 e)
{
    return (volatile u8 *)(e < 0x7B ? WPN + 0xA0 + e - 0x1B : WPN + 0x280 + e - 0x7B);
}

/* The word of the power bomb blast's mask that holds slot e's bit (one hit each blast): slots 0x1B-0x5A at +0x0C,
 * the rest at +0x2E0. */
static volatile u32 *blast_bits(u32 e, u32 *bit)
{
    u32 b = e - 0x1B;
    *bit = b & 31;
    return (volatile u32 *)(b < 64 ? WPN + 0x0C + (b >> 5) * 4 : WPN + 0x2E0 + ((b - 64) >> 5) * 4);
}
#define OAM_MAX        48u
/* Test switches, W8(0x2F) (checks set them; never set in play): bit0 no single-tile split (the old mapping of every
 * tile above 0x7F), bit1 bombs and blasts do not hit, bit2 contact does not hit and she is not protected, bit3 no
 * particle step. */
#define T_NOSPLIT      1u
#define T_NOBLAST      2u
#define T_NOCONTACT    4u
#define T_NOPART       8u
#define T_ALLPROJ      0x10u            /* bit4: Fusion's ProjectileUpdate for every effect, and the enemy slots
                                         * scanned again for every projectile, as m4 was built (the samus-events
                                         * check's slow-fire mutation) */

/* m5 32 (the lead, 2026-11-15: "Spikes behave a little weird, sometimes they don't damage if entering while
 * spinning it seems?"): the contact branch below holds Aria's invulnerability counter of the player (slot 0
 * +0x1E) up while she is in one of Fusion's damaging poses, so that Aria's DamagePlayer does not take her
 * contact with the enemies she is hurting. Aria's floor goes through that same DamagePlayer (samus.c
 * spike_check), so the protection was swallowing the spikes as well. The counter is raised only when nothing
 * longer is already there -- a longer count is Aria's own invulnerability from a hit, and it stands -- and
 * CONTACT_HELD says so, for the one frame until spike_check reads and clears it. */
#define CONTACT_HOLD   2u
#define CONTACT_HELD   W8(0x3F)         /* the counter at +0x1E is the unit's own protection, not Aria's */

/* m5 28, as samus.c: her body window is two claimed slots, each sixteen tiles wide, so Fusion's four rows of
 * thirty-two go in as left half and right half. */
#ifdef SM_MUT_BODY_IN_POOL
#define DRAW_TILE      0x380u           /* the breakage: back across Aria's slot 11 */
#define DRAW_MAP(n)    (DRAW_TILE + (n))
#else
#define DRAW_TILE      0x210u
#define DRAW_TILE_R    0x290u
#define DRAW_MAP(n)    ((((n) & 16u) ? DRAW_TILE_R : DRAW_TILE) + (((((n) >> 5) & 3u) << 5) + ((n) & 15u)))
#endif
/* m5 section 25, as samus.c: an Aria OBJ slot is sixteen tiles wide and four rows tall, so her window is four
 * strips of sixteen inside one whole slot the unit claims, not sixty-four tiles in a row across half of one of
 * Aria's. */
#ifdef SM_MUT_PROJ_TILES_IN_POOL
#define PROJ_TILE      0x0C0u           /* the breakage: sixty-four in a row again, half of it Aria's slot 5 */
#define PROJ_STRIPS    0
#else
#define PROJ_TILE      0x310u           /* slot 14, which samus.c claims (strips 0x310, 0x330, 0x350, 0x370) */
#define PROJ_STRIPS    1
#endif
#if PROJ_STRIPS
/* Fusion's projectile tiles 0x80-0xBF are two rows of thirty-two in Fusion's own OBJ grid; the slot is four
 * strips of sixteen. A tile's neighbour to the right must stay +1 and its neighbour below must stay +32, so
 * each Fusion row's left half goes to strips 0 and 1 and its right half to strips 2 and 3: strip
 * 2 * (column >> 4) + row. Packing it the other way round (strip = 2 * row + half) kept every sprite one tile
 * tall right and tore every taller one, which samus-weapons caught. */
#define PROJ_MAP(n)    (PROJ_TILE + ((((((n) >> 4) & 1u) * 2u + ((n) >> 5)) << 5) + ((n) & 15u)))
#else
#define PROJ_MAP(n)    ((PROJ_TILE + (n)) & 0x3FFu)
#endif
#define CELL_TILE(c)   (0x3D0u + ((c) & 15u) + (((c) >> 4) << 5))
#define CELLS          32u
#ifndef SAMUS_PROJ_PAL
#define SAMUS_PROJ_PAL 15u
#endif
#ifndef SAMUS_BODY_PAL
#define SAMUS_BODY_PAL 1u               /* m5: her body's row (samus.c DRAW_PAL); it was 6, Aria's effects row */
#endif
#define PAL_BODY       SAMUS_BODY_PAL
#define PAL_ROW1       5u               /* Fusion OBJ row 1: her arm cannon, Screw Attack and Speed Booster colours */
#define PAL_ROW3       2u               /* Fusion OBJ row 3 (common sheet): missiles, bombs, the bomb's explosion */
#define PAL_ROW4       3u               /* Fusion OBJ row 4 (common sheet): missile trails and explosions */
#define ARIA_PALBUF    0x020121DCu      /* Aria's OBJ palette buffer (samus.c writes both it and palette RAM) */

extern void sm_ProjectileUpdate(void);
extern void sm_ParticleUpdate(void);
extern const u8 sm_common_gfx[];         /* Fusion sCommonSpritesGfx: OBJ tiles 0x40-0x1FF, 32 bytes each */
extern const u16 sm_common_pal[];        /* Fusion sCommonSpritesPal: OBJ rows 2-7 */
extern void sp_start(void);              /* m5 speed (speed.c): cost laps */
extern void sp_lap(u32 i);

static void dma32(u32 src, u32 dst, u32 bytes)
{
    REG_DMA3SAD = src;
    REG_DMA3DAD = dst;
    REG_DMA3CNT = (bytes >> 2) | 0x84000000u;
    (void)REG_DMA3CNT;
}

/* ---- her set-up (inside the swap, after SamusInit and her record) ---- */
void sw_init(void)
{
    /* Fusion's own defaults (measured on the station: 0x0100, 0x0200, 0x0004, 0x0008). SELECT and START are left
     * out: Aria owns them (the pause menu), and Fusion's pause code is not called here. */
    F16(gButtonAssignments + 0) = 0x0100;              /* armMissiles: R */
    F16(gButtonAssignments + 2) = 0x0200;              /* diagonalAim: L */
}

/* The beam row's colours 5-15 come from the common sheet's row 2 in Fusion (the beam loader writes only 0-4); called
 * by load_proj_gfx (samus.c) before Fusion's loaders run, with Aria's row 2 already saved. */
void sw_beam_row_base(void)
{
    dma32((u32)sm_common_pal, 0x05000200u + 2 * 32, 32);
}

#ifdef AOF_FUSION_MARS
extern u32 sm_mars_beam_damage(void);                  /* MARS Beam_CalculateDamage: no argument, reads gEquipment */
extern u32 sm_mars_charged_damage(void);               /* MARS ChargedBeam_CalculateDamage */
extern u32 sm_mars_missile_damage(u32 explosives);     /* MARS GetMissileDamage(gEquipment.weaponsStatus) */

/* Inside the swap, once a frame (called from her update in samus.c, not from the projectile step, which runs only
 * while a projectile is alive): what MARS says her beam, her charged beam and her missile are worth now. */
void sw_mars_damages(void)
{
    u32 v = sm_mars_beam_damage();
    W8(0x39) = (u8)(v > 255 ? 255 : v);
    v = sm_mars_charged_damage();
    W8(0x3A) = (u8)(v > 255 ? 255 : v);
    v = sm_mars_missile_damage(F8(gEquipment + 0x0B));
    W8(0x3B) = (u8)(v > 255 ? 255 : v);
}
#endif

/* ---- the projectile step (inside the swap; replaces the bare call of Fusion's ProjectileUpdate) ---- */
#define FLARE_SAVE     0x0203D400u      /* PROJ_SAVE of samus.c: used there once per boot, free afterwards */

static void blast_step(void)
{
    u32 ph = W8(0), ax = W8(1);
    if (!ph)
        return;
    /* Fusion's own timing (measured on the station): the axis grows by 3 a frame from 4 to 159, holds 4 frames,
     * shrinks by 3 a frame back to 4, and the end takes 18 frames more; no second power bomb until then. */
    if (ph == 1) {
        ax += 3;
        if (ax >= 159) {
            ax = 159;
            ph = 2;
            W8(2) = 0;
        }
    } else if (ph == 2) {
        if (++W8(2) >= 4)
            ph = 3;
    } else if (ph == 3) {
        ax = ax > 7 ? ax - 3 : 4;
        if (ax <= 4) {
            ph = 4;
            W8(2) = 0;
        }
    } else if (++W8(2) >= 18)
        ph = 0;
    W8(0) = (u8)ph;
    W8(1) = (u8)ax;
    F8(gCurrentPowerBomb) = ph ? 3 : 0;                /* animationState: Fusion's own "one at a time" test */
}

void sw_projectile_update(void)
{
    u32 k, flare = F8(gSamusData + 0x09) == 5;        /* newProjectile: a charged shot is asked (its flare follows) */
    /* Verifier, stage 4: Fusion's ProjectileUpdate costs about 20 scanlines of 228 even with no projectile alive
     * (samus.c), so it runs only while one is alive, asked for or charging (the rule the unit had before m4); while
     * only an effect or the blast is left, the particle step and the blast run alone. Measured in 00-03 among three
     * zombies: with the whole step run for every effect the castle fell to half speed for as long as any trail,
     * spark or explosion of hers was on the screen. W8(0x38): Fusion's projectile code runs this frame. */
    u32 proj = F8(gSamusData + 0x09) | F8(gSamusData + 0x0C) | F8(F_MISSILE_CHARGE);
    sp_start();                                        /* m5: cost laps 0-3 (speed.c) */
    for (k = 0; k < 16; k++) {
        volatile u8 *p = (volatile u8 *)(gProjectileData + k * 0x20);
        if (!(p[0] & 1))
            continue;
        proj = 1;
        if (p[0x0F] == 15)
            flare = 1;
        /* A power bomb about to go off (fast spin, timer 1): Fusion would call PowerBombExplosionStart, which
         * copies palette RAM into EWRAM, installs the haze code and takes the blend registers. Here the unit's own
         * blast starts instead and the projectile ends as Fusion ends it. */
        if (p[0x0F] == 17 && p[0x12] == 2 && p[0x1E] == 1) {
            p[0] = 0;
            if (!W8(0)) {
                W8(0) = 1;
                W8(1) = 4;
                W8(2) = 0;
                WS16(4) = (s16)(*(volatile u16 *)(p + 0x0A) / 4 - X_OFF);
                WS16(6) = (s16)(*(volatile u16 *)(p + 0x08) / 4);
                W32(0x0C) = 0;
                W32(0x10) = 0;
                W32(0x2E0) = 0;
                W32(0x2E4) = 0;
                W32(0x2E8) = 0;
                W32(0x2EC) = 0;
                W32(0x24)++;
                F8(gCurrentPowerBomb + 0x10) = 0;      /* powerBombPlaced, as PowerBombExplosionBegin */
            }
        }
    }
    blast_step();
    if (W8(0x2F) & T_ALLPROJ)
        proj = 1;
    W8(0x38) = proj != 0;
    if (flare) {
        /* Fusion's flare loader DMAs 8 tiles to OBJ tiles 0x94 and 0xB4. Aria's tiles there are kept, the loaded
         * ones go to her window, Aria's go back. */
        dma32(0x06010000u + 0x94 * 32, FLARE_SAVE, 0x100);
        dma32(0x06010000u + 0xB4 * 32, FLARE_SAVE + 0x100, 0x100);
    }
    sp_lap(0);
    if (proj)
        sm_ProjectileUpdate();
    sp_lap(1);
    if (flare) {
        /* The loader runs on five of the flare's ten frames; on the others Aria's tiles are untouched and her
         * window keeps the last stage. */
        volatile u32 *v = (volatile u32 *)(0x06010000u + 0x94 * 32), *s = (volatile u32 *)FLARE_SAVE;
        for (k = 0; k < 0x40 && v[k] == s[k]; k++)
            ;
        if (k < 0x40) {
            /* eight tiles each, Fusion 0x94-0x9B and 0xB4-0xBB: both runs sit inside one strip of sixteen
             * (columns 4 to 11 of strips 1 and 3), so each is still one copy (m5 25). */
            dma32(0x06010000u + 0x94 * 32, 0x06010000u + PROJ_MAP(0x14) * 32, 0x100);
            dma32(0x06010000u + 0xB4 * 32, 0x06010000u + PROJ_MAP(0x34) * 32, 0x100);
            dma32(FLARE_SAVE, 0x06010000u + 0x94 * 32, 0x100);
            dma32(FLARE_SAVE + 0x100, 0x06010000u + 0xB4 * 32, 0x100);
            W32(0x28)++;
        }
    }
    sp_lap(2);
    if (!(W8(0x2F) & T_NOPART)) {
        /* Fusion's particle step (mf src/particle.c ParticleUpdate): every handler it can reach from her weapons
         * calls only SoundPlay and SoundStop (gated), the screen shake start (its state is inside her window) and
         * EscapeUpdate (returns at once: no escape event in her zeroed event counter), except the charged diffusion
         * missile's explosion, which calls a music routine (mf SoundPlay_3b1c) whose state is not swapped in: that
         * effect (12) is shown as the plain diffusion explosion (11). */
        for (k = 0; k < 16; k++) {
            volatile u8 *q = (volatile u8 *)(gParticleEffects + k * 12);
            if ((q[0] & 1) && q[2] == 12)
                q[2] = 11;
        }
        sm_ParticleUpdate();
        W32(0x34)++;
    }
    sp_lap(3);
}

/* Integration (samus-life with samus-weapons): she is dying (inside the swap, every frame of her death, after samus.c
 * has cleared her projectile slots). Fusion's dying mode runs no projectile and no particle code (mf in_game.c
 * SUB_GAME_MODE_DYING), and her death darkens the screen through the blend registers the blast uses: the blast ends
 * (sw_blast_display then gives the registers back on the next draw, before life.c takes them), no effect stays, and no
 * second power bomb waits. */
void sw_dying(void)
{
    u32 k;
    W8(0) = 0;
    W8(1) = 0;
    W8(2) = 0;
    F8(gCurrentPowerBomb) = 0;
    F8(gCurrentPowerBomb + 0x10) = 0;
    for (k = 0; k < 16; k++)
        F8(gParticleEffects + k * 12) = 0;
    F8(F_MISSILE_CHARGE) = 0;
}

/* Did Fusion's own projectile code run this frame (so that its two draw calls follow in samus.c)? */
u32 sw_proj_ran(void)
{
    return W8(0x38);
}

/* Anything of hers alive that the projectile step must keep running for (samus.c skips the step otherwise). */
u32 sw_alive(void)
{
    u32 k, a = W8(0) | F8(F_MISSILE_CHARGE);
    for (k = 0; k < 16 && !a; k++)
        a = F8(gParticleEffects + k * 12) & 1;
    return a;
}

/* ---- hits (after the swap: Aria's RAM is live, hers is in her buffer) ---- */
/* Fusion's damage per projectile type (mf include/constants/projectile.h: NORMAL_BEAM_DAMAGE 2 ... POWER_BOMB_DAMAGE
 * 50; enum ProjectileType order). The flare's figure depends on the beam (below). The diffusion flake's is 1: mf
 * ProjectileDiffusionFlakeDealDamage takes one from the sprite's health and nothing else (read, 2026-11-15, m7
 * freezing; it was 10, the earlier unit's figure, ASSUMED). MARS does not change that function. */
static const u8 shot_damage[19] = {2, 2, 3, 3, 3, 10, 10, 15, 9, 9, 10, 30, 40, 45, 45, 6, 8, 50, 1};
#define CONTACT_DAMAGE 50               /* provisional (m4-samus-weapons.md 6): Fusion kills outright */

/* Does a shot of hers go through what it hits? (The lead, 2026-11-13: "The rest of the beam upgrades grant a flat
 * damage upgrade, and don't phase through enemies. Plasma beam does phase through enemies, but it then does
 * per-frame damage, so larger enemies take more damage.")
 *   MARS decides it by what she owns, not by the shot: its Beam_HitSprite returns without ending the projectile
 *   only when the Plasma Beam is owned (ref/mars-fusion-asm/src/nonlinear/beam-stacking.s, read), and its beams
 *   are all one projectile type, so keying on the type -- which is what this unit did until 2026-11-13 -- meant her
 *   plasma never went through anything on a MARS base while MARS's own x3/5 charged step, which is there because it
 *   does, was still taken off her damage.
 *   Vanilla Fusion decides it by the shot, and both its plasma and its wave shots go through (mf
 *   ProjectilePlasmaBeamHitSprite and ProjectileWaveBeamHitSprite deal their damage and leave the projectile
 *   alive, read). Only her beams, never a missile or a bomb. */
static u32 pierces(u32 t)
{
#ifdef SM_MUT_NO_PIERCE                                /* the samus-damage check's fourth breakage */
    (void)t;
    return 0;
#else
    if (t >= 10)
        return 0;
#ifdef AOF_FUSION_MARS
    return (F8(SB(gEquipment + 0x0A)) & 0x04) != 0;    /* BF_PLASMA_BEAM */
#else
    return t == 3 || t == 4 || t == 8 || t == 9;       /* plasma, wave, and their charged shots */
#endif
#endif
}

static u32 damage_of(u32 t)
{
    u32 beams = F8(SB(gEquipment + 0x0A));
#if defined(AOF_FUSION_MARS) && !defined(SM_MUT_DAMAGE_TABLE)
    /* MARS's own figures, read inside the swap this frame. A zero means the step has not run yet (her first frame),
     * and then Fusion's own table stands in. SM_MUT_DAMAGE_TABLE (the samus-damage check's third breakage) reads
     * the table instead on a MARS base too, which is what the unit did before 2026-11-13: her beam and missile
     * pickups then move nothing. */
    if (t < 5 && W8(0x39))
        return W8(0x39);
    if (t >= 5 && t < 10 && W8(0x3A))
        return W8(0x3A);
    if (t >= 10 && t < 15 && W8(0x3B))
        return W8(0x3B);
#endif
    if (t == 15)                                       /* flare: 6 normal, 9 wide, 12 plasma, 15 wave */
        return (beams & 8) ? 15 : (beams & 4) ? 12 : (beams & 2) ? 9 : 6;
    if ((beams & 0x10) && (t == 4 || t == 9))          /* ice beam on the wave shot: 6, charged 12 (damage only) */
        return t == 4 ? 6 : 12;
    return t < sizeof shot_damage ? shot_damage[t] : 2;
}

/* A Fusion particle in her table, as ParticleSet makes it (free slot, else the call is dropped). Positions are hers
 * (sub-pixels, x with X_OFF). */
static void particle(u32 y, u32 x, u32 effect)
{
    u32 k;
    for (k = 0; k < 16; k++) {
        volatile u8 *q = (volatile u8 *)SB(gParticleEffects + k * 12);
        if (q[0])
            continue;
        q[1] = 0; q[2] = (u8)effect; q[3] = 0; q[4] = 0;
        *(volatile u16 *)(q + 6) = 0;
        *(volatile u16 *)(q + 8) = (u16)y;
        *(volatile u16 *)(q + 10) = (u16)x;
        q[0] = 1;
        return;
    }
}

/* m5: Aria's damage step (cvaos sub_0806B7D8, read), for a hit record with no element: from attack a and the enemy's
 * byte +0x3D (d), ((a - d / 2) x (256 - d)) >> 8, at least 1. */
static s32 aria_damage(s32 a, u32 d)
{
    s32 v = ((a - (s32)(d >> 1)) * (256 - (s32)d)) >> 8;
    return v < 1 ? 1 : v;
}

/* The attack a hit of hers hands Aria, from the projectile's Fusion (MARS) damage. The lead's sixth play report
 * (2026-11-16, 00-lead-directives.md): beams (types 0-9, the charged ones included, and the flare, 15) x 98/5 with
 * every beam and less before it (beam_attack, below), and
 * missiles (10-14, and the diffusion flake, 18, the missile's own pieces) x 31/9 (above); bombs (16),
 * power bombs (17) and contact (type 0x100 | pose) keep SHOT_S. The attack is what doubles or halves; Aria's own
 * step then takes the enemy's defence off it, as it does for Soma's.
 * SM_MUT_DAMAGE_SCALE_ONE (the samus-damage check's breakage): one scale for everything, as before. */
/* The lead, 2026-11-16: "Pseudo-screw attack doesn't work - spin jumping into an enemy with a full charge should do
 * damage to that enemy. If the damage is enough to kill, Samus isn't damaged. If it's not enough, it's a trade".
 * Fusion's rule (mf SpriteUtilCheckSamusPseudoScrew, ProjectilePseudoScrewHitSprite, read): in a spin jump (poses 0x0A,
 * 0x0B), a wall jump (0x15, 0x16) or a Space Jump (0x1D) with the beam charged (chargeBeamCounter, gSamusData +0x0C, at
 * least CHARGE_BEAM_THRESHOLD, 64), every sprite she touches takes the pseudo screw's damage and her charge is spent
 * (the counter to 0); while she does it, contact does not hurt her, and a sprite it leaves alive hurts her as soon as
 * the charge is gone. Handed to Aria as a beam's (her beams' scale): it is her beam's charge spent at once. Type
 * T_PSEUDO.
 * The damage, the lead, 2026-11-18 ("Psuedo screw attack is wayyy too strong. It should be equal in strength to the
 * damage of one charged beam shot (whatever beam Samus currently has)"): the figure of her charged shot, damage_of of
 * the charged type Fusion's charged shot would take (mf ProjectileUpdate's charged-beam case, read: wave, else
 * plasma, else wide, else charge, else normal), which on a MARS base is MARS's own ChargedBeam_CalculateDamage
 * (W8(0x3A), sw_mars_damages). Until then it was MARS's pseudo screw figure (beam-stacking.s
 * @PseudoScrew_CalculateDamage: 15 + 11 x (2 x (plasma + wave) + ice + wide) / 2, 48 with every beam; Fusion's 48,
 * 30, 21 or 14 on a vanilla base), several charged shots' worth; SM_MUT_PSEUDO_FIGURE (the check's breakage) keeps
 * it. m7-sixth-report.md 24. */
#define T_PSEUDO       19u
#define CHARGE_THRESHOLD 64u
static u32 pseudo_damage(void)
{
    u32 b = F8(SB(gEquipment + 0x0A));
#ifdef SM_MUT_PSEUDO_FIGURE
#ifdef AOF_FUSION_MARS
    return 15 + 11 * (2 * (((b >> 2) & 1) + ((b >> 3) & 1)) + ((b >> 4) & 1) + ((b >> 1) & 1)) / 2;
#else
    return (b & 0x18) ? 0x30 : (b & 4) ? 0x1E : (b & 2) ? 0x15 : (b & 1) ? 0x0E : 0;
#endif
#else
    return damage_of((b & 8) ? 9 : (b & 4) ? 8 : (b & 2) ? 7 : (b & 1) ? 6 : 5);
#endif
}

/* The lead, 2026-11-16, later: "Weapon scaling felt good at endgame but a bit too strong at early game still. Is it
 * possible to change the scaling so the starting beam does 10dmg to a Merman, but the full beam remains what it
 * currently is? Make the base beam weaker but give the upgrades more weight." On a MARS base a plain shot is worth
 * R = 2 + wave + ice + wide (MARS Beam_CalculateDamage, W8(0x39)): 2 at the start, 5 with every beam. Its attack is
 * now (86 R - 136) / 3: 12 at the start (the Merman, enemy 3, has defence 3: Aria's step gives ((12 - 1) x 253) >> 8
 * = 10) and 98 with every beam, as before (20 against Chaos's core); 40 and 69 between. Every beam hit -- charged,
 * flare, pseudo screw -- takes the same factor of its own figure, (86 R - 136) / 3 R: 6 at the start, 98/5 at the
 * end. A vanilla base keeps 98/5 (its beams do not stack). SM_MUT_BEAM_FLAT is the check's breakage: 98/5 always. */
#define BEAM_K         86
#define BEAM_C         136
static s32 beam_attack(u32 d)
{
#if defined(AOF_FUSION_MARS) && !defined(SM_MUT_BEAM_FLAT)
    u32 r = W8(0x39);
    if (r >= 2)
        return (s32)(d * (BEAM_K * r - BEAM_C) / (3 * r));
#endif
    return (s32)d * SHOT_BEAM_NUM / SHOT_BEAM_DEN;
}

static s32 shot_attack(u32 d, u32 type)
{
#ifndef SM_MUT_DAMAGE_SCALE_ONE
    if (type < 10 || type == 15 || type == T_PSEUDO)
        return beam_attack(d);
    if (type < 15 || type == 18)
        return (s32)d * SHOT_MISS_NUM / SHOT_MISS_DEN;
#endif
    return (s32)d * SHOT_S;
}

/* One hit on one Aria enemy (decision H4: Fusion's damage scaled, shot_attack). m5 (the lead's play report: "All damage
 * values read as 1 when attacking enemies"): before, the scaled damage less 1 came off the enemy's HP here and the
 * enemy's own hit handler (+0x80) was called with an attack-type word 0, whose multiplier in Aria's table (0x080E1320)
 * is 0: the handler dealt 1 and Aria's number showed 1. Now the handler deals the whole damage itself and Aria shows it:
 * attack type 3 is Soma's STR word (0x020131EE) x 16 / 16 (cvaos sub_08021530), so that word holds, for the call only,
 * her attack for this hit, and is put back. The handler still runs the enemy's reaction and its death.
 * m5 (2026-11-13, the lead's third report: "Samus's damage values still have no stat scaling and don't seem to respond
 * to enemy Def stats"): the attack handed over is now her weapon's Fusion damage scaled by SHOT_S, and Aria's own step
 * takes the enemy's defence off it, as it does for Soma. Before, the attack was computed backwards so that Aria's step
 * would land on exactly that scaled damage, which cancelled the enemy's defence out: every enemy took the same.
 * W16(0x3C) is the attack of the last hit and W8(0x3E) the defence it met.
 * SM_MUT_DAMAGE_ONE (the samus-damage check's breakage): the hit of before 2026-11-12, which showed 1.
 * SM_MUT_DAMAGE_NODEF (its second): the attack computed backwards again, so defence cancels out. Returns 1 when the
 * enemy is dead. */
static u32 hit_enemy(u32 ent, u32 fusion_damage, u32 type)
{
    volatile u16 *hit = (volatile u16 *)(0x0203B000u + 0x50);
    u32 fn = *(volatile u32 *)(ent + 0x80);
    if (*(volatile s16 *)(ent + 0x34) <= 0)
        W32(0x94)++;                                   /* an object or a part (enemy_box) */
#ifdef SM_MUT_DAMAGE_ONE
    s32 pre = (s32)fusion_damage * SHOT_S - 1, hp = *(volatile s16 *)(ent + 0x34) - pre;
    if (pre > 0) {
        *(volatile s16 *)(ent + 0x34) = (s16)(hp < 1 ? 1 : hp);
        VIS32(0x20)++;
    }
    hit[0] = 0; hit[1] = 0; hit[2] = CTL16(0x48); hit[3] = 0;
    if (fn) {
        ((void (*)(u32, u32, const u16 *))fn)(ent, 0x020004E4u, (const u16 *)hit);
        CTL[0x4A]++;
    }
#else
    volatile s16 *str = (volatile s16 *)0x020131EEu;
    s32 a = shot_attack(fusion_damage, type);
    u32 d = *(volatile u8 *)(ent + 0x3D);
    if (a < 1)
        a = 1;
    if (a > 0x7FFF)
        a = 0x7FFF;
#ifdef SM_MUT_DAMAGE_NODEF      /* the samus-damage check's second breakage: the old way, DEF cancelled out */
    {
        s32 x = a;
        a = (x * 256 + (s32)(255 - d)) / (s32)(256 - d) + (s32)(d >> 1);
        while (a > 1 && aria_damage(a - 1, d) >= x)
            a--;
        while (aria_damage(a, d) < x && a < 0x7FFF)
            a++;
    }
#endif
    {
        u32 slot = (ent - 0x020004E4u) / 0x84;           /* her last hit on this slot (enemy_box's flash rule) */
        if (slot >= 0x1B && slot <= SLOT_LAST)
            *flash_of(slot) = PASS_TICK;
    }
    W16(0x3C) = (u16)a;                                /* m5: the attack this hit used, and the enemy's DEF */
    W8(0x3E) = (u8)d;
    VIS32(0x20)++;
    hit[0] = 0; hit[1] = 0; hit[2] = 3; hit[3] = 0;
    if (fn) {
        s16 keep = *str;
        *str = (s16)a;
        ((void (*)(u32, u32, const u16 *))fn)(ent, 0x020004E4u, (const u16 *)hit);
        *str = keep;
        CTL[0x4A]++;
    }
#endif
    CTL[0x46] = *(volatile s16 *)(ent + 0x34) <= 0;
    CTL16(0x42)++;
    CTL16(0x44) = *(volatile u16 *)(ent + 0x34);
    W16(0x30) = (u16)type;
    WS16(0x32) = *(volatile s16 *)(ent + 0x34);
    return CTL[0x46];
}

/* m7: Fusion's ice missile and flake keep alive a freezable enemy that is not frozen yet when the hit would kill it
 * (mf ProjectileIceMissileDealDamage, ProjectileDiffusionFlakeDealDamage: health = 1, and the freeze). The hit is
 * still Aria's whole hit -- its handler, its damage step with the enemy's defence, its number -- but it is made
 * against a health that cannot run out, so that nothing of the enemy's death starts; what the hit took then comes
 * off its real health, which stops at 1. SM_MUT_NO_SAVE (check breakage) lets the hit kill it. */
extern void sf_saved(void);              /* freeze.c */

static void hit_saving(u32 ent, u32 fusion_damage, u32 type)
{
    volatile s16 *hp = (volatile s16 *)(ent + 0x34);
    s32 h0 = *hp, lost;
#ifdef SM_MUT_NO_SAVE
    hit_enemy(ent, fusion_damage, type);
    (void)h0; (void)lost;
    return;
#endif
    *hp = 0x7FFF;
    hit_enemy(ent, fusion_damage, type);
    lost = 0x7FFF - *hp;
    if (h0 - lost < 1) {
        *hp = 1;
        sf_saved();
    } else
        *hp = (s16)(h0 - lost);
    CTL[0x46] = 0;
    CTL16(0x44) = (u16)*hp;
    WS16(0x32) = *hp;
}

/* m7 (freeze.c; docs/design/m7-samus-freeze.md): which of her projectiles freeze, by the rule of the engine she is
 * in. Vanilla Fusion freezes only in its ice functions: the (charged) wave beam's hit with the Ice Beam owned
 * (mf ProjectileWaveBeamHitSprite and ProjectileChargedWaveBeamHitSprite call ProjectileIceBeamDealDamage; no
 * other beam's hit reads BF_ICE_BEAM), the ice and diffusion missiles (ProjectileIceMissileHitSprite and
 * ProjectileDiffusionMissileHitSprite call ProjectileIceMissileDealDamage) and the diffusion flake. MARS stacks
 * its beams and missiles, and decides by what she owns: every beam and charged beam hit goes to the ice function
 * with the Ice Beam owned (ref/mars-fusion-asm src/nonlinear/beam-stacking.s Beam_HitSprite and
 * ChargedBeam_HitSprite), every missile hit with the Ice Missiles owned (missile-stacking.s, the combined missile
 * hit at 0x080846C4); its flake is vanilla's (the function at 0x08084B60 is left alone). The flare, bombs, power
 * bombs and contact never freeze. */
#define ICE_NONE       0u
#define ICE_BEAM       1u               /* ProjectileIceBeamDealDamage: a kill is a kill */
#define ICE_MISSILE    2u               /* ProjectileIceMissileDealDamage: a kill of an unfrozen one leaves it at 1 */
#define ICE_FLAKE      3u               /* ProjectileDiffusionFlakeHitSprite: unfrozen freezable ones only */

extern u32 sf_freezable(u32 ent);        /* freeze.c */
extern u32 sf_frozen(u32 ent);
extern void sf_freeze(u32 ent);
extern void sf_killed(u32 ent);
extern void sf_burst(void);

static u32 ice_rule(u32 t)
{
    u32 beams = F8(SB(gEquipment + 0x0A));
#ifdef SM_MUT_NO_FREEZE                                /* check breakage: nothing of hers freezes, as before m7 */
    (void)beams;
    (void)t;
    return ICE_NONE;
#endif
    if (t == 18)
        return ICE_FLAKE;
#ifdef AOF_FUSION_MARS
    if (t < 10)
        return (beams & 0x10) ? ICE_BEAM : ICE_NONE;   /* BF_ICE_BEAM */
    if (t < 15)
        return (F8(SB(gEquipment + 0x0B)) & 0x04) ? ICE_MISSILE : ICE_NONE;   /* MBF_ICE_MISSILES */
#else
    if (t == 4 || t == 9)
        return (beams & 0x10) ? ICE_BEAM : ICE_NONE;
    if (t >= 12 && t <= 14)
        return ICE_MISSILE;
#endif
    return ICE_NONE;
}

/* After a hit: Fusion's rule for what it leaves frozen. `rule` is ice_rule's answer for the projectile (ICE_NONE
 * for bombs, the blast and contact). */
static void after_hit(u32 ent, u32 rule)
{
    if (*(volatile s16 *)(ent + 0x34) <= 0)
        sf_killed(ent);                                /* mf: freezeTimer = 0 with the health; its death runs */
    else if (rule != ICE_NONE && sf_freezable(ent))
        sf_freeze(ent);                                /* a survivor that can be frozen is, or is frozen again */
}

/* An enemy that can be hit: update pointer set, HP > 0, not flashing, and Aria's own "I can be hit" bit. Its box
 * is the unit's ASSUMED one (16 px wide around its x, 32 px up from its y), in room pixels.
 *
 * m5 30: every Aria enemy ends its own update by calling Aria's collision step (vanilla 0x080421AC, read) with
 * the player, and that step keeps two channels apart with two bits of a byte at entity +0x72: before letting the
 * **player's attack** reach an entity it skips the entity entirely when +0x72 bit 2 is set, and before letting
 * the entity's attack reach the player it skips it when bit 1 is set. Only then does it test the boxes and call
 * the entity's own hit handler at +0x80 (which is +0x70 + 0x10 in that step's own terms). Nothing of ours read
 * that bit, so her shots hit whatever had HP: the lead, 2026-11-15, "It seemed that his body was vulnerable
 * during phase 1 when only the scythe should be vulnerable until phase 2". Measured in room 157 over 600
 * frames: once Death's entrance is over his body holds +0x72 = 0x07 (bit 2 set: it cannot be hit) for the whole
 * fight while his scythe drops to 0x01, and an enemy still spawning holds the bit until it is on its feet.
 * SM_MUT_HIT_ANY is the old way, and his body's 2444 HP falls to her beam again. */
/* m5 36 (the lead, 2026-11-15: "Yes, I've noticed that and it does seem important"): what the player's attack
 * may reach is the entity's **own** box, and Aria reads it from the hitbox table (cvaos sub_08041BDC calls
 * sub_080417A0 with 0x03001A5C + 8 * ent[0x73], which is the entry's second four bytes; its first four are the
 * entity's own attack box, as sub_08041864 shows by comparing one entity's +0 with another's +4). The four
 * bytes are an x offset and a y offset (both signed) and then a width and a height, laid out from the entity's
 * position at +0x42/+0x46 and mirrored by +0x58 bit 6 across and bit 7 down; a width or height of exactly 1 is
 * Aria's own "no box". Read in full from the ROM, those are the edges: left = x + dx, right = left + w - 1.
 *
 * Until here every entity was given the same 16 x 32 box about its position, which was both too small and in
 * the wrong place: measured (tools/spikes/samus-castle/hitboxes.py), the 240 HP enemy of 00-10 is 44 x 52 and
 * she could only reach a 16 px column of it, 00-05's small flyers are 4 x 4 and she could hit them from 30 px
 * away, and 00-09's is 31 px tall but sits 15 px lower than the assumed box.
 * SM_MUT_BOX_16x32 is the samus-boxes check's breakage. */
#define HITBOX_TABLE   0x03001A58u                     /* cvaos: 8 bytes an entry, +0 its attack, +4 its hurt */

/* The lead's sixth play report (2026-11-16): the Arena's and Top Floor's treasure chests (special object 0x21,
 * cvaos Object21Update), the wrecking balls (0x13), Big Golem's shield and Graham "intangible". Each of them takes the
 * player's attack the way an enemy does (its update calls Aria's collision step, sub_080421AC, which calls its +0x80
 * handler), but with no HP of its own, and the pass took only entities with HP. Now an entity with no HP is reached
 * too when it has a hit handler, is not an Aria enemy by its own id (a dying enemy keeps its handler), and is not one
 * of the breakables candles.c already answers for (large candles, torches, walls); its handler decides, as for
 * Soma's weapon. SM_MUT_HP_ONLY (a check's breakage) is the rule of before. */
extern void sm_aria_bigcandle_update(u8 *e);
extern void sm_aria_torch_update(u8 *e);
extern void sm_aria_wall_update(u8 *e);
extern u32 sf_enemy(u32 ent);                            /* freeze.c: an Aria enemy by its id's own update */

/* The lead (2026-11-15, of Galamoth's gate: "Maybe freezing him could work though? that could be cool"; 2026-11-16,
 * "Yes"). Chronomage (enemy 0x28, only in 04-02) rewinds the hero to 04-04 when he comes within 111 px of him (cvaos
 * sub_080B6D68, sub_080B6DEC: a TeleportPlayer after his wind-up) unless the hero has the time-stop ability (Galamoth;
 * Aria's ability bits, 0x02013396, bit 5), which she never has: in the playtest mode Galamoth's canister is her Ice
 * Beam. Measured in 04-02 (tools/spikes/samus-mode/roomwalk.py): the rewind takes her as it takes Soma. He keeps
 * +0x72 bit 2, out of the player's reach, so nothing of hers touched him. Now her pass reaches him, and only a
 * freezing shot does anything there: it freezes him without a hit (his update is held while he is frozen, so he
 * cannot rewind; freeze.c), and any other shot goes through as before. SM_MUT_CHRONO_IMMUNE is the check's breakage. */
#define CHRONOMAGE     0x28
static u32 chronomage(u32 ent)
{
#ifdef SM_MUT_CHRONO_IMMUNE
    (void)ent;
    return 0;
#else
    return *(volatile u8 *)(ent + 0x36) == CHRONOMAGE && sf_enemy(ent);
#endif
}

/* The lead, 2026-11-16: "Graham still only takes one hit before becoming undamageable". +0x2D is Aria's damage flash
 * (the hit sets it to 8; its draw code tests the low four bits), which her pass takes as "just hit, not yet again".
 * Aria's own collision step never reads it (an enemy remembers the ids of the last three attacks that hit it, +0x74
 * to +0x76), and Graham's update never counts it down: measured in 09-04, 8 from her first hit on for the whole
 * fight, so he took one hit (1500 -> 1499) and no more. Now a flash holds her off for Aria's own 8 frames after her
 * last hit on that slot and no longer. SM_MUT_FLASH_HOLDS is the check's breakage (the rule of before). */
static u32 enemy_box(u32 e, s32 *x0, s32 *y0, s32 *x1, s32 *y1)
{
    u32 ent = 0x020004E4u + e * 0x84, fn = *(volatile u32 *)ent;
    s32 ex, ey;
    if (!fn)
        return 0;
#ifdef SM_MUT_FLASH_HOLDS
    if (*(volatile u8 *)(ent + 0x2D))
        return 0;
#else
    if (*(volatile u8 *)(ent + 0x2D) && (u8)(PASS_TICK - *flash_of(e)) < FLASH_FRAMES)
        return 0;
#endif
#ifndef SM_MUT_HIT_DYING
    /* Lane PA (m15-playtest-castle.md 2.2; the lead, 2026-11-23: "Many Screw Attack multi hit kills in the castle
     * causing crashes"): an entity whose HP is below 0 is dying, and nothing of hers reaches it. Aria's own player
     * attack reaches an enemy only through the enemy's update calling Aria's collision step (vanilla 0x080421AC, m5 30),
     * and a death changes the update to the death's own routine, which sets +0x72 bit 2 in its first frame (measured:
     * a zombie in 00-03, update 0x0887A9ED, +0x72 5). Her pass, which runs before the enemies' updates, saw such a body
     * in that one frame as an object with a hit handler (its update no longer its table's, so not an enemy by sf_enemy)
     * and hit it again: its HP -131 and its handler called a second time, a frame after her kill (tools/spikes/
     * pa-castle/dying.py). A part with no HP of its own holds 0 (nothing takes it lower: its handler passes the hit to
     * its body), so a part stays reachable. SM_MUT_HIT_DYING is the samus-screw-spree check's breakage. */
    if (*(volatile s16 *)(ent + 0x34) < 0)
        return 0;
    /* And a part of a dying body: an Arc Demon's orbs (HP 0, a handler of their own) hand her hit to the demon, which
     * took it at -70 and went to -184 (measured: samus-screw-spree, 07-25). A part names its body at +0x1C (DSVEdit;
     * freeze.c sf_freezable reads it the same way); likewise a part whose body's slot is empty (m15 2.3). */
    if (*(volatile s16 *)(ent + 0x34) == 0) {
        u32 body = *(volatile u32 *)(ent + 0x1C);
        if (body >= 0x020004E4u + 0x1Bu * 0x84u && body < 0x020004E4u + 0xD0u * 0x84u && !((body - 0x020004E4u) % 0x84u)
            && (!*(volatile u32 *)body || *(volatile s16 *)(body + 0x34) < 0))
            return 0;                                  /* (and the lead, 2026-11-24: "Creaking Skull's head is still
                                                        * shootable after death": once the skull's body is gone, its
                                                        * slot empty, its bones stay, HP 0 and a handler each, their
                                                        * +0x1C on the empty slot; one of them took her shots) */
    }
#endif
    if (*(volatile s16 *)(ent + 0x34) <= 0) {
#ifdef SM_MUT_HP_ONLY
        return 0;
#else
        if (!*(volatile u32 *)(ent + 0x80) || fn == (u32)sm_aria_bigcandle_update || fn == (u32)sm_aria_torch_update
            || fn == (u32)sm_aria_wall_update || sf_enemy(ent))
            return 0;
#endif
    }
#ifndef SM_MUT_SHOT_SHIELD
    /* Lane GA, batch 14 (the lead, 2026-11-26: "MIssiles don't seem to do damage to Graham phase 3";
     * docs/design/m14-goal-castle.md 5.3): an entity with HP but no hit handler (+0x80) takes nothing from a hit of
     * hers (hit_enemy has no handler to call) and shows nothing, as it takes and shows nothing from Aria's own attack,
     * which reaches an enemy only through its handler. Graham's second form is one: its body (enemy 0x6F, update
     * vanilla 0x080D5DF4, HP 5000, defence 80) covers his core (the part with the handler, sub_080D5E44, HP 2000,
     * defence 110), so a missile fired at the core struck the body first and ended there, while her plasma beam went
     * through it to the core (measured: tools/spikes/goal-castle/graham_missiles.py). Such an entity no longer stops a
     * shot: her shots pass it, as Soma's do. No damage changes anywhere. SM_MUT_SHOT_SHIELD (the
     * samus-graham-core check's breakage): it stops them again. */
    else if (!*(volatile u32 *)(ent + 0x80))
        return 0;
#endif
#ifndef SM_MUT_HIT_ANY
    if ((*(volatile u8 *)(ent + 0x72) & 4) && !chronomage(ent))
        return 0;                                      /* Aria's own gate: the player's attack cannot reach it */
#endif
    ex = *(volatile s16 *)(ent + 0x42) + CAM_X;
    ey = *(volatile s16 *)(ent + 0x46) + CAM_Y;
#ifdef SM_MUT_BOX_16x32
    *x0 = ex - 8; *x1 = ex + 8; *y0 = ey - 32; *y1 = ey;
#else
    {
        volatile const u8 *b = (volatile const u8 *)(HITBOX_TABLE + 8u * F8(ent + 0x73) + 4u);
        u32 flip = F8(ent + 0x58);
        s32 w = b[2], h = b[3];
        if (w == 1 || h == 1)                          /* Aria's own: that entry is no box at all */
            return 0;
        if (flip & 0x40) {
            *x1 = ex - (s32)(signed char)b[0];
            *x0 = *x1 - w + 1;
        } else {
            *x0 = ex + (s32)(signed char)b[0];
            *x1 = *x0 + w - 1;
        }
        if (flip & 0x80) {
            *y1 = ey - (s32)(signed char)b[1];
            *y0 = *y1 - h + 1;
        } else {
            *y0 = ey + (s32)(signed char)b[1];
            *y1 = *y0 + h - 1;
        }
    }
#endif
    return ent;
}

/* m5 48 (the slowdown pass, m5-samus-speed.md 10): the pass's two loops, run from IWRAM as ARM code when the image is
 * in place (iwram.h), from the cartridge otherwise; each is one body, so both copies do exactly the same. The walk
 * gathers the room's entities that can be hit, the box loop finds the next box a shot's reach meets. */
IW_BODY u32 hit_live_body(u8 *live, u32 all)
{
    u32 e, ne = 0;
    const volatile u8 *ent = (const volatile u8 *)(0x020004E4u + 0x1B * 0x84);
    for (e = 0x1B; e <= 0x48; e++, ent += 0x84)
        if (all || (*(const volatile u32 *)ent && (*(const volatile s16 *)(ent + 0x34) > 0
                                                  || (*(const volatile u32 *)(ent + 0x80) && !(ent[0x72] & 4)))))
            live[ne++] = (u8)e;
    return ne;
}
IW_FN u32 hit_live_iw(u8 *live, u32 all) { return hit_live_body(live, all); }
static u32 hit_live_rom(u8 *live, u32 all) { return hit_live_body(live, all); }

/* The lead, 2026-11-16: "Legion corpse spawns hurt Samus but can't be damaged". Legion makes his corpses (enemy
 * 0x6C, 200 HP, update cvaos sub_0809F410, hit handler sub_0809F6E0) with EntityCreateInRange(0x49, 0xCF), and
 * the pass walked only 0x1B-0x48 (measured: corpses in slots 0x4B-0x56). Soma's attack reaches them through each
 * one's own update. Past 0x48 the pass now takes an entity with HP of its own, while there is room in the list
 * (from the cartridge: the IWRAM walk has no room left). SM_MUT_LOW_SLOTS is the check's breakage (the walk of
 * before).
 * Lane GA, batch 14 (the lead, 2026-11-26: "Chaos mini-orbs were really hard to hit when shooting with a fully
 * upgraded beam"; docs/design/m14-goal-castle.md 5.4): and, as the walk of 0x1B-0x48 does, an entity with a hit
 * handler that Aria's own gate lets the player reach (+0x72 bit 2 clear), HP or not. Chaos's red statue makes its
 * three shots, the small orbs (update cvaos sub_080A33B8, hit handler sub_080A3504, HP 0, +0x72 1), in slots past
 * 0x48, and the pass never took them: no shot of hers could hit one (measured: tools/spikes/goal-castle/
 * chaos_kinds.py, 0 hits of 30 with a plain beam and with every beam). SM_MUT_HIGH_HP_ONLY (the samus-chaos-orbs
 * check's breakage): HP only, as before. */
static u32 high_hittable(const u8 *x)
{
#ifdef SM_MUT_HIGH_HP_ONLY
    return *(const u32 *)x && *(const s16 *)(x + 0x34) > 0;
#else
    return *(const u32 *)x && (*(const s16 *)(x + 0x34) > 0 || (*(const u32 *)(x + 0x80) && !(x[0x72] & 4)));
#endif
}

static u32 high_live(u8 *live, u32 ne)
{
#ifndef SM_MUT_LOW_SLOTS
    /* Walking all 135 of them every frame cost the pass 3 scanlines (samus-speed-mars-demo: 5.9 -> 8.8), so 6 of
     * them are looked at each frame (all in 23 frames, HIGH_POS the place) into HIGH_MASK, a bit a slot for an
     * entity with HP, HIGH_N the bits set; and each frame only the slots it names are taken, each asked again. A new
     * one is reached at most 23 frames after it is made. */
    u8 *mask = (u8 *)HIGH_MASK;
    u32 pos = HIGH_POS, b = pos * 6, b1 = b + 6, i, m, bit, n = HIGH_N;
    const u8 *x = (const u8 *)(0x020004E4u + (0x49 + b) * 0x84);
    HIGH_POS = (u8)(pos >= 22 ? 0 : pos + 1);
    if (b1 > SLOT_LAST + 1 - 0x49)
        b1 = SLOT_LAST + 1 - 0x49;
    for (; b < b1; b++, x += 0x84) {
        bit = 1u << (b & 7);
        m = mask[b >> 3];
        if (high_hittable(x)) {
            if (!(m & bit)) {
                mask[b >> 3] = (u8)(m | bit);
                n++;
            }
        } else if (m & bit) {
            mask[b >> 3] = (u8)(m & ~bit);
            n--;
        }
    }
    HIGH_N = (u8)n;
    for (i = 0; n && i < 17 && ne < LIVE_MAX; i++) {
        if (!(m = mask[i]))
            continue;
        for (b = 0; b < 8 && ne < LIVE_MAX; b++) {
            x = (const u8 *)(0x020004E4u + (0x49 + i * 8 + b) * 0x84);
            if (((m >> b) & 1) && high_hittable(x))
                live[ne++] = (u8)(0x49 + i * 8 + b);
        }
    }
#endif
    return ne;
}

/* The first j from j0 whose box the reach x0..x1, y0..y1 meets (ne if none): the pass's own test, unchanged. */
IW_BODY u32 hit_reach_body(s16 (*box)[4], u32 j, u32 ne, s32 x0, s32 y0, s32 x1, s32 y1)
{
    for (; j < ne; j++)
        if (!(x1 < box[j][0] || x0 > box[j][2] || y1 < box[j][1] || y0 > box[j][3]))
            break;
    return j;
}
IW_FN u32 hit_reach_iw(s16 (*box)[4], u32 j, u32 ne, s32 x0, s32 y0, s32 x1, s32 y1)
{
    return hit_reach_body(box, j, ne, x0, y0, x1, y1);
}
static u32 hit_reach_rom(s16 (*box)[4], u32 j, u32 ne, s32 x0, s32 y0, s32 x1, s32 y1)
{
    return hit_reach_body(box, j, ne, x0, y0, x1, y1);
}

/* m7: Fusion's charged diffusion missile on a sprite (mf ProjectileDiffusionMissileHitSprite, the spawnFlakes
 * branch; MARS's combined missile hit does the same): its explosion, the missile kept as the flakes' invisible
 * centre (stage 3, no longer able to hit, not drawn; Fusion's own handler ends it after 120 frames) and four flakes
 * made as ProjectileInitSecondary makes them, a quarter turn apart, in her own projectile table (her buffer: the
 * pass runs outside the swap). Fusion's own code takes them from there inside her next update. The explosion is
 * the plain diffusion one (11), as sw_projectile_update shows the charged one (12), whose particle code calls a
 * music routine that is not swapped in. Until here her hit pass ended the missile, and no flake was ever made by
 * a hit in the castle. */
static void burst(volatile u8 *pr)
{
    u32 k, n = 0, y = *(volatile u16 *)(pr + 0x08), x = *(volatile u16 *)(pr + 0x0A);
    particle(y, x, 11);
    pr[0x12] = 3;                                      /* CHARGED_DIFFUSION_MISSILE_STAGE_DIFFUSION_FLAKES */
    pr[0x1E] = 0;
    pr[0] = (u8)((pr[0] & ~0x10u) | 0x04);             /* not CAN_AFFECT_ENVIRONMENT; NOT_DRAWN */
    for (k = 0; k < 16 && n < 4; k++) {
        volatile u8 *q = (volatile u8 *)(SAMUS_BUF + 0x960 + k * 0x20);
        if (q[0] & 1)
            continue;
        q[0] = 0x07;                                   /* EXISTS | ON_SCREEN | NOT_DRAWN */
        q[0x0F] = 18;                                  /* PROJ_TYPE_DIFFUSION_FLAKE */
        *(volatile u16 *)(q + 0x08) = (u16)y;
        *(volatile u16 *)(q + 0x0A) = (u16)x;
        q[0x12] = 0;
        q[0x11] = 0;
        q[0x13] = (u8)(n * 0x40);                      /* Q_8_8(0.f), (0.25f), (0.5f), (0.75f) */
        q[0x1E] = 0;
        q[0x10] = 0;                                   /* KEY_NONE */
        q[0x1F] = pr[0x1F];                            /* its primaryProjectileSlot */
        n++;
    }
    sf_burst();                                        /* freeze.c counts them */
}

/* Lane PA (the lead, 2026-11-22: "Make Aria bosses immune to Screw Attack, except for the first 4 mob enemies (Creaking
 * Skull, Manticore, Great Armor, Big Golem)"; docs/design/m15-playtest-castle.md 3). Aria's bosses are enemy ids
 * 0x6A-0x70 (Headhunter, Death, Legion, Balore, Julius, Graham, Chaos: the lead's diamondsoul rom-facts.json "bosses"
 * and the enemy table's last seven); the four the lead exempts are ordinary enemy ids (0x21, 0x36, 0x3C, 0x45) that the
 * castle also places as foes elsewhere. A boss's parts carry its id (measured: Death's scythe 0x6B, Manticore's parts
 * 0x36, tools/spikes/pa-castle/scan.py), and a part with no HP of its own passes a hit on to its boss; so while a boss
 * (an Aria enemy by its id's own update, id 0x6A or more) is in the pass, her Screw Attack (pose 30) reaches neither
 * an entity with a boss's id nor one with no HP. Her shots, bombs and power bombs are unchanged.
 * The lead's answer 8 (2026-11-22, "Yes, Yes"; m15-playtest-castle.md 3.1): the same for every contact attack of hers
 * (the pseudo screw, the shinespark, the Speed Booster: the whole branch below), and a boss's touch hurts her while she
 * screws: in such a room her contact poses no longer hold Aria's invulnerability counter up (CONTACT_HOLD), so Aria's
 * own collision step decides each touch, as it does for Soma. SM_MUT_SCREW_BOSSES is the checks' breakage (the bosses
 * take every contact again and she is held as before); SM_MUT_BOSS_HOLD keeps the immunity but holds her as before. */
#define BOSS_ID0       0x6Au
static u32 screw_boss_room(const u8 *live, u32 ne)
{
#ifdef SM_MUT_SCREW_BOSSES
    (void)live;
    (void)ne;
    return 0;
#else
    u32 j;
    for (j = 0; j < ne; j++) {
        u32 ent = 0x020004E4u + live[j] * 0x84u;
        if (F8(ent + 0x36) >= BOSS_ID0 && sf_enemy(ent))
            return 1;
    }
    return 0;
#endif
}

static u32 screw_immune(u32 ent)
{
    return F8(ent + 0x36) >= BOSS_ID0 || *(volatile s16 *)(ent + 0x34) <= 0;
}

void sw_hit_pass(u8 *player)
{
    u32 i, e, j, ne = 0, ent, fast, rule, pose = F8(SB(gSamusData + 1));
    s32 x0, y0, x1, y1;
    u8 live[LIVE_MAX];
    s16 box[LIVE_MAX][4];                              /* m5: x0, y0, x1, y1 of live[j] at the start of the pass */
    u32 contact = !(W8(0x2F) & T_NOCONTACT) && (pose == 30 || pose == 36 || F8(SB(gSamusData + 6)));
    u32 pseudo = 0, pseudo_hits = 0;

    PASS_TICK++;
#ifndef SM_MUT_NO_PSEUDO_SCREW
    if (!contact && !(W8(0x2F) & T_NOCONTACT) && (pose == 0x0A || pose == 0x0B || pose == 0x15 || pose == 0x16
                                                 || pose == 0x1D)
        && F8(SB(gSamusData + 0x0C)) >= CHARGE_THRESHOLD)
        pseudo = pseudo_damage();
#endif                                       /* once a frame: enemy_box's flash rule */
    /* Verifier, stage 4: the room's entities that can be hit at all (update pointer set, HP > 0) are gathered once
     * a frame, and only when something of hers can hit. m4 walked all 46 slots again for every projectile: measured
     * 45 scanlines of 228 with nine beam parts alive (three shots of the seed's beam), which with the rest of her
     * update put the castle at half speed whenever she fired among enemies (m4-samus-weapons.md, Independent
     * verification). Each test below still reads the entity itself (enemy_box), so an enemy hurt or killed earlier
     * in the same pass is treated exactly as before. */
    for (i = 0; i < 16 && !contact; i++) {
        volatile u8 *pr = (volatile u8 *)(SAMUS_BUF + 0x960 + i * 0x20);
        contact = (pr[0] & 1) && pr[0x0F] != 17;
    }
    if (!contact && !pseudo && !(W8(0) && W8(0) <= 3))
        return;
    contact = !(W8(0x2F) & T_NOCONTACT) && (pose == 30 || pose == 36 || F8(SB(gSamusData + 6)));
    /* T_ALLPROJ is the test switch for the pass as stage 4 was merged (samus-events): then its loops run from the
     * cartridge as they did, so that the comparison still measures what the stage 4 repair saved. */
    fast = sm_iw_ok() && !(W8(0x2F) & T_ALLPROJ);
    ne = IW_PICK(fast, hit_live_iw, hit_live_rom)(live, (W8(0x2F) & T_ALLPROJ) != 0);
    ne = high_live(live, ne);
    /* m5 (the castle's slow motion, m5-samus-speed.md 8): each live enemy's box once a frame, on the stack. Nothing
     * moves an enemy during the pass, so a shot is tested against these first, and enemy_box (its HP and flashing as
     * they are now, after the hits earlier in the pass) is read only for a box the shot reaches: the same hits as
     * reading it for every pair (measured: 10.3 scanlines with three beam shots alive, 3.8 standing). An enemy that
     * cannot be hit at the start of the pass stays so through it. */
    for (j = 0; j < ne; j++) {
        if (!enemy_box(live[j], &x0, &y0, &x1, &y1)) {
            box[j][0] = 0x7FFF;                        /* never reached */
            box[j][2] = -0x7FFF;
            continue;
        }
        box[j][0] = (s16)x0; box[j][1] = (s16)y0; box[j][2] = (s16)x1; box[j][3] = (s16)y1;
        /* m5 36, for the samus-boxes check: the box the pass is using for one chosen slot, so that a check can
         * hold it against the entry Aria's own test reads (+0x88 the slot it wants, +0x8A..+0x91 the box,
         * +0x84 how many times it was published). Four stores on the frames she has something alive. */
        if (live[j] == W8(0x88)) {
            W16(0x8A) = (u16)(s16)x0; W16(0x8C) = (u16)(s16)y0;
            W16(0x8E) = (u16)(s16)x1; W16(0x90) = (u16)(s16)y1;
            W32(0x84)++;
        }
    }

    /* Lane GA, batch 14 (the lead, 2026-11-26: "I was talking about the small blue homing orbs on Chaos phase 2";
     * docs/design/m14-goal-castle.md 5.6): a shot reaches what its own box meets, as in Fusion (mf
     * ProjectileCheckHittingSprite: the projectile's hitboxTop/Bottom/Left/Right, +0x16-+0x1C, sub-pixels, against
     * the sprite's box), not what its centre point lies in. Her beam's box is 5 px each way (MARS's, measured); Chaos's
     * small homing orbs (cvaos sub_080A537C) have a 6 x 6 box, which a point had to land in on the frame it passed:
     * measured, no shot of any beam hit one in 900 frames of his second phase (tools/spikes/goal-castle/chaos2_orbs.py).
     * The bomb and the flare keep their fixed reach. And with nothing in the room to hit, no shot is looked at.
     * SM_MUT_SHOT_POINT (the samus-chaos2-orbs check's breakage): the centre point, as before. */
    for (i = 0; i < 16 && ne; i++) {
        volatile u8 *pr = (volatile u8 *)(SAMUS_BUF + 0x960 + i * 0x20);
        u32 t = pr[0x0F];
        s32 px, py, sx0, sy0, sx1, sy1;
        if (!(pr[0] & 1) || t == 17)
            continue;                                  /* a laid power bomb hurts nothing: its blast does */
        px = *(volatile u16 *)(pr + 0x0A) / 4 - X_OFF;
        py = *(volatile u16 *)(pr + 0x08) / 4;
        if (t == 16) {
            /* A bomb hurts only on the frame it goes off (Fusion: the exploding stage with "can affect the
             * environment" set, cleared one frame later), in the reach of its explosion: 16 px each way. */
            if (pr[0x12] != 3 || !(pr[0] & 0x10) || (W8(0x2F) & T_NOBLAST))
                continue;
            sx0 = px - 16; sx1 = px + 16; sy0 = py - 16; sy1 = py + 16;
        } else if (t == 15) {
            sx0 = px - 16; sx1 = px + 16; sy0 = py - 16; sy1 = py + 16;   /* the flare: one block each way */
        } else if ((t == 14 || t == 18) && !(pr[0] & 0x10))
            continue;                                  /* m7: Fusion hits only with a projectile that can affect
                                                        * its surroundings (mf ProjectileCheckHittingSprite: EXISTS
                                                        * and CAN_AFFECT_ENVIRONMENT): a charged diffusion missile
                                                        * that has burst into flakes is their invisible centre, and a
                                                        * flake not yet set up has no box */
        else {
#ifdef SM_MUT_SHOT_POINT
            sx0 = sx1 = px; sy0 = sy1 = py;
#else
            sx0 = px + *(volatile s16 *)(pr + 0x1A) / 4; sx1 = px + *(volatile s16 *)(pr + 0x1C) / 4;
            sy0 = py + *(volatile s16 *)(pr + 0x16) / 4; sy1 = py + *(volatile s16 *)(pr + 0x18) / 4;
#endif
        }
        rule = ice_rule(t);
        for (j = 0; ; j++) {
            j = IW_PICK(fast, hit_reach_iw, hit_reach_rom)(box, j, ne, sx0, sy0, sx1, sy1);
            if (j >= ne)
                break;
            e = live[j];
            if (!(ent = enemy_box(e, &x0, &y0, &x1, &y1)))
                continue;
            if (sx1 < x0 || sx0 > x1 || sy1 < y0 || sy0 > y1)
                continue;
            if ((*(volatile u8 *)(ent + 0x72) & 4) && chronomage(ent)) {
                /* out of the player's reach by Aria's own bit: only her ice holds him (above) */
                if (rule == ICE_NONE || sf_frozen(ent) || !sf_freezable(ent))
                    continue;
                sf_freeze(ent);
                CTL[0x47] = (u8)e;
                if (rule == ICE_FLAKE || pierces(t))
                    continue;
                pr[0] = 0;                             /* the shot ends on him */
                break;
            }
            if (rule == ICE_FLAKE) {
                /* mf ProjectileDiffusionFlakeHitSprite: a flake touches only an enemy that can be frozen and is
                 * not yet, takes 1 from it (here through Aria's own step), never kills it, freezes it, and goes on:
                 * no branch of Fusion's ends the flake or makes a spark. */
                if (sf_frozen(ent) || !sf_freezable(ent))
                    continue;
                hit_saving(ent, damage_of(t), t);
                after_hit(ent, rule);
                CTL[0x47] = (u8)e;
                W32(0x1C)++;
                continue;
            }
            if (rule == ICE_MISSILE && !sf_frozen(ent) && sf_freezable(ent))
                hit_saving(ent, damage_of(t), t);      /* m7: a kill would leave it at 1 HP, frozen */
            else
                hit_enemy(ent, damage_of(t), t);
            after_hit(ent, rule);                      /* m7: frozen (again), or its death runs */
            CTL[0x47] = (u8)e;
            if (t == 16) {
                W32(0x18)++;
                continue;                              /* one explosion reaches every enemy in its box */
            }
            W32(0x1C)++;
            if (t == 15)
                continue;
            /* A shot that goes through hurts every enemy it is inside, this frame and every frame it stays
             * inside them, which is what makes a larger enemy take more from it; and it makes no hit spark,
             * because Fusion's own piercing hit makes its piercing debris instead (mf
             * ProjectilePlasmaBeamHitSprite calls ProjectileRandomSpriteDebrisPiercing and no ParticleSet, read).
             * Leaving the spark out is also what keeps a shot that stays alive among enemies cheap. */
            if (pierces(t))
                continue;
            if (t == 14) {
                burst(pr);                             /* m7: the charged diffusion missile bursts into flakes */
                break;
            }
            particle(*(volatile u16 *)(pr + 0x08), *(volatile u16 *)(pr + 0x0A),
                     t >= 10 ? (t == 10 ? 8 : t == 11 ? 9 : t == 12 ? 10 : 11) : (t % 5 == 0 ? 3 : t % 5 == 1 ? 4 :
                     t % 5 == 2 ? 5 : 6));
            pr[0] = 0;
            break;
        }
    }

    /* The power bomb's blast: Fusion's box (the axis x 7.6 sub-pixels each way across, x 3.8 up and down), every
     * enemy in it once per blast, Fusion's 50. */
    if (W8(0) && W8(0) <= 3 && !(W8(0x2F) & T_NOBLAST)) {
        s32 hx = (s32)W8(1) * 19 / 10, hy = (s32)W8(1) * 19 / 20, bx = WS16(4), by = WS16(6);
        for (j = 0; j < ne; j++) {
            u32 bit;
            volatile u32 *m = blast_bits(e = live[j], &bit);
            if ((*m >> bit) & 1)
                continue;
            if (!(ent = enemy_box(e, &x0, &y0, &x1, &y1)))
                continue;
            if (bx + hx < x0 || bx - hx > x1 || by + hy < y0 || by - hy > y1)
                continue;
            *m |= 1u << (bit & 31);
            hit_enemy(ent, shot_damage[17], 17);
            after_hit(ent, ICE_NONE);                  /* m7: a frozen one it kills dies */
            CTL[0x47] = (u8)e;
            W32(0x20)++;
        }
    }

    /* Contact in a damaging pose (mf SpriteUtilCheckSamusDamagingPose: Screw Attack 30, shinespark 36, or the Speed
     * Booster counter running): the enemy is hurt and she is not. Aria's own invulnerability counter of the player
     * (slot 0 +0x1E, kept by samus.c) is held up, so Aria's DamagePlayer does not take the contact. */
    if (contact || pseudo) {
        s32 sx = F16(SB(gSamusData + 0x16)) / 4 - X_OFF, sy = F16(SB(gSamusData + 0x18)) / 4;
        u32 boss = screw_boss_room(live, ne);
#ifndef SM_MUT_BOSS_HOLD
        if (boss)
            CONTACT_HELD = 0;                           /* lane PA: a boss's touch hurts her (above) */
        else
#endif
        if (player[0x1E] <= CONTACT_HOLD) {             /* m5 32: ours alone, and the spikes may look past it */
            CONTACT_HELD = 1;
            player[0x1E] = (u8)CONTACT_HOLD;
        } else
            CONTACT_HELD = 0;                           /* Aria's own invulnerability is longer: it stands */
        for (j = 0; j < ne; j++) {
            e = live[j];
            if (!(ent = enemy_box(e, &x0, &y0, &x1, &y1)))
                continue;
            if (sx + 12 < x0 || sx - 12 > x1 || sy < y0 || sy - 40 > y1)
                continue;
            if (boss && screw_immune(ent))
                continue;                              /* lane PA: a boss and its parts take no contact of hers */
            if (pseudo) {
                hit_enemy(ent, pseudo, T_PSEUDO);      /* (Fusion's debris particle, 0x40, on any hit) */
                particle((u32)(((y0 + y1) / 2) * 4), (u32)((((x0 + x1) / 2) + X_OFF) * 4), 0x40);
                pseudo_hits++;
            } else if (hit_enemy(ent, CONTACT_DAMAGE, 0x100 | pose))
                particle((u32)(((y0 + y1) / 2) * 4), (u32)((((x0 + x1) / 2) + X_OFF) * 4),
                         pose == 30 ? 0x3D : pose == 36 ? 0x3F : 0x3E);   /* m5 36: its own box's middle */
            after_hit(ent, ICE_NONE);                  /* m7: a frozen one it kills dies */
            CTL[0x47] = (u8)e;
            W32(0x14)++;
        }
        if (pseudo_hits) {
            F8(SB(gSamusData + 0x0C)) = 0;             /* mf: the charge is spent; a survivor's contact is next */
            PSEUDO_HITS++;
        }
    }
}

/* ---- drawing (the draw hook, in VBlank) ---- */
static u32 pal_of(u32 fusion_row)
{
    return fusion_row == 0 ? PAL_BODY : fusion_row == 1 ? PAL_ROW1 : fusion_row == 3 ? PAL_ROW3 :
           fusion_row == 4 ? PAL_ROW4 : SAMUS_PROJ_PAL;
}


/* Her OAM list for this frame: entries on tiles below 0xC0 pass as they are; an entry on the common sheet (0xC0-0x1FF)
 * has its tiles copied from the ROM's sheet into the 32 cells (16 columns by 2 rows of OBJ tiles, 0x3D0 and 0x3F0).
 * m5 (the castle's slow motion, docs/design/m5-samus-speed.md 8): written into the caller's buffer (on the stack,
 * IWRAM: three halfwords an entry, attr2 already on Aria's tiles and rows with Fusion's priority bits kept), and an
 * entry up to 16 tiles wide and 2 tall goes into the cells as a block of its own shape (OBJ VRAM is laid out in two
 * dimensions, 32 tiles a row, in Fusion and Aria alike), so it stays one entry: one copy per row of tiles, the flips
 * the hardware's. Measured before: every tile was an entry of its own with its own search and copy, about 41 tiles a
 * frame with three beam shots and their ice trails, 11.6 scanlines in this function, and as many more entries to
 * place. Entries that use the same tiles share a block. An entry taller than 2 tiles or reaching past the sheet is
 * split per tile as before (cells shared by tile). Each cell's tag (WPN+0x40, the Fusion tile it holds) and the count
 * of cells up to the last one used (+0x2C) are kept for the samus-weapons check. Returns the number of entries. */
static const u8 pal_tab[16] = {PAL_BODY, PAL_ROW1, SAMUS_PROJ_PAL, PAL_ROW3, PAL_ROW4, SAMUS_PROJ_PAL, SAMUS_PROJ_PAL,
                               SAMUS_PROJ_PAL, SAMUS_PROJ_PAL, SAMUS_PROJ_PAL, SAMUS_PROJ_PAL, SAMUS_PROJ_PAL,
                               SAMUS_PROJ_PAL, SAMUS_PROJ_PAL, SAMUS_PROJ_PAL, SAMUS_PROJ_PAL};

static const u8 oam_wh[3][4][2] = {{{1, 1}, {2, 2}, {4, 4}, {8, 8}}, {{2, 1}, {4, 1}, {4, 2}, {8, 4}},
                                   {{1, 2}, {1, 4}, {2, 4}, {4, 8}}};

IW_BODY u32 oam_body(volatile u16 *src, u32 n, u16 *out)
{
    const u8 (*wh)[4][2] = oam_wh;
    u32 i, m = 0, drop = 0, used = 0, nblk = 0, nosplit = W8(0x2F) & T_NOSPLIT, col0 = 0, col1 = 0;
    u16 tag[CELLS];                                    /* the Fusion tile in each cell this frame, 0xFFFF free */
    u16 bkey[16], bcell[16];                           /* blocks this frame: first tile | size << 10, their cell */
    for (i = 0; i < CELLS; i++)
        tag[i] = 0xFFFF;
    for (i = 0; i < n; i++, src += 4) {
        u32 a0 = src[0], a1 = src[1], a2 = src[2];
        u32 t = a2 & 0x3FF, w, h, x, y, c, pal, key;
        if (t < 0xC0 || t >= 0x200 || (a0 & 0x100) || (a0 >> 14) == 3 || nosplit) {
            if (m >= OAM_MAX) {
                drop++;
                continue;
            }
            if (t < 0x200) {                           /* Fusion's tiles and rows to Aria's */
                /* m5 25: her projectile window is four strips of sixteen, so a sprite whose run of tiles
                 * crossed a strip's right edge would be torn. None of her weapons does (measured, and the
                 * count below is judged to stay 0); it is counted rather than assumed. */
                if ((t & 15u) + wh[a0 >> 14][a1 >> 14][0] > 16u)
                    W32(0x80)++;                       /* body sprites as well as projectiles (m5 28) */
                a2 = (t < 0x80 ? DRAW_MAP(t) : PROJ_MAP(t - 0x80)) | (a2 & 0x0C00) |
                     ((u32)pal_tab[a2 >> 12] << 12);
            }
            out[m * 3] = (u16)a0;
            out[m * 3 + 1] = (u16)a1;
            out[m * 3 + 2] = (u16)a2;
            m++;
            continue;
        }
        w = wh[a0 >> 14][a1 >> 14][0];
        h = wh[a0 >> 14][a1 >> 14][1];
        pal = ((u32)pal_tab[a2 >> 12] << 12) | (a2 & 0x0C00);
        if (h <= 2 && t + (h - 1) * 32 + w - 1 < 0x200 && m < OAM_MAX) {
            /* as one block */
            key = t | ((a0 >> 14) << 10) | ((a1 >> 14) << 12);
            for (c = 0; c < nblk && bkey[c] != key; c++)
                ;
            if (c < nblk)
                c = bcell[c];
            else {
                if (h == 2) {
                    c = col0 > col1 ? col0 : col1;
                    if (c + w > 16)
                        c = CELLS;
                    else
                        col0 = col1 = c + w;
                } else if (col0 + w <= 16 && col0 <= col1) {
                    c = col0;
                    col0 += w;
                } else if (col1 + w <= 16) {
                    c = 16 + col1;
                    col1 += w;
                } else if (col0 + w <= 16) {
                    c = col0;
                    col0 += w;
                } else
                    c = CELLS;
                if (c < CELLS) {
                    for (y = 0; y < h; y++) {
                        iw_dma32((u32)sm_common_gfx + (t + y * 32 - 0x40) * 32,
                                 0x06010000u + CELL_TILE(c + y * 16) * 32, w * 32);
                        for (x = 0; x < w; x++)
                            tag[c + y * 16 + x] = (u16)(t + x + y * 32);
                    }
                    if (c + (h - 1) * 16 + w > used)
                        used = c + (h - 1) * 16 + w;
                    if (nblk < 16) {
                        bkey[nblk] = (u16)key;
                        bcell[nblk++] = (u16)c;
                    }
                }
            }
            if (c < CELLS) {
                out[m * 3] = (u16)a0;
                out[m * 3 + 1] = (u16)a1;
                out[m * 3 + 2] = (u16)(CELL_TILE(c) | pal);
                m++;
                continue;
            }
        }
        /* per tile */
        for (y = 0; y < h; y++)
            for (x = 0; x < w; x++) {
                u32 ft = t + x + y * 32, px = (a1 & 0x1000) ? w - 1 - x : x, py = (a1 & 0x2000) ? h - 1 - y : y;
                for (c = 0; c < CELLS && tag[c] != ft; c++)
                    ;
                if (c == CELLS) {
                    if (ft >= 0x200) {
                        drop++;
                        continue;
                    }
                    if (col1 < 16)
                        c = 16 + col1++;
                    else if (col0 < 16)
                        c = col0++;
                    else {
                        drop++;
                        continue;
                    }
                    tag[c] = (u16)ft;
                    if (c + 1 > used)
                        used = c + 1;
                    iw_dma32((u32)sm_common_gfx + (ft - 0x40) * 32, 0x06010000u + CELL_TILE(c) * 32, 32);
                }
                if (m >= OAM_MAX) {
                    drop++;
                    continue;
                }
                out[m * 3] = (u16)((a0 & 0x3C00) | ((a0 + py * 8) & 0xFF));
                out[m * 3 + 1] = (u16)((a1 & 0x3000) | ((a1 + px * 8) & 0x1FF));
                out[m * 3 + 2] = (u16)(CELL_TILE(c) | pal);
                m++;
            }
    }
    for (i = 0; i < used; i++)
        W16(0x40 + i * 2) = tag[i];
    W8(0x2C) = (u8)used;
    W8(0x2D) = (u8)m;
    W8(0x2E) = (u8)(drop > 255 ? 255 : drop);
    return m;
}

/* The same, Thumb in the cartridge (the fallback) and ARM in IWRAM (m5-samus-speed.md 9). */
u32 sw_oam(volatile u16 *src, u32 n, u16 *out)
{
    return oam_body(src, n, out);
}

IW_FN u32 sw_oam_iw(volatile u16 *src, u32 n, u16 *out)
{
    return oam_body(src, n, out);
}

/* Her other palette rows, every frame she is drawn: Fusion row 1 from her own palette (gSamusPalette + 16 colours),
 * rows 3 and 4 from the ROM's common sheet palette (rows 2-7 there). */
void sw_palettes(void)
{
    dma32(SB(gSamusPalette) + 32, ARIA_PALBUF + PAL_ROW1 * 32, 32);
    dma32(SB(gSamusPalette) + 32, 0x05000200u + PAL_ROW1 * 32, 32);
    dma32((u32)sm_common_pal + 32, ARIA_PALBUF + PAL_ROW3 * 32, 32);
    dma32((u32)sm_common_pal + 32, 0x05000200u + PAL_ROW3 * 32, 32);
    dma32((u32)sm_common_pal + 64, ARIA_PALBUF + PAL_ROW4 * 32, 32);
    dma32((u32)sm_common_pal + 64, 0x05000200u + PAL_ROW4 * 32, 32);
    {
        extern void sf_palette(void);
        sf_palette();                                  /* m7: Fusion's frozen row, while anything is frozen */
    }
}

/* The blast on Aria's display: the whole picture (the four backgrounds and the backdrop, not the sprites) brightened
 * through the blend registers, rising with the blast and falling as it shrinks. `drawn` = her update ran this frame.
 * Aria's BLDCNT is read when the blast takes the registers and written back when it lets go (or when her update
 * stops under it: a menu, a door); BLDY is write-only and goes back to 0. */
void sw_blast_display(u32 drawn)
{
    u32 ph = W8(0), lvl;
    if (!W8(3)) {
        if (!ph || !drawn)
            return;
        W16(8) = REG_BLDCNT;
        W8(3) = 1;
    }
    if (!ph || !drawn) {
        REG_BLDCNT = W16(8);
        REG_BLDY = 0;
        W8(3) = 0;
        W8(0x0A) = 0;
        return;
    }
    lvl = ph == 4 ? 0 : W8(1) / 12;                    /* 0..13 of 16 with the axis */
    if (lvl > 12)
        lvl = 12;
    W8(0x0A) = (u8)lvl;
    REG_BLDCNT = 0x00AF;                               /* brightness up: BG0-3 and the backdrop */
    REG_BLDY = (u16)lvl;
}
