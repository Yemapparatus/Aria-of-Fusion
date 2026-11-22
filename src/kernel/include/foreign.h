/* The foreign record (docs/design/m14-foreign-items.md): the other hero's items, picked up where that hero's own state
 * is out of reach, kept by the kernel until their owner is built in play. Images built with --one-pool only
 * (AOF_ONE_POOL, the one flag every unit reads); elsewhere none of this is compiled in.
 *
 * The kernel keeps it as an opaque third record (kernel.h KERNEL_HERO_FOREIGN, 0x40 bytes) in the shared block, so it
 * is in the checkpoint exactly as the heroes' records are: a station or statue save commits it, a death and Continue
 * bring back the committed copy, a crossing carries the live one. All zero is the empty record (and what
 * kernel_hero_read returns while it is not valid). Little-endian.
 *
 *  +0x00 u8  format, FR_FORMAT once written
 *  +0x04 u8  Samus: Missile Tanks not yet hers      (each MARS's TankIncrements[0] when she gets it)
 *  +0x05 u8  Samus: Energy Tanks                     ([1])
 *  +0x06 u8  Samus: Power Bomb Tanks                 ([2])
 *  +0x08 u32 Samus: upgrades not yet hers, bit n = MARS's upgrade id n (2..23; Missiles and Power Bombs carry
 *            their data increments [3], [4] as MARS's ObtainUpgrade does)
 *  +0x0C u8  infant Metroids taken in the castle, not yet in the station's count (MARS's PermanentUpgrades +3);
 *            drained at every start of Fusion, whoever is the hero: they are the station's, for go mode
 *  +0x10 16  Soma: bit j = MARS minor location j (the station table's spot) that Samus took, his things not yet his
 *  +0x20 u32 Soma: bit k = MARS major location k, likewise
 *  +0x24 u8  counters (diagnostic, kept with the record, so they roll back with it): Samus items set by Soma
 *  +0x25 u8  Soma spots set by Samus
 *  +0x26 u8  Metroids set (either hero, in the castle)
 *  +0x28 u8  drains that gave Samus something (Fusion)   +0x29 (the castle)
 *  +0x2A u8  drains that gave Soma something (the castle) +0x2B (the station)
 *  +0x2C u8  Metroid drains
 *  +0x2D u8  (R2, lane D) security levels taken in the castle (either hero), bit n = level n, not yet in the station's
 *            SamusUpgrades +0x0D: the station's, as the Metroids (the lead, 2026-11-21: keycards are shared); drained
 *            at every start of Fusion, whoever is the hero
 *  +0x2E u8  (R2) levels set (either hero, in the castle)   +0x2F u8 (R2) level drains
 *  +0x30..0x3F reserved, 0 */
#ifndef AOF_FOREIGN_H
#define AOF_FOREIGN_H

#ifndef AOF_ONE_POOL
#define AOF_ONE_POOL 0
#endif

#define FR_SIZE 0x40u
#define FR_FORMAT 1u
#define FR_FORMAT_OFF 0x00u
#define FR_MISSILE_TANKS 0x04u
#define FR_ENERGY_TANKS 0x05u
#define FR_PB_TANKS 0x06u
#define FR_MAJORS 0x08u
#define FR_METROIDS 0x0Cu
#define FR_SOMA_MINORS 0x10u
#define FR_SOMA_MINOR_BITS 128u
#define FR_SOMA_MAJORS 0x20u
#define FR_SOMA_MAJOR_BITS 32u
#define FR_N_SET_SAMUS 0x24u
#define FR_N_SET_SOMA 0x25u
#define FR_N_SET_METROID 0x26u
#define FR_N_DRAIN_SAMUS_F 0x28u
#define FR_N_DRAIN_SAMUS_A 0x29u
#define FR_N_DRAIN_SOMA_A 0x2Au
#define FR_N_DRAIN_SOMA_F 0x2Bu
#define FR_N_DRAIN_METROID 0x2Cu
#define FR_LEVELS 0x2Du
#define FR_N_SET_LEVEL 0x2Eu
#define FR_N_DRAIN_LEVEL 0x2Fu

/* MARS's Upgrade enum (ref/mars-fusion-asm/inc/enums.inc) */
#define FR_U_MISSILES 2u
#define FR_U_POWER_BOMBS 15u
#define FR_U_MISSILE_TANK 24u
#define FR_U_ENERGY_TANK 25u
#define FR_U_PB_TANK 26u
#define FR_U_INFANT_METROID 28u

/* MARS's security levels as upgrades (Upgrade_SecurityLevel0-4: 1, 5, 9, 12, 19): the level, or -1. */
static inline int fr_level(unsigned up)
{
    return up == 1u ? 0 : up == 5u ? 1 : up == 9u ? 2 : up == 12u ? 3 : up == 19u ? 4 : -1;
}

static inline unsigned fr_get32(const unsigned char *r, unsigned o)
{
    return r[o] | (unsigned)r[o + 1] << 8 | (unsigned)r[o + 2] << 16 | (unsigned)r[o + 3] << 24;
}

static inline void fr_put32(unsigned char *r, unsigned o, unsigned v)
{
    r[o] = (unsigned char)v;
    r[o + 1] = (unsigned char)(v >> 8);
    r[o + 2] = (unsigned char)(v >> 16);
    r[o + 3] = (unsigned char)(v >> 24);
}

static inline void fr_inc8(unsigned char *r, unsigned o)
{
    if (r[o] != 0xFF)
        r[o]++;
}

/* Samus's part holds something (her tanks or upgrades). */
static inline unsigned fr_samus_pending(const unsigned char *r)
{
    return r[FR_MISSILE_TANKS] | r[FR_ENERGY_TANKS] | r[FR_PB_TANKS] | fr_get32(r, FR_MAJORS);
}

/* Soma's part holds something. */
static inline unsigned fr_soma_pending(const unsigned char *r)
{
    unsigned i, v = fr_get32(r, FR_SOMA_MAJORS);
    for (i = 0; i < 16; i++)
        v |= r[FR_SOMA_MINORS + i];
    return v;
}

/* An upgrade (MARS id) taken for Samus by the hero not in play: into her part (a Metroid into the station's). */
static inline void fr_add_samus(unsigned char *r, unsigned up)
{
    if (up == FR_U_MISSILE_TANK)
        fr_inc8(r, FR_MISSILE_TANKS);
    else if (up == FR_U_ENERGY_TANK)
        fr_inc8(r, FR_ENERGY_TANKS);
    else if (up == FR_U_PB_TANK)
        fr_inc8(r, FR_PB_TANKS);
    else if (up == FR_U_INFANT_METROID) {
        fr_inc8(r, FR_METROIDS);
        fr_inc8(r, FR_N_SET_METROID);
        return;
    } else if (fr_level(up) >= 0) {         /* R2: a keycard, the station's whoever takes it */
        r[FR_LEVELS] |= (unsigned char)(1u << fr_level(up));
        fr_inc8(r, FR_N_SET_LEVEL);
        return;
    } else if (up < 32)
        fr_put32(r, FR_MAJORS, fr_get32(r, FR_MAJORS) | 1u << up);
    fr_inc8(r, FR_N_SET_SAMUS);
}

#endif
