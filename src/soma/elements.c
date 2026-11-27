/* The Soma unit: the station's enemies' weaknesses and resistances to his attacks' elements (docs/design/
 * m11-soma-elements.md; the lead's table, 00-lead-directives.md 2026-11-19 "after round 4" and "round 5's questions
 * answered"). Lane R, round 5.
 *
 * Aria's own rule, read (cvaos sub_0806B7D8, 0x0806B80E-0x0806BA06) and measured in the castle (tools/spikes/
 * soma-elements/aria_rule.py: a zombie of 00-03 given the table rows of other enemies, its DEF put to 0):
 *  - an attack's elements are the weapon's record +0x10 for a weapon's hit (the swing and the gun's shot), the equipped
 *    red soul's record +0x0C for a red soul's (every one of its hits and blasts), and what a blue soul's own code puts
 *    in EwramData +0x131C4 for a blue soul's touch (measured per soul, BLUE_EL below);
 *  - W = the enemy's weaknesses & the attack's. A Curse in W adds a quarter of the enemy's HP to the hit first. If W
 *    holds an element of 0x3F: x1.25 when that is Slash alone (d + d / 4), else x2; the hit's effect index n is W's
 *    highest element (Holy 6, Dark 5, Thunder 4, Ice 3, Flame 2, Slash 1).
 *  - Else, resisted when every element of the hit but Slash is resisted (or the hit is Slash alone and Slash is
 *    resisted): d - d / 2, n 0. Otherwise n is the hit's own highest element, Slash made 0, and d is unchanged.
 *  - Measured (Durandal, Laevatain, Rahab's Sword, Vjaya, Kaladbolg, Mystletain, Muramasa, the Bamboo Sword against
 *    rows with no element, weak to Slash, Flame, Thunder, Holy, Curse and resisting Slash, Flame, Water, Dark): every
 *    figure and every n as above.
 * Poison does nothing on the station (the lead: "Poison is meaningless"); the petrify element (Stone, 0x100) freezes
 * as Fusion's Ice Missile freezes (soma.c swing_hit for Milican's Sword; combat.c ON_FREEZE for Catoblepas and
 * Cockatrice), never through this rule.
 *
 * The station's table: by Fusion's area (gCurrentArea) for every enemy, then rows by the sprite's owner (its own
 * primary id; a secondary sprite's, the primary it belongs to, SpriteData +0x23, as boss.c boss_k reads it): the lead's
 * classes wherever they are (zombies, Space Pirates; Space Pirates and Kihunters also weak to Curse) and bosses (their
 * own rows, or none for those "same as sector"; the other Core-X neutral). Only the Main Deck's "every other enemy is
 * weak to Sword" is the Main Deck's alone (its area rule).
 *
 * State: struct El at IWRAM 0x03006D40-0x03006D5F (m3-heroes.md 6; lane R's round-5 range, the coordinating session's
 * r5-ram.md). The table itself is ROM (const). */
typedef unsigned char u8;
typedef unsigned short u16;
typedef signed short s16;
typedef int s32;
typedef unsigned u32;

extern volatile u8 sa_gSpriteData[];
extern volatile u8 soma_f_current_area;         /* mf gCurrentArea */
extern const u8 sa_aria_weapons[];              /* 59 x 28 B: +0x10 u16 the elements */
extern const u8 sa_aria_red_souls[];            /* 16 B a soul: +0x0C u16 the elements */

#define W_WEAPON (*(volatile u8 *)0x03006040)   /* soma.c WeapState +0: the weapon he swings */
#define C_SOUL (*(volatile u8 *)0x03006205)     /* combat.c struct Cmb +5: the red soul thrown */
#define SPR(i) (sa_gSpriteData + (u32)(i) * 0x38)
#define SP_SECONDARY 0x80

/* Aria's element bits (cvaos sub_0806B7D8; DSVEdit's names). The lead's "Sword" is Slash (bit 0: the slashing
 * attribute nearly every blade of Aria's carries, and the one Aria's x1.25 rule singles out), "Fire" Flame, "Ice"
 * Water (Rahab's Sword's, whose hits draw Aria's ice effect, m8-soma-mode.md 63). */
#define EL_SLASH 0x01
#define EL_FLAME 0x02
#define EL_WATER 0x04
#define EL_THUNDER 0x08
#define EL_DARK 0x10
#define EL_HOLY 0x20
#define EL_CURSE 0x80
#define EL_STONE 0x100

