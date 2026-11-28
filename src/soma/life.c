/* Soma's life on the station (docs/design/m4-soma-life.md): the damage he takes, what he collects, recharge rooms,
 * the room's own damage, and Samus's kit while he plays. New code beside soma.c (movement, weapons), soma_gfx.c
 * (drawing) and hero.c (his record); nothing here runs unless the switch (SomaState +0) is set.
 *
 * Hooks (patches.json, block "soma-life"; each is a longjump at the routine's entry, and with the switch clear the
 * routine's own code runs through a stub in life_orig.s):
 *   SpriteUtilTakeDamageFromSprite 0x0800FE18 -> soma_take_damage    the hit's own damage, before Samus's suits
 *   SpriteUtilRefillEnergy         0x08012340 -> soma_refill_energy  a recharge pad's energy step
 *   SpriteUtilRefillMissiles       0x0801236C -> soma_refill_missiles
 *   SpriteUtilRefillPowerBombs     0x08012398 -> soma_refill_power_bombs
 *   SpriteUtilRefillSamus          0x080123C4 -> soma_refill_samus   an absorbed X (yellow, green, red, a Core-X)
 *
 * State: struct Life at IWRAM 0x03006180-0x030061BF (ASSUMED free on vanilla and MARS on the same evidence as the
 * unit's 0x03006000-0x0300613F: m3-soma-in-fusion.md 2; Fusion's start-up clears it with the rest of IWRAM). */
#include "kernel.h"
#include "numbers.h"

typedef unsigned char u8;
typedef unsigned short u16;
typedef signed short s16;
typedef int s32;
typedef unsigned u32;

struct Life {               /* at 0x03006180 */
    u8 inHit;               /* +00 1 while Fusion's damage routine runs for him (soma_take_damage) */
    u8 poseReq;             /* +01 the pose that routine asked for through SamusSetPose, 0 none */
    u16 lastRaw;            /* +02 the last hit's own damage (the sprite's figure x the multiplier), Fusion units */
    u16 lastCost;           /* +04 what that hit cost him, HP */
    u8 hits;                /* +06 hits taken through the hook */
    u8 refills;             /* +07 refill calls that gave him something */
    u16 lastHpGain;         /* +08 the last refill's HP */
    u16 lastMpGain;         /* +0A the last refill's MP */
    u8 hazard;              /* +0C the room's hazard under him this frame (mf HAZARD_*), 0 none */
    u8 hazT;                /* +0D frames since the last hazard tick */
    u8 hazKnockT;           /* +0E frames since the last cold knockback */
    u8 hazFlash;            /* +0F frames of the hazard flash left (soma_gfx.c) */
    u16 hazTicks;           /* +10 hazard ticks taken */
    u8 kitInit;             /* +12 1 = Samus's kit was read at this arrival (kit[] holds it) */
    u8 kitStores;           /* +13 records of hers written by this unit */
    u8 kit[0x14];           /* +14 her kit at his arrival: gEquipment +0..+0xC, the 3 bytes at 0x0300003B, the ability
                             *     count, and whether her record was valid */
    u8 dead;                /* +28 1 = his death began in this start-up (soma_life_death_begin) */
    u8 dieT;                /* +29 frames of the dying pose drawn (soma_gfx.c sa_hero_draw steps Aria's death animation
                             *     every second one; integration: this was Anim.pad, which combat.c's anim_done uses) */
};
#define L (*(volatile struct Life *)0x03006180)

/* soma.c's state (0x03006000) and hero.c's (0x03006120). */
#define SOMA_ON (*(volatile u8 *)0x03006000)
#define SOMA_KNOCK (*(volatile u8 *)0x03006003)
#define SOMA_HP (*(volatile u16 *)0x03006030)
#define SOMA_MP (*(volatile u16 *)0x03006032)
#define SOMA_LAST_ENERGY (*(volatile u16 *)0x03006034)
#define SOMA_DYING (*(volatile u8 *)0x03006039)
#define SH_MAXHP (*(volatile u16 *)0x03006128)
#define SH_MAXMP (*(volatile u16 *)0x0300612A)
#define BOX ((volatile u8 *)0x03006130)

extern volatile u8 sa_gEquipment[];             /* struct Equipment: +0 energy, +2 max, +4 missiles, +6 max, +8 power
                                                 * bombs, +9 max, +0xA beams, +0xB weapons, +0xC suit and misc */
