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
    u8 page;                /* +0E round 4: bit 7 his box is up (its colour); bits 0-6 0 one page, 1 a second page
                             * waits for A on the first, 2-6 the turn's steps, 7 the second page up, 8 A let go on it */
    u8 first;               /* +0F round 4: the box's things: their first entry in soma_pk_things (by twos) */
    u8 fg[16];              /* +10 m14 (R1 lane F, granted 0x03006410-0x0300641F): struct Fg below */
    u16 text[48];           /* +20 unused since round 4 (his pickups' and the recharge pads' text are in TX) */
};
#define PK (*(volatile struct Pk *)0x03006400)

/* m14, the one item pool (docs/design/m14-foreign-items.md; --one-pool only): struct Pk +0x10, IWRAM
 * 0x03006410-0x0300641F (granted to R1's lane F). Zero at every start of Fusion (its start-up clears IWRAM). */
struct Fg {                 /* at 0x03006410 */
    u8 whose;               /* +0 the box being made or shown: 1 his things taken by Samus, 2 a Samus item taken by
                             * him (her item's name box), 0 neither */
    u8 free1, free2;        /* +1 +2 free since 2026-11-22 (lane D): they held the first thing of a "Soma: " box */
    u8 spots;               /* +3 station spots of his that Samus took (into the foreign record) */
    u8 samusItems;          /* +4 Samus items he took here (MARS's own, with her item's name box) */
    u8 drains;              /* +5 arrivals that gave him what the foreign record held */
    u8 lastUp;              /* +6 the upgrade id of the last box of her item's name */
    u8 renders;             /* +7 lines of those boxes rendered */
    u8 writes;              /* +8 foreign-record writes; bit 7 the kernel's result of the last */
    u8 lastSpot;            /* +9 the last spot Samus took for him: minor index, or 0x80 + major number */
    u8 drained;             /* +A spots the last drain gave him */
    u8 pad[3];
    u8 fusionDrains;        /* +E written by src/fusion/crossing.c fusion_foreign_drain: drains called (diagnostic) */
    u8 fusionRead;          /* +F and the last foreign-record read's result there */
};
#define FG (*(volatile struct Fg *)0x03006410)
#define TX ((volatile u16 *)0x0201AE80)          /* round 4: every box's text, 128 halfwords to 0x0201AF7F (lane P's
                                                   * EWRAM after struct Cb); 0x0201AF80-0x0201AFFF a canary */
#define LINE_MAX 26                                  /* characters a line (the box holds about 28 of Fusion's) */

/* Round 5: a canister struck by his hit (soma_pk_clip), the box's small text (small_line). RAM: IWRAM
 * 0x03006520-0x0300653F, lane P's round-2 reserve after struct Cn (0x03006534-0x0300653F unused). */
struct Ht {                 /* at 0x03006520 */
    u8 cans;                /* +00 bit k: room tank slot k is a canister of his (set at the room's load; in the one
                             * item pool for Samus too, lane D 2026-11-22) */
    u8 pending;             /* +01 slot + 1 of a canister struck: taken at the start of his next update */
    u8 by;                  /* +02 what struck it: 1 his swing's box, 2 a block test of his (3-6 soma_pk_box's;
                             * 7 a shot of Samus's, 8 her body, 9 a Power Bomb's blast: soma_pk_step_her) */
    u8 caa;                 /* +03 that test's action (6 beam, 7 bomb, 8 missile, 9 Power Bomb) */
    u8 takes;               /* +04 canisters taken by a hit */
    u8 refused;             /* +05 touches of a canister refused */
    u8 fromHit;             /* +06 the taking under way is a hit's (cb_start moves it to seqHit) */
    u8 lastBy;              /* +07 what struck the last one taken */
    u16 tests;              /* +08 block tests of his on a standing canister's blocks */
    u16 boxes;              /* +0A frames his swing's box overlapped one */
    u8 lastCaa;             /* +0C the action of the last one taken (0 for the box) */
    u8 seqHit;              /* +0D the sequence running was begun by a hit (cb_start, from fromHit) */
    u8 small;               /* +0E round 5 (the box): 0 Fusion's font; 1 the description small; 2 a canister's names */
    u8 rows;                /* +0F small rows drawn (to 255) */
    u8 lazy;                /* +10 a hit's taking under way: give_all leaves its commit and the box's text (defer) */
    u8 defer;               /* +11 bit 0 the box's text, bit 1 the record's commit, still to do (defer_step) */
    u8 deferFirst;          /* +12 the things' first entry in soma_pk_things (by twos), as PK.first */
    u8 deferN;              /* +13 how many */
    u8 deferAt;             /* +14 Fusion's frame counter at the last step: one step a frame */
    u8 pad2[11];
};
#define HT (*(volatile struct Ht *)0x03006520)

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
extern void sc_galamoth(void);                       /* combat.c: Galamoth's flag from his record */

/* By kind (1 item, 2 weapon, 3 armour or accessory, 4 red, 5 blue, 6 yellow, 7 ability soul): the player block's
 * offset of its counts or owned nibbles, the second group of the souls' nibbles (cvaos ewram.h: redSoulInventory[2]
 * and the like; 0 none), Aria's first name string, and the word for its kind. */
static const u16 OWN[8] = {0, 0x38, 0x58, 0x93, 0xC0, 0xF8, 0x112, 0x136};
static const u16 OWN2[8] = {0, 0, 0, 0, 0xDC, 0x105, 0x124, 0};
static const u16 NAME[8] = {0, 0x5B, 0x7B, 0xB6, 0xE3, 0x11A, 0x133, 0x156};
#define R_ABIL_ON (0x10 + 0x13A)

static u32 nib(u32 off, u32 i) { return (REC[off + i / 2] >> (i & 1 ? 4 : 0)) & 0x0F; }

