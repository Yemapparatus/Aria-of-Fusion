/* Round R2, lane D (docs/design/m14-drops.md): Aria's enemies drop the seed's things, by kind.
 *
 * The lead (00-lead-directives.md): "Enemies can hold any item, use Aria's drop rates always" (2026-11-21); "A Samus
 * item in an enemy drop comes once only. Aria's own drops keep repeating, as in vanilla" (2026-11-22); "drops by kind"
 * (2026-11-22): "Souls should only ever use the soul chance. Enemies in Aria have 1 to 2 item drop slots for regular
 * food and weapon/armor type drops, those should swap with Samus items like tanks and the soul drop should only ever
 * be Aria souls"; the four bosses' certain drops are soul drops. The SeedSpec's drop locations are lane L's: the soul
 * drop `aria.drop.0xNN` and the item drop slots `aria.drop.0xNN.item1`, `.item2` (those the enemy's record names an
 * item in); the patcher writes each one's thing into the seed table `drops` (tools/rando/patch/drops.py), by enemy id
 * and slot.
 *
 *  - An ordinary enemy's death (cvaos sub_080683BC; site 0x08068488, drops_hook.s), for an enemy with a seed entry:
 *    1. the soul roll, Aria's (below), for the seed's soul (or the record's own: kind 0, and kind 4 "nothing" since
 *       the lead's playtest of 2026-11-23, "Soul drops should always be souls, including bosses") with the record's
 *       rarity. A soul dropped is made by Aria's soul routine and ends the routine, as Aria's;
 *    2. else the item roll, Aria's (below): when both item slots are the record's own, Aria's own code (0x0806852C);
 *       else ours, with Aria's own chance of the slot it picks: the record's own item there is made by Aria's own code
 *       (0x080685C4, with r7 the item and [sp+0x1C] the slot, so its enemy-list bit is set as in vanilla), the seed's
 *       Aria item by Aria's item routine as the enemy's own item drop makes it, a Samus item as one of ours
 *       (pickups.c sm_pk_drop); when nothing drops, Aria's money and hearts (0x080685FC), as in vanilla.
 *  - A boss's soul (cvaos sub_080D7308, called by Headhunter, Death, Legion and Balore; site 0x080D7310): certain, as
 *    Aria's. The seed's soul carries the boss's flag as Aria's boss soul does (+0x30, +0x0B = 2), so taking it ends
 *    the fight as absorbing the soul does (Aria's own touch). Nothing (kind 4): the fight ends at once.
 *  - A Samus item at a drop is taken once: the take sets the slot's bit in the shared block's drops row
 *    (kernel_drop_take; bit 2 x enemy + slot - 1), and while the bit is set the slot is empty (no chance roll: money
 *    and hearts follow, as for an empty slot of Aria's). A copy taken when the bit is already set goes, giving nothing
 *    (sm_drop_claim). Aria's things repeat as in vanilla.
 * An enemy whose three entries are kind 0 (no drop location), and every enemy in an image whose table holds no drops,
 * is Aria's own code, unchanged. Built only with --one-pool (AOF_ONE_POOL, which needs the castle table SM_PICKUPS);
 * the two sites are "define": "AOF_ONE_POOL".
 *
 * Aria's soul roll (cvaos sub_080683BC, 0x0806848A-0x080684FA, read 2026-11-22): with the record's rarity r (+0x12)
 * and soul (+0x17, +0x18) both non-zero: the threshold t = 3, or 6 when the player owns none of that soul (7 when the
 * byte 0x020000A1 has any of bits 4-7), + 8 when sub_0804B314(1) answers 0x28; the range n = 8 r - ((s16 luck >> 4) -
 * 32), luck the u16 at 0x020131F8, at least 16; it drops when Mod(RandomNumberGenerator() >> 2, n) < t; "owns none"
 * is Aria's soul count (SoulInventory_GetSoulTotal). One random number.
 * Aria's item roll (the same routine, 0x0806852C-0x080685FA, read 2026-11-22): sub_08002028(x, y) first: a non-zero
 * answer without bit 3 ends the routine (no drop at all). Then the slot: item 2 (+0x0A, its chance +0x16) when
 * (RandomNumberGenerator() >> 1) & 0xFF is below 0x40 (0x60 when sub_0804B314(1) answers 0x27), else item 1 (+0x08,
 * +0x15). An empty slot (item 0) goes to money and hearts at once; else the threshold 4 (8 with 0x27), the range n =
 * 4 chance - ((s16 luck >> 4) - 16), at least 16; it drops when Mod(RandomNumberGenerator() >> 3, n) is below it;
 * else money and hearts. Our roll calls the same routines in the same order, so the random numbers are Aria's.
 *
 * RAM: EWRAM 0x0203DCF1-0x0203DCFF (the Samus pickups block +0x31..+0x3F, lane F's R1 grant, passed to lane D in R2):
 *   +0x31 u8 the last enemy id our roll ran for   +0x32 u8 the slot rolled last (0 the soul, 1, 2)
 *   +0x33 u8 its result (0 no drop, 1 made, 2 the slot empty (taken), 3 a boss's, 4 Aria's own made it)
 *   +0x34 u16 rolls run                           +0x36 u16 things made
 *   +0x38 u16 Samus items made                     +0x3A u16 Samus items given (claimed)
 *   +0x3C u16 copies refused (the bit already set) +0x3E u8 boss drops made   +0x3F u8 item rolls of ours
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
#define DT_SLOTS       3u                                /* soul, item 1, item 2 (drops.py SLOTS) */
#define DT_ENTRY(id, s) ((const volatile u8 *)(AOF_SEED_DROPS_ENTRIES + 4u * (DT_SLOTS * (id) + (s))))
#define LUCK           (*(volatile s16 *)0x020131F8u)   /* gEwramData->unk_13110 +0xE8: luck as calculated */
#define SOUL_BYTE      (*(volatile u8 *)0x020000A1u)    /* bits 4-7: the soul threshold 7 instead of 6 */
#define MODE_4CC       (*(volatile u8 *)0x020004CCu)    /* bits 0-1: no drops (sub_080683BC, sub_080D7308) */
#define CHARACTER      (*(volatile u8 *)0x02013266u)    /* currentCharacter: no drops for Julius */
#define SOUL_EATER     0x28u                             /* sub_0804B314(1) == 0x28: +8 to the soul threshold */
#define RARE_RING      0x27u                             /* sub_0804B314(1) == 0x27: item 2 likelier, item threshold 8 */
#define K_OWN 0
#define K_SOUL 1
#define K_ITEM 2
#define K_SAMUS 3
#define K_NONE 4
/* sm_drop_kill's answers (drops_hook.s): the low byte; with R_MAKE, the slot (0 item 1, 1 item 2) in bits 8-15 and
 * the item in bits 16-31 */
