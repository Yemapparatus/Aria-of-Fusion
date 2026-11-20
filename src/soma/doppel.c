/* doppel.c - Lane D, the Doppelganger on the station (docs/design/m10-doppelganger.md; the castle's half is
 * src/aria/doppel.c). The lead, 2026-11-19: "Write our own"; a set is his souls, weapon, armour and accessory;
 * SELECT swaps the sets and UP+SELECT opens the map, on the station too; LEFT and RIGHT on his soul page switch
 * between A and B.
 *
 * His sets live in his record (REC, EWRAM 0x0203E800, the unit's live copy of it; hero.c). The set he wears is the
 * player block's six bytes +0x0C..+0x11 (weapon, red, blue and yellow soul, armour, accessory), as everywhere. The
 * other set is the record's status area (payload +0x190..+0x197, record +0x1A0): +0 DG_REC_MAGIC, +1 the set he
 * wears (0 A, 1 B), +2..+7 the other set in the block's order; the castle writes the same bytes (src/aria/doppel.c).
 * A record without the mark has an empty other set and wears A.
 *
 * A swap exchanges the six bytes (each one he no longer owns is left empty), turns a guardian soul off when the blue
 * soul changes (the castle's ends by itself then: tools/spikes/doppelganger/castle_probe.py blue), and then does what
 * his menu does on closing after a change (amenu.c): his record to the kernel (hero.c soma_hero_rec_commit: an exit's
 * write of it, not a commit), his weapon, souls and figures again (combat.c sc_resolve), his abilities. So an exit,
 * a station save, a death and a Continue see it as they see a change made in his menu.
 *
 * SELECT (soma.c soma_update, a frame SELECT is pressed while he is the hero): with UP alone of the pad held,
 * Fusion's map as before (amenu.c soma_select_pause); otherwise a swap, in play (sub-mode 2) and only when Fusion would
 * take a pause then (mf process_pause_press.c ProcessPauseButtonPress's refusals, read: the world stood still, a
 * power bomb out, pauses disabled, a pad, a save, a download, the hatch, a load or his death).
 *
 * RAM: IWRAM 0x03006798-0x030067A7, struct Dg (counters; m3-heroes.md 6). Test defines (checks' breakages):
 * SOMA_MUT_DG_SELECT_MAP (every SELECT opens the map, as before), SOMA_MUT_DG_NO_COMMIT (a swap is not written to
 * the kernel: an exit or a save forgets it), SOMA_MUT_DG_NO_PAGE (LEFT and RIGHT do nothing on his soul page),
 * SOMA_MUT_DG_NO_EQUIP (round 5: nor on his EQUIP page, which shows no mark), SOMA_MUT_DG_NO_HUD (round 5: no A or B
 * beside his HUD; hud.c). */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned u32;
typedef signed short s16;

#define KEY_UP 0x0040
#define DPAD 0x00F0

#define SOMA_ON (*(volatile u8 *)0x03006000)
#define SH_RECVALID (*(volatile u8 *)0x03006122)        /* hero.c SomaHero +2 */
#define REC ((volatile u8 *)0x0203E800)                  /* hero.c: his record; +0x10 Aria's player block */
#define PB (REC + 0x10)
#define ST (REC + 0x10 + 0x190)                          /* the record's status area */
#define GUARD_ON (*(volatile u8 *)0x030061C4)           /* combat.c struct Guard +0 (a guardian soul out) */
#define DYING (*(volatile u8 *)(0x03006180 + 0x28))      /* life.c: 1 once his death began */
#define SUBMODE (*(volatile s16 *)0x03000BE0)           /* gSubGameMode1: 2 in play */
#define PREVENT (*(volatile u16 *)0x03001348)           /* gPreventMovementTimer */
#define NO_PAUSE (*(volatile u8 *)0x0300002B)           /* gDisablePauseFlag */
#define PB_ANIM (*(volatile u8 *)0x03000110)            /* gCurrentPowerBomb.animationState */
#define PB_PLACED (*(volatile u8 *)0x03000120)          /* gCurrentPowerBomb.powerBombPlaced */
#define POSE (*(volatile u8 *)(0x03001244 + 1))         /* gSamusData.pose (his body runs on it) */

#define PB_EQ 0x0C
#define NONE 0xFF
#define DG_REC_MAGIC 0xD6
#define SND_SWAP 0xF4               /* Aria's equip sound (m9-soma-menu.md 3) */

struct Dg {                 /* at 0x03006798 */
    u8 swaps;               /* +0 swaps by SELECT in play */
    u8 maps;                /* +1 UP+SELECT left to the map */
    u8 pages;               /* +2 swaps on his soul page */
    u8 dropped;             /* +3 bytes emptied because he does not own them */
    u8 refused;             /* +4 SELECTs that swapped nothing (no record, or Fusion would refuse a pause) */
    u8 equips;              /* +5 round 5 (lane M2): swaps on his EQUIP page */
    u8 pad[10];
};
#define D (*(volatile struct Dg *)0x03006798)