static void give(u32 kind, u32 i)
{
    if (kind == 8) {
        /* lane C, round 6 (charge.c, m13-charged-swing.md): the seed's "special" things, 0 the charged swing (B1: the
         * Charge Core-X's spot), a bit of his record's status byte +8 */
        extern void soma_chg_give(u32 i);
        soma_chg_give(i);
        return;
    }
    if (kind < 4) {
        volatile u8 *c = REC + 0x10 + OWN[kind] + i;
        if (*c < 9)
            (*c)++;
        return;
    }
    if (kind == 5 && i)
        i--;                    /* m9: a blue soul's nibble is its byte - 1, as Aria's (m9-soma-menu.md 4) */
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
    TX[n] = (u16)c;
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

/* Round 4 (m8-soma-pickups.md 23; the lead, 2026-11-18: "Add the text descriptions from Aria to the pickups, and
 * center the text in the boxes", "make the color of the text boxes match the color of the souls picked up ... remove
 * the 'blue soul' description and do that instead"; 2026-11-19: "add aria soul descriptions and box colors"). The box's
 * text, in TX (lane P's EWRAM after struct Cb), each line centred in MARS's 224 px (its patcher's MAX_LINE_WIDTH: 28
 * tiles a line) by Fusion's own glyph widths (TextGetCharacterWidth) and MARS's 0x80nn tag (nn px on), as MARS's patcher
 * centres its messages:
 *   - one thing: its name, then Aria's description of it (texts.c's override first) wrapped to the box's width from
 *     the second line on, two lines a page on the next pages, which A turns (soma_pk_banner_frame), in the same box;
 *   - several (a canister): their names over both lines, about even (the first line takes a name while its middle
 *     falls within the first half of their whole width; when that leaves a name out, the first line as full as it
 *     goes), as many as fit, the rest counted (" +N").
 * The kind word ("Blue soul", "Weapon") is gone: a soul's box takes its kind's colour instead (soma_pk_banner_frame). */
#define TX_MAX        124                            /* TX[126] the row whose colour 15 we changed, TX[127] its colour */
#define BOX_W         224
#define TXT_MAX       96
extern u32 soma_pk_char_width(u32 code);             /* Fusion's TextGetCharacterWidth (0x08079118) */
extern const u8 *soma_text_override(u32 id);         /* texts.c */
static const u16 DESC[8] = {0, 0x15C, 0x17C, 0x1B7, 0x1E4, 0x21B, 0x234, 0x257};   /* + index (cvaos sub_08047330:
                                                      * a soul's byte less one on its kind's base; the menu's ids) */

static u32 fcode(u32 c)                              /* Fusion's character code of an ASCII one, 0 none */
{
    if (c == '\n')                                  /* an Aria line break inside a line: a space */
        c = ' ';
    if (c >= 0x20 && c < 0x40)
        return c + 0x20;
    if (c >= 'A' && c <= 'Z')
        return c + 0x40;
    if (c >= 'a' && c <= 'z')
        return c + 0x60;
    return 0;
}

static u32 width(const u8 *s, u32 n)
{
    u32 w = 0, i, c;
    for (i = 0; i < n; i++)
        if ((c = fcode(s[i])) != 0)
            w += soma_pk_char_width(c);
    return w;
}

/* One line into TX at n, centred: returns the next place. */
static u32 emit(u32 n, const u8 *s, u32 len)
{
    u32 w = width(s, len), i;
    TX[n++] = (u16)(0x8000 | (w < BOX_W ? (BOX_W - w) / 2 : 0));
    for (i = 0; i < len && n < TX_MAX; i++) {
        u32 c = fcode(s[i]);
        if (c)
            TX[n++] = (u16)c;
    }
    return n;
}

static u32 append(u8 *d, u32 n, const u8 *s, u32 len)
{
    u32 i;
    for (i = 0; i < len && n < TXT_MAX; i++)
        d[n++] = s[i];
    return n;
}

/* A thing's text as plain ASCII: its name, or its description (Aria's control codes as the station's keys: the
 * actions' buttons B, A, L, R, as Aria sets them by default and the station uses; 0x0F, 0x10 Aria's up and down;
 * Aria's line breaks kept as '\n'). */
static u32 thing_text(u8 *d, u32 kind, u32 i, u32 desc)
{
    const u8 *p;
    u32 n = 0, c, id;
    if (kind == 8) {
        /* lane C, round 6: the station's own things (Aria has no name for them); the same words as the generator's
         * (tools/soma_pickups.py SPECIAL). 0 the charged swing. */
        /* lane D, 2026-11-22 (the lead: the charged attack's box says it works only on the station) */
        static const char NM[] = "Charged Swing",
                          DS[] = "Hold B to charge; let go to strike as a charged beam. Works only on the station";
        (void)i;
        return desc ? append(d, 0, (const u8 *)DS, sizeof DS - 1) : append(d, 0, (const u8 *)NM, sizeof NM - 1);
    }
    if (!desc) {
        /* (m14's "Soma: " before a thing of his that Samus took is gone: the lead, 2026-11-22, "Every item and pickup
         * is pretty explicitly Samus or Soma's") */
        n = aria_name(NAME[kind] + i, &p);
        return append(d, 0, p, n);
    }
    id = DESC[kind] + i;
    if (!(p = soma_text_override(id))) {
        p = (const u8 *)soma_aria_strings[id];
        if (p[0] == 1)
            p += 2;
    }
    for (; (c = *p) != 0x0A && c && n < TXT_MAX; p++) {
        if (c == 0x06 || c == ' ') {
            if (n && d[n - 1] == ' ' && c == 0x06)
                d[n - 1] = '\n';
            else if (n && d[n - 1] != ' ' && d[n - 1] != '\n')
                d[n++] = c == 0x06 ? '\n' : ' ';
        } else if (c >= 0x0B && c <= 0x0E) {
            d[n++] = (u8)"BALR"[c - 0x0B];
        } else if (c == 0x0F) {
            n = append(d, n, (const u8 *)"Up", 2);
        } else if (c == 0x10) {
            n = append(d, n, (const u8 *)"Down", 4);
        } else if (c >= 0x20 && c < 0x7F) {
            d[n++] = (u8)c;
        }
    }
    while (n && (d[n - 1] == ' ' || d[n - 1] == '\n'))
        n--;
    return n;
}

/* The words of s from at that fit in one line: their length. hard: Aria's line breaks ('\n') end a line too (a
 * description wider than one line keeps Aria's lines, wrapped within only where one is wider than the box). */
static u32 fit(const u8 *s, u32 n, u32 at, u32 hard)
{
    u32 end = at, j = at;
    while (j < n) {
        u32 k = j;
        while (k < n && s[k] != ' ' && s[k] != '\n')
            k++;
        if (width(s + at, k - at) > BOX_W)
            break;
        end = k;
        j = k + 1;
        if (hard && k < n && s[k] == '\n' && (at == 0 || s[at - 1] == '\n'))
            break;                                   /* an Aria line that fit whole ends here; a line that goes on
                                                      * from a wrapped one runs into the next */
    }
    if (end == at)                                   /* one word too long for a line: cut */
        while (end < n && width(s + at, end + 1 - at) <= BOX_W)
            end++;
    return end - at;
}

/* `lines` lines of the description from its line `skip` (wrapped to the box's width) into TX from m; TX[125]: bits
 * 0-7 the lines shown, bit 8 more to come. */
static u32 desc_lines(u32 m, u32 skip, u32 lines)
{
    const u8 *t = soma_pk_things + 2 * PK.first;
    u8 d[TXT_MAX];
    u32 n = thing_text(d, t[0], t[1], 1), at = 0, k, len, hard = width(d, n) > BOX_W;
    for (k = 0; k < skip && at < n; k++) {
        at += fit(d, n, at, hard);
        at += at < n;                                /* the space or break between */
    }
    for (k = 0; k < lines; k++) {
        if (k)
            TX[m++] = 0xFE00;
        len = fit(d, n, at, hard);
        m = emit(m, d + at, len);
        at += len + (at + len < n);
    }
    TX[125] = (u16)((skip + lines) | (at < n ? 0x100 : 0));
    return m;
}

/* Round 5 (m8-soma-pickups.md 36; the lead, 2026-11-20: "Can you shrink the text to fit it in one banner or does it
 * have to be two banners sometimes?"): text that Fusion's font would spread over a second page (a description wider
 * than the box's second line) or cut short (a canister's names counted " +N") is drawn instead in Aria's small font
 * (the one his menu draws Aria's lists in: 8 rows a glyph, 1 bit a pixel; symbols soma_am_font_s, soma_am_font_sw),
 * two rows of 8 px in each of the box's 16 px lines, each row centred and word-wrapped to the box's 224 px. Measured
 * (m8-soma-pickups.md 36.1): every description of a soul, item, weapon or armour fits two rows, every canister's
 * names four. The glyphs in the box's own colours: Fusion's glyph body (colour 2, white) with a shadow one pixel right
 * and down (colour 3, the glyph outline's), on its fill (15). The text stays in TX as logical lines (Fusion's codes,
 * so the checks read it as before): small 1, the name on the first line (Fusion's font) and the whole description on
 * the second; small 2, a canister's names over both lines, all of them. MARS's RenderMessage then draws an empty
 * line where the small rows are (soma_pk_render). */
extern const u8 soma_am_font_s[], soma_am_font_sw[];
static const u16 NO_LINE[2] = {0xFE00, 0xFF00};      /* RenderMessage: line 1 stops at once, line 2 starts at the end */
#define SROWS_MAX     4

static u32 sw_char(u32 c)                            /* a character's width in the small font (ASCII) */
{
    return c >= 0x20 && c < 0x7F ? soma_am_font_sw[4 * (c - 0x20) + 1] : 0;
}

static u32 swidth(const u8 *s, u32 n)
{
    u32 w = 0, i;
    for (i = 0; i < n; i++)
        w += sw_char(s[i] == '\n' ? ' ' : s[i]);
    return w;
}

/* s word-wrapped into rows of the box's width: each row's start and length; the rows, or max + 1 when more. */
static u32 srows(const u8 *s, u32 n, u8 *st, u8 *ln, u32 max)
{
    u32 at = 0, rows = 0;
    while (at < n) {
        u32 end = at, j = at;
        while (j < n) {
            u32 k = j;
            while (k < n && s[k] != ' ' && s[k] != '\n')
                k++;
            if (swidth(s + at, k - at) > BOX_W)
                break;
            end = k;
            j = k + 1;
        }
        if (end == at)                               /* one word too long for a row: cut */
            while (end < n && swidth(s + at, end + 1 - at) <= BOX_W)
                end++;
        if (rows == max)
            return max + 1;
        st[rows] = (u8)at, ln[rows] = (u8)(end - at);
        rows++;
        at = end;
        while (at < n && (s[at] == ' ' || s[at] == '\n'))
            at++;
    }
    return rows;
}

/* Text in the unit's TX (Fusion's codes) from `at` to the line's end, as ASCII. */
static u32 tx_ascii(u32 at, u8 *d, u32 n)
{
    u32 c;
    for (; at < TX_MAX && (c = TX[at]) != 0xFE00 && c != 0xFF00; at++) {
        if (c >= 0x40 && c < 0x60)
            c -= 0x20;
        else if (c >= 0x81 && c <= 0x9A)
            c -= 0x40;
        else if (c >= 0xC1 && c <= 0xDA)
            c -= 0x60;
        else
            continue;
        if (n < TXT_MAX)
            d[n++] = (u8)c;
    }
    return n;
}

static u32 tx_line(u32 line)                         /* where TX's line (1, 2) starts */
{
    u32 at = 0;
    while (--line && at < TX_MAX) {
        while (at < TX_MAX && TX[at] != 0xFE00 && TX[at] != 0xFF00)
            at++;
        at++;
    }
    return at;
}

static void spx(u32 base, u32 x, u32 y, u32 v, u32 over)  /* a pixel of a line's buffer (over 0: only on the fill) */
{
    volatile u8 *p;
    u32 b;
    if (x >= BOX_W || y >= 16)
        return;
    p = (volatile u8 *)(base + (y >> 3) * 0x400 + (x >> 3) * 32 + (y & 7) * 4 + ((x & 7) >> 1));
    b = *p;
    if (x & 1) {
        if (over || (b >> 4) == 15)
            *p = (u8)((b & 0x0F) | v << 4);
    } else if (over || (b & 15) == 15) {
        *p = (u8)((b & 0xF0) | v);
    }
}

/* One row into the line buffer at base (0x02000000 line 1, 0x02000800 line 2), y its top, centred; pass 0 the
 * shadows, 1 the glyphs. */
static void srow(u32 base, u32 y, const u8 *s, u32 n, u32 pass)
{
    u32 x = (BOX_W - swidth(s, n)) / 2, i, r, c;
    for (i = 0; i < n; i++) {
        u32 ch = s[i] == '\n' ? ' ' : s[i];
        const u8 *gl, *wd;
        if (ch < 0x20 || ch >= 0x7F)
            continue;
        gl = soma_am_font_s + 10 * (ch - 0x20);
        wd = soma_am_font_sw + 4 * (ch - 0x20);
        for (r = 0; r < 8; r++) {
            u32 bits = (u32)gl[r] << wd[0];
            for (c = 0; c < wd[1]; c++)
                if (bits & (0x80u >> c)) {
                    if (pass)
                        spx(base, x + c, y + r, 2, 1);
                    else
                        spx(base, x + c + 1, y + r + 1, 3, 0);
                }
        }
        x += wd[1];
    }
}

/* The small rows of his box's line (1, 2): drawn into its buffer (after Fusion's fill, before MARS's RenderMessage). */
static void small_line(u32 line)
{
    u8 d[TXT_MAX], st[SROWS_MAX + 1], ln[SROWS_MAX + 1];
    u32 n, rows, first, k, pass, base = line == 1 ? 0x02000000 : 0x02000800;
    if (HT.small == 1) {
        if (line != 2)
            return;
        n = tx_ascii(tx_line(2) + 1, d, 0);          /* past the line's 0x8000 tag */
        rows = srows(d, n, st, ln, 2);
        first = 0;
    } else {
#ifdef SOMA_MUT_PK_SMALL_JOINED         /* the soma-pickup-box check's breakage: every name wrapped from line 1 on */
        n = tx_ascii(tx_line(1) + 1, d, 0);
        if (n + 2 <= TXT_MAX)
            d[n++] = ',', d[n++] = ' ';
        n = tx_ascii(tx_line(2) + 1, d, n);
        rows = srows(d, n, st, ln, SROWS_MAX);
        first = line == 1 ? 0 : 2;
#else
        /* Round 6's playtest batch (m8-soma-pickups.md 46; the lead, 2026-11-21: "The Giant Skeleton, Quetzacotl etc
         * pickup message has bad text"): wrapped from the first line on, five names filled line 1's two rows nearly
         * to the box's edges and left line 2 empty. Each line now draws its own names (TX's lines: the first half of
         * them, then the rest), one row in its middle (two when they do not fit one) */
        n = tx_ascii(tx_line(line) + 1, d, 0);
        rows = srows(d, n, st, ln, 2);
        first = 0;
#endif
    }
    if (rows > SROWS_MAX)
        rows = SROWS_MAX;
    k = rows > first ? rows - first : 0;             /* this line's rows: */
    if (k > 2)
        k = 2;
    for (pass = 0; pass < 2; pass++) {
        if (k == 1)
            srow(base, 4, d + st[first], ln[first], pass);          /* one: in the line's middle */
        else if (k == 2) {
            srow(base, 0, d + st[first], ln[first], pass);
            srow(base, 8, d + st[first + 1], ln[first + 1], pass);
        }
    }
    if (HT.rows < 255)
        HT.rows += (u8)k;
}

static void message_page(void)                       /* the description's next two lines */
{
    TX[desc_lines(0, TX[125] & 0xFF, 2)] = 0xFF00;
}

static void message(const u8 *t, u32 count)
{
    u8 d[TXT_MAX], name[TXT_MAX];
    u32 m = 0, k = 0, line, n, len, half;

    if ((PK.page & 0x80) && TX[126] < 16)          /* a box of ours still up: its colour back first */
        ((volatile u16 *)0x05000200)[16 * TX[126] + 15] = TX[127];
    TX[126] = 0xFFFF;
    PK.first = (u8)((t - soma_pk_things) / 2);
    PK.page = 0x80;
    HT.small = 0;                                    /* round 5: Fusion's font unless it does not fit (small_line) */
    if (count == 1) {
        len = thing_text(name, t[0], t[1], 0);
        m = emit(m, name, len);
        TX[m++] = 0xFE00;
#ifndef SOMA_MUT_PK_BOX                 /* the soma-pickup-box check's breakage: the name alone, as round 3 less its word */
        {
            u32 line2 = m;
            m = desc_lines(m, 0, 1);                 /* the description from the second line on */
            if (TX[125] & 0x100) {
                u8 st[3], ln[3];
                len = thing_text(d, t[0], t[1], 1);
#ifndef SOMA_MUT_PK_TWO_BANNERS         /* the soma-pickup-box check's breakage: a second page, as before round 5 */
                if (srows(d, len, st, ln, 2) <= 2) { /* round 5: the whole description small, in the second line */
                    m = line2;
                    TX[m++] = 0x8000;
                    for (k = 0; k < len && m < TX_MAX; k++)
                        if ((n = fcode(d[k])) != 0)
                            TX[m++] = (u16)n;
                    TX[125] = 1;
                    HT.small = 1;
                } else
#endif
                    PK.page = 0x81;                  /* the rest on the next pages, two lines each */
            }
        }
#endif
        TX[m] = 0xFF00;
        return;
    }
    for (k = 0, n = 0; k < count; k++)               /* the names' whole width, so that the two lines are about even */
        n += width(name, thing_text(name, t[2 * k], t[2 * k + 1], 0)) + (k ? width((const u8 *)", ", 2) : 0);
    half = n / 2;
    for (;;) {                                       /* even first; when that leaves a name out, the first line full */
        m = 0, k = 0;
        for (line = 0; line < 2 && k < count; line++) {  /* the names, as many as fit, the rest counted (" +N") */
            n = 0;
            while (k < count) {
                u32 more = line && k + 1 < count && !MUT_FOUR;
                len = thing_text(name, t[2 * k], t[2 * k + 1], 0);
                if (n && (width(d, n) + width((const u8 *)", ", 2) + width(name, len)
                          + (more ? width((const u8 *)" +9", 3) : 0) > BOX_W
                          || (!line && width(d, n) + width((const u8 *)", ", 2) + width(name, len) / 2 > half)))
                    break;
                if (n)
                    n = append(d, n, (const u8 *)", ", 2);
                n = append(d, n, name, len);
                k++;
            }
            if (line && k < count && !MUT_FOUR) {
                d[n++] = ' ', d[n++] = '+', d[n++] = (u8)('0' + (count - k));
            }
            if (line)
                TX[m++] = 0xFE00;
            m = emit(m, d, n);
        }
        if (k == count || half == 0xFFFF)
            break;
        half = 0xFFFF;
    }
#ifndef SOMA_MUT_PK_TWO_BANNERS
    if (k < count && !MUT_FOUR) {                    /* round 5: names left out ("+N"): all of them, small */
        u8 st[SROWS_MAX + 1], ln[SROWS_MAX + 1];
        for (k = 0, n = 0; k < count; k++) {
            if (n)
                n = append(d, n, (const u8 *)", ", 2);
            n = append(d, n, name, thing_text(name, t[2 * k], t[2 * k + 1], 0));
        }
        if (srows(d, n, st, ln, SROWS_MAX) <= SROWS_MAX) {
            u32 cut = (count + 1) / 2, j = 0, c;
            m = 0;
            for (line = 0; line < 2; line++) {       /* the names over both lines (logical: the rows are small_line's) */
                if (line)
                    TX[m++] = 0xFE00;
                TX[m++] = 0x8000;
                for (k = line ? cut : 0; k < (line ? count : cut); k++) {
                    if (k != (line ? cut : 0))
                        TX[m++] = fcode(','), TX[m++] = fcode(' ');
                    len = thing_text(name, t[2 * k], t[2 * k + 1], 0);
                    for (j = 0; j < len && m < TX_MAX; j++)
                        if ((c = fcode(name[j])) != 0)
                            TX[m++] = (u16)c;
                }
            }
            TX[m] = 0xFF00;
            HT.small = 2;
            return;
        }
    }
#endif
    if (line < 2)
        TX[m++] = 0xFE00;
    TX[m] = 0xFF00;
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
    if (HT.lazy) {                      /* round 5: a hit's taking runs on a frame of his attack: the box's text and
                                         * the commit later (defer_step) */
        HT.defer = 3;
        HT.deferFirst = (u8)((t - soma_pk_things) / 2);
        HT.deferN = (u8)n;
    } else
        soma_hero_rec_commit();
    if (abil) {
        soma_hero_abilities();
#ifndef SOMA_MUT_PK_GALAMOTH_LATE       /* the soma-pickup-box check's breakage: Galamoth works only once his page
                                         * switches it again, as before round 5 */
        sc_galamoth();                  /* round 5 (m8-soma-pickups.md 33): Galamoth works at once when got */
#endif
    }
    if (HT.lazy)
        return;
    message(t, n);
    PK.pending = 1;
}

static void cb_start(u32 idx, const u8 *t, u32 n);   /* P7 (section 16), below */
static void cb_room(void);

#if AOF_ONE_POOL
/* m14, the one item pool (docs/design/m14-foreign-items.md 4): a station spot holds one item for both heroes, and it
 * goes to its owner.
 *  - A spot of the table (his things) taken while he cannot take them himself (Samus is the hero, or his record was
 *    not valid at the arrival): MARS's own call for the jingle and the message box, her kit put back as for him
 *    (nothing of it is hers), the spot's bit set in the foreign record's Soma part (fg_spot), and the box naming his
 *    things (no prefix since 2026-11-22). He gets them when he is next built in play (soma_pk_foreign_drain here,
 *    the Aria unit's in the castle). MARS's collected bit is MARS's own, as for him: the spot is gone for both.
 *  - A spot the table does not name (MARS's own item, Samus's) taken by him: MARS's own call, which puts it in her
 *    kit (src/soma/life.c writes her record at his exit or save, as before), and a box with its name alone
 *    (fg_samus_box). Security levels, the story's consoles and the Metroids are the station's: MARS's box. */
#include "kernel.h"
#include "foreign.h"
#define MAJORS_PTR (*(const u8 *const *)0x087FF008)   /* MARS MajorLocationsPointer: 4 bytes each, +0 the upgrade */
#define REG_IME       (*(volatile u16 *)0x04000208)

/* Lane D, 2026-11-22: on the station, not inside the castle's Samus frame. In the castle the Samus unit runs Fusion's
 * own Samus code (src/samus/samus.c sm_update: SamusDraw among it, whose entry is sa_hero_draw) inside its IWRAM swap,
 * with the interrupts off (REG_IME 0) all through; there this unit's RAM (0x03006500-0x0300667F, 0x0201A000) is the
 * Samus unit's code and Aria's EWRAM, never ours (measured: without this test her castle stopped within a second of
 * her arrival, foreign-boxes). On the station Fusion calls her update and draw from its main loop, the interrupts on.
 * Asked by every path of Samus's own that this lane added to the unit (her canister's hit, draw, touch and take). */
static u32 on_station(void)
{
    return REG_IME != 0;
}

static void fg_spot(u32 off, u32 bit)
{
    u32 r32[FR_SIZE / 4];
    u8 *r = (u8 *)r32;
    kernel_hero_read(KERNEL_HERO_FOREIGN, r);       /* zero-filled while it is not valid: the empty record */
    r[FR_FORMAT_OFF] = FR_FORMAT;
#ifndef SOMA_MUT_FR_NO_SPOT             /* the foreign-items check's breakage: Samus's take of his spot is lost */
    r[off + bit / 8] |= (u8)(1u << (bit & 7));
#endif
    fr_inc8(r, FR_N_SET_SOMA);
    FG.writes = (u8)(((FG.writes + 1) & 0x7F)
                     | (kernel_hero_write(KERNEL_ENGINE_FUSION, KERNEL_HERO_FOREIGN, r) ? 0x80 : 0));
    FG.spots++;
}

static void fg_message(const u8 *t, u32 n)
{
    FG.whose = 1;
    message(t, n);
    PK.pending = 1;
}

/* The upgrades MARS can give at a spot, by its id (enums.inc), in our words. 0: no box of ours (none, the security
 * levels, the ice trap, the Metroids: the station's own). The box named the item alone (lane D, 2026-11-22: no
 * "Samus: " prefix, the lead: "Every item and pickup is pretty explicitly Samus or Soma's"); since batch 16 MARS's own
 * message stands instead (fg_samus_box), and these names are the check's breakage's (SOMA_MUT_FG_NAME_BOX). */
static const char *const FG_NAMES[29] = {
    0, 0, "Missiles", "Morph Ball", "Charge Beam", 0, "Bombs", "Hi-Jump", "Speed Booster", 0, "Super Missiles",
    "Varia Suit", 0, "Ice Missiles", "Wide Beam", "Power Bombs", "Space Jump", "Plasma Beam", "Gravity Suit", 0,
    "Diffusion Missiles", "Wave Beam", "Screw Attack", "Ice Beam", "Missile Tank", "Energy Tank", "Power Bomb Tank",
    0, 0,
};

static void fg_samus_box(u32 up)
{
    const char *s = up < 29 ? FG_NAMES[up] : 0;
    u8 d[TXT_MAX];
    u32 m, k;
    if (!s)
        return;
#ifndef SOMA_MUT_FG_NAME_BOX
    /* Batch 16, lane C (the lead, 2026-11-27: "Samus item descriptions shouid match vanilla when Soma picks them
     * up"; the Reading: the message vanilla Fusion shows for that item, in either world; m14-foreign-items.md 13):
     * MARS's own message stands, as for Samus. MARS's English table points the upgrades' and the tanks' messages at
     * vanilla Fusion's own texts, their bytes unchanged in the image (VERIFIED, tools/spikes/c16-compass/
     * msg_tables.py: MARS's entries 1-22 and 50-52 are vanilla's 0-21 and 39-41). So nothing of ours is drawn: only
     * the state of a box of ours still up is put back, as below, so that MARS's box keeps its own colour.
     * SOMA_MUT_FG_NAME_BOX is the check's breakage (the name alone and a blank line, as before). */
    if ((PK.page & 0x80) && TX[126] < 16)
        ((volatile u16 *)0x05000200)[16 * TX[126] + 15] = TX[127];
    TX[126] = 0xFFFF;
    PK.page = 0;
    HT.small = 0;
    PK.pending = 0;                                  /* no text of ours waits for this box */
    FG.whose = 0;
    FG.lastUp = (u8)up;
    FG.samusItems++;
    (void)d;
    (void)m;
    (void)k;
    return;
#endif
    k = 0;
    while (*s && k < TXT_MAX)
        d[k++] = (u8)*s++;
    if ((PK.page & 0x80) && TX[126] < 16)          /* a box of ours still up: its colour back first (as message) */
        ((volatile u16 *)0x05000200)[16 * TX[126] + 15] = TX[127];
    TX[126] = 0xFFFF;
    PK.page = 0;                                     /* not one of his things' boxes: no colour, no pages */
    HT.small = 0;
    m = emit(0, d, k);
    TX[m++] = 0xFE00;
    TX[m++] = 0x8008;                                /* a second line of spaces, as the recharge box's */
    for (k = 0; k < LINE_MAX; k++)
        m = put(m, ' ');
    TX[m] = 0xFF00;
    FG.whose = 2;
    FG.lastUp = (u8)up;
    FG.samusItems++;
    PK.pending = 1;
}
#endif

#if AOF_ONE_POOL
/* m14: from hero.c soma_resolve, once he is the hero with a valid record (an arrival, Continue, the restore after a
 * death, and the swap's re-entry, which is an arrival): every station spot the foreign record says Samus took for him
 * (or he took before his record was valid) gives him its things now, into his record as a take of his own does
 * (give), with no box; his record is committed to the kernel, his abilities worked out again, and the spots' bits
 * cleared in the foreign record. The castle's drain (src/aria/crossing.c) gives the same bits in the castle. */
void soma_pk_foreign_drain(void)
{
    u32 r32[FR_SIZE / 4];
    u8 *r = (u8 *)r32;
    u32 j, k, n, abil = 0, given = 0;
    const u8 *t;

#ifdef SOMA_MUT_FR_NO_DRAIN             /* the foreign-items check's breakage: he never gets them on the station */
    return;
#endif
    if (!SOMA_ON || !SH_RECVALID || !kernel_hero_read(KERNEL_HERO_FOREIGN, r) || !fr_soma_pending(r))
        return;
    for (j = 0; j < FR_SOMA_MINOR_BITS + FR_SOMA_MAJOR_BITS; j++) {
        u32 off = j < FR_SOMA_MINOR_BITS ? FR_SOMA_MINORS : FR_SOMA_MAJORS, b = j < FR_SOMA_MINOR_BITS ? j
                                                                              : j - FR_SOMA_MINOR_BITS;
        if (!(r[off + b / 8] >> (b & 7) & 1))
            continue;
        if (off == FR_SOMA_MINORS) {
            n = b < soma_pk_count ? soma_pk_minor[2 * b + 1] : 0;
            t = soma_pk_things + 2 * soma_pk_minor[2 * b];
        } else {
            n = b < MAJOR_COUNT ? soma_pk_major[2 * b + 1] : 0;
            t = soma_pk_things + 2 * soma_pk_major[2 * b];
        }
        for (k = 0; k < n; k++) {
            give(t[2 * k], t[2 * k + 1]);
            abil |= t[2 * k] == 7;
        }
        r[off + b / 8] &= (u8)~(1u << (b & 7));
        given++;
    }
    soma_hero_rec_commit();
    if (abil) {
        soma_hero_abilities();
        sc_galamoth();
    }
    fr_inc8(r, FR_N_DRAIN_SOMA_F);
    FG.writes = (u8)(((FG.writes + 1) & 0x7F)
                     | (kernel_hero_write(KERNEL_ENGINE_FUSION, KERNEL_HERO_FOREIGN, r) ? 0x80 : 0));
    FG.drains++;
    FG.drained = (u8)given;
}
#endif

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
#if AOF_ONE_POOL
    FG.whose = 0;
    if (n && (!SOMA_ON || !SH_RECVALID) && idx < FR_SOMA_MINOR_BITS) {
        for (i = 0; i < 16; i++)
            e[i] = EQUIP[i];
        for (i = 0; i < 4; i++)
            p[i] = PERM[i];
        soma_mars_obtain_minor(idx);                 /* the jingle and the message box's message */
        for (i = 0; i < 16; i++)
            EQUIP[i] = e[i];
        for (i = 0; i < 4; i++)
            PERM[i] = p[i];
        if (on_station() && HT.fromHit)              /* lane D, 2026-11-22: a canister she broke: the break, as his */
            cb_start(idx, soma_pk_things + 2 * soma_pk_minor[2 * idx], n);
        fg_spot(FR_SOMA_MINORS, idx);
        FG.lastSpot = (u8)idx;
        if (on_station() && HT.lazy) {               /* the box's text once the break is prepared, as his (defer) */
            FG.whose = 1;
            HT.defer |= 1;
            HT.deferFirst = soma_pk_minor[2 * idx];
            HT.deferN = (u8)n;
            return;
        }
        fg_message(soma_pk_things + 2 * soma_pk_minor[2 * idx], n);
        return;
    }
    if (!n && SOMA_ON) {
        soma_mars_obtain_minor(idx);                 /* hers, into her kit as MARS gives it */
        PK.fallbacks++;
        fg_samus_box(MINORS[16 * idx + 5]);
        return;
    }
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
    cb_start(idx, soma_pk_things + 2 * soma_pk_minor[2 * idx], n);  /* P7: before the give (which souls are new) */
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
#if AOF_ONE_POOL                        /* m14: as at a tank (soma_pk_obtain) */
    FG.whose = 0;
    if (n && (!SOMA_ON || !SH_RECVALID) && idx < FR_SOMA_MAJOR_BITS) {
        for (i = 0; i < 16; i++)
            e[i] = EQUIP[i];
        for (i = 0; i < 4; i++)
            p[i] = PERM[i];
        w = RELOAD_WGFX;
        msg = soma_pk_major_orig(idx);
        for (i = 0; i < 16; i++)
            EQUIP[i] = e[i];
        for (i = 0; i < 4; i++)
            PERM[i] = p[i];
        RELOAD_WGFX = w;
        fg_spot(FR_SOMA_MAJORS, idx);
        FG.lastSpot = (u8)(0x80 | idx);
        fg_message(soma_pk_things + 2 * soma_pk_major[2 * idx], n);
        return msg;
    }
    if (!n && SOMA_ON) {
        msg = soma_pk_major_orig(idx);
        if (idx < MAJOR_COUNT)
            fg_samus_box(MAJORS_PTR[4 * idx]);
        return msg;
    }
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
    u8 broken;              /* +0C P7: bit k: room slot k's canister is broken (its tiles blank until the room's load) */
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

/* Round 4, P12 (m8-soma-pickups.md 25): the canister drawn whole as Aria draws it, as sprites (cn_*, below). */
struct Cn {                 /* at 0x03006500 (lane P's round-2 reserve, unused until now, to 0x0300653F) */
    u8 on;                  /* +00 the room has a canister spot (set at its load) */
    u8 slot;                /* +01 the sprite graphics slot its tiles take: 0xFF not chosen yet, 0xFE none free (P6's
                             * picture stays) */
    u8 k;                   /* +02 its room tank slot */
    u8 kinds;               /* +03 its souls' kinds, a bit each (Aria's row less 6) */
    u8 bx, by;              /* +04 its block */
    u8 cur;                 /* +06 the kind its soul shows (Aria's row less 6) */
    u8 t;                   /* +07 frames since the load (the soul's turn, the kinds' turn) */
    u16 draws;              /* +08 frames drawn */
    u16 copies;             /* +0A its tiles copied */
    u8 entries;             /* +0C entries drawn last frame */
    u8 held;                /* +0D round 5: its slot's tiles and row are its own this frame (standing, slot chosen,
                             * on screen or not): the LEVEL UP sign stands aside (soma_pk_can_slot) */
    u16 body;               /* +0E bit i: colour i of Aria's row 8 that the body uses */
    u8 smap[16];            /* +10 the soul's colours (Aria's index) to ours */
};
#define CN (*(volatile struct Cn *)0x03006500)
static void cn_room(u32 k, u32 idx, const u8 *m);
static u32 cn_whole(u32 k);
extern const u8 soma_pk_pic[];                       /* P6, generated: by minor-location index, the picture */
extern const u8 soma_pk_canisters[];                 /* P6, generated: four 0x80-byte pictures */
extern const u8 soma_pk_aria_icons0[], soma_pk_aria_icons1[], soma_pk_aria_icons2[];   /* Aria's icon sheets */
extern const u16 soma_pk_aria_row6[];                /* Aria's OBJ row 6, the icons' colours */

static void copy32(volatile u32 *d, const u32 *s, u32 n)
{
    while (n--)
        *d++ = *s++;
}

/* Slot k's picture: its two 0x40-byte halves (top, bottom) as the tiles 0x50 + 4k .. + 3 take them. */
static const u8 *pic_half(u32 k, u32 half)
{
    u32 code = PX.pic[k], q;
    const u8 *s;
    if (code >= PIC_CANISTER)
        return soma_pk_canisters + 0x80 * (code - PIC_CANISTER) + 0x40 * half;
    q = code - 1;
    s = (q >> 6) == 0 ? soma_pk_aria_icons0 : (q >> 6) == 1 ? soma_pk_aria_icons1 : soma_pk_aria_icons2;
    q &= 63;
    return s + 4 + ((q >> 3) << 10) + ((q & 7) << 6) + 0x200 * half;   /* cvaos sub_0801232C: after the sheet's
                                                      * 4-byte header; the bottom two tiles a sheet row (0x200) on */
}

/* Lane G, batch 16 (docs/design/m14-foreign-items.md 15; the lead, 2026-11-27: "The yellow keycard in Zazabi
 * speedway appeared red", "The Metroid in Crumble City top had wrong colors"). Our pictures and MARS's alternate items
 * (TankPalettes 1: the security levels, the Infant Metroid, the Speed Booster, the Super and Diffusion Missiles, the
 * Plasma Beam; MARS's LoadTankGfx and RevealTank switch their block to metatile 0x53 + k) share the room's spare BG row
 * PX.row, which MARS's tileset palette loads with its AltTankPal. P6 wrote Aria's row 6 over the whole row at the
 * room's load and every animation step, so a MARS item of that palette in the same room (Zazabi Speedway's Level 3
 * keycard beside a canister, Crumble City's Infant Metroid beside the Rune Ring) was drawn in Aria's colours. Now,
 * while a MARS item of that row is in the room (hidden or not: its colours are there when it is revealed), the row
 * keeps MARS's colours (its tileset's, from the ROM) at every index that item's graphics use (its four frames,
 * @TankTiles) and ours take the rest: each colour of our
 * pictures keeps its own index of row 6 where MARS's item leaves it, else (the colours with the most pixels first)
 * MARS's index of the same colour, else the lowest index neither uses, else the nearest colour the row then holds; the
 * pictures' pixels are mapped to match (draw_slot). With no such item the row
 * is Aria's row 6, as before. Nothing is kept: the plan is made again at each step from the room (RoomTanks, the BG1
 * blocks, the pictures). SOMA_MUT_PK_ROW_OVER: row 6 over the whole row, as before. */
#define TILESETS      0x083BF888u                    /* mf sTilesetEntries: 0x14 bytes, +4 the palette (rows 2-15) */
#define ROOM_TILESET  (*(volatile u8 *)0x030000A4)   /* mf gCurrentRoomEntry.tilesetNumber */
#define TANK_TILES    (*(const u8 *const *)0x08069AF8)   /* MARS UpdateTankAnimation's pool: @TankTiles (0x200 an item) */
#define TANK_SPRITES  36                             /* MARS UpgradeSprite_END; past it MARS draws Empty (0) */
#define REVEAL_BL     0x0806AEC4u                    /* MARS tank-majors.s: .org 0806AEC4h, bl RevealTank */

/* 1 when MARS draws item graphic spr in the tileset's spare row: MARS's own byte of it in its TankPalettes, read where
 * MARS's RevealTank loads it (the first literal of the function that points into the ROM at 36 bytes of 0 and 1; one
 * of ours, a longjump, may come before it: tools/spikes/station-pictures/tank_palettes.py). 0 if not found. */
static u32 tank_alt(u32 spr)
{
    const u16 *bl = (const u16 *)REVEAL_BL, *f;
    const u8 *tp;
    u32 off, i, j, lit;
    if ((bl[0] & 0xF800) != 0xF000 || (bl[1] & 0xF800) != 0xF800 || spr >= TANK_SPRITES)
        return 0;
    off = (u32)(bl[0] & 0x7FF) << 12 | (u32)(bl[1] & 0x7FF) << 1;
    if (off & 0x400000)
        off |= 0xFF800000u;
    f = (const u16 *)(REVEAL_BL + 4 + off);
    for (i = 0; i < 32; i++) {
        if ((f[i] & 0xF800) != 0x4800)               /* ldr rd, [pc, #imm] */
            continue;
        lit = *(const u32 *)((((u32)(f + i) + 4) & ~3u) + ((f[i] & 0xFFu) << 2));
        if (lit >> 25 != 0x08 >> 1)                  /* the ROM, 0x08000000-0x09FFFFFF */
            continue;
        tp = (const u8 *)lit;
        for (j = 0; j < TANK_SPRITES && tp[j] <= 1; j++)
            ;
        if (j == TANK_SPRITES)
            return tp[spr];
    }
    return 0;
}

static u32 used_of(const u8 *p, u32 n)               /* the colour indices 4bpp pixels use, a bit each, 0 left out */
{
    u32 m = 0, i;
    for (i = 0; i < n; i++)
        m |= 1u << (p[i] & 15) | 1u << (p[i] >> 4);
    return m & ~1u;
}

static u32 rgb_d2(u32 a, u32 b)                       /* squared distance of two BGR555 colours */
{
    int r = (int)(a & 31) - (int)(b & 31), g = (int)(a >> 5 & 31) - (int)(b >> 5 & 31),
        bl = (int)(a >> 10 & 31) - (int)(b >> 10 & 31);
    return (u32)(r * r + g * g + bl * bl);
}

/* The row's plan: lut[i] the index our colour i (Aria's row 6) is drawn with, fin[j] the row's colour j. 0: no MARS
 * item of the row in the room (lut the identity, fin Aria's row 6). */
static u32 row_plan(u8 *lut, u16 *fin)
{
    const volatile u16 *bg1 = (const volatile u16 *)LAYERS[2];
    u32 owned = 0, need = 0, taken, pending, k, i, j, spr, best, d, bd;
    u16 cnt[16];
    const u8 *m;
    const u16 *rom;
    for (i = 0; i < 16; i++) {
        lut[i] = (u8)i;
        fin[i] = soma_pk_aria_row6[i];
    }
#ifdef SOMA_MUT_PK_ROW_OVER                     /* the station-pictures check's breakage: row 6 over it, as before */
    return 0;
#endif
    if (PX.row < 3)                                  /* rows 0-2 are sCommonTilesPal's, not the tileset's */
        return 0;
    for (k = 0; k < 3; k++) {
        u32 idx = ROOM_TANKS[4 * k + 2];
        if ((PX.slots >> k & 1) || idx == 0xFF)
            continue;
        spr = ROOM_TANKS[4 * k + 3];
        m = MINORS + 16 * idx;
        if (!tank_alt(spr) || !bg1[m[4] * (LAYERS[3] & 0xFFFF) + m[3]])
            continue;                                /* MARS's item of the other row, or taken (its block 0); a
                                                      * hidden one counts, so that its colours are there when revealed */
        owned |= used_of(TANK_TILES + 0x200 * spr, 0x200);
    }
    if (!owned)
        return 0;
    rom = *(const u16 *const *)(TILESETS + 0x14 * ROOM_TILESET + 4) + 16 * (PX.row - 2);
    for (i = 0; i < 16; i++)
        cnt[i] = 0;
    for (k = 0; k < 3; k++)                          /* our pictures' pixels by colour */
        if (PX.slots >> k & 1)
            for (j = 0; j < 2; j++) {
                const u8 *p = pic_half(k, j);
                for (i = 0; i < 0x40; i++) {
                    cnt[p[i] & 15]++;
                    cnt[p[i] >> 4]++;
                }
            }
    for (i = 1; i < 16; i++)
        if (cnt[i])
            need |= 1u << i;
    for (j = 0; j < 16; j++)
        fin[j] = rom[j];
    taken = owned | 1u | (need & ~owned);           /* our colours whose own index MARS's item leaves keep it */
    for (i = 1; i < 16; i++)
        if (need >> i & 1 && !(owned >> i & 1))
            fin[i] = soma_pk_aria_row6[i];
    pending = need & owned;                          /* the others, the most pixels first: MARS's same colour, */
    while (pending) {                                /* else the lowest free index, else the nearest (below) */
        for (i = 1, best = 0, bd = 0; i < 16; i++)
            if (pending >> i & 1 && cnt[i] > bd)
                bd = cnt[i], best = i;
        pending &= ~(1u << best);
        for (j = 1; j < 16 && !(owned >> j & 1 && (fin[j] & 0x7FFF) == (soma_pk_aria_row6[best] & 0x7FFF)); j++)
            ;
        if (j == 16)
            for (j = 1; j < 16 && (taken >> j & 1); j++)
                ;
        if (j < 16) {
            lut[best] = (u8)j;
            if (!(owned >> j & 1)) {
                taken |= 1u << j;
                fin[j] = soma_pk_aria_row6[best];
            }
        } else
            lut[best] = 0xFF;
    }
    for (i = 1; i < 16; i++) {
        if (lut[i] != 0xFF)
            continue;
        for (j = 1, best = 1, bd = 0xFFFFFFFFu; j < 16; j++) {
            d = rgb_d2(soma_pk_aria_row6[i], fin[j]);
            if (d < bd)
                bd = d, best = j;
        }
        lut[i] = (u8)best;
    }
    return 1;
}

static void draw_slot(u32 k, const u8 *lut, u32 mapped)
{
    volatile u32 *d = (volatile u32 *)(TANK_VRAM + 0x80 * k);
    const u8 *s;
    u32 h, i, b;

    for (h = 0; h < 2; h++) {                        /* top left, top right; bottom left, bottom right */
        s = pic_half(k, h);
        if (!mapped) {
            copy32(d + 16 * h, (const u32 *)s, 16);
            continue;
        }
        for (i = 0; i < 0x40; i += 4) {
            u32 w = 0;
            for (b = 0; b < 4; b++)
                w |= (u32)(lut[s[i + b] & 15] | lut[s[i + b] >> 4] << 4) << (8 * b);
            d[16 * h + i / 4] = w;
        }
    }
}

static void put_row(u32 both, const u16 *fin)
{
    u32 i, row = PX.row;

    for (i = 1; i < 16; i++) {
        if (both || SUBMODE1 == 2)
            PALRAM[16 * row + i] = fin[i];
        if (both || SUBMODE1 != 2)
            BG_PAL2[16 * row + i] = fin[i];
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
#if AOF_ONE_POOL
    u32 her = 0;
#endif

    if (NONGAMEPLAY)                                 /* MARS's function did nothing: neither do we */
        return;
    PX.slots = 0;
    PX.broken = 0;
    CN.on = 0;
    HT.cans = 0;                                     /* round 5: struck canisters (soma_pk_clip) */
    HT.pending = 0;
    for (k = 0; k < 3; k++)
        PX.pic[k] = 0;
#ifdef SOMA_MUT_PK_PIC                  /* the soma-pickup-pictures check's breakage: MARS's tanks, as before P6 */
    return;
#endif
#if AOF_ONE_POOL && !defined(SOMA_MUT_PK_PIC_HERS)
    /* R2 (lane D, docs/design/m14-drops.md): his things' pictures for Samus too, in the one item pool, where every
     * spot of the table is his whoever takes it; what she takes goes into the foreign record (soma_pk_obtain). A
     * picture she takes by touch, as every station item; a canister (2026-11-22) is drawn whole for her too and
     * broken by her hit, with the break and its souls flying to her, as his (soma_pk_step_her, soma_pk_draw_her) */
    her = kernel_hero_active() == KERNEL_HERO_SAMUS;
#ifdef SOMA_MUT_PK_PIC_SWAP             /* the foreign-pictures check's breakage (swap): his unit's own gate, as before */
    if (!her && (!SOMA_ON || !SH_RECVALID))
        return;
#endif
    /* (lane D, 2026-11-23, the lead: "I had an issue where Skula appeared as a missile tank"): a swap in place (or a
     * Continue) re-enters Fusion and loads the room before his unit is on (SOMA_ON, IWRAM, is clear until his first
     * update), so his gate kept MARS's tank there (the spot's vanilla sprite: a Missile Tank) until the next room.
     * In the one pool the pictures are the seed's whoever plays: no gate on the hero */
#else
    if (!SOMA_ON || !SH_RECVALID)
        return;
#endif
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
#if AOF_ONE_POOL && defined(SOMA_MUT_PK_HER_TOUCH)   /* foreign-canister-break's breakage: hers by touch, as before */
        if (her)
            continue;
#endif
        /* (lane D, 2026-11-22: for Samus too, in the one item pool: the lead, "A breaking animation would be better,
         * as she does with canisters in the castle": her shots and her damaging body break it, soma_pk_step_her) */
        if (code >= PIC_CANISTER)
            HT.cans |= (u8)(1u << k);                /* round 5: a canister breaks by his hit (soma_pk_clip) */
        if (code >= PIC_CANISTER && !CN.on)
            cn_room(k, idx, m);                      /* round 4: the canister drawn whole (P12) */
    }
    if (PX.slots) {
        u8 lut[16];
        u16 fin[16];
        u32 mapped = row_plan(lut, fin);             /* lane G: the row shared with MARS's items of it */
        for (k = 0; k < 3; k++)
            if (PX.slots >> k & 1)
                draw_slot(k, lut, mapped);
        put_row(1, fin);
        PX.rooms++;
    }
#if AOF_ONE_POOL && defined(SOMA_MUT_PK_HER_TOUCH)
    if (!her)
#endif
        cb_room();                                   /* P7: a canister's animations ready before he can break it */
}

/* From soma_pk_anim_entry, in MARS's UpdateTankAnimation at the step that would copy slot k's next frame: 1 when the
 * slot is his (drawn here, MARS's copy skipped), 0 for MARS's own. */
u32 soma_pk_anim(u32 k)
{
    u8 lut[16];
    u16 fin[16];
    u32 mapped;
    if (k > 2 || !(PX.slots & (1u << k)))
        return 0;
    if ((PX.broken & (1u << k)) || (CN.on && CN.slot < 8 && cn_whole(k))) {   /* P7: a broken canister shows
                                                      * nothing until the room's load; P12: one drawn whole as sprites
                                                      * (lane G, batch 16: every canister of the room is) */
        volatile u32 *d = (volatile u32 *)(TANK_VRAM + 0x80 * k);
        u32 i;
        for (i = 0; i < 32; i++)
            d[i] = 0;
        PX.draws++;
        return 1;
    }
    mapped = row_plan(lut, fin);
    draw_slot(k, lut, mapped);
    put_row(0, fin);
    PX.draws++;
    return 1;
}

/* P7 (m8-soma-pickups.md 16): a canister of souls taken as Soma is broken as Aria breaks its soul canisters, and each
 * of its souls flies out and into him as Aria's soul flies into him; then MARS's box, as before. Measured in the castle
 * (tools/spikes/soma-pickups/canister_break.py) and read in cvaos:
 *   - the break (sub_08044840 state 1): the canister is hidden at once, Aria's song 0xA2 plays, and on each of the 17
 *     frames after it that is odd, nine in all, a puff (sub_0806D5C0, sub_0806E524: the common frame set's animation
 *     0, Aria's OBJ row 7, flipped across at random) appears within 4 px of a point 24 px above the canister's foot and
 *     rises half a pixel a frame until its animation ends;
 *   - the soul (sub_0804459C, sub_080446D4: animation 6, the row of its kind) leaves the canister on the break frame
 *     heading away from him (atan2 to 8 px plus up to 8 px more above his feet, plus a half turn), at 3 px a frame;
 *     every frame it turns toward a point 16 px above his feet by a step that grows 0x2A a frame (to 0x4000), its speed
 *     grows 0x1800 a frame (to 8 px), and every second frame it leaves a sparkle (sub_08045B44 with particle kind 8,
 *     sub_080450C8: its own row) within 16 px of it, moving at minus a quarter of its speed and accelerating by a
 *     sixty-fourth of it;
 *   - when it touches him the soul is taken (sub_080441F8): for a soul he had, Aria's burst at him (sub_08045164: the
 *     frame set's animation 12, row 6, 16 px above his feet) with song 0xBF; for a new one songs 0xBE and, a frame
 *     later, 0xBC, Aria's window (the station has MARS's box instead) and then the same burst.
 * On the station: the record takes the souls at the touch as before; the canister's picture (P6's) is blanked at the
 * break;
 * the puffs at the spot block's middle (where the picture's soul is: 24 px above the canister's foot when its upper
 * half is the block); the souls come out of the block's foot one after another, SOUL_GAP frames apart, each heading
 * away from where Aria's Soma stood when he broke it (HIT_REACH behind him: on the station he stands at it) and then on
 * Aria's path toward him; at each soul's taking Aria's burst at him and its songs; MARS's box (spawned at the touch) is
 * held, before it loads its graphics or pops up, until the last particle is gone, then shown as before. Fusion's
 * PreventMovementTimer is kept running meanwhile (he stands still, as for the box). So that no frame of Fusion's runs
 * late (measured: the frame counter), the animations, frames, cells and colours are made at the room's load (cb_room)
 * and the cells' tiles are put, CB_PUT_CELLS a frame, over the frames after the touch: the break comes 4 to 6 frames
 * after it; anything not made at the load is made then, a part a frame (cb_prep). Everything is drawn from Aria's own
 * data in the image at run time: the common frame set's animations and frames (12-byte parts), its sheet's cells, its
 * OBJ rows 6-9; ArcTan2 is the BIOS's, as Aria's is; the sine is Aria's table (lane W's sa_aria_sine). The cells are put,
 * their colours remapped, into the two highest of Fusion's sprite graphics slots that the room's set leaves free (P9,
 * set_free_slots: in most rooms slot 7, OBJ tiles 0x3C0-0x3FF and row 15, the unused debug sprite's, mf
 * SpriteLoadSpriteset, and slot 6, 0x380-0x3BF and row 14; the box takes slots 6 and 7 and rows 14 and 15 when it loads,
 * after the release), checked at the touch against the room's sprite set (mf gSpritesetSpriteIds,
 * gSpritesetSpriteGfxSlots) and the sprites' graphics lengths; one slot when only one is free (Main Deck room 35: slot
 * 1), none (no break, the box as before) when the set takes all eight. Each row holds up to 15 colours, exact while
 * they fit, the rest put on the nearest (Cb.maxErr2).
 * RAM: EWRAM 0x0201A000-0x0201AFFF (struct Cb), inside the 12 KiB port-ram-watch.md measured never written
 * (0x02018000-0x0201AFFF), after lane W's 0x02018000-0x02019BFF. */
typedef signed int s32;
typedef signed short s16;
typedef signed char s8;

#define CB_SOULS      5
#define CB_PUFFS      9
#define CB_PUFF_LAST  17                             /* the break's last frame that makes a puff (every odd one) */
#define CB_SPARKS     32
#define CB_INST       10                             /* animations by row: souls x 4, sparkles x 4, puffs, burst */
#define CB_FRAMES     64
#define CB_PARTS      160
#define CB_CELLS      64                             /* 8 bytes each: struct Cb to +0xE5C */
#define CB_ENTRIES    24                             /* entries of an animation kept (the soul's has 23) */
#define CB_PREP_FRAMES 2                             /* new frames read a frame while preparing */
#define CB_PUT_CELLS  8                              /* cells put in tiles a frame while preparing */
#define JOB_SOUL      1                              /* cb_prep's jobs */
#define JOB_TRAIL     2
#define JOB_PUFF      3
#define JOB_BURST     4
#define JOB_PAL       5
#define JOB_CELLS     6
#define SOUL_GAP      8                              /* design value: frames between souls leaving the canister */
#define HIT_REACH     (40 << 16)                     /* where Aria's Soma stood when he broke it: 41 px away (measured) */
#define SONG_BREAK    0xA2                           /* Aria's songs, measured (player 3; the rest player 2) */
#define SONG_NEW      0xBE
#define SONG_NEW2     0xBC
#define SONG_HAD      0xBF
#define ANIM_PUFF     0
#define ANIM_SOUL     6
#define ANIM_BURST    12
#define PARTICLE_TRAIL 8
#define I_SOUL        0                              /* instance numbers: + row - 6 */
#define I_TRAIL       4
#define I_PUFF        8
#define I_BURST       9
#define CB_OAM_LAST   100                            /* entries past this are left to him (his body, weapon, souls) */
#define CB_TIMEOUT    900
#define BANNER_ID     0x21                           /* mf PSPRITE_MESSAGE_BANNER */
#define DEBUG_ID      0x10                           /* mf PSPRITE_UNUSED_16: an unused entry of the room's set */
#define BANNER_GFX    1                              /* mf MessageBanner poses: 1 loading its graphics (workY 9 down) */
#define BANNER_POPUP  2                              /* 2 pop-up (work1 counts 8 down) */
#define BANNER_HOLD   0x3F                           /* a pose MessageBanner has no case for: nothing runs */
#define PMT           (*(volatile u16 *)0x03001348)  /* mf gPreventMovementTimer (MARS TimeStopTimer) */
#define F_XPOS        (*(volatile u16 *)0x0300125A)  /* mf gSamusData.xPosition, 4 a pixel: his middle */
#define F_YPOS        (*(volatile u16 *)0x0300125C)  /* yPosition: his feet */
#define F_DIR         (*(volatile u16 *)0x03001256)  /* direction: 0x20 he faces left */
#define SPRITES       ((volatile u8 *)0x03000140)    /* mf gSpriteData[24], 0x38 each: +0 status, +0x1D id, +0x24 pose */
#define SET_IDS       ((volatile u8 *)0x03000680)    /* mf gSpritesetSpriteIds[15] */
#define SET_SLOTS     ((volatile u8 *)0x0300068F)    /* mf gSpritesetSpriteGfxSlots[15] */
#define OBJ_VRAM      0x06010000u
#define OBJ_PAL       ((volatile u16 *)0x05000200)
#define SOMA_HALF_W   6                              /* soma.c HALF_W: his box, 12 x 28 px */
#define SOMA_H        28

struct CbSoul {             /* 36 bytes */
    s32 x, y;               /* +00 room pixels, 16.16 */
    s32 vx, vy;             /* +08 */
    s32 spd;                /* +10 */
    u16 ang, turn;          /* +14 Aria's +0x18, +0x1C */
    u16 age;                /* +18 frames flown */
    u8 st;                  /* +1A 0 waiting, 1 flying, 2 taken */
    u8 var;                 /* +1B its Aria row less 6 */
    u8 isNew;               /* +1C not his before this canister */
    u8 d;                   /* +1D Aria's +0x0D: a sparkle when even */
    u8 out;                 /* +1E it has been outside his box */
    u8 launch;              /* +1F the frame of the sequence it leaves */
    u8 e, left;             /* +20 its animation's entry, frames left of it */
    u8 pad[2];
};
struct CbPuff { s32 x, y; u8 on, e, left, hf; };                /* 12 */
struct CbSpark { s32 x, y, vx, vy, ax, ay; u8 on, var, e, left; };   /* 28 */
struct CbBurst { u8 on, e, left, pad; };
struct CbAnim { u8 n, loop, fail, pad; u8 frm[CB_ENTRIES]; u8 dur[CB_ENTRIES]; };   /* 52: frm our frame slots;
                                                                                  * fail: its cells that did not fit (P9) */
struct CbFrm { u8 n, first, f, inst; };                          /* parts at first .. first + n - 1 */
struct CbPart { s8 x, y; u8 big, flip; u16 tile; };             /* flip: bit 1 across, bit 0 up and down */
struct CbCell { u32 key; u16 tile, used; };     /* key: sheet x, y, wh, row; used: the colour indices of the sheet cell */
struct Cb {                 /* at 0x0201A000 */
    u8 on;                  /* +00 1 while a sequence runs (to its last particle) */
    u8 n;                   /* +01 souls */
    u8 launched;            /* +02 */
    u8 arrived;             /* +03 */
    u16 t;                  /* +04 frames since the break */
    u8 slot;                /* +06 the room tank slot of the canister (0xFF: not his picture) */
    u8 banner;              /* +07 MARS's box's sprite slot (0xFF: not found) */
    u8 held;                /* +08 1 while the box is held, 2 once released */
    u8 puffs;               /* +09 puffs made */
    u16 sparks;             /* +0A sparkles made */
    u8 bursts;              /* +0C */
    u8 cells;               /* +0D cells put in tiles */
    u8 palN;                /* +0E colours used in row 15 (+ row 14's) */
    u8 failed;              /* +0F cells or parts that did not fit */
    u32 rng;                /* +10 Aria's generator's rule, on the unit's own seed */
    s32 bx, by;             /* +14 +18 the spot block's middle (16.16): the puffs; the souls 8 px lower */
    u16 maxErr2;            /* +1C largest colour error, squared (5-bit units) */
    u16 oamMax;             /* +1E most entries drawn in a frame */
    u16 starts;             /* +20 sequences begun */
    u16 releases;           /* +22 boxes released */
    u16 entries;            /* +24 entries drawn this frame */
    u16 lastSong;           /* +26 the last of Aria's songs started */
    u16 songs;              /* +28 songs started */
    u8 timeouts;            /* +2A souls counted taken at CB_TIMEOUT */
    u8 prep;                /* +2B the preparation's next part (cb_prep), 0 once done */
    u16 pending;            /* +2C a song for the next frame (0xBC after 0xBE) */
    u8 heldFrames;          /* +2E frames the box was held (to 255) */
    u8 heldPose;            /* +2F the box's pose when held */
    u16 pal[2][16];         /* +30 rows 15 and 14 */
    u8 map[4][16];          /* +70 Aria's rows 6-9: index -> ours */
    u16 mask[4];            /* +B0 the indices each row's cells use */
    u8 rowOf[4];            /* +B8 our OBJ row for each of Aria's rows */
    u8 slots;               /* +BC P9: the sprite graphics slots taken: bits 0-3 the first (its row holds Aria's rows 6
                             * and 7, or all four alone), bits 4-7 the second (rows 8 and 9), 0xF none */
    u8 frames, parts;       /* +BD +BE */
    u8 prepAt;              /* +BF cb_prep's place in its part */
    u32 used[4];            /* +C0 the tile rows 28-31 given out, a bit a tile */
    u8 jobs[12];            /* +D0 the preparation's jobs (cb_prep): kind << 4 | Aria's row less 6 */
    u8 nJobs;               /* +DC */
    u8 prepE;               /* +DD the entry or cell the job goes on from */
    u8 ready;               /* +DE kinds prepared at the room's load (cb_room), 0 none */
    u8 readyAt;             /* +DF their job list's tiles job */
    struct CbSoul s[CB_SOULS];      /* +E0 */
    struct CbPuff p[CB_PUFFS];      /* +194 */
    struct CbBurst b[CB_SOULS];     /* +200 */
    struct CbSpark k[CB_SPARKS];    /* +214 */
    struct CbAnim a[CB_INST];       /* +594 */
    struct CbFrm fr[CB_FRAMES];     /* +79C */
    struct CbPart pt[CB_PARTS];     /* +89C */
    struct CbCell c[CB_CELLS];      /* +C5C, to +E5C */
};
#define CB (*(struct Cb *)0x0201A000)
typedef char cb_fits[(sizeof(struct Cb) <= 0x1000 && __builtin_offsetof(struct Cb, s) == 0xE0
                      && __builtin_offsetof(struct Cb, p) == 0x194 && __builtin_offsetof(struct Cb, a) == 0x594
                      && __builtin_offsetof(struct Cb, c) == 0xC5C && sizeof(struct CbCell) == 8) ? 1 : -1];

extern const u16 sa_aria_sine[];                     /* lane W's: cvaos sSineTable, 0x400 u16 */
extern const u8 soma_pk_aria_common[];               /* Aria's common sheet past its 4-byte header: 16 tiles a row */
extern const u8 soma_pk_aria_frames[];               /* Aria's common frame set: u16 frames, u16 animations, frames, -, animations */
extern const u8 soma_pk_aria_particles[];            /* cvaos 0x085251A8: 8 bytes a particle kind, +4 its animation */
extern u16 sa_gOamData[];
extern volatile u16 sa_gBg1XPosition, sa_gBg1YPosition;
extern volatile u8 sa_gFrameCounter8Bit;
extern void soma_snd_id(u32 id);                     /* sound.c (lane P's hook): one of Aria's songs, as his play */

static u32 cb_rand(void)                             /* cvaos RandomNumberGenerator's rule */
{
    CB.rng = (CB.rng >> 8) * 0x3243F6ADu + 0x1B0CB175u;
    return CB.rng;
}

static s32 aria_sin(u32 a)                           /* cvaos sub_080009E4 */
{
    a = (a + 8) & 0xFFFF;
    if (a & 0x8000) {
        a -= 0x8000;
        if (a & 0x4000)
            return (a & 0xFFFFBFF0u) ? -(s32)sa_aria_sine[(0x800F - a) >> 4] : -0x10000;
        return -(s32)sa_aria_sine[a >> 4];
    }
    if (a & 0x4000)
        return (a & 0xFFFFBFF0u) ? (s32)sa_aria_sine[(0x800F - a) >> 4] : 0x10000;
    return sa_aria_sine[a >> 4];
}

__attribute__((naked)) static u32 bios_atan2(s32 x, s32 y)
{
    (void)x, (void)y;
    __asm__ volatile("swi 0x0A\n"
                     "bx lr\n");
}

static s32 int16(s32 v) { return v < 0 ? -((-v) >> 16) : v >> 16; }   /* cvaos sub_0802D344's rounding */

static u32 aim(const struct CbSoul *s, s32 tx, s32 ty)              /* cvaos sub_0802D344 */
{
    s16 dx = (s16)(int16(tx) - (s16)(s->x >> 16)), dy = (s16)(int16(ty) - (s16)(s->y >> 16));
    return bios_atan2(dx, dy) & 0xFFFF;
}

static u32 turn_to(const struct CbSoul *s, s32 tx, s32 ty, u32 ang, u32 step)   /* cvaos sub_0802D408 */
{
    s32 d = (s32)aim(s, tx, ty) - (s32)ang;
    if (d > 0)
        ang = d <= 0x7FFF ? ang + step : ang - step;
    else
        ang = d >= -0x8000 ? ang - step : ang + step;
    return ang & 0xFFFF;
}

static const u8 *ptr_at(const u8 *p) { return (const u8 *)(u32)(p[0] | p[1] << 8 | p[2] << 16 | (u32)p[3] << 24); }

static const u8 *anim_of(u32 n) { return ptr_at(ptr_at(soma_pk_aria_frames + 0xC) + 4 * n); }

static const u16 *aria_row(u32 var)                  /* Aria's OBJ rows 6, 7, 8 and 9 (row 9 lies 0x80 on in the ROM) */
{
    return soma_pk_aria_row6 + (var == 3 ? 64 : 16 * var);
}

#define SLOT_A        (CB.slots & 15u)                /* P9: the first slot taken (0-7) */
#define SLOT_B        (CB.slots >> 4)                 /* the second, 0xF none */
#define SLOTS_DEFAULT 0x67                           /* slots 7 and 6 (the unused debug sprite's, and the next) */

/* A tile (big: a 2 x 2 block) of the tile rows given us, 0 when none is left: tile rows 0 and 1 are the second slot's,
 * 2 and 3 the first's (OBJ tiles 0x200 + 0x40 slot, 32 a row in Fusion's 2D mapping). */
static u32 tile_get(u32 big)
{
    u32 r, c, r0 = SLOT_B < 8 ? 0 : 2;
    for (r = r0; r < 4; r += big ? 2 : 1)
        for (c = 0; c < 32; c += big ? 2 : 1) {
            u32 m = big ? 3u << c : 1u << c;
            if (big ? (CB.used[r] & m) || (CB.used[r + 1] & m) : (CB.used[r] & m))
                continue;
            CB.used[r] |= m;
            if (big)
                CB.used[r + 1] |= m;
            return 0x200 + 0x40 * (r < 2 ? SLOT_B : SLOT_A) + 32 * (r & 1) + c;
        }
    return 0;
}

/* One of Aria's frames, for one of Aria's rows (var), as our frame slot: its parts with their tiles (each cell once a
 * row), the colours its cells use noted. 0xFF when it does not fit. */
static u32 frame_slot(u32 f, u32 var, u32 inst)
{
    const u8 *fr = ptr_at(soma_pk_aria_frames + 4) + 16 * f, *pp = ptr_at(fr + 12), *src;
    u32 i, j, k, np = fr[5], w, h, wh, b, tx, ty, key;
    u8 seen[16];
    struct CbPart *q;
    if (CB.frames >= CB_FRAMES || CB.parts + np > CB_PARTS) {
        CB.failed++;
        CB.a[inst].fail++;
        return 0xFF;
    }
    i = CB.frames++;
    CB.fr[i].f = (u8)f, CB.fr[i].inst = (u8)inst, CB.fr[i].first = CB.parts, CB.fr[i].n = 0;
    for (j = 0; j < np; j++, pp += 12) {
        w = pp[6], h = pp[7];
        if (!((w == 8 && h == 8) || (w == 16 && h == 16)))
            continue;
        wh = (w >> 3) | (h >> 3) << 4;
        key = pp[4] | pp[5] << 8 | wh << 16 | var << 24;
        for (k = 0; k < CB.cells && CB.c[k].key != key; k++)
            ;
        if (k == CB.cells) {
            u32 m;
            if (CB.cells >= CB_CELLS) {
                CB.failed++;
                CB.a[inst].fail++;
                continue;
            }
            CB.c[k].tile = (u16)tile_get(w == 16);
            if (!CB.c[k].tile) {
                CB.failed++;
                CB.a[inst].fail++;
                continue;
            }
            for (m = 0; m < CB.cells && (CB.c[m].key & 0xFFFFFF) != (key & 0xFFFFFF); m++)
                ;
            if (m < CB.cells) {                      /* the same cell of another row: its colours are known */
                CB.c[k].used = CB.c[m].used;
            } else {
                for (b = 0; b < 16; b++)
                    seen[b] = 0;
                for (ty = 0; ty < h >> 3; ty++)
                    for (tx = 0; tx < w >> 3; tx++) {
                        src = soma_pk_aria_common + 32 * (((pp[5] >> 3) + ty) * 16 + (pp[4] >> 3) + tx);
                        for (b = 0; b < 32; b++)
                            seen[src[b] & 15] = seen[src[b] >> 4] = 1;
                    }
                CB.c[k].used = 0;
                for (b = 1; b < 16; b++)
                    if (seen[b])
                        CB.c[k].used |= (u16)(1u << b);
            }
            CB.cells++;
            CB.c[k].key = key;
            CB.mask[var] |= CB.c[k].used;
        }
        q = &CB.pt[CB.parts++];
        q->x = (s8)pp[0], q->y = (s8)pp[1], q->big = w == 16, q->flip = pp[10], q->tile = CB.c[k].tile;
        CB.fr[i].n++;
    }
    return i;
}

/* An animation of Aria's common frame set ({u16 count, u16 flags}, then {u8 frame, u8 frames shown, u16}) for one of
 * Aria's rows, as instance `inst`: its entries' frame slots and lengths. */
static u32 anim_prep(u32 inst, const u8 *a, u32 var, u32 loop)   /* a part: 1 once all its entries are done */
{
    u32 n = a[0] | a[1] << 8, i, j, made = 0;
    struct CbAnim *an = &CB.a[inst];
    if (n > CB_ENTRIES)
        n = CB_ENTRIES;
    an->n = (u8)n, an->loop = (u8)loop;
    for (i = CB.prepE; i < n; i++) {
        for (j = 0; j < i && a[4 + 4 * j] != a[4 + 4 * i]; j++)   /* a frame met before: its slot again */
            ;
        if (j < i) {
            an->frm[i] = an->frm[j];
        } else {
            if (made == CB_PREP_FRAMES)
                break;
            an->frm[i] = (u8)frame_slot(a[4 + 4 * i], var, inst);
            made++;
        }
        an->dur[i] = a[5 + 4 * i] ? a[5 + 4 * i] : 1;
    }
    CB.prepE = (u8)(i < n ? i : 0);
    return i >= n;
}

/* One frame of an animation on: 0 past its end (a looping one starts again). */
static u32 anim_next(u32 inst, u8 *e, u8 *left)
{
    const struct CbAnim *an = &CB.a[inst];
    if (--*left)
        return 1;
    if (++*e >= an->n) {
        if (!an->loop)
            return 0;
        *e = 0;
    }
    *left = an->dur[*e];
    return 1;
}

static void build_palette(u32 rows)
{
    static const u8 order[15] = {8, 9, 10, 2, 3, 4, 5, 6, 7, 11, 12, 13, 14, 15, 1};
    u32 o, v, i, c, r, best, bd, d, n[2] = {1, 1};
    s32 dr, dg, db;
    u16 *pal;
    CB.maxErr2 = 0;
    for (v = 0; v < 4; v++)                          /* two rows: Aria's 6 and 7 in the first slot's, 8 and 9 in the
                                                      * second's (rows 15 and 14 with slots 7 and 6) */
        CB.rowOf[v] = (u8)(rows == 2 && v >= 2 ? 1 : 0);
    for (o = 0; o < 15; o++)
        for (v = 0; v < 4; v++) {
            if (!(CB.mask[v] >> order[o] & 1))
                continue;
            r = CB.rowOf[v];
            pal = CB.pal[r];
            c = aria_row(v)[order[o]];
            for (i = 1; i < n[r] && pal[i] != c; i++)
                ;
            if (i < n[r]) {
                CB.map[v][order[o]] = (u8)i;
                continue;
            }
            if (n[r] < 16) {
                pal[n[r]] = (u16)c;
                CB.map[v][order[o]] = (u8)n[r]++;
                continue;
            }
            for (i = 1, best = 1, bd = 0xFFFF; i < 16; i++) {
                dr = (s32)(c & 31) - (s32)(pal[i] & 31);
                dg = (s32)(c >> 5 & 31) - (s32)(pal[i] >> 5 & 31);
                db = (s32)(c >> 10 & 31) - (s32)(pal[i] >> 10 & 31);
                d = (u32)(dr * dr + dg * dg + db * db);
                if (d < bd)
                    bd = d, best = i;
            }
            CB.map[v][order[o]] = (u8)best;
            if (bd > CB.maxErr2)
                CB.maxErr2 = (u16)bd;
        }
    CB.palN = (u8)(n[0] + (rows == 2 ? n[1] - 1 : 0));
    for (r = 0; r < 2; r++)
        for (i = n[r]; i < 16; i++)
            CB.pal[r][i] = 0;
}

static void put_cells(u32 from, u32 to)            /* each cell's tiles, its colours put on its row's */
{
    u32 i, ty, tx, b, w;
    const u8 *src, *m;
    volatile u16 *dst;
    for (i = from; i < to && i < CB.cells; i++) {
        u32 key = CB.c[i].key, sx = key & 0xFF, sy = key >> 8 & 0xFF, wh = key >> 16 & 0xFF;
        m = CB.map[key >> 24];
        w = wh & 15;
        for (ty = 0; ty < (wh >> 4); ty++)
            for (tx = 0; tx < w; tx++) {
                src = soma_pk_aria_common + 32 * (((sy >> 3) + ty) * 16 + (sx >> 3) + tx);
                dst = (volatile u16 *)(OBJ_VRAM + 32 * (CB.c[i].tile + 32 * ty + tx));
                for (b = 0; b < 32; b += 2)
                    *dst++ = (u16)(m[src[b] & 15] | m[src[b] >> 4] << 4 | m[src[b + 1] & 15] << 8 | m[src[b + 1] >> 4] << 12);
            }
    }
}

static const u8 KIND_VAR[4] = {1, 0, 2, 3};          /* soul type (red, blue, yellow, ability) -> Aria row 7, 6, 8, 9 */

/* P9: the sprite graphics slots (OBJ tiles 0x200 + 0x40 s, row 8 + s) the room's set leaves free, a bit a slot. A
 * sprite's graphics fill its slot and, when longer, the slots after it (mf SpriteLoadSpriteset: sSpritesGraphicsLength
 * bytes from VRAM_OBJ + 0x4000 + slot * 0x800, and as many rows of palette), as combat.c's lv_free_slot (the LEVEL UP
 * sign's) counts them. Until P9 only the slot each sprite starts in was tested, so the long graphics of Main Deck room
 * 69's animals (slots 4-7), of Sector 4 room 6's and room 28's sprites in slot 6 (6-7) were drawn over (m8-soma-pickups.md
 * 19). An entry the set loads nothing for (its slot 8, kept as 0) counts from slot 0: never a free slot lost above it
 * (no graphics is 7 slots long). */
extern const u32 sa_f_sSpritesGraphicsLength[];     /* lane E's symbol: by sprite id - 0x10, bytes */
/* Lane PC, batch 14 (docs/design/m15-playtest-seed.md 8; the lead, 2026-11-26: "Charge Core boss had a broken
 * graphic"): a few sprites load another sprite's graphics at run time into graphics slot 0 onwards, and its colours
 * into OBJ row 8 onwards (mf SpriteLoadGfx(id, 0, ...), SpriteLoadPal(id, 0, ...)): a boss's Core-X appearing or a
 * boss forming. The set does not hold those slots, so a canister stood in one: the Charge Core Arena's (Sector 1 room
 * 40) spot took slot 1 and wrote its tiles and colours over the Charge Beam Core-X's (slots 0-4, rows 8-12) when the
 * Chozo statue turned into it. A set holding such a sprite now counts the loaded sprite's slots from 0 as taken. By
 * set sprite: the sprite whose graphics it loads (read in mf: chozo_statue.c, core_x.c CoreXAbilitySpawningBoss (8
 * rows: the boss's whole sheet), arachnus.c, nettori.c, nightmare.c, ridley.c, ridley_pre_spawn.c, serris.c,
 * scientist.c, sa_x_monster.c, box_2.c, omega_metroid.c, ice_beam_ability.c); every palette loaded there has no more
 * rows than its graphics has slots. SOMA_MUT_PK_LOADERS: the set alone, as before. */
static const u8 SET_LOADS[][2] = {
    {0x52, 0x56},           /* PSPRITE_CHOZO_STATUE: the Charge Beam Core-X */
    {0x3F, 0x3A},           /* PSPRITE_MORPH_BALL_ABILITY: Arachnus forming */
    {0x44, 0x4B},           /* PSPRITE_HIGH_JUMP_ABILITY: Zazabi forming */
    {0x3A, 0x3F},           /* PSPRITE_ARACHNUS: its Core-X */
    {0x54, 0x58},           /* PSPRITE_NETTORI: the Plasma Beam Core-X */
    {0xCE, 0x48},           /* PSPRITE_NIGHTMARE: the Gravity Suit Core-X */
    {0xCB, 0x49},           /* PSPRITE_RIDLEY: the Screw Attack Core-X */
    {0xCC, 0xCB},           /* PSPRITE_PRE_SPAWN: Ridley */
    {0xA6, 0x45},           /* PSPRITE_SERRIS: the Speed Booster Core-X */
    {0x53, 0x57},           /* PSPRITE_SCIENTIST: the Wide Beam Core-X */
    {0xC1, 0xC2},           /* PSPRITE_SA_X_MONSTER: the Ice Beam Core-X */
    {0x55, 0x59},           /* PSPRITE_BOX_2: the Wave Beam Core-X */
    {0xC3, 0xC4},           /* PSPRITE_OMEGA_METROID: the gunship's end (and the Ice Beam ability, shorter) */
    {0x4D, 0xC9},           /* PSPRITE_ICE_BEAM_ABILITY: the SA-X's cutscene (as long as itself) */
};
/* Lane G, batch 16 (docs/design/m14-foreign-items.md 15; the lead, 2026-11-27: "a bad canister graphic in ...
 * Arachnus arena"): a loader's slots count while the loader or the sprite it loads lives (a primary sprite of either
 * id in mf gSpriteData), not for good: once Arachnus is beaten its arena's Morph Ball sprite (0x3F) is gone from the
 * room's first frame (measured, tools/spikes/station-pictures/arachnus.py) and the arena's seven other slots are free,
 * where the static count left its canister none at all (P6's BG picture, the lead's bad graphic). Before and during
 * the fight the loads still count (the Charge Core Arena's statue lives until it turns into its Core-X: its canister
 * stays out of slots 0-4 as before). SOMA_MUT_PK_LOADERS_STATIC: counted for good, as lane PC built it. */
static u32 loader_live(u32 a, u32 b)
{
    u32 i, id;
    volatile u8 *s;
#ifdef SOMA_MUT_PK_LOADERS_STATIC
    return 1;
#endif
    for (i = 0; i < 24; i++) {
        s = SPRITES + 0x38 * i;
        if (!(s[0] & 1) || (s[0x2A] & 0x80))         /* not there, or a secondary sprite (mf SP_SECONDARY_SPRITE) */
            continue;
        id = s[0x1D];
        if (id == a || id == b)
            return 1;
    }
    return 0;
}

static u32 loader_slots(void)                       /* the slots a live loader of the room's set takes or will take */
{
    u32 i, j, s, n, used = 0;
#ifdef SOMA_MUT_PK_LOADERS
    return 0;
#endif
    for (i = 0; i < 15; i++)
        for (j = 0; j < sizeof SET_LOADS / sizeof SET_LOADS[0]; j++)
            if (SET_LOADS[j][0] == SET_IDS[i] && loader_live(SET_LOADS[j][0], SET_LOADS[j][1])) {
                n = (sa_f_sSpritesGraphicsLength[SET_LOADS[j][1] - 0x10] + 0x7FF) >> 11;
                for (s = 0; s < n && s < 8; s++)
                    used |= 1u << s;
            }
    return used;
}

static u32 set_free_slots(void)
{
    u32 i, s, used = 0;
    for (i = 0; i < 15; i++) {
        u32 id = SET_IDS[i], first = SET_SLOTS[i] & 7, n;
        if (id == DEBUG_ID || id < 0x10)
            continue;
#ifdef SOMA_MUT_PK_SLOT7                /* the soma-canister-slots check's breakage: the slot it starts in only, as before */
        n = 1;
#else
        n = (sa_f_sSpritesGraphicsLength[id - 0x10] + 0x7FF) >> 11;
#endif
        for (s = first; s < first + n && s < 8; s++)
            used |= 1u << s;
    }
    used |= loader_slots();
    return ~used & 0xFF;
}

/* The two highest free slots (SLOT_A, SLOT_B as CB.slots packs them; 0xF none), 0xFF when none is free. */
static u32 pick_slots(void)
{
    u32 f = set_free_slots(), s, a = 0xF, b = 0xF;
    for (s = 8; s-- > 0;)
        if (f >> s & 1) {
            if (a == 0xF)
                a = s;
            else if (b == 0xF)
                b = s;
        }
    return a == 0xF ? 0xFF : (b << 4 | a);
}

static void cb_prep(void);

/* The kinds (a bit each, Aria's row less 6) of the souls a spot gives. */
static u32 cb_kinds(const u8 *t, u32 n)
{
    u32 i, m = 0;
    for (i = 0; i < n; i++)
        if (t[2 * i] >= 4 && t[2 * i] <= 7)
            m |= 1u << KIND_VAR[t[2 * i] - 4];
    return m;
}

/* The preparation's jobs for the kinds of mask m: the puffs, the burst, each kind's soul, each kind's sparkle, the
 * colours, the cells' tiles. In that order (P9) so that in a room whose set leaves one slot (64 tiles) the cells that
 * do not fit are the last kinds' sparkles (Sector 3 room 19, three kinds: 12 cells), never a soul, a puff or the burst. */
static void cb_jobs(u32 m)
{
    u32 v;
    CB.nJobs = 0;
    CB.jobs[CB.nJobs++] = JOB_PUFF << 4;
    CB.jobs[CB.nJobs++] = JOB_BURST << 4;
    for (v = 0; v < 4; v++)
        if (m >> v & 1)
            CB.jobs[CB.nJobs++] = (u8)(JOB_SOUL << 4 | v);
    for (v = 0; v < 4; v++)
        if (m >> v & 1)
            CB.jobs[CB.nJobs++] = (u8)(JOB_TRAIL << 4 | v);
    CB.jobs[CB.nJobs++] = JOB_PAL << 4;
    CB.jobs[CB.nJobs++] = JOB_CELLS << 4;
    CB.cells = 0;
    CB.prep = 1, CB.prepAt = 0, CB.prepE = 0;
}

/* At the room's load (soma_pk_room_pictures; the screen is dark, no frame to keep): every job but the tiles done for the
 * kinds of the room's canisters, with slots 6 and 7 (whether the room's set leaves slot 6 is known only once its
 * sprites are loaded: cb_start checks it). */
static void cb_room(void)
{
    u32 k, idx, m = 0;
    CB.on = 0, CB.ready = 0;
    for (k = 0; k < 3; k++) {
        idx = ROOM_TANKS[4 * k + 2];
        if (idx < soma_pk_count && soma_pk_pic[idx] >= PIC_CANISTER)
            m |= cb_kinds(soma_pk_things + 2 * soma_pk_minor[2 * idx], soma_pk_minor[2 * idx + 1]);
    }
    if (!m)
        return;
    CB.slots = SLOTS_DEFAULT;                        /* the room's set is not loaded yet: cb_start checks */
    cb_jobs(m);
    while (CB.prep && CB.jobs[CB.prepAt] >> 4 != JOB_CELLS)
        cb_prep();
    CB.ready = (u8)m;
    CB.readyAt = CB.prepAt;
}

/* From soma_pk_obtain, while Soma is the hero, at the touch of a spot the seed names (before its things are given). */
static void cb_start(u32 idx, const u8 *t, u32 n)
{
    u32 i, k, own, kind, slots;
#ifdef SOMA_MUT_PK_BREAK                /* the soma-canister-break check's breakage: no break, as before P7 */
    return;
#endif
    HT.seqHit = HT.fromHit;                          /* round 5: begun by a hit, or a touch */
    HT.fromHit = 0;
    if (idx >= soma_pk_count || soma_pk_pic[idx] < PIC_CANISTER || CB.on)
        return;
    slots = pick_slots();                            /* P9: none free (every slot the set's, Main Deck room 69 and */
    if (slots == 0xFF) {                             /* Sector 4 rooms 6 and 28): nothing drawn, the box as before P7 */
#ifndef SOMA_MUT_PK_SWING_NO_BREAK
        /* Lane PC, batch 15: a canister with no soul (the Charged Swing) breaks there too, in the two slots MARS's box
         * takes there at this touch: the set's box slot and the next, or 6 and 7 where the set has no box (mf
         * MessageBannerInit, SPRITE_GFX_SLOT_SPECIAL). The box is held until the break is over and then loads its
         * graphics and colours anew (cb_step), as it does anyway where the set has none. Batch 16 (the lead,
         * 2026-11-26: "Yes"): a soul canister too, its souls flying out as anywhere else. SOMA_MUT_PK_SOULS_NO_SLOT:
         * souls keep P9's rule there (no break), as before batch 16. */
#ifdef SOMA_MUT_PK_SOULS_NO_SLOT
        if (cb_kinds(t, n))
            return;
#endif
        slots = SLOTS_DEFAULT;
        for (i = 0; i < 15; i++)
            if (SET_IDS[i] == BANNER_ID && (SET_SLOTS[i] & 7) < 7) {
                slots = (SET_SLOTS[i] & 7) << 4 | ((SET_SLOTS[i] & 7) + 1);
                break;
            }
#else
        return;
#endif
    }
    CB.n = 0;
    for (i = 0; i < n && CB.n < CB_SOULS; i++) {
        kind = t[2 * i];
        if (kind < 4 || kind > 7)
            continue;
        {
            u32 ix = t[2 * i + 1] - (kind == 5 && t[2 * i + 1] ? 1 : 0);   /* m9: a blue soul at byte - 1 (give) */
            own = nib(0x10 + OWN[kind], ix) + (OWN2[kind] ? nib(0x10 + OWN2[kind], ix) : 0);
        }
        k = CB.n++;
        CB.s[k].st = 0, CB.s[k].var = KIND_VAR[kind - 4], CB.s[k].isNew = own == 0;
#if AOF_ONE_POOL
        if (kernel_hero_active() == KERNEL_HERO_SAMUS)
            CB.s[k].isNew = 1;           /* lane D: Samus takes his souls into the foreign record: new to her */
#endif
        CB.s[k].launch = (u8)(SOUL_GAP * k), CB.s[k].age = 0, CB.s[k].out = 0;
    }
    /* Lane PC, batch 15 (docs/design/m15-playtest-seed.md 10; the lead, 2026-11-26: taking the Charged Swing's canister
     * breaks it open, as a soul canister breaks, with no soul flying out): a canister holding no soul (the station's
     * table's swing, section 7's whole canister) breaks too: the break's puffs and song, no soul.
     * SOMA_MUT_PK_SWING_NO_BREAK: no break for it, as before. */
#ifdef SOMA_MUT_PK_SWING_NO_BREAK
    if (!CB.n)
        return;
#endif
    CB.launched = CB.arrived = CB.puffs = CB.bursts = CB.held = CB.heldFrames = 0;
    CB.sparks = CB.t = CB.timeouts = CB.pending = 0;
    CB.banner = CB.slot = 0xFF;
    for (i = 0; i < CB_PUFFS; i++)
        CB.p[i].on = 0;
    for (i = 0; i < CB_SPARKS; i++)
        CB.k[i].on = 0;
    for (i = 0; i < CB_SOULS; i++)
        CB.b[i].on = 0;
    CB.rng = 0x1B0CB175u ^ (u32)sa_gFrameCounter8Bit << 16 ^ (u32)LAST_TANK[2] << 8 ^ LAST_TANK[3];
    CB.bx = (s32)(LAST_TANK[2] * 16 + 8) << 16;
    CB.by = (s32)(LAST_TANK[3] * 16 + 8) << 16;
    for (k = 0; k < 3; k++)
        if (ROOM_TANKS[4 * k + 2] == idx && (PX.slots & (1u << k)))
            CB.slot = (u8)k;
    k = cb_kinds(t, n);
    if (CB.ready && slots == SLOTS_DEFAULT && (k & ~CB.ready) == 0) {
        CB.prep = 1, CB.prepAt = CB.readyAt, CB.prepE = 0;   /* made at the room's load: only the tiles are left */
    } else {
        CB.slots = (u8)slots;
        cb_jobs(k);                                  /* the rest over the next frames (cb_prep): the touch's frame */
    }                                                /* has little time left */
    CB.ready = 0;
    CB.starts++;
    CB.oamMax = 0;
    CB.on = 1;
}

/* The preparation, a part a frame (soma_pk_draw), before the break, so that no frame of Fusion's runs late: the jobs
 * cb_start listed (each kind's soul and sparkle animations, the puffs', the burst's), CB_PREP_FRAMES new frames a
 * frame (the cells of a frame met for another kind are not read again); then the colours; then the cells' tiles,
 * CB_PUT_CELLS a frame. Then 0: the break on the next frame. */
static void cb_prep(void)
{
    u32 j = CB.jobs[CB.prepAt], v = j & 15, done = 1;
    if (CB.prepAt == 0 && CB.prepE == 0 && !CB.cells) {
        u32 i;
        for (i = 0; i < 4; i++)
            CB.used[i] = 0, CB.mask[i] = 0;
        for (i = 0; i < CB_INST; i++)
            CB.a[i].fail = 0;
        CB.frames = CB.parts = CB.failed = 0;
    }
    switch (j >> 4) {
    case JOB_SOUL:
        done = anim_prep(I_SOUL + v, anim_of(ANIM_SOUL), v, 1);
        break;
    case JOB_TRAIL:
        done = anim_prep(I_TRAIL + v, ptr_at(soma_pk_aria_particles + 8 * PARTICLE_TRAIL + 4), v, 0);
        break;
    case JOB_PUFF:
        done = anim_prep(I_PUFF, anim_of(ANIM_PUFF), 1, 0);      /* the puffs: Aria's row 7 */
        break;
    case JOB_BURST:
        done = anim_prep(I_BURST, anim_of(ANIM_BURST), 0, 0);    /* the burst: row 6 */
        break;
    case JOB_PAL:
        build_palette(SLOT_B < 8 ? 2 : 1);
        break;
    default:                                         /* JOB_CELLS */
        put_cells(CB.prepE, CB.prepE + CB_PUT_CELLS);
        CB.prepE += CB_PUT_CELLS;
        done = CB.prepE >= CB.cells;
        if (done)
            CB.prepE = 0;
        break;
    }
    if (done && ++CB.prepAt >= CB.nJobs)
        CB.prep = 0;
}

static void cb_song(u32 id)
{
    soma_snd_id(id);
    CB.lastSong = (u16)id;
    CB.songs++;
}

static void cb_spark(const struct CbSoul *s)        /* cvaos sub_080446D4's sparkle */
{
    u32 i;
    s32 v;
    struct CbSpark *k;
    for (i = 0; i < CB_SPARKS && CB.k[i].on; i++)
        ;
    if (i == CB_SPARKS)
        return;
    k = &CB.k[i];
    k->x = s->x + (s32)(cb_rand() & 0x1FFFFF) - 0x100000;
    k->y = s->y + (s32)(cb_rand() & 0x1FFFFF) - 0x100000;
    v = s->vx;
    k->ax = (v < 0 ? v + 0x3F : v) >> 6;
    v = s->vy;
    k->ay = (v < 0 ? v + 0x3F : v) >> 6;
    v = -s->vx;
    k->vx = (v < 0 ? v + 3 : v) >> 2;
    v = -s->vy;
    k->vy = (v < 0 ? v + 3 : v) >> 2;
    k->var = s->var, k->e = 0, k->left = CB.a[I_TRAIL + s->var].dur[0], k->on = 1;
    CB.sparks++;
}

static volatile u8 *cb_banner(void)
{
    u32 i;
    volatile u8 *s;
    if (CB.banner == 0xFF)
        for (i = 0; i < 24; i++) {
            s = SPRITES + 0x38 * i;
            if ((s[0] & 1) && s[0x1D] == BANNER_ID) {
                CB.banner = (u8)i;
                break;
            }
        }
    if (CB.banner == 0xFF)
        return 0;
    s = SPRITES + 0x38 * CB.banner;
    return (s[0] & 1) && s[0x1D] == BANNER_ID ? s : 0;
}

/* MARS's box (mf MessageBanner, spawned at the touch) is held before it loads its graphics (pose 1, workY 9 not yet
 * counted: they take sprite slots 6 and 7 and rows 14 and 15, ours) or before it pops up (pose 2, work1 8 not yet
 * counted), and given its pose back once the last particle is gone (cb_step): then it runs as before. */
static volatile u8 *cb_hold(void)
{
    volatile u8 *bn = cb_banner();
    if (bn && CB.held == 0 && ((bn[0x24] == BANNER_GFX && bn[6] == 9 && !bn[7])
                               || (bn[0x24] == BANNER_POPUP && bn[0x2E] == 8))) {
        CB.heldPose = bn[0x24];
        bn[0x24] = BANNER_HOLD;
        CB.held = 1;
    }
    if (CB.held == 1 && CB.heldFrames < 255)
        CB.heldFrames++;
    return bn;
}

static void cb_step(void)
{
    s32 hx = (s32)(F_XPOS >> 2) << 16, feet = (s32)(F_YPOS >> 2) << 16, sx, sy;
    u32 i, in, busy = 0;
    struct CbSoul *s;
    volatile u8 *bn;

    if (CB.pending) {
        cb_song(CB.pending);
        CB.pending = 0;
    }
    if (CB.t == 0) {                                 /* the break: P6's picture of the canister gone, Aria's song */
        if (CB.slot < 3 && (PX.slots & (1u << CB.slot))) {
            volatile u32 *d = (volatile u32 *)(TANK_VRAM + 0x80 * CB.slot);
            PX.broken |= (u8)(1u << CB.slot);
            for (i = 0; i < 32; i++)
                d[i] = 0;
        }
        cb_song(SONG_BREAK);
    }
    for (i = 0; i < CB_PUFFS; i++)                   /* the puffs made before rise */
        if (CB.p[i].on) {
            CB.p[i].y -= 0x8000;
            CB.p[i].on = (u8)anim_next(I_PUFF, &CB.p[i].e, &CB.p[i].left);
        }
    if ((CB.t & 1) && CB.t <= CB_PUFF_LAST && CB.puffs < CB_PUFFS) {   /* cvaos sub_08044840 state 1, sub_0806D5C0 */
        struct CbPuff *q = &CB.p[CB.puffs++];
        q->x = CB.bx + (s32)(cb_rand() & 0x7FFFF) - 0x40000;
        q->y = CB.by + (s32)(cb_rand() & 0x7FFFF) - 0x40000;
        q->hf = (u8)(cb_rand() & 1);
        q->e = 0, q->left = CB.a[I_PUFF].dur[0], q->on = 1;
    }
    for (i = 0; i < CB_SPARKS; i++)
        if (CB.k[i].on) {
            struct CbSpark *k = &CB.k[i];
            k->x += k->vx, k->y += k->vy;
            k->vx += k->ax, k->vy += k->ay;
            k->on = (u8)anim_next(I_TRAIL + k->var, &k->e, &k->left);
        }
    for (i = 0; i < CB_SOULS; i++)
        if (CB.b[i].on)
            CB.b[i].on = (u8)anim_next(I_BURST, &CB.b[i].e, &CB.b[i].left);
    for (i = 0; i < CB.n; i++) {
        s = &CB.s[i];
        if (s->st == 0 && CB.t >= s->launch) {       /* cvaos sub_0804459C: away from where he struck it */
            s->x = CB.bx, s->y = CB.by + 0x80000;
            s32 from = CB.bx - (F_DIR & 0x20 ? -HIT_REACH : HIT_REACH);   /* he stands at it: where Aria's Soma
                                                                          * stood, HIT_REACH behind him (16.3) */
            if (HT.seqHit && (hx - CB.bx > HIT_REACH || CB.bx - hx > HIT_REACH))
                from = hx;                           /* round 5: struck from further off, away from where he is */
            s->ang = (u16)((aim(s, from, feet - 0x80000 - (s32)((cb_rand() & 0x7F) << 12)) + 0x8000) & 0xFFFF);
            s->turn = 0, s->spd = 0x30000, s->d = 200, s->age = 0, s->st = 1;
            s->e = 0, s->left = CB.a[I_SOUL + s->var].dur[0];
            CB.launched++;
        } else if (s->st == 1) {
            anim_next(I_SOUL + s->var, &s->e, &s->left);
        }
        if (s->st != 1)
            continue;
        s->ang = (u16)turn_to(s, hx, feet - 0x100000, s->ang, s->turn);   /* cvaos sub_080446D4 */
        s->turn = (u16)(s->turn + 0x2A > 0x4000 ? 0x4000 : s->turn + 0x2A);
        s->spd = s->spd + 0x1800 > 0x80000 ? 0x80000 : s->spd + 0x1800;
        s->vx = (aria_sin(s->ang + 0x4000) >> 8) * (s->spd >> 8);
        s->vy = (aria_sin(s->ang) >> 8) * (s->spd >> 8);
        s->x += s->vx, s->y += s->vy;
        sx = s->x >> 16, sy = s->y >> 16;
        in = sx - (hx >> 16) < SOMA_HALF_W + 8 && (hx >> 16) - sx < SOMA_HALF_W + 8
            && sy - 8 < (feet >> 16) && sy + 8 > (feet >> 16) - SOMA_H;
        if (!in)
            s->out = 1;
        if (!(s->d & 1))
            cb_spark(s);
        s->d--;
        s->age++;
        if ((in && s->out) || s->age > CB_TIMEOUT) { /* taken (cvaos sub_080441F8) */
            if (!(in && s->out))
                CB.timeouts++;
            s->st = 2;
            CB.arrived++;
            CB.b[i].on = 1, CB.b[i].e = 0, CB.b[i].left = CB.a[I_BURST].dur[0];
            CB.bursts++;
            if (s->isNew) {
                cb_song(SONG_NEW);
                CB.pending = SONG_NEW2;
            } else {
                cb_song(SONG_HAD);
            }
        }
    }
    for (i = 0; i < CB_SOULS; i++)
        busy |= CB.b[i].on;
    for (i = 0; i < CB_PUFFS; i++)
        busy |= CB.p[i].on;
    for (i = 0; i < CB_SPARKS; i++)
        busy |= CB.k[i].on;
    bn = cb_hold();
    /* (batch 15: a break with no soul ends once its puffs are made and gone, not on its first frame) */
    if (CB.arrived == CB.n && !busy && !CB.pending && (CB.n || CB.t > CB_PUFF_LAST)) {
        if (bn && CB.held == 1 && bn[0x24] == BANNER_HOLD) {
            u32 g = bn[0x1F] & 7;                    /* the box's graphics slot (two slots) */
            bn[0x24] = CB.heldPose;
            if (CB.heldPose == BANNER_POPUP && (g == SLOT_A || g == SLOT_B || g + 1 == SLOT_A || g + 1 == SLOT_B)) {
                bn[0x24] = BANNER_GFX;               /* batch 15: the break drew in its loaded slots: load them anew */
                bn[6] = 9, bn[7] = 0;                /* (mf MessageBanner workY: its graphics' parts, counted down) */
            }
        }
        CB.held = 2;
        CB.releases++;
        if (PMT < 96)
            PMT = 96;                                /* MARS's own figure at the touch, until the box holds him */
        CB.on = 0;
    } else if (PMT < 30) {
        PMT = 30;
    }
    CB.t++;
}

static u32 cb_put(u32 slot, s32 x, s32 y, u32 inst, u32 e, u32 hf, u32 prio)
{
    u32 fs = CB.a[inst].frm[e], j, w, fl, row;
    s32 px, py;
    const struct CbPart *q;
    if (fs >= CB.frames)
        return slot;
    row = 8 + (CB.rowOf[inst < I_PUFF ? inst & 3 : inst == I_PUFF ? 1 : 0] ? SLOT_B : SLOT_A);
    q = &CB.pt[CB.fr[fs].first];
    for (j = 0; j < CB.fr[fs].n && slot < CB_OAM_LAST; j++, q++) {
        w = q->big ? 16 : 8;
        fl = q->flip;
        px = x + q->x, py = y + q->y;
        if (hf) {
            px = x - q->x - (s32)w;
            fl ^= 2;
        }
        if (px <= -(s32)w || px >= 240 || py <= -(s32)w || py >= 160)
            continue;
        sa_gOamData[4 * slot] = (u16)((u32)py & 0xFF);
        sa_gOamData[4 * slot + 1] = (u16)(((u32)px & 0x1FF) | (fl & 2 ? 1u << 12 : 0) | (fl & 1 ? 1u << 13 : 0)
                                          | (q->big ? 1u << 14 : 0));
        sa_gOamData[4 * slot + 2] = (u16)(q->tile | prio << 10 | row << 12);
        slot++;
    }
    return slot;
}

/* Round 4 (m8-soma-pickups.md 23): his box while it is up, once a frame (soma_pk_banner_frame, from the box's own
 * update): its fill, colour 15 of its row (the colour MessageBanner's text fields are filled with: mf
 * TextDrawMessageBanner's BitFill 0xFFFF), is a soul's kind's colour: Aria's own for that kind (its menu writes a soul's
 * name in it: soma_am_pal rows 8, 9 and 6 for red, blue and yellow, row 3 for the ability souls, colour 1) at half
 * brightness, so that Fusion's white text stays readable; given back when the box is gone. And the second page: when A
 * on the first page sets the box closing (pose 0x19), the pose goes back to 0x18 in the same update, held, and over the next
 * frames the second page is drawn as the box drew the first (both line buffers filled with 0xFFFF, MARS's RenderMessage
 * for each line, the buffers copied into the box's tiles); then A again closes it as before. */
#define BOX_STATIC    0x18
#define BOX_CLOSING   0x19
#define KEY_A_HELD    1
extern const u8 soma_am_pal[];                       /* Aria's menu palette record: BG rows from +4 */
extern volatile u16 sa_gButtonInput;
extern void soma_mars_render_message(u32 line, const volatile u16 **pp);   /* MARS RenderMessage (through our hook) */

static u32 box_colour(void)                          /* 0: Fusion's own (not a soul) */
{
    static const u8 ROW[4] = {8, 9, 6, 3};
    const u8 *t = soma_pk_things + 2 * PK.first, *c;
    u32 v;
    if (t[0] < 4 || t[0] > 7)
        return 0;
    c = soma_am_pal + 4 + 32 * ROW[t[0] - 4] + 2;
    v = c[0] | c[1] << 8;
    return 0x8000 | ((v >> 1) & 0x3DEF);             /* each 5-bit part halved */
}

static void box_copy(volatile u32 *d, const volatile u32 *s, u32 n)
{
    while (n--)
        *d++ = *s++;
}

/* From soma_pk_banner_entry, at the end of Fusion's MessageBanner (each frame of a box's update, whatever the game
 * draws: a major's box comes while Samus's drawing is off, gDisableDrawingSamusAndScrollingFlag, so his draw hook does
 * not run then). bn is gCurrentSprite, the box as its update leaves it (copied back to its slot after). */
static void defer_commit(void);
void soma_pk_banner_frame(volatile u8 *bn)
{
    volatile u16 *pal;
    u32 st = PK.page & 0x7F, slot, c;
    const volatile u16 *pp;
    if (!(PK.page & 0x80) || (bn[0x1E] >= 15 && bn[0x1E] <= 17))   /* not his box (a recharge pad's) */
        return;
    if (!(bn[0] & 1)) {                              /* its removal ended this frame: its row's colour 15 back */
        if (HT.defer & 2)                            /* round 5: a hit's taking's commit, if not yet */
            defer_commit();
        if (TX[126] < 16)
            OBJ_PAL[16 * TX[126] + 15] = TX[127];
        TX[126] = 0xFFFF;
        PK.page = 0;
        return;
    }
    slot = bn[0x1F] & 7;
    pal = OBJ_PAL + 16 * (8 + slot);
#ifndef SOMA_MUT_PK_BOX
    if ((c = box_colour()) != 0 && bn[0x24] >= BANNER_POPUP && bn[0x24] != BANNER_HOLD) {
        if (TX[126] != 8 + slot) {
            TX[126] = (u16)(8 + slot);
            TX[127] = pal[15];
        }
        pal[15] = (u16)(c & 0x7FFF);
    }
#else
    (void)c;
#endif
    if (st == 1 && bn[0x24] == BOX_CLOSING) {
        bn[0x24] = BOX_STATIC;
        st = 2;
    }
    if (st >= 2 && st <= 6)
        *(volatile u16 *)(bn + 6) = 600;             /* its wait (workY): held while the page is drawn */
    switch (st) {
    case 2:
        message_page();
        {
            volatile u32 *b = (volatile u32 *)0x02000000;
            u32 i;
            for (i = 0; i < 0x1000 / 4; i++)
                b[i] = 0xFFFFFFFFu;                  /* both lines' buffers, as mf TextDrawMessageBanner stages 7, 6 */
        }
        break;
    case 3:
        PK.pending = 1;
        pp = TX;
        soma_mars_render_message(1, &pp);
        break;
    case 4:
        PK.pending = 1;
        pp = TX;
        soma_mars_render_message(2, &pp);
        break;
    case 5:
        box_copy((volatile u32 *)(OBJ_VRAM + 0x4000 + 0x800 * slot), (const volatile u32 *)0x02000000, 0xE0);
        box_copy((volatile u32 *)(OBJ_VRAM + 0x4400 + 0x800 * slot), (const volatile u32 *)0x02000400, 0xE0);
        break;
    case 6:
        box_copy((volatile u32 *)(OBJ_VRAM + 0x4800 + 0x800 * slot), (const volatile u32 *)0x02000800, 0xE0);
        box_copy((volatile u32 *)(OBJ_VRAM + 0x4C00 + 0x800 * slot), (const volatile u32 *)0x02000C00, 0xE0);
        *(volatile u16 *)(bn + 6) = 20;
        break;
    case 7:                                          /* the A that turned the page: let go before it may close */
        if (sa_gButtonInput & KEY_A_HELD) {
            if (*(volatile u16 *)(bn + 6) < 2)
                *(volatile u16 *)(bn + 6) = 2;
            st--;
        } else if (TX[125] & 0x100) {
            st = 0;                                  /* more lines: the next A turns again (st 1 below) */
        }
        break;
    default:
        break;
    }
    if (st <= 7 && (st >= 2 || (st == 0 && (PK.page & 0x7F) == 7)))
        st++;
    PK.page = (u8)(0x80 | st);
}

/* Round 4, P12 (m8-soma-pickups.md 25; the lead, 2026-11-18: "The canister graphic is weird looking. If you're not
 * able to reproduce the actual canister, then maybe something else that matches the Red/Blue/Yellow/Gray of each soul?";
 * 2026-11-19: "add the canister graphic (color coded) - I've noticed that many item check locations are only 1 tile, so
 * let me know if the canister is too big and looks off"). P6 drew the canister's upper half into the tank's BG block in
 * the spare row's colours (Aria's row 6: an orange blob). Now it is drawn whole, 16 x 32, as Aria draws it (cvaos
 * sub_08044980, measured in 00-05 by the soma-pickup-pictures check): its body, the 8 x 32 column of Aria's common sheet
 * at row 8, column 9, in Aria's OBJ row 8, drawn twice (the left half flipped), its foot on the spot block's foot (so it
 * rises a block above the spot); its soul, the 16 x 16 cell at rows 5-6, columns 9-10, in front of it one row down,
 * turning: 2 px to the left, then 2 px to the right mirrored, two frames each (Aria's, measured frame by frame in 00-05
 * by soma-pickup-pictures: offsets (-2, 1) unflipped and (2, 1) flipped); the soul in its
 * kind's colours (Aria's rows 6-9), and in turn in each kind the canister holds, 64 frames each (**Reading**: "color
 * coded" for a canister of several kinds). As sprites: eight tiles in the lowest sprite graphics slot the room's set
 * leaves free (set_free_slots; the highest are the LEVEL UP sign's, Shadow Knight's and the break's), as two 8 x 16
 * cells a half (a slot holds two tile rows), and that slot's palette row (8 + slot): the body's six colours at their own
 * indices, the soul's four on free ones (the colours exact). Its tank's BG tiles are blank meanwhile (soma_pk_anim). Not
 * drawn while the spot is hidden (its BG1 block not yet MARS's alternate metatile), once taken (BG1 0) or broken (P7).
 * A room whose set takes every slot keeps P6's picture. The tiles are put again every 16 frames (MARS's box and his
 * menu may load their own there), the colours every frame. */
#define CN_TILES      8
static void cn_room(u32 k, u32 idx, const u8 *m)
{
    const u8 *t = soma_pk_things + 2 * soma_pk_minor[2 * idx];
    u32 kinds = cb_kinds(t, soma_pk_minor[2 * idx + 1]), v;
#ifdef SOMA_MUT_PK_CAN_BG               /* the soma-pickup-pictures check's breakage: P6's picture, as before */
    return;
#endif
    /* Lane PC, batch 14 (docs/design/m15-playtest-seed.md 7; the lead, 2026-11-26: "There was a broken charged swing
     * canister pre-Mega X E-tank check in sector 6"): a canister picture holding no soul, the seed's Charged Swing at
     * a tank spot (tools/soma_pickups.py picture: the ability canister's), had no kind here and kept P6's half
     * canister at every spot. It stands whole in the kind its picture names. SOMA_MUT_PK_SWING_HALF: as before. */
#ifndef SOMA_MUT_PK_SWING_HALF
    if (!kinds && soma_pk_pic[idx] >= PIC_CANISTER && soma_pk_pic[idx] < PIC_CANISTER + 4)
        kinds = 1u << KIND_VAR[soma_pk_pic[idx] - PIC_CANISTER];
#endif
    if (!kinds)
        return;
    for (v = 0; v < 4 && !(kinds >> v & 1); v++)
        ;
    CN.k = (u8)k, CN.kinds = (u8)kinds, CN.cur = (u8)v, CN.bx = m[3], CN.by = m[4];
    CN.slot = 0xFF, CN.t = 0, CN.entries = 0;
    CN.on = 1;
}

static const u8 *cn_cell(u32 r, u32 c) { return soma_pk_aria_common + 32 * (16 * r + c); }

static void cn_tile(u32 dst, const u8 *src, const volatile u8 *map)
{
    volatile u16 *d = (volatile u16 *)(OBJ_VRAM + 32 * dst);
    u32 b;
    for (b = 0; b < 32; b += 2)
        *d++ = (u16)(map[src[b] & 15] | map[src[b] >> 4] << 4 | map[src[b + 1] & 15] << 8 | map[src[b + 1] >> 4] << 12);
}

/* Lane G, batch 16 (docs/design/m14-foreign-items.md 15; the lead, 2026-11-27: "There was a bad canister graphic in
 * the following rooms: Arachnus arena, Under lava in Sector 1, above lava in Sector 3 bottom right corner"). Struct Cn
 * drew one canister a room, the first of its tank slots; every other canister of the room (Lava Lake's Siren beside
 * its Cockatrice, Sova Processing's Man-Eater beside its Biphron) kept P6's BG picture, the canister halved in the
 * icons' colours. Now every canister of the room stands whole, as the lead decided on 2026-11-19 ("Keep it whole"), in
 * the one graphics slot: the body's tiles are shared; the soul's tiles are there twice, the second set on the next
 * four free indices of the slot's row (cn_smap_b), so that two kinds show at once in their own colours (the first
 * standing canister's kind on the first set, another kind on the second). A third kind at once (three canisters of
 * three kinds, or several kinds turning) shows the first set's colours until its turn. While a break draws in the
 * canister's slot (a room with one free slot) the others stand aside, as for a box. Struct Cn keeps the room's first
 * canister (k, its block, its kinds) and the shared slot; the others are read from the room (RoomTanks, MARS's minor
 * table, the station's table) each frame. SOMA_MUT_PK_ONE_CANISTER: the first only, as before. */
static u32 cn_kinds_k(u32 k)                         /* the kinds of room slot k's canister, 0 none */
{
    u32 idx = ROOM_TANKS[4 * k + 2], kinds;
    if (idx >= soma_pk_count || soma_pk_pic[idx] < PIC_CANISTER)
        return 0;
    kinds = cb_kinds(soma_pk_things + 2 * soma_pk_minor[2 * idx], soma_pk_minor[2 * idx + 1]);
#ifndef SOMA_MUT_PK_SWING_HALF
    if (!kinds && soma_pk_pic[idx] < PIC_CANISTER + 4)
        kinds = 1u << KIND_VAR[soma_pk_pic[idx] - PIC_CANISTER];
#endif
    return kinds;
}

static u32 cn_kind_at(u32 kinds, u32 t)              /* the kind shown at frame t: each in turn, 64 frames each */
{
    u32 n = 0, v, i;
    for (v = 0; v < 4; v++)
        n += kinds >> v & 1;
    if (!n)
        return 0;
    for (i = (t >> 6) % n, v = 0; v < 4; v++)
        if (kinds >> v & 1) {
            if (!i)
                return v;
            i--;
        }
    return 0;
}

static u32 cn_whole(u32 k)                           /* room slot k's canister is one Cn draws whole (with a slot) */
{
#ifdef SOMA_MUT_PK_ONE_CANISTER
    if (k != CN.k)
        return 0;
#endif
    return HT.cans >> k & 1;
}

/* Room slot k's canister stands this frame (drawn whole, not broken nor breaking, its spot revealed and not taken):
 * 1 and its block. */
static u32 cn_stands(u32 k, u32 *bx, u32 *by)
{
    const volatile u16 *bg1 = (const volatile u16 *)LAYERS[2];
    const u8 *m;
    u32 idx;
    if (!cn_whole(k) || (PX.broken >> k & 1) || (CB.on && !CB.prep && CB.slot == k))
        return 0;
    idx = ROOM_TANKS[4 * k + 2];
    if (idx >= soma_pk_count)
        return 0;
    m = MINORS + 16 * idx;
    if (bg1[m[4] * (LAYERS[3] & 0xFFFF) + m[3]] != ALT_META + k)
        return 0;
    *bx = m[3], *by = m[4];
    return 1;
}

static void cn_smap_b(u8 *mb)                        /* the soul's second set: the next free indices of the row */
{
    u32 i, n = 1, taken = CN.body | 1u;
    for (i = 0; i < 16; i++)
        if (CN.smap[i])
            taken |= 1u << CN.smap[i];
    for (i = 0; i < 16; i++) {
        mb[i] = 0;
        if (!CN.smap[i])
            continue;
        while (n < 16 && (taken >> n & 1))
            n++;
        mb[i] = (u8)(n < 16 ? n++ : CN.smap[i]);
    }
}

/* The slot and the colour maps (lane G: from cn_prep, so that a hidden canister has its slot from the room's first
 * frame on, and again while it has none, below). */
static void cn_choose(void)
{
    u32 f, s, i, b, used, n, k;
    {
        f = set_free_slots();
        for (s = 0; s < 8 && !(f >> s & 1); s++)
            ;
#ifndef SOMA_MUT_PK_CAN_NO_BANNER_SLOT  /* the soma-canister-hits check's breakage: P6's picture there, as before */
        /* Round 6's playtest batch (m8-soma-pickups.md 47; the lead, 2026-11-21: "The soul canister in animals had a
         * broken graphic", "The canister at the bottom middle of Eastern Reservoir ... is graphically wrong"): where the
         * room's set takes every slot (Main Deck room 69, Sector 4 rooms 6 and 28: soma-canisters' counts) P6's picture
         * stood in its place, half a canister in the icons' colours. Those sets hold the message box (sprite 0x21, two
         * slots); the canister takes the box's second slot instead, and stands aside while any box is up there
         * (cn_box_over), which loads its graphics and colours anew when it comes (mf MessageBannerGfxInit). */
        if (s == 8)
            for (i = 0; i < 15; i++)
                if (SET_IDS[i] == BANNER_ID && (SET_SLOTS[i] & 7) < 7) {
                    s = (SET_SLOTS[i] & 7) + 1;
                    break;
                }
#endif
        if (s == 8) {
            CN.slot = 0xFE;                          /* every slot the set's: P6's picture stays */
            return;
        }
        CN.slot = (u8)s;
        used = 0;
        for (i = 8; i < 12; i++)                     /* the body's colours */
            for (b = 0; b < 32; b++)
                used |= 1u << (cn_cell(i, 9)[b] & 15) | 1u << (cn_cell(i, 9)[b] >> 4);
        CN.body = (u16)(used & ~1u);
        for (i = 0; i < 16; i++)
            CN.smap[i] = 0;
        used = 0;
        for (i = 0; i < 4; i++)                      /* the soul's, each on an index the body leaves */
            for (b = 0; b < 32; b++) {
                const u8 *c = cn_cell(5 + (i >> 1), 9 + (i & 1));
                used |= 1u << (c[b] & 15) | 1u << (c[b] >> 4);
            }
        for (i = 1, n = 1; i < 16; i++)
            if (used >> i & 1) {
                while (n < 16 && (CN.body >> n & 1))
                    n++;
                CN.smap[i] = (u8)(n < 16 ? n++ : 0);
            }
        CN.copies = 0;
        for (k = 0; k < 3; k++)                      /* the BG pictures blank from now (soma_pk_anim keeps them so) */
            if (cn_whole(k)) {
                volatile u32 *d = (volatile u32 *)(TANK_VRAM + 0x80 * k);
                for (i = 0; i < 32; i++)
                    d[i] = 0;
            }
    }
}

/* The tiles (now and then) and the colours (each frame) of the slot chosen; kb the second set's kind (0xFF none).
 * 0: no slot. */
static u32 cn_prep(u32 kb)
{
    static const u8 ID[16] = {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15};
    u32 i, base;
    u8 mb[16];
    const u16 *rb, *rs;
    if (CN.slot == 0xFF)
        cn_choose();
    if (CN.slot >= 8)
        return 0;
    cn_smap_b(mb);
    base = 0x200 + 0x40 * CN.slot;
    if (!(CN.t & 15) || !CN.copies) {                /* body: upper column 0, lower column 1; soul: columns 2-3; the */
        cn_tile(base, cn_cell(8, 9), ID);            /* soul's second set: columns 4-5 (lane G) */
        cn_tile(base + 32, cn_cell(9, 9), ID);
        cn_tile(base + 1, cn_cell(10, 9), ID);
        cn_tile(base + 33, cn_cell(11, 9), ID);
        cn_tile(base + 2, cn_cell(5, 9), CN.smap);
        cn_tile(base + 3, cn_cell(5, 10), CN.smap);
        cn_tile(base + 34, cn_cell(6, 9), CN.smap);
        cn_tile(base + 35, cn_cell(6, 10), CN.smap);
        cn_tile(base + 4, cn_cell(5, 9), mb);
        cn_tile(base + 5, cn_cell(5, 10), mb);
        cn_tile(base + 36, cn_cell(6, 9), mb);
        cn_tile(base + 37, cn_cell(6, 10), mb);
        CN.copies++;
    }
    rb = aria_row(2);                                /* Aria's row 8 */
    rs = aria_row(CN.cur);
    for (i = 1; i < 16; i++) {
        if (CN.body >> i & 1)
            OBJ_PAL[16 * (8 + CN.slot) + i] = rb[i];
        if (CN.smap[i])
            OBJ_PAL[16 * (8 + CN.slot) + CN.smap[i]] = rs[i];
    }
    if (kb < 4) {
        rs = aria_row(kb);
        for (i = 1; i < 16; i++)
            if (mb[i])
                OBJ_PAL[16 * (8 + CN.slot) + mb[i]] = rs[i];
    }
    return 1;
}

/* Lane G: a break drawing in the canister's slot this frame (its cells take the free slots' tiles and rows). */
static u32 cn_break_over(void)
{
    if (!CB.on || CN.slot >= 8)
        return 0;
    if (SLOT_A == CN.slot || SLOT_B == CN.slot) {
        CN.copies = 0;                               /* (its tiles put again when the break is over) */
        return 1;
    }
    return 0;
}

/* Round 6's playtest batch (m8-soma-pickups.md 47; the lead, 2026-11-21: "Elfin Robe label has the wrong color"):
 * a message box (mf MessageBanner, sprite 0x21: MARS's, his, a recharge pad's) loads its graphics into two sprite
 * graphics slots and its colours into the first one's row (mf message_banner.c; the tank's at SPRITE_GFX_SLOT_SPECIAL,
 * 6) wherever the room's set leaves them, and a canister standing in the same room may hold the first of those slots
 * (Sector 4 room 38: the canister of row 86 in slot 6, Elfin Robe's box in slots 6 and 7; measured,
 * tools/spikes/soma-pickups/can_slots.py), its colours written over the box's every frame and its tiles every 16. While
 * a box is up over the canister's slot the canister stands aside (not drawn, nothing written); its tiles are put again
 * once the box has gone. 1 while it stands aside. */
static u32 cn_box_over(void)
{
    u32 i, g;
    volatile u8 *s;
#ifdef SOMA_MUT_PK_CAN_OVER_BOX         /* the soma-canister-hits check's breakage: the canister over the box, as before */
    return 0;
#endif
    if (CN.slot >= 8)
        return 0;
    for (i = 0; i < 24; i++) {
        s = SPRITES + 0x38 * i;
        if (!(s[0] & 1) || s[0x1D] != BANNER_ID)
            continue;
        g = s[0x1F] & 7;
        if (CN.slot == g || CN.slot == g + 1) {
            CN.copies = 0;                           /* (its tiles put again when the box has gone) */
            return 1;
        }
    }
    return 0;
}

static u32 cn_put(u32 slot, s32 x, s32 y, u32 shape, u32 size, u32 tile, u32 hf, u32 prio)
{
    if (slot >= CB_OAM_LAST || x <= -16 || x >= 240 || y <= -32 || y >= 160)
        return slot;
    sa_gOamData[4 * slot] = (u16)(((u32)y & 0xFF) | shape << 14);
    sa_gOamData[4 * slot + 1] = (u16)(((u32)x & 0x1FF) | (hf ? 1u << 12 : 0) | size << 14);
    sa_gOamData[4 * slot + 2] = (u16)(tile | prio << 10 | (8 + CN.slot) << 12);
    return slot + 1;
}

/* Lane G: the slot from the room's first frame (a hidden canister too); with none, tried again every 16 frames (a
 * boss's loads count only while it lives: set_free_slots); one in a slot a live loader now needs is given up, the BG
 * picture back (soma_pk_anim) until it is free again. */
static void cn_slot_watch(void)
{
    if (CN.slot == 0xFF)
        cn_choose();
    else if (!(CN.t & 15)) {
        if (CN.slot == 0xFE) {
            CN.slot = 0xFF;
            cn_choose();
        } else if (CN.slot < 8 && (loader_slots() >> CN.slot & 1))
            CN.slot = 0xFE;
    }
}

static u32 cn_one(u32 slot, u32 prio, s32 x, s32 y, u32 soul)   /* one canister's five entries, its foot's block at x, y */
{
    u32 base = 0x200 + 0x40 * CN.slot;
    s32 dx = (CN.t & 2) ? 2 : -2;                    /* Aria's: 2 px left, then 2 px right mirrored, two frames each */
    y = y + 16 - 32;
    slot = cn_put(slot, x + dx, y + 1, 0, 1, base + soul, dx > 0, prio);   /* the soul, 16 x 16, in front */
    slot = cn_put(slot, x + 8, y, 2, 0, base, 0, prio);              /* the body's right half, 8 x 16 twice */
    slot = cn_put(slot, x + 8, y + 16, 2, 0, base + 1, 0, prio);
    slot = cn_put(slot, x, y, 2, 0, base, 1, prio);                  /* its left half, flipped */
    slot = cn_put(slot, x, y + 16, 2, 0, base + 1, 1, prio);
    return slot;
}

static u32 cn_draw(u32 slot, u32 prio, s32 cx, s32 cy)
{
    u32 s0 = slot, k, bx, by, stand = 0, cur[3], ka = 0xFF, kb = 0xFF;
    if (!CN.on)
        return slot;
    CN.t++;
    CN.cur = (u8)cn_kind_at(CN.kinds, CN.t);         /* the soul's kind: each the canister holds in turn */
    cn_slot_watch();
    for (k = 0; k < 3; k++) {
        cur[k] = 0xFF;
        if (!cn_stands(k, &bx, &by))
            continue;
        stand |= 1u << k;
        cur[k] = k == CN.k ? CN.cur : cn_kind_at(cn_kinds_k(k), CN.t);
        if (ka == 0xFF)
            ka = cur[k];
        else if (cur[k] != ka && kb == 0xFF)
            kb = cur[k];
    }
    if (ka != 0xFF)
        CN.cur = (u8)ka;                             /* the first set: the first standing canister's kind */
    if (!stand || cn_box_over() || cn_break_over() || !cn_prep(kb)) {
        CN.entries = 0;
        CN.held = 0;
        return slot;
    }
    CN.held = 1;
    for (k = 0; k < 3; k++)
        if (stand >> k & 1) {
            cn_stands(k, &bx, &by);
            slot = cn_one(slot, prio, (s32)(bx * 16) - cx, (s32)(by * 16) - cy, cur[k] == ka || cur[k] != kb ? 2 : 4);
        }
    CN.entries = (u8)(slot - s0);
    if (CN.entries)
        CN.draws++;
    return slot;
}

/* Round 5 (the lead, 2026-11-19, "Stand aside the level up sign in those rooms": m8-soma-pickups.md 28): the sprite
 * graphics slot a standing canister holds this frame, plus one; 0 none. A canister takes the lowest free slot and the
 * LEVEL UP sign the highest, so they meet only where the room's set leaves one slot (Main Deck room 35, Sector 3
 * room 19); there the sign stands aside (combat.c lv_aside). Its tiles and row are the canister's whether or not it is
 * on screen (cn_prep writes them each frame), so the test is CN.held, not its entries. soma_gfx.c draws the canister
 * (soma_pk_draw) before the sign (sc_lv_draw) in a frame, so this is the frame's own answer. */
u32 soma_pk_can_slot(void)
{
#ifdef SOMA_MUT_LV_OVER_CAN             /* the soma-canisters-a check's breakage: the sign takes the slot, as before */
    return 0;
#endif
    if (!CN.on || !CN.held || CN.slot >= 8)
        return 0;
    return CN.slot + 1u;
}

/* Round 5 (m8-soma-pickups.md 32; the lead, 2026-11-20: "Canisters break by touch, ideally they would break by hit"):
 * a canister breaks by his hit (his swing, his thrown weapons and his souls), not by his touch.
 *   - The touch: Fusion's tank touch (mf BgClipCheckTouchingTransitionOrTank, MARS address 0x0806C138) takes a tank
 *     block at one of his body's probe points once MinimapCheckIsTileVisited says yes (0x0806C3B0); patch
 *     soma-pk-touch puts soma_pk_touch there, which says no for the spot block of a standing canister of his.
 *   - The hit: whatever of his acts on blocks goes through Fusion's ClipdataProcess (numbers.h renames the unit's
 *     calls to soma_pk_clip in images with SOMA_PICKUPS): a call with a hit's action (a beam's: his swing and kick; a
 *     bomb's, a missile's: his thrown weapons and red souls; a Power Bomb's) on either of a standing canister's two
 *     blocks (its spot and the one above: it stands 16 x 32 on the spot's foot) strikes it, and so does his swing's
 *     live box (weapons.c struct Ws) overlapping them (the box's own cell loop passes only cells that hold a block).
 *     Not the speed booster's or the Screw Attack's actions (Black Panther's dash, Hippogryph's rise, the Giant
 *     Ghost's body): those are his body, a touch.
 *   - The taking, at the start of his next update (soma_pk_step): what MARS's touch does from 0x0806C3B8 on, with
 *     the spot's block (mf gCollectingTank, LastTankCollected, MARS's minor location through soma_pk_obtain as at a
 *     touch, the time stop, the message box spawned as at 0x0806C446), unless a tank is being taken or the room bars
 *     it. The
 *     visited test is not asked (**Reading**: he can strike what is on the screen before he has walked into its map
 *     tile). A hidden spot not yet revealed (its block not a tank MARS's touch would take) is not struck.
 * RAM: struct Ht (above). */
#define COLLECTING    (*(volatile s8 *)0x03000026)   /* mf gCollectingTank */
#define NO_TANKS      (*(volatile u8 *)0x0300002A)   /* mf gDisableDoorsAndTanks */
#define TIME_STOP     (*(volatile u16 *)0x03001348)  /* MARS TimeStopTimer (tank-majors.s @@cont: 96) */
#define LAST_ABILITY  (*(volatile u8 *)0x0300001B)   /* MARS LastAbility */
#define TANK_TABLE    ((const u8 *)0x083C93F0)       /* MARS's tank table, 4 B by behaviour - 0x24: +0 its room slot */
#define TILEMAP_BEH   ((const u16 *)0x083BE3A0)      /* mf sClipdataTilemapBehaviorTypes (the touch's literal at
                                                      * 0x0806C248; the same on every base: 0x1C-0x1E tanks) */