/* Fusion's areas (mf include/constants/game_state.h AREA_*). */
#define MAIN_DECK 0
#define ANY 0xFF
#ifndef SOMA_EL_MUT_CLASS_MAIN_DECK
#define CLASS_AREA ANY
#else
#define CLASS_AREA MAIN_DECK
#endif

struct El {                 /* at 0x03006D40 */
    u8 n;                   /* +0 the last hit's effect index (Aria's 0-6) */
    u8 kind;                /* +1 the last hit: 0 neither, 1 a weakness, 2 resisted */
    u16 weak, res;          /* +2 +4 the last sprite's elements */
    u8 id, area;            /* +6 +7 its owner's sprite id and the area */
    u8 weakHits, resHits;   /* +8 +9 hits on a weakness, resisted hits (for the checks) */
    u8 curses;              /* +A curse bonuses given */
    u8 freezes;             /* +B sprites Milican's Sword froze (soma.c) */
    u8 testSlot, testOwner; /* +C +D images built with SOMA_EL_TEST only: the owner id the checks give one sprite slot */
    u8 mul;                 /* +E the last hit's multiplier: 0 none, 1 x1.25, 2 x2, 3 half */
    u8 cursed;              /* +F the last hit met a Curse weakness */
    u16 atk;                /* +10 the elements of the attack in hand (soma_el_set_attack: boss.c boss_attack reads them) */
    u8 zHits;               /* +12 Zazabi's hits through the rule (boss.c) */
    u8 pad13;               /* +13 unused */
    u16 asked;              /* +14 the hit song sound.c soma_snd_hit asked last, 0 none */
    u8 asks;                /* +16 hits that asked for a song (or none) */
    /* round 5's second part (the lead's notes of 2026-11-20, m11-soma-elements.md 8-11), counters for the checks */
    u8 turned;              /* +17 sprites his attacks met and could not hurt, answered as Fusion's do (boss.c boss_turned) */
    u8 hides;               /* +18 targets hidden by a shield that is not armour (boss.c boss_shielded) */
    u8 lastShell;           /* +19 that shield's slot */
    u8 screws;              /* +1A sprites his Screw Attack (the Giant Ghost's body) killed (combat.c screw_touch) */
    u8 dashed;              /* +1B round 6: sprites Black Panther's dash killed as her speed booster (combat.c) */
    u8 pad[4];              /* +1C..+1F unused */
};
#define EL (*(volatile struct El *)0x03006D40)

/* By area (0 the Main Deck, 1-6 the sectors): what every enemy there is weak to and resists (the lead: "Enemy
 * Resistances by sector"; the Main Deck's "other enemies: Weak to sword", 7f62546). */
static const u16 AREA_WEAK[7] = {EL_SLASH, EL_SLASH, EL_FLAME, EL_WATER, EL_THUNDER, EL_FLAME, EL_HOLY};
static const u16 AREA_RES[7] = {0, 0, 0, EL_FLAME, EL_FLAME | EL_WATER, EL_WATER, EL_DARK};

/* Rows by the owner's primary sprite id (mf include/constants/sprite.h), in order; `set` replaces what the area and the
 * rows before gave, otherwise the row's bits are added. area ANY: wherever the sprite is. */
