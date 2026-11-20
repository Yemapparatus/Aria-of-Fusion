/* menu.c - RETIRED (the lead, 2026-11-19: R on the station's map shows MARS's own Samus equipment page for both
 * heroes; his things live only in his START menu, amenu.c; docs/design/m9-soma-menu.md 8). This file and its patch
 * soma-status-page are built only into images with SOMA_MUT_OLD_PAGE, the soma-menu check's breakage that brings
 * the old page back; every other image has neither, and MARS's status update runs untouched. The page as it was:
 *
 * his page on the station (docs/design/m8-soma-mode.md 12 and 13): while Soma is the hero, the pause
 * screen's status page (R on the map; MARS's equipment toggles, nonlinear/item-select.s) shows him instead of Samus.
 * MARS base only (AOF_FUSION_MARS): the hook is MARS's own status update, MARS address 0x0808DF30 (patch
 * soma-status-page, a long jump over its first eight bytes; soma_status_entry below re-does them for Samus).
 *
 * It shows his name, level, HP and MP, experience, the souls he has equipped (red, blue, yellow), his weapon, armour
 * and accessory (m8 21, LEFT and RIGHT through what he holds), an item to use (m8 22, A); UP and DOWN move a
 * cursor over the three souls' rows and LEFT and RIGHT step through the souls of that kind he owns (and none), which
 * is written to his record when he leaves the page (hero.c soma_hero_rec_commit) and taken by the unit at once
 * (combat.c sc_resolve); the ability souls he owns have a row each, A switching one on or off (hero.c
 * soma_hero_abilities takes it); all by Aria's own names read from Aria's string table in the image (DSVEdit's text ranges: item names from
 * string 0x5B, weapons from 0x7B, red souls 0xE3, blue 0x11A + n, yellow 0x133, ability 0x156), drawn with the
 * kernel's font (src/kernel/font.c, capitals; lower case is drawn as capitals) on BG0, which the status page leaves
 * off: BG0 is given char base 1 and screen block 12 (tiles 256-319 of char block 1, free on the status page: measured,
 * tools/spikes/soma-mode/menu.py), the glyphs in tiles 320-383, palette row 15 (index 2 white, 3 black). The tiles and
 * the map are zeroed again, and BG0CNT, BG0's offsets and the pause screen's DISPCNT copy put back, when he leaves the
 * page (B, L or R, which MARS's own update answers the same way, or START).
 *
 * RAM: 0x03006138 u16 the pause screen's DISPCNT copy before the page, 0x0300613A u16 BG0CNT, 0x0300613C u8 bit 0
 * the page is drawn, bit 1 something was changed, 0x0300613D u8 the cursor's row, 0x0300613E u16 pages shown. */
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned u32;

#if defined(AOF_FUSION_MARS) && defined(SOMA_MUT_OLD_PAGE)

extern const char kfont_rows[64][7][6];        /* the kernel's font (src/kernel/font.c), exported to the units */
extern const u32 soma_aria_strings[];          /* Aria's English string table (symbols.txt; its pointers relocated) */
extern void soma_mars_status_resume(void);     /* MARS address 0x0808DF38: its update after the first eight bytes */

#define SOMA_ON       (*(volatile u8 *)0x03006000)
#define SOMA_HP       (*(volatile u16 *)0x03006030)
#define SOMA_MP       (*(volatile u16 *)0x03006032)
#define SH_MAXHP      (*(volatile u16 *)0x03006128)  /* hero.c SomaHero +8, +0xA: his record's maxima */
#define SH_MAXMP      (*(volatile u16 *)0x0300612A)
#define REC           ((volatile u8 *)0x0203E800)    /* hero.c: his record as read at the arrival; +0x10 Aria's block */
#define R_RED         (0x10 + 0x0D)
#define R_BLUE        (0x10 + 0x0E)
#define R_YELLOW      (0x10 + 0x0F)

