/* Lane B of the Soma mode (docs/design/m8-soma-bosses.md): the story's pads and bosses with Soma as the hero.
 *
 * The pads (m8-soma-bosses.md 3). Fusion's navigation, data, security, operations-room and recharge pads all ask
 * NavPadDetectSamus (vanilla 0x0802A0B8, mf navigation_pad.c; the same bytes on MARS) whether the hero stands on
 * them: feet exactly one sub-pixel above the pad's y and x within a block of its middle. A pad that sees a hero there
 * on two calls in a row (its idle, then after its 16-frame press animation) takes the body. Samus runs at up to 12
 * sub-pixels a frame and is past the two-block window before the press ends; Soma walks at 6 and was taken every
 * time he walked across one (m4-survey-station.md 4; measured again in the Soma mode, m8-soma-bosses.md 2). So with
 * the switch set the pad sees him only while he stands still: his horizontal speed (SomaState +0x0C) is 0. A hero
 * who stops on a pad is taken as Samus is; one who walks on is not; one who walks off a pad after its conversation
 * releases it at once, as Samus does. With the switch clear the vanilla rule is unchanged.
 *
 * State: struct Boss at IWRAM 0x03006480-0x030064FF (lane B's range, m8-orchestration.md 3; a canary over it stayed
 * intact from the docking bay to Arachnus on the MARS base, m8-soma-bosses.md 3). */
typedef unsigned char u8;
typedef unsigned short u16;
typedef short s16;
typedef int s32;
typedef unsigned u32;

struct Boss {               /* at 0x03006480 */
    u16 padSeen;            /* +00 calls that found him on a pad, standing */
    u16 padRefused;         /* +02 calls that found him on a pad, moving, and answered no */
    u16 zHits;              /* +04 his attacks that hurt Zazabi (B2) */
    u16 zMissed;            /* +06 frames an attack of his met Zazabi's mouth outside its open-mouth fall (B2) */
    u16 bossHits;           /* +08 hits on a boss's sprite scaled by BOSS_DMG_OUT_K (B2) */
};
#define B (*(volatile struct Boss *)0x03006480)

#include "numbers.h"

#define SOMA_ON (*(volatile u8 *)0x03006000)
#define SOMA_VX (*(volatile s32 *)0x0300600C)

extern volatile u8 sa_gSamusData[];
extern volatile u8 sa_gCurrentSprite[];

#define SAMUS_X (*(volatile u16 *)(sa_gSamusData + 0x16))
#define SAMUS_Y (*(volatile u16 *)(sa_gSamusData + 0x18))
#define SPRITE_Y (*(volatile u16 *)(sa_gCurrentSprite + 2))
#define SPRITE_X (*(volatile u16 *)(sa_gCurrentSprite + 4))
#define BLOCK 64

/* NavPadDetectSamus, reached by a longjump at its entry (patches.json "soma-pad-detect"); returns to its caller. */
u8 boss_pad_detect(void)
{
    u16 sy = SAMUS_Y, sx = SAMUS_X, py = SPRITE_Y, px = SPRITE_X;
    if (sy != (u16)(py - 1) || !((s32)px - BLOCK < (s32)sx && (s32)px + BLOCK > (s32)sx))
        return 0;
    if (SOMA_ON) {
#ifndef SOMA_MUT_PAD_WALK       /* the soma-pads check's deliberate breakage: pads take him as they take Samus */
        if (SOMA_VX != 0) {
            B.padRefused++;
            return 0;
        }
#endif
        B.padSeen++;
    }
    return 1;
}

/* ---- B2 (m8-soma-bosses.md 5): his damage against bosses, and Zazabi ----
 *
 * His damage scale against bosses. soma.c swing_hit and combat.c attack_box divide what his attack is worth in Aria by
 * K into Fusion health (numbers.h SOMA_DMG_OUT_K = 10 for every sprite); boss_k gives them BOSS_DMG_OUT_K instead when
 * the sprite, or the primary sprite a secondary belongs to (SpriteData +0x23), is a boss or a boss's Core-X.
 * PROVISIONAL, for the lead; the figure and its reason are in numbers.h (m8-soma-mode.md 49). */

extern volatile u8 sa_gSpriteData[];
extern void sa_SoundPlayNotAlreadyPlaying(u16 sound);
extern void soma_hero_kill(u32 slot);

#define SPR(i) (sa_gSpriteData + (u32)(i) * 0x38)
#define SP_SECONDARY 0x80       /* SpriteData +0x34 properties: mf SP_SECONDARY_SPRITE */

/* Fusion's primary sprite ids that are bosses or their cores (mf include/constants/sprite.h). Round 3
 * (m8-soma-bosses.md 8): the item bosses after Zazabi join as each is fought. Being on this list matters beyond the
 * figure: Fusion's ProjecileDealDamage gives a hit of more than 3 the stun timer 17 (5 for 1 or 2), and a boss's own
 * code may react only to that (Serris goes into its speed-boosting phase on ISFT 16, mf serris.c Serris), so on the
 * common scale (1 or 2 a spear) Serris never reacts as to a missile. */
static u32 boss_id(u32 id)
{
#ifndef SOMA_MUT_BOSS_R3        /* the round-3 boss checks' deliberate breakage: the later bosses on the common scale */
    if (id == 0xA6)             /* PSPRITE_SERRIS */
        return 1;
#endif
#ifndef SOMA_MUT_BOSS_R4        /* the round-4 boss checks' deliberate breakage: Yakuza and Nettori on the common scale */
    /* Round 4 (m8-soma-bosses.md 9). Both are weak to the charged beam and missiles (Nettori also to power bombs) and
     * take Samus's missile's 10, stun timer 17 (measured, HERO=samus); off this list his heavy swing took 3, timer 9,
     * and Yakuza's eye did not answer the hit (mf yakuza.c YakuzaPartEyeIdle opens it on the primary's timer 16). Their
     * parts (Yakuza's legs, Nettori's arms and vines) are their secondaries and follow them (boss_k, boss_sprite). */
    if (id == 0x51              /* PSPRITE_YAKUZA */
        || id == 0x54)          /* PSPRITE_NETTORI */
        return 1;
#endif
#ifndef SOMA_MUT_BOSS_R5        /* the round-5 boss checks' deliberate breakage: these four on the common scale */
    /* Round 5 (m8-soma-bosses.md 10). Each takes Samus's missile's 10 with the stun timer 17 (16 the frame after,
     * measured, HERO=samus); off this list his Broadsword took 3, timer 9 (8 after). Nightmare's generator and eye,
     * Ridley's body, B.O.X. 2's legs and centre and the Omega Metroid's body answer only Fusion's own hits: each by its
     * timer (Nightmare's hit sound and Ridley's on 16, B.O.X. 2's jump counter on 4, the Omega's sound on 16) and by
     * the damage it adds up (Ridley screams past 500, the Omega steps back past 300). Their parts are secondaries and
     * follow them (boss_k). Their Core-X (the Gravity Suit 0x48, Screw Attack 0x49 and Wave Beam 0x59) are on the list
     * below already. */
    if (id == 0xCE              /* PSPRITE_NIGHTMARE */
        || id == 0xCB           /* PSPRITE_RIDLEY */
        || id == 0x55           /* PSPRITE_BOX_2 */
        || id == 0xC3)          /* PSPRITE_OMEGA_METROID */
        return 1;
#endif
#ifndef SOMA_MUT_BOX_COMMON     /* soma-boss-box's breakage (step scale): B.O.X. on the common scale, as before */
    /* Lane B, round 6's second small batch (m8-soma-bosses.md 12.9; the lead, 2026-11-21, of B.O.X. joining the list:
     * "Sounds fine for now"): B.O.X. (the Security Robot) as X-B.O.X. above: its centre and parts take his hits on the
     * bosses' scale and its touches cost him by the boss rule (life.c). The dive kick's tenth (boss_box_kick) does not
     * use the scale and stays. */
    if (id == 0x62)             /* PSPRITE_BOX */
        return 1;
#endif
#ifndef SOMA_MUT_SAX_OLD
    if (id == 0xC0)             /* PSPRITE_SA_X_BOSS: lane S (mirror.c, m12-sax-soma.md), the SA-X's Soma */
        return 1;
#endif
#ifndef SOMA_MUT_SAX_SCALE_OLD  /* the soma-sax-monster check's breakage: the monster and its core on the common scale */
    /* Lane S, round 6 (m12-sax-soma.md 13): the SA-X's second and third phases, as its first (Reading) */
    if (id == 0xC1              /* PSPRITE_SA_X_MONSTER */
        || id == 0xC2)          /* PSPRITE_ICE_BEAM_CORE_X */
        return 1;
#endif
    return id == 0x3A           /* PSPRITE_ARACHNUS */
        || id == 0x4B           /* PSPRITE_ZAZABI */
        || id == 0x3F           /* PSPRITE_MORPH_BALL_ABILITY (Arachnus's Core-X) */
        || (id >= 0x44 && id <= 0x49)   /* the High Jump (Zazabi's), Speed Booster, Varia, Space Jump, Gravity and
                                         * Screw Attack ability Core-X */
        || (id >= 0x56 && id <= 0x59);  /* the Charge, Wide, Plasma and Wave Beam Core-X */
}

