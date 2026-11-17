/* pickups.c - the station's tank spots give Soma his things (docs/design/m8-soma-pickups.md; lane P of
 * docs/design/m8-orchestration.md). Built only into images with build_combined.py --soma-pickups (SOMA_PICKUPS), which
 * needs a MARS base: the station's tanks are MARS's own item code there (ref/mars-fusion-asm, read 2026-11-17).
 *
 * MARS's tank touch (randomizer/tank-majors.s, the area at MARS address 0x0806C3CE) reads the room tank's minor-location
 * index and calls ObtainMinorLocation (MARS address 0x08083BD8, nonlinear/common.s), which stores the location's
 * jingle, gives Samus the location's upgrade (ObtainUpgrade: gEquipment 0x03001310, PermanentUpgrades 0x0300003B) and
 * sets the message (LastAbility 0x0300001B); then the time stop and the message box follow, and when the box closes
 * FinishCollectingTank sets the spot's collected bit (SetTankAsCollected, MARS's TanksCollected bit array), so the
 * spot is gone for both heroes. Patch soma-pk-tank replaces that call (and the two instructions after it) with
 * soma_pk_tank_entry:
 *   - Samus the hero, or a spot the seed does not name, or his record not valid at the arrival: MARS's own call, as
 *     before (src/soma/life.c's rule then still puts what he took in her record);
 *   - Soma the hero: MARS's own call for the jingle and the message box, with her gEquipment and PermanentUpgrades
 *     put back as they were before it (nothing added to her kit); the seed's things into his record (Aria's player
 *     block, as Aria's own room pickup adds them: cvaos sub_080441F8, read: a count under 9 goes up by one; a soul's
 *     owned nibble likewise, an ability soul also switched on, as sub_08032ADC(soul, 1) there); his record committed
 *     to the kernel at once (hero.c soma_hero_rec_commit, so an exit's store, which reads the record back from the
 *     kernel first, keeps it); his abilities worked out again; and the message box's text replaced by his things'
 *     names (Aria's own, from Aria's string table in the image, in Fusion's character codes).
 * Patch soma-pk-message enters MARS's RenderMessage (MARS address 0x08079654, nonlinear/messages.s; r0 the line, r1
 * the address of the text pointer) through soma_pk_render_entry: while his message is pending, the text pointer is
 * his text; the second line's call ends it.
 *
 * RAM (lane P's reserve, m8-orchestration.md 3): struct Pk at IWRAM 0x03006400-0x0300647F. */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned u32;

#ifdef SOMA_PICKUPS

struct Pk {                 /* at 0x03006400 */
    u8 pending;             /* +00 1 = the next message box's text is his (soma_pk_render) */
    u8 given;               /* +01 spots taken as Soma */
    u8 lastIdx;             /* +02 the last one's MARS minor-location index */
    u8 lastN;               /* +03 how many things it gave */
    u8 renders;             /* +04 message lines replaced */
    u8 fallbacks;           /* +05 spots taken while he played that gave MARS's own item */
    u8 marsIdx;             /* +06 the index MARS's slot lookup gave at the last touch (either hero) */
    u8 spotIdx;             /* +07 the index of the block touched (spot_index), what was used */
    u8 majors;              /* +08 P2: ability or event spots taken as Soma */
    u8 lastMajor;           /* +09 the last one's MARS major-location number */
    u8 majorCalls;          /* +0A P2: MARS's ObtainMajorLocation calls seen (either hero) */
    u8 majorFallbacks;      /* +0B P2: major spots taken while he played that gave MARS's own */
    u8 pad[4];              /* +0C */
    u16 text[56];           /* +10 his message: indent, line 1, 0xFE00, indent, line 2, 0xFF00 */
};
#define PK (*(volatile struct Pk *)0x03006400)
#define LINE_MAX 26                                  /* characters a line (the box holds about 28 of Fusion's) */

#define SOMA_ON       (*(volatile u8 *)0x03006000)
#define SH_RECVALID   (*(volatile u8 *)0x03006122)   /* hero.c SomaHero +2 */
#define REC           ((volatile u8 *)0x0203E800)    /* hero.c: his record; Aria's player block from +0x10 */
#define EQUIP         ((volatile u8 *)0x03001310)    /* MARS SamusUpgrades (mf gEquipment), 16 bytes */
#define PERM          ((volatile u8 *)0x0300003B)    /* MARS PermanentUpgrades, 4 bytes */
#define MINORS        (*(const u8 *const *)0x087FF004) /* MARS MinorLocationsPointer (main.s ReservedPatcherAddrs) */
#define CUR_AREA      (*(volatile u8 *)0x0300002C)   /* MARS CurrArea (mf gCurrentArea) */
#define CUR_ROOM      (*(volatile u8 *)0x0300002D)   /* MARS CurrRoom */
#define LAST_TANK     ((volatile u8 *)0x03004FA4)    /* MARS LastTankCollected: u16 clip value, u8 x, u8 y */
#define RELOAD_WGFX   (*(volatile u8 *)0x03005731)   /* MARS ReloadWeaponGfxFlag (ObtainUpgrade sets it for a major) */
#define MAJOR_COUNT   24                             /* MARS's MajorLocation enum, 0 .. AuxiliaryPower 0x17 */

