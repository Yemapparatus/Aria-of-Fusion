/* Round R2, lane D (docs/design/m14-drops.md): Aria's enemies drop the seed's item.
 *
 * The lead (00-lead-directives.md): "Enemies can hold any item, use Aria's drop rates always" (2026-11-21); "A Samus
 * item in an enemy drop comes once only. Aria's own drops keep repeating, as in vanilla" (2026-11-22). The SeedSpec's
 * drop locations (lane L's `aria.drop.0xNN`, one per enemy whose record names a soul) are the enemy's soul slot; the
 * patcher writes each one's item into the seed table `drops` (tools/rando/patch/drops.py), by enemy id.
 *
 *  - An ordinary enemy's death (cvaos sub_080683BC; site 0x08068488, drops_hook.s): where Aria rolls for the enemy's
 *    soul, the seed's thing is rolled instead, with Aria's own roll (below, read from the routine), and made where
 *    Aria makes the soul: a soul by Aria's soul routine, an Aria item by Aria's item routine (as the enemy's own item
 *    drop makes it), a Samus item as one of ours (pickups.c sm_pk_drop). When it does not drop, Aria's own item roll
 *    follows, as in vanilla (the enemy's two item slots are not locations and stay Aria's).
 *  - A boss's soul (cvaos sub_080D7308, called by Headhunter, Death, Legion and Balore; site 0x080D7310): certain, as
 *    Aria's. The seed's thing carries the boss's flag as Aria's boss soul does (+0x30, +0x0B = 2), so taking it ends
 *    the fight as absorbing the soul does (pickups.c pk_drop_boss; for an Aria item, Aria's own touch).
 *  - A Samus item at a drop is taken once: the take sets the slot's bit in the shared block's drops row
 *    (kernel_drop_take), and while the bit is set the slot is empty (no roll; Aria's item roll follows). A copy taken
 *    when the bit is already set goes, giving nothing (sm_drop_claim). Aria's things repeat as in vanilla.
 * Entries of kind 0 (an enemy that is no drop location), and every enemy in an image whose table holds no drops, are
 * Aria's own code, unchanged. Built only with --one-pool (AOF_ONE_POOL, which needs the castle table SM_PICKUPS); the
 * two sites are "define": "AOF_ONE_POOL".
 *
 * Aria's soul roll (cvaos sub_080683BC, 0x0806848A-0x080684FA, read 2026-11-22): with the record's rarity r (+0x12)
 * and soul (+0x17, +0x18) both non-zero: the threshold t = 3, or 6 when the player owns none of that soul (7 when the
 * byte 0x020000A1 has any of bits 4-7), + 8 when sub_0804B314(1) answers 0x28; the range n = 8 r - ((s16 luck >> 4) -
 * 32), luck the u16 at 0x020131F8, at least 16; it drops when Mod(RandomNumberGenerator() >> 2, n) < t. The seed's
 * thing is rolled the same way with "owns none" read as: a soul, Aria's soul count (SoulInventory_GetSoulTotal); an
 * Aria item, its count in the player block (+0x38 items, +0x58 weapons, +0x93 armour); a Samus item, always "none"
 * (it is gone once taken). The rarity is the enemy's own (the lead: Aria's drop rates). One random number, as Aria.
 *
 * RAM: EWRAM 0x0203DCF1-0x0203DCFF (the Samus pickups block +0x31..+0x3F, lane F's R1 grant, passed to lane D in R2):
 *   +0x31 u8 the last enemy id our roll ran for   +0x32 u8 its entry's kind   +0x33 u8 its result (0 no drop, 1 made,
 *   2 the slot empty (taken), 3 a boss's)          +0x34 u16 rolls run   +0x36 u16 things made
 *   +0x38 u16 Samus items made                     +0x3A u16 Samus items given (claimed)
 *   +0x3C u16 copies refused (the bit already set) +0x3E u8 boss drops made   +0x3F u8 "Soma: " boxes (soma_box below)
 * Zero at every boot of Aria. No ROM bytes: addresses, offsets and numbers only. Addresses are vanilla. */
#if defined(SM_PICKUPS) && AOF_ONE_POOL
#include "kernel.h"

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef signed short s16;
typedef int s32;