/* m8 49: the sprite, or the primary a secondary belongs to, is a boss or a boss's Core-X (life.c's damage in). */
u32 boss_sprite(u32 slot)
{
    volatile u8 *s = SPR(slot < 24 ? slot : 0);
    u32 id = s[0x1D];
    if (s[0x34] & SP_SECONDARY)
        id = SPR(s[0x23] < 24 ? s[0x23] : 0)[0x1D];
    return boss_id(id);
}

u32 boss_k(u32 slot)
{
    volatile u8 *s = SPR(slot);
    u32 id = s[0x1D];
    if (s[0x34] & SP_SECONDARY)
        id = SPR(s[0x23] < 24 ? s[0x23] : 0)[0x1D];
#ifndef SOMA_MUT_BOSS_K         /* the soma-boss checks' deliberate breakage: bosses on the common scale */
    if (boss_id(id)) {
        B.bossHits++;
        return BOSS_DMG_OUT_K;
    }
#endif
    return SOMA_DMG_OUT_K;
}

/* Zazabi (mf zazabi.c). Its health is touched only by its own collision code, ZazabiProjectilesCollision: a normal
 * missile or a charged Charge Beam inside a box of one block to either side of its position and 0.75 block plus a
 * pixel above and below takes ZAZABI_DAMAGE_RECEIVED (10), and its idle clamps the health to the next phase (100, 80,
 * 60, 40, 0). A missile counts only after ZazabiEnableProjectilesToPassThrough has cleared its "affects the
 * environment" bit, which it does only while the primary falls (poses 0x1B, 0x1C) after its jumps that cannot be hit
 * (work3 0): to one flying UP through the mouth-front part. So in vanilla Samus shoots up into the open mouth as it
 * comes down on her. His swing and his thrown soul are not Fusion projectiles, Zazabi takes nothing from the sprite
 * loops (weakness none), and he has no attack upwards; measured (m8-soma-bosses.md 5.2), the body's damage box stays
 * above his sword's reach for the whole fall. So the rule for him: in that same window, an attack of his (a swing
 * frame, a flying soul) whose box meets the mouth-front part's box (its hitbox at its position: in the fall the open
 * mouth, 1.25 blocks to either side and a block deep) is one such missile: 10, Zazabi's hurt flash (ISFT 41) and its
 * sound, as vanilla's. Once per attack (bit 31 of the attack's sprite mask, which has 24 slots). Zazabi's grab (Samus's
 * pose 0x3C) is one of the requests his unit drops (soma.c soma_set_pose); he takes the mouth's touch as a hit. */
#define ZAZABI 0x4B
#define ZAZABI_PART 0x5A        /* SSPRITE_ZAZABI_PART; roomSlot 0 is the mouth's front */
#define ZAZABI_DAMAGE 10
#define SOUND_ZAZABI_HURT 0x285
#define HIT_ZAZABI (1u << 31)

static s32 meets(volatile u8 *s, s32 l, s32 r, s32 t, s32 b)
{
    s32 sy = *(volatile u16 *)(s + 2), sx = *(volatile u16 *)(s + 4);
    return !(r < sx + *(volatile s16 *)(s + 0x0E) || l > sx + *(volatile s16 *)(s + 0x10)
             || b < sy + *(volatile s16 *)(s + 0x0A) || t > sy + *(volatile s16 *)(s + 0x0C));
}

u32 boss_attack(volatile u32 *mask, s32 l, s32 r, s32 t, s32 b)
{
    extern volatile u8 soma_f_current_area;    /* Fusion's gCurrentArea */
    u32 i, j;
    /* m8-soma-mode.md 58: Zazabi is only ever in Sector 2 (its room's event spawns it); elsewhere its search of the 24
     * sprite slots is not made. It ran on every swing frame, and the MARS demo base has almost no time to spare in
     * his heaviest swings (soma-weapon-gfx-mars-demo): the frames it took pay for that note's own few. */
    if (*mask & HIT_ZAZABI || soma_f_current_area != 2)
        return 0;
    for (i = 0; i < 24; i++) {
        volatile u8 *s = SPR(i), *m = 0;
        u16 hp;
        if (!(*(volatile u16 *)s & 1) || s[0x1D] != ZAZABI || (s[0x34] & SP_SECONDARY))
            continue;
        hp = *(volatile u16 *)(s + 0x14);
        if (hp == 0)
            continue;
        for (j = 0; j < 24; j++) {
            volatile u8 *p = SPR(j);
            if ((*(volatile u16 *)p & 1) && p[0x1D] == ZAZABI_PART && (p[0x34] & SP_SECONDARY) && p[0x1E] == 0
                && p[0x23] == i)
                m = p;
        }
        if (!m || !meets(m, l, r, t, b))
            continue;
#ifndef SOMA_MUT_ZAZABI         /* the soma-boss-zazabi check's deliberate breakage: Zazabi takes nothing from him */
        if ((s[0x24] == 0x1B || s[0x24] == 0x1C) && s[0x30] == 0) {
            /* Lane R, round 5 (elements.c, m11-soma-elements.md): Zazabi is "Same as sector" (Sector 2: weak to Fire);
             * the missile's 10 goes through Aria's rule with the attack's elements (soma_el_attack: what the caller
             * set, the weapon's for a swing, the red soul's for a soul), as every other hit of his */
            extern u32 soma_el_worth(u32 slot, u32 atk, u32 d);
            extern u32 soma_el_attack(void);
            u32 dz = soma_el_worth(i, soma_el_attack(), ZAZABI_DAMAGE);
            *mask |= HIT_ZAZABI;
            if (hp > dz) {
                *(volatile u16 *)(s + 0x14) = hp - dz;
            } else {
                *(volatile u16 *)(s + 0x14) = 0;
                s[0x34] |= 0x10;        /* SP_DESTROYED, as ProjectileDealDamageToZazabi */
                s[0x32] = 0;            /* freezeTimer */
                s[0x20] = 0;            /* paletteRow */
                soma_hero_kill(i);      /* m8: the kill's experience (hero.c) */
            }
            s[0x2C] = (u8)((s[0x2C] & 0x80) | 41);
            sa_SoundPlayNotAlreadyPlaying(SOUND_ZAZABI_HURT);
            B.zHits++;
            return 1;
        }
#endif
        B.zMissed++;            /* frames an attack met the mouth outside the window */
    }
    return 0;
}

/* ---- m8-soma-mode.md 58: the lead's playtest notes of 2026-11-19 during the menu work ----
 * State: struct Fx at IWRAM 0x030066B4-0x030066C7 (lane B's unused reserve; m3-heroes.md 6), counters for the checks
 * and (+0xC) the blade's box soma.c swing_clip last went over. */
struct Fx {                 /* at 0x030066B4 */
    u16 shielded;           /* +0 frames an attack of his met a sprite a nearer armoured one hid (boss_shielded) */
    u16 anyWeapon;          /* +2 hits on Mega-X or its shields a heavy weapon would not have made (boss_any_weapon) */
    u16 stuns;              /* +4 blue X his attacks stopped (boss_not_weak) */
    u16 bladeCalls;         /* +6 ClipdataProcess calls made for the blade's own box (soma.c swing_clip) */
    u8 lastShield;          /* +8 the slot of the last sprite that hid another */
    u8 lastHidden;          /* +9 the slot it hid */
    u16 shellStuns;         /* +A Core-X shells his weapon met and could not hurt (boss_not_weak: their X, round 4) */
    s16 blade[4];           /* +C soma.c swing_clip: the blade's box (l, r, t, b) it last went over */
};
#define FX (*(volatile struct Fx *)0x030066B4)
#define SP_SOLID_FOR_PROJECTILES 0x08
#define SP_IMMUNE_TO_PROJECTILES 0x40
#define SPR_STATUS_SEEN 0x2001          /* EXISTS | HIDDEN (bit 13) */
#define SPR_STATUS_IGNORE_PROJ 0x8000

