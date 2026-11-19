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
    u8 adds;                /* +0C P3: tanks written into a loaded room (soma_pk_room_tanks) */
    u8 addRoom;             /* +0D P3: the room of the last one */
    u8 pad[2];              /* +0E */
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
#define NONGAMEPLAY   (*(volatile u8 *)0x03000B84)   /* MARS NonGameplayFlag (RemoveCollectedTanks' first test) */
#define LAYERS        ((volatile u32 *)0x03000084)  /* MARS LevelLayers: per layer u16 *data, u16 stride, u16 rows */
#define MAJOR_COUNT   24                             /* MARS's MajorLocation enum, 0 .. AuxiliaryPower 0x17 */

extern const u32 soma_pk_count;                      /* generated (tools/soma_pickups.py asm) */
extern const u8 soma_pk_minor[];                     /* by minor-location index: first thing, count */
extern const u8 soma_pk_major[];                     /* P2: by MARS major-location number: first thing, count */
extern const u8 soma_pk_things[];                    /* kind, index */
extern const u32 soma_pk_add_count;                  /* P3: tanks the base's room data lacks (generated) */
extern const u8 soma_pk_adds[];                      /* 8 bytes each: area, room, x, y, u16 clip, u16 BG1 */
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

#ifdef SOMA_MUT_PK_FOUR                 /* the soma-pickups-playtest check's breakage: names cut, no count (P2) */
#define MUT_FOUR 1
#else
#define MUT_FOUR 0
#endif

