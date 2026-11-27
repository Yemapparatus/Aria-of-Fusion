/* The Samus unit, her life in the castle (docs/design/m4-samus-life.md; built with the rest of src/samus). What is
 * here: her figures in Aria's own words (so Aria's HUD, pause screen, potions, hearts and statue act on HER numbers),
 * the scale of a hit, her death (Fusion's own death animation, then Aria's own end of a death and the kernel's
 * restore), what goes back to Soma at an exit or a statue, and the missile and power-bomb counts on the HUD.
 *
 * The scheme (m4: replaces the doubled stand-in word of m3). While she plays, four words of Soma's player block are
 * HERS, one for one:
 *     HP 0x0201327A = her energy            max HP 0x0201327E = her max energy
 *     MP 0x0201327C = her missiles          max MP 0x02013280 = her max missiles (at least 1: the bar divides by it)
 * Soma's own four values wait in the copy of his block taken at her arrival (VIS_HOST_BLOCK, samus.c host_save) and
 * are written back before every Aria slot write (an exit's live copy, a statue's commit). NOTHING else of his block
 * is put back: gold, items, souls, experience and the levels it brings, collected while she plays, are his and stay
 * (the lead's provisional rule of 2026-11-11: nothing a hero collects is lost). Once a frame (sm_life_sync, from her
 * update) the words are read back: what Aria's own code did to them is hers (a hit, a potion, a heart, the statue),
 * and a change of a MAX word is a level-up of Soma's and goes to his kept values, not to her.
 * A hit: Aria's DamagePlayer is hooked at the one place where the damage is known and not yet taken (life.s): while
 * she plays it is scaled there (decision H4, k = 1/2, at least 1), so Aria subtracts her real loss from her energy,
 * and "the hit kills" is Aria's own test on her real energy. A hit therefore takes only its scaled damage.
 * No ROM bytes: addresses, offsets and counts only. Addresses are vanilla. */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef signed short s16;
typedef int s32;
typedef void (*entity_fn)(u8 *e);

#define HIT_K_NUM      1u                /* as samus.c (decision H4): her loss = Aria's damage * 1/2, at least 1 */
#define HIT_K_DEN      2u
/* Her own defence (the lead, 2026-11-13: "each suit should probably come with a boost to Samus's defense stat").
 * Aria's own hit on the player is (ATK * 4 - DEF * 2) >> 1 through the player's currentDEF (cvaos 0x020131F0), so
 * her suits are a figure in that word and nothing else: no damage table of our own. DEF_BASE is Soma's own defence
 * at level 1 (11, read off his page), so she starts level with him; the two suits land on Fusion's own 60 / 30
 * reduction for a median hit (m4-samus-life.md 5.1). */
#define DEF_BASE       11u
#define DEF_VARIA      20u               /* gEquipment.suitMiscStatus bit 4 */
#define DEF_GRAVITY    20u               /* bit 5. The two are independent and add up (the lead, 2026-11-13: "Varia
                                          * and Gravity should each be an independent +20 in the rando"), because a
                                          * seed hands them out as two separate pickups in either order */

/* The unit's RAM, as samus.c names it. */
#define VIS            0x0203F400u
#define VIS_HOST_BLOCK (VIS + 0x000)     /* 0x190: Soma's player block as she found it */
#define VIS8(o)        (*(volatile u8 *)(VIS + 0x1C0 + (o)))
#define VIS16(o)       (*(volatile u16 *)(VIS + 0x1C0 + (o)))
#define VIS32(o)       (*(volatile u32 *)(VIS + 0x1C0 + (o)))
#define CTL            ((volatile u8 *)0x0203B000u)
#define CTL32(o)       (*(volatile u32 *)(0x0203B000u + (o)))
#define SAMUS_BUF      0x02035800u
#define SB(a)          (SAMUS_BUF + ((a) - 0x03000000u))
#define HER8(a, in)    (*(volatile u8 *)((in) ? (u32)(a) : SB(a)))
#define HER16(a, in)   (*(volatile u16 *)((in) ? (u32)(a) : SB(a)))
#define PLAYER         ((u8 *)0x020004E4u)
#define ARIA_OAM       0x03000C58u
#define F_EQUIPMENT    0x03001310u       /* +0 energy, +2 max, +4 missiles, +6 max (u16); +8 power bombs, +9 max (u8) */
#define F_MONOCHROME   0x03000018u       /* gMonochromeFading: 1 the screen goes dark, 2 it goes white (mf samus.c) */
#define F_MAIN_MODE    0x03000BDEu       /* gMainGameMode: Fusion's own code sets 8 (game over) when her death ends */

/* This file's own RAM: EWRAM 0x0203F600-0x0203F75F (the pause screen's six tiles end at +0x15F), in the same area
 * as VIS (the kernel front end's, unused while an engine runs; zeroed by Aria's start-up at every boot). */
