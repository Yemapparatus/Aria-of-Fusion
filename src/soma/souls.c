/* Lane O (docs/design/m8-soma-souls.md): the souls nothing else on the station builds, kind by kind.
 *
 * Kind 1, built first (m8-soma-souls.md 4): the yellow souls that raise a stat. Aria keeps them in its yellow soul
 * table (vanilla 0x080E1B08, 12 bytes a soul, indexed by the equipped byte: soul n is n + 1, 0 none; cvaos
 * sub_08031FC4): +0 the routine of the soul's entity, +6 u16 the stat (0 STR, 1 CON, 2 INT, 3 LCK; cvaos ewram.h
 * currentStats), +8 u32 how much. Fourteen souls share one routine (vanilla 0x0803226C, cvaos
 * Skill_SkeletonKnight_..._Gremlin_Use), which adds the amount to the stat and recomputes ATK = STR + equipment and
 * DEF = CON / 2 + equipment (sub_08021C44, sub_08021F64, sub_08021F84). Nothing here names a soul: a soul is of this
 * kind when its record's routine is that one, and its stat and amount are its record's, read from the image.
 *
 * On the station his ATK and DEF are Aria's figures for what he wears (lane E's combat.c sc_bal, round 2); the two
 * hooks (since round 2's integration in combat.c: weapon_worth and sc_def, which life.c and soma.c take damage
 * through) add what Aria's rule adds to them: STR + n gives ATK + n, CON + n gives
 * DEF + n / 2 (every amount in the table is even, so exactly n / 2 whatever his CON). INT and LCK have no reading on
 * the station yet (his thrown souls' damage is Aria's multiplier, not INT; nothing drops): equipped, they change
 * nothing there. The yellow soul equipped is the one combat.c sc_resolve read from his record (soma.c struct Water
 * +0, 0x03006390), so a change on his page counts at once. No RAM of its own. */

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned u32;

#define YELLOW_EQUIPPED (*(volatile u8 *)0x03006390)     /* soma.c struct Water +0 (combat.c sc_resolve) */
#define YELLOW_SOULS 35                                  /* yellow souls 0..34 (DSVEdit's ranges) */
#define STAT_STR 0
#define STAT_CON 1

extern const u8 soma_a_yellow_souls[];                   /* Aria's yellow soul table (symbols.txt, lane O) */
extern void soma_a_yellow_stat_use(void);                /* the stat souls' shared routine */

/* The amount the equipped yellow soul adds to `stat`, 0 if it is not a stat soul of that stat. */
static u32 yellow_stat(u32 stat)
{
    const u8 *r;
    u32 e = YELLOW_EQUIPPED, fn;
#ifdef SOULS_MUT_STATS_NONE     /* the soma-souls-stats check's deliberate breakage: the stat souls do nothing */
    return 0;
#endif
    if (e == 0 || e > YELLOW_SOULS)
        return 0;
    r = soma_a_yellow_souls + e * 12;
    fn = (u32)r[0] | (u32)r[1] << 8 | (u32)r[2] << 16 | (u32)r[3] << 24;
    if ((fn | 1) != ((u32)soma_a_yellow_stat_use | 1) || (u32)(r[6] | r[7] << 8) != stat)
        return 0;
    return (u32)r[8] | (u32)r[9] << 8;                   /* +8 is a u32; every amount is under 0x10000 */
}

/* combat.c weapon_worth (lane O hook; was soma.c swing_start before round 2's integration): the swing's ATK with the yellow soul's STR (Aria: ATK = STR + equipment). */
u32 souls_swing_atk(u32 atk)
{
    atk += yellow_stat(STAT_STR);
    return atk > 255 ? 255 : atk;
}

/* combat.c sc_def (lane O hook; was life.c soma_damage_in before round 2's integration): his DEF with the yellow soul's CON (Aria: DEF = CON / 2 + equipment). */
u32 souls_def(u32 def)
{
    return def + yellow_stat(STAT_CON) / 2;
}
