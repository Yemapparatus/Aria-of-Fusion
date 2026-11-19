/* The Soma unit, lane W (docs/design/m8-soma-weapons.md): the castle's weapons drawn on the station as Aria draws them.
 *
 * Everything here is Aria's own data, read from the Aria half at run time (its pointers are relinked there), and Aria's
 * own drawing rule, read in cvaos and measured in the castle (tools/spikes/soma-weapons-draw/: model.py is this file's
 * rule in Python, predict.py showed it equal to Aria's OAM on every frame of the 28 placed weapons):
 *
 *  - A weapon record (59 x 28 B): +8 class, +0x12 its graphics (a 16 x 4 tile sheet), +0x13 its sprite (frames of
 *    parts), +0x14 the sprite's animation, +0x15 its palette (16 colours, OBJ row 1).
 *  - Classes 0, 2 and 3 (and the gun, 4, measured the same for the Handgun) are drawn by one rule (cvaos
 *    sub_080221CC): on the screen frame s after the press (s = 1 the first), the animation's frame at row s - 1, its
 *    parts at the part's place from his centre (mirrored when he faces left), 13 px lower crouched; gone once the
 *    animation reaches its last row (row >= total - 1) or the attack state ends.
 *  - Class 1, heavy (cvaos sub_080224BC), is a turned picture: from -0x3000 (0x10000 a turn), by 0x980 a frame for 15
 *    frames (record +0x16 = 0) or by 0xCC0 for 11 (otherwise); its centre 25 px above his (13 crouched) and 1 to 3 px
 *    forward; gone at t = Aria's table 0x080E13B8 [+0x16]. Aria draws it with an OAM matrix; the station has no room
 *    for a 32 x 32 cell in its two rows of OBJ tiles, so the turned picture is computed here with the GBA's own affine
 *    sampling (the same pixels the hardware shows for Aria's matrix and place) and shown as plain 32 x 16 halves.
 *  - Class 5, the whip (Valmanway, not placed on the station), has its own rule; it is not drawn (lane W's next piece).
 *
 * Resources (lane W, m8-orchestration.md 8): OBJ tiles 0x10-0x1F and 0x30-0x3F (16 columns by 2 rows), OBJ palette row
 * 1 (through soma_gfx.c's palette buffer), IWRAM 0x03006540-0x03006587 (struct Wd), EWRAM 0x02018000-0x02019BFF (the
 * turned picture, 1 KiB, and two parts unpacked in transparent fields, 2 x 3 KiB; inside the 12 KiB block
 * port-ram-watch.md measured free in Fusion, 0x02018000-0x0201AFFF).
 *
 * The heavy weapon's time (m8-soma-weapons.md 18): a turned picture costs the frame it is drawn on, and a frame that
 * runs past its V-blank (a lag) puts the whole station a frame behind Aria from then on, his swing included (measured:
 * without a lag the station shows the same turn step as Aria on every frame, t = 1 on the frame after the press). The
 * turn and the unpack run as ARM code from IWRAM (weapons_iw.s, 0x03006840 on, unit.json "iwram") when the range holds
 * this image; a turn whose picture the buffer already holds is not made again; the parts of a heavy weapon's first
 * frame are unpacked on the frames before the press. IWRAM 0x0300659C-0x030065AB: struct Wc, their state. */

#include "numbers.h"

typedef unsigned char u8;
typedef unsigned short u16;
typedef signed short s16;
typedef signed char s8;
typedef int s32;
typedef unsigned u32;

/* SW_MUT (build define, test images only): 1 every weapon drawn with the Knife's sheet (the fault this piece repairs);
 * 2 heavy weapons drawn unturned; 5 a heavy swing's first frame runs past its V-blank (an empty loop of a frame's
 * length: the lag that put the station a frame behind Aria); 6 the IWRAM copies never used (the cartridge's loops). */
#ifndef SW_MUT
#define SW_MUT 0
#endif

/* SW_PROF (spike images only, tools/spikes/soma-weapon-timing/): the scanline (REG_VCOUNT) at the steps of a heavy draw,
 * in lane W's unused IWRAM 0x030065B0-0x030065B6. SW_BURN=n (spike images only): n more turns of an empty loop on every
 * heavy frame, to find how much time the frame has left. SW_ROM (spike images only): as before this piece, the
 * cartridge's loops, nothing unpacked ahead, every turn made. */
#ifdef SW_PROF
#define PROF(i) (((volatile u8 *)0x030065B0)[i] = *(volatile u8 *)0x04000006)
#else
#define PROF(i) ((void)0)
#endif
#if defined(SW_ROM) || SW_MUT == 6
#define SW_FAST 0
#else
#define SW_FAST 1
#endif

extern const u8 sa_aria_weapons[];                  /* records, 59 x 28 B */
extern const u8 *const sa_aria_weapon_gfx[];        /* graphics by record +0x12 */
extern const u8 *const sa_aria_weapon_sprites[];    /* sprites by record +0x13 */
extern const u16 sa_aria_weapon_palettes[];         /* 16 colours each, by record +0x15 */
extern const u16 sa_aria_sine[];                    /* cvaos sSineTable: a quarter sine in 0.16, 0x400 entries */
extern const u8 sa_aria_heavy_life[];               /* cvaos sUnk_080E13B8: the heavy entity's last t by record +0x16 */
extern u16 sa_gOamData[];

#define S_ATTACK (*(volatile u8 *)0x0300601A)       /* soma.c: the swing clock, 1 on the press frame .. N, 0 idle */
#define W_WEAPON (*(volatile u8 *)0x03006040)       /* soma.c / combat.c: the weapon in his hands (Aria's index) */
#define C_KIND (*(volatile u8 *)0x03006200)         /* combat.c: 1 a ground swing, 2 in the air, 3 crouched */

