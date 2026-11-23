/* Soma as the visitor hero in Fusion: who walks in, and his record (docs/design/m3-soma-in-fusion.md).
 *
 * The kernel's shared block holds who the hero is and one record per hero (docs/design/m3-hero-kernel.md). This file
 * is the Soma unit's side of that contract inside Fusion:
 *
 *  - soma_resolve() runs once per start-up of Fusion (every arrival, Continue, the restore after a death: each is a
 *    fresh start of the engine, and Fusion's start-up clears IWRAM, which clears SH.resolved). It is called from the
 *    first SamusUpdateGraphics or SamusUpdate of the start-up (both main-loop code in System mode, never the VBlank
 *    handler), asks kernel_hero_active() and, when the hero is Soma, sets the switch byte and fills his HP and MP
 *    from his record (or his new-game numbers when the record is not valid). When the hero is Samus it does nothing
 *    else: Fusion's own code runs as with no unit.
 *  - soma_hero_store() is what Fusion's exit and save-station hooks (src/fusion/crossing.c) call, through the word
 *    SH.store, when Soma is the hero: it re-reads his record from the kernel, puts his current HP and MP into it,
 *    re-seals its header (port-hero-records.md: CRC-16 CCITT of the payload) and writes it back. The pointer is the
 *    only link between the two units: the build links each unit against the kernel only, and the word is 0 whenever
 *    Samus is the hero or nothing resolved yet, so the Fusion hook then does nothing.
 *
 * RAM: SH at IWRAM 0x03006120-0x0300612F (after the drawing unit's saved label tiles, inside the range the test unit
 * already used and measured free; ASSUMED free on the same evidence). The record buffer is EWRAM 0x0203E800, the
 * hero-rec test unit's buffer, used only inside one call (never held across frames).
 */
#include "kernel.h"
#include "numbers.h"

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned u32;

struct SomaHero {           /* at 0x03006120 */
    u8 resolved;            /* +0 1 = soma_resolve ran in this start-up */
    u8 hero;                /* +1 the kernel's active hero at that time */
    u8 recValid;            /* +2 Soma's record was valid at the arrival */
    u8 stores;              /* +3 records written (diagnostic) */
    u32 store;              /* +4 address of soma_hero_store (Thumb bit set) while Soma is the hero, else 0 */
    u16 maxHp, maxMp;       /* +8 +A from the record (0 = no cap known) */
    u16 arrHp, arrMp;       /* +C +E HP and MP at the arrival (diagnostic) */
};
#define SH (*(volatile struct SomaHero *)0x03006120)

/* soma.c's state (0x03006000): +0 switch, +0x30 HP, +0x32 MP. */
#define SOMA_ON (*(volatile u8 *)0x03006000)
#define SOMA_HP (*(volatile u16 *)0x03006030)
#define SOMA_MP (*(volatile u16 *)0x03006032)
#define SOMA_ABIL (*(volatile u8 *)0x03006022)

#define REC ((volatile u8 *)0x0203E800)
#define HDR 0x10
#define REC_HERO_SOMA 2             /* port-hero-records.md: header hero id 1 Samus, 2 Soma */
#define REC_VERSION 1
#define REC_ENGINE_FUSION 0xF0
#define PAYLOAD (KERNEL_HERO_SOMA_SIZE - HDR)
/* Offsets in the record of the Aria player block's fields (block at +0x10; cvaos ewram.h, block 0x0201325C). */
#define R_HP (HDR + 0x1E)           /* currentHP  0x0201327A */
#define R_MP (HDR + 0x20)           /* currentMP  0x0201327C */
#define R_MAXHP (HDR + 0x22)        /* maxHP      0x0201327E */
#define R_MAXMP (HDR + 0x24)        /* maxMP      0x02013280 */
#define R_LEVEL (HDR + 0x1D)        /* currentLevel 0x02013279 */
#define R_STATS (HDR + 0x26)        /* baseStats[4] 0x02013282: STR, CON, INT, LCK */
#define R_EXP (HDR + 0x30)          /* currentExperience (u32) 0x0201328C */
#define R_ABIL_OWN (HDR + 0x136)    /* abilitySoulInventory 0x02013392: one nibble per ability soul, soul 0 low */
#define R_ABIL_ON (HDR + 0x13A)     /* ability souls switched on 0x02013396: bit n = soul n (cvaos sub_08032AB8) */
#define STATION_ABILITIES 5         /* the ability souls read: 0 back-dash, 1 slide, 2 double jump, 4 Hippogryph (m5);
                                     * 3 is read but has no move on the station (soma.c SomaState +0x22 uses Aria's
                                     * bit order) */