#define LIFE           0x0203F600u
#define LIFE8(o)       (*(volatile u8 *)(LIFE + (o)))
#define HUDC           0x0203F7B0u      /* m5: her HUD counts for the draw hook (sm_hud_counts) */
#define HUDC8(o)       (*(volatile u8 *)(HUDC + (o)))
#define HUDC16(o)      (*(volatile u16 *)(HUDC + (o)))
#define LIFE16(o)      (*(volatile u16 *)(LIFE + (o)))
#define LIFE32(o)      (*(volatile u32 *)(LIFE + (o)))
#define L_DYING        0x00              /* u8: 0 alive, 1 her death animation runs, 2 handed to Aria's death state */
#define L_TEST         0x01              /* u8 test switches (emulator checks only; zero in play): bit0 the m3 death
                                          * (Soma's update), bit1 no pause-screen dressing, bit2 the m3 host rule */
#define L_FRAMES       0x02              /* u16 frames of her death so far */
#define L_HELD_MP      0x04              /* u16 the MP word as last written (VIS16(0x1E) is the HP word's) */
#define L_HELD_MAXHP   0x06
#define L_HELD_MAXMP   0x08
#define L_OVER         0x0A              /* u8: Fusion's own code said the death is over */
#define L_HUD_SET      0x0F              /* u8: the HUD's shown figures were started at hers (once per boot) */
#define L_MENU         0x0B              /* u8: the pause screen's status page was dressed this frame */
#define L_HEALS        0x10              /* u32 times the HP word rose (potion, statue) */
#define L_REFILLS      0x14              /* u32 times the MP word rose (heart, statue) */
#define L_LEVELS       0x18              /* u32 max-word changes passed to Soma (level-ups) */
#define L_STATUES      0x1C              /* u32 statue refills */
#define L_SCALED       0x20              /* u32 hits scaled by the DamagePlayer hook */
#define L_LAST_D       0x24              /* u16 Aria's damage of the last hit, before the scale */
#define L_KIT_CUR      0x26              /* u8 which of the twelve kit codes the page's own cursor is on */
#define L_LAST_DEF     0x27              /* u8 the defence the last hit on her was taken through */
#define L_HAZARD       0x33              /* u8 the energy a hazard hit is to cost, set by samus.c just before it
                                          * asks Aria for the hit and taken here; 0 = this hit is an ordinary one */
/* +0x28 u32 spike hits, +0x2C u16 x2 the attack word a spike hands Aria, +0x30 u8 its timer, +0x31 and
 * +0x32 the cells under her feet: samus.c spike_check (docs/design/m5-samus-castle.md 10). */
#define L_HAIR         0x40              /* 0x50: Aria's OBJ tiles kept aside around Fusion's dying-hair copies */
#define DEATH_ARIA_STAGE 1               /* 0 = through Aria's own fade as well (about 4 s more of black) */
#define DEATH_LIMIT    480               /* frames: her death ends here even if Fusion's own end never comes */

#define B_HP           0x1E              /* offsets in Aria's player block 0x0201325C */
#define B_MP           0x20
#define B_MAXHP        0x22
#define B_MAXMP        0x24
#define B_AILMENTS     0x14              /* u16 status bits and three u16 timers, 8 bytes (cvaos unk_13270, unk_13272) */
#define BLK16(o)       (*(volatile u16 *)(0x0201325Cu + (o)))
#define HOST16(o)      (*(volatile u16 *)(VIS_HOST_BLOCK + (o)))
#define ARIA_STATE     (*(volatile u8 *)0x02000064u)   /* 1 in play, 2 Aria's death (cvaos unk_64, sub_0800C8C8) */
#define ARIA_NEW       (*(volatile u16 *)0x02000016u)   /* Aria's newly-pressed keys */
#define ARIA_STAGE     (*(volatile u8 *)0x02000065u)
#define ARIA_FLAGS     (*(volatile u32 *)0x0200042Cu)
#define REG_BLDCNT     (*(volatile u16 *)0x04000050u)
#define REG_BLDY       (*(volatile u16 *)0x04000054u)
#define REG_DMA3SAD    (*(volatile u32 *)0x040000D4u)
#define REG_DMA3DAD    (*(volatile u32 *)0x040000D8u)
#define REG_DMA3CNT    (*(volatile u32 *)0x040000DCu)

extern void sm_update(u8 *e);
extern void sm_soma_update(u8 *e);
extern void sm_aria_death_a(u32 n);          /* cvaos sub_08021E50 */
extern void sm_aria_death_b(u32 n);          /* cvaos sub_0800C5A8 */
extern void sm_hud_set_digits(u8 *e, s32 value);   /* cvaos sub_08042C78 */
extern void sm_hud_draw_digits(u8 *e);              /* cvaos sub_08042E98: the HP display's draw */
extern u32 sm_statue_locks(void);                   /* samus.c: Chaos's statues' colours locked (4 yellow) */

static void dma32(u32 src, u32 dst, u32 bytes)
{
    REG_DMA3SAD = src;
    REG_DMA3DAD = dst;
    REG_DMA3CNT = (bytes >> 2) | 0x84000000u;
    (void)REG_DMA3CNT;
}

static int her_plays(void)
{
    return *(entity_fn *)PLAYER == (entity_fn)sm_update && VIS8(4);
}

/* From the DamagePlayer hook (life.s): d is Aria's damage of this hit (already >= 1). Soma: unchanged. */
u32 sm_life_scale_hit(u32 d)
{
    u32 loss;
    if (!her_plays())
        return d;
    /* A hazard (Aria's spikes: samus.c spike_check) costs a figure of its own, which the lead set on 2026-11-13:
     * "Just make the hazard do 60 damage with Fusion suit and reduce damage by 20 for each suit". It is the energy
     * she really loses, so it goes past both Aria's defence step and the halving below; Aria's own subtraction,
     * its "energy reached 0" test and its damage number all then use it. */
    if (LIFE8(L_HAZARD)) {
        loss = LIFE8(L_HAZARD);
        LIFE8(L_HAZARD) = 0;
        LIFE16(L_LAST_D) = (u16)d;
        VIS16(0x14) = (u16)loss;
        LIFE32(L_SCALED)++;
        return loss;
    }
    loss = d * HIT_K_NUM / HIT_K_DEN;
    if (loss < 1)
        loss = 1;
    LIFE16(L_LAST_D) = (u16)d;
    VIS16(0x14) = (u16)loss;
    LIFE32(L_SCALED)++;
    return loss;
}

/* From the DamagePlayer hook (life.s): the defence this hit is taken through. Soma: Aria's own currentDEF, so
 * nothing changes for him. Samus: her own, which is a base and her suits, so that Aria's own formula gives her
 * Fusion's suit reduction without a damage table of ours. Anything the castle ever lets her wear can be added here.
 * Returning the argument unchanged is the samus-life "no-defence" breakage (life.s calls it, the mutation makes it
 * bx lr), which is exactly "her suits do nothing". */
s32 sm_life_defence(s32 aria_def)
{
    u32 suit;
    if (!her_plays())
        return aria_def;
    suit = HER8(F_EQUIPMENT + 0x0C, 0);
    aria_def = (s32)(DEF_BASE + ((suit & 0x10u) ? DEF_VARIA : 0u) + ((suit & 0x20u) ? DEF_GRAVITY : 0u));
    LIFE8(L_LAST_DEF) = (u8)aria_def;
    return aria_def;
}

/* What Aria's code did to the four words since they were last written. Returns 1 when energy was taken (a hit).
 * VIS8(5) set: the words hold Soma's own values (her arrival, or just after an exit's or statue's slot write). */
static unsigned life_pull(int in)
{
    unsigned hit = 0;
    s32 hp, mp, d;
    u32 i;
    if (VIS8(5))
        return 0;
    d = (s32)BLK16(B_MAXHP) - (s32)LIFE16(L_HELD_MAXHP);
    if (d) {
        HOST16(B_MAXHP) = (u16)((s32)HOST16(B_MAXHP) + d);
        LIFE32(L_LEVELS)++;
    }
    d = (s32)BLK16(B_MAXMP) - (s32)LIFE16(L_HELD_MAXMP);
    if (d) {
        HOST16(B_MAXMP) = (u16)((s32)HOST16(B_MAXMP) + d);
        LIFE32(L_LEVELS)++;
    }
    hp = (s16)BLK16(B_HP);
    if (hp != (s32)VIS16(0x1E)) {
        s32 en = hp < 0 ? 0 : hp, max = HER16(F_EQUIPMENT + 2, in);
        if (hp < (s32)VIS16(0x1E)) {
            hit = 1;
            VIS32(0x10)++;
        } else
            LIFE32(L_HEALS)++;
        HER16(F_EQUIPMENT, in) = (u16)(en > max ? max : en);
        HER8(F_EQUIPMENT + 0x0F, in) = HER16(F_EQUIPMENT, in) < 30;
    }
    mp = (s16)BLK16(B_MP);
#ifndef SM_MUT_YELLOW_DRAINS
    /* Lane GA, batch 14 (the lead, 2026-11-26: "Remove the missile drain effect of the yellow statue. Just disable
     * missile use while the statue lives"): while Chaos's yellow statue lives her missiles are locked (samus.c
     * statue_lock), so a fall of the word is its spell's (cvaos sub_080A35A0 takes a point a frame), never hers: her
     * count stays, and life_push writes it back into the word. SM_MUT_YELLOW_DRAINS (the samus-chaos-statues check's
     * breakage): the fall is taken, as before. */
    if (mp < (s32)LIFE16(L_HELD_MP) && (sm_statue_locks() & 4))
        mp = (s32)LIFE16(L_HELD_MP);
#endif
    if (mp != (s32)LIFE16(L_HELD_MP)) {
        /* Integration (samus-weapons merged): what Aria did to the word is a difference, added to her count as it is
         * now. Her count is no longer only Aria's to change: she fires missiles inside her swap, after the word was
         * written, and a heart taken in that same frame would otherwise give the fired missile back. */
        s32 m = (s32)HER16(F_EQUIPMENT + 4, in) + (mp - (s32)LIFE16(L_HELD_MP)), max = HER16(F_EQUIPMENT + 6, in);
        if (m < 0)
            m = 0;
        if (mp > (s32)LIFE16(L_HELD_MP))
            LIFE32(L_REFILLS)++;
        HER16(F_EQUIPMENT + 4, in) = (u16)(m > max ? max : m);
    }
    /* m5 37 (the lead, 2026-11-15: "I also want to get petrification working as well"): Aria's own status
     * ailments stand while she plays. They were put back to Soma's on every hit until then, which is why a
     * Medusa Head's gaze did nothing to her and why the cockatrice's attack never held her (the lead,
     * 2026-11-13). Soma's own four words still go back to his at every hand-back (sm_life_host below), so
     * nothing of hers follows him out of the castle.
     * SM_MUT_NO_AILMENTS puts the old wipe back, for the samus-stone check. */
#ifdef SM_MUT_NO_AILMENTS
    for (i = 0; i < 8; i += 2)
        BLK16(B_AILMENTS + i) = HOST16(B_AILMENTS + i);
#else
    (void)i;
#endif
    return hit;
}

static void life_push(int in)
{
    u16 en = HER16(F_EQUIPMENT, in), mm = HER16(F_EQUIPMENT + 6, in);
    BLK16(B_HP) = en;
    BLK16(B_MAXHP) = HER16(F_EQUIPMENT + 2, in);
    BLK16(B_MP) = HER16(F_EQUIPMENT + 4, in);
    BLK16(B_MAXMP) = mm ? mm : 1;
    VIS16(0x1E) = en;
    LIFE16(L_HELD_MP) = BLK16(B_MP);
    LIFE16(L_HELD_MAXHP) = BLK16(B_MAXHP);
    LIFE16(L_HELD_MAXMP) = BLK16(B_MAXMP);
    VIS16(0x1C) = en;
    VIS8(5) = 0;
    if (!LIFE8(L_HUD_SET)) {
        /* Once per boot: Aria's HUD rolls its shown figures (EWRAM 0x02000404 HP, +2 MP, +4 and +6 the maxima; cvaos
         * unk_404..unk_40A) toward the words, and they start at Soma's: measured, the number counted down from his
         * 320 to her energy for some seconds after every arrival. They start at hers; the shown maxima one above,
         * because Aria redraws a bar only when a shown figure moves (cvaos sub_0800DC70), and one step does it. */
        LIFE8(L_HUD_SET) = 1;
        *(volatile u16 *)0x02000404u = BLK16(B_HP);
        *(volatile u16 *)0x02000406u = BLK16(B_MP);
        *(volatile u16 *)0x02000408u = (u16)(BLK16(B_MAXHP) + 1);
        *(volatile u16 *)0x0200040Au = (u16)(BLK16(B_MAXMP) + 1);
    }
}

/* Once a frame from her update, before her swap (in = 0: her Fusion RAM is in her buffer). 1 = she was hit. */
unsigned sm_life_sync(void)
{
    unsigned hit;
    if (!VIS8(4) || !VIS8(3))
        return 0;
    hit = life_pull(0);
    life_push(0);
    return hit;
}

/* The visitor events (samus.c sm_visitor_event; called by the Aria unit outside her update). Host: an Aria slot
 * write follows: her last changes are taken from the words, then the four words and the ailments are Soma's own
 * again. The rest of his block stays as play left it. */
void sm_life_host(void)
{
    u32 i;
    if (!VIS8(3))
        return;
    life_pull(0);
    if (LIFE8(L_TEST) & 4) {                           /* check mutation only: m3's rule, his whole block back */
        dma32(VIS_HOST_BLOCK, 0x0201325Cu, 0x190);
        VIS8(5) = 1;
        return;
    }
    BLK16(B_HP) = HOST16(B_HP);
    BLK16(B_MP) = HOST16(B_MP);
    BLK16(B_MAXHP) = HOST16(B_MAXHP);
    BLK16(B_MAXMP) = HOST16(B_MAXMP);
    for (i = 0; i < 8; i += 2)
        BLK16(B_AILMENTS + i) = HOST16(B_AILMENTS + i);
    VIS8(5) = 1;
}

/* Before her record is written (an exit or a statue): the words' last changes are hers. */
void sm_life_settle(void)
{
    if (!VIS8(3) || !VIS8(4))
        return;
    life_pull(0);
    if (!VIS8(5))
        life_push(0);
}

/* A castle statue heals whoever saves (provisional, m4): her energy, missiles and power bombs are full. Soma's own
 * HP and MP are not touched by her save. Called before her record is written. */
void sm_life_statue(void)
{
    if (!VIS8(3) || !VIS8(4) || LIFE8(L_DYING))
        return;
    life_pull(0);
    HER16(F_EQUIPMENT, 0) = HER16(F_EQUIPMENT + 2, 0);
    HER16(F_EQUIPMENT + 4, 0) = HER16(F_EQUIPMENT + 6, 0);
    HER8(F_EQUIPMENT + 8, 0) = HER8(F_EQUIPMENT + 9, 0);
    HER8(F_EQUIPMENT + 0x0F, 0) = 0;
    if (!VIS8(5))
        life_push(0);
    LIFE32(L_STATUES)++;
}

#ifdef SM_PICKUPS
/* The playtest mode's pickups (pickups.c; docs/design/m7-samus-pickups.md): what one Fusion item gives her, by
 * MARS's own rules (ObtainUpgrade, IncrementMissileCount and IncrementPBCount in
 * ref/mars-fusion-asm/src/nonlinear/common.s, read 2026-11-15), with n the seed's TankIncrements figure:
 *   kind 0 an upgrade: gEquipment's word `word` (0 beams +0x0A, 1 explosives +0x0B, 2 suits +0x0C) |= mask, and the
 *          same bit of MARS's PermanentUpgrades (Fusion IWRAM 0x0300003B +word), so her pause page shows it owned;
 *          Missiles and Power Bombs also add n (the seed's data increments) as a tank does;
 *   kind 1 energy tank: max energy + n (at most 9999) and her energy filled to it;
 *   kind 2 missile tank: missiles and max + n (each at most 999);
 *   kind 3 power bomb tank: power bombs and max + n (each at most 99).
 * As sm_life_statue: Aria's words are taken first, so what Aria did this frame is hers, and written again after. Called
 * from Aria's contact pass (outside her swap: her Fusion RAM is in her buffer). */
static u32 cap_add(u32 v, s32 n, u32 cap)
{
    s32 r = (s32)v + n;
    if (r < 0)
        r = 0;
    return (u32)r > cap ? cap : (u32)r;
}

void sm_life_pickup(u32 kind, u32 word, u32 mask, s32 n)
{
    if (!VIS8(3) || !VIS8(4) || LIFE8(L_DYING))
        return;
    life_pull(0);
    if (kind == 1) {
        HER16(F_EQUIPMENT + 2, 0) = (u16)cap_add(HER16(F_EQUIPMENT + 2, 0), n, 9999);
        HER16(F_EQUIPMENT, 0) = HER16(F_EQUIPMENT + 2, 0);
        HER8(F_EQUIPMENT + 0x0F, 0) = HER16(F_EQUIPMENT, 0) < 30;
    } else if (kind == 2 || (kind == 0 && word == 1 && mask == 0x01)) {
        HER16(F_EQUIPMENT + 4, 0) = (u16)cap_add(HER16(F_EQUIPMENT + 4, 0), n, 999);
        HER16(F_EQUIPMENT + 6, 0) = (u16)cap_add(HER16(F_EQUIPMENT + 6, 0), n, 999);
    } else if (kind == 3 || (kind == 0 && word == 1 && mask == 0x20)) {
        HER8(F_EQUIPMENT + 8, 0) = (u8)cap_add(HER8(F_EQUIPMENT + 8, 0), n, 99);
        HER8(F_EQUIPMENT + 9, 0) = (u8)cap_add(HER8(F_EQUIPMENT + 9, 0), n, 99);
    }
    if (kind == 0 && word < 3) {
        HER8(F_EQUIPMENT + 0x0A + word, 0) |= (u8)mask;
        HER8(0x0300003Bu + word, 0) |= (u8)mask;
    }
    if (!VIS8(5))
        life_push(0);
}
#endif

/* Her death. Called once a frame from her update, before her swap, after sm_life_sync. Returns
 *   0 alive;
 *   3 her death begins on this frame: the caller asks Fusion for it inside her swap (SamusSetPose(hurt request) with 0
 *     energy is Fusion's own entry into its death: pose DYING, a drift to the middle of the screen);
 *   1 her death animation runs: the caller feeds no keys and runs only what Fusion's dying mode runs;
 *   2 over: Aria's own death state has the frame (cvaos sub_0800C8C8: mute, fade, then game mode 5, where the Aria
 *     unit calls the kernel's restore); her update does nothing more.
 * The Aria side of the first frame is what DamagePlayer does when HP reaches 0 (HP 0, bit 0x10 of the flags word,
 * sub_08021E50(7), sub_0800C5A8(0)), repeated here because energy can reach 0 without a pending Aria hit. */
unsigned sm_life_dying(u8 *e)
{
    if (!VIS8(4))
        return 0;
    if (LIFE8(L_DYING) == 2)
        return 2;
    if (LIFE8(L_DYING) == 0) {
        if (HER16(F_EQUIPMENT, 0) != 0)
            return 0;
        BLK16(B_HP) = 0;
        VIS16(0x1E) = 0;
        ARIA_FLAGS |= 0x10;
        sm_aria_death_a(7);
        sm_aria_death_b(0);
        VIS32(0x18)++;
        if (LIFE8(L_TEST) & 1) {                       /* check mutation only: the m3 death (Soma's update, his frames) */
            *(entity_fn *)e = sm_soma_update;
            LIFE8(L_DYING) = 2;
            return 2;
        }
        LIFE8(L_DYING) = 1;
        LIFE16(L_FRAMES) = 0;
        LIFE8(L_OVER) = 0;
        e[0x1E] = 2;
        return 3;
    }
    LIFE16(L_FRAMES)++;
    e[0x1E] = 2;                                       /* Aria's invulnerability counter: no hit lands on the dead */
    if (LIFE8(L_OVER) || LIFE16(L_FRAMES) > DEATH_LIMIT) {
        LIFE8(L_DYING) = 2;
        e[0x58] |= 0x20;                               /* Soma's own sprite entries are not emitted */
        /* Aria's death state at its second stage: the first only mutes the music and fades the screen out over
         * about 250 frames (measured), and the screen is black already. The second waits for no fade, clears the
         * game (cvaos sub_0800C7A4) and selects game mode 5, where the Aria unit calls the kernel's restore. */
        ARIA_STATE = 2;
        ARIA_STAGE = DEATH_ARIA_STAGE;
        return 2;
    }
    return 1;
}

/* Inside her swap, around SamusCallUpdateGraphics while she dies. Fusion's dying pose copies two small pieces of
 * her graphics straight into OBJ VRAM (tiles 0x48 and 0x68 of Fusion's OBJ space: 0x30 bytes at 0x06010900, 0x20 at
 * 0x06010D00; mf src/samus.c, SamusUpdateGraphics). In Aria those tiles are Aria's, and hers live 0x380 tiles up: so
 * Aria's are kept aside before, and after, what Fusion wrote is moved to her window and Aria's given back. */
#define HAIR_A         0x06010900u
#define HAIR_B         0x06010D00u
/* m5 28: her body window is two claimed slots of sixteen columns each (samus.c DRAW_TILE/DRAW_MAP). The two
 * pieces Fusion's dying pose writes are Fusion tiles 0x48 (1.5 tiles) and 0x68 (1 tile), both in columns 8-9 of
 * the left half, so each is still one copy. */
#ifdef SM_MUT_BODY_IN_POOL
#define HER_MAP(n)     (0x380u + (n))
#else
#define HER_MAP(n)     ((((n) & 16u) ? 0x290u : 0x210u) + (((((n) >> 5) & 3u) << 5) + ((n) & 15u)))
#endif
void sm_life_gfx_before(void)
{
    dma32(HAIR_A, LIFE + L_HAIR, 0x30);
    dma32(HAIR_B, LIFE + L_HAIR + 0x30, 0x20);
}

void sm_life_gfx_after(void)
{
    u32 i, ch = 0;
    for (i = 0; i < 0x30 && !ch; i += 4)
        ch = *(volatile u32 *)(HAIR_A + i) != LIFE32(L_HAIR + i);
    for (i = 0; i < 0x20 && !ch; i += 4)
        ch = *(volatile u32 *)(HAIR_B + i) != LIFE32(L_HAIR + 0x30 + i);
    if (ch) {
        dma32(HAIR_A, 0x06010000u + HER_MAP(0x48) * 32, 0x30);
        dma32(HAIR_B, 0x06010000u + HER_MAP(0x68) * 32, 0x20);
        dma32(LIFE + L_HAIR, HAIR_A, 0x30);
        dma32(LIFE + L_HAIR + 0x30, HAIR_B, 0x20);
    }
    if (*(volatile u16 *)F_MAIN_MODE == 8)
        LIFE8(L_OVER) = 1;
}

/* Once a frame in VBlank, first thing of the unit's draw hook (samus.c sm_aria_draw), after Aria's own copy of its
 * shadows to the hardware. While she dies the screen is Fusion's death: the backgrounds go to black (the hardware
 * brightness registers, written after Aria's copy of its own values, so Aria's shadow is not touched), and no sprite
 * but hers is shown (every other entry of Aria's OAM shadow is disabled before her entries take Soma's place), in
 * front of every layer (measured: at Soma's priority 2 the darkened foreground pillars of 03-23 covered her). */
static int soma_entry(u16 a0, u16 a2)                  /* as samus.c: Soma's own entries of this frame */
{
    u16 t = a2 & 0x3FF;
    return (a0 & 0x300) != 0x200 && t >= 0x380 && (t & 0x10);
}

void sm_life_menu(void);
void sm_life_frame(void)
{
    u32 d = LIFE8(L_DYING), i, lvl;
    u16 *sh = (u16 *)ARIA_OAM;
    if (!d) {
        sm_life_menu();
        return;
    }
    if ((LIFE8(L_TEST) & 1))
        return;
    lvl = (u32)LIFE16(L_FRAMES) / 2;
    if (lvl > 16 || d == 2)
        lvl = 16;
    REG_BLDCNT = 0x00EF;                               /* BG0-3 and the backdrop: brightness decrease; OBJ are left */
    REG_BLDY = (u16)lvl;
    if (d == 1 && HER8(F_MONOCHROME, 0) == 2) {
        REG_BLDCNT = 0x00AF;                           /* Fusion's second half: she fades into a white screen */
        REG_BLDY = 16;
    }
    if (d == 2 || CTL[0x15] == 0) {                    /* her update did not run: nothing is shown */
        for (i = 0; i < 128; i++)
            *(volatile u16 *)(0x07000000u + i * 8) = 0x0200;
        return;
    }
    for (i = 0; i < 128; i++) {
        u16 a0 = sh[i * 4];
        if (a0 == 0 && sh[i * 4 + 1] == 0x1E0)
            break;
        if (!soma_entry(a0, sh[i * 4 + 2]))
            sh[i * 4] = (u16)((a0 & ~0x0300) | 0x0200);
        else
            sh[i * 4 + 2] &= (u16)~0x0C00;             /* her place: priority 0, as Fusion draws its dying Samus */
    }
    CTL[0xB4] = 0;                                     /* and when Soma's entries are not found (samus.c) */
}

/* The HUD. Aria's HP display entity (slots 0x16-0x19; update vanilla 0x0804306C, draw 0x08042E98) shows the HP word,
 * which is her energy, and its bars show energy and missiles against their maxima: all Aria's own code. Her update
 * points the entity's draw (entity +4, a RAM pointer; no ROM byte changes) here: Aria's own draw first, then, when
 * she owns any, the missile count and the power-bomb count with Aria's own digit routines, the way the samus-hud
 * prototype drew a second number (docs/design/port-samus-hud-proto.md). The entity's digit codes and position are
 * put back. */
#define HUD_MIS_DX     57                /* px from the HP number: under the bars (the prototype's place) */
#define HUD_MIS_DY     10
#define HUD_PB_DX      84
#define HUD_PB_DY      10
#define E32(e, o)      (*(volatile s32 *)((e) + (o)))
extern void sp_start(void);              /* m5 (speed.c) */
extern void sp_lap(u32 i);
void sm_hud_draw(u8 *e)
{
    u8 save[0x1C];
    s32 x, y;
    u32 i, mm, pm;
    sm_hud_draw_digits(e);
    if (!her_plays() || LIFE8(L_DYING))
        return;
    sp_start();                                        /* m5: laps 8 and 9, her counts (speed.c) */
    *(volatile unsigned short *)0x0203F3EC = *(volatile unsigned short *)0x04000006u;   /* m5: their scanline */
    mm = HER16(F_EQUIPMENT + 6, 0);
    pm = HER8(F_EQUIPMENT + 9, 0);
    if (!mm && !pm)
        return;
    if (!(CTL[0xBB] & 0x40)) {
        /* m5 (the castle's slow motion): Aria's digit routines cost 7 scanlines a count (ten divisions, then every
         * digit through the entity sprite path). The figures and the place are written down here; the unit's draw
         * hook (sm_hud_counts, below) adds the same entries to Aria's OAM in this frame's VBlank. Test switch
         * CTL+0xBB bit 6: Aria's routines as before (the samus-speed check compares the two pictures). */
        HUDC16(2) = (u16)(E32(e, 0x40) >> 16);
        HUDC16(4) = (u16)(E32(e, 0x44) >> 16);
        HUDC16(6) = mm ? HER16(F_EQUIPMENT + 4, 0) : 0xFFFF;
        HUDC16(8) = pm ? HER8(F_EQUIPMENT + 8, 0) : 0xFFFF;
        HUDC8(0) = 1;
        sp_lap(9);
        sp_lap(8);
        return;
    }
    for (i = 0; i < 0x1C; i++)
        save[i] = e[0x10 + i];
    x = E32(e, 0x40);
    y = E32(e, 0x44);
    if (mm) {
        sm_hud_set_digits(e, HER16(F_EQUIPMENT + 4, 0));
        E32(e, 0x40) = x + (HUD_MIS_DX << 16);
        E32(e, 0x44) = y + (HUD_MIS_DY << 16);
        sm_hud_draw_digits(e);
    }
    sp_lap(9);
    if (pm) {
        sm_hud_set_digits(e, HER8(F_EQUIPMENT + 8, 0));
        E32(e, 0x40) = x + (HUD_PB_DX << 16);
        E32(e, 0x44) = y + (HUD_PB_DY << 16);
        sm_hud_draw_digits(e);
    }
    E32(e, 0x40) = x;
    E32(e, 0x44) = y;
    for (i = 0; i < 0x1C; i++)
        e[0x10 + i] = save[i];
    sp_lap(8);
}

/* m5: her counts as entries of Aria's shadow OAM, from the draw hook (samus.c sm_aria_draw) in VBlank, after Aria has
 * built the shadow of the frame whose sprite pass ran sm_hud_draw. The entries are those Aria's own routines make
 * (measured in 00-03, OAM dumps of the counts 7, 10 and 123): 8 x 8, tile 0x80 + digit, palette row 7, priority 0,
 * 5 px apart, at y = Y - 4 and from x = X - 4 - (5n + 1) / 2 for n digits, where (X, Y) is the HP display's place
 * plus (HUD_MIS_DX, HUD_MIS_DY) or (HUD_PB_DX, HUD_PB_DY). They go after the last entry of Aria's list (not after
 * the HP digits, where Aria's routine put them: the same picture unless another priority-0 sprite overlaps them),
 * into the shadow and into OAM, so a hook that returns before its own copy still shows them. EWRAM 0x0203F7B0-BF
 * (free in the map of m3-heroes.md section 6): +0 u8 written this frame, +2 x, +4 y, +6 missiles, +8 power bombs
 * (0xFFFF: not owned). */
static u32 hud_number(u16 *sh, u32 end, s32 cx, s32 cy, u32 v)
{
    u8 d[5];
    u32 n = 0, i;
    s32 x;
    do {
        d[n++] = (u8)(v % 10);
        v /= 10;
    } while (v && n < 5);
    x = cx - 4 - (s32)(5 * n + 1) / 2;
    for (i = 0; i < n && end < 128; i++, end++) {
        u16 a0 = (u16)((cy - 4) & 0xFF), a1 = (u16)((x + 5 * (s32)i) & 0x1FF), a2 = (u16)(0x7080 + d[n - 1 - i]);
        sh[end * 4] = a0;
        sh[end * 4 + 1] = a1;
        sh[end * 4 + 2] = a2;
        *(volatile u16 *)(0x07000000u + end * 8) = a0;
        *(volatile u16 *)(0x07000000u + end * 8 + 2) = a1;
        *(volatile u16 *)(0x07000000u + end * 8 + 4) = a2;
    }
    return end;
}

void sm_hud_counts(void)
{
    u16 *sh = (u16 *)0x03000C58u;                      /* Aria's shadow OAM */
    u32 end;
    s32 x, y;
    if (!HUDC8(0))
        return;
    HUDC8(0) = 0;
    for (end = 0; end < 128; end++)
        if (sh[end * 4] == 0 && sh[end * 4 + 1] == 0x1E0)
            break;
    x = (s16)HUDC16(2);
    y = (s16)HUDC16(4);
    if (HUDC16(6) != 0xFFFF)
        end = hud_number(sh, end, x + HUD_MIS_DX, y + HUD_MIS_DY, HUDC16(6));
    if (HUDC16(8) != 0xFFFF)
        hud_number(sh, end, x + HUD_PB_DX, y + HUD_PB_DY, HUDC16(8));
}

/* From her update, in play: the HP display's draw pointer -> sm_hud_draw (it is created again with every room). */
void sm_life_hud(void)
{
    u32 s;
    for (s = 0x16; s <= 0x19; s++) {
        volatile u32 *ent = (volatile u32 *)(0x020004E4u + s * 0x84);
        if (ent[1] == (u32)sm_hud_draw_digits)
            ent[1] = (u32)sm_hud_draw;
    }
}

/* The pause screen (START). Its status page is Aria's own; with the four words hers, its HP and MP rows already
 * read her energy and her missiles. What still said "Soma" is dressed here, once a frame while that page is up,
 * straight in VRAM after Aria has drawn it (nothing of Aria's code or data changes, and nothing is kept: the menu
 * loads its graphics again each time it opens):
 *   - the portrait (BG1 rows 1-7, columns 1-6) becomes the plain panel cell;
 *   - the name plate's four tiles (BG1 tiles 0x57-0x5A, which spell his name) are redrawn as "SAMUS" in the plate's
 *     own two colours, with the 5x7 letters below (our own drawing);
 *   - when she owns power bombs, a third row under MP: a "PB" label (two of the portrait's tiles, free once the
 *     portrait is gone), the count and the maximum in the page's own digit tiles (BG0 0x300 + digit) and its slash.
 * The page is recognized by the name plate's cells; every other page of the menu is left as it is (they list and
 * use the castle's things, which are Soma's). Measured layout (tools/spikes/samus-life/menudump.py): DISPCNT 0x1300,
 * BG1 the frame and art, BG0 the numbers. */
#define REG_DISPCNT    (*(volatile u16 *)0x04000000u)
#define REG_BG0CNT     (*(volatile u16 *)0x04000008u)
#define REG_BG1CNT     (*(volatile u16 *)0x0400000Au)
#define MENU_STATE     6                 /* cvaos unk_64 while the START menu is up */
#define MENU_PANEL     0x10A4            /* BG1: the plain panel cell */
#define MENU_NAME_ROW  8
#define MENU_NAME_TILE 0x57              /* 0x57-0x5A, right to left in the plate's cells 5..2 */
#define MENU_PB_TILE   0x62              /* two portrait tiles reused for the "PB" label */
#define MENU_SLASH     0x1090            /* BG1: the slash between a figure and its maximum */
#define MENU_DIGIT     0x3300            /* BG0: digit d is cell 0x3300 + d, 0x330D is blank */
#define MENU_BLANK     0x330D
#define L_MENU_FG      0x0C              /* u8 colour index of the plate's letters */
#define L_MENU_BG      0x0D              /* u8 colour index of the plate */
#define L_MENU_PANEL   0x0E              /* u8 colour index of the panel */
#define L_MENU_TILES   0xA0              /* 6 tiles: "SAMUS" (4), "PB" (2) */

/* Our own 5x7 letters, bit 4 = the left pixel: A to Z, then the dash the kit rows use for what is switched off
 * (2026-11-13: the six letters of "SAMUS" and "PB" grew into the alphabet for her kit). */
#define GL(c)          ((u32)((c) == '-' ? 26 : (c) - 'A'))
static const u8 life_font[27][7] = {
    {0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11}, {0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E},
    {0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E}, {0x1C, 0x12, 0x11, 0x11, 0x11, 0x12, 0x1C},
    {0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F}, {0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10},
    {0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0F}, {0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11},
    {0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E}, {0x07, 0x02, 0x02, 0x02, 0x02, 0x12, 0x0C},
    {0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11}, {0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F},
    {0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11}, {0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11},
    {0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E}, {0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10},
    {0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D}, {0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11},
    {0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E}, {0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04},
    {0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E}, {0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04},
    {0x11, 0x11, 0x11, 0x15, 0x15, 0x1B, 0x11}, {0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11},
    {0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04}, {0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F},
    {0x00, 0x00, 0x00, 0x1F, 0x00, 0x00, 0x00},
    {0x00, 0x08, 0x0C, 0x0E, 0x0C, 0x08, 0x00},    /* 27: the kit cursor, a marker of our own */
};
#define GL_CURSOR      27

/* One letter into a strip of 4bpp tiles (tile t, pixel x across the strip, rows 1-7). */
static void life_glyph(volatile u8 *strip, u32 x, u32 g, u32 fg)
{
    u32 r, c;
    for (r = 0; r < 7; r++)
        for (c = 0; c < 5; c++)
            if (life_font[g][r] & (0x10 >> c)) {
                u32 px = x + c;
                volatile u8 *b = strip + (px >> 3) * 32 + (r + 1) * 4 + ((px & 7) >> 1);
                *b = (px & 1) ? (u8)((*b & 0x0F) | (fg << 4)) : (u8)((*b & 0xF0) | fg);
            }
}

/* Her kit on the status page (2026-11-13; the lead's second report: "Soma's level and stats under her name" and
 * "No ability to access Samus's pause menu from castle"). The four rows holding Soma's STR, CON, INT and LCK, and
 * the ATT and DEF beside the first two, are his and say nothing about her; while she plays they hold twelve of her
 * own abilities instead, three letters each, in Fusion's own words (gEquipment.beamStatus +0x0A, weaponsStatus
 * +0x0B, suitMiscStatus +0x0C, mf include/constants/samus.h): the letters when the bit is set, dashes when it is
 * not. One tile per letter, placed many times, in tiles of the page's own that no cell of it refers to once the
 * labels are gone (measured, tools/spikes/samus-menu/pagedump.py: 0x6E-0x73 and 0x7A-0x85); the menu loads its
 * graphics again every time it opens, so nothing is left behind. Her level, EXP and the clock stay Aria's: one
 * level is the party's (decision H2). */
#define KIT_ROW        5                 /* BG1 rows 5-8: STR, CON, INT, LCK (and ATT, DEF at the right of 5 and 6) */
#define KIT_LEFT       9                 /* the stat labels' own cells; the right column is cells 17-23 */
#define KIT_RIGHT      17
#define KIT_LETTERS    "CHGWIDPLAVESUMFRJ-"
/* The eighteen letters live in the tiles of the six stat labels this page no longer shows (STR, CON, INT, LCK at
 * 0x54-0x56, 0x5F-0x61, 0x68-0x6D and ATT, DEF at 0x74-0x79: measured, tools/spikes/samus-menu/pagedump.py), which
 * leaves the portrait's own forty-two for her portrait. The menu's other pages do use the tiles above 0xA5, so those
 * are not ours: filling them showed through SOUL SET and EQUIP as a blue frame (measured the same way). */
static const u8 kit_tile_at[18] = {
    0x54, 0x55, 0x56, 0x5F, 0x60, 0x61, 0x68, 0x69, 0x6A, 0x6B, 0x6C, 0x6D, 0x74, 0x75, 0x76, 0x77, 0x78, 0x79,
};
#define KIT_CUR_TILE   0x64              /* one of the portrait's own, below the picture: the cursor marker */
/* What she owns, as against what is switched on. MARS keeps it beside her live words: its own PermanentUpgrades
 * (Fusion IWRAM 0x0300003B: +0 beams, +1 explosives, +2 suits, the same bits as gEquipment's three words, read from
 * ref/mars-fusion-asm/inc/structs.inc on 2026-11-13; measured 0x1F, 0x3F, 0x7F on the station and the same in the
 * castle, because 0x03000000-0x03000057 is the first range her swap carries). The lead, the same day: "the MARS
 * build of Fusion we are using does include equipment swap built into the equipment menu now". So on a MARS base the
 * page shows only what she owns and SELECT switches only those; vanilla Fusion keeps no such record, so there all
 * twelve are shown and can be switched. */
#ifdef AOF_FUSION_MARS
#define KIT_PERM(w)    HER8(0x0300003Bu + (w), 0)
/* Her kernel record does not carry those three bytes, so after an arrival that rebuilds her state from the record
 * (a death, a Continue, a cold boot) they are zero while her kit is whole: measured 0x1F, 0x3F, 0x7F after the
 * demo's crossing from the station and 0 after samus-life's own arrival. With nothing recorded the page falls back
 * to showing all twelve, as it does on a vanilla base; otherwise it believes the record. (The record should carry
 * them: a piece for the hero record, noted in m4-samus-life.md 5.) */
#define KIT_OWNED(w)   ((KIT_PERM(0) | KIT_PERM(1) | KIT_PERM(2)) ? KIT_PERM(w) : 0xFFu)
#else
#define KIT_OWNED(w)   0xFFu
#endif
#define K_LEFT         0x20              /* Aria's newly-pressed word (0x02000016), GBA key bits */
#define K_RIGHT        0x10
#define K_SELECT       0x04

static const struct {
    u8 row, col, word, bit;
    char code[3];
} kit_items[12] = {
    {0, KIT_LEFT,  0, 0, {'C', 'H', 'G'}}, {0, KIT_LEFT + 4,  0, 1, {'W', 'I', 'D'}},
    {0, KIT_RIGHT, 0, 2, {'P', 'L', 'A'}}, {0, KIT_RIGHT + 4, 0, 3, {'W', 'A', 'V'}},
    {1, KIT_LEFT,  0, 4, {'I', 'C', 'E'}}, {1, KIT_LEFT + 4,  1, 1, {'S', 'U', 'P'}},
    {1, KIT_RIGHT, 1, 2, {'I', 'M', 'S'}}, {1, KIT_RIGHT + 4, 1, 3, {'D', 'I', 'F'}},
    {2, KIT_LEFT,  2, 4, {'V', 'A', 'R'}}, {2, KIT_LEFT + 4,  2, 5, {'G', 'R', 'A'}},
    {3, KIT_LEFT,  2, 2, {'S', 'P', 'J'}}, {3, KIT_LEFT + 4,  2, 3, {'S', 'C', 'R'}},
};

static u32 kit_tile(char c)
{
    u32 i;
    for (i = 0; KIT_LETTERS[i]; i++)
        if (KIT_LETTERS[i] == c)
            return kit_tile_at[i];
    return kit_tile_at[0];
}

/* The eighteen letter tiles, in the box's own background colour, written straight into VRAM: each row of eight
 * 4-bit pixels is composed in a register and stored as one word, because VRAM takes no 8-bit write (the name plate's
 * tiles above are built in EWRAM and sent by DMA for the same reason). They are the portrait's own tiles, which
 * Aria loads again whenever the page opens, so they are written on every frame of the page, as the PB label is. */
static void kit_tiles(volatile u32 *chr, u32 fg, u32 panel)
{
    u32 i;
    for (i = 0; i <= 18; i++) {                        /* the letters, then the cursor marker */
        volatile u32 *t = chr + (u32)(KIT_LETTERS[i] ? kit_tile(KIT_LETTERS[i]) : KIT_CUR_TILE) * 8;
        u32 g = KIT_LETTERS[i] ? GL(KIT_LETTERS[i]) : (u32)GL_CURSOR, r;
        for (r = 0; r < 8; r++) {
            u32 row = 0, px;
            for (px = 0; px < 8; px++) {
                u32 v = panel;
                if (r >= 1 && px >= 1 && px <= 5 && (life_font[g][r - 1] & (0x10u >> (px - 1))))
                    v = fg;
                row |= v << (px * 4);
            }
            t[r] = row;
        }
    }
}

/* Her portrait (2026-11-13; the lead: "Can you make a little Samus portrait for the image to complete the pause
 * menu?", then "are you able to make a more detailed looking Samus menu picture with more colors?", and then "Are
 * you not able to simply copy Samus's facing forward sprite? That would look much better than what you've
 * invented."). It is her own sprite now: the frame Fusion stands her in facing the screen (mf
 * sSamusAnim_OnSavePad_Right frame 1, which its elevator animation points at too), read out of the Fusion half
 * whenever the page draws it, in her own colours. Nothing of either game is kept in this file.
 *
 * A cell of the page names the palette row it is drawn with, and the portrait's cells are ours to write, so the
 * picture is given a row no cell of any page of the menu and no cell of a room names (row 14, measured in
 * tools/spikes/samus-menu/palette.py). Index 1 is the page's own panel colour, so she sits in the panel without a
 * seam, and 2 to 15 are her live palette (mf gSamusPalette, the one her sprite is drawn with, so the picture wears
 * whatever suit she is in). Her frame uses every index but 1, which is what leaves that one for the panel
 * (tools/fusion_sprite.py measures it). The menu loads all sixteen rows again whenever it opens, and the room loads
 * them all again when it closes (the same spike), so nothing of ours outlives the page.
 *
 * Her graphics are not compressed: a blob is two counts in tiles -- the upper and the lower band of that half of
 * her -- and then 8x8 4bpp tiles, which Fusion sends to OBJ VRAM at tile 0 (body, upper band), 20 (legs, upper), 32
 * (body, lower) and 52 (legs, lower) of a sheet 32 tiles wide (mf TransferSamusGraphics). The frame's own OAM says
 * where each piece of her belongs, and its pieces are tile-aligned, so a tile of hers is a cell of the picture.
 * tools/fusion_sprite.py does the same in Python, and the samus-life check compares what is drawn here with what it
 * composes from the ROM. The three addresses are the same byte for byte on all three Fusion bases (checked with
 * tools/patchspec.py guard; docs/design/m4-samus-life.md 5). */
#define POR_ROW        1                 /* BG1 rows 1-6, columns 1-6: the upper six rows of the cells of Soma's
                                          * own portrait. Its seventh row keeps the panel, because three of its
                                          * tiles are the page's own "PB" label and the kit's cursor marker. */
#define POR_COL        1
#define POR_PAL        14                /* the palette row the portrait's cells name */
#define POR_CELLS      6                 /* the picture is six cells each way, 48 x 48 px */
#define POR_SIZE       (POR_CELLS * 8)
#define POR_FRAME      1                 /* her standing frame of that animation */
#define POR_PIECES     8                 /* at most this many pieces of it are read */
#define F_SAMUS_PAL    0x03004D28u       /* mf gSamusPalette: her own palette rows while she is in play */
static const u8 por_tile[6][6] = {
    {0xA2, 0xA1, 0xA0, 0x9F, 0x9E, 0x9D}, {0x99, 0x98, 0x97, 0x96, 0x95, 0x94},
    {0x8D, 0x8C, 0x8B, 0x8A, 0x89, 0x88}, {0x85, 0x84, 0x83, 0x82, 0x81, 0x80},
    {0x7F, 0x7E, 0x7D, 0x7C, 0x7B, 0x7A}, {0x73, 0x72, 0x71, 0x70, 0x6F, 0x6E},
};
/* mf sSamusAnim_OnSavePad_Right: frames of {top graphics, bottom graphics, OAM frame, timer}, sixteen bytes each. */
extern const u8 sm_samus_front_anim[];
/* [shape][size] -> tiles across and down, the GBA's own OBJ sizes */
static const u8 por_obj_size[3][4][2] = {
    {{1, 1}, {2, 2}, {4, 4}, {8, 8}}, {{2, 1}, {4, 1}, {4, 2}, {8, 4}}, {{1, 2}, {1, 4}, {2, 4}, {4, 8}},
};
/* Three cells of the picture she covers whole or nearly: enough to tell her tiles from the menu's own portrait,
 * which it loads over them whenever the page opens (so the picture is composed again only then, not every frame). */
static const u8 por_probe[3][3] = {{1, 2, 3}, {2, 3, 4}, {4, 2, 5}};   /* cell row, cell column, pixel row */

static const u32 *por_frame(void)
{
    return (const u32 *)(sm_samus_front_anim + POR_FRAME * 16);
}

/* Where one tile of her OBJ sheet is in the ROM, or 0 for a tile the frame does not fill. */
static const u8 *por_sheet(u32 t)
{
    const u32 *fr = por_frame();
    const u8 *body = (const u8 *)fr[0], *legs = (const u8 *)fr[1];
    if (t < 20)
        return t < body[0] ? body + 2 + t * 32 : 0;
    if (t < 32)
        return t - 20 < legs[0] ? legs + 2 + (t - 20) * 32 : 0;
    if (t < 52)
        return t - 32 < body[1] ? body + 2 + ((u32)body[0] + t - 32) * 32 : 0;
    return t - 52 < legs[1] ? legs + 2 + ((u32)legs[0] + t - 52) * 32 : 0;
}

/* Her frame as a grid of her own tiles: map[row * POR_CELLS + col] is the sheet tile that belongs there, 0xFF where
 * she is not. Returns 0 if the frame is not one this panel can hold. */
static u32 por_map(u8 *map, u32 *pcols, u32 *prows)
{
    const u16 *oam = (const u16 *)por_frame()[2];
    u32 n = oam[0], k, i, cols, rows;
    s32 x0 = 0x7FFF, y0 = 0x7FFF, x1 = -0x7FFF, y1 = -0x7FFF;
    if (n == 0 || n > POR_PIECES)
        return 0;
    for (k = 0; k < n; k++) {
        const u16 *a = oam + 1 + k * 3;
        s32 x = (s32)(a[1] & 0x1FF), y = (s32)(a[0] & 0xFF);
        const u8 *sz;
        if ((a[0] >> 14) > 2)                          /* the shape the hardware forbids: not a frame we know */
            return 0;
        sz = por_obj_size[a[0] >> 14][(a[1] >> 14) & 3];
        if (x >= 256)
            x -= 512;
        if (y >= 128)
            y -= 256;
        if (x < x0)
            x0 = x;
        if (y < y0)
            y0 = y;
        if (x + (s32)sz[0] * 8 > x1)
            x1 = x + (s32)sz[0] * 8;
        if (y + (s32)sz[1] * 8 > y1)
            y1 = y + (s32)sz[1] * 8;
    }
    cols = (u32)(x1 - x0) / 8;
    rows = (u32)(y1 - y0) / 8;
    if (cols == 0 || rows == 0 || cols > POR_CELLS || rows > POR_CELLS)
        return 0;
    for (i = 0; i < POR_CELLS * POR_CELLS; i++)
        map[i] = 0xFF;
    for (k = 0; k < n; k++) {
        const u16 *a = oam + 1 + k * 3;
        s32 x = (s32)(a[1] & 0x1FF), y = (s32)(a[0] & 0xFF);
        const u8 *sz = por_obj_size[a[0] >> 14][(a[1] >> 14) & 3];
        u32 tx, ty;
        if (x >= 256)
            x -= 512;
        if (y >= 128)
            y -= 256;
        for (ty = 0; ty < sz[1]; ty++)
            for (tx = 0; tx < sz[0]; tx++) {
                u32 c = (u32)(x - x0) / 8 + tx, r = (u32)(y - y0) / 8 + ty;
                u32 t = (a[2] & 0x3FF) + ty * 32 + tx;
                if (c < cols && r < rows && t < 0xFF)   /* 0xFF is the panel; her sheet reaches 83 */
                    map[r * POR_CELLS + c] = (u8)t;
            }
    }
    *pcols = cols;
    *prows = rows;
    return 1;
}

/* One pixel of her, or 0 where she is not drawn. sx and sy are unsigned on purpose: a pixel left of or above her
 * wraps and fails the test. */
static u32 por_px(const u8 *map, u32 cols, u32 rows, u32 sx, u32 sy)
{
    const u8 *t;
    u32 m, b;
    if (sx >= cols * 8 || sy >= rows * 8)
        return 0;
    m = map[(sy >> 3) * POR_CELLS + (sx >> 3)];
    if (m == 0xFF)
        return 0;
    t = por_sheet(m);
    if (t == 0)
        return 0;
    b = t[(sy & 7) * 4 + ((sx & 7) >> 1)];
    return (sx & 1) ? b >> 4 : b & 0x0F;
}

/* One row of eight pixels of one cell, the panel's own index wherever she is not. */
static u32 por_word(const u8 *map, u32 cols, u32 rows, u32 ox, u32 oy, u32 cr, u32 cc, u32 r)
{
    u32 px, row = 0;
    for (px = 0; px < 8; px++) {
        u32 v = por_px(map, cols, rows, cc * 8 + px - ox, cr * 8 + r - oy);
        row |= (v ? v : 1u) << (px * 4);
    }
    return row;
}

static void por_compose(volatile u32 *chr, const u8 *map, u32 cols, u32 rows, u32 ox, u32 oy)
{
    u32 cr, cc, r;
    for (cr = 0; cr < POR_CELLS; cr++)
        for (cc = 0; cc < POR_CELLS; cc++) {
            volatile u32 *t = chr + (u32)por_tile[cr][cc] * 8;
            for (r = 0; r < 8; r++)
                t[r] = por_word(map, cols, rows, ox, oy, cr, cc, r);
        }
}

static int por_drawn(volatile u32 *chr, const u8 *map, u32 cols, u32 rows, u32 ox, u32 oy)
{
    u32 i;
    for (i = 0; i < 3; i++) {
        u32 cr = por_probe[i][0], cc = por_probe[i][1], r = por_probe[i][2];
        if (chr[(u32)por_tile[cr][cc] * 8 + r] != por_word(map, cols, rows, ox, oy, cr, cc, r))
            return 0;
    }
    return 1;
}

/* The portrait on the page: its own palette row, her tiles when the menu has loaded its own over them, and its
 * cells. Its own routine so that a check can take it away (samus-life's "no-portrait" breakage). */
void sm_life_portrait(volatile u16 *bg1, volatile u8 *chr, u32 panel)
{
    volatile u16 *pal = (volatile u16 *)(0x05000000u + POR_PAL * 32);
    u8 map[POR_CELLS * POR_CELLS];
    u32 cols = 0, rows = 0, ox, oy, i, r, c;
    if (!por_map(map, &cols, &rows))
        return;
    ox = (POR_SIZE - cols * 8) / 2;                    /* she stands in the middle of the panel */
    oy = (POR_SIZE - rows * 8) / 2;
    pal[1] = *(volatile u16 *)(0x05000000u + 32 + panel * 2);   /* the page's own panel colour, for the background */
    for (i = 2; i < 16; i++)
        pal[i] = HER16(F_SAMUS_PAL + i * 2, 0);        /* her own colours, as her sprite is drawn with them */
    if (!por_drawn((volatile u32 *)chr, map, cols, rows, ox, oy))
        por_compose((volatile u32 *)chr, map, cols, rows, ox, oy);
    for (r = 0; r < 6; r++)
        for (c = 0; c < 6; c++)
            bg1[(POR_ROW + r) * 32 + POR_COL + c] = (u16)((POR_PAL << 12) | por_tile[r][c]);
    for (c = 1; c <= 6; c++)                           /* the row below it keeps the panel: three of its tiles are
                                                        * the page's own "PB" label and the kit's cursor marker */
        bg1[7 * 32 + c] = MENU_PANEL;
}

static void life_menu_number(volatile u16 *row, u32 col, u32 v)
{
    row[col] = (u16)(v >= 100 ? MENU_DIGIT + v / 100 % 10 : MENU_BLANK);
    row[col + 1] = (u16)(v >= 10 ? MENU_DIGIT + v / 10 % 10 : MENU_BLANK);
    row[col + 2] = (u16)(MENU_DIGIT + v % 10);
}

void sm_life_menu(void)
{
    volatile u16 *bg1, *bg0;
    volatile u8 *chr, *buf = (volatile u8 *)(LIFE + L_MENU_TILES);
    u32 i, r, c, pm;
    if (ARIA_STATE != MENU_STATE) {
        LIFE8(L_MENU) = 0;
        return;
    }
    if ((REG_DISPCNT & 0x1F00) != 0x1300 || (LIFE8(L_TEST) & 2))
        return;
    bg1 = (volatile u16 *)(0x06000000u + ((REG_BG1CNT >> 8) & 0x1F) * 0x800);
    bg0 = (volatile u16 *)(0x06000000u + ((REG_BG0CNT >> 8) & 0x1F) * 0x800);
    chr = (volatile u8 *)(0x06000000u + ((REG_BG1CNT >> 2) & 3) * 0x4000);
    for (i = 0; i < 4; i++)
        if (bg1[MENU_NAME_ROW * 32 + 2 + i] != (u16)(0x1000 + MENU_NAME_TILE + 3 - i))
            return;
    if (!LIFE8(L_MENU)) {
        /* The plate's colours, from his name's own tiles: the commonest index is the plate, the brightest of the
         * others the letters; the panel's colour from the panel tile. Then the six tiles are drawn once. */
        u8 count[16];
        u32 best = 0, bright = 0, fg = 1, bg;
        for (i = 0; i < 16; i++)
            count[i] = 0;
        for (i = 0; i < 4 * 32; i++) {
            u8 b = chr[MENU_NAME_TILE * 32 + i];
            count[b & 15]++;
            count[b >> 4]++;
        }
        for (i = 1; i < 16; i++)
            if (count[i] > count[best])
                best = i;
        bg = best;
        for (i = 0; i < 16; i++) {
            u16 col = *(volatile u16 *)(0x05000000u + 16 * 2 + i * 2);
            u32 v = (col & 31) + ((col >> 5) & 31) + ((col >> 10) & 31);
            if (count[i] && i != bg && v >= bright) {
                bright = v;
                fg = i;
            }
        }
        LIFE8(L_MENU_FG) = (u8)fg;
        LIFE8(L_MENU_BG) = (u8)bg;
        LIFE8(L_MENU_PANEL) = chr[(MENU_PANEL & 0x3FF) * 32] & 15;
        for (i = 0; i < 4 * 32; i++)
            buf[i] = (u8)(bg | bg << 4);
        for (i = 4 * 32; i < 6 * 32; i++)
            buf[i] = (u8)(LIFE8(L_MENU_PANEL) | LIFE8(L_MENU_PANEL) << 4);
        life_glyph(buf, 1, GL('S'), fg);               /* S A M U S */
        life_glyph(buf, 7, GL('A'), fg);
        life_glyph(buf, 13, GL('M'), fg);
        life_glyph(buf, 19, GL('U'), fg);
        life_glyph(buf, 25, GL('S'), fg);
        life_glyph(buf + 4 * 32, 3, GL('P'), fg);      /* P B */
        life_glyph(buf + 4 * 32, 9, GL('B'), fg);
        LIFE8(L_MENU) = 1;
    }
    /* The name: the plate's cells keep their tiles (0x5A 0x59 0x58 0x57 left to right), the tiles are redrawn. */
    for (i = 0; i < 4; i++)
        dma32((u32)buf + i * 32, (u32)chr + (MENU_NAME_TILE + 3 - i) * 32, 32);
    sm_life_portrait(bg1, chr, LIFE8(L_MENU_PANEL));
    /* Her kit in place of Soma's four stat rows and his ATT and DEF (above): the letters of each ability that is
     * switched on, dashes for the rest, and the numbers of those rows blanked. */
    {
        u8 w[3];
        u32 cur = LIFE8(L_KIT_CUR), k = ARIA_NEW;
        /* The cursor and the toggles: Aria's status page ignores LEFT, RIGHT, L, R and SELECT (measured,
         * tools/spikes/samus-menu: only UP and DOWN move its own entry cursor), so LEFT and RIGHT walk a marker of
         * ours over the twelve abilities and SELECT switches the one under it, in Fusion's own word. Her record
         * carries those words across a crossing, so a beam she switches off stays off. Fusion's own pause menu has
         * no such toggle: its status screen only draws (mf src/status_screen.c), and the toggles are in its debug
         * menu (src/menus/pause_debug.c, read 2026-11-13). Ownership is not recorded anywhere yet, so this can
         * switch an ability on as well as off: a convenience of the demo, to revisit when the item logic exists. */
        if (cur >= 12)
            cur = 0;
        if (k & K_LEFT)
            cur = (cur + 11) % 12;
        if (k & K_RIGHT)
            cur = (cur + 1) % 12;
        if ((k & K_SELECT) && ((KIT_OWNED(kit_items[cur].word) >> kit_items[cur].bit) & 1)) {
            HER8(F_EQUIPMENT + 0x0A + kit_items[cur].word, 0) ^= (u8)(1u << kit_items[cur].bit);
            /* Her shot's tiles are Fusion's, loaded once at her arrival for the beam she had then (samus.c
             * load_proj_gfx, CTL+0x40 bit 1). A switch here changes which beam she fires, so they are loaded again
             * on her next update, when the menu closes; otherwise the shot keeps the look of the old beam (the
             * lead, 2026-11-13: "The beam seems to retain a blue sort of wave sprite when all beams are turned
             * off, it should resemble the basic base beam"). */
            *(volatile u8 *)(0x0203B000u + 0x40) |= 2;
        }
        LIFE8(L_KIT_CUR) = (u8)cur;
        w[0] = HER8(F_EQUIPMENT + 0x0A, 0);
        w[1] = HER8(F_EQUIPMENT + 0x0B, 0);
        w[2] = HER8(F_EQUIPMENT + 0x0C, 0);
        kit_tiles((volatile u32 *)chr, LIFE8(L_MENU_FG), LIFE8(L_MENU_PANEL));
        for (i = 0; i < 12; i++) {
            u32 bit = 1u << kit_items[i].bit, word = kit_items[i].word;
            u32 owned = (KIT_OWNED(word) & bit) != 0, on = (w[word] & bit) != 0;
            for (c = 0; c < 3; c++)
                bg1[(KIT_ROW + kit_items[i].row) * 32 + kit_items[i].col + c] =
                    (u16)(!owned ? MENU_PANEL : 0x1000 + kit_tile(on ? kit_items[i].code[c] : '-'));
            bg1[(KIT_ROW + kit_items[i].row) * 32 + kit_items[i].col - 1] =
                (u16)(i == cur ? 0x1000 + KIT_CUR_TILE : MENU_PANEL);
        }
        for (r = KIT_ROW; r <= KIT_ROW + 3; r++)        /* the figures those rows held are Soma's */
            for (c = 12; c <= 24; c++)
                bg0[r * 32 + c] = MENU_BLANK;
        for (c = KIT_LEFT; c <= KIT_LEFT + 6; c++)      /* the gaps between the codes */
            for (r = KIT_ROW; r <= KIT_ROW + 3; r++)
                if ((c - KIT_LEFT) == 3)
                    bg1[r * 32 + c] = MENU_PANEL;
        for (r = KIT_ROW; r <= KIT_ROW + 1; r++)
            bg1[r * 32 + KIT_RIGHT + 3] = MENU_PANEL;
    }
    pm = HER8(F_EQUIPMENT + 9, 0);
    if (pm) {
        dma32((u32)buf + 4 * 32, (u32)chr + MENU_PB_TILE * 32, 64);
        bg1[4 * 32 + 9] = 0x1000 + MENU_PB_TILE;
        bg1[4 * 32 + 10] = 0x1000 + MENU_PB_TILE + 1;
        bg1[4 * 32 + 15] = MENU_SLASH;
        life_menu_number(bg0 + 4 * 32, 12, HER8(F_EQUIPMENT + 8, 0));
        life_menu_number(bg0 + 4 * 32, 17, pm);
    }
    LIFE8(L_MENU) = 2;
}