#define VRAM_OBJ ((volatile u32 *)0x06010000)
#define SW_TILE0 0x10                               /* our 16 x 2 tiles: 0x10 + column + 32 x row */
#define SW_BUF ((volatile u32 *)0x02018000)         /* the turned picture, laid out as our tiles: row, column, 8 words */
#define SW_TEX ((volatile u8 *)0x02018400)          /* two turned parts' pictures unpacked, one byte a pixel, each in a
                                                     * 64 x 48 field (0xC00 bytes) of transparent pixels, its place
                                                     * 8 px in from the field's top and left */
#define TEX_FIELD 0xC00
#define TEX_PAD (8 * 64 + 8)
#define SW_PIECES 8

struct Piece {
    u8 sx, sy;      /* source: the sheet's tile column and row; sx 0x80 + column: the turned picture's own column */
    u8 dcol;        /* our tile column (0..15) */
    u8 wh;          /* width in tiles << 4 | height in tiles (1 or 2) */
};

struct Wd {                 /* at 0x03006540 (lane W's IWRAM, 0x03006540-0x030065BF) */
    u8 on;                  /* +0 the weapon is in this frame's OAM */
    u8 weapon;              /* +1 the weapon drawn */
    u8 kind;                /* +2 0 parts, 1 turned, 2 not drawn */
    u8 n;                   /* +3 pieces */
    u8 frame;               /* +4 the sprite frame shown */
    u8 row;                 /* +5 frames since the press, of the frame shown */
    u8 ready;               /* +6 the piece list (and a turned picture) is whole: the VBlank copy may read it */
    u8 dropped;             /* +7 pieces left out for lack of tiles or OAM (Aria's placed weapons need none left out) */
    u16 drawn;              /* +8 frames the weapon was drawn */
    u16 copies;             /* +A tile copies made */
    u16 renders;            /* +C turned pictures computed */
    u8 pal;                 /* +E the palette shown in row 1 */
    u8 entries;             /* +F OAM entries of this frame */
    u32 want;               /* +10 what our tiles must hold: weapon << 16 | frame << 8 | row, 0 nothing */
    u32 have;               /* +14 what they hold */
    struct Piece p[SW_PIECES];  /* +18 .. +37 */
    u8 firstSlot;           /* +38 the first OAM slot of this frame's entries */
    u8 pad[3];
    u32 texSheet[2];        /* +3C the sheet of the part held unpacked in SW_TEX[k], 0 none */
    u16 texPos[2];          /* +44 and its place: ty << 8 | tx */
};
#define WD (*(volatile struct Wd *)0x03006540)

struct Wc {                 /* at 0x0300659C (lane W's unused reserve after struct Ws; m8-soma-weapons.md 18) */
    u32 key[2];             /* +0 the picture SW_BUF's columns 0-7 and 8-15 hold (turn_key), 0 none */
    u8 gen[2];              /* +8 each SW_TEX field's unpacks, counted (a field's content changes with it) */
    u8 iw;                  /* +A the last heavy frame's loops ran from IWRAM */
    u8 ahead;               /* +B parts unpacked on a frame before the press */
    u16 skipped;            /* +C turns not made: the buffer held the picture */
    u8 iwCopies;            /* +E times the IWRAM image was copied in */
    u8 foreign;             /* +F frames (a heavy draw or an unpack ahead) that found the IWRAM range neither this
                             * image nor all zero */
};
#define WC (*(volatile struct Wc *)0x0300659C)

static const u8 *rec_of(u32 w) { return sa_aria_weapons + (w < 59 ? w : 0) * 28; }

/* The IWRAM copies (weapons_iw.s): copied in from the cartridge when the range reads all zero (Fusion's start-up clears
 * IWRAM below 0x03007E00, so after every boot and crossing); called only while both sentinel words read right (a
 * range that is neither is someone else's: then the cartridge's loops run). As the Samus unit's in Aria (samus.c
 * sm_iw_ready); the two never meet, as each engine's start-up clears IWRAM. */
#define SW_IW_MAGIC 0x57495753u                     /* "SWIW": .iwram_head; .iwram_tail holds its complement */
__attribute__((section(".iwram_head"), used)) const u32 sw_iw_head = SW_IW_MAGIC;
__attribute__((section(".iwram_tail"), used)) const u32 sw_iw_tail = ~SW_IW_MAGIC;
extern u32 __iwram_start[], __iwram_end[], __iwram_load[];
extern void sw_turn_iw(const u8 *tex, volatile u32 *buf, s32 pa, s32 pb, s32 pc, s32 pd);
extern void sw_unpack_iw(const u8 *sheet, u32 txty, volatile u8 *out);

static u32 sw_iw_ready(void)
{
    volatile u32 *p = (volatile u32 *)__iwram_start, *e = (volatile u32 *)__iwram_end;
    const u32 *src = (const u32 *)__iwram_load;
    if (!SW_FAST)
        return 0;
    if (*(volatile const u32 *)&sw_iw_head == SW_IW_MAGIC && *(volatile const u32 *)&sw_iw_tail == ~SW_IW_MAGIC)
        return 1;
    if (!*(volatile const u32 *)&sw_iw_head && !*(volatile const u32 *)&sw_iw_tail)
        for (; p < e && !*p; p++)
            ;
    if (p != e) {
        if (WC.foreign != 0xFF)
            WC.foreign++;
        return 0;
    }
    for (p = (volatile u32 *)__iwram_start; p < e; p++)    /* (no DMA: Fusion's V-blank uses DMA 3 too) */
        *p = *src++;
    WC.iwCopies++;
    return *(volatile const u32 *)&sw_iw_head == SW_IW_MAGIC && *(volatile const u32 *)&sw_iw_tail == ~SW_IW_MAGIC;
}