/* m8 experience (docs/design/m8-soma-mode.md 20): IWRAM 0x03006178-0x0300617F (m3-heroes.md 6). */
struct SomaExp {            /* at 0x03006178 */
    u8 grown;               /* +0 his record's growth (experience, level, maxima, stats) changed since the arrival */
    u8 levels;              /* +1 levels gained on the station (diagnostic) */
    u16 last;               /* +2 experience the last kill gave */
    u16 kills;              /* +4 kills that gave experience */
    u8 lastId;              /* +6 sprite id of the last */
    u8 lastArea;            /* +7 Fusion's area at the last */
};
#define E (*(volatile struct SomaExp *)0x03006178)
#define EXP_MAX 99999999u           /* Aria's cap (0x05F5E0FF; its kill code, cvaos asm code_08060B98.s at _08068450) */
#define LEVEL_MAX 99
#define KEEP_N 17                   /* the growth: level (1), maxima and stats (12), experience (4) */

extern volatile u8 sa_gSpriteData[];
extern const u16 soma_f_primary_stats[];     /* Fusion's sPrimarySpriteStats: 7 halfwords a sprite, health first */
extern volatile u8 soma_f_current_area;      /* Fusion's gCurrentArea */
extern const u8 soma_a_lv_str[], soma_a_lv_con[], soma_a_lv_int[], soma_a_lv_mp[];   /* Aria's level tables */
static const u16 EXP_PER16[7] = SOMA_EXP_PER16;

void soma_hero_store(void);
void soma_hero_abilities(void);
extern void sc_resolve(void);

static u32 crc16(volatile const u8 *p, u32 n)
{
    u32 c = 0xFFFF, i, b;
    for (i = 0; i < n; i++) {
        c ^= (u32)p[i] << 8;
        for (b = 0; b < 8; b++)
            c = (c & 0x8000) ? ((c << 1) ^ 0x1021) & 0xFFFF : (c << 1) & 0xFFFF;
    }
    return c;
}

static u32 rd16(u32 off) { return REC[off] | (u32)REC[off + 1] << 8; }
static void wr16(u32 off, u32 v) { REC[off] = (u8)v; REC[off + 1] = (u8)(v >> 8); }
static u32 rd32(u32 off) { return rd16(off) | rd16(off + 2) << 16; }
static void wr32(u32 off, u32 v) { wr16(off, v & 0xFFFF); wr16(off + 2, v >> 16); }

/* The growth's bytes in the record, in KEEP_N order. */
static u32 keep_off(u32 i)
{
    return i == 0 ? R_LEVEL : i < 13 ? R_MAXHP + i - 1 : R_EXP + i - 13;
}

/* Aria's level-up, sub_08033CAC (cvaos code_08033CAC.c, read), on his record: while his level is under 99 and his
 * experience reaches f(level + 1), f(x) = x (x + 1) (3x + 8): maximum HP + 12; maximum MP, STR and CON from Aria's
 * tables (indexed by level / 5); INT from its table, but + 1 when the level is divisible by 4; LCK + 1; level + 1.
 * The tables are Aria's own, read from Aria's ROM in the image. Current HP and MP are left as they are (Aria's rule:
 * the function touches only the maxima). Returns the levels gained. */
static u32 level_up(void)
{
    u32 n = 0, lv = REC[R_LEVEL], xp = rd32(R_EXP);
    while (lv < LEVEL_MAX && (lv + 1) * (lv + 2) * (3 * lv + 11) <= xp) {
        u32 k = lv / 5;
        wr16(R_MAXHP, rd16(R_MAXHP) + 12);
        wr16(R_MAXMP, rd16(R_MAXMP) + soma_a_lv_mp[k]);
        wr16(R_STATS, rd16(R_STATS) + soma_a_lv_str[k]);
        wr16(R_STATS + 2, rd16(R_STATS + 2) + soma_a_lv_con[k]);
        wr16(R_STATS + 4, rd16(R_STATS + 4) + ((lv & 3) ? soma_a_lv_int[k] : 1));
        wr16(R_STATS + 6, rd16(R_STATS + 6) + 1);
        lv++;
        n++;
    }
    REC[R_LEVEL] = (u8)lv;
    return n;
}