#define PK             0x0203DCC0u
#define PK8(o)         (*(volatile u8 *)(PK + (o)))
#define PK16(o)        (*(volatile u16 *)(PK + (o)))
#define DT_VERSION     (*(const volatile u8 *)AOF_SEED_DROPS)
#define DT_HAVE        (*(const volatile u8 *)AOF_SEED_DROPS_HAVE)
#define DT_ENTRY(id)   ((const volatile u8 *)(AOF_SEED_DROPS_ENTRIES + 4u * (id)))
#define LUCK           (*(volatile s16 *)0x020131F8u)   /* gEwramData->unk_13110 +0xE8: luck as calculated */
#define SOUL_BYTE      (*(volatile u8 *)0x020000A1u)    /* bits 4-7: the soul threshold 7 instead of 6 */
#define MODE_4CC       (*(volatile u8 *)0x020004CCu)    /* bits 0-1: no drops (sub_080683BC, sub_080D7308) */
#define CHARACTER      (*(volatile u8 *)0x02013266u)    /* currentCharacter: no drops for Julius */
#define BLOCK          ((volatile u8 *)0x0201325Cu)     /* Aria's player block */
#define SOUL_EATER     0x28u                             /* sub_0804B314(1) == 0x28: +8 to the soul threshold */
#define K_OWN 0
#define K_SOUL 1
#define K_ITEM 2
#define K_SAMUS 3
#define K_NONE 4

extern u32 sm_aria_rand(void);                                        /* RandomNumberGenerator */
extern s32 sm_aria_mod(s32 n, s32 d);                                 /* Mod (0x080D812C) */
extern u32 sm_aria_soul_total(s32 type, s32 index);                   /* SoulInventory_GetSoulTotal */
extern u32 sm_aria_equip_ask(u32 which);                              /* sub_0804B314 */
extern u8 *sm_aria_drop_item(s32 x, s32 y, u32 kind, s32 v, u32 room); /* sub_08044054 (through the gate) */
extern u8 *sm_aria_drop_soul(s32 x, s32 y, u32 kind, s32 v, u32 z);    /* sub_0804459C */
extern u8 *sm_pk_drop(s32 x, s32 y, u32 up, u32 once, u32 boss_flag); /* pickups.c */

/* The seed's entry of enemy `id`, or 0 (kind K_OWN) when the table holds no drops. */
static u32 entry_of(u32 id, u32 *a, u32 *b)
{
    const volatile u8 *p;
    if (DT_VERSION != 1 || !(DT_HAVE & AOF_SEED_DROPS_HAVE_DROPS) || id >= AOF_SEED_DROPS_ENEMIES)
        return K_OWN;
    p = DT_ENTRY(id);
    *a = p[1];
    *b = p[2] | (u32)p[3] << 8;
    return p[0] <= K_NONE ? p[0] : K_OWN;
}

/* An Aria item by its global id (1-32 items, 33-91 weapons, 92-136 armour): the player owns at least one. */
static u32 owns_item(u32 g)
{
    if (g >= 1 && g <= 32)
        return BLOCK[0x38 + g - 1] != 0;
    if (g >= 33 && g <= 91)
        return BLOCK[0x58 + g - 33] != 0;
    if (g >= 92 && g <= 136)
        return BLOCK[0x93 + g - 92] != 0;
    return 1;
}

/* Aria's soul roll (header), for a thing the player owns (have) or not. */
static u32 roll(u32 rarity, u32 have)
{
    u32 t = 3, r;
    s32 n;
    if (!have) {
        t = 6;
        if (SOUL_BYTE & 0xF0)
            t = 7;
    }
    if (sm_aria_equip_ask(1) == SOUL_EATER)
        t += 8;
    n = (s32)(rarity * 8) - (((s32)LUCK >> 4) - 0x20);
    if (n <= 15)
        n = 16;
#ifdef DROPS_MUT_CERTAIN                 /* a check's breakage: every roll drops (not Aria's rate) */
    (void)sm_aria_rand();
    return 1;
#endif
    r = (u32)sm_aria_mod((s32)(sm_aria_rand() >> 2), n);
    return r < t;
}