/* Called through a register only (a BL from the cartridge cannot reach IWRAM, and IWRAM code is ARM). */
#define IW_CALL(fn) ({ __typeof__(&(fn)) f_ = &(fn); __asm__("" : "+r"(f_)); f_; })

/* Row 1's colours: the palette of the weapon in his hands (soma_gfx.c soma_update_graphics). */
const u16 *sw_palette(void)
{
    return sa_aria_weapon_palettes + 16 * rec_of(W_WEAPON)[0x15];
}

static u32 rd16(const u8 *p) { return p[0] | p[1] << 8; }
static const u8 *rdp(const u8 *p) { return (const u8 *)(p[0] | p[1] << 8 | p[2] << 16 | (u32)p[3] << 24); }

/* cvaos sub_080009E4: sine of a (0x10000 a turn) in 16.16. */
static s32 sine16(s32 a)
{
    u32 v;
    a = (a + 8) & 0xFFFF;
    {
        u32 neg = a & 0x8000;
        if (neg)
            a -= 0x8000;
        if (a & 0x4000)
            v = (a & 0xFFFFBFF0) ? sa_aria_sine[(0x800F - a) >> 4] : 0x10000;
        else
            v = sa_aria_sine[a >> 4];
        return neg ? -(s32)v : (s32)v;
    }
}

static s32 q8(s32 v) { return v >= 0 ? v >> 8 : -((-v) >> 8); }
static s32 trunc16(s32 v) { return v >= 0 ? v >> 16 : -((-v) >> 16); }

/* OBJ shape and size of a w x h piece (w 8/16/32, h 8/16). */
static u32 shape_size(u32 w8, u32 h8)
{
    if (h8 == 2)
        return w8 == 1 ? (2 << 4 | 0) : w8 == 2 ? (0 << 4 | 1) : (1 << 4 | 2);
    return w8 == 1 ? (0 << 4 | 0) : w8 == 2 ? (1 << 4 | 0) : (1 << 4 | 1);
}

/* Room in our 16 x 2 tiles: free[r] is row r's next free column. Two-row pieces take both rows. */
static int take(u8 *free, u32 w8, u32 h8)
{
    u32 c;
    if (h8 == 2) {
        c = free[0] > free[1] ? free[0] : free[1];
        if (c + w8 > 16)
            return -1;
        free[0] = free[1] = (u8)(c + w8);
        return (int)c;
    }
    c = free[0] <= free[1] ? 0 : 1;
    if (free[c] + w8 > 16)
        c ^= 1;
    if (free[c] + w8 > 16)
        return -1;
    free[c] = (u8)(free[c] + w8);
    return (int)((free[c] - w8) | c << 5);         /* bit 5: the second row */
}

static void entry(u32 slot, s32 x, s32 y, u32 ss, u32 hf, u32 vf, u32 tile, u32 prio)
{
    u16 *o = sa_gOamData + 4 * slot;
    o[0] = (u16)((y & 0xFF) | (ss >> 4) << 14);
    o[1] = (u16)((x & 0x1FF) | hf << 12 | vf << 13 | (ss & 3) << 14);
    o[2] = (u16)(tile | prio << 10 | 1u << 12);
}


/* A byte of a 4 bpp sheet (two pixels) as two bytes of one pixel each: arithmetic, not data. */
#define NB(b) (u16)(((b) & 15) | ((b) >> 4) << 8)
#define NB4(b) NB(b), NB((b) + 1), NB((b) + 2), NB((b) + 3)
#define NB16(b) NB4(b), NB4((b) + 4), NB4((b) + 8), NB4((b) + 12)
#define NB64(b) NB16(b), NB16((b) + 16), NB16((b) + 32), NB16((b) + 48)
static const u16 NIB[256] = { NB64(0), NB64(64), NB64(128), NB64(192) };

/* The field of SW_TEX that holds a 32 x 32 part's picture (at sheet pixels tx, ty; tx a multiple of 8, as in every
 * weapon sprite), unpacking it if neither field does: one byte a pixel, rows 64 bytes apart, in a border of 8
 * transparent pixels (a 32 x 32 box turned about its centre samples u and v from -7 to 39 only, 16 +- 16 sqrt 2, so the
 * turning loop needs no test). A field is kept while its part is turned again: a frame of Aria's heavy weapons shares
 * a part with the frame before or keeps it (a frame change unpacks one part, not two: the station lagged a frame at
 * every frame change of Claimh Solais when both were unpacked, measured). avoid: the field the frame's other part
 * holds. */
static u32 tex_held(const u8 *sheet, u32 tx, u32 ty)
{
    u32 k;
    for (k = 0; k < 2; k++)
        if (WD.texSheet[k] == (u32)sheet && WD.texPos[k] == (ty << 8 | tx))
            return k;
    return 2;
}

static u32 tex_field(const u8 *sheet, u32 tx, u32 ty, u32 avoid, u32 fast)
{
    u32 y, x, k = tex_held(sheet, tx, ty);
    if (k < 2)
        return k;
    k = avoid == 0 ? 1 : 0;
    if (!WD.texSheet[k]) {      /* the border is cleared once a start-up (Fusion clears IWRAM, so struct Wd, then) */
        volatile u32 *f = (volatile u32 *)(SW_TEX + k * TEX_FIELD);
        for (x = 0; x < TEX_FIELD / 4; x++)
            f[x] = 0;
    }
    WC.gen[k]++;
    for (x = 0; x < 2; x++)     /* the turned pictures made from this field's old content are not this field's now */
        if (WC.key[x] && ((WC.key[x] >> 18) & 1) == k)
            WC.key[x] = 0;
    if (fast) {
        IW_CALL(sw_unpack_iw)(sheet, ty << 8 | tx, SW_TEX + k * TEX_FIELD + TEX_PAD);
        WD.texSheet[k] = (u32)sheet;
        WD.texPos[k] = (u16)(ty << 8 | tx);
        return k;
    }
    for (y = 0; y < 32; y++) {
        const u32 *src = (const u32 *)(sheet + ((ty + y) >> 3) * 0x200 + (tx >> 3) * 32 + ((ty + y) & 7) * 4);
        volatile u32 *out = (volatile u32 *)(SW_TEX + k * TEX_FIELD + TEX_PAD + y * 64);
        for (x = 0; x < 4; x++) {
            u32 w = src[x * 8];
            out[2 * x] = NIB[w & 0xFF] | (u32)NIB[(w >> 8) & 0xFF] << 16;
            out[2 * x + 1] = NIB[(w >> 16) & 0xFF] | (u32)NIB[w >> 24] << 16;
        }
    }
    WD.texSheet[k] = (u32)sheet;
    WD.texPos[k] = (u16)(ty << 8 | tx);
    return k;
}