/* m8 (the lead, 2026-11-17: "Add experience to killing station enemies"): his swing (soma.c) or his spear (combat.c)
 * left sprite slot `slot` with health 0. Its experience: the sprite's spawn health in Fusion's own stat table times
 * the area's factor (numbers.h SOMA_EXP_PER16), at least 1; added to his record as Aria's kill code adds it (capped
 * at 99,999,999), then Aria's level rule. Secondary sprites (properties bit 7: parts of a primary) give nothing, as
 * that table does not cover them. Nothing when his record was not valid at the arrival (no level to raise). */
void soma_hero_kill(u32 slot)
{
    volatile u8 *sp = sa_gSpriteData + slot * 0x38;
    u32 id = sp[0x1D], area = soma_f_current_area, xp;

    if (!SH.recValid || !SOMA_ON || (sp[0x34] & 0x80) || id >= SOMA_F_SPRITES)
        return;
#ifdef SOMA_MUT_NO_EXP              /* the soma-exp check's breakage: kills give nothing */
    return;
#endif
    if (area > 6)
        area = 6;
    xp = (u32)soma_f_primary_stats[id * 7] * EXP_PER16[area] / 16;
    {
        extern u32 souls_exp(u32 xp);   /* Lane O2 (souls.c, m8-soma-souls.md 15): Erinys, Aria's x 0x133 / 256 */
        xp = souls_exp(xp);
    }
    if (xp == 0)
        xp = 1;
    E.last = (u16)(xp > 0xFFFF ? 0xFFFF : xp);
    E.lastId = (u8)id;
    E.lastArea = (u8)area;
    E.kills++;
    xp += rd32(R_EXP);
    wr32(R_EXP, xp > EXP_MAX ? EXP_MAX : xp);
    {
        extern void sc_level_up(u32 levels);    /* lane E, m8 47 and 50: his figures again, and the LEVEL UP sign */
        u32 n = level_up();
        E.levels += (u8)n;
        if (n)
            sc_level_up(n);
    }
    SH.maxHp = (u16)rd16(R_MAXHP);
    SH.maxMp = (u16)rd16(R_MAXMP);
    E.grown = 1;
}

/* His abilities on the station: the visitor's grant, then every ability soul he owns and has switched on in his
 * record. At the arrival (soma_resolve), and again when his page changes a switch (menu.c). */
void soma_hero_abilities(void)
{
#if SOMA_OWN_MOVES && !defined(SOMA_MUT_MODE_SLIDE)  /* the soma-mode check's breakage: the slide given too */
    SOMA_ABIL = SOMA_MODE_ABILITIES;
#else
    SOMA_ABIL = SOMA_VISITOR_ABILITIES;
#endif
#ifndef SOMA_MUT_ABIL_GRANT_ONLY    /* the soma-abilities check's deliberate breakage: the grant only, as before */
    if (SH.recValid) {
        /* m5 (the lead's rule: his station behaviour copies the castle's): an ability soul he owns and has switched
         * on in his record works here as in Aria (sub_08032AB8 asks the same two things). The visitor grant above
         * (back-dash and slide) stays for a Soma without them: the slide is his only way through Fusion's one-block
         * passages (numbers.h; a decision for the lead whether a Soma without the souls should lose them). */
        u32 n;
        for (n = 0; n < STATION_ABILITIES; n++)
            if (((REC[R_ABIL_OWN + n / 2] >> (n & 1 ? 4 : 0)) & 0x0F) && (REC[R_ABIL_ON] >> n & 1))
                SOMA_ABIL |= (u8)(1u << n);
    }
#endif
}

/* Round R2, lane X2 (m14-crossings.md 8.8): his own ways through a one-block passage are in his record: Skeleton Blaze
 * (ability soul 1, owned: switched off it is one menu away) or the Giant Bat (blue byte 2: its nibbles at byte - 1 in
 * both groups, as pickups.c and doppel.c read them). The logic asks the same of a passage (convert_aria.py "slide").
 * No record: neither. soma.c's passage_stuck gives a slide out of a passage to a Soma without both. */
u32 soma_hero_passage_soul(void)
{
    if (!SH.recValid)
        return 0;
    return ((REC[R_ABIL_OWN] >> 4) & 0x0F) || ((REC[HDR + 0xF8] >> 4) & 0x0F) || ((REC[HDR + 0x105] >> 4) & 0x0F);
}

/* A record is Soma's and whole: header hero id, version, size and CRC (port-hero-records.md). */
static u32 record_ok(void)
{
    return REC[0] == REC_HERO_SOMA && REC[1] == REC_VERSION && rd16(2) == PAYLOAD && rd16(4) == crc16(REC + HDR, PAYLOAD);
}