/* 1. B.O.X. "is hittable from the side via phase through" (the lead). Fusion's projectiles meet sprites in draw order
 * and stop at the first they touch (mf projectile.c ProjectileCheckHittingSprite: every beam and missile handler
 * clears the projectile, whatever the sprite's weakness), so an armoured sprite in front shields what lies behind it:
 * B.O.X.'s weak point (its centre part, SSPRITE_BOX_PART 6) sits between its two front leg covers, which are immune to
 * projectiles and reach higher than the centre (measured, Sector 3 room 23: covers 144 sub-pixels tall beside a centre
 * 112 tall), so Samus's shots reach it only from above. His blade is one box and met every sprite in it: the covers
 * refused the hit (immune) and the centre behind them took it. Now a sprite in the box is hidden from it when another
 * sprite the box meets, solid for or immune to projectiles (SpriteData +0x34 bits 3, 6) and not passed by them, starts
 * nearer to him across (from his x outward: the way he faces, or a thrown soul's away from him) and covers, top to
 * bottom, the part
 * of the hidden sprite the box meets. A part left uncovered above or below is reached, as Fusion's shot at that height
 * would reach it. l, r, t, b: the attack's box (Fusion sub-pixels).
 *
 * Lane R, round 5 (the lead's playtest notes, 2026-11-20: "Arachnus's shell doesn't block attacks", "Stabilizer shells
 * in Sector 1 don't block attacks", "The bulls in sector 1 don't block attacks like they are supposed to", "Nettori's
 * plasma beam doesn't block attacks"; 00-lead-directives.md 2026-11-20, Reading: where Fusion turns a beam or missile
 * away, his attacks are turned away the same way; docs/design/m11-soma-elements.md 8). Fusion stops her shot at the
 * first sprite it meets whatever that sprite's weakness, and a sprite it cannot hurt takes nothing from it (mf
 * ProjectileNormalBeamHitSprite and the other handlers, read). The shells the lead named are such sprites, not armour:
 * Arachnus's shell (SSPRITE_ARACHNUS_SHELL 0x15, on its back), the stabilizers' fans and covers (PSPRITE_ATMOSPHERIC_
 * STABILIZER_1-5 0x2C-0x30 and SSPRITE_..._COVER_* 0x13, 0x23, 0x24, around the X parasite on each, PSPRITE_
 * ATMOSPHERIC_STABILIZER_PARASITE 0x2B), the Moto's front (SSPRITE_MOTO_FRONT 0x0B: the Sector 1 "bulls", Reading;
 * weak to the charged beam, missiles, power bombs, screw, not to her plain beam) and Nettori's plasma beam
 * (SSPRITE_NETTORI_PLASMA_BEAM 0x53): every one has no weakness to the shot it stops (mf sprite_data.c). So a shield is
 * now any sprite the attack cannot act on (`need`: the Fusion weakness bits the attack hurts or freezes, plus SH_ANY
 * when Mega-X's any-weapon rule counts), armour as before; a sprite Fusion's shots pass (an X, mf unk_84cac) or a
 * gate's switch (m8-soma-souls.md 7.4) is none. Aria's own rule stays for what the attack can hurt: his blade passes
 * through one enemy into the next. Three more parts of Fusion's way:
 *  - The way is from him: the box is taken back to his x, so a shield between him and a thrown soul's box hides what
 *    the soul meets (a shot from him would have stopped there). INFERRED: a soul that flew round a shell is still taken
 *    as flying from him.
 *  - Shields together: the hidden part is covered when every height of it is covered by some shield nearer (the
 *    stabilizer's fan and its lower cover hide the parasite of a downward one only together).
 *  - Fusion's loop meets sprites in draw order (SpriteData +0x22, lower first) among those a shot touches in one frame,
 *    and a normal beam moves 0x18 sub-pixels a frame (ProjectileNormalBeamHandler): a shield that is not armour and
 *    leads by less than that hides the target only when it is not drawn behind it (a beam Core-X's eye, drawn in front
 *    of its shell, is reached at every angle). Armour keeps the measured rule above (nearer is enough). */
#define SH_STEP 0x18            /* a normal beam's move a frame, sub-pixels */
#define SH_ANY 0x100            /* need: Mega-X's any-weapon rule counts (boss_any_weapon) */
#define SH_SCREW 0x200          /* need: the attack is his Screw Attack (combat.c, the Giant Ghost's body) */
#define SH_SWING 0x400          /* need: the attack is his swing: Mega-X's any-weapon rule is not its (lane C, 2026-11-21) */
#define WEAK_SCREW_ONLY 0x20    /* mf WEAKNESS_SPEEDBOOSTER_SCREW_ATTACK, a sprite's only damage weakness (a Ripper) */
#define EL_HIDES (*(volatile u8 *)0x03006D58)       /* elements.c struct El +0x18: hits a shield that is not armour hid */
#define EL_LASTSHELL (*(volatile u8 *)0x03006D59)   /* +0x19: the slot of that shield */
extern u8 sa_ProjectileGetSpriteWeakness(u8 slot);
u32 boss_any_weapon(u32 slot);
u32 boss_megax_part(u32 slot);
s32 boss_open_bottom(volatile u8 *s);   /* the final batch (14, at the end): the Omega's weak point opened */

/* Does sprite j turn the attack away? 0 no, 1 armour, 2 a sprite it cannot act on. */
static u32 turns_away(u32 j, volatile u8 *q, u32 need)
{
    u32 w, h;
    if (q[0x34] & (SP_SOLID_FOR_PROJECTILES | SP_IMMUNE_TO_PROJECTILES))
        return 1;
#ifdef SOMA_MUT_SHELLS_OLD          /* the soma-shells check's breakage: armour alone hides, as before */
    return 0;
#endif
    if (q[0x24] >= 0x5B || (q[0x1D] == 0x0F && (q[0x34] & SP_SECONDARY)))
        return 0;                   /* SPRITE_POSE_TURNING_INTO_X and on: an X; SSPRITE_GATE_SWITCH */
    w = sa_ProjectileGetSpriteWeakness((u8)j);
    h = w & need & 0x7F;
    if (h && ((w & 0x3F) != WEAK_SCREW_ONLY || (need & SH_SCREW) || (h & 0x40)))
        return 0;                   /* hurt (a Screw-only sprite by his Screw Attack alone, below) or frozen by it */
    if ((need & SH_ANY) && (w & 1) && boss_any_weapon(j) && !((need & SH_SWING) && boss_megax_part(j)))
        return 0;
    return 2;
}

u32 boss_shielded(u32 slot, s32 l, s32 r, s32 t, s32 b, u32 need)
{
    volatile u8 *s = SPR(slot);
    s32 hx = SAMUS_X, tl, tr, tt, tb, j, right, pl, pr, tn, cur, far, k;
    s32 sy = *(volatile u16 *)(s + 2), sx = *(volatile u16 *)(s + 4);
    s16 lo[24], hi[24];
    u8 who[24];
    u32 n = 0, i, mine = 0, first = 0xFF, shell = 0xFF;
#ifdef SOMA_MUT_NO_SHIELD           /* the soma-fixes-1119c check's breakage: the box meets what lies behind, as before */
    return 0;
#endif
    tl = sx + *(volatile s16 *)(s + 0x0E);
    tr = sx + *(volatile s16 *)(s + 0x10);
    tt = sy + *(volatile s16 *)(s + 0x0A);
    tb = s[0x1D] == 0xC3 ? boss_open_bottom(s) : sy + *(volatile s16 *)(s + 0x0C);   /* the final batch (14): the
                                     * Omega's weak point as his attacks meet it */
    if (tl < l) tl = l;
    if (tr > r) tr = r;
    if (tt < t) tt = t;
    if (tb > b) tb = b;
    /* the attack's way: away from him when the box lies to one side of him (a thrown soul), else his facing (a blade
     * whose box reaches behind him early in its arc) */
    right = l > hx ? 1 : r < hx ? 0 : (*(volatile u16 *)(sa_gSamusData + 0x12) & 0x10) != 0;   /* direction */
    pl = l;
    pr = r;
#ifndef SOMA_MUT_SHELLS_OLD
    if (right && hx < pl)
        pl = hx;                    /* Lane R: the way from him */
    if (!right && hx > pr)
        pr = hx;
#endif
    tn = right ? tl : tr;
    for (j = 0; j < 24; j++) {
        volatile u8 *q = SPR(j);
        s32 qy, qx, ql, qr, qt, qb, qn, lead;
        if (j == (s32)slot || (*(volatile u16 *)q & (SPR_STATUS_SEEN | SPR_STATUS_IGNORE_PROJ)) != 1
            || *(volatile u16 *)(q + 0x14) == 0)
            continue;
        qy = *(volatile u16 *)(q + 2);
        qx = *(volatile u16 *)(q + 4);
        ql = qx + *(volatile s16 *)(q + 0x0E);
        qr = qx + *(volatile s16 *)(q + 0x10);
        qt = qy + *(volatile s16 *)(q + 0x0A);
        qb = qy + *(volatile s16 *)(q + 0x0C);
        if (ql > pr || qr < pl || qt > tb || qb < tt)
            continue;
        qn = right ? (ql > pl ? ql : pl) : (qr < pr ? qr : pr);
        lead = right ? tn - qn : qn - tn;
        if (lead <= 0)
            continue;
#ifndef SOMA_MUT_SHELLS_NO_ORDER    /* the soma-shells check's breakage (noorder): the draw order not asked */
        if (lead < SH_STEP && q[0x22] > s[0x22] && !(q[0x34] & (SP_SOLID_FOR_PROJECTILES | SP_IMMUNE_TO_PROJECTILES)))
            continue;               /* one beam's step: met in the same frame, the target drawn in front of it (only
                                     * armour hides it then; asked before the weakness, which costs more) */
#endif
        k = (s32)turns_away((u32)j, q, need);
        if (!k)
            continue;
#if defined(SOMA_MUT_SHELLS_OLD) || defined(SOMA_MUT_SHELLS_ONE)  /* the soma-shells check's breakages (old, one) */
        if (qt > tt || qb < tb)
            continue;               /* (as before: one shield covers it top to bottom) */
#endif
        lo[n] = (s16)(qt > tt ? qt : tt);
        hi[n] = (s16)(qb < tb ? qb : tb);
        who[n] = (u8)j;
        if (k == 2)
            mine |= 1u << n;
        if (first == 0xFF)
            first = (u32)j;
        n++;
    }
    /* covered from top to bottom by the shields' heights together (inclusive sub-pixel spans) */
    cur = tt;
    for (;;) {
        far = cur - 1;
        for (i = 0; i < n; i++)
            if (lo[i] <= cur && hi[i] > far) {
                far = hi[i];
                if (mine & (1u << i))
                    shell = i;
            }
        if (far < cur)
            return 0;
        if (far >= tb)
            break;
        cur = far + 1;
    }
    FX.shielded++;
    FX.lastShield = (u8)first;
    FX.lastHidden = (u8)slot;
    if (shell != 0xFF) {
        EL_HIDES++;                 /* a shield that is not armour took part */
        EL_LASTSHELL = who[shell];
    }
    return 1;
}