/* The turned picture of a 32 x 32 part held in a field of SW_TEX into our columns col.. col + 7 of the buffer: rows
 * 0-15 at columns col.. col + 3, rows 16-31 at col + 4.. col + 7. The GBA's affine sampling of a 32 x 32 box (mGBA
 * software-obj.c): screen pixel (i, j) of the box shows texel u = ((pa (i - 16) + pb (j - 16)) >> 8) + 16, v the same
 * with pc, pd; outside the part nothing (here: the field's transparent border). The hot loop of this file (2 x 1024
 * pixels a frame for the largest weapons, Thumb from ROM): kept out of sw_draw, the eight pixels of a tile row in nine
 * instructions each (written out: gcc spilled its own version's values to the stack and the station lagged a frame
 * whenever his body changed frame during a two-part swing, measured). */
/* One pixel of the eight of a tile row, in Thumb: v = ya >> 8, u = xa >> 8, the texel at v * 64 + u, into its nibble;
 * then the next pixel's xa, ya (pa, pc in high registers, so that eight low ones suffice). */
#define PX(sh)                                                                                      \
    "asrs %1, %4, #8\n\t" "lsls %1, %1, #6\n\t" "asrs %2, %3, #8\n\t" "adds %1, %1, %2\n\t"   \
    "ldrb %1, [%5, %1]\n\t" "lsls %1, %1, #" #sh "\n\t" "orrs %0, %1\n\t"                       \
    "add %3, %3, %6\n\t" "add %4, %4, %7\n\t"

static __attribute__((noinline)) void turn32(const u8 *tex, volatile u32 *buf, s32 pa, s32 pb, s32 pc, s32 pd)
{
    s32 j, tc;
    for (j = 0; j < 32; j++) {
        volatile u32 *out = buf + (((j >> 3) & 1) * 16 + (j >> 4) * 4) * 8 + (j & 7);
        s32 xa = pa * -16 + pb * (j - 16) + (16 << 8);
        s32 ya = pc * -16 + pd * (j - 16) + (16 << 8);
        for (tc = 0; tc < 4; tc++) {
            u32 word, t1, t2;
            register s32 hpa __asm__("r8") = pa;
            register s32 hpc __asm__("r9") = pc;
            __asm__ volatile(".syntax unified\n\t" "asrs %1, %4, #8\n\t" "lsls %1, %1, #6\n\t" "asrs %2, %3, #8\n\t"
                             "adds %1, %1, %2\n\t" "ldrb %0, [%5, %1]\n\t" "add %3, %3, %6\n\t"
                             "add %4, %4, %7\n\t"
                             PX(4) PX(8) PX(12) PX(16) PX(20) PX(24) PX(28)
                             : "=&l"(word), "=&l"(t1), "=&l"(t2), "+l"(xa), "+l"(ya)
                             : "l"(tex), "r"(hpa), "r"(hpc)
                             : "cc", "memory");
            out[tc * 8] = word;
        }
    }
}
#undef PX

/* The turned picture of the part in field k into the buffer's columns col.. col + 7, from IWRAM when fast, unless those
 * columns hold it already: the same field's same unpack turned by the same angle the same way (the last steps of a
 * heavy swing keep their angle, and a frame keeps its parts; measured, m8-soma-weapons.md 18). */
static void turn_part(u32 k, u32 col, s32 ang, u32 left, s32 pa, s32 pb, s32 pc, s32 pd, u32 fast)
{   /* key: which field, the angle and the facing (tex_field clears a key whose field it unpacks again) */
    u32 b = col >> 3, key = 1u << 20 | k << 18 | left << 17 | ((u32)ang & 0xFFFF);
    const u8 *tex = (const u8 *)(SW_TEX + k * TEX_FIELD + TEX_PAD);
#ifndef SW_ROM
    if (b < 2 && WC.key[b] == key) {
        WC.skipped++;
        return;
    }
#endif
    if (fast)
        IW_CALL(sw_turn_iw)(tex, SW_BUF + col * 8, pa, pb, pc, pd);
    else
        turn32(tex, SW_BUF + col * 8, pa, pb, pc, pd);
    WD.renders++;
    if (b < 2)
        WC.key[b] = key;
}

/* An idle frame (no swing) with a heavy weapon in his hands: one part of the first frame of its animation unpacked if
 * neither field holds it, so that the press frame turns the parts only (that frame unpacked both parts and ran past
 * its V-blank on the MARS demo base, measured). */