extern volatile u8 sa_gSamusData[];
extern volatile u8 sa_gSamusAnimationInfo[];    /* +0 loadingSave: the stage of Fusion's dying sequence */
extern volatile u8 sa_gPermanentUpgrades[];     /* 0x0300003B, 3 bytes (vanilla: collected-tank counters) */
extern volatile u8 sa_gAbilityCount;            /* 0x0300001B */
extern volatile u8 sa_gWeaponHighlighted;       /* 0x0300124C */
extern void sa_TakeDamageFromSprite_orig(u32 kb, u32 slot, u32 mult);
extern u32 sa_RefillEnergy_orig(void);
extern u32 sa_RefillMissiles_orig(void);
extern u32 sa_RefillPowerBombs_orig(void);
extern void sa_RefillSamus_orig(u32 energy, u32 missiles, u32 powerBombs);
extern s32 sa_ClipdataCheckCurrentAffectingAtPosition(u16 y, u16 x);
extern void soma_set_pose(u8 pose);             /* soma.c */

#define EN (*(volatile u16 *)sa_gEquipment)
#define SUIT (sa_gEquipment[0x0C])
#define SMF_VARIA_SUIT 0x10
#define SMF_GRAVITY_SUIT 0x20
#define SPOSE_DYING 0x3E
#define SPOSE_KNOCKBACK_REQUEST 0xF9
#define SPOSE_HURT_REQUEST 0xFA
#define SPOSE_NONE 0xFF
#define PROBE_ENERGY 0x7000         /* Samus's energy while Fusion's routine computes the hit: far above any damage */

static void hud_tell(void)
{
    BOX[2] = (u8)SOMA_HP; BOX[3] = (u8)(SOMA_HP >> 8);
    BOX[4] = (u8)SOMA_MP; BOX[5] = (u8)(SOMA_MP >> 8);
}

/* H4 (numbers.h): Fusion's damage read as an Aria ATK, Aria's rule 2 x c x ATK - DEF, at least 1. m8 47: DEF is his
 * own, from his CON and what he wears (combat.c sc_def). m8-soma-mode.md 58: the figure is first put on the castle's
 * scale by the area he is in (numbers.h SOMA_DMG_IN_KNOTS); a boss's hit is not (soma_damage_boss). */
extern u32 sc_def(void);
extern volatile u8 soma_f_current_area;         /* Fusion's gCurrentArea */
static const u8 sKnots[7][6] = SOMA_DMG_IN_KNOTS;

/* The Aria ATK x 16 a Fusion figure stands for in this area: straight lines between the area's three knots,
 * proportional below the lowest and above the highest. */
static u32 aria_atk16(u32 f)
{
    u32 a = soma_f_current_area;
    const u8 *k = sKnots[a < 7 ? a : 0];
    if (f <= k[0])
        return f * k[3] * 16 / k[0];
    if (f <= k[1])
        return k[3] * 16 + (f - k[0]) * (u32)(k[4] - k[3]) * 16 / (u32)(k[1] - k[0]);
    if (f <= k[2])
        return k[4] * 16 + (f - k[1]) * (u32)(k[5] - k[4]) * 16 / (u32)(k[2] - k[1]);
    return f * k[5] * 16 / k[2];
}

u32 soma_damage_in(u32 raw)
{
    s32 a;
    if (!raw)
        return 0;
#ifdef SOMA_MUT_DMG_IN_OLD          /* the soma-fixes-1119c check's breakage: 2 x Fusion's figure - DEF, as before */
    a = (s32)(2 * raw * SOMA_DMG_IN_NUM / SOMA_DMG_IN_DEN) - (s32)sc_def();
#else
    a = (s32)((2 * aria_atk16(raw * SOMA_DMG_IN_NUM / SOMA_DMG_IN_DEN) + 8) / 16) - (s32)sc_def();
#endif
    return a < 1 ? 1 : (u32)a;
}

/* m8 49: a boss's or its Core-X's hit, on its own scale (numbers.h BOSS_DMG_IN), by 2 x figure - DEF. (Lane B, round 6's
 * batch: also soma.c's for Yakuza's slam, m8-soma-bosses.md 12.4.) */
u32 soma_damage_boss(u32 raw)
{
    s32 a;
    if (!raw)
        return 0;
    a = (s32)(2 * (raw * BOSS_DMG_IN_NUM / BOSS_DMG_IN_DEN) * SOMA_DMG_IN_NUM / SOMA_DMG_IN_DEN) - (s32)sc_def();
    return a < 1 ? 1 : (u32)a;
}