#define CHANGED       (*(volatile u16 *)0x030011EC)  /* mf gChangedInput */
#define PAUSE_DISPCNT (*(volatile u16 *)0x030016EC)  /* mf PAUSE_SCREEN_DATA.dispcnt, which PauseScreenVBlank writes */
#define BG0_X         (*(volatile u16 *)0x030000C8)  /* mf gBackgroundPositions.bg[0] */
#define BG0_Y         (*(volatile u16 *)0x030000CA)
#define REG_BG0CNT    (*(volatile u16 *)0x04000008)
#define MARS_BUSY     (*(volatile u8 *)0x0300148B)   /* MARS's exit tests it (item-select.s) */
#define MARS_SUB      (*(volatile u8 *)0x0300148A)
#define MARS_CURSOR   (*(volatile u8 *)0x030014BA)   /* MenuSprites' graphic: 0 hides its cursor */
#define MARS_NEXT     (*(volatile u8 *)0x030014AC)   /* 7: back to the map */

#define PG_DISPCNT    (*(volatile u16 *)0x03006138)
#define PG_BG0CNT     (*(volatile u16 *)0x0300613A)
#define PG_DRAWN      (*(volatile u8 *)0x0300613C)
#define PG_SHOWN      (*(volatile u16 *)0x0300613E)
#define PG_CURSOR     (*(volatile u8 *)0x0300613D)
#define SH_RECVALID   (*(volatile u8 *)0x03006122)   /* hero.c SomaHero +2 */
extern void soma_hero_rec_commit(void);
extern void soma_hero_abilities(void);
extern void sc_resolve(void);
#define R_ABIL_OWN    (0x10 + 0x136)                 /* the ability souls owned, a nibble each, soul 0 low */
#define R_ABIL_ON     (0x10 + 0x13A)                 /* switched on, bit n = soul n */
#define ROWS          13                             /* the cursor's rows: 3 soul kinds, 3 equipment, items, 6 ability souls */
#define ROW_ITEM      6
#define ROW_ABIL      7                              /* the first ability soul's cursor row */
#define PG_ITEM       (*(volatile u8 *)0x030061C0)   /* m8 22: the item row's item */
#define PG_USED       (*(volatile u8 *)0x030061C1)   /* items used on his pages (diagnostic) */
#define R_ITEMS       (0x10 + 0x38)                  /* Aria's item counts, 32 */
#define R_FLAGS       (0x10 + 0x04)                  /* u32; bit 20 makes the HP-losing items heal (cvaos sub_08021E38) */
#define R_STATUS      (0x10 + 0x14)                  /* u16 his ailments, the bits the cure items clear */
#define N_ITEMS       32
extern const u8 soma_a_items[];                      /* Aria's item records, 16 bytes each: +8 type, +0xA amount */
#define R_LEVEL       (0x10 + 0x1D)
#define R_EXP         (0x10 + 0x30)                  /* u32 */

/* m8 (section 21): the equipment rows, cursor rows 3-5. Aria's player block: the equipped byte, the counts held (they
 * include what he wears), how many there are, the byte of the first, whether "none" (byte 0) is a choice, and the
 * first name string. Armour and accessories are one list in Aria (the equipped bytes 0-0x18 armour, 0x19-0x2C
 * accessories: cvaos code_080211F0.c tests the accessory byte against 0x29 and 0x2C, the last being the Chaos Ring's
 * full MP), named from string 0xB6 on. None is 0xFF (a new game's accessory byte, measured in his record; Aria's
 * weapon code reads 0xFF as no weapon, cvaos code_080211F0.c). The weapon byte is the index (0 the Knife). */
#define EQ_NOTHING    0xFFu
static const u8 EQ_BYTE[3] = {0x10 + 0x0C, 0x10 + 0x10, 0x10 + 0x11};
static const u16 EQ_COUNT[3] = {0x10 + 0x58, 0x10 + 0x93, 0x10 + 0xAC};
static const u8 EQ_N[3] = {59, 25, 20}, EQ_BASE[3] = {0, 0, 0x19}, EQ_NONE[3] = {0, 0, 1};
static const u16 EQ_NAME[3] = {0x7B, 0xB6, 0xB6};
static const char *const EQ_LABEL[3] = {"WEAPON    ", "ARMOR     ", "ACCESSORY "};

#define KEY_B 0x0002
#define KEY_START 0x0008
#define KEY_R 0x0100
#define KEY_L 0x0200
#define KEY_RIGHT 0x0010
#define KEY_LEFT 0x0020
#define KEY_UP 0x0040
#define KEY_DOWN 0x0080