/* Lane R, round 5: what Fusion's handlers do to a sprite her shot meets and cannot hurt (mf ProjectileSetIsftForSolid):
 * solid for projectiles, or not weak to the shot, its stun timer at least 2; immune, nothing. That timer is how such a
 * sprite answers: Arachnus turns to face the hero when its shell's is set while it walks (mf arachnus.c ArachnusShell),
 * a Moto's front passes its timer to the Moto, which then sees the hero (moto.c MotoFront, Moto), toxic gas explodes
 * when it reaches 1 (toxic_gas.c). His attack now does the same; boss_not_weak's own cases follow it. */
#define EL_TURNED (*(volatile u8 *)0x03006D57)      /* elements.c struct El +0x17: sprites his attacks turned (for the checks) */
void boss_turned(u32 slot)
{
    volatile u8 *s = SPR(slot);
#ifdef SOMA_MUT_SHELLS_NO_STUN      /* the soma-shells check's breakage: a sprite he cannot hurt does not answer */
    return;
#endif
    if (s[0x34] & SP_IMMUNE_TO_PROJECTILES)
        return;
    if ((s[0x2C] & 0x7F) < 2)
        s[0x2C] = (u8)((s[0x2C] & 0x80) | 2);
    EL_TURNED++;
}

/* 5. Mega-X (the lead: "Make it vulnerable to any weapon. Also needs to take knockback as it does when hit with Samus
 * charge, and the little spines circling the core need to respond as they do to Samus"). Mega-X (SSPRITE_MEGA_X 0x78)
 * and its eight shields (SSPRITE_MEGA_X_SHIELD 0x4A), of the Varia Core-X (PSPRITE_VARIA_SUIT_ABILITY 0x46), are weak
 * to the charge beam only (mf sprite_data.c), which only his heavy weapons counted as (m8-soma-bosses.md 8.3). Any
 * weapon now counts as a charged beam against them, so a swing does what Samus's charged shot does: through Fusion's
 * ProjecileDealDamage a hit of more than 3 sets the stun timer 17, on whose 16 Mega-X (mf mega_x.c MegaX, poses 0x39
 * and 0x3A) plays its hurt sound, turns immune for 60 frames and sets the Varia Core-X's speeds for the knockback away
 * from the hero; a shield (1 health) is destroyed as by her charged shot. */
/* Lane C, 2026-11-21 (m13-charged-swing.md 12-13): Mega-X and its shields take only his charged swing (the lead: "Yes,
 * charged swing only"; then "Mega X: No, lets go only with charged weapon shots actually": his red souls no longer
 * either). The any-weapon rule of 2026-11-19 is kept only in the two check builds that put it back, for his swings
 * (SOMA_CHG_MUT_MEGAX_ANY) or his red souls (SOMA_CHG_MUT_MEGAX_SOULS, combat.c). boss_megax_part: slot is Mega-X or a
 * shield of the Varia Core-X; boss_any_weapon: the SA-X's Soma (lane S: every weapon and soul of his hurts it), and
 * Mega-X's parts in those builds only. */
u32 boss_megax_part(u32 slot)
{
    volatile u8 *s = SPR(slot);
    if (!(s[0x34] & SP_SECONDARY) || (s[0x1D] != 0x78 && s[0x1D] != 0x4A))
        return 0;
    return SPR(s[0x23] < 24 ? s[0x23] : 0)[0x1D] == 0x46;
}

u32 boss_any_weapon(u32 slot)
{
    {
        extern u32 mirror_any_weapon(u32 slot);     /* lane S (mirror.c): every weapon of his hurts the SA-X's Soma */
        if (*(volatile u8 *)0x03006C41 && mirror_any_weapon(slot))     /* (mirror.c Mh +1: the mirror on) */
            return 1;
    }
#if defined(SOMA_CHG_MUT_MEGAX_ANY) || defined(SOMA_CHG_MUT_MEGAX_SOULS)
    return boss_megax_part(slot);
#else
    return 0;
#endif
}

void boss_any_weapon_hit(void)
{
    FX.anyWeapon++;
}

/* 3. The blue X (PSPRITE_BLUE_X 0x74) "need to momentarily stop moving when hit by a weapon" (the lead). Its weakness is
 * none; Fusion's beam on a sprite it cannot hurt calls ProjectileSetIsftForSolid (the stun timer 2 unless higher), and
 * the blue X's own BlueXCheckStun stops it on any stun timer (pose 8) for 240 frames after the timer runs out (mf
 * blue_x.c). His attack that meets one, not weak to it, now does the same. Other sprites not weak to his attacks are
 * passed as before (Aria's blade passes through), but for a Core-X's shell (below). */
static u32 core_x_shell(u32 id)
{
    return id == 0x1B               /* SSPRITE_CORE_X_SHELL_MORPH_BALL (Arachnus's core) */
        || id == 0x28               /* SSPRITE_CHARGE_BEAM_CORE_X_SHELL */
        || id == 0x54 || id == 0x56 || id == 0x58   /* the Wide, Plasma and Wave Beam Core-X's shells */
        || (id >= 0x5E && id <= 0x63)   /* SSPRITE_CORE_X_SHELL_HIGH_JUMP .. _SCREW_ATTACK (Varia's is 0x60) */
        || id == 0x75;              /* SSPRITE_ICE_BEAM_CORE_X_SHELL */
}

void boss_not_weak(u32 slot)
{
    volatile u8 *s = SPR(slot);
    /* Round 4 (the lead, 2026-11-19: "add core-x weapon spawning x"; m8-soma-bosses.md 9.3). A Core-X's shell sends
     * out an X parasite (PSPRITE_X_PARASITE_CORE_X_OR_PARASITE, absorbable, at most six) on the frame its stun timer
     * reads 1 (mf beam_core_x.c BeamCoreXShellIdle; core_x.c and mega_x.c for the ability cores' shells), and Samus's
     * beam on a shell it cannot hurt sets that timer to 2 (ProjectileSetIsftForSolid): every beam that meets a shell
     * makes an X (measured: her beam at the Charge Core-X, six X in 90 frames). His weapon that meets a shell it cannot
     * hurt now sets the same timer; the shell's own code makes the X. A shell immune to projectiles (an ability core's
     * shell for 180 frames after a missile) is armour and never reaches here, as her beam does nothing to it. */
#ifndef SOMA_MUT_CORE_X_NO_X        /* soma-boss-charge's breakage (step xspawn): his weapon passes a shell, as before */
    if ((s[0x34] & SP_SECONDARY) && core_x_shell(s[0x1D])) {
        if ((s[0x2C] & 0x7F) < 2)
            s[0x2C] = (u8)((s[0x2C] & 0x80) | 2);
        FX.shellStuns++;
        return;
    }
#endif
#ifdef SOMA_MUT_BLUEX_NO_STUN       /* the soma-fixes-1119c check's breakage: the blue X goes on, as before */
    return;
#endif
    if ((s[0x34] & SP_SECONDARY) || s[0x1D] != 0x74)
        return;
    if ((s[0x2C] & 0x7F) < 2)
        s[0x2C] = (u8)((s[0x2C] & 0x80) | 2);
    FX.stuns++;
}

