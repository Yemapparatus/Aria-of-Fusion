/* Soma unit, lane X of round 3 (docs/design/m8-soma-x.md): Fusion's X parasites while Soma is the hero. Beside life.c,
 * which gives him what an absorbed X holds (soma_refill_samus); nothing here changes anything unless the switch
 * (SomaState +0) is set.
 *
 * 1. The X's kind (m8-soma-x.md 1). When a sprite dies into an X, Fusion's XParasiteDetermineColor (vanilla 0x080617C4,
 *    MARS's DetermineXParasiteType) rolls 1-1024 against the sprite's yellow, green and red shares (sPrimarySpriteStats
 *    +8, +0xA, +0xC) and then looks at Samus's figures: a yellow roll is green when her energy is full and her missiles
 *    are not, a green roll is yellow when her missiles are full and her energy is not, or when she has no missiles
 *    (mf SpriteUtilCheckEnergyFullAndMissilesNotFull, ...MissilesFullAndEnergyNotFull). With Soma her kit decides
 *    nothing of his, and in the Soma mode she has no missiles: every X was yellow. Hook patch "soma-x-kind": with the
 *    switch set, Fusion's own routine runs on his figures read as hers by the refill rule's shares (numbers.h
 *    SOMA_REFILL_*: 3 HP an energy unit, 4 MP a missile), her twelve first bytes of gEquipment given back after it:
 *      energy = max HP / 3 - (max HP - HP) / 3, max energy = max HP / 3, the same for MP and missiles (full when less
 *      than one of her units is missing); every missile kind owned (he always has MP); no power bombs (MARS's
 *      guaranteed red X for a Samus with full energy and missiles, power bombs owned and none left never comes).
 *
 * State: struct XLane at IWRAM 0x03006800-0x03006807 (lane X's reserve 0x03006800-0x0300683F, m8-orchestration.md 9;
 * the rest unused). Fusion's start-up clears it with the rest of IWRAM. */
#include "numbers.h"

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned u32;

struct XLane {              /* at 0x03006800 */
    u8 pad0, pad1;          /* +00 unused */
    u16 kinds;              /* +02 X kinds chosen on his figures */
    u16 lastE, lastM;       /* +04 the last choice's energy and missiles as Fusion read them, +06 */
};
#define XL (*(volatile struct XLane *)0x03006800)

#define SOMA_ON (*(volatile u8 *)0x03006000)
#define SOMA_HP (*(volatile u16 *)0x03006030)
#define SOMA_MP (*(volatile u16 *)0x03006032)
#define SH_MAXHP (*(volatile u16 *)0x03006128)
#define SH_MAXMP (*(volatile u16 *)0x0300612A)
#define MBF_ANY_MISSILE 0x0F        /* mf: missiles, super, ice, diffusion (MARS reads bit 0); no bombs, no power bombs */

extern volatile u8 sa_gEquipment[];             /* +0 energy, +2 max, +4 missiles, +6 max, +8 power bombs, +9 max,
                                                 * +0xA beams, +0xB weapons (missile kinds, bombs, power bombs) */
extern void sa_XParasiteDetermineColor_orig(u32 type, u32 spriteId);

/* His figure in her units: (his maximum / share) - (what he is missing / share). */
static u32 her_units(u32 now, u32 max, u32 num, u32 den, u32 *maxOut)
{
    u32 m, miss;
    if (!max)
        max = now;
    miss = now >= max ? 0 : max - now;
    m = max * den / num;
    miss = miss * den / num;
    *maxOut = m;
    return miss > m ? 0 : m - miss;
}

void soma_x_kind(u32 type, u32 spriteId)
{
    u8 keep[0x0C];
    u32 i, e, me, m, mm;

#ifndef SOMA_MUT_X_KIND_HERS            /* the soma-x-kind check's breakage: her figures choose, as before */
    if (SOMA_ON) {
        for (i = 0; i < 0x0C; i++)
            keep[i] = sa_gEquipment[i];
        e = her_units(SOMA_HP, SH_MAXHP, SOMA_REFILL_HP_NUM, SOMA_REFILL_HP_DEN, &me);
        m = her_units(SOMA_MP, SH_MAXMP, SOMA_REFILL_MP_NUM, SOMA_REFILL_MP_DEN, &mm);
        sa_gEquipment[0] = (u8)e; sa_gEquipment[1] = (u8)(e >> 8);
        sa_gEquipment[2] = (u8)me; sa_gEquipment[3] = (u8)(me >> 8);
        sa_gEquipment[4] = (u8)m; sa_gEquipment[5] = (u8)(m >> 8);
        sa_gEquipment[6] = (u8)mm; sa_gEquipment[7] = (u8)(mm >> 8);
        sa_gEquipment[8] = 0;
        sa_gEquipment[9] = 0;
        sa_gEquipment[0x0B] = MBF_ANY_MISSILE;
        XL.kinds++;
        XL.lastE = (u16)e;
        XL.lastM = (u16)m;
        sa_XParasiteDetermineColor_orig(type, spriteId);
        for (i = 0; i < 0x0C; i++)
            sa_gEquipment[i] = keep[i];
        return;
    }
#endif
    sa_XParasiteDetermineColor_orig(type, spriteId);
}