/* The three soul kinds of the rows: Aria's player block offset of the owned nibbles, the first and last index, the
 * equipped byte's offset, the byte for index i (i + 1 for every kind: Aria's SoulInventory_GetSoulTotal takes byte - 1
 * for the blue souls too, m9-soma-menu.md 4; this page read blue byte b at nibble b before), the first name string
 * for index 0 (red 0xE3, blue 0x11B, yellow 0x133: name 0xE2, 0x11A, 0x132 + the byte). */
static const u16 KIND_OWN[3] = {0xC0, 0xF8, 0x112};
static const u8 KIND_FIRST[3] = {0, 0, 0}, KIND_LAST[3] = {54, 23, 34}, KIND_PLUS[3] = {1, 1, 1};
static const u8 KIND_EQUIP[3] = {R_RED, R_BLUE, R_YELLOW};
static const u16 KIND_NAME[3] = {0xE3, 0x11B, 0x133};
static const char *const KIND_LABEL[3] = {"BULLET    ", "GUARDIAN  ", "ENCHANT   "};

#define CHARBLOCK1    0x06004000u
#define MAP           ((volatile u16 *)0x06006000)   /* screen block 12: tiles 256-319 of char block 1 */
#define GLYPH0        320u                           /* tiles 320-383 of char block 1: the 64 glyphs */
#define CLEAR_TILE    255u                           /* free and zero: a transparent cell */
#define PAL           15u
#define INK           2u
#define PAPER         3u

static void glyphs(void)
{
    volatile u32 *t = (volatile u32 *)(CHARBLOCK1 + GLYPH0 * 32u);
    unsigned g, y, x;

    for (g = 0; g < 64; g++)
        for (y = 0; y < 8; y++) {
            u32 row = 0;
            for (x = 0; x < 8; x++) {
                u32 c = PAPER;
                if (y < 7 && x >= 1 && x <= 5 && kfont_rows[g][y][x - 1] == '#')
                    c = INK;
                row |= c << (4 * x);
            }
            t[g * 8 + y] = row;
        }
}

static void put_char(unsigned col, unsigned row, unsigned c)
{
    if (c >= 'a' && c <= 'z')
        c -= 'a' - 'A';
    if (c < 32 || c > 95)
        c = '?';
    if (col < 30 && row < 20)
        MAP[row * 32 + col] = (u16)(PAL << 12 | (GLYPH0 + c - 32));
}

static unsigned put_text(unsigned col, unsigned row, const char *s)
{
    for (; *s; s++, col++)
        put_char(col, row, (u8)*s);
    return col;
}

static unsigned put_num(unsigned col, unsigned row, unsigned v)
{
    char buf[10];
    int n = 0;

    do {
        buf[n++] = (char)('0' + v % 10);
        v /= 10;
    } while (v && n < 10);
    while (n)
        put_char(col++, row, (u8)buf[--n]);
    return col;
}

/* One of Aria's strings: 01 00, its characters, then 06 0A or 0A (diamondsoul stats-and-weapons.md, read). */
static void put_string(unsigned col, unsigned row, unsigned id, unsigned maxlen)
{
    const u8 *p = (const u8 *)soma_aria_strings[id];
    unsigned n;

    if (p[0] == 1)
        p += 2;
    for (n = 0; n < maxlen && *p >= 0x20 && *p < 0x7F; n++, p++)
        put_char(col + n, row, *p);
}

static void line(unsigned row, const char *label, unsigned id, int none)
{
    unsigned col, c;

    for (c = 1; c < 30; c++)
        MAP[row * 32 + c] = (u16)(PAL << 12 | GLYPH0);
    col = put_text(2, row, label);
    if (none)
        put_text(col, row, "-");
    else
        put_string(col, row, id, 28 - col);
}

static unsigned owned(unsigned k, unsigned i)
{
    return (REC[0x10 + KIND_OWN[k] + i / 2] >> (i & 1 ? 4 : 0)) & 0x0F;
}

static unsigned abil_owned(unsigned n)
{
    return (REC[R_ABIL_OWN + n / 2] >> (n & 1 ? 4 : 0)) & 0x0F;
}