void boss_blade_call(void)
{
    FX.bladeCalls++;
}

/* ---- Round 5 (m8-soma-bosses.md 10): the Omega Metroid as in MARS (the lead, 2026-11-19, ac4dbd9) ----
 * Fusion's Omega Metroid (mf omega_metroid.c, read; measured with Samus, m8-soma-bosses.md 10.4) is immune to
 * projectiles until OmegaMetroidKilledSaX sees the event at EVENT_ICE_BEAM_ABILITY_RECOVERED (0x6B), which the X the
 * dead SA-X leaves sets when the hero absorbs it (mf ice_beam_ability.c); it then clears its immune bit and its weakness
 * is the beam's, which every weapon of his carries (soma.c swing_hit), so his swings hurt it from then on with no rule
 * of his own (MARS's CheckOmegaMetroidVulnerable, MARS address 0x0801006E, is the same event test, made inside the
 * swipe's routine below). Before that the fight is scripted around Samus: the swipe (SpriteUtilTakeDamageFromOmega-
 * MetroidSwiping, vanilla 0x08010028) sets her energy to 1 (vanilla while she has no Ice Beam, MARS before the event)
 * and asks her hurt, and the contact code then sets gPoseLock 0x80 and throws her back; she lands in
 * SPOSE_HIT_BY_OMEGA_METROID (0x3F), the Omega sees her there with energy under 99 and waits for the SA-X, which comes,
 * is killed and leaves the X; the X, reaching its target, clears the lock and frees her. With the swipe taken as his
 * ordinary hurt (his HP by the drain rule, Fusion's energy put back to 99) the Omega never saw him low, swiped him every
 * time it came and killed him in seven swipes, and no SA-X came (measured). So with Soma the hero this routine is his:
 * MARS's rule on every base (the lead: "as in MARS"). Before the event: his HP to 1 as her energy, Fusion's energy left
 * at 1 (for the Omega's own tests), the screen shake and the sound as hers, and his hurt (his air knockback, away from
 * the Omega, as she is thrown); soma.c omega_frame then holds him kneeling while the lock is set. After it: twice the
 * sprite's damage from Fusion's energy and his ordinary hurt, as her routine on MARS. State: struct Om at
 * 0x03006D60-0x03006D6F (lane B's round-5 range, m3-heroes.md 6). */
struct Om {                 /* at 0x03006D60 */
    u8 swipes;              /* +0 swipes that reached him here */
    u8 lowered;             /* +1 swipes before the event: his HP to 1 */
    u8 held;                /* +2 1 while he kneels in Fusion's pose 0x3F (soma.c omega_frame) */
    u8 holds;               /* +3 holds begun */
    u8 frees;               /* +4 holds ended (the X's arrival cleared the lock, or Samus's 3 s count) */
    u8 healed;              /* +5 his HP and MP given back by the X's absorption (soma.c omega_frame) */
    u8 count;               /* +6 Samus's wiggle counter (gSamusData.counter in SamusHitByOmegaMetroid) */
    u8 lastEvent;           /* +7 the event at the last swipe */
    u16 second;             /* +8 her second counter (gSamusData.lastWallTouchedMidAir), released at 180 */
    u16 frames;             /* +A frames held, this hold */
    u16 hpBefore;           /* +C his HP before the last swipe */
    u16 hpAfter;            /* +E his HP after it */
};
#define OM (*(volatile struct Om *)0x03006D60)

extern volatile u8 sa_gEquipment[];
extern volatile u8 soma_f_event_counter;        /* mf gEventCounter (MARS CurrEvent) */
extern const u16 soma_f_primary_stats[];        /* mf sPrimarySpriteStats: 7 u16 a sprite, damage at +1 */
extern const u16 soma_f_secondary_stats[];      /* mf sSecondarySpriteStats: 4 u16 a sprite, damage at +1 */
extern void sa_ScreenShakeStartVertical(u32 duration, u32 intensity);
extern void sa_SoundPlay(u16 sound);
extern void sa_OmegaSwipe_orig(u32 slot);       /* boss_orig.s: Fusion's own routine, each base's rule */
extern void soma_set_pose(u8 pose);             /* soma.c */
#define EVENT_ICE_BEAM_RECOVERED 0x6B           /* mf EVENT_ICE_BEAM_ABILITY_RECOVERED; MARS Event_SaxAbsorbed */
#define SOUND_OMEGA_SWIPED 0x2AF                /* mf SOUND_OMEGA_METROID_SWIPED_SAMUS */
#define SOMA_HP (*(volatile u16 *)0x03006030)   /* soma.c SomaState +0x30 */
#define SOMA_GROUNDED (*(volatile u8 *)0x03006002)
#define SOMA_LAST_ENERGY (*(volatile u16 *)0x03006034)
#define DRAIN_LAST_E (*(volatile u16 *)0x030066A8)  /* life.c struct Drain +4: her energy's mark */
#define F_ENERGY (*(volatile u16 *)sa_gEquipment)
#define F_DIRECTION (*(volatile u16 *)(sa_gSamusData + 0x12))
#define KEY_RIGHT_ 0x10

/* ---- The third playtest batch, lane B (m8-soma-bosses.md 13; the lead's notes of 2026-11-21): the final sequence ----
 * State: struct Fin at IWRAM 0x03006FE0-0x03006FEF (lane B's range of the batch for the final sequence,
 * 0x03006FE0-0x03006FFF, the shared notes' r6-ram.md, on the ASSUMED-free basis of m3-heroes.md 6's rows for
 * 0x03006C00-0x03006FFF: Fusion's start-up clears it; in Aria the same addresses are the Samus unit's IWRAM code, so
 * nothing may touch them there); 0x03006FF0-0x03006FFF unused. soma.c (omega_throw_begin, omega_frame) and combat.c
 * (gs_set_free) use it through boss_fusion_slots and the same layout. */
struct Fin {                /* at 0x03006FE0 */
    u8 throwAsk;            /* +0 13.1: 1 a swipe asked his throw (boss_omega_swipe); 2 thrown (soma.c); 0 again when
                             * he lands kneeling (3 landed: SOMA_MUT_OMEGA_LAND_PICTURE's landing picture only) */
    u8 air;                 /* +1 he was in the air when the swipe met him (her hurt's upward speed is then half) */
    s16 fvx;                /* +2 Fusion's sideways speed the contact code gave the hero (mf SpriteUtilCheckCollision...
                             * for SSC_OMEGA_METROID_SWIPING), 1/8 sub-pixel a frame */
    u8 throws;              /* +4 throws given her speeds */
    u8 landings;            /* +5 throws ended by the landing (kneeling at once, then the hold) */
    u16 landX;              /* +6 Fusion's x where the last throw landed */
    u16 slashes;            /* +8 13.2: slashes after the X that took OMEGA_SLASH of his HP */
    u16 lastSlash;          /* +A what the last one took */
    u16 slotHeld;           /* +C 13.3: free-slot questions answered "not slot 7" while Fusion's escape is on */
    u8 escapeWas;           /* +E Fusion's escape (EventCheckOn_Escape) at the last question */
    u8 pad;
};
#define FIN (*(volatile struct Fin *)0x03006FE0)
#define OMEGA_SLASH 100             /* 13.2: his HP a slash of the Omega takes after its X (the lead) */