extern const u32 soma_pk_count;                      /* generated (tools/soma_pickups.py asm) */
extern const u8 soma_pk_minor[];                     /* by minor-location index: first thing, count */
extern const u8 soma_pk_major[];                     /* P2: by MARS major-location number: first thing, count */
extern const u8 soma_pk_things[];                    /* kind, index */
extern const u32 soma_aria_strings[];                /* Aria's English string table (symbols.txt) */
extern void soma_mars_obtain_minor(u32 idx);         /* MARS ObtainMinorLocation */
extern u32 soma_pk_major_orig(u32 idx);              /* P2: MARS ObtainMajorLocation as it was; its message */
extern void soma_hero_rec_commit(void);              /* hero.c */
extern void soma_hero_abilities(void);               /* hero.c */

/* By kind (1 item, 2 weapon, 3 armour or accessory, 4 red, 5 blue, 6 yellow, 7 ability soul): the player block's
 * offset of its counts or owned nibbles, the second group of the souls' nibbles (cvaos ewram.h: redSoulInventory[2]
 * and the like; 0 none), Aria's first name string, and the word for its kind. */
static const u16 OWN[8] = {0, 0x38, 0x58, 0x93, 0xC0, 0xF8, 0x112, 0x136};
static const u16 OWN2[8] = {0, 0, 0, 0, 0xDC, 0x105, 0x124, 0};
static const u16 NAME[8] = {0, 0x5B, 0x7B, 0xB6, 0xE3, 0x11A, 0x133, 0x156};
static const char *const WORD[8] = {"", "Item", "Weapon", "Armor", "Red soul", "Blue soul", "Yellow soul",
                                    "Ability soul"};
#define R_ABIL_ON (0x10 + 0x13A)

static u32 nib(u32 off, u32 i) { return (REC[off + i / 2] >> (i & 1 ? 4 : 0)) & 0x0F; }

static void give(u32 kind, u32 i)
{
    if (kind < 4) {
        volatile u8 *c = REC + 0x10 + OWN[kind] + i;
        if (*c < 9)
            (*c)++;
        return;
    }
    if (nib(0x10 + OWN[kind], i) + (OWN2[kind] ? nib(0x10 + OWN2[kind], i) : 0) < 9) {
        volatile u8 *b = REC + 0x10 + OWN[kind] + i / 2;
        *b = (u8)(*b + (i & 1 ? 0x10 : 0x01));
    }
    if (kind == 7)
        REC[R_ABIL_ON + (i >> 3)] |= (u8)(1u << (i & 7));
}

/* Fusion's character codes (VERIFIED: "Missile Tank", "Energy Tank" and "acquired." found so encoded in vanilla
 * Fusion's ROM): space to '?' + 0x20, capitals + 0x40, small letters + 0x60; nothing else is written. */
static u32 put(u32 n, u32 c)
{
    if (c >= 0x20 && c < 0x40)
        c += 0x20;
    else if (c >= 'A' && c <= 'Z')
        c += 0x40;
    else if (c >= 'a' && c <= 'z')
        c += 0x60;
    else
        return n;
    PK.text[n] = (u16)c;
    return n + 1;
}

/* Length of one of Aria's strings (01 00, its characters, then 06 0A or 0A), its characters at *s. */
static u32 aria_name(u32 id, const u8 **s)
{
    const u8 *p = (const u8 *)soma_aria_strings[id];
    u32 n = 0;
    if (p[0] == 1)
        p += 2;
    *s = p;
    while (p[n] >= 0x20 && p[n] < 0x7F && n < 40)
        n++;
    return n;
}

static void message(const u8 *t, u32 count)
{
    u32 n = 0, line = 0, col = 0, k, j, len;
    const u8 *s;

    PK.text[n++] = 0x8008;                           /* MARS's [INDENT]-like gap: 8 px */
    for (k = 0; k < count; k++) {
        len = aria_name(NAME[t[2 * k]] + t[2 * k + 1], &s);
        if (col && col + 2 + len > LINE_MAX) {
            if (line)
                break;
            PK.text[n++] = 0xFE00;
            PK.text[n++] = 0x8008;
            line = 1;
            col = 0;
        } else if (col) {
            n = put(n, ',');
            n = put(n, ' ');
            col += 2;
        }
        for (j = 0; j < len && col < LINE_MAX; j++, col++)
            n = put(n, s[j]);
    }
    if (!line) {                                     /* one thing: its kind on the second line */
        PK.text[n++] = 0xFE00;
        PK.text[n++] = 0x8008;
        for (s = (const u8 *)WORD[count == 1 ? t[0] : 0]; *s; s++)
            n = put(n, *s);
    }
    PK.text[n] = 0xFF00;
}