extern void soma_select_pause(void);
extern void soma_hero_rec_commit(void);
extern void soma_hero_abilities(void);
extern void sc_resolve(void);
extern void soma_snd_menu(u32 id);

static u32 empty(u32 i) { return (i == 0 || i >= 4) ? NONE : 0; }

/* Aria's soul count (SoulInventory_GetSoulTotal, as amenu.c soul_count): both groups' nibbles at byte - 1. */
static u32 soul_count(u32 kind, u32 b)
{
    static const u16 OWN0[3] = {0xC0, 0xF8, 0x112}, OWN1[3] = {0xDC, 0x105, 0x124};
    u32 i = b - 1, s = (i & 1) ? 4 : 0;
    return ((PB[OWN0[kind] + i / 2] >> s) & 0xF) + ((PB[OWN1[kind] + i / 2] >> s) & 0xF);
}

/* Equipment counts include what he wears (m9-soma-menu.md 4). */
static u32 owned(u32 i, u32 v)
{
    static const u8 SOULS[3] = {0x38, 0x19, 0x24};
    if (v == empty(i))
        return 1;
    if (i >= 1 && i <= 3)
        return v < SOULS[i - 1] && soul_count(i - 1, v) != 0;
    if (i == 0)
        return v < 59 && PB[0x58 + v] != 0;
    return v < 0x19 ? PB[0x93 + v] != 0 : v < 45 ? PB[0xAC + v - 0x19] != 0 : 0;
}

/* The set he wears: 0 A, 1 B (his menu's mark). */
u32 soma_dg_set(void)
{
    return SH_RECVALID && ST[0] == DG_REC_MAGIC ? ST[1] & 1 : 0;
}

/* The swap itself, on REC. 0 when there is nothing to swap with (no record). */
static u32 swap(void)
{
    u32 i, w, v, blue = PB[PB_EQ + 2];
    if (!SH_RECVALID || !SOMA_ON)
        return 0;
    if (ST[0] != DG_REC_MAGIC) {
        ST[0] = DG_REC_MAGIC;
        ST[1] = 0;
        for (i = 0; i < 6; i++)
            ST[2 + i] = (u8)empty(i);
        for (i = 8; i < 16; i++)
            ST[i] = 0;
    }
    for (i = 0; i < 6; i++) {
        w = PB[PB_EQ + i];
        v = ST[2 + i];
        if (!owned(i, v)) {
            v = empty(i);
            D.dropped++;
        }
        PB[PB_EQ + i] = (u8)v;
        ST[2 + i] = (u8)w;
    }
    ST[1] ^= 1;
    if (PB[PB_EQ + 2] != blue)
        GUARD_ON = 0;                   /* the guardian of the set he took off ends (as Aria's does) */
    return 1;
}

static void take(void)
{
#ifndef SOMA_MUT_DG_NO_COMMIT
    soma_hero_rec_commit();
#endif
    sc_resolve();
    soma_hero_abilities();
}

/* Would Fusion take a pause now (ProcessPauseButtonPress's refusals)? */
static u32 pause_ok(void)
{
    u32 p = POSE;
    if (SUBMODE != 2 || PREVENT || NO_PAUSE || PB_ANIM || PB_PLACED || DYING)
        return 0;
    return !(p == 0x20 || p == 0x21 || p == 0x22 || p == 0x34 || p == 0x35 || p == 0x36 || p == 0x37 || p == 0x3B
             || p == 0x3D || p == 0x3E);
}

/* soma.c soma_update: SELECT pressed this frame while he is the hero; `held` is gButtonInput. */
void soma_dg_select(u32 held)
{
#ifndef SOMA_MUT_DG_SELECT_MAP
    if ((held & DPAD) != KEY_UP) {
        if (pause_ok() && swap()) {
            take();
            D.swaps++;
            soma_snd_menu(SND_SWAP);
        } else {
            D.refused++;
        }
        return;
    }
#else
    (void)held;
#endif
    D.maps++;
    soma_select_pause();
}

/* amenu.c, his soul page's slot column: LEFT or RIGHT. 1 when the sets were swapped (the page then redraws; his
 * menu's close takes the change as it takes any other: amenu.c commit). */
u32 soma_dg_menu_swap(void)
{
#ifndef SOMA_MUT_DG_NO_PAGE
    if (swap()) {
        D.pages++;
        return 1;
    }
#endif
    return 0;
}

/* Round 5 (the lead, 2026-11-20: "doppelganger should be switchable from the equip menu as well as the soul menu";
 * m10-doppelganger.md 10): amenu.c, his EQUIP page's slot column, LEFT or RIGHT. As soma_dg_menu_swap. */
u32 soma_dg_equip_swap(void)
{
#ifndef SOMA_MUT_DG_NO_EQUIP
    if (swap()) {
        D.equips++;
        return 1;
    }
#endif
    return 0;
}