#define TILEMAP_N     0x40
#define WS_LIVE       (*(volatile u8 *)0x03006588)   /* weapons.c struct Ws +0: his swing's box is live this frame */
#define WS_BOX        ((volatile s16 *)0x0300658C)   /* +4: left, right, top, bottom, Fusion sub-pixels */
#define CAA_BEAM_     6
#define CAA_PB_       9
extern u32 soma_pk_tile_visited(u32 x, u32 y);       /* mf MinimapCheckIsTileVisited (x, y blocks) */
extern void soma_pk_spawn_primary(u32 id, u32 part, u32 gfx, u32 prop, u32 y, u32 x, u32 status);
extern volatile u8 sa_gCurrentClipdataAffectingAction;
extern volatile u8 sa_gBackgroundsData[];               /* +0x18 the clipdata, +0x1C its width in blocks */
extern volatile u8 sa_gTilemapAndClipPointers[];        /* +8 the room's behaviour of each clip value */

/* A block's behaviour as MARS's touch reads it: the room's behaviour of its clip value, or for a tilemap value (bit
 * 15: a revealed hidden tank is 0x801C + its slot, MARS's RevealTank) Fusion's sClipdataTilemapBehaviorTypes. */
static u32 block_beh(u32 x, u32 y)
{
    u16 c = (*(volatile u16 *volatile *)(sa_gBackgroundsData + 0x18))[y * *(volatile u16 *)(sa_gBackgroundsData + 0x1C)
                                                                      + x];
    if (c & 0x8000)
        return (c & 0x7FFF) < TILEMAP_N ? TILEMAP_BEH[c & 0x7FFF] : 0;
    return (*(const u16 *volatile *)(sa_gTilemapAndClipPointers + 8))[c];
}