/* ---- m8-soma-mode.md 58: what sprites take from Fusion's energy themselves ----
 * The blue X's drain (mf blue_x.c BlueXAbsorbed: 3 a frame while it shrinks on her, 23 frames, then a hurt request),
 * Zazabi's and Yakuza's constant damage and the SA-X's ice beam write gEquipment.currentEnergy without
 * SpriteUtilTakeDamageFromSprite. Before, soma.c took a new measure of her energy every frame, so a drain cost him
 * only what its last frame took (1 HP for a blue X), and her energy stayed drained: with it near 0 the blue X asked a
 * hurt every frame (his hit sound and voice started twice a frame: the lead's "crazy buzzing sound"). Now what such a
 * routine takes is summed while it goes on (frames less than SOMA_DRAIN_GAP apart) and charged to him by
 * soma_damage_in as one hit, the part not yet charged each frame; her energy is put back each frame. */
struct Drain {              /* at 0x030066A4 (lane B's unused reserve; m3-heroes.md 6) */
    u16 raw;                /* +0 Fusion energy taken so far by the drain going on */
    u16 charged;            /* +2 HP charged for it so far */
    u16 lastE;              /* +4 her energy after his last ordinary frame (put back) */
    u16 frame;              /* +6 his frame count (SomaState +0x1C) when energy was last taken */
    u16 drains;             /* +8 parts charged */
    u16 lastCost;           /* +A HP the last drain has cost in all */
};
#define DR (*(volatile struct Drain *)0x030066A4)
#define SOMA_FRAMES (*(volatile u16 *)0x0300601C)
static u32 lose_hp(u32 cost);

/* raw more of Fusion's energy taken by a drain (or by one routine's hit): the HP to take now. A gap of
 * SOMA_DRAIN_GAP of his frames ends the sum. */
u32 soma_drain_cost(u32 raw)
{
    u32 all, c, f = SOMA_FRAMES;
#ifdef SOMA_MUT_DRAIN_OLD           /* the soma-fixes-1119c check's breakage: each part on its own, as before */
    return soma_damage_in(raw);
#endif
    if ((u16)(f - DR.frame) >= SOMA_DRAIN_GAP) {
        DR.raw = 0;
        DR.charged = 0;
    }
    DR.frame = (u16)f;
    DR.raw = (u16)(DR.raw + raw > 0xFFFF ? 0xFFFF : DR.raw + raw);
    all = soma_damage_in(DR.raw);
    c = all > DR.charged ? all - DR.charged : 0;
    DR.charged = (u16)all;
    DR.lastCost = (u16)all;
    DR.drains++;
    return c;
}

/* Her energy changed since his last ordinary frame (soma_life_frame compares, nothing more, every frame: the MARS demo
 * base has almost no time to spare in his heaviest swings, soma-weapon-gfx-mars-demo). Lower: a routine of Fusion's
 * own took it; charged and put back. Higher (a tank): kept. Only his ordinary frames compare: a ride on Samus's code
 * in between leaves what it took to be charged after it; a hand-over starts Fusion afresh (IWRAM cleared) and his
 * arrival sets the mark (soma_life_frame). Returns SPOSE_HURT_REQUEST when it killed him. */
static u32 drain_changed(u32 e)
{
    u32 req = SPOSE_NONE;
#ifndef SOMA_MUT_DRAIN_OLD
    if (e < DR.lastE) {
        u32 c = soma_drain_cost(DR.lastE - e);
        EN = DR.lastE;
        SOMA_LAST_ENERGY = DR.lastE;
        if (lose_hp(c)) {
            SOMA_LAST_ENERGY = (u16)(EN ? EN : 1);
            EN = 0;
            req = SPOSE_HURT_REQUEST;
        }
    }
#endif
    DR.lastE = EN;
    return req;
}

/* Takes `cost` HP from him. Returns 1 if that killed him (his HP is then 0 and Samus's energy is 0, which is how
 * Fusion's own SamusSetHurtPose is told that this hurt request is the last one). */
static u32 lose_hp(u32 cost)
{
    if (SOMA_HP > cost) {
        SOMA_HP -= (u16)cost;
        hud_tell();
        return 0;
    }
    SOMA_HP = 0;
    hud_tell();
    return 1;
}

/* soma.c asks at a hurt or freeze request: 1 = the request came from inside soma_take_damage, which measures the hit
 * itself; the request is kept and made again when the routine has returned. */
u32 soma_life_in_hit(u32 pose)
{
    if (!L.inHit)
        return 0;
    L.poseReq = (u8)pose;
    return 1;
}

/* SpriteUtilTakeDamageFromSprite(kbFlag, spriteSlot, dmgMultiplier), every base. With Soma in play Fusion's own
 * routine still does the arithmetic (sprite or secondary-sprite table, multiplier), but on a Samus with no suit bits
 * and a probe energy, so the figure it subtracts is the hit's own damage: not reduced by her Varia or Gravity suit
 * and not capped by her energy. Her energy and suit byte are put back before anything else runs. */