void boss_omega_swipe(u32 slot)
{
    volatile u8 *s;
    u32 dmg;
    if (!SOMA_ON) {
        sa_OmegaSwipe_orig(slot);
        return;
    }
#ifdef SOMA_MUT_OMEGA_SWIPE         /* soma-boss-omega's breakage: the swipe as before, his ordinary hurt on Fusion's rule */
    sa_OmegaSwipe_orig(slot);
    return;
#endif
    s = SPR(slot < 24 ? slot : 0);
    dmg = (s[0x34] & SP_SECONDARY) ? soma_f_secondary_stats[s[0x1D] * 4 + 1] : soma_f_primary_stats[s[0x1D] * 7 + 1];
    OM.swipes++;
    OM.lastEvent = soma_f_event_counter;
    OM.hpBefore = SOMA_HP;
    F_DIRECTION = KEY_RIGHT_;       /* as the contact code turns her after this routine: the Omega swipes leftwards */
#ifndef SOMA_MUT_OMEGA_THROW_OLD    /* soma-boss-omega's breakage (step throw): his own knockback's speeds, as before */
    FIN.throwAsk = 1;               /* 13.1: soma.c omega_throw_begin gives his air knockback her throw's speeds */
    FIN.air = (u8)!SOMA_GROUNDED;
#endif
    SOMA_GROUNDED = 0;              /* his hurt is then Aria's air knockback (soma.c soma_set_pose): thrown back */
    if (soma_f_event_counter >= EVENT_ICE_BEAM_RECOVERED) {
#ifdef SOMA_MUT_OMEGA_SLASH_OLD     /* soma-boss-omega's breakage (step slash): twice the claw's damage through his drain
                                     * rule (45 at his DEF 13), as before 13.2 */
        dmg *= 2;
        F_ENERGY = F_ENERGY > dmg ? (u16)(F_ENERGY - dmg) : 0;
#else
        /* 13.2 (the lead, 2026-11-21: "The Omega should always do 100HP of damage per slash during the regular fight
         * portion"): exactly OMEGA_SLASH of his HP, whatever his DEF; Fusion's energy is left as it was, so soma.c's
         * measure of the hurt below finds nothing more to charge. A slash that leaves him nothing is his death
         * (Fusion's rule: a hurt request with no energy). */
        FIN.slashes++;
        if (SOMA_HP > OMEGA_SLASH) {
            SOMA_HP = (u16)(SOMA_HP - OMEGA_SLASH);
        } else {
            SOMA_HP = 0;
            F_ENERGY = 0;
        }
        FIN.lastSlash = (u16)(OM.hpBefore - SOMA_HP);
#endif
        soma_set_pose(0xFA);        /* SPOSE_HURT_REQUEST: his hurt (or his death) */
    } else {
        OM.lowered++;
        F_ENERGY = 1;
        SOMA_LAST_ENERGY = 1;       /* the hurt below costs nothing more, and Fusion's energy stays 1 */
        DRAIN_LAST_E = 1;           /* nor does life.c's drain rule see the fall and put it back */
        SOMA_HP = 1;
        sa_ScreenShakeStartVertical(40, 0x81);
        sa_SoundPlay(SOUND_OMEGA_SWIPED);
        soma_set_pose(0xFA);
    }
    OM.hpAfter = SOMA_HP;
}

/* ---- Round 6's playtest batch, lane B (m8-soma-bosses.md 12; the lead's notes of 2026-11-21) ----
 * State: struct B6 at IWRAM 0x03006F80-0x03006F97 (lane B's range of the batch, 0x03006F80-0x03006F9F, the shared
 * notes' r6-ram.md, on the ASSUMED basis of m3-heroes.md 6's rows for 0x03006C00-0x03006FFF: Fusion's start-up clears
 * it; in Aria the same addresses are the Samus unit's IWRAM code, so nothing may touch them there). */
struct B6 {                 /* at 0x03006F80 */
    u8 rumbleLets;          /* +00 ledges he was shaken off (12.1: Fusion's horizontal shake of half a second or more) */
    u8 ridleyEnds;          /* +01 air knockbacks Ridley's claw ended (12.5) */
    u8 ridleyT;             /* +02 frames of the present air knockback under the claw */
    u8 slamT;               /* +03 frames since Yakuza's slam threw him, while its knockback runs (12.4); 0 none */
    u8 slams;               /* +04 slams charged by the boss rule */
    u8 slamCtl;             /* +05 slams after which his control came back as Samus's */
    u16 slamCost;           /* +06 HP the last slam cost */
    u16 slamRaw;            /* +08 Fusion energy the last slam took */
    u16 coreRefused;        /* +0A hits of his a Core-X's shell or eye refused (12.2: not a red soul, or a bomb's) */
    u8 lastCore;            /* +0C the slot of the last Core-X part that refused one */
    u8 boxAbove;            /* +0D hits B.O.X.'s or X-B.O.X.'s centre took from above through the wider opening (12.3) */
    u8 boxKicks;            /* +0E dive kicks that hit a centre (each a tenth of its health) */
    u8 boxCharged;          /* +0F charged swings of an overhead weapon that hit a centre */
    u16 lastKick;           /* +10 what the last dive kick took from a centre */
    u8 attack;              /* +12 what attack_box or swing_hit is testing now (BX_KICK, BX_CHARGED, 0 another) */
    u8 boxSeen;             /* +13 frames an attack met a centre's opening from above (hit or not) */
    u16 boxShielded;        /* +14 frames a centre stayed hidden from an attack of his (the side, as for Samus) */
    u16 yakTall;            /* +16 frames his box took Samus's height while Yakuza could grab (soma.c, 12.9) */
};
#define B6 (*(volatile struct B6 *)0x03006F80)

/* 12.5, Ridley's claw (the lead: "I had a softlock when Ridley grabbed Soma, he got like grabbed in a flinching
 * animation and wasn't taking damage but also couldn't move and Ridley wouldn't let him go"). Ridley's claw holds the
 * hero while Ridley's own samusCollision reads SSC_RIDLEY_CLAW_GRABBED (mf ridley.c RidleySamusGrabbed: it writes her
 * place under the claw every frame the claw touches her). soma.c asks this only while an air knockback of his runs
 * in Sector 1 (Ridley's room is Sector 1 room 27). */
#define PSPRITE_RIDLEY 0xCB
#define SSC_RIDLEY_CLAW_GRABBED 0x1B
u32 boss_ridley_holds(void)
{
    u32 i;
    for (i = 0; i < 24; i++) {
        volatile u8 *s = SPR(i);
        if ((*(volatile u16 *)s & 1) && s[0x1D] == PSPRITE_RIDLEY && !(s[0x34] & SP_SECONDARY)
            && s[0x25] == SSC_RIDLEY_CLAW_GRABBED)
            return 1;
    }
    return 0;
}

/* Lane SX, batch 14 (m14-sox.md 13.3): 1 while Ridley (its primary) lives in the room: soma.c's rule that his body is
 * never left in solid tiles there (the claw writes his place wherever Ridley flies). */
u32 boss_ridley_lives(void)
{
    u32 i;
    for (i = 0; i < 24; i++) {
        volatile u8 *s = SPR(i);
        if ((*(volatile u16 *)s & 1) && s[0x1D] == PSPRITE_RIDLEY && !(s[0x34] & SP_SECONDARY))
            return 1;
    }
    return 0;
}

/* 12.3, B.O.X. and X-B.O.X. (the lead: "The BOX and XBOX fights are super annoying right now as Soma doesn't have much
 * native ability to attack straight downwards. Widen the opening for the hitbox from above, and make a special case for
 * Dive-Kick", "make it so 10 Divekicks kill them (... only want the extra damage specifically on BOX and XBOX)", "BOX and
 * XBOX should be hittable with a charged weapon swing (if it's an overhead swing weapon like Claymore, Broadsword,
 * Joyuse, Claimh, Final Sword, Yatsutsuna, Kunitsuna, Katana etc)").
 * Fusion (mf box.c, box_2.c, read; their boxes measured in Sector 3 room 23 and Sector 6 room 16): each one's weak point
 * is its centre part (SSPRITE_BOX_PART 0x31, SSPRITE_BOX_2_PART 0x6C, roomSlot 6: 300 and 500 health, weak to the charge
 * beam and missiles; its death ends the fight), 16 px across between the two front leg covers (roomSlot 0 and 2, 16 px
 * across each, immune), whose tops stand 3 px over its own; the brain (the primary) and the launcher, both immune, lie
 * over all of it but its top 2 px. Samus's shots reach it from above only: a downward shot meets the centre before the
 * brain and launcher behind it (its draw order is lower), the covers stop the shots from the side. His attacks meet
 * sprites by their boxes, and boss_shielded hides the centre from the side as her shots are hidden: from above he had
 * the centre's own 16 px and no attack that goes down but the dive kick and the souls' fall.
 * The opening (the covers' outer edges across, from the covers' tops down to the centre's bottom: 56 px across where
 * the centre is 16) is where his attack meets the centre from above: while his feet are over the centre's top, an
 * attack whose box meets the opening hits the centre, and nothing in front hides it (his thrown souls' fall, Buer's
 * wheels under him). Two attacks meet it from anywhere: the dive kick (the special case: it only ever goes down) and the
 * charged swing of an overhead weapon (lane C's soma_charged_overhead: Aria's class 1, the turned arc from behind his
 * head to the ground in front, every weapon the lead named), which comes down over the covers. From the side his other
 * attacks stay hidden by the covers as Samus's shots are. **Readings:** the opening's width and depth; "from above" as
 * his feet over the centre's top; the kick and the overhead charged swing through it from wherever they meet it.
 * soma.c swing_hit and combat.c attack_box ask boss_box_open for a sprite that is a centre (by id and roomSlot) before
 * their own box tests; when it answers 1 the centre is met and not hidden. A dive kick that meets it takes a tenth of
 * the centre's spawn health (boss_box_kick), whatever his figures, so ten kill it; nothing else of the kick changes. */
#define SSPRITE_BOX_PART 0x31
#define SSPRITE_BOX_2_PART 0x6C
#define BOX_CENTRE 6
#define BOX_COVER_L 0
#define BOX_COVER_R 2
#define BX_KICK 1
#define BX_CHARGED 2