/* The spot block of room slot k's canister while it stands (his, not broken, and a tank MARS's touch would take: its
 * block's behaviour in MARS's table; a hidden one once revealed): 1, x and y; else 0. */
static u32 can_spot(u32 k, u32 *x, u32 *y)
{
    const u8 *m;
    u32 idx, beh;
    if (!(HT.cans >> k & 1) || (PX.broken >> k & 1))
        return 0;
    idx = ROOM_TANKS[4 * k + 2];
    if (idx >= soma_pk_count)
        return 0;
    m = MINORS + 16 * idx;
    beh = block_beh(m[3], m[4]);
    if (beh < 0x24 || beh > 0x2C || !TANK_TABLE[4 * (beh - 0x24)])
        return 0;
    *x = m[3], *y = m[4];
    return 1;
}

static void strike(u32 k, u32 by, u32 caa)
{
    if (!HT.pending) {
        HT.pending = (u8)(k + 1);
        HT.by = (u8)by;
        HT.caa = (u8)caa;
    }
}

/* Every call of his to Fusion's ClipdataProcess (numbers.h): (y, x) Fusion sub-pixels, the action already set. */
#undef sa_ClipdataProcess
extern u32 sa_ClipdataProcess(u16 y, u16 x);
u32 soma_pk_clip(u16 y, u16 x)
{
    if (HT.cans & ~PX.broken) {
        u32 a = sa_gCurrentClipdataAffectingAction, k, sx, sy, bx = x >> 6, by = y >> 6;
        if (a >= CAA_BEAM_ && a <= CAA_PB_)
            for (k = 0; k < 3; k++)
                if (can_spot(k, &sx, &sy) && bx == sx && (by == sy || by + 1 == sy)) {
                    HT.tests++;
#ifndef SOMA_MUT_PK_TOUCH               /* the soma-canister-break check's breakage: by touch only, as before */
                    strike(k, 2, a);
#endif
                }
    }
    return sa_ClipdataProcess(y, x);
}