void soma_take_damage(u32 kb, u32 slot, u32 mult)
{
    u32 e0, s0, raw, cost;

    if (!SOMA_ON) {
        sa_TakeDamageFromSprite_orig(kb, slot, mult);
        return;
    }
    if (SOMA_DYING)
        return;
    e0 = EN;
    s0 = SUIT;
#ifndef SOMA_MUT_SUIT_DAMAGE            /* soma-life check, deliberate breakage: her suits and energy decide again */
    EN = PROBE_ENERGY;
    SUIT = (u8)(s0 & ~(SMF_VARIA_SUIT | SMF_GRAVITY_SUIT));
#endif
    L.inHit = 1;
    L.poseReq = 0;
    sa_TakeDamageFromSprite_orig(kb, slot, mult);
    L.inHit = 0;
#ifndef SOMA_MUT_SUIT_DAMAGE
    raw = PROBE_ENERGY - EN;
#else
    raw = e0 - EN;
#endif
    EN = (u16)e0;
    SUIT = (u8)s0;
    if (*(volatile u8 *)0x03006C41) {   /* (mirror.c Mh +1: the mirror on) */
        extern u32 mirror_raw(u32 slot, u32 raw);   /* lane S (mirror.c, m12-sax-soma.md): the SA-X's Soma's figure */
        raw = mirror_raw(slot, raw);
    }
    cost = soma_damage_in(raw);
    {
        /* m8 49: a boss's hit through its own scale (numbers.h BOSS_DMG_IN_NUM / DEN, provisional; 1 / 1 now); m8 58:
         * not through the areas' scale */
        extern u32 boss_sprite(u32 slot);
        if (raw && boss_sprite(slot))
            cost = soma_damage_boss(raw);
    }
    if (*(volatile u8 *)0x03006C58) {   /* Lane S, round 6 (mirror.c, m12-sax-soma.md 14.1): petrified, a hit costs twice
                                         * (Aria's sub_08021654) */
        extern u32 mirror_stone_cost(u32 cost);
        cost = mirror_stone_cost(cost);
    }
    {
        extern u32 souls_guard_hit(void);   /* Lane O2 (souls.c, m8-soma-souls.md 18): Final Guard blocks the hit */
        if (raw && souls_guard_hit())
            cost = 0;
    }
    L.lastRaw = (u16)raw;
    L.lastCost = (u16)cost;
    L.hits++;
    if (lose_hp(cost)) {
        SOMA_LAST_ENERGY = (u16)(e0 ? e0 : 1);
        EN = 0;                         /* Fusion's rule: a hurt request with no energy is the death */
        soma_set_pose(SPOSE_HURT_REQUEST);
        return;
    }
    SOMA_LAST_ENERGY = (u16)e0;         /* nothing left for soma_set_pose's own measure */
    {                                   /* Lane O2 (souls.c, m8-soma-souls.md 11): Arc Demon's MP for the hit */
        extern void souls_hurt(u32 cost);
        souls_hurt(cost);
    }
    if (L.poseReq)
        soma_set_pose(L.poseReq);
}

/* What a refill gives him: hpAdd HP and mpAdd MP (the caller's rule, numbers.h), capped by the maxima of his record.
 * Returns 1 if anything was gained. */
static u32 gain(u32 hpAdd, u32 mpAdd)
{
    u32 hp = SOMA_HP, mp = SOMA_MP, mhp = SH_MAXHP, mmp = SH_MAXMP, h, m;

#ifdef SOMA_MUT_NO_REFILL               /* soma-life check, deliberate breakage: refills give him nothing */
    return 0;
#endif
    h = hp + hpAdd;
    m = mp + mpAdd;
    if (h > mhp)
        h = mhp > hp ? mhp : hp;        /* never lowers him (a record with a maximum under his current figure) */
    if (m > mmp)
        m = mmp > mp ? mmp : mp;
    L.lastHpGain = (u16)(h - hp);
    L.lastMpGain = (u16)(m - mp);
    if (h == hp && m == mp)
        return 0;
    SOMA_HP = (u16)h;
    SOMA_MP = (u16)m;
    L.refills++;
    hud_tell();
    return 1;
}

/* SpriteUtilRefillSamus(energy, missiles, powerBombs): an absorbed X. Yellow gives (10, 0, 0), green (0, 2, 0), red
 * (500, 100, 10), a Core-X (400, 50, 10) (mf x_parasite_util.c, core_x.c). For Soma: the energy is HP and the
 * missiles are MP; power bombs have no meaning for him. Samus's figures are not touched. */