static unsigned rd16(unsigned off) { return REC[off] | (unsigned)REC[off + 1] << 8; }

/* Cursor row k: 0-2 the soul kinds (screen rows 6-8), 3-5 the weapon, armour and accessory (9-11), 6 the items (12),
 * 7-12 the ability souls 0-5 (13-18). */
static void soul_row(unsigned k)
{
    unsigned row = 6 + k;
    if (k == ROW_ITEM) {
        unsigned i = PG_ITEM, n = i < N_ITEMS ? REC[R_ITEMS + i] : 0, c;
        line(row, "ITEM      ", 0x5B + i, n == 0);
        if (n) {
            c = put_text(23, row, " X");
            put_num(c, row, n);
        }
    } else if (k < 3) {
        unsigned b = REC[KIND_EQUIP[k]];
        line(row, KIND_LABEL[k], KIND_NAME[k] + b - KIND_PLUS[k], b == 0);
    } else if (k < 6) {
        unsigned e = k - 3, b = REC[EQ_BYTE[e]];
        line(row, EQ_LABEL[e], EQ_NAME[e] + b, b < EQ_BASE[e] || b >= EQ_BASE[e] + EQ_N[e]);
    } else {
        unsigned n = k - ROW_ABIL;
        if (abil_owned(n)) {
            line(row, "", 0x156 + n, 0);
            put_text(22, row, REC[R_ABIL_ON] >> n & 1 ? "ON" : "OFF");
        } else {
            line(row, "", 0, 1);
        }
    }
    if (PG_CURSOR == k)
        put_char(1, row, '>');
}

/* The next soul of kind k he owns in direction d (+1 or -1), with none (byte 0) between the last and the first. */
static void step(unsigned k, int d)
{
    unsigned b = REC[KIND_EQUIP[k]], n = KIND_LAST[k] - KIND_FIRST[k] + 2, pos, tries;

    pos = b ? b - KIND_PLUS[k] - KIND_FIRST[k] + 1 : 0;        /* 0 none, 1.. the souls in order */
    for (tries = 0; tries < n; tries++) {
        pos = (pos + (d > 0 ? 1 : n - 1)) % n;
        if (pos == 0 || owned(k, KIND_FIRST[k] + pos - 1))
            break;
    }
    REC[KIND_EQUIP[k]] = (u8)(pos ? KIND_FIRST[k] + pos - 1 + KIND_PLUS[k] : 0);
}

/* The next item he holds in direction d (d 0: the item itself if he holds one, else the next). */
static void item_step(int d)
{
    unsigned i = PG_ITEM < N_ITEMS ? PG_ITEM : 0, tries;

    for (tries = 0; tries < N_ITEMS; tries++) {
        if (d || tries)
            i = (i + (d < 0 ? N_ITEMS - 1 : 1)) % N_ITEMS;
        if (REC[R_ITEMS + i])
            break;
    }
    PG_ITEM = (u8)i;
}

/* Aria's use of an item, sub_0804B36C (cvaos asm code_08040A38.s, read), on the station's figures: type 0 HP + the
 * amount if HP is under its maximum; type 1 MP + maximum / (100 / amount) if MP is under its maximum; type 2 clears
 * the ailment bits of the amount if he has one of them; type 3 HP - the amount, never under 1, if HP is over 1 (type 0
 * instead when his flags' bit 20 is set: cvaos sub_08021E38); any other type cannot be used. Each capped by the
 * maximum. Used: the count drops by one (Aria's caller, sub_0804B808). */