/* From soma_pk_touch_entry, at MARS's tank touch in place of MinimapCheckIsTileVisited(x, y): its answer, but no for
 * a standing canister's spot block while Soma is the hero (HT.cans is his only), or Samus in the one item pool (lane
 * D, 2026-11-22: she breaks it by a hit too). */
u32 soma_pk_touch(u32 x, u32 y)
{
    u32 v = soma_pk_tile_visited(x, y), k, sx, sy;
#ifndef SOMA_MUT_PK_TOUCH
#if AOF_ONE_POOL
    if (v && (SOMA_ON || (on_station() && kernel_hero_active() == KERNEL_HERO_SAMUS)) && (HT.cans & ~PX.broken))
#else
    if (v && (HT.cans & ~PX.broken) && SOMA_ON)
#endif
        for (k = 0; k < 3; k++)
            if (can_spot(k, &sx, &sy) && sx == x && sy == y) {
                if (HT.refused < 255)
                    HT.refused++;
                return 0;
            }
#endif
    return v;
}

/* His swing's live box over a standing canister (its 16 x 32 px: the spot block and the one above). */
static void box_strike(void)
{
    u32 k, sx, sy;
    s32 l, r, t, b;
    if (!WS_LIVE || !(HT.cans & ~PX.broken))
        return;
    l = WS_BOX[0], r = WS_BOX[1], t = WS_BOX[2], b = WS_BOX[3];
    for (k = 0; k < 3; k++)
        if (can_spot(k, &sx, &sy) && r >= (s32)sx * 64 && l < (s32)(sx + 1) * 64
            && b >= (s32)(sy - 1) * 64 && t < (s32)(sy + 1) * 64) {
            HT.boxes++;
#ifndef SOMA_MUT_PK_TOUCH
            strike(k, 1, 0);
#endif
        }
}