static void core_x_full(void);
void soma_refill_samus(u32 energy, u32 missiles, u32 powerBombs)
{
    if (!SOMA_ON)
        sa_RefillSamus_orig(energy, missiles, powerBombs);
    else
        gain((energy & 0xFFFF) * SOMA_X_HP_NUM, (missiles & 0xFFFF) * SOMA_REFILL_MP_NUM / SOMA_REFILL_MP_DEN);
#ifndef SOMA_MUT_CORE_X_HALF
    if (((energy & 0xFFFF) == 400 && (missiles & 0xFFFF) == 50 && (powerBombs & 0xFFFF) == 10)
        || ((energy & 0xFFFF) == 1000 && (missiles & 0xFFFF) == 1000 && (powerBombs & 0xFFFF) == 0))
        core_x_full();
#endif
}

/* R2 playtest, lane SW (the lead, 2026-11-24: "Recharge rooms and Aria save rooms should heal both Soma and Samus";
 * docs/design/m15-swap-anywhere.md 12): a recharge pad (and the ship, a recharge room too) also fills the other hero,
 * the figure the pad fills, once its own figure is full:
 *  - Samus recharging: Soma's record (his HP at an energy step, his MP at a missile step), through the kernel, written
 *    only when it changes and only when it is valid (a Soma never met is fresh, full);
 *  - Soma recharging: Samus's figures where they live while he is the hero, Fusion's own gEquipment (energy, missiles,
 *    power bombs to their maxima), which soma_life_store writes into her record at his exit or save.
 * SOMA_MUT_NO_HEAL_OTHER (a check's breakage): the other hero is left as he or she is. */
#define HEAL_HP 0
#define HEAL_MP 1
static u32 life_crc16(const u8 *p, u32 n);
static void heal_other(u32 what)
{
#ifdef SOMA_MUT_NO_HEAL_OTHER
    return;
#endif
    if (SOMA_ON) {
        volatile u8 *e = sa_gEquipment;
        if (what == HEAL_HP) {
            e[0] = e[2];
            e[1] = e[3];
        } else {
            e[4] = e[6];
            e[5] = e[7];
            e[8] = e[9];
        }
        return;
    }
    {
        u32 r[KERNEL_HERO_SOMA_SIZE / 4];
        u8 *b = (u8 *)r, *p = b + 0x10;              /* hero.c's record: a 16-byte header, his block */
        u32 o = what == HEAL_HP ? 0x1E : 0x20, c;

        if (!kernel_hero_read(KERNEL_HERO_SOMA, r) || b[0] != 2 || b[1] != 1 || (b[2] | (u32)b[3] << 8) != 0x1A0
            || (b[4] | (u32)b[5] << 8) != life_crc16(p, 0x1A0))
            return;
        if (p[o] == p[o + 4] && p[o + 1] == p[o + 5])
            return;
        p[o] = p[o + 4];
        p[o + 1] = p[o + 5];
        c = life_crc16(p, 0x1A0);
        b[4] = (u8)c;
        b[5] = (u8)(c >> 8);
        kernel_hero_write(KERNEL_ENGINE_FUSION, KERNEL_HERO_SOMA, b);
    }
}

/* A recharge pad's steps (mf recharge_pad.c, gunship.c): each returns 1 while it is still filling, and the pad goes
 * on to the next figure when it returns 0. Fusion's step is 10; his is 10 by the same rule as an X. An energy pad
 * fills his HP, an ammunition pad his MP, a pad for both fills both. */
u32 soma_refill_energy(void)
{
    u32 r = SOMA_ON ? gain(10 * SOMA_REFILL_HP_NUM / SOMA_REFILL_HP_DEN, 0) : sa_RefillEnergy_orig();

    if (!r)
        heal_other(HEAL_HP);
    return r;
}

u32 soma_refill_missiles(void)
{
    u32 r = SOMA_ON ? gain(0, 10 * SOMA_REFILL_MP_NUM / SOMA_REFILL_MP_DEN) : sa_RefillMissiles_orig();

    if (!r)
        heal_other(HEAL_MP);
    return r;
}

u32 soma_refill_power_bombs(void)
{
    if (!SOMA_ON)
        return sa_RefillPowerBombs_orig();
    return 0;
}