static void unpack_ahead(void)
{
    const u8 *rec = rec_of(W_WEAPON), *sp, *an, *fr, *parts, *sheet;
    u32 np, i, held[2] = { 2, 2 };
    if (rec[8] != 1)
        return;
    sp = sa_aria_weapon_sprites[rec[0x13]];
    sheet = sa_aria_weapon_gfx[SW_MUT == 1 ? 4 : rec[0x12]] + 4;
    an = rdp(rdp(sp + 12) + 4 * rec[0x14]);
    fr = rdp(sp + 4) + 16 * an[4];
    np = fr[5];
    parts = rdp(fr + 12);
    for (i = 0; i < np && i < 2; i++) {
        const u8 *p = parts + 12 * i;
        if (p[6] != 32 || p[7] != 32)
            return;
        held[i] = tex_held(sheet, p[4], p[5]);
    }
    for (i = 0; i < np && i < 2; i++)
        if (held[i] == 2) {     /* one a frame, beside the other part's field */
            tex_field(sheet, parts[12 * i + 4], parts[12 * i + 5], held[i ^ 1], sw_iw_ready());
            WC.ahead++;
            return;
        }
}

/* soma_gfx.c sa_hero_draw, before his body (Aria draws the weapon in front of him: its OAM entry comes first). bx, by:
 * his body cell's top-left on screen; left: he faces left. Writes the weapon's entries from slot, leaving room for his
 * body's two; returns the next slot. */