#define R_ARIA         0u                                /* Aria's own code from the soul roll on */
#define R_END          1u                                /* the routine's epilogue (made, or no drop at all) */
#define R_ITEM_ROLL    2u                                /* Aria's item roll (0x0806852C) */
#define R_MAKE         3u                                /* Aria's own item made (0x080685C4) */
#define R_MONEY        4u                                /* Aria's money and hearts (0x080685FC) */

extern u32 sm_aria_rand(void);                                        /* RandomNumberGenerator */
extern s32 sm_aria_mod(s32 n, s32 d);                                 /* Mod (0x080D812C) */
extern u32 sm_aria_soul_total(s32 type, s32 index);                   /* SoulInventory_GetSoulTotal */
extern u32 sm_aria_equip_ask(u32 which);                              /* sub_0804B314 */
extern u32 sm_aria_place_test(s32 x, s32 y);                          /* sub_08002028 */
extern u8 *sm_aria_drop_item(s32 x, s32 y, u32 kind, s32 v, u32 room); /* sub_08044054 (through the gate) */
extern u8 *sm_aria_drop_soul(s32 x, s32 y, u32 kind, s32 v, u32 z);    /* sub_0804459C */
extern u8 *sm_pk_drop(s32 x, s32 y, u32 up, u32 once);                 /* pickups.c */

/* The seed's entry of enemy `id`'s slot `s` (0 the soul, 1, 2), or K_OWN when the table holds no drops. */
static u32 entry_of(u32 id, u32 s, u32 *a, u32 *b)
{
    const volatile u8 *p;
    *a = 0;
    *b = 0;
    if (DT_VERSION != AOF_SEED_DROPS_VERSION || !(DT_HAVE & AOF_SEED_DROPS_HAVE_DROPS) || id >= AOF_SEED_DROPS_ENEMIES)
        return K_OWN;
    p = DT_ENTRY(id, s);
    *a = p[1];
    *b = p[2] | (u32)p[3] << 8;
    return p[0] <= K_NONE ? p[0] : K_OWN;
}

/* Aria's soul roll (header), for a soul the player owns (have) or not. */
static u32 soul_roll(u32 rarity, u32 have)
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

/* Aria's item roll's chance (header) for a slot of chance byte c. */
static u32 item_roll(u32 c)
{
    u32 t = sm_aria_equip_ask(1) == RARE_RING ? 8 : 4, r;
    s32 n = (s32)(c * 4) - (((s32)LUCK >> 4) - 0x10);
    if (n <= 15)
        n = 16;
#ifdef DROPS_MUT_CERTAIN
    (void)sm_aria_rand();
    return 1;
#endif
    r = (u32)sm_aria_mod((s32)(sm_aria_rand() >> 3), n);
    return r < t;
}

/* The enemy's death at its soul roll (drops_hook.s): e the enemy, rec its record, (x, y) where Aria drops (its x, its
 * y - 8). Returns one of R_* (above). */