/* R2 batch 16, lane K (the lead, 2026-11-27: "Any heal, like a save or Orb in the castle or a recharge room or Core-X in
 * the station should heal both characters back to full"; docs/design/m14-swap.md 11): absorbing a Core-X, by either hero,
 * fills both: the hero in play to full (Samus's energy, missiles and power bombs, the low-health flag off; Soma's HP and
 * MP to his record's maxima), after what the absorption itself gives, and the other hero (heal_other: Soma's record,
 * or Samus's figures in gEquipment while he plays). A Core-X is told by its refill: every Core-X absorption calls
 * SpriteUtilRefillSamus(400, 50, 10) (mf core_x.c, the abilities' Core-X; beam_core_x.c, the beams' and the SA-X's Ice
 * Beam Core-X; MARS changes neither call: no MARS source names the routine), and no X parasite does (500/100/10,
 * 0/2/0, 10/0/0: x_parasite_util.c); the SO-X's Core-X at the Omega is soma.c omega_frame's call of this routine with
 * (1000, 1000, 0), its only caller with those (grep of src). Breakage SOMA_MUT_CORE_X_HALF (tools/emu_checks/
 * heal_both.py): a Core-X gives only what it gave before. */
static void core_x_full(void)
{
    if (SOMA_ON) {
        gain(0xFFFF, 0xFFFF);                   /* capped at his record's maxima */
    } else {
        volatile u8 *e = sa_gEquipment;
        e[0] = e[2];
        e[1] = e[3];
        e[4] = e[6];
        e[5] = e[7];
        e[8] = e[9];
        e[0x0F] = 0;                            /* lowHealth, as the statue's fill (sm_life_statue) */
    }
    heal_other(HEAL_HP);
    heal_other(HEAL_MP);
}

/* ---- The room's own damage (mf SamusHazardDamage, which runs inside SamusUpdate and so never ran for him) ----
 * Samus's suits do not protect Soma (m4-soma-life.md 5); his souls do, as her suits protect her (the lead, 2026-11-17,
 * "Yes, Fusion's rates"; m8-soma-mode.md 33): Galamoth (ability soul 5, owned and switched on) is the Varia Suit to
 * him, Galamoth with Skula (yellow 2) equipped the Gravity Suit. Fusion's periods, read (timer > N of CONVERT_SECONDS):
 *   nothing:           acid every frame, lava every 3rd, heat and cold every 10th, the knockback cold every 4th with
 *                      a push every 88 frames;
 *   Galamoth:          acid every 2nd, lava every 5th; heat and cold nothing;
 *   Galamoth + Skula:  acid every 4th; nothing else.
 * Skula alone protects from nothing (Fusion's Gravity Suit comes with the Varia's; the lead named the two together).
 * Each tick costs SOMA_HAZARD_HP. Water does nothing here (soma.c moves him in it). Returns the pose request for
 * Fusion (soma_update returns it, as SamusUpdate does): SPOSE_HURT_REQUEST when the tick killed him,
 * SPOSE_KNOCKBACK_REQUEST for the cold push, else SPOSE_NONE. */
#define HAZARD_LAVA 2
#define HAZARD_ACID 3
#define HAZARD_HEAT 4
#define HAZARD_COLD_KNOCKBACK 5
#define HAZARD_COLD 6
#define WTR ((volatile u8 *)0x03006390)     /* soma.c struct Water: +0 yellow soul, +1 Galamoth (combat.c sc_resolve) */
#define YELLOW_SKULA 2

/* 0 nothing, 1 Galamoth (Varia), 2 Galamoth and Skula (Gravity). */
static u32 protection(void)
{
    u32 g = WTR[1], sk = WTR[0] == YELLOW_SKULA;
#ifdef SOMA_MUT_HAZARD_NO_GALAMOTH      /* the soma-hazard check's breakage: Galamoth protects nothing */
    g = 0;
#endif
#ifdef SOMA_MUT_HAZARD_NO_SKULA         /* the soma-hazard check's breakage: Skula adds nothing */
    sk = 0;
#endif
    return !g ? 0 : sk ? 2 : 1;
}

static u32 hazard_step(void)
{
    u32 hz = (u32)sa_ClipdataCheckCurrentAffectingAtPosition(*(volatile u16 *)(sa_gSamusData + 0x18),
                                                             *(volatile u16 *)(sa_gSamusData + 0x16)) & 0xFF;
    u32 period = 0, push = 0, pr;

    L.hazard = (u8)hz;
    if (L.hazFlash)
        L.hazFlash--;
    pr = protection();
    if (pr == 2) {
        if (hz == HAZARD_ACID)
            period = 4;
    } else if (pr == 1) {
        if (hz == HAZARD_ACID)
            period = 2;
        else if (hz == HAZARD_LAVA)
            period = 5;
    } else if (hz == HAZARD_ACID)
        period = 1;
    else if (hz == HAZARD_LAVA)
        period = 3;
    else if (hz == HAZARD_HEAT || hz == HAZARD_COLD)
        period = 10;
    else if (hz == HAZARD_COLD_KNOCKBACK)
        period = 4;
    if (!period) {
        L.hazT = 0;
        L.hazKnockT = 0;
        return SPOSE_NONE;
    }
    if (hz == HAZARD_COLD_KNOCKBACK && ++L.hazKnockT > 87) {
        L.hazKnockT = 0;
        push = 1;
    }
    if (++L.hazT >= period) {
        L.hazT = 0;
        L.hazTicks++;
        L.hazFlash = 4;
        if (lose_hp(SOMA_HAZARD_HP)) {
            SOMA_LAST_ENERGY = (u16)(EN ? EN : 1);
            EN = 0;
            return SPOSE_HURT_REQUEST;
        }
    }
    return push ? SPOSE_KNOCKBACK_REQUEST : SPOSE_NONE;
}