/* Round 6's playtest batch (m8-soma-pickups.md 47; the lead, 2026-11-21: "Canisters should be breakable via slide,
 * divekick, and any other ability that has the capacity to do damage", "Panther should also break canisters as should
 * all blue souls"): any box of his that does damage, over a standing canister (16 x 32 px: its spot block and the one
 * above), strikes it as his swing's box does. Fusion sub-pixels. by (struct Ht +2): 3 a soul's box (combat.c
 * attack_box: every red and blue soul's hit, the familiars and guardians, Catoblepas's clouds, Black Panther's touch),
 * 4 the dive kick (sc_kick_box), 5 the slide (sc_slide_blocks: its front at his feet), 6 his body as Fusion's screw
 * attack or speed booster (combat.c screw_touch: the Giant Ghost's body, Black Panther's dash). Round 5's Reading that
 * his body's souls do not break a canister is replaced by the lead's words. */
void soma_pk_box(s32 l, s32 r, s32 t, s32 b, u32 by)
{
    u32 k, sx, sy;
#if defined(SOMA_MUT_PK_BOX_HITS) || defined(SOMA_MUT_PK_TOUCH)   /* soma-canister-hits's breakage: swing and tests only */
    return;
#endif
    if (!(HT.cans & ~PX.broken))
        return;
    for (k = 0; k < 3; k++)
        if (can_spot(k, &sx, &sy) && r >= (s32)sx * 64 && l < (s32)(sx + 1) * 64
            && b >= (s32)(sy - 1) * 64 && t < (s32)(sy + 1) * 64)
            strike(k, by, 0);
}