u32 sw_draw(u32 slot, s32 bx, s32 by, u32 left, u32 prio)
{
    const u8 *rec, *sp, *fr, *parts, *an, *sheet;
    u32 s = S_ATTACK, r, cls, f, tot, acc, cnt, i, np, n = 0;
    u8 freecol[2] = { 0, 0 };
    WD.on = 0;
    WD.entries = 0;
    WD.ready = 0;
    WD.firstSlot = (u8)slot;
    if (!s || C_KIND < 1 || C_KIND > 3) {
        WD.want = 0;
#ifndef SW_ROM
        if (!s)
            unpack_ahead();
#endif
        return slot;
    }
    r = s - 1;
    rec = rec_of(W_WEAPON);
    cls = rec[8];
    WD.weapon = W_WEAPON < 59 ? W_WEAPON : 0;
    WD.pal = rec[0x15];
    WD.kind = cls == 1 ? 1 : cls == 5 ? 2 : 0;
    if (WD.kind == 2) {
        WD.want = 0;
        return slot;
    }
    sp = sa_aria_weapon_sprites[rec[0x13]];
    sheet = sa_aria_weapon_gfx[SW_MUT == 1 ? 4 : rec[0x12]] + 4;
    /* the animation's frame at row r; it holds its last frame */
    an = rdp(rdp(sp + 12) + 4 * rec[0x14]);
    cnt = rd16(an);
    tot = 0;
    for (i = 0; i < cnt; i++)
        tot += an[4 + 4 * i + 1];
    f = an[4 + 4 * (cnt - 1)];
    for (i = 0, acc = 0; i < cnt; i++) {
        acc += an[4 + 4 * i + 1];
        if (r < acc) {
            f = an[4 + 4 * i];
            break;
        }
    }
    fr = rdp(sp + 4) + 16 * f;
    np = fr[5];
    parts = rdp(fr + 12);
    WD.frame = (u8)f;
    WD.row = (u8)r;
    if (WD.kind == 0) {
        s32 ey = by + 47 + (C_KIND == 3 ? 13 : 0), ex = bx + 32;
        if (r + 1 >= tot) {
            WD.want = 0;
            return slot;
        }
        /* the pieces, in the parts' order (that is Aria's OAM order: where parts overlap, the first is in front) */
        s16 xs[SW_PIECES], ys[SW_PIECES];
        u8 fl8[SW_PIECES];
        u32 m = 0, pass;
        for (i = 0; i < np; i++) {
            const u8 *p = parts + 12 * i;
            s32 px = (s8)p[0], py = (s8)p[1];
            u32 tx = p[4] >> 3, ty = p[5] >> 3, w8 = p[6] >> 3, h8 = p[7] >> 3, fl = p[10];
            u32 hf = (left ? 1u : 0u) ^ ((fl >> 1) & 1), vf = fl & 1, b, c;
            s32 x = left ? -px - (s32)(w8 * 8) : px;
            for (b = 0; b < h8; b += 2) {
                u32 bh = h8 - b >= 2 ? 2 : 1;
                for (c = 0; c < w8; c += 4) {
                    u32 bw = w8 - c >= 4 ? 4 : w8 - c;
                    if (bw == 3)
                        bw = 2;                     /* (no 24-wide part in Aria's weapons; drawn as 16) */
                    if (m >= SW_PIECES) {
                        WD.dropped++;
                        continue;
                    }
                    /* the piece's place in the part, flipped with the part */
                    xs[m] = (s16)(ex + x + (hf ? (s32)((w8 - c - bw) * 8) : (s32)(c * 8)));
                    ys[m] = (s16)(ey + py + (vf ? (s32)((h8 - b - bh) * 8) : (s32)(b * 8)));
                    fl8[m] = (u8)(hf | vf << 1);
                    WD.p[m].sx = (u8)(tx + c);
                    WD.p[m].sy = (u8)(ty + b);
                    WD.p[m].dcol = 0xFF;
                    WD.p[m].wh = (u8)(bw << 4 | bh);
                    m++;
                }
            }
        }
        /* our tiles: the two-row pieces first, then the one-row ones */
        for (pass = 0; pass < 2; pass++)
            for (i = 0; i < m; i++) {
                u32 bw = WD.p[i].wh >> 4, bh = WD.p[i].wh & 15;
                int col;
                if ((bh == 2) != (pass == 0))
                    continue;
                col = take(freecol, bw, bh);
                if (col >= 0)
                    WD.p[i].dcol = (u8)col;
            }
        /* the entries, in the parts' order; a piece without tiles or OAM room is left out (and its slot in WD.p) */
        for (i = 0; i < m; i++) {
            u32 col = WD.p[i].dcol;
            if (col == 0xFF || slot + 1 + 2 > 128) {
                WD.dropped++;
                continue;
            }
            WD.p[n] = WD.p[i];
            entry(slot, xs[i], ys[i], shape_size(WD.p[i].wh >> 4, WD.p[i].wh & 15), fl8[i] & 1, fl8[i] >> 1,
                  SW_TILE0 + (col & 31) + ((col >> 5) ? 32 : 0), prio);
            n++;
            slot++;
        }
        WD.n = (u8)n;
        WD.want = WD.weapon << 16 | f << 8 | 0x80;     /* the tiles depend on the frame only */
    } else {
        /* heavy: Aria's turned picture */
        u32 b16 = rec[0x16], t = r + 1, last = b16 == 0 ? 16 : 12, per = b16 == 0 ? 5 : 4;
        s32 step = b16 == 0 ? 0x980 : 0xCC0, ang, off, sn, cs, pa, pb, pc, pd, m0, m1, m2, m3, ex, ey;
        u32 field = 2;          /* the SW_TEX field of the frame's part before, 2 none */
        u32 fast, hold1;        /* the field that holds the frame's second part already, 2 none */
        if (t >= sa_aria_heavy_life[b16]) {
            WD.want = 0;
            return slot;
        }
        PROF(0);
#ifdef SW_BURN
        for (i = 0; i < SW_BURN; i++)
            __asm__ volatile("");
#endif
#if SW_MUT == 5
        if (t == 1)             /* the mutation: about a frame's worth of cycles on the press frame */
            for (i = 0; i < 40000; i++)
                __asm__ volatile("");
#endif
        fast = sw_iw_ready();
        WC.iw = (u8)fast;
        hold1 = np > 1 ? tex_held(sheet, parts[12 + 4], parts[12 + 5]) : 2;
        ang = -0x3000 + (s32)(t < last - 1 ? t : last - 1) * step;
        off = (s32)(t / per + 1);
        if (off > 3)
            off = 3;
        if (left) {
            ang = -ang;
            off = -off;
        }
        if (SW_MUT == 2)
            ang = 0;
        sn = sine16(ang);
        cs = sine16(ang + 0x4000);
        pa = q8(cs);
        pb = q8(sn);
        pc = q8(-sn);
        pd = q8(cs);
        if (left) {
            pa = -pa;
            pb = -pb;
        }
        m0 = cs >> 8;
        m1 = (-sn) >> 8;
        m2 = sn >> 8;
        m3 = cs >> 8;
        /* Aria's heavy entity is placed by whole pixels (cvaos sub_080224BC writes the high half of its place from
         * his each frame; its fraction stays 0, measured: his 147.5 px, its 144.0) */
        ex = (bx + 32 + off) << 16;
        ey = (by + 47 - 25 + (C_KIND == 3 ? 12 : 0)) << 16;
        for (i = 0; i < np; i++) {
            const u8 *p = parts + 12 * i;
            s32 px = (s8)p[0], py = (s8)p[1];
            u32 w = p[6], h = p[7], w8 = w >> 3, bands = (h + 15) >> 4, b, ok = 1;
            s32 x = left ? -px - (s32)w : px, vx, vy, X, Y;
            int cols[2];
            if (w != 32 || h != 32 || i > 1)
                ok = 0;             /* (Aria's heavy weapons: 32 x 32 parts, at most two a frame) */
            for (b = 0; ok && b < bands; b++)
                if (n + b >= SW_PIECES || slot + b + 1 + 2 > 128 || (cols[b] = take(freecol, w8, 2)) < 0)
                    ok = 0;
            if (!ok) {
                WD.dropped++;
                continue;
            }
            vx = (x << 16) + (s32)(w << 15);
            vy = (py << 16) + (s32)(h << 15);
            X = trunc16(m0 * (vx >> 8) + m1 * (vy >> 8) - (s32)(w << 15) + ex);
            Y = trunc16(m2 * (vx >> 8) + m3 * (vy >> 8) - (s32)(h << 15) + ey);
            PROF(1 + 2 * i);
            field = tex_field(sheet, p[4], p[5], i == 0 ? hold1 : field, fast);
            PROF(2 + 2 * i);
            turn_part(field, (u32)cols[0], ang, left, pa, pb, pc, pd, fast);
            PROF(3 + 2 * i);
            for (b = 0; b < bands; b++) {
                WD.p[n].sx = (u8)(0x80 | (cols[0] + b * w8));
                WD.p[n].sy = 0;
                WD.p[n].dcol = (u8)cols[b];
                WD.p[n].wh = (u8)(w8 << 4 | 2);
                entry(slot, X, Y + 16 * (s32)b, shape_size(w8, 2), 0, 0, SW_TILE0 + (u32)cols[b], prio);
                n++;
                slot++;
            }
        }
        WD.n = (u8)n;
        WD.want = WD.weapon << 16 | f << 8 | r;
        PROF(6);
    }
    WD.ready = 1;
    if (n) {
        WD.on = 1;
        WD.drawn++;
        WD.entries = (u8)n;
    }
    return slot;
}

/* The turned picture's columns must sit where the pieces point: turn() writes band b of a part at column
 * cols[0] + b * w8, and take() hands out consecutive columns for the two bands of one part (both rows free from the
 * same cursor), so cols[1] == cols[0] + w8. */

/* VBlank (soma_gfx.c sa_hero_transfer): our tiles for the weapon drawn, copied when they change or were overwritten
 * (a room load rewrites OBJ VRAM; the first word of the first piece is compared, as for his body). */