/* ---- Samus's kit while he plays (the lead's provisional rule: a station tank, ability or expansion he touches goes
 * to her kit, as Fusion's own code does it, and must be in her record) ----
 * Fusion's and MARS's pickup code writes gEquipment and the bytes at 0x0300003B, whoever touched the item. At his
 * arrival her kit is read (and, if she has a valid record, loaded from it, as src/fusion/crossing.c native_apply does
 * for her: the record is the truth of her kit, the slot only its last station copy). At an exit and at a station save
 * her record is written from RAM when it was valid, or when her kit is no longer what it was at his arrival (he
 * collected something): so the next time she plays, the arrival's native_apply finds it. Her record stays not valid
 * when he collected nothing and she has never played: the slot is then still the truth (contract 7.1). */
#define NR_HDR 0x10
#define NR_PAYLOAD 0x20

static u32 life_crc16(const u8 *p, u32 n)
{
    u32 c = 0xFFFF, i, b;
    for (i = 0; i < n; i++) {
        c ^= (u32)p[i] << 8;
        for (b = 0; b < 8; b++)
            c = (c & 0x8000) ? ((c << 1) ^ 0x1021) & 0xFFFF : (c << 1) & 0xFFFF;
    }
    return c;
}

static void kit_read(volatile u8 *k)
{
    u32 i;
    for (i = 0; i < 0x0D; i++)
        k[i] = sa_gEquipment[i];
    for (i = 0; i < 3; i++)
        k[0x0D + i] = sa_gPermanentUpgrades[i];
    k[0x10] = sa_gAbilityCount;
}

static void kit_arrival(void)
{
    u32 r[KERNEL_HERO_SAMUS_SIZE / 4];
    const u8 *b = (const u8 *)r, *p = b + NR_HDR;
    u32 i, valid;

    valid = kernel_hero_read(KERNEL_HERO_SAMUS, r) && b[0] == 1 && b[1] == 1 && b[2] == NR_PAYLOAD && b[3] == 0
        && (b[4] | (u32)b[5] << 8) == life_crc16(p, NR_PAYLOAD);
    if (valid) {
        for (i = 0; i < 0x0D; i++)
            sa_gEquipment[i] = p[i];
        sa_gEquipment[0x0F] = (u8)((p[0] | (u32)p[1] << 8) < 30);
        for (i = 0; i < 3; i++)
            sa_gPermanentUpgrades[i] = p[0x10 + i];
        sa_gAbilityCount = p[0x14];
    }
    kit_read(L.kit);
    L.kit[0x11] = (u8)valid;
    L.kitInit = 1;
}

/* Called by hero.c's soma_hero_store (an exit, before kernel_save_mark_live; a station save, before
 * kernel_save_commit_begin), before his own record is written. */
void soma_life_store(void)
{
    u32 r[KERNEL_HERO_SAMUS_SIZE / 4];
    u8 *b = (u8 *)r, *p = b + NR_HDR;
    u8 now[0x11];
    u32 i, c, changed = 0;

#ifdef SOMA_MUT_NO_KIT_RECORD           /* soma-life check, deliberate breakage: her record is never written */
    return;
#endif
    if (!SOMA_ON || !L.kitInit)
        return;
    kit_read((volatile u8 *)now);
    for (i = 2; i < 0x11; i++)          /* +0, +1 are her current energy: not a thing he can collect */
        if (now[i] != L.kit[i])
            changed = 1;
    if (!changed && !L.kit[0x11])
        return;
    for (i = 0; i < 0x10; i++)
        p[i] = sa_gEquipment[i];
    for (i = 0; i < 3; i++)
        p[0x10 + i] = sa_gPermanentUpgrades[i];
    p[0x13] = sa_gWeaponHighlighted;
    p[0x14] = sa_gAbilityCount;
    for (i = 0x15; i < NR_PAYLOAD; i++)
        p[i] = 0;
    c = life_crc16(p, NR_PAYLOAD);
    b[0] = 1; b[1] = 1; b[2] = NR_PAYLOAD; b[3] = 0; b[4] = (u8)c; b[5] = (u8)(c >> 8); b[6] = 0xF0;
    for (i = 7; i < NR_HDR; i++)
        b[i] = 0;
    kernel_hero_write(KERNEL_ENGINE_FUSION, KERNEL_HERO_SAMUS, b);
    L.kitStores++;
}