static u32 box_centre(volatile u8 *s)
{
    return (s[0x34] & SP_SECONDARY) && s[0x1E] == BOX_CENTRE && (s[0x1D] == SSPRITE_BOX_PART || s[0x1D] == SSPRITE_BOX_2_PART);
}

u32 boss_box_open(u32 slot, s32 l, s32 r, s32 t, s32 b, u32 kind)
{
    volatile u8 *s = SPR(slot < 24 ? slot : 0);
    s32 sy, sx, ol, orr, ot, ob, j;
    if (!box_centre(s))
        return 0;
#ifdef SOMA_MUT_BOX_OLD             /* soma-boss-box's breakage: the centre's own box, hidden from the side, as before */
    return 0;
#endif
    sy = *(volatile u16 *)(s + 2);
    sx = *(volatile u16 *)(s + 4);
    ol = sx + *(volatile s16 *)(s + 0x0E);
    orr = sx + *(volatile s16 *)(s + 0x10);
    ot = sy + *(volatile s16 *)(s + 0x0A);
    ob = sy + *(volatile s16 *)(s + 0x0C);
    if (kind != BX_KICK && kind != BX_CHARGED && (s32)SAMUS_Y >= ot)
        return 0;                   /* his feet not over the centre's top: from the side, as before (boss_shielded) */
    for (j = 0; j < 24; j++) {      /* its two covers (the same part id, the same primary) */
        volatile u8 *q = SPR(j);
        s32 qy, qx;
        if (!(*(volatile u16 *)q & 1) || q[0x1D] != s[0x1D] || !(q[0x34] & SP_SECONDARY) || q[0x23] != s[0x23]
            || (q[0x1E] != BOX_COVER_L && q[0x1E] != BOX_COVER_R))
            continue;
        qy = *(volatile u16 *)(q + 2);
        qx = *(volatile u16 *)(q + 4);
        if (qx + *(volatile s16 *)(q + 0x0E) < ol)
            ol = qx + *(volatile s16 *)(q + 0x0E);
        if (qx + *(volatile s16 *)(q + 0x10) > orr)
            orr = qx + *(volatile s16 *)(q + 0x10);
        if (qy + *(volatile s16 *)(q + 0x0A) < ot)
            ot = qy + *(volatile s16 *)(q + 0x0A);
    }
    if (r < ol || l > orr || b < ot || t > ob)
        return 0;
    B6.boxSeen++;
    return 1;
}

/* A dive kick met a centre through boss_box_open: a tenth of its spawn health (mf sSecondarySpriteStats +0: 300 and
 * 500, so 30 and 50), counted. */
u32 boss_box_kick(u32 slot)
{
    volatile u8 *s = SPR(slot < 24 ? slot : 0);
    u32 d = ((u32)soma_f_secondary_stats[s[0x1D] * 4] + 9) / 10;
    B6.boxKicks++;
    B6.lastKick = (u16)d;
    return d;
}

/* swing_hit and attack_box: a hit through the opening landed (BX_CHARGED: the overhead charged swing; else from above). */
void boss_box_hit(u32 kind)
{
    if (kind == BX_CHARGED)
        B6.boxCharged++;
    else if (kind != BX_KICK)
        B6.boxAbove++;
}

/* Lane PB, batch 14 (m15-playtest-station.md 10; the lead, 2026-11-26: "Several Core-X become grabbable at a point
 * slightly too high in the air for Soma to reach without any height upgrades. Make the grab point a little lower"): a
 * Core-X can be absorbed now, a sprite whose samusCollision is SSC_CORE_X_ABILITY (mf core_x.c and beam_core_x.c set it
 * as the freed core goes to its target and waits there; Fusion's touch test takes it while it waits). soma.c
 * soma_draw_distance asks it. */
#define SSC_CORE_X_ABILITY 0x0C
u32 boss_core_x_waiting(void)
{
    u32 i;
    for (i = 0; i < 24; i++) {
        volatile u8 *s = SPR(i);
        if ((*(volatile u16 *)s & 1) && !(s[0x34] & SP_SECONDARY) && s[0x25] == SSC_CORE_X_ABILITY)
            return 1;
    }
    return 0;
}

/* 12.9, Yakuza's grab as Fusion's (the lead, 2026-11-21: "Yakuza grab: Match to Fusion"): Yakuza (the primary) can
 * grab now, its samusCollision SSC_YAKUZA_CAN_GRAB (mf yakuza.c sets it from its pose 1 to its sweep's end, measured).
 * soma.c soma_draw_distance asks it in the Main Deck. */
#define SSC_YAKUZA_CAN_GRAB 0x1C
u32 boss_yakuza_can_grab(void)
{
    u32 i;
    for (i = 0; i < 24; i++) {
        volatile u8 *s = SPR(i);
        if ((*(volatile u16 *)s & 1) && s[0x1D] == 0x51 && !(s[0x34] & SP_SECONDARY) && s[0x25] == SSC_YAKUZA_CAN_GRAB) {
            B6.yakTall++;
            return 1;
        }
    }
    return 0;
}

/* 12.4, Yakuza's slam: Yakuza (the primary) is slamming the held hero down (mf yakuza.c, its pose 0x2E; the hurt request
 * of SpriteUtilTakeDamageFromYakuzaSlamming comes in that pose, measured). */
#define PSPRITE_YAKUZA 0x51
#define YAKUZA_POSE_SLAMMING 0x2E
u32 boss_yakuza_slamming(void)
{
    u32 i;
    for (i = 0; i < 24; i++) {
        volatile u8 *s = SPR(i);
        if ((*(volatile u16 *)s & 1) && s[0x1D] == PSPRITE_YAKUZA && !(s[0x34] & SP_SECONDARY)
            && s[0x24] == YAKUZA_POSE_SLAMMING)
            return 1;
    }
    return 0;
}

/* 12.2, the Core-X (the lead: "Buer and Mandragora (as bomb analogs) should not be able to damage Core-X. Only red
 * souls"). Every Core-X's shell and eye (the beam Core-X's and the ability Core-X's, the one before the Varia core's,
 * Arachnus's and the SA-X's Ice Beam Core-X's: mf sprite_data.c gives each the missiles' weakness alone, VERIFIED read)
 * takes his red souls' hits, as Samus's missiles; nothing else of his hurts one: not Buer's wheels, Mandragora's scream
 * or blast, Bomber Armor's blast (the bombs' and power bombs' analogs: Samus's bombs and power bombs do nothing to a
 * Core-X), any other blue soul, nor (Reading) the dive kick. His weapons already did nothing (the beam's weakness, as
 * her beam). combat.c attack_box asks this for a sprite the attack would hurt: red is 1 for a red soul's hit that
 * carries the missiles' weakness and is not a bomb's. Returns 0 when the part refuses the hit. */
static u32 core_x_part(volatile u8 *s)
{
    u32 id = s[0x1D];
    if (!(s[0x34] & SP_SECONDARY))
        return 0;
    return core_x_shell(id)
        || id == 0x5D                   /* SSPRITE_CORE_X_SHELL_BEFORE_VARIA_CORE */
        || id == 0x29                   /* SSPRITE_CHARGE_BEAM_CORE_X_EYE */
        || id == 0x55 || id == 0x57 || id == 0x59   /* the Wide, Plasma and Wave Beam Core-X's eyes */
        || id == 0x76;                  /* SSPRITE_ICE_BEAM_CORE_X_EYE */
}

u32 boss_core_x_soul(u32 slot, u32 red)
{
    volatile u8 *s = SPR(slot < 24 ? slot : 0);
    if (!core_x_part(s) || red)
        return 1;
    B6.coreRefused++;
    B6.lastCore = (u8)slot;
#ifdef SOMA_MUT_COREX_ANY_SOUL      /* soma-boss-charge's breakage (step souls): every soul hurts a Core-X, as before */
    return 1;
#endif
    return 0;
}