/* The minor-location index of the tank block just touched: MARS's own GetItemIndex (optimization/item-check.s, the
 * search SetTankAsCollected makes when the box closes) by the area, the room and the block LastTankCollected holds,
 * over MARS's MinorLocations (16 bytes each: area, room, index in the room, x, y, ...). MARS's touch takes the index
 * from the room's tank slot that the block's clip value names (tank-majors.s: 0x24, 0x25, 0x26 and the hidden
 * ones are slots 2, 1, 3); MARS's patcher rewrites every tank's clip value to its slot's (mars_patcher
 * item_patcher.py TANK_CLIP), but the bare MARS base keeps vanilla's, which name the vanilla kind of tank, so there
 * a room's tank gives another slot's index (0xFF for an empty slot: measured, Sector 4 room 23's Power Bomb Tank,
 * clip 0x26, slot 3 empty). The block's own index is right on every MARS base. `idx` (MARS's) when none matches. */
static u32 spot_index(u32 idx)
{
    const u8 *m = MINORS;
    u32 i;

    for (i = 0; i < soma_pk_count; i++, m += 16)
        if (m[0] == CUR_AREA && m[1] == CUR_ROOM && m[3] == LAST_TANK[2] && m[4] == LAST_TANK[3])
            return i;
    return idx;
}

/* The things into his record, committed to the kernel; his abilities again if an ability soul came; his message. */
static void give_all(const u8 *t, u32 n)
{
    u32 i, abil = 0;

    for (i = 0; i < n; i++) {
        give(t[2 * i], t[2 * i + 1]);
        abil |= t[2 * i] == 7;
    }
    soma_hero_rec_commit();
    if (abil)
        soma_hero_abilities();
    message(t, n);
    PK.pending = 1;
}

/* From soma_pk_tank_entry, in place of MARS's ObtainMinorLocation(idx), for either hero. */
void soma_pk_obtain(u32 idx)
{
    u8 e[16], p[4];
    u32 i, n;

    PK.marsIdx = (u8)idx;
#ifndef SOMA_MUT_PK_SLOT                /* the soma-pickups check's breakage: MARS's slot index, as before */
    idx = spot_index(idx);
#endif
    PK.spotIdx = (u8)idx;
    n = idx < soma_pk_count ? soma_pk_minor[2 * idx + 1] : 0;
#ifdef SOMA_MUT_PK_SAMUS                /* the soma-pickups check's breakage: his spot gives MARS's item, as before */
    n = 0;
#endif
    if (!SOMA_ON || !SH_RECVALID || !n) {
        if (SOMA_ON)
            PK.fallbacks++;
        soma_mars_obtain_minor(idx);
        return;
    }
    for (i = 0; i < 16; i++)
        e[i] = EQUIP[i];
    for (i = 0; i < 4; i++)
        p[i] = PERM[i];
    soma_mars_obtain_minor(idx);                     /* the jingle and the message box's message */
    for (i = 0; i < 16; i++)
        EQUIP[i] = e[i];
    for (i = 0; i < 4; i++)
        PERM[i] = p[i];
    give_all(soma_pk_things + 2 * soma_pk_minor[2 * idx], n);
    PK.given++;
    PK.lastIdx = (u8)idx;
    PK.lastN = (u8)n;
}

/* P2 (m8-soma-pickups.md 10). From soma_pk_major_entry, in place of MARS's ObtainMajorLocation(idx) (MARS address
 * 0x08083BAC, nonlinear/common.s), for either hero: the data rooms' downloads (data-rooms.s
 * CheckOrDownloadDataUpgrade), the bosses' Core-X when absorbed (bosses.s, in CoreXAbility_WaitingAtTarget and
 * BeamCoreX_FloatingAtTarget), the story's consoles (story-flags.s: the Boiler, the auxiliary power, the animals) and
 * the security rooms (security-unlock.s). Returns MARS's message number, as ObtainMajorLocation does (the consoles
 * use it). MARS's own call always runs: it sets the spot's MajorLocations bit (the rooms' states, the music and the
 * data room's "already downloaded" read it), its jingle and its message; while Soma is the hero and the seed names the
 * spot, what it gave Samus (SamusUpgrades, PermanentUpgrades, ReloadWeaponGfxFlag) is put back and the seed's things
 * go into his record, as at a tank. A security level is no seed row: it stays MARS's, for either hero. */