/* Once a frame from soma_update while he moves himself (not while Samus's code carries the body). Returns a pose
 * request for Fusion or SPOSE_NONE. */
u32 soma_life_frame(void)
{
    u32 req, e;
    if (!L.kitInit) {
        kit_arrival();
        DR.lastE = EN;                  /* m8 58: the mark her energy is compared with */
    }
    if (SOMA_DYING)
        return SPOSE_NONE;
    e = EN;
    if (e != DR.lastE) {
        req = drain_changed(e);
        if (req != SPOSE_NONE)
            return req;
    }
    return hazard_step();
}

/* m8-soma-mode.md 60 (the lead, 2026-11-19: "The low-health alarm is permanently playing now. It should only play if
 * player health is less than 30HP"). Fusion's alarm (mf samus.c SamusCheckPlayLowHealthSound: song 0x8D every 16
 * frames while gEquipment.lowHealth, not while dying or held) reads Samus's flag, which her energy sets (mf hud.c, at an
 * energy update; life.c kit_arrival from her record), so while he played it followed her energy. Reached through
 * sSamusPlayLowHealthSoundFunctionPointer (patches.json "soma-low-health"): with Soma the hero the flag is his HP under
 * SOMA_LOW_HP for the call, Samus's own put back after it. */
#define LOW_HEALTH (sa_gEquipment[0x0F])
#define SOMA_LOW_HP 30
extern void sa_SamusCheckPlayLowHealthSound(void);
void soma_low_health(void)
{
    u8 keep;
#ifdef SOMA_PROF                    /* round 5, lane B, test images only (m8-soma-bosses.md 11): the in-game frame's last
                                     * call, so the line its work ends on (VCOUNT), either hero, at 0x03006D70 (lane B's
                                     * round-5 range, unused in other images): +0 the last, +1 the frames counted */
    ((volatile u8 *)0x03006D70)[0] = (u8)*(volatile u16 *)0x04000006;
    ((volatile u8 *)0x03006D70)[1]++;
#endif
    if (!SOMA_ON) {
        sa_SamusCheckPlayLowHealthSound();
        return;
    }
    keep = LOW_HEALTH;
#ifndef SOMA_MUT_LOW_HEALTH_HERS        /* the soma-fixes-1119e check's breakage: her flag decides, as before */
    LOW_HEALTH = (u8)(SOMA_HP < SOMA_LOW_HP);
#endif
    sa_SamusCheckPlayLowHealthSound();
    LOW_HEALTH = keep;
}

/* His death begins (soma.c, after Fusion's SamusSetHurtPose made the dying pose). Fusion's sequence runs on Samus's
 * code as before (black, the sound, the white flash, the counter that ends in game mode 8 and the kernel's restore),
 * with two changes, both by starting its stage byte (gSamusAnimationInfo.loadingSave) at 1 instead of 0:
 *   - stage 0 copies two pieces of Samus's own dying graphics (her hair) into OBJ tiles 0x48-0x4A and 0x68-0x69 from
 *     SamusUpdateGraphics every frame (mf samus.c, case SPOSE_DYING). Those tiles are the lower left corner of his
 *     64 x 64 cell: that was the stray piece at his feet. From stage 1 on nothing is copied.
 *   - stage 0 slides the body to the middle of the screen (SamusDying). He falls where he was hit, as in the castle.
 * The sequence's timing does not read the stage before its own counter ends (SamusDyingGfx), so it is unchanged. */
void soma_life_death_begin(void)
{
    L.dead = 1;
#ifndef SOMA_MUT_DEATH_STAGE0           /* soma-life check, deliberate breakage: Fusion's stage 0 runs (the hair) */
    if (sa_gSamusData[1] == SPOSE_DYING) {
        sa_gSamusAnimationInfo[0] = 1;
        *(volatile s16 *)(sa_gSamusData + 0x1A) = 0;    /* xVelocity */
        *(volatile s16 *)(sa_gSamusData + 0x1C) = 0;    /* yVelocity */
    }
#endif
}