u32 sm_drop_kill(u8 *e, const u8 *rec, s32 x, s32 y)
{
    u32 id = e[0x36], a, b, k, a1, b1, k1, a2, b2, k2, rarity = rec[0x12], slot, item, chance, v;
    k = entry_of(id, 0, &a, &b);
    k1 = entry_of(id, 1, &a1, &b1);
    k2 = entry_of(id, 2, &a2, &b2);
#ifdef DROPS_MUT_OWN                     /* a check's breakage: Aria's own drops for every enemy, as before R2 */
    k = k1 = k2 = K_OWN;
#endif
    if (k == K_OWN && k1 == K_OWN && k2 == K_OWN)
        return R_ARIA;
    PK8(0x31) = (u8)id;
    PK8(0x32) = 0;
    /* 1. the soul roll: the seed's soul, or the record's own (kind 0; and kind 4, "nothing", since the lead's
     * playtest of 2026-11-23: "Soul drops should always be souls, including bosses") */
    if (k == K_OWN || k == K_NONE) {
        a = rec[0x17];
        b = rec[0x18];
        k = K_SOUL;
    }
    if (k == K_SOUL && rarity && b) {
        PK16(0x34)++;
        if (soul_roll(rarity, sm_aria_soul_total((s32)a, (s32)b - 1) & 0xFF)) {
            if (sm_aria_drop_soul(x, y, a, (s32)b - 1, 0))
                PK16(0x36)++;
            PK8(0x33) = 1;
            return R_END;
        }
    }
    PK8(0x33) = 0;
    /* 2. the item roll: Aria's own when both slots are the record's own */
    if (k1 == K_OWN && k2 == K_OWN)
        return R_ITEM_ROLL;
    PK8(0x3F)++;
    v = sm_aria_place_test(x, y) & 0xFF;
    if (v && !(v & 8))
        return R_END;
    v = sm_aria_equip_ask(1) == RARE_RING ? 0x60u : 0x40u;      /* the ring first, then the number, as Aria */
    slot = ((sm_aria_rand() >> 1) & 0xFF) < v ? 2 : 1;
    PK8(0x32) = (u8)slot;
    if (slot == 2)
        k = k2, a = a2, b = b2, item = *(const volatile u16 *)(rec + 0x0A), chance = rec[0x16];
    else
        k = k1, a = a1, b = b1, item = *(const volatile u16 *)(rec + 0x08), chance = rec[0x15];
    if (k == K_ITEM)
        item = b;
    else if (k == K_SAMUS) {
#ifndef DROPS_MUT_REPEAT                 /* a check's breakage: a taken Samus item drops again */
        if (kernel_drop_taken(b)) {
            PK8(0x33) = 2;
            item = 0;
        }
#endif
    } else if (k == K_NONE)
        item = 0;
    if (!item)
        return R_MONEY;
    PK16(0x34)++;
    if (!item_roll(chance))
        return R_MONEY;
    PK8(0x33) = 1;
    if (k == K_OWN) {
        PK8(0x33) = 4;
        return R_MAKE | (slot - 1) << 8 | item << 16;
    }
    if (k == K_ITEM) {
        if (sm_aria_drop_item(x, y, 0xFF, (s32)item, 0))
            PK16(0x36)++;
    } else if (sm_pk_drop(x, y, a, b)) {
        PK16(0x36)++;
        PK16(0x38)++;
    }
    return R_END;
}

/* A boss's soul (drops_hook.s, sub_080D7308(x, y, id, flag)): 0 = Aria's own (no seed entry, or nothing: the boss's
 * own soul, 2026-11-23), 1 = done (the routine returns). Aria's own tests first: nothing in Julius's mode or with
 * 0x020004CC bits 0-1. A soul drop holds only a soul (the lead, 2026-11-22): the seed's soul with the boss's flag; when
 * it cannot be made (the pool full) the fight ends as if the soul were taken (the boss's flag). */
u32 sm_drop_boss(s32 x, s32 y, u32 id, u32 flag)
{
    u32 a, b, k = entry_of(id, 0, &a, &b);
    u8 *e = 0;
    if (k == K_OWN || k == K_NONE)           /* nothing: the boss's own soul (2026-11-23: always a soul) */
        return 0;
    PK8(0x31) = (u8)id;
    PK8(0x32) = 0;
    PK8(0x33) = 3;
    if ((MODE_4CC & 3) || CHARACTER)
        return 1;
    if (k == K_SOUL && b)
        e = sm_aria_drop_soul(x, y, a, (s32)b - 1, 0);
    if (!e) {
        *(volatile u16 *)0x0200037Eu |= (u16)(1u << (flag & 15));
        *(volatile u32 *)0x0200042Cu &= ~2u;
        return 1;
    }
    *(volatile u16 *)(e + 0x30) = (u16)flag;     /* as Aria's boss soul (sub_080D7308: +0x30 its flag, +0x0B 2) */
    e[0x0B] = 2;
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