/* The thing of entry (k, a, b) made at (x, y); a boss's flag (0: an ordinary enemy). Returns the entity, or 0. */
static u8 *make(u32 k, u32 a, u32 b, s32 x, s32 y, u32 boss)
{
    u8 *e = 0;
    if (k == K_SOUL)
        e = sm_aria_drop_soul(x, y, a, (s32)b - 1, 0);
    else if (k == K_ITEM)
        e = sm_aria_drop_item(x, y, 0xFF, (s32)b, 0);
    else if (k == K_SAMUS) {
        e = sm_pk_drop(x, y, a, b, boss);
        if (e)
            PK16(0x38)++;
        return e;
    }
    if (e && boss) {                     /* as Aria's boss soul (sub_080D7308: +0x30 its flag, +0x0B 2) */
        *(volatile u16 *)(e + 0x30) = (u16)boss;
        e[0x0B] = 2;
    }
    return e;
}

/* The enemy's death at its soul roll (drops_hook.s): e the enemy, rec its record, (x, y) where Aria drops. Returns
 * 0 = Aria's own code (no seed entry), 1 = the seed's thing dropped (the routine ends, as after Aria's soul),
 * 2 = it did not (Aria's item roll follows). */
u32 sm_drop_kill(u8 *e, const u8 *rec, s32 x, s32 y)
{
    u32 id = e[0x36], a = 0, b = 0, k = entry_of(id, &a, &b), have, rarity = rec[0x12];
#ifdef DROPS_MUT_OWN                     /* a check's breakage: Aria's own drop for every enemy, as before R2 */
    k = K_OWN;
#endif
    if (k == K_OWN)
        return 0;
    PK8(0x31) = (u8)id;
    PK8(0x32) = (u8)k;
    if (k == K_NONE || !rarity || (k == K_SOUL && !b)) {
        PK8(0x33) = 0;
        return 2;
    }
    if (k == K_SAMUS) {
#ifndef DROPS_MUT_REPEAT                 /* a check's breakage: a taken Samus item drops again */
        if (kernel_drop_taken(b)) {
            PK8(0x33) = 2;
            return 2;
        }
#endif
        have = 0;
    } else if (k == K_SOUL)
        have = sm_aria_soul_total((s32)a, (s32)b - 1) & 0xFF;
    else
        have = owns_item(b);
    PK16(0x34)++;
    if (!roll(rarity, have)) {
        PK8(0x33) = 0;
        return 2;
    }
    if (make(k, a, b, x, y, 0))
        PK16(0x36)++;
    PK8(0x33) = 1;
    return 1;
}

/* A boss's soul (drops_hook.s, sub_080D7308(x, y, id, flag)): 0 = Aria's own (no seed entry), 1 = done (the routine
 * returns). Aria's own tests first: nothing in Julius's mode or with 0x020004CC bits 0-1. A Samus item already
 * taken, or nothing: the fight ends as if the soul were taken (the boss's flag). */
u32 sm_drop_boss(s32 x, s32 y, u32 id, u32 flag)
{
    u32 a = 0, b = 0, k = entry_of(id, &a, &b);
    if (k == K_OWN)
        return 0;
    PK8(0x31) = (u8)id;
    PK8(0x32) = (u8)k;
    PK8(0x33) = 3;
    if ((MODE_4CC & 3) || CHARACTER)
        return 1;
    if (k == K_NONE || (k == K_SAMUS && kernel_drop_taken(b)) || !make(k, a, b, x, y, flag)) {
        *(volatile u16 *)0x0200037Eu |= (u16)(1u << (flag & 15));
        *(volatile u32 *)0x0200042Cu &= ~2u;
        return 1;
    }
    PK16(0x36)++;
    PK8(0x3E)++;
    return 1;
}

/* pickups.c, a Samus item of a drop touched: 1 = give it now (its bit set in the kernel's live block), 0 = a copy of
 * it was taken already. */
u32 sm_drop_claim(u8 *e)
{
    u32 i = *(volatile u16 *)(e + 0x32);
#ifndef DROPS_MUT_REPEAT
    if (kernel_drop_taken(i)) {
        PK16(0x3C)++;
        return 0;
    }
    kernel_drop_take(KERNEL_ENGINE_ARIA, i);
#endif
    PK16(0x3A)++;
    return 1;
}
#endif
