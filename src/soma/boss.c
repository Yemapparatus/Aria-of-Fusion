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
 * would reach it. l, r, t, b: the attack's box (Fusion sub-pixels). */
u32 boss_shielded(u32 slot, s32 l, s32 r, s32 t, s32 b)
{
    volatile u8 *s = SPR(slot);
    s32 hx = SAMUS_X, tl, tr, tt, tb, j, right;
    s32 sy = *(volatile u16 *)(s + 2), sx = *(volatile u16 *)(s + 4);
#ifdef SOMA_MUT_NO_SHIELD           /* the soma-fixes-1119c check's breakage: the box meets what lies behind, as before */
    return 0;
#endif
    tl = sx + *(volatile s16 *)(s + 0x0E);
    tr = sx + *(volatile s16 *)(s + 0x10);
    tt = sy + *(volatile s16 *)(s + 0x0A);
    tb = sy + *(volatile s16 *)(s + 0x0C);
    if (tl < l) tl = l;
    if (tr > r) tr = r;
    if (tt < t) tt = t;
    if (tb > b) tb = b;
    /* the attack's way: away from him when the box lies to one side of him (a thrown soul), else his facing (a blade
     * whose box reaches behind him early in its arc) */
    right = l > hx ? 1 : r < hx ? 0 : (*(volatile u16 *)(sa_gSamusData + 0x12) & 0x10) != 0;   /* direction */
    for (j = 0; j < 24; j++) {
        volatile u8 *q = SPR(j);
        s32 qy, qx, ql, qr, qt, qb;
        if (j == (s32)slot || (*(volatile u16 *)q & (SPR_STATUS_SEEN | SPR_STATUS_IGNORE_PROJ)) != 1
            || !(q[0x34] & (SP_SOLID_FOR_PROJECTILES | SP_IMMUNE_TO_PROJECTILES)) || *(volatile u16 *)(q + 0x14) == 0)
            continue;
        qy = *(volatile u16 *)(q + 2);
        qx = *(volatile u16 *)(q + 4);
        ql = qx + *(volatile s16 *)(q + 0x0E);
        qr = qx + *(volatile s16 *)(q + 0x10);
        qt = qy + *(volatile s16 *)(q + 0x0A);
        qb = qy + *(volatile s16 *)(q + 0x0C);
        if (ql > r || qr < l || qt > b || qb < t || qt > tt || qb < tb)
            continue;
        if (right ? (ql > l ? ql : l) < tl : (qr < r ? qr : r) > tr) {
            FX.shielded++;
            FX.lastShield = (u8)j;
            FX.lastHidden = (u8)slot;
            return 1;
        }
    }
    return 0;
}

/* 5. Mega-X (the lead: "Make it vulnerable to any weapon. Also needs to take knockback as it does when hit with Samus
 * charge, and the little spines circling the core need to respond as they do to Samus"). Mega-X (SSPRITE_MEGA_X 0x78)
 * and its eight shields (SSPRITE_MEGA_X_SHIELD 0x4A), of the Varia Core-X (PSPRITE_VARIA_SUIT_ABILITY 0x46), are weak
 * to the charge beam only (mf sprite_data.c), which only his heavy weapons counted as (m8-soma-bosses.md 8.3). Any
 * weapon now counts as a charged beam against them, so a swing does what Samus's charged shot does: through Fusion's
 * ProjecileDealDamage a hit of more than 3 sets the stun timer 17, on whose 16 Mega-X (mf mega_x.c MegaX, poses 0x39
 * and 0x3A) plays its hurt sound, turns immune for 60 frames and sets the Varia Core-X's speeds for the knockback away
 * from the hero; a shield (1 health) is destroyed as by her charged shot. */
u32 boss_any_weapon(u32 slot)
{
    volatile u8 *s = SPR(slot);
#ifdef SOMA_MUT_MEGAX_HEAVY_ONLY    /* the soma-fixes-1119c check's breakage: heavy weapons only, as before */
    return 0;
#endif
    if (!(s[0x34] & SP_SECONDARY) || (s[0x1D] != 0x78 && s[0x1D] != 0x4A))
        return 0;
    return SPR(s[0x23] < 24 ? s[0x23] : 0)[0x1D] == 0x46;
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
