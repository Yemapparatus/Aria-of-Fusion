/* Soma unit, lane X of round 3 (docs/design/m8-soma-x.md): Fusion's X parasites while Soma is the hero. Beside life.c,
 * which gives him what an absorbed X holds (soma_refill_samus); nothing here reads or writes anything unless the
 * switch (SomaState +0) is set. That matters: Samus in the castle runs Fusion's own code with the switch held at 0,
 * and there 0x03006800 is her IWRAM code (m3-heroes.md 6), not struct XLane.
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
 * 2. The red X's colours (m8-soma-x.md 2). Fusion draws the red X in OBJ palette row 2 (its colours 11-15; Samus's
 *    beams use 1-4 of the same row), loaded when play begins (mf in_game.c: the common sprite palette's six rows into
 *    rows 2-7) and, for the beams' colours, at each room load. His thrown soul and the blue souls' pictures borrow row
 *    2 while they are out (soma_gfx.c through Fusion's Samus palette buffer, combat.c sc_spear_active); nothing put
 *    Fusion's colours back when they were gone, so a red X met after a spear was drawn in the spear's greys.
 *    soma_x_row2 (a hook in soma_gfx.c soma_update_graphics, reached only with the switch set) keeps row 2 as Fusion
 *    had it when it is first borrowed and writes it back the first frame nothing borrows it. A return to Samus on the
 *    station is a fresh start of Fusion today, whose in-game start loads row 2 itself.
 *
 * State: struct XLane at IWRAM 0x03006800-0x03006827 (lane X's reserve 0x03006800-0x0300683F, m8-orchestration.md 9;
 * 0x03006828-0x0300683F unused, the soma-x checks' canary). Fusion's start-up clears it with the rest of IWRAM. */
#include "numbers.h"

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned u32;

struct XLane {              /* at 0x03006800 */
    u8 borrowed;            /* +00 1 while a soul of his holds OBJ row 2 (row2 then holds Fusion's colours) */
    u8 gaveBack;            /* +01 times Fusion's row 2 was written back */
    u16 kinds;              /* +02 X kinds chosen on his figures */
    u16 lastE, lastM;       /* +04 the last choice's energy and missiles as Fusion read them, +06 */
    u16 row2[16];           /* +08 Fusion's OBJ row 2 when it was first borrowed */
};
#define XL (*(volatile struct XLane *)0x03006800)

#define SOMA_ON (*(volatile u8 *)0x03006000)
#define SOMA_HP (*(volatile u16 *)0x03006030)
#define SOMA_MP (*(volatile u16 *)0x03006032)
#define SH_MAXHP (*(volatile u16 *)0x03006128)
#define SH_MAXMP (*(volatile u16 *)0x0300612A)
#define PAL_ROW2 ((volatile u16 *)0x05000240)
#define MBF_ANY_MISSILE 0x0F        /* mf: missiles, super, ice, diffusion (MARS reads bit 0); no power bombs */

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

/* Called from soma_gfx.c soma_update_graphics while he is the hero (never with the switch clear: see the head): with 1
 * on the first frame a soul of his is drawn from row 2 (that frame's palette buffer holds its colours for the VBlank's
 * copy), with 0 on the first frame nothing borrows it (soma_gfx.c reads +0 itself, so a frame with nothing to change
 * costs one load: the station's heaviest swings are close to a frame's time, and soma-weapon-gfx-mars-demo found one
 * frame more of a crouched Claimh Solais when the call was made every frame). The write back goes straight
 * into palette RAM: once nothing borrows the row his palette buffer's copy stops at row 1 (soma_gfx.c sets its
 * length to 64 bytes), so nothing writes over it. */
void soma_x_row2(u32 borrowing)
{
    u32 i;
#ifdef SOMA_MUT_X_ROW2_KEPT             /* the soma-x-red check's breakage: the soul's colours stay, as before */
    return;
#endif
    if (borrowing) {
        if (!XL.borrowed) {
            for (i = 0; i < 16; i++)
                XL.row2[i] = PAL_ROW2[i];
            XL.borrowed = 1;
        }
        return;
    }
    if (XL.borrowed) {
        for (i = 0; i < 16; i++)
            PAL_ROW2[i] = XL.row2[i];
        XL.borrowed = 0;
        XL.gaveBack++;
    }
}

/* 3. The blue X with Galamoth (m8-soma-mode.md 60; the lead, 2026-11-19: "After obtaining Galamoth, Ice-X should avoid
 *    Soma, and he should absorb them like normal X and gain extra health without being stunned. Compare to vanilla
 *    Fusion behavior"). Galamoth is his Varia Suit (m8-soma-mode.md 33, life.c protection). Fusion's blue X read
 *    Samus's Varia bit (gEquipment +0x0C bit 4; mf blue_x.c): with it BlueXAbsorbed takes nothing and asks no hurt,
 *    BlueXGetAbsorbed gives 30 energy (its own absorption sprite and sound 0x1BB), and on MARS the blue X flee once it is
 *    set (MARS story-flags.s puts the Varia bit in place of EventCheckAfter_ReachedTopOfRoomAfterVaria, 0x08060BFC,
 *    which BlueXMoving asks). Reached through the blue X's entry of the primary sprites' AI table (patches.json
 *    "soma-blue-x"): with Soma the hero and Galamoth on, the blue X's AI runs with the Varia bit set and her energy at 0,
 *    what it gives is his (1 HP an energy unit, as an X's: life.c soma_refill_samus) and her kit is put back after the
 *    call; else Fusion's own AI as before. */
#define EN (*(volatile u16 *)sa_gEquipment)
#define SUIT_BYTE (sa_gEquipment[0x0C])
#define SMF_VARIA 0x10
#define GALAMOTH_ON (*(volatile u8 *)0x03006391)        /* soma.c struct Water +1 (combat.c sc_resolve) */
extern void sa_BlueX(void);
extern void soma_refill_samus(u32 energy, u32 missiles, u32 powerBombs);
void soma_blue_x(void)
{
    u8 s0;
    u16 e0, e1;
#ifdef SOMA_MUT_BLUE_X_NO_VARIA         /* the soma-fixes-1119e check's breakage: Galamoth changes nothing, as before */
    sa_BlueX();
    return;
#endif
    if (!SOMA_ON || !GALAMOTH_ON) {
        sa_BlueX();
        return;
    }
    s0 = SUIT_BYTE;
    e0 = EN;
    SUIT_BYTE = (u8)(s0 | SMF_VARIA);
    EN = 0;
    sa_BlueX();
    e1 = EN;
    EN = e0;
    SUIT_BYTE = s0;
    if (e1)
        soma_refill_samus(e1, 0, 0);
}