struct Row {
    u8 id, area, set, pad;
    u16 weak, res;
};
static const struct Row ROWS[] = {
    /* the lead's classes, wherever they are (the lead, 2026-11-19, answering lane R: "Dark and Holy everywhere",
     * "Sword and Holy"; 00-lead-directives.md; where each is found: m11-soma-elements.md 2). With
     * SOMA_EL_MUT_CLASS_MAIN_DECK (the soma-elements checks' breakage) only on the Main Deck, the sector's rule
     * elsewhere: the reading built before the answer. */
    {0x37, CLASS_AREA, 1, 0, EL_SLASH | EL_HOLY, 0},       /* PSPRITE_ZOMBIE: "Zombies weak to Sword and Holy" */
    {0x14, CLASS_AREA, 1, 0, EL_DARK | EL_HOLY, 0},        /* PSPRITE_ZEBESIAN_WALL: "Space Pirates weak to Dark and
                                                             * Holy" */
    {0x73, CLASS_AREA, 1, 0, EL_DARK | EL_HOLY, 0},        /* PSPRITE_ZEBESIAN_GROUND */
    {0xA2, CLASS_AREA, 1, 0, EL_DARK | EL_HOLY, 0},        /* PSPRITE_GOLD_ZEBESIAN */
    {0xB3, CLASS_AREA, 1, 0, EL_DARK | EL_HOLY, 0},        /* PSPRITE_ZEBESIAN_AQUA */
    {0xB4, CLASS_AREA, 1, 0, EL_DARK | EL_HOLY, 0},        /* PSPRITE_ZEBESIAN_PRE_AQUA */
    {0xC8, CLASS_AREA, 1, 0, EL_DARK | EL_HOLY, 0},        /* PSPRITE_GOLD_ZEBESIAN_DOOR_LOCK */
    /* the bosses ("Bosses:"), wherever they are fought; Zazabi, Serris and Mega Core (the Varia Core-X 0x46, its
     * Mega-X and shields) are "Same as sector" and have no row */
    {0x3A, ANY, 1, 0, EL_SLASH, 0},                        /* PSPRITE_ARACHNUS */
    /* Lane SX, batches 14 and 15 (the lead, 2026-11-26: "All bosses should have the same weakness as the rest of their
     * sector enemies", and of the resistances "yes"; m14-sox.md 13.2, 14.1): a boss fought in a sector is weak to, and
     * resists, what that sector's enemies are weak to and resist (AREA_WEAK, AREA_RES). B.O.X. (Sector 3 room 23): Ice,
     * resists Fire; B.O.X. 2 (Sector 6 room 16): Holy, resists Dark; Nightmare (Sector 5 room 20): Fire, resists Ice;
     * Nettori (Sector 2): Fire, resists nothing; Ridley (Sector 1): Sword, resists nothing. Yakuza (Main Deck room 86)
     * keeps Fire and Holy (the lead's own words) and resists nothing, as the Main Deck's enemies. Arachnus, the SA-X and
     * the Omega Metroid (Main Deck) resisted nothing already; the Core-X stay neutral. */
#if defined(SOMA_EL_MUT_BOSS_OWN)   /* the soma-elements checks' breakage (batch 14): the bosses' own rows, as before */
    {0x62, ANY, 1, 0, EL_THUNDER, 0},
    {0x55, ANY, 1, 0, EL_THUNDER, 0},
    {0x51, ANY, 1, 0, EL_FLAME | EL_HOLY, EL_DARK},
    {0x54, ANY, 1, 0, EL_FLAME, EL_WATER},
    {0xCE, ANY, 1, 0, EL_HOLY | EL_THUNDER, EL_DARK},
    {0xCB, ANY, 1, 0, EL_SLASH, EL_FLAME},
#elif defined(SOMA_EL_MUT_BOSS_RES_OWN)     /* their breakage (batch 15): the sectors' weaknesses, their own resistances */
    {0x62, ANY, 1, 0, EL_WATER, 0},
    {0x55, ANY, 1, 0, EL_HOLY, 0},
    {0x51, ANY, 1, 0, EL_FLAME | EL_HOLY, EL_DARK},
    {0x54, ANY, 1, 0, EL_FLAME, EL_WATER},
    {0xCE, ANY, 1, 0, EL_FLAME, EL_DARK},
    {0xCB, ANY, 1, 0, EL_SLASH, EL_FLAME},
#else
    {0x62, ANY, 1, 0, EL_WATER, EL_FLAME},                 /* PSPRITE_BOX (Sector 3) */
    {0x55, ANY, 1, 0, EL_HOLY, EL_DARK},                   /* PSPRITE_BOX_2 (Sector 6) */
    {0x51, ANY, 1, 0, EL_FLAME | EL_HOLY, 0},              /* PSPRITE_YAKUZA (Main Deck; Fire, the lead's) */
    {0x54, ANY, 1, 0, EL_FLAME, 0},                        /* PSPRITE_NETTORI (Sector 2) */
    {0xCE, ANY, 1, 0, EL_FLAME, EL_WATER},                 /* PSPRITE_NIGHTMARE (Sector 5) */
    {0xCB, ANY, 1, 0, EL_SLASH, 0},                        /* PSPRITE_RIDLEY (Sector 1) */
#endif
    {0xC0, ANY, 1, 0, EL_WATER, 0},                        /* PSPRITE_SA_X_BOSS */
    {0xC1, ANY, 1, 0, EL_WATER, 0},                        /* PSPRITE_SA_X_MONSTER */
    {0x11, ANY, 1, 0, EL_WATER, 0},                        /* PSPRITE_SA_X_ELEVATOR (the SA-X's other appearances:
                                                             * Fusion's own rules keep them out of harm) */
    {0x8C, ANY, 1, 0, EL_WATER, 0},                        /* PSPRITE_SA_X_TRO_1 */
    {0x8D, ANY, 1, 0, EL_WATER, 0},                        /* PSPRITE_SA_X_NOC */
    {0xA0, ANY, 1, 0, EL_WATER, 0},                        /* PSPRITE_SA_X_ARC */
    {0xBC, ANY, 1, 0, EL_WATER, 0},                        /* PSPRITE_SA_X_LAB */
    {0xC9, ANY, 1, 0, EL_WATER, 0},                        /* PSPRITE_SA_X_OMEGA_CUTSCENE */
    {0xCD, ANY, 1, 0, EL_WATER, 0},                        /* PSPRITE_SA_X_TRO_2 */
    {0xC3, ANY, 1, 0, EL_WATER, 0},                        /* PSPRITE_OMEGA_METROID */
    /* "Core bosses are neutral" (7f62546): every Core-X but Mega Core's */
    {0x3F, ANY, 1, 0, 0, 0},                               /* PSPRITE_MORPH_BALL_ABILITY (Arachnus's Core-X) */
    {0x44, ANY, 1, 0, 0, 0},                               /* PSPRITE_HIGH_JUMP_ABILITY (Zazabi's) */
    {0x45, ANY, 1, 0, 0, 0},                               /* PSPRITE_SPEEDBOOSTER_ABILITY (Serris's) */
    {0x47, ANY, 1, 0, 0, 0},                               /* PSPRITE_SPACE_JUMP_ABILITY (Yakuza's) */
    {0x48, ANY, 1, 0, 0, 0},                               /* PSPRITE_GRAVITY_SUIT_ABILITY (Nightmare's) */
    {0x49, ANY, 1, 0, 0, 0},                               /* PSPRITE_SCREW_ATTACK_ABILITY (Ridley's) */
    {0x4D, ANY, 1, 0, 0, 0},                               /* PSPRITE_ICE_BEAM_ABILITY */
    {0x56, ANY, 1, 0, 0, 0},                               /* PSPRITE_CHARGE_BEAM_CORE_X */
    {0x57, ANY, 1, 0, 0, 0},                               /* PSPRITE_WIDE_BEAM_CORE_X */
    {0x58, ANY, 1, 0, 0, 0},                               /* PSPRITE_PLASMA_BEAM_CORE_X */
    {0x59, ANY, 1, 0, 0, 0},                               /* PSPRITE_WAVE_BEAM_CORE_X */
    {0xC2, ANY, 1, 0, 0, 0},                               /* PSPRITE_ICE_BEAM_CORE_X */
    {0x40, ANY, 1, 0, 0, 0},                               /* PSPRITE_X_PARASITE_CORE_X_FORMATION */
    /* "Curse Element: Space Pirates and Kihunters weak to it", wherever they are */
    {0x14, ANY, 0, 0, EL_CURSE, 0},
    {0x73, ANY, 0, 0, EL_CURSE, 0},
    {0xA2, ANY, 0, 0, EL_CURSE, 0},
    {0xB3, ANY, 0, 0, EL_CURSE, 0},
    {0xB4, ANY, 0, 0, EL_CURSE, 0},
    {0xC8, ANY, 0, 0, EL_CURSE, 0},
    {0x5B, ANY, 0, 0, EL_CURSE, 0},                        /* PSPRITE_KIHUNTER_FLYING */
    {0x5C, ANY, 0, 0, EL_CURSE, 0},                        /* PSPRITE_KIHUNTER_GROUND */
    {0x5D, ANY, 0, 0, EL_CURSE, 0},                        /* PSPRITE_KIHUNTER_HIVE */
};
#define N_ROWS (sizeof(ROWS) / sizeof(ROWS[0]))