u32 soma_pk_major_obtain(u32 idx)
{
    u8 e[16], p[4], w;
    u32 i, n, msg;

    PK.majorCalls++;
    n = idx < MAJOR_COUNT ? soma_pk_major[2 * idx + 1] : 0;
#ifdef SOMA_MUT_PK_MAJOR                /* the soma-pickups-major check's breakage: MARS's item, as before P2 */
    n = 0;
#endif
    if (!SOMA_ON || !SH_RECVALID || !n) {
        if (SOMA_ON && n)
            PK.majorFallbacks++;
        return soma_pk_major_orig(idx);
    }
    for (i = 0; i < 16; i++)
        e[i] = EQUIP[i];
    for (i = 0; i < 4; i++)
        p[i] = PERM[i];
    w = RELOAD_WGFX;
    msg = soma_pk_major_orig(idx);                   /* the bit, the jingle and the message */
    for (i = 0; i < 16; i++)
        EQUIP[i] = e[i];
    for (i = 0; i < 4; i++)
        PERM[i] = p[i];
    RELOAD_WGFX = w;
    give_all(soma_pk_things + 2 * soma_pk_major[2 * idx], n);
    PK.majors++;
    PK.lastMajor = (u8)idx;
    PK.lastN = (u8)n;
    return msg;
}

/* From soma_pk_render_entry: MARS's RenderMessage(line, &text) is about to draw a line. */
void soma_pk_render(u32 line, const u16 **pp)
{
    if (!PK.pending)
        return;
    *pp = (const u16 *)&PK.text[0];
    PK.renders++;
    if (line >= 2)
        PK.pending = 0;
}

/* Patch soma-pk-tank (MARS address 0x0806C3D8: `bl ObtainMinorLocation; ldr r1, =TimeStopTimer; b 0x0806C400`), r0 the
 * minor-location index, r1 free (it is loaded next). lr is not live there (MARS's own bl clobbers it). */
__attribute__((naked)) void soma_pk_tank_entry(void)
{
    __asm__ volatile(
        "ldr r1, =soma_pk_obtain\n"
        "bl 9f\n"
        "ldr r1, =0x03001348\n"                      /* MARS TimeStopTimer, as the displaced ldr */
        "ldr r2, =soma_pk_tank_resume\n"
        "bx r2\n"
        "9: bx r1\n"
        ".ltorg\n");
}

/* Patch soma-pk-message (MARS address 0x08079654, RenderMessage's first eight bytes: push {r4-r7, lr}; sub sp, #4;
 * adds r6, r1, #0; cmp r0, #1), r3 free at the entry. */
__attribute__((naked)) void soma_pk_render_entry(void)
{
    __asm__ volatile(
        "push {r0, r1, lr}\n"
        "ldr r3, =soma_pk_render\n"
        "bl 9f\n"
        "pop {r0, r1}\n"
        "pop {r3}\n"
        "mov lr, r3\n"
        "push {r4, r5, r6, r7, lr}\n"
        "sub sp, #4\n"
        "add r6, r1, #0\n"                         /* adds r6, r1, #0 in divided syntax */

        "cmp r0, #1\n"
        "ldr r3, =soma_pk_render_resume\n"
        "bx r3\n"
        "9: bx r3\n"
        ".ltorg\n");
}

/* Patch soma-pk-major (MARS address 0x08083BAC, ObtainMajorLocation's first eight bytes: ldr r3, =MiscProgress;
 * movs r2, #1; lsls r2, r0; ldr r1, [r3, #8]), r0 the number, r3 free (it is loaded there). A jump from MARS's
 * callers' bl: lr is theirs, and soma_pk_major_obtain's return value goes back to them in r0. */
__attribute__((naked)) void soma_pk_major_entry(void)
{
    __asm__ volatile(
        "push {lr}\n"
        "ldr r3, =soma_pk_major_obtain\n"
        "bl 9f\n"
        "pop {r3}\n"
        "bx r3\n"
        "9: bx r3\n"
        ".ltorg\n");
}

/* MARS's ObtainMajorLocation as it was: its first eight bytes re-done (MiscProgress at 0x030006AC, MARS's
 * inc/structs.inc), then on at 0x08083BB4; it ends in ObtainUpgrade's pop {r4-r5, pc}, back to our caller. */
__attribute__((naked)) u32 soma_pk_major_orig(u32 idx)
{
    __asm__ volatile(
        "ldr r3, =0x030006AC\n"
        "mov r2, #1\n"
        "lsl r2, r0\n"
        "ldr r1, [r3, #8]\n"
        "push {r0}\n"                                /* r0-r3 are all live at the resume: through ip */
        "ldr r0, =soma_pk_major_resume\n"
        "mov ip, r0\n"
        "pop {r0}\n"
        "bx ip\n"
        ".ltorg\n");
}

#endif