/* The canister struck this frame taken, as MARS's touch takes a tank from 0x0806C3B8 (its block's behaviour must be a
 * tank MARS's table names, as there). */
static void hit_take(void)
{
    u32 k = HT.pending - 1u, sx, sy, beh, msg;
    HT.pending = 0;
    if (NO_TANKS || COLLECTING || CB.on || !can_spot(k, &sx, &sy))
        return;
    beh = block_beh(sx, sy);                         /* a tank MARS's table names (can_spot) */
    COLLECTING = 1;
    *(volatile u16 *)LAST_TANK = (u16)beh;
    LAST_TANK[2] = (u8)sx;
    LAST_TANK[3] = (u8)sy;
    HT.fromHit = 1;
    HT.lazy = 1;
    soma_pk_obtain(ROOM_TANKS[4 * k + 2]);
    HT.lazy = 0;
    HT.deferAt = sa_gFrameCounter8Bit;               /* its steps from the next frame */
    TIME_STOP = 96;
    msg = LAST_ABILITY;
    soma_pk_spawn_primary(0x21, msg > 27 ? msg - 32 : 0, 6, 0x10, F_YPOS, F_XPOS, 0);
    if (HT.takes < 255)
        HT.takes++;
    HT.lastBy = HT.by;
    HT.lastCaa = HT.caa;
}

