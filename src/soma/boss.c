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
    u32 i, j;
    if (*mask & HIT_ZAZABI)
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
            *mask |= HIT_ZAZABI;
            if (hp > ZAZABI_DAMAGE) {
                *(volatile u16 *)(s + 0x14) = hp - ZAZABI_DAMAGE;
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