/* A blue soul's elements by its equipped byte, as its own code sets EwramData +0x131C4 (measured with aria_rule.py
 * MODE=blue: R held 40 frames per soul; 0 where the soul set nothing or none; "read": not measured, read in cvaos).
 * Lane O2: a blue soul built later whose entry is 0 here should have its value measured the same way. */
static const u16 BLUE_EL[25] = {
    0,                      /* 0 none */
    0, 0,                   /* 1 Flying Armor, 2 Giant Bat: none set */
    EL_SLASH,               /* 3 Black Panther (base 8) */
    EL_FLAME,               /* 4 Buer (base 12) */
    EL_HOLY,                /* 5 Witch: the Giant Ghost's code (Skill_Witch_GiantGhost_Use, read; not measured) */
    EL_HOLY,                /* 6 Giant Ghost (base 30) */
    0, 0,                   /* 7 Final Guard, 8 Great Armor: none set */
    EL_STONE,               /* 9 Catoblepas (base 10) */
    EL_FLAME,               /* 10 Bone Pillar (base 20) */
    0,                      /* 11 Cagnazzo (base 12) */
    0,                      /* 12 Big Golem: not measured (a register, not read) */
    EL_SLASH,               /* 13 Shadow Knight (base 35) */
    0,                      /* 14 Creaking Skull: 0 (read) */
    0,                      /* 15 Medusa Head: none set */
    0,                      /* 16 Persephone (base 10) */
    0,                      /* 17 Alura Une: none set */
    EL_SLASH, 0, EL_SLASH,  /* 18 Devil (base 60), 19 Manticore (70), 20 Curly (50): lane O2c, measured with
                             * blue_soul.py 18-20 --plan "R:90,none:40" --tag E (+0x131C4 from frame 59 of the hold, once
                             * he is transformed; lane R's 40 frames ended before it) and read in their table 0x080E1A74
                             * (+4 base, +6 elements; m8-soma-souls.md 29) */
    0,                      /* 21 Sky Fish: none set */
    EL_SLASH | EL_DARK,     /* 22 Imp: 0x11 (read; measured by lane O2d on the press frame, m8-soma-souls.md 32) */
    EL_SLASH,               /* 23 Alastor: (read; measured by lane O2d on the press frame, m8-soma-souls.md 33) */
    EL_SLASH,               /* 24 Death (base 20; measured again by lane O2d on the press frame, m8-soma-souls.md 34) */
};