/* ---- The third playtest batch, lane B (m8-soma-bosses.md 13.3, 13.4; the lead, 2026-11-21: "The Timer graphic looks
 * messed up in the final boss", "The warp tunnel graphic of the ship looked a little wrong") ----
 * Fusion's escape (mf escape.c, read): EscapeStart and, at every room load while EventCheckOn_Escape says an escape is
 * on, EscapeCheckReloadGraphics copy the escape's sheet (2,048 bytes) to OBJ tiles 0x3C0-0x3FF and its colours to OBJ
 * row 15: sprite graphics slot 7, which every room an escape crosses leaves free in its set. The timer's digits are
 * drawn from it (EscapeUpdateOam: row 15, tile 0x3C0 + digit), and in the Omega's room the gunship's beam too
 * (measured: its OAM entries take tiles 0x3CB and 0x3CD of the slot in the gunship's row 10, with Samus on vanilla and
 * MARS; with him, 0x3D2 too, soma-boss-omega on both bases). His pictures that ask for the highest free slot (the
 * element hit graphics, the LEVEL UP sign, the bonk pieces, the blue companions and Shadow Knight, Red Minotaur's axe:
 * combat.c gs_set_free) took slot 7 there, and the colours of Aria's rows went to row 15: the timer turned brown with
 * an effect's pieces for digits 8 and 9 after his first hit on the Omega, it showed the LEVEL UP sign's letters after
 * the kill, and Claimh Solais's Holy effect drew over the beam's tile 0x3CB (all measured). MARS (open-escape.s, read)
 * shows the orbit change's countdown only in the Omega's room (its EventCheckOn_Escape: 3 for events 0x69 to 0x6C),
 * whose set (husk slots 0-1, the Omega 2-6) leaves no other slot, so there his pictures now have none (the sign's song
 * and stop are kept, as in any room with no free slot). The rule keeps the boiler meltdown's and the restricted lab's
 * countdowns too (EventCheckOn_Escape 1 and 2: the same sheet, read). Returns the slots (a bit each) Fusion's own
 * graphics hold beyond the room's set: bit 7 while an escape is on.
 * Lane PT (the lead, 2026-11-21: "Red Minotaur messed up Ridley's graphics during his fight when used";
 * m8-soma-souls.md 43.2): three bosses' sheets are loaded at run time over all eight slots, not by the room's set:
 * Ridley's (mf ridley_pre_spawn.c RidleyPreSpawnTurningIntoRidley, pose 0x1C: SpriteLoadGfx(PSPRITE_RIDLEY, 0, n), its
 * sheet SPRITE_GFX_SIZE(8) and its eight palette rows 8-15), and Zazabi's and Arachnus's (core_x.c
 * CoreXAbilitySpawningBoss, pose 0x1A of the High Jump and Morph Ball Core-X: "Loads 8 graphics rows" from row 0, four
 * palette rows). Ridley's room's set (Sector 1 room 27) holds only the frozen body (0xCC, slots 0-1), so slots 2-7
 * looked free: the axe took slot 6 (tiles 0x380-0x3BF, row 14) and the hit effects slot 7 (0x3C8-0x3DF, 0x3E8-0x3FF,
 * row 15), over Ridley's own tiles (its OAM uses 0x396, 0x39A, 0x39E, 0x3DA, 0x3DE among them) and colours (measured:
 * tools/spikes/pt-notes/survey.py ridley; VERIFIED). While one of them is there, or the sprite turning into it, every
 * slot is Fusion's: his pictures that ask for a free slot have none (the axe is drawn partly in his own tiles and row
 * 2, reds.c), as in a room whose set fills all eight. */
#define PSPRITE_ARACHNUS_ 0x3A
#define PSPRITE_MORPH_BALL_ABILITY_ 0x3F
#define PSPRITE_HIGH_JUMP_ABILITY_ 0x44
#define PSPRITE_ZAZABI_ 0x4B
#define PSPRITE_RIDLEY_ 0xCB
#define PSPRITE_RIDLEY_PRE_SPAWN_ 0xCC
#define RIDLEY_TURNING 0x1C             /* mf RidleyPreSpawn's pose that loads Ridley's sheet */
#define CORE_X_SPAWNING_BOSS 0x1A       /* mf CORE_X_POSE_SPAWINING_BOSS */
static u32 boss_runtime_sheet(void)
{
    u32 i;
#ifdef SOMA_MUT_RIDLEY_SLOTS_FREE   /* the soma-pt check's breakage: those sheets' slots free, as before */
    return 0;
#endif
    for (i = 0; i < 24; i++) {
        volatile u8 *s = SPR(i);
        u32 id = s[0x1D], pose = s[0x24];
        if (!(*(volatile u16 *)s & 1) || (s[0x34] & SP_SECONDARY))
            continue;
        if (id == PSPRITE_RIDLEY_ || id == PSPRITE_ZAZABI_ || id == PSPRITE_ARACHNUS_
            || (id == PSPRITE_RIDLEY_PRE_SPAWN_ && pose == RIDLEY_TURNING)
            || ((id == PSPRITE_HIGH_JUMP_ABILITY_ || id == PSPRITE_MORPH_BALL_ABILITY_) && pose == CORE_X_SPAWNING_BOSS))
            return 1;
    }
    return 0;
}

extern u32 sa_EventCheckOn_Escape(void);
u32 boss_fusion_slots(void)
{
    u32 e;
    if (boss_runtime_sheet())
        return 0xFF;
#ifdef SOMA_MUT_ESCAPE_SLOT_FREE    /* soma-boss-omega's and soma-boss-escape's breakage (steps escape, ship): slot 7 is
                                     * free during an escape, as before */
    return 0;
#endif
    e = sa_EventCheckOn_Escape();
    FIN.escapeWas = (u8)e;
    if (!e)
        return 0;
    FIN.slotHeld++;
    return 0x80;
}

/* ---- The final playtest batch, lane B (m8-soma-bosses.md 14; the lead, 2026-11-21: "The Omega Metroid's weak point
 * is quite hard to hit with most weapons, open the hitbox a bit so that straight weapons like Rahab's Sword are more
 * viable") ----
 * Fusion (mf omega_metroid.c OmegaMetroidInit, read; measured in its fight after the X, the spike omega_box.py): the
 * weak point is the primary sprite (the torso, roomSlot 3), its box 40 px across and 44 px tall, its bottom 43 to 47 px
 * over the arena's floor. Its seven parts are armour (immune); the head and the right claw stand in front of it on his
 * side, so from the front only a band of 2 to 8 px under the claw is open, and on 555 of 900 frames none. His straight
 * weapons' standing swing tops out 28 to 33 px over his feet (Rahab's Sword and the Short Sword 33, the Rapier 31, the
 * Lance 28), so from the floor it never met the box (0 of 9 swings each); Samus's straight beam (18 to 22 px over the
 * floor) never hits it either, her beam aimed up does (4 of 4). Now the box his attacks meet (soma.c swing_hit, combat.c
 * attack_box, and boss_shielded for what hides it) reaches OMEGA_OPEN_DOWN lower than the torso's own: 1.25 blocks,
 * 20 px, its bottom 23 to 27 px over the floor, under every straight weapon's standing swing. Its top and sides are its
 * own, and a part nearer him still hides it as before (the claw's swipe comes down over the opening). Fusion's own box
 * is not changed: Samus's shots, the Omega's touch and its parts are as they were. State: struct Ob at IWRAM
 * 0x03006F98-0x03006F9F (the unused end of lane B's batch range 0x03006F80-0x03006F9F; m3-heroes.md 6), counters for
 * the checks. */
#define PSPRITE_OMEGA 0xC3
#define OMEGA_OPEN_DOWN 80          /* sub-pixels below the torso's own bottom: 1.25 blocks, 20 px (m8-soma-bosses.md 14) */
struct Ob {                 /* at 0x03006F98 */
    u8 below;               /* +0 his hits on the weak point whose attack box lay wholly below its own box */
    u8 landed;              /* +1 his hits on it in all */
    s16 lastTop;            /* +2 the attack box's top at the last hit (Fusion sub-pixels) */
    s16 ownBottom;          /* +4 the torso's own bottom then */
    s16 openBottom;         /* +6 the bottom his attacks met then */
};
#define OB (*(volatile struct Ob *)0x03006F98)

/* The bottom (Fusion sub-pixels) of the box his attacks meet on sprite s: the Omega's weak point OMEGA_OPEN_DOWN below
 * its own, any other sprite its own. */
s32 boss_open_bottom(volatile u8 *s)
{
    s32 b = (s32)*(volatile u16 *)(s + 2) + *(volatile s16 *)(s + 0x0C);
#ifndef SOMA_MUT_OMEGA_BOX_OLD      /* soma-boss-omega's breakage (step straight): the torso's own box, as before */
    if (s[0x1D] == PSPRITE_OMEGA && !(s[0x34] & SP_SECONDARY))
        b += OMEGA_OPEN_DOWN;
#endif
    return b;
}

/* swing_hit and attack_box: a hit of his landed on sprite slot (t: the attack box's top); counted when it is the
 * Omega's weak point. */
void boss_open_hit(u32 slot, s32 t)
{
    volatile u8 *s = SPR(slot < 24 ? slot : 0);
    s32 own;
    if (s[0x1D] != PSPRITE_OMEGA || (s[0x34] & SP_SECONDARY))
        return;
    own = (s32)*(volatile u16 *)(s + 2) + *(volatile s16 *)(s + 0x0C);
    if (OB.landed < 0xFF)
        OB.landed++;
    if (t > own && OB.below < 0xFF)
        OB.below++;
    OB.lastTop = (s16)t;
    OB.ownBottom = (s16)own;
    OB.openBottom = (s16)boss_open_bottom(s);
}