void sw_transfer(void)
{
    u32 i, rr, c, wd, same;
    if (!WD.want || !WD.n)
        return;
    if (!WD.ready)
        return;                 /* a VBlank inside sw_draw: the list is being written */
    same = WD.have == WD.want;
    if (WD.kind == 1) {
        same = same && VRAM_OBJ[(SW_TILE0 + WD.p[0].dcol) * 8] == SW_BUF[(WD.p[0].sx & 0x7F) * 8];
    } else {
        const u8 *sheet = sa_aria_weapon_gfx[SW_MUT == 1 ? 4 : rec_of(WD.weapon)[0x12]] + 4;
        const u32 *src = (const u32 *)(sheet + WD.p[0].sy * 0x200 + WD.p[0].sx * 32);
        same = same && VRAM_OBJ[(SW_TILE0 + (WD.p[0].dcol & 31) + ((WD.p[0].dcol >> 5) ? 32 : 0)) * 8] == src[0];
    }
    if (same)
        return;
    for (i = 0; i < WD.n; i++) {
        u32 w8 = WD.p[i].wh >> 4, h8 = WD.p[i].wh & 15, dc = WD.p[i].dcol & 31, drow = WD.p[i].dcol >> 5;
        for (rr = 0; rr < h8; rr++) {
            volatile u32 *dst = VRAM_OBJ + (SW_TILE0 + dc + 32 * (drow + rr)) * 8;
            if (WD.kind == 1) {
                volatile u32 *s = SW_BUF + (rr * 16 + (WD.p[i].sx & 0x7F)) * 8;
                for (wd = 0; wd < w8 * 8; wd++)
                    dst[wd] = s[wd];
            } else {
                const u8 *sheet = sa_aria_weapon_gfx[SW_MUT == 1 ? 4 : rec_of(WD.weapon)[0x12]] + 4;
                const u32 *s = (const u32 *)(sheet + (WD.p[i].sy + rr) * 0x200 + WD.p[i].sx * 32);
                for (c = 0; c < w8 * 8; c++)
                    dst[c] = s[c];      /* (every sheet starts 4 bytes after a word-aligned header) */
            }
        }
    }
    WD.have = WD.want;
    WD.copies++;
}

/* ---- W2: the swing classes, as Aria swings them (docs/design/m8-soma-weapons.md 10-14) ----
 *
 * Measured in the castle (tools/spikes/soma-weapons-swing/aria_swing.py) and read in cvaos:
 *  - His animation for a swing: Aria's table of tables (cvaos sub_080233BC, its list sUnk_084F1238), indexed by class
 *    x 3 + record +0x16 in his stance (ground, crouched, in the air), and by class for the recovery (standing,
 *    crouched). The five tables lie together in the Aria half from 0x080E1374 (sa_aria_swing_tables): ground +0,
 *    standing recovery +0x12, crouched +0x18, crouched recovery +0x2A, air +0x30.
 *  - The weapon's attack box: the weapon entity's (cvaos sub_080221CC for classes 0, 2, 3; sub_080224BC for heavy),
 *    set only when its sprite frame changes: the new frame's first hit box {s8 x, s8 y, u8 w, u8 h}, or none when the
 *    frame has no hit box (the frame it starts on never sets one). The entity sits at his place, 13 px lower crouched;
 *    the heavy one 25 px above (13 crouched) and 1 to 3 px forward (W1's rule). Facing left the box is mirrored:
 *    x from X - bx - w + 1 to X - bx (cvaos sub_08041688, read). It is gone when the entity is: classes 0, 2, 3 at row
 *    total - 1, heavy at t = Aria's life table [+0x16].
 *  - The gun (class 4, cvaos sub_08022A54): a fixed box {-8, -4, 16, 8} live from row 2, 8 px in front of him and 28
 *    above (16 crouched), moving on 8 px a frame from row 3; it stops (its box gone) at the first wall at its place or
 *    the first enemy it touches; gone at row total - 1.
 *  - A swing begun in the air that lands goes on with the ground animation at the same entry and tick when the record's
 *    +0x10 has bit 0x2000 (cvaos, the attack state's handler at 0x0801C4D4 with sub_08023424); otherwise it ends. */

extern const u8 sa_aria_swing_tables[];
extern const u32 sa_aria_anim_list[];

struct Ws {                 /* at 0x03006588 (lane W's IWRAM, after struct Wd) */
    u8 act;                 /* +0 the attack box is live this frame */
    u8 row;                 /* +1 the row it was computed for (frames since the press) */
    u8 gun;                 /* +2 the gun's shot: 0 flying (or none), 1 stopped by a wall, 2 stopped by an enemy */
    u8 frame;               /* +3 the sprite frame whose box is live */
    s16 l, r, t, b;         /* +4 the box, Fusion sub-pixels, inclusive */
    u16 frames;             /* +C frames with a live box (diagnostic) */
    u8 landN;               /* +E N after a landing that went on (diagnostic) */
    u8 lands;               /* +F landings that went on */
    u16 ox, oy;             /* +10 his place the box was computed for (Fusion sub-pixels; for the checks) */
};
#define WS (*(volatile struct Ws *)0x03006588)

/* The animation of his swing: stance 0 ground, 1 air, 2 crouched (soma.c's order). Valmanway (class 5, not placed on
 * the station; Aria's table has 0xFF for it) swings as the Knife. */
u32 sw_anim(u32 stance)
{
    const u8 *rec = rec_of(W_WEAPON);
    u32 cls = rec[8], sub = rec[0x16], i = cls * 3 + sub, a;
    static const u8 off[3] = { 0x00, 0x30, 0x18 };
#if SW_MUT == 3
    { static const u8 old[3][3] = { { 4, 8, 6 }, { 45, 47, 48 }, { 66, 67, 68 } };    /* the unit before W2 */
      return old[cls == 1 ? 1 : cls == 2 ? 2 : 0][stance]; }
#else
    a = i < 18 ? sa_aria_swing_tables[off[stance] + i] : 0xFF;
    return a == 0xFF ? sa_aria_swing_tables[off[stance] + 1] : a;
#endif
}