static void item_use(void)
{
    unsigned i = PG_ITEM, type, amount, hp = SOMA_HP, mp = SOMA_MP, used = 0;
    const u8 *it;
    u32 flags;

    if (i >= N_ITEMS || !REC[R_ITEMS + i])
        return;
    it = soma_a_items + i * 16;
    type = it[8];
    amount = it[10] | (unsigned)it[11] << 8;
    flags = rd16(R_FLAGS) | (u32)rd16(R_FLAGS + 2) << 16;
    if (type == 3 && (flags & 0x100000u))
        type = 0;
    if (type == 0 && hp < SH_MAXHP) {
        hp += amount;
        SOMA_HP = (u16)(hp > SH_MAXHP ? SH_MAXHP : hp);
        used = 1;
    } else if (type == 1 && mp < SH_MAXMP) {
        unsigned q = amount ? 100 / amount : 0;
        mp += q ? SH_MAXMP / q : SH_MAXMP;
        SOMA_MP = (u16)(mp > SH_MAXMP ? SH_MAXMP : mp);
        used = 1;
    } else if (type == 2 && (rd16(R_STATUS) & amount)) {
        unsigned st = rd16(R_STATUS) & ~amount;
        REC[R_STATUS] = (u8)st;
        REC[R_STATUS + 1] = (u8)(st >> 8);
        used = 1;
    } else if (type == 3 && hp > 1) {
        SOMA_HP = (u16)(hp > amount + 1 ? hp - amount : 1);
        used = 1;
    }
    if (used) {
        REC[R_ITEMS + i]--;
        PG_USED++;
    }
}

/* The next weapon, armour or accessory e he holds in direction d (none, 0xFF, between the last and the first where
 * none is a choice: the accessory only): Aria's counts, which include what he wears. */
static void eq_step(unsigned e, int d)
{
    unsigned n = EQ_N[e] + EQ_NONE[e], b = REC[EQ_BYTE[e]], pos, tries;

    pos = b < EQ_BASE[e] || b >= EQ_BASE[e] + EQ_N[e] ? EQ_N[e] : b - EQ_BASE[e];
    for (tries = 0; tries < n; tries++) {
        pos = (pos + (d > 0 ? 1 : n - 1)) % n;
        if (pos == EQ_N[e] || REC[EQ_COUNT[e] + pos])
            break;
    }
    if (pos < EQ_N[e])
        REC[EQ_BYTE[e]] = (u8)(EQ_BASE[e] + pos);
    else if (EQ_NONE[e])
        REC[EQ_BYTE[e]] = (u8)EQ_NOTHING;
}

static void hp_mp_row(void)
{
    unsigned c;

    for (c = 1; c < 30; c++)
        MAP[4 * 32 + c] = (u16)(PAL << 12 | GLYPH0);
    c = put_text(2, 4, "HP ");
    c = put_num(c, 4, SOMA_HP);
    if (SH_MAXHP) {
        put_char(c++, 4, '/');
        put_num(c, 4, SH_MAXHP);
    }
    c = put_text(16, 4, "MP ");
    c = put_num(c, 4, SOMA_MP);
    if (SH_MAXMP) {
        put_char(c++, 4, '/');
        put_num(c, 4, SH_MAXMP);
    }
}

static void draw(void)
{
    unsigned r, c, lv = REC[R_LEVEL];
    u32 xp = REC[R_EXP] | (u32)REC[R_EXP + 1] << 8 | (u32)REC[R_EXP + 2] << 16 | (u32)REC[R_EXP + 3] << 24;

    glyphs();
    for (r = 0; r < 32; r++)
        for (c = 0; c < 32; c++)
            MAP[r * 32 + c] = (u16)(r < 2 || r >= 20 || c >= 30 ? CLEAR_TILE : PAL << 12 | GLYPH0);
    put_text(2, 3, "SOMA CRUZ");
    if (SH_RECVALID) {
        /* m8 (section 21): his level and experience, and what the next level needs (Aria's f(level + 1)) */
        put_num(put_text(19, 3, "LV "), 3, lv);
        c = put_num(put_text(2, 5, "EXP "), 5, xp);
        if (lv < 99)
            put_num(put_text(c + 2, 5, "NEXT "), 5, (lv + 1) * (lv + 2) * (3 * lv + 11) - xp);
    }
    hp_mp_row();
    item_step(0);
    for (r = 0; r < ROWS; r++)
        soul_row(r);
    put_text(2, 19, "A: USE, ON/OFF  B: BACK");
}

static void clear(void)
{
    volatile u32 *t = (volatile u32 *)(CHARBLOCK1 + 256u * 32u);
    unsigned i;

    for (i = 0; i < 128u * 8u; i++)             /* tiles 256-383: the map and the glyphs, zero as they were */
        t[i] = 0;
}