/* ---- the attack's elements ---- */
u32 soma_el_weapon(void)
{
    const u8 *rec = sa_aria_weapons + (u32)(W_WEAPON < 59 ? W_WEAPON : 0) * 28;
    return rec[0x10] | (u32)rec[0x11] << 8;
}

u32 soma_el_red(void)
{
    const u8 *rec = sa_aria_red_souls + (u32)(C_SOUL < 0x38 ? C_SOUL : 0) * 16;
    return rec[0x0C] | (u32)rec[0x0D] << 8;
}

u32 soma_el_blue(u32 blue)
{
    return blue < 25 ? BLUE_EL[blue] : 0;
}

/* ---- the sprite's elements: (resist << 16) | weak, Aria's bits ---- */
static u32 owner_id(u32 slot)
{
    volatile u8 *s = SPR(slot);
#ifdef SOMA_EL_TEST                 /* test images only (the soma-elements checks): a stand-in's owner */
    if (EL.testOwner && slot == EL.testSlot)
        return EL.testOwner;
#endif
    if (s[0x34] & SP_SECONDARY)
        return SPR(s[0x23] < 24 ? s[0x23] : 0)[0x1D];
    return s[0x1D];
}

u32 soma_el_sprite(u32 slot)
{
    u32 a = soma_f_current_area, id, k, weak = 0, res = 0;
    if (slot >= 24)
        return 0;
    id = owner_id(slot);
    if (a < 7) {
#ifdef SOMA_EL_MUT_AREA             /* the soma-elements checks' breakage: one area's rule not applied (its number) */
        if (a != SOMA_EL_MUT_AREA)
#endif
        {
            weak = AREA_WEAK[a];
            res = AREA_RES[a];
        }
    }
    for (k = 0; k < N_ROWS; k++) {
        const struct Row *r = &ROWS[k];
        if (r->id != id || (r->area != ANY && r->area != a))
            continue;
#ifdef SOMA_EL_MUT_ID               /* the breakage: the rows of one sprite id not applied (its `set` rows, or with
                                     * SOMA_EL_MUT_ADD its added ones) */
#ifdef SOMA_EL_MUT_ADD
        if (r->id == SOMA_EL_MUT_ID && !r->set)
#else
        if (r->id == SOMA_EL_MUT_ID && r->set)
#endif
            continue;
#endif
        if (r->set) {
            weak = r->weak;
            res = r->res;
        } else {
            weak |= r->weak;
            res |= r->res;
        }
    }
    EL.id = (u8)id;
    EL.area = (u8)a;
    EL.weak = (u16)weak;
    EL.res = (u16)res;
    return res << 16 | weak;
}