void soma_resolve(void)
{
    u32 hero;

    if (SH.resolved)
        return;
    SH.resolved = 1;
    SH.store = 0;
    hero = kernel_hero_active();
    SH.hero = (u8)hero;
    if (hero != KERNEL_HERO_SOMA)
        return;                     /* Samus, the native hero: nothing of this unit runs */
    SH.recValid = (u8)(kernel_hero_read(KERNEL_HERO_SOMA, (void *)REC) && record_ok());
    if (SH.recValid) {
        u32 hp = rd16(R_HP), mp = rd16(R_MP);
        SH.maxHp = (u16)rd16(R_MAXHP);
        SH.maxMp = (u16)rd16(R_MAXMP);
        if (hp & 0x8000)
            hp = 0;                 /* s16 in Aria */
        if (mp & 0x8000)
            mp = 0;
        if (hp == 0)
            hp = 1;                 /* a record is never written dead (a death restores the checkpoint instead) */
        SOMA_HP = (u16)hp;
        SOMA_MP = (u16)mp;
    } else {
        SH.maxHp = SOMA_FRESH_HP;
        SH.maxMp = SOMA_FRESH_MP;
        SOMA_HP = SOMA_FRESH_HP;
        SOMA_MP = SOMA_FRESH_MP;
    }
    SH.arrHp = SOMA_HP;
    SH.arrMp = SOMA_MP;
    sc_resolve();                   /* stage 4 (combat.c): the weapon and red soul equipped in his record */
    soma_hero_abilities();
    SH.store = (u32)soma_hero_store;
    SOMA_ON = 1;
#if AOF_ONE_POOL
    {
        extern void soma_pk_foreign_drain(void);   /* m14 (pickups.c): what Samus took for him, his now */
        soma_pk_foreign_drain();
    }
#endif
}

/* m8 (menu.c, his page): what he has equipped changed in REC; his HP and MP now, the record's check, and the kernel's
 * copy follow at once (an exit's write of his record, not a commit), so that an exit's store, which reads the record
 * back from the kernel first, keeps the change. Nothing when his record was not valid at the arrival. */
void soma_hero_rec_commit(void)
{
    if (!SH.recValid || !SOMA_ON)
        return;
    wr16(R_HP, SOMA_HP);
    wr16(R_MP, SOMA_MP);
    wr16(4, crc16(REC + HDR, PAYLOAD));
    REC[6] = REC_ENGINE_FUSION;
    kernel_hero_write(KERNEL_ENGINE_FUSION, KERNEL_HERO_SOMA, (const void *)REC);
    SH.stores++;
}

/* Called by Fusion's exit (before kernel_save_mark_live) and save-station commit (before kernel_save_commit_begin)
 * hooks while Soma is the hero. Writes nothing when his record was not valid at the arrival: the unit cannot build an
 * Aria player block from nothing (level, stats, equipment, souls live there), so a first visit's HP and MP last only
 * until he leaves (docs/design/m3-soma-in-fusion.md 4). */
extern void soma_life_store(void);   /* life.c: Samus's record, when he collected something of hers (m4-soma-life.md) */

void soma_hero_store(void)
{
    u8 keep[KEEP_N];
    u32 i, grown;

    soma_life_store();
    if (!SH.recValid || !SOMA_ON)
        return;
    /* m8: what the station's kills grew (soma_hero_kill) lives only in REC until now; the read below replaces REC
     * with the kernel's copy, so the growth is carried across it. */
    grown = E.grown;
#ifdef SOMA_MUT_EXP_NOT_KEPT        /* the soma-exp check's breakage: the exit forgets it */
    grown = 0;
#endif
    for (i = 0; i < KEEP_N; i++)
        keep[i] = REC[keep_off(i)];
    if (!kernel_hero_read(KERNEL_HERO_SOMA, (void *)REC) || !record_ok())
        return;
    if (grown)
        for (i = 0; i < KEEP_N; i++)
            REC[keep_off(i)] = keep[i];
    wr16(R_HP, SOMA_HP);
    wr16(R_MP, SOMA_MP);
    wr16(4, crc16(REC + HDR, PAYLOAD));
    REC[6] = REC_ENGINE_FUSION;
    kernel_hero_write(KERNEL_ENGINE_FUSION, KERNEL_HERO_SOMA, (const void *)REC);
    SH.stores++;
}