static void message(const u8 *t, u32 count)
{
    u32 n = 0, line = 0, col = 0, k, j, len;
    const u8 *s;

    PK.text[n++] = 0x8008;                           /* MARS's [INDENT]-like gap: 8 px */
    for (k = 0; k < count; k++) {
        len = aria_name(NAME[t[2 * k]] + t[2 * k + 1], &s);
        /* P3: on the second line, room for " +N" is kept while more names follow (m8-soma-pickups.md 12.3) */
        if (col && col + 2 + len + (line && k + 1 < count && !MUT_FOUR ? 3 : 0) > LINE_MAX) {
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
    if (k < count && !MUT_FOUR) {                    /* P3: the names that did not fit, counted: " +N" */
        n = put(n, ' ');
        n = put(n, '+');
        n = put(n, '0' + (count - k));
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

/* P3 (m8-soma-pickups.md 12). From soma_pk_room_entry, at the start of MARS's RemoveCollectedTanks (MARS address
 * 0x0806CE40, optimization/item-check.s; mf BgClipRemoveCollectedTanks), which the room load calls once the room's
 * clipdata and BG1 are decompressed (mf room.c RoomLoad: RoomLoadBackgrounds, then
 * RoomRemoveNeverReformBlocksAndCollectedTanks) and before they are drawn. A tank spot the seed names but the base's
 * room data lacks (MARS's per-seed patcher writes each location's tank into its room; the bare MARS base never ran it:
 * the Quarantine Bay, Main Deck room 71) gets it here, in the loaded copy only, as that patcher would have written it
 * (the generator's clip and BG1 values: its room slot's). Only over air, so a room already holding it is unchanged.
 * Then MARS's own function runs as always: it removes the tank if its collected bit is set (for either hero) and loads
 * the tank's graphics otherwise. */
void soma_pk_room_tanks(void)
{
    const u8 *a = soma_pk_adds;
    u32 i, off;
    volatile u16 *clip, *bg1;

    if (NONGAMEPLAY)
        return;
#ifdef SOMA_MUT_PK_ROOM                 /* the soma-quarantine-bay check's breakage: the bare base's room, as before */
    return;
#endif
    for (i = 0; i < soma_pk_add_count; i++, a += 8) {
        if (a[0] != CUR_AREA || a[1] != CUR_ROOM)
            continue;
        clip = (volatile u16 *)LAYERS[6];                       /* LevelLayers_Clipdata (+0x18): data, stride */
        bg1 = (volatile u16 *)LAYERS[2];                        /* LevelLayers_Bg1 (+0x08) */
        off = a[3] * (LAYERS[7] & 0xFFFF) + a[2];
        if (clip[off] != 0)
            continue;
        clip[off] = (u16)(a[4] | a[5] << 8);
        bg1[a[3] * (LAYERS[3] & 0xFFFF) + a[2]] = (u16)(a[6] | a[7] << 8);
        PK.adds++;
        PK.addRoom = a[1];
    }
}

/* P6 (m8-soma-pickups.md 15): while Soma is the hero, a tank spot the seed names shows Aria's own picture of what it
 * gives, in place of MARS's tank: Aria's icon for an item, weapon, armour or accessory (from Aria's own icon sheets in
 * the image, as cvaos sub_0801232C cuts them), or the upper half of Aria's soul canister for souls (made at build time,
 * soma_pk_canisters). Fusion's tank logic is untouched: the spot is still MARS's BG1 tank of its room slot k, whose
 * tiles 0x50 + 4k (VRAM 0x06004A00 + 0x80 k) MARS fills from its own item graphics every 5 frames
 * (UpdateTankAnimation, randomizer/tank-majors.s); only what those tiles hold and which palette row they are drawn in
 * change. The row is the tileset's spare one that MARS's alternate metatiles 0x53 + k name (MARS loads its second
 * item palette there): it is given Aria's OBJ row 6, which every Aria icon names and the canister pictures are mapped
 * to, and the visible tank's BG1 block is switched to that metatile as MARS's LoadTankGfx switches its own alternate
 * items; a hidden one is drawn so when revealed, because the slot's sprite is set to one MARS gives that palette
 * (RevealTank reads it). Samus the hero (or a spot no seed row names): MARS's tank, as before. Set up at the room's
 * load (soma_pk_room_pictures, after MARS's RemoveCollectedTanks); kept by the animation step (soma_pk_anim), which
 * draws the slot itself instead of MARS's DMA and writes the row again (into the palette RAM in play, into Fusion's
 * gBackgroundPalette2 while a fade owns it, as Fusion's AnimatedPaletteUpdate does).
 * RAM: lane P's round-3 reserve, struct Px at IWRAM 0x03006660-0x0300669F (m8-orchestration.md 9). */
struct Px {                 /* at 0x03006660 */
    u8 slots;               /* +00 bit k: room slot k shows his picture (set at the room's load) */
    u8 pic[3];              /* +01 each slot's picture code (soma_pk_pic) */
    u8 row;                 /* +04 the spare BG row (MARS's alternate metatiles' row) */
    u8 rooms;               /* +05 rooms set up with a picture */
    u8 switched;            /* +06 visible tanks switched to the alternate metatile */
    u8 skipped;             /* +07 slots with a picture whose tileset lacks the alternate metatile (none expected) */
    u16 draws;              /* +08 slots drawn by the animation step */
    u16 palWrites;          /* +0A rows written */
};
#define PX (*(volatile struct Px *)0x03006660)
#define ROOM_TANKS    ((volatile u8 *)0x030053DC)    /* MARS RoomTanks: 3 x {delay, frame, location index, sprite} */
#define TILEMAP       (*(const u16 *const volatile *)0x03004DDC) /* MARS TilemapAndClipdataPtrs +0: metatiles */
#define SUBMODE1      (*(volatile u16 *)0x03000BE0)  /* MARS SubGameMode1 (mf gSubGameMode1) */
#define PALRAM        ((volatile u16 *)0x05000000)
#define BG_PAL2       ((volatile u16 *)0x02035400)   /* mf gBackgroundPalette2: the palette a fade works towards */
#define TANK_VRAM     0x06004A00u                    /* MARS's tank tiles: slot k at + 0x80 k */
#define ALT_META      0x53                           /* MARS's alternate tank metatiles 0x53 + k */
#define SPRITE_ALT    1                              /* MARS UpgradeSprite_SecurityLevel0: TankPalettes 1 */
#define PIC_CANISTER  0xF0

extern const u8 soma_pk_pic[];                       /* P6, generated: by minor-location index, the picture */
extern const u8 soma_pk_canisters[];                 /* P6, generated: four 0x80-byte pictures */
extern const u8 soma_pk_aria_icons0[], soma_pk_aria_icons1[], soma_pk_aria_icons2[];   /* Aria's icon sheets */
extern const u16 soma_pk_aria_row6[];                /* Aria's OBJ row 6, the icons' colours */

static void copy32(volatile u32 *d, const u32 *s, u32 n)
{
    while (n--)
        *d++ = *s++;
}

static void draw_slot(u32 k)
{
    u32 code = PX.pic[k], q;
    volatile u32 *d = (volatile u32 *)(TANK_VRAM + 0x80 * k);
    const u8 *s;

    if (code >= PIC_CANISTER) {
        copy32(d, (const u32 *)(soma_pk_canisters + 0x80 * (code - PIC_CANISTER)), 32);
        return;
    }
    q = code - 1;
    s = (q >> 6) == 0 ? soma_pk_aria_icons0 : (q >> 6) == 1 ? soma_pk_aria_icons1 : soma_pk_aria_icons2;
    q &= 63;
    s += 4 + ((q >> 3) << 10) + ((q & 7) << 6);      /* cvaos sub_0801232C: after the sheet's 4-byte header */
    copy32(d, (const u32 *)s, 16);                   /* top left, top right */
    copy32(d + 16, (const u32 *)(s + 0x200), 16);    /* bottom left, bottom right */
}

static void put_row(u32 both)
{
    u32 i, row = PX.row;

    for (i = 1; i < 16; i++) {
        if (both || SUBMODE1 == 2)
            PALRAM[16 * row + i] = soma_pk_aria_row6[i];
        if (both || SUBMODE1 != 2)
            BG_PAL2[16 * row + i] = soma_pk_aria_row6[i];
    }
    PX.palWrites++;
}

/* After MARS's RemoveCollectedTanks (soma_pk_room_entry): RoomTanks holds each uncollected tank's minor-location index
 * by its room slot (LoadTankGfx), the room's BG1 is decompressed and not yet drawn, its palette loaded. */
void soma_pk_room_pictures(void)
{
    const u16 *tm = TILEMAP;
    const u8 *m;
    volatile u16 *bg1;
    u32 k, idx, code, off;

    if (NONGAMEPLAY)                                 /* MARS's function did nothing: neither do we */
        return;
    PX.slots = 0;
    for (k = 0; k < 3; k++)
        PX.pic[k] = 0;
#ifdef SOMA_MUT_PK_PIC                  /* the soma-pickup-pictures check's breakage: MARS's tanks, as before P6 */
    return;
#endif
    if (!SOMA_ON || !SH_RECVALID)
        return;
    for (k = 0; k < 3; k++) {
        idx = ROOM_TANKS[4 * k + 2];
        code = idx < soma_pk_count ? soma_pk_pic[idx] : 0;
        if (!code)
            continue;
        if ((tm[4 * (ALT_META + k)] & 0x3FF) != 0x50 + 4 * k) {
            PX.skipped++;
            continue;
        }
        PX.pic[k] = (u8)code;
        PX.slots |= (u8)(1u << k);
        PX.row = (u8)(tm[4 * (ALT_META + k)] >> 12);
        ROOM_TANKS[4 * k + 3] = SPRITE_ALT;
        m = MINORS + 16 * idx;
        bg1 = (volatile u16 *)LAYERS[2];
        off = m[4] * (LAYERS[3] & 0xFFFF) + m[3];
        if ((u32)(bg1[off] - 0x40) < 0x10) {         /* a visible tank (MARS's LoadTankGfx's own test) */
            bg1[off] = (u16)(ALT_META + k);
            PX.switched++;
        }
        draw_slot(k);
    }
    if (PX.slots) {
        put_row(1);
        PX.rooms++;
    }
}

/* From soma_pk_anim_entry, in MARS's UpdateTankAnimation at the step that would copy slot k's next frame: 1 when the
 * slot is his (drawn here, MARS's copy skipped), 0 for MARS's own. */
u32 soma_pk_anim(u32 k)
{
    if (k > 2 || !(PX.slots & (1u << k)))
        return 0;
    draw_slot(k);
    put_row(0);
    PX.draws++;
    return 1;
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

/* Patch soma-pk-room (MARS address 0x0806CE40, RemoveCollectedTanks's first eight bytes: push {r4-r7, lr};
 * ldr r0, =NonGameplayFlag; ldrb r0, [r0]; cmp r0, #0), a void function: r0-r3 free at the entry. P6: MARS's function
 * is called (its pop {r4-r7, pc} comes back here), then soma_pk_room_pictures. */
__attribute__((naked)) void soma_pk_room_entry(void)
{
    __asm__ volatile(
        "push {lr}\n"
        "ldr r3, =soma_pk_room_tanks\n"
        "bl 9f\n"
        "bl 3f\n"                                   /* MARS's RemoveCollectedTanks, returning here */
        "ldr r3, =soma_pk_room_pictures\n"
        "bl 9f\n"
        "pop {r3}\n"
        "bx r3\n"
        "3: push {r4, r5, r6, r7, lr}\n"
        "ldr r0, =0x03000B84\n"                     /* MARS NonGameplayFlag, as the displaced ldr */
        "ldrb r0, [r0]\n"
        "cmp r0, #0\n"
        "ldr r3, =soma_pk_room_resume\n"
        "bx r3\n"
        "9: bx r3\n"
        ".ltorg\n");
}

/* Patch soma-pk-anim (P6; MARS address 0x08069AD8 in UpdateTankAnimation's loop, eight bytes: ldr r1, =0x06004A00;
 * lsls r0, r3, #7; adds r1, r0; str r1, [r2, #4], the copy's destination; DMA3's source is already set). r1 is free
 * (loaded there), r0 too (computed there); r2 DMA3, r3 the slot, r4 its RoomTanks entry are live. His slot: drawn by
 * soma_pk_anim, MARS's copy skipped (on at 0x08069AE6, the loop's step). MARS's: the displaced instructions, then on
 * at 0x08069AE0 (the copy's start). lr is free: UpdateTankAnimation pushed it. */
__attribute__((naked)) void soma_pk_anim_entry(void)
{
    __asm__ volatile(
        "push {r2, r3}\n"
        "mov r0, r3\n"
        "ldr r1, =soma_pk_anim\n"
        "bl 9f\n"
        "pop {r2, r3}\n"
        "cmp r0, #0\n"
        "bne 1f\n"
        "ldr r1, =0x06004A00\n"
        "lsl r0, r3, #7\n"
        "add r1, r1, r0\n"
        "str r1, [r2, #4]\n"
        "ldr r0, =soma_pk_anim_resume\n"
        "bx r0\n"
        "1: ldr r0, =soma_pk_anim_skip\n"
        "bx r0\n"
        "9: bx r1\n"
        ".ltorg\n");
}

#endif