/* The highest element of e among 0x3F as Aria's index: Holy 6, else Dark 5 .. Slash 1, 0 none (cvaos 0x0806B956). */
static u32 top(u32 e)
{
    u32 b;
    if (e & EL_HOLY)
        return 6;
    for (b = 5; b > 0; b--)
        if (e & (1u << (b - 1)))
            return b;
    return 0;
}

static u32 apply(u32 d, u32 m)
{
    if (m == 1)
        return d + (d >> 2);
    if (m == 2)
        return d * 2;
    if (m == 3)
        return d - (d >> 1);
    return d;
}

/* Aria's rule for an attack with elements `atk` worth `d` (Aria's figure, or the station's on the same scale) on the
 * sprite in `slot`: the worth after it. EL.n, EL.kind, EL.mul and EL.cursed say what it found (soma_el_bonus, the
 * effect and the sound read them). */
u32 soma_el_worth(u32 slot, u32 atk, u32 d)
{
    u32 er = soma_el_sprite(slot), weak = er & 0xFFFF, res = er >> 16, w, a, m = 0, n, r1, r2;
#ifdef SOMA_EL_MUT_NONE             /* the breakage: no element does anything (as before round 5) */
    weak = res = 0;
#endif
    w = weak & atk;
    EL.cursed = 0;
#ifndef SOMA_EL_MUT_NO_CURSE        /* the breakage: the Curse weakness gives nothing */
    if (w & EL_CURSE)
        EL.cursed = 1;
#endif
    w &= 0x3F;
    a = atk & 0x3F;
    if (w) {
#ifndef SOMA_EL_MUT_SLASH_X2        /* the breakage: a Slash-only weakness doubles as the others do */
        m = w == EL_SLASH ? 1 : 2;
#else
        m = 2;
#endif
        n = top(w);
        EL.kind = 1;
        EL.weakHits++;
    } else {
        r1 = res & a;
        r2 = r1 & ~(u32)EL_SLASH;
        n = top(a);
        if (n == 1)
            n = 0;
        EL.kind = 0;
#ifndef SOMA_EL_MUT_NO_RESIST       /* the breakage: nothing is resisted */
        if (a && (r2 ? (a & ~(u32)EL_SLASH) == r2 : a == r1)) {
            m = 3;
            n = 0;
            EL.kind = 2;
            EL.resHits++;
        }
#endif
    }
    EL.n = (u8)n;
    EL.mul = (u8)m;
    return apply(d, m);
}

/* After soma_el_worth on that slot: the Curse's quarter of the sprite's health (Fusion health), by the same
 * multiplier, or 0 (cvaos 0x0806B932: Aria adds it to the hit before the multiplier). */
u32 soma_el_bonus(u32 slot)
{
    u32 hp;
    if (!EL.cursed || slot >= 24)
        return 0;
    hp = *(volatile u16 *)(SPR(slot) + 0x14);
    EL.curses++;
    return apply(hp >> 2, EL.mul);
}

/* The effect index of the last hit (elemfx.c draws it; sound.c plays its song when 2 or more). */
u32 soma_el_n(void)
{
#ifdef SOMA_EL_MUT_FX_WEAPON        /* the breakage: the effect by the weapon's own elements, as before round 5 */
    {
        u32 n = top(soma_el_weapon() & 0x3F);
        return n == 1 ? 0 : n;
    }
#endif
    return EL.n;
}

/* The attack in hand (soma.c swing_clip, combat.c's red souls set it before boss.c boss_attack, which reads it for
 * Zazabi's fixed hit). */
void soma_el_set_attack(u32 el)
{
    EL.atk = (u16)el;
}

u32 soma_el_attack(void)
{
    EL.zHits++;
    return EL.atk;
}

/* soma.c swing_hit, Milican's Sword: a freeze counted (for the checks). */
void soma_el_froze(void)
{
    EL.freezes++;
}