/* From soma.c's soma_update (lane P's hook, SOMA_PICKUPS), at the start of his every frame, before he moves: last
 * frame's swing box against a standing canister, then a canister struck last frame taken. So the taking runs where his
 * touch ran before round 5 (in the update, before Fusion's sprites: MARS's box is held from its first update, P7) and
 * not at his draw, where the frame has little time left. */
static void defer_text(void)
{
    HT.defer &= (u8)~1u;
    message(soma_pk_things + 2 * HT.deferFirst, HT.deferN);
    PK.pending = 1;
}

static void defer_commit(void)
{
    HT.defer &= (u8)~2u;
    soma_hero_rec_commit();
}

/* A hit's taking's deferred steps, one a frame: the box's text once the break's preparation is done (cb_prep: about
 * five frames); his record's commit to the kernel on the first frame after his attack (measured, `soma-canister-break`:
 * the commit on a frame of his attack, or the text of five names during the preparation, made Fusion's frame late).
 * Whatever is left when MARS's box draws its text (soma_pk_render) or goes away (soma_pk_banner_frame) is done then,
 * so an exit always stores the record with what he took. */
static void defer_step(void)
{
    extern u32 sc_busy(void);
    if (!HT.defer || HT.deferAt == sa_gFrameCounter8Bit)
        return;
    if (HT.defer & 1) {
        if (CB.prep)
            return;
        HT.deferAt = sa_gFrameCounter8Bit;
        defer_text();
    } else if (!sc_busy()) {
        HT.deferAt = sa_gFrameCounter8Bit;
        defer_commit();
    }
}

void soma_pk_step(void)
{
    defer_step();                                    /* (also from his draw, while the time stop holds his update) */
    if (!(HT.cans & ~PX.broken))
        return;
    box_strike();
    if (HT.pending)
        hit_take();
}

#if AOF_ONE_POOL
/* Lane D, 2026-11-22 (the lead: "A breaking animation would be better, as she does with canisters in the castle"): in
 * the one item pool Samus breaks a soul canister of the station's table by a hit, as she breaks Aria's soul canisters
 * in the castle (src/samus/candles.c sm_canister_hit, her_reach: the same rule), and its break and souls are his (cb_*:
 * the souls fly to her, Fusion's own position, and go into the foreign record). Her touch is refused (soma_pk_touch).
 * What of hers strikes a standing canister (16 x 32 px: its spot block and the one above), Fusion sub-pixels:
 *   - her shots and effects by their point (mf gProjectileData, 16 x 0x20 B: +0 status bit 0, +8 y, +0xA x, +0xF the
 *     type), a bomb (16) only on the frame it goes off (+0x12 3 and status bit 4), it and the flare (15) 16 px each
 *     way; not a laid Power Bomb (17): its blast (mf gCurrentPowerBomb: +0 animationState, +4 x, +6 y, +8..+F its box,
 *     not the SA-X's, +0x11) does;
 *   - her body in a damaging pose: the Screw Attack (pose 30), the shinespark (36), the speed booster (gSamusData +6),
 *     12 px each side of her middle, from her feet up 40 px.
 * struct Ht +2 (by): 7 a shot of hers (+3 its type), 8 her body (+3 its pose), 9 the Power Bomb's blast. No RAM, no
 * site: struct Ht's, the existing hooks (soma.c soma_update and soma_gfx.c sa_hero_draw, while she is the hero). */
extern volatile u8 sa_gProjectileData[];
extern volatile u8 sa_gCurrentPowerBomb[];
extern volatile u8 sa_gSamusOnTopOfBackgrounds;
extern volatile u8 sa_gNextOamSlot;
u32 soma_pk_draw(u32 slot, u32 prio);                /* below */
#define F_POSE        (*(volatile u8 *)0x03001245)   /* mf gSamusData.pose */
#define F_SPEED       (*(volatile u8 *)0x0300124A)   /* mf gSamusData.speedboostingCounter */
#define HER_POSE_SCREW 30
#define HER_POSE_SPARK 36
#define HER_POSE_DYING 0x3E                          /* soma_gfx.c SPOSE_DYING: Fusion draws her alone at slot 0 */
#define POSE_DYING()  (F_POSE == HER_POSE_DYING)

static u32 her_over(s32 l, s32 r, s32 t, s32 b, u32 sx, u32 sy)
{
    return r >= (s32)sx * 64 && l < (s32)(sx + 1) * 64 && b >= (s32)(sy - 1) * 64 && t < (s32)(sy + 1) * 64;
}

static void her_strike(void)
{
    u32 k, sx, sy, i, pose = F_POSE, body = pose == HER_POSE_SCREW || pose == HER_POSE_SPARK || F_SPEED;
    volatile u8 *pb = sa_gCurrentPowerBomb;
    for (k = 0; k < 3; k++) {
        if (!can_spot(k, &sx, &sy))
            continue;
        for (i = 0; i < 16; i++) {
            volatile u8 *pr = sa_gProjectileData + 0x20 * i;
            u32 ty = pr[0x0F];
            s32 px, py, rr = 0;
            if (!(pr[0] & 1) || ty == 17)
                continue;
            if (ty == 16) {
                if (pr[0x12] != 3 || !(pr[0] & 0x10))
                    continue;                        /* a bomb: on the frame it goes off */
                rr = 16 * 4;
            } else if (ty == 15)
                rr = 16 * 4;
            px = *(volatile u16 *)(pr + 0x0A);
            py = *(volatile u16 *)(pr + 0x08);
            if (her_over(px - rr, px + rr, py - rr, py + rr, sx, sy)) {
                strike(k, 7, ty);
                return;
            }
        }
        if (pb[0] && !pb[0x11]) {
            s32 x = *(volatile u16 *)(pb + 4), y = *(volatile u16 *)(pb + 6);
            if (her_over(x + *(volatile s16 *)(pb + 8), x + *(volatile s16 *)(pb + 0xA),
                         y + *(volatile s16 *)(pb + 0xC), y + *(volatile s16 *)(pb + 0xE), sx, sy)) {
                strike(k, 9, 0);
                return;
            }
        }
        if (body && her_over((s32)F_XPOS - 48, (s32)F_XPOS + 48, (s32)F_YPOS - 160, (s32)F_YPOS, sx, sy)) {
            strike(k, 8, pose);
            return;
        }
    }
}

/* From soma.c's soma_update while Samus is the hero (one item pool): before her own update, as his step runs before
 * he moves; what of hers struck a standing canister last frame, then its taking (hit_take: as MARS's touch takes it,
 * into the foreign record, soma_pk_obtain). */
void soma_pk_step_her(void)
{
    if (!on_station())
        return;
    defer_step();
    if (!(HT.cans & ~PX.broken) || kernel_hero_active() != KERNEL_HERO_SAMUS)
        return;
    her_strike();
    if (HT.pending)
        hit_take();
}

/* From soma_gfx.c's sa_hero_draw while Samus is the hero (one item pool), before her own entries: the room's canister
 * drawn whole and the break's sequence (soma_pk_draw), from Fusion's next free OAM slot, in front of her as of him. */
void soma_pk_draw_her(void)
{
    u32 slot = sa_gNextOamSlot;
    if (!on_station() || (!CN.on && !CB.on && !HT.defer))
        return;
    if (slot > 106 || POSE_DYING())
        return;
    sa_gNextOamSlot = (u8)soma_pk_draw(slot, sa_gSamusOnTopOfBackgrounds ? 1 : 2);
}
#endif

/* Patch soma-pk-touch (0x0806C3B0, the same on every base: bl MinimapCheckIsTileVisited; cmp r0, #0; beq 0x0806C460),
 * r0 x and r1 y in blocks, r2 free (reloaded at 0x0806C3C0), lr pushed at the touch's start: soma_pk_touch(x, y),
 * then on at 0x0806C3B8 (the tank taken) or 0x0806C460 (the next probe point). */
__attribute__((naked)) void soma_pk_touch_entry(void)
{
    __asm__ volatile(
        "ldr r2, =soma_pk_touch\n"
        "bl 9f\n"
        "cmp r0, #0\n"
        "beq 1f\n"
        "ldr r1, =soma_pk_touch_take\n"
        "bx r1\n"
        "1: ldr r1, =soma_pk_touch_skip\n"
        "bx r1\n"
        "9: bx r2\n"
        ".ltorg\n");
}

/* From soma_gfx.c's sa_hero_draw (lane P's hook), once a frame while he is the hero, before his own entries (so in
 * front of him): the sequence's step, then its entries. Returns the next free entry. */
u32 soma_pk_draw(u32 slot, u32 prio)
{
    s32 cx = sa_gBg1XPosition >> 2, cy = sa_gBg1YPosition >> 2;
    u32 i, s0;
    defer_step();                                    /* round 5: a hit's taking's commit and text, if not yet */
    slot = cn_draw(slot, prio, cx, cy);              /* P12: the room's canister, drawn whole */
    s0 = slot;
    if (!CB.on) {
        if (CB.entries)
            CB.entries = 0;
        return slot;
    }
    if (CB.prep) {
        cb_hold();
        if (PMT < 30)
            PMT = 30;
        cb_prep();
        return slot;
    }
    cb_step();
    for (i = 1; i < 16; i++) {
        OBJ_PAL[16 * (8 + SLOT_A) + i] = CB.pal[0][i];
        if (SLOT_B < 8)
            OBJ_PAL[16 * (8 + SLOT_B) + i] = CB.pal[1][i];
    }
    for (i = 0; i < CB_SPARKS; i++)
        if (CB.k[i].on)
            slot = cb_put(slot, (CB.k[i].x >> 16) - cx, (CB.k[i].y >> 16) - cy, I_TRAIL + CB.k[i].var, CB.k[i].e, 0,
                          prio);
    for (i = 0; i < CB.n; i++)
        if (CB.s[i].st == 1)
            slot = cb_put(slot, (CB.s[i].x >> 16) - cx, (CB.s[i].y >> 16) - cy, I_SOUL + CB.s[i].var, CB.s[i].e, 0,
                          prio);
    for (i = 0; i < CB_SOULS; i++)
        if (CB.b[i].on)
            slot = cb_put(slot, (F_XPOS >> 2) - cx, (F_YPOS >> 2) - 16 - cy, I_BURST, CB.b[i].e, 0, prio);
    for (i = 0; i < CB_PUFFS; i++)
        if (CB.p[i].on)
            slot = cb_put(slot, (CB.p[i].x >> 16) - cx, (CB.p[i].y >> 16) - cy, I_PUFF, CB.p[i].e, CB.p[i].hf, prio);
    CB.entries = (u16)(slot - s0);
    if (CB.entries > CB.oamMax)
        CB.oamMax = CB.entries;
    return slot;
}

/* A recharge pad's box (mf recharge_pad.c RechargePadRetracting: TrySpawnMessageBanner 15 ammunition, 16 energy, 17
 * both; the type is the banner sprite's roomSlot, +0x1E) is up. */
static u32 recharge_box(void)
{
    u32 i;
    volatile u8 *s;
    for (i = 0; i < 24; i++) {
        s = SPRITES + 0x38 * i;
        if ((s[0] & 1) && s[0x1D] == BANNER_ID && s[0x1E] >= 15 && s[0x1E] <= 17)
            return 1;
    }
    return 0;
}

/* From soma_pk_render_entry: MARS's RenderMessage(line, &text) is about to draw a line. */
void soma_pk_render(u32 line, const u16 **pp)
{
    const char *c;
    u32 n;

    if (HT.defer & 1)                                /* round 5: a hit's taking's text not made yet: now */
        defer_text();
    if (HT.defer & 2)
        defer_commit();
    if (!PK.pending) {
        /* the lead, 2026-11-18: 'Change text upon using recharge station to "HP and MP refilled"' */
#ifdef SOMA_MUT_RECHARGE_TEXT        /* the soma-fixes-1118 check's breakage: Fusion's own text */
        return;
#endif
        if (!SOMA_ON || !recharge_box())
            return;
        n = 0;
#ifdef SOMA_MUT_RECHARGE_LEFT           /* the soma-fixes-1118 check's breakage: 8 px from the left, as before */
        TX[n++] = 0x8008;
        for (c = "HP and MP refilled"; *c; c++)
            n = put(n, *c);
#else
        /* round 6's playtest batch (m8-soma-pickups.md 46; the lead, 2026-11-21: "The recharge room text is off
         * center"): centred as his boxes' lines are (emit: MARS's 0x80nn tag by Fusion's glyph widths) */
        (void)c;
        n = emit(n, (const u8 *)"HP and MP refilled", 18);
#endif
#ifndef SOMA_MUT_RECHARGE_ONE_LINE  /* the soma-fixes-1118 check's breakage: one line, the second left to old tiles */
        /* Fusion's box has two lines: a second of spaces, so that it does not show what was there before (the lead,
         * 2026-11-19: "text overflow from the most recent pickup into the recharge room text box") */
        TX[n++] = 0xFE00;
        TX[n++] = 0x8008;
        while (n < 2 + 18 + 2 + LINE_MAX)
            n = put(n, ' ');
#endif
        TX[n] = 0xFF00;
        *pp = (const u16 *)TX;
        PK.renders++;
        return;
    }
    *pp = (const u16 *)TX;
    PK.renders++;
#if AOF_ONE_POOL
    if (FG.whose == 2)
        FG.renders++;
#endif
    if (HT.small && (line == 2 || HT.small == 2)) {  /* round 5: his small rows, MARS's line empty */
        small_line(line);
        *pp = NO_LINE;
    }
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


/* Lane P, round 4 (m8-soma-pickups.md 22): Sector 5's Kagos wake when Soma gains petrification. Fusion's room load
 * picks a room's sprite data by its events (mf RoomLoad; MARS's spriteset code at 0x080648DA calls CheckEvent for the
 * second, then the first); Sector 5 rooms 24 and 39 place their Kagos (and room 8 moves its sprites) only once event
 * 0x3A, Fusion's EVENT_ICE_MISSILE_DATA_DOWNLOADED, holds, and MARS's CheckEvent (nonlinear/room-states.s, MARS address
 * 0x08087A04) answers that event with 0 always ("maybe split S5-18 and S5-27"), so they never came, for either hero.
 * The lead, 2026-11-19: "Kagos in sector 5 didn't activate after the data room. Their activation should be tied to
 * aquisision of petrify". While Soma is the hero with a valid record, the event holds once his record owns Catoblepas
 * (blue soul 9, its nibble at byte - 1) or Cockatrice (red soul 21), the souls that petrify (his Ice Missiles,
 * m8-soma-mode.md 61); otherwise MARS's answer. Returns 1 or 0, or 2 for MARS's own.
 *
 * Round 5 (m8-soma-pickups.md 34; the lead, 2026-11-20: "The Kagos in Sector 5 are supposed to be gone if you have
 * Mandragora (PBs)"): event 0x42, Fusion's EVENT_POWER_BOMB_DATA_DOWNLOADED, which MARS answers from her Power Bombs
 * (room-states.s @@case_42: PermanentUpgrades' Power Bomb bit) and whose sprite data for Sector 5 room 24 places no
 * Kago (the room's second data, which the room load asks first), holds while Soma is the hero with a valid record
 * once his record owns Mandragora (red soul 37, his Power Bombs: m8-soma-mode.md 25). */
#define EV_ICE_MISSILES 0x3A
#define EV_POWER_BOMBS  0x42
u32 soma_pk_event_kago(u32 ev)
{
    if (!SOMA_ON || !SH_RECVALID)
        return 2;
    if (ev == EV_POWER_BOMBS) {
#ifdef SOMA_MUT_PK_KAGO_PB              /* the soma-kago check's breakage: MARS's answer (her Power Bombs), as before */
        return 2;
#endif
        /* Round 6's playtest batch (m8-soma-pickups.md 45; the lead, 2026-11-21: "Add Bomber Armor as an alternate
         * Mandragora. Add it to the logic as another source of Power Bombs"): Bomber Armor (red soul 46) too */
        return nib(0x10 + OWN[4], 37) + nib(0x10 + OWN2[4], 37)
#ifndef SOMA_MUT_PK_KAGO_NO_BOMBER      /* the soma-kago check's breakage: Mandragora alone, as before */
            + nib(0x10 + OWN[4], 46) + nib(0x10 + OWN2[4], 46)
#endif
            ? 1 : 0;
    }
#ifdef SOMA_MUT_PK_KAGO                 /* the soma-kago check's breakage: MARS's answer, as before */
    return 2;
#endif
    return nib(0x10 + OWN[5], 9 - 1) + nib(0x10 + OWN2[5], 9 - 1) + nib(0x10 + OWN[4], 21) + nib(0x10 + OWN2[4], 21)
        ? 1 : 0;
}

/* Patch soma-pk-banner (round 4; address 0x0802ACDC, Fusion's MessageBanner at the end of every pose's update, the same
 * on all three bases: movs r1, #0x36; strh r1, [r0, #2]; movs r1, #0x78; strh r1, [r0, #4], its place on the screen),
 * r0 gCurrentSprite, r1 free; r2, r3 free (the update's switch is done), lr pushed at MessageBanner's start. The eight
 * bytes re-done, soma_pk_banner_frame(gCurrentSprite), then on at 0x0802ACE4 (pop {r0}; bx r0). */
__attribute__((naked)) void soma_pk_banner_entry(void)
{
    __asm__ volatile(
        "mov r1, #0x36\n"
        "strh r1, [r0, #2]\n"
        "mov r1, #0x78\n"
        "strh r1, [r0, #4]\n"
        "ldr r1, =soma_pk_banner_frame\n"
        "bl 9f\n"
        "ldr r1, =soma_pk_banner_resume\n"
        "bx r1\n"
        "9: bx r1\n"
        ".ltorg\n");
}

/* Patch soma-pk-event (MARS address 0x08087A04, CheckEvent's first eight bytes: cmp r0, #0x6D; bhi @@case_default;
 * adds r1, r0, #0; ldr r3, =@@eventCases), r0 the event, lr its caller's (CheckEvent ends in bx lr; its callers keep
 * nothing in r0-r3 across it: "registers are not preserved"). Events 0x3A and 0x42 (round 5) ask soma_pk_event_kago;
 * MARS's own for the rest (and for those when it says 2): the eight bytes re-done (the literal read where MARS's ldr
 * reads it, 0x08087A38), on at 0x08087A0C. */
__attribute__((naked)) void soma_pk_event_entry(void)
{
    __asm__ volatile(
        "cmp r0, #0x3A\n"
        "beq 4f\n"
        "cmp r0, #0x42\n"
        "bne 1f\n"
        "4: push {r0, lr}\n"
        "ldr r3, =soma_pk_event_kago\n"
        "bl 9f\n"
        "cmp r0, #2\n"
        "bne 2f\n"
        "pop {r0, r3}\n"
        "mov lr, r3\n"
        "1: cmp r0, #0x6D\n"
        "bhi 3f\n"
        "add r1, r0, #0\n"
        "ldr r3, =0x08087A38\n"
        "ldr r3, [r3]\n"
        "ldr r2, =soma_pk_event_resume\n"
        "bx r2\n"
        "3: mov r0, #0\n"
        "bx lr\n"
        "2: pop {r1, r3}\n"
        "bx r3\n"
        "9: bx r3\n"
        ".ltorg\n");
}

#endif