/* The recovery animation after a standing (crouched = 0) or crouched swing. */
u32 sw_end_anim(u32 crouched)
{
    u32 cls = rec_of(W_WEAPON)[8];
#if SW_MUT == 3
    return crouched ? 7 : cls == 2 ? 72 : 5;
#else
    return sa_aria_swing_tables[(crouched ? 0x2A : 0x12) + (cls < 6 ? cls : 0)];
#endif
}

/* A swing in the air that lands goes on (record +0x10 bit 0x2000). */
u32 sw_lands_on(void)
{
    const u8 *rec = rec_of(W_WEAPON);
#if SW_MUT == 3
    return rec[8] != 0;
#else
    return (rec[0x11] & 0x20) != 0;
#endif
}

/* He landed with a swing that goes on: the ground animation from the entry and tick his air animation reached, and the
 * attack state's new length. t: the swing clock of this frame (1 on the press); entry, tick: his animation's after the
 * frame before (soma_gfx.c struct Anim, the same as Aria's +0x6E, +0x6F). This frame ticks that entry once more with
 * the ground animation's duration, as Aria does after it restores them; the state ends when the entries run out. */
u32 sw_land_n(u32 anim, u32 t, u32 entry, u32 tick)
{
    const u8 *p = (const u8 *)sa_aria_anim_list[anim];
    u32 cnt = p[0] | p[1] << 8, i, rem;
    if (entry >= cnt)
        return t;
    rem = p[4 + 4 * entry + 1] > tick + 1 ? p[4 + 4 * entry + 1] - tick : 1;
    for (i = entry + 1; i < cnt; i++)
        rem += p[4 + 4 * i + 1];
    rem = t + rem - 1;
    WS.landN = (u8)(rem > 250 ? 250 : rem);
    WS.lands++;
    return WS.landN;
}

/* The attack box at row r (frames since the press) for his place (x, y: Fusion sub-pixels, his centre and feet),
 * facing left or not, crouched or not. Returns 1 with the box in WS when it is live. solid(y, x) is soma.c's clipdata
 * test, for the gun's shot. */
u32 sw_box(u32 r, s32 x, s32 y, u32 left, u32 crouched, int (*solid)(s32, s32))
{
    const u8 *rec = rec_of(W_WEAPON), *sp, *an, *fr, *hb = 0;
    u32 cls = rec[8], cnt, i, e, tot, acc;
    s32 ex = 0, ey = 0, bx, by, bw, bh, x0, x1;
    WS.act = 0;
    WS.row = (u8)r;
    WS.ox = (u16)x;
    WS.oy = (u16)y;
    if (r == 0)
        WS.gun = 0;
    sp = sa_aria_weapon_sprites[rec[0x13]];
    an = rdp(rdp(sp + 12) + 4 * rec[0x14]);
    cnt = rd16(an);
    for (i = 0, tot = 0; i < cnt; i++)
        tot += an[4 + 4 * i + 1];
    if (cls == 4) {
        /* the gun's shot */
        s32 g = 8 + (r >= 3 ? 8 * ((s32)r - 2) : 0);
        if (r + 1 >= tot || WS.gun)
            return 0;
        ex = x + (left ? -g : g) * 4;
        ey = y + (-28 + (crouched ? 12 : 0)) * 4;
        if (solid && solid(ey, ex)) {
            WS.gun = 1;                 /* Aria: a spark, sound 0x14E, and the box is gone (not drawn here) */
            return 0;
        }
        if (r < 2)
            return 0;
        bx = -8; by = -4; bw = 16; bh = 8;
    } else {
        if (cls == 1) {
            u32 b16 = rec[0x16], t = r + 1, per = b16 == 0 ? 5 : 4;
            s32 off = (s32)(t / per + 1);
            if (t >= sa_aria_heavy_life[b16])
                return 0;
            if (off > 3)
                off = 3;
            ex = x + (left ? -off : off) * 4;
            ey = y + (-25 + (crouched ? 12 : 0)) * 4;
        } else {
            if (r + 1 >= tot)
                return 0;
            ex = x;
            ey = y + (crouched ? 13 : 0) * 4;
        }
        /* the entry at row r, then the last entry at or before it where the frame changed */
        for (e = 0, acc = 0; e < cnt; e++) {
            acc += an[4 + 4 * e + 1];
            if (r < acc)
                break;
        }
        if (e >= cnt)
            e = cnt - 1;
        while (e > 0 && an[4 + 4 * e] == an[4 + 4 * (e - 1)])
            e--;
        if (e == 0)
            return 0;               /* the frame it starts on never sets a box */
        fr = rdp(sp + 4) + 16 * an[4 + 4 * e];
        if (!fr[4])
            return 0;
        hb = rdp(fr + 8);
        WS.frame = an[4 + 4 * e];
        bx = (s8)hb[0]; by = (s8)hb[1]; bw = hb[2]; bh = hb[3];
#if SW_MUT == 4
        by += 12;                   /* the box 12 px lower than Aria's (a standing slash that reaches a Hornoad) */
#endif
    }
    if (bw <= 1 || bh <= 1)
        return 0;                   /* (cvaos sub_08041688: a box 1 px wide or tall touches nothing) */
    x0 = left ? -bx - bw + 1 : bx;
    x1 = x0 + bw - 1;
    WS.l = (s16)(ex + 4 * x0);
    WS.r = (s16)(ex + 4 * x1 + 3);
    WS.t = (s16)(ey + 4 * by);
    WS.b = (s16)(ey + 4 * (by + bh - 1) + 3);
    WS.act = 1;
    WS.frames++;
    return 1;
}

/* The gun's shot touched an enemy: it stops there (cvaos sub_080234B0, its hit function). */
void sw_gun_hit(void)
{
    if (rec_of(W_WEAPON)[8] == 4)
        WS.gun = 2;
}