/* Called in place of MARS's status update while Soma is the hero (soma_status_entry). */
void soma_status_page(void)
{
    u16 nw = CHANGED;

    if (!PG_DRAWN) {
        PG_CURSOR = 0;
        PG_DISPCNT = PAUSE_DISPCNT;
        PG_BG0CNT = REG_BG0CNT;
        draw();
        REG_BG0CNT = (u16)(1u << 2 | 12u << 8);   /* char base 1, screen block 12, priority 0, 256 x 256 */
        BG0_X = 0;
        BG0_Y = 0;
        PAUSE_DISPCNT = (u16)((PG_DISPCNT & ~0x6000u) | 0x0100u);   /* BG0 on, the windows off */
        PG_DRAWN = 1;
        PG_SHOWN++;
    }
    MARS_CURSOR = 0;                             /* MARS's cursor stays hidden under the page */
    if (nw & (KEY_UP | KEY_DOWN)) {
        unsigned old = PG_CURSOR;
        PG_CURSOR = (u8)((PG_CURSOR + (nw & KEY_UP ? ROWS - 1 : 1)) % ROWS);
        soul_row(old);
        soul_row(PG_CURSOR);
    } else if ((nw & (KEY_LEFT | KEY_RIGHT)) && SH_RECVALID && PG_CURSOR < 3) {
        step(PG_CURSOR, nw & KEY_RIGHT ? 1 : -1);
        soul_row(PG_CURSOR);
        PG_DRAWN |= 2;
    } else if ((nw & (KEY_LEFT | KEY_RIGHT)) && SH_RECVALID && PG_CURSOR < 6) {
        eq_step(PG_CURSOR - 3u, nw & KEY_RIGHT ? 1 : -1);
        soul_row(PG_CURSOR);
        PG_DRAWN |= 2;
    } else if ((nw & (KEY_LEFT | KEY_RIGHT)) && SH_RECVALID && PG_CURSOR == ROW_ITEM) {
        item_step(nw & KEY_RIGHT ? 1 : -1);
        soul_row(PG_CURSOR);
    } else if ((nw & 0x0001) && SH_RECVALID && PG_CURSOR == ROW_ITEM) {
        item_use();                              /* A: the item, as Aria's menu uses it */
        item_step(0);
        hp_mp_row();
        soul_row(PG_CURSOR);
        PG_DRAWN |= 2;
    } else if ((nw & 0x0001) && SH_RECVALID && PG_CURSOR >= ROW_ABIL && abil_owned(PG_CURSOR - ROW_ABIL)) {
        REC[R_ABIL_ON] ^= (u8)(1u << (PG_CURSOR - ROW_ABIL));   /* A: the ability soul on or off, as Aria's menu does */
        soul_row(PG_CURSOR);
        PG_DRAWN |= 2;
    }
    if (nw & (KEY_B | KEY_L | KEY_R | KEY_START)) {
        PAUSE_DISPCNT = PG_DISPCNT;
        REG_BG0CNT = PG_BG0CNT;
        clear();
        if (PG_DRAWN & 2) {
            soma_hero_rec_commit();              /* his record, and the unit's weapon, red soul and abilities */
            sc_resolve();
            soma_hero_abilities();
        }
        PG_DRAWN = 0;
        if ((nw & (KEY_B | KEY_L | KEY_R)) && !MARS_BUSY) {
            MARS_SUB = 0;                        /* MARS's own exit (item-select.s): back to the map */
            MARS_NEXT = 7;
        }
    }
}

/* The patch's target: MARS's status update's first eight bytes, for Samus; his page while he is the hero. */
__attribute__((naked)) void soma_status_entry(void)
{
    __asm__ volatile(
        "ldr r3, =0x03006000\n"
        "ldrb r3, [r3]\n"
        "cmp r3, #1\n"
        "beq 1f\n"
        "push {r4, r5, r6, r7, lr}\n"
        "ldr r2, =0x030011EC\n"
        "ldrh r2, [r2]\n"
        "ldr r4, =0x03001488\n"
        "ldr r3, =soma_mars_status_resume\n"
        "bx r3\n"
        "1:\n"
        "ldr r3, =soma_status_page\n"
        "bx r3\n"
        ".ltorg\n");
}

#endif
