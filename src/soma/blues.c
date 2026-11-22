/* Lane O2, round 5 (docs/design/m8-soma-souls.md 20 on): the blue souls' companions on the station, and the drawer they
 * share.
 *
 * The drawer (m8-soma-souls.md 20): Shadow Knight's (section 9) made generic. A companion is Aria's sprite (frames +4,
 * animations +12, as weapons.c reads it), a 16-tile-wide sheet of its tiles and one row of colours, the three named per
 * companion in CD_GFX below with the function that says where its objects are this frame (each one of the sprite's
 * frames at a world pixel, or with CD_REL an offset from his whole pixel and feet, mirrored with CD_MIRROR): the
 * objects are read from the companion's own state when drawn, not kept here. They take the room's highest free sprite
 * graphics slot (combat.c sc_free_gfx_slot, the LEVEL UP sign's lv_free_slot: 64 tiles in two rows of 32) and its
 * palette row 8 + slot. The frames drawn decide the slot's layout, frame by frame in rising order: each part a cell of
 * the sheet (a 32-tall part as two 32 x 16 halves; 16-tall pieces side by side from column 0, 8-tall ones from column 31
 * down in the row with more room), a cell another part already uses taking its tiles (Bone Pillar's flame frames 3-5
 * are one cell flipped). The cells are copied in the VBlank when the set of frames drawn (or the room) changes, the
 * colours every frame it shows. The slot is chosen when the companion comes out and again at each room change. No slot
 * free: it acts undrawn; a part with no room left in the slot is not drawn. While the LEVEL UP sign or a broken canister
 * holds the slot it is not drawn, and its tiles are copied again after. While a companion is out the element hit
 * graphics stand aside (elemfx.c SLOT_HELD, which reads CD.kind). Growing (Aria's scale +0x28, +0x2C, while its growing
 * state lasts), its parts are affine with OAM matrix 25 (the Giant Ghost's: one blue soul at a time), each part's
 * middle scaled about its object's place.
 *
 * IWRAM 0x03006C00-0x03006C3F (lane O2's round-5 range, the coordinating session's r5-ram.md; m3-heroes.md 6): struct Cd
 * below, +0 .. +0x15, then the companion's own state from +0x16 (one blue soul is out at a time; its +0 is nonzero while
 * it is out). */

typedef unsigned char u8;
typedef signed char s8;
typedef unsigned short u16;
typedef signed short s16;
typedef unsigned u32;
typedef signed s32;

#define CD_PIECES 24                                     /* parts of the slot's layout */
#define CD_MATRIX 25
#define CD_REL 0x80                                      /* an object's place is an offset from his whole pixel, feet */
#define CD_MIRROR 0x01                                   /* drawn mirrored */
#define CD_MAX_OBJS 8
#define CD_ROT 0x02                                      /* (lane O2c) turned by rot with matrix mtx about (fx, fy) */
#define CD_MTX_FREE 0xF0                                 /* mtx: a matrix of a Fusion sprite slot nobody holds (cd_draw) */
#define CD_FREE_N 6                                      /* round 6: up to six of them a frame (Death's seven sickles) */

/* An object: one of the sprite's frames at (x, y) (world px; with CD_REL from his whole pixel and feet). With CD_ROT
 * (lane O2c, Creaking Skull's neck, m8-soma-souls.md 27) it is turned as Aria's affine entities are: its place
 * (fx, fy) in 16.16 world px, its angle rot (0x10000 a turn) and OAM matrix mtx (CD_MTX_FREE + k: the k-th free one). */
struct CdObj { s16 x, y; u8 frame, fl; u16 rot; u8 mtx, pad; s32 fx, fy, sc; };   /* sc (lane O2d): a turned object's
                                                                                * own scale, 16.16 (0: the drawer's) */
struct Cd {                 /* at 0x03006C00 */
    u8 kind;                /* +0 the companion out (CD_* below), 0 none: the slot is held while it is set */
    u8 aff;                 /* +1 its parts affine with matrix 25 this frame (Aria: while it grows, at any scale) */
    u8 slot;                /* +2 the sprite graphics slot its pictures take, plus one; 0 none free */
    u8 shown;               /* +3 drawn this frame: the VBlank copies its cells and colours */
    u8 slotArea, slotRoom;  /* +4 +5 the room its slot was chosen in (the next room's set may take it) */
    u8 area, room;          /* +6 +7 the room its tiles were copied in (Fusion reloads the slots at a room change) */
    u32 mask;               /* +8 the frames drawn this frame, bit f */
    u32 copied;             /* +0xC the frames whose cells the slot holds, 0 none */
    u16 sx, sy;             /* +0x10 +0x12 its scale, 1/4096 */
    u8 drawn;               /* +0x14 frames drawn (diagnostic, wraps) */
    u8 drain;               /* +0x15 frames toward its next MP (blues_step) */
};
#define CD (*(volatile struct Cd *)0x03006C00)
/* Round 6's playtest batch (cd_draw, m8-soma-souls.md 51.1): the red souls' tiles in place of a slot */
#define CD_FB (*(volatile u8 *)0x03006EE3)               /* 1 while drawn there this frame (combat.c reads cd_row2) */
#define CD_FB_CELLS (*(volatile u8 *)0x03006EE4)         /* where CD.copied's cells are: 0 its slot, 1 there */

#define LV_N (*(volatile u8 *)0x0300648A)                /* combat.c struct Lv +0 (the sign shows), +4 (its slot + 1) */
#define LV_SLOT (*(volatile u8 *)0x0300648E)
#define F_AREA (*(volatile u8 *)0x0300002C)              /* mf gCurrentArea, gCurrentRoom */
#define F_ROOM (*(volatile u8 *)0x0300002D)
#define S_X (*(volatile s32 *)0x03006004)                /* soma.c's state: his place, 1/1024 px */
#define S_Y (*(volatile s32 *)0x03006008)
#define VRAM_OBJ ((volatile u32 *)0x06010000)
#define OBJ_PAL ((volatile u16 *)0x05000200)

extern u16 sa_gOamData[];
extern volatile u16 sa_gBg1XPosition, sa_gBg1YPosition;
extern u32 sc_free_gfx_slot(void);                       /* combat.c, lane O2 hook (the sign's lv_free_slot) */
extern u32 sc_slot_fusion(u32 s1);                       /* combat.c, lane B (13.3): Fusion's escape holds the slot */

/* The companions' pictures (symbols.txt, lane O2): Aria's sheet (after its 4-byte header), colours (after theirs) and
 * sprite, as each Skill...Use loads them (read). */
extern const u8 soma_a_sk_sheet[], soma_a_sk_sprite[];
extern const u16 soma_a_sk_palette[];
extern const u8 soma_a_witch_sheet[], soma_a_witch_sprite[];
extern const u16 soma_a_witch_palette[];
extern const u8 soma_a_bp_sheet[], soma_a_bp_sprite[];
extern const u16 soma_a_bp_palette[];
extern const u8 soma_a_cag_sheet[], soma_a_cag_sprite[];
extern const u16 soma_a_cag_palette[];
extern const u8 soma_a_bg_sheet[], soma_a_bg_sprite[];
extern const u16 soma_a_bg_palette[];
extern const u8 soma_a_cs_sheet[], soma_a_cs_sprite[];
extern const u16 soma_a_cs_palette[];
extern const u8 soma_a_pe_sheet[], soma_a_pe_sprite[];
extern const u16 soma_a_pe_palette[];

static u32 sk_obj(u32 i, struct CdObj *o);
static u32 wi_obj(u32 i, struct CdObj *o);
static u32 bp_obj(u32 i, struct CdObj *o);
static u32 cg_obj(u32 i, struct CdObj *o);
static u32 bg_obj(u32 i, struct CdObj *o);
static u32 cs_obj(u32 i, struct CdObj *o);
static u32 pe_obj(u32 i, struct CdObj *o);
static u32 im_obj(u32 i, struct CdObj *o);
static u32 al_obj(u32 i, struct CdObj *o);
static u32 de_obj(u32 i, struct CdObj *o);
static u32 sf_obj(u32 i, struct CdObj *o);
static u32 au_obj(u32 i, struct CdObj *o);
extern const u8 soma_a_sf_sheet[], soma_a_sf_sprite[], soma_a_au_sheet[], soma_a_au_sprite[];
extern const u16 soma_a_sf_palette[], soma_a_au_palette[];
extern const u8 soma_a_de_sheet[], soma_a_de_sprite[];
extern const u16 soma_a_de_palette[];
extern const u8 soma_a_al_sheet[], soma_a_al_sprite[];
extern const u16 soma_a_al_palette[];
extern const u8 soma_a_imp_sheet[], soma_a_imp_sprite[];
extern const u16 soma_a_imp_palette[];

struct CdGfx { const u8 *sheet; const u16 *pal; const u8 *sprite; u32 (*obj)(u32 i, struct CdObj *o); };
static const struct CdGfx CD_GFX[] = {
    {0, 0, 0, 0},
    {soma_a_sk_sheet, soma_a_sk_palette, soma_a_sk_sprite, sk_obj},          /* CD_KNIGHT: Shadow Knight (section 9) */
    {soma_a_witch_sheet, soma_a_witch_palette, soma_a_witch_sprite, wi_obj}, /* CD_WITCH: Witch's shield (21) */
    {soma_a_bp_sheet, soma_a_bp_palette, soma_a_bp_sprite, bp_obj},          /* CD_BONE_PILLAR: its pillar, flames (22) */
    {soma_a_cag_sheet, soma_a_cag_palette, soma_a_cag_sprite, cg_obj},       /* CD_CAGNAZZO: its fist (23) */
    {soma_a_bg_sheet, soma_a_bg_palette, soma_a_bg_sprite, bg_obj},          /* CD_BIG_GOLEM: the golem (24) */
    {soma_a_cs_sheet, soma_a_cs_palette, soma_a_cs_sprite, cs_obj},          /* CD_SKULL: Creaking Skull's neck (27) */
    {soma_a_pe_sheet, soma_a_pe_palette, soma_a_pe_sprite, pe_obj},          /* CD_PERSEPHONE: the maid (28) */
    {soma_a_imp_sheet, soma_a_imp_palette, soma_a_imp_sprite, im_obj},       /* CD_IMP: the familiar (lane O2d, 32) */
    {soma_a_al_sheet, soma_a_al_palette, soma_a_al_sprite, al_obj},          /* CD_ALASTOR: the sword (lane O2d, 33) */
    {soma_a_de_sheet, soma_a_de_palette, soma_a_de_sprite, de_obj},          /* CD_DEATH: his sickles (lane O2d, 34) */
    {soma_a_sf_sheet, soma_a_sf_palette, soma_a_sf_sprite, sf_obj},          /* CD_SKYFISH: its light (round 6, 51.3) */
    {soma_a_au_sheet, soma_a_au_palette, soma_a_au_sprite, au_obj},          /* CD_ALURA: Alura Une's flower (51.3) */
};
#define CD_KINDS (sizeof(CD_GFX) / sizeof(CD_GFX[0]))
#define CD_KNIGHT 1
#define CD_WITCH 2
#define CD_BONE_PILLAR 3
#define CD_CAGNAZZO 4
#define CD_BIG_GOLEM 5
#define CD_SKULL 6
#define CD_PERSEPHONE 7
#define CD_IMP 8
#define CD_ALASTOR 9
#define CD_DEATH 10
#define CD_SKYFISH 11
#define CD_ALURA 12

static u32 rd16(const u8 *p) { return p[0] | (u32)p[1] << 8; }
static u32 rd32(const u8 *p) { return rd16(p) | rd16(p + 2) << 16; }
static const u8 *rdp(const u8 *p) { return (const u8 *)rd32(p); }

/* Aria's sprite: animation `anim`'s frame at t frames from its start (its last after its end), and its length. */
u32 cd_anim_frame(const u8 *sprite, u32 anim, u32 t)
{
    const u8 *an = rdp(rdp(sprite + 12) + 4 * anim);
    u32 n = rd16(an), i, acc = 0;
    for (i = 0; i < n; i++) {
        acc += an[4 + 4 * i + 1];
        if (t < acc)
            return an[4 + 4 * i];
    }
    return an[4 + 4 * (n - 1)];
}

u32 cd_anim_len(const u8 *sprite, u32 anim)
{
    const u8 *an = rdp(rdp(sprite + 12) + 4 * anim);
    u32 n = rd16(an), i, acc = 0;
    for (i = 0; i < n; i++)
        acc += an[4 + 4 * i + 1];
    return acc;
}

/* Frame f's box (Aria's sprite frame +8: s8 x, s8 y, u8 w, u8 h about its place, unmirrored), 0 if none. */
static const u8 *cd_frame_box(const u8 *sprite, u32 f)
{
    const u8 *fr = rdp(sprite + 4) + 16 * f;
    u32 b = rd32(fr + 8);
    return (b >= 0x08000000u && b < 0x0A000000u) ? (const u8 *)b : 0;
}

/* OAM shape and size of a w x h part (8, 16 or 32 px a side). */
static u32 shape_of(u32 w, u32 h) { return w == h ? 0 : w > h ? 1 : 2; }
static u32 size_of(u32 w, u32 h)
{
    u32 big = w > h ? w : h, small = w > h ? h : w;
    if (w == h)
        return big == 8 ? 0 : big == 16 ? 1 : 2;
    return big == 16 ? 0 : small == 8 ? 1 : 2;
}

/* ---- The drawer ---- */

/* A companion comes out (kind CD_*): its slot is chosen, nothing is copied yet. */
void cd_begin(u32 kind)
{
    CD.kind = (u8)kind;
    CD.shown = 0;
    CD.sx = 0x1000;
    CD.sy = 0x1000;
    CD.aff = 0;
    CD.mask = 0;
    CD.copied = 0;
    CD.slot = (u8)sc_free_gfx_slot();
    CD.slotArea = F_AREA;
    CD.slotRoom = F_ROOM;
}

/* The companion is gone: the slot is free again (the element graphics may take it). */
void cd_end(void)
{
    CD.kind = 0;
    CD.shown = 0;
    CD_FB = 0;
}

/* Its scale this frame, 1/4096 (0x1000 full size), and whether it is drawn affine (Aria: through its growth). */
void cd_scale(u32 sx, u32 sy, u32 aff)
{
    CD.sx = (u16)(sx ? sx : 1);
    CD.sy = (u16)(sy ? sy : 1);
    CD.aff = (u8)aff;
}

struct CdPc { s8 x, y; u8 sx, sy, w, h, fl, tile, frame, dup; };

/* The slot's layout for the frames of `mask`, frame by frame in rising order (so that it depends on the set alone): each
 * part (a 32-tall one as two 16-tall halves) a cell of the sheet; a cell an earlier part uses takes its tiles (dup); new
 * 16-tall cells side by side from column 0, 8-tall ones from column 31 down in the row with more room. */
static u32 cd_layout(const u8 *sprite, u32 mask, struct CdPc *pc, u32 cols)
{
    u32 np, i, k, m, f, n = 0, col = 0, r0 = cols, r1 = cols;
    const u8 *frames = rdp(sprite + 4);
    for (f = 0; mask >> f; f++) {
        const u8 *fr, *parts;
        if (!(mask >> f & 1))
            continue;
        fr = frames + 16 * f;
        np = fr[5];
        parts = rdp(fr + 12);
        for (i = 0; i < np; i++) {
            const u8 *p = parts + 12 * i;
            u32 w = p[6], h = p[7], fl = (p[10] >> 1 & 1) | (p[10] & 1) << 1, halves = h == 32 ? 2 : 1;
            /* round 6's playtest batch (51.3): a part wider than 32 (Sky Fish's light, Alura Une's flower: 64 x 32) as
             * 32-wide pieces side by side, each a half's height (OAM has no 64 x 16) */
            u32 cols = w > 32 ? w / 32 : 1, kk;
            for (kk = 0; kk < cols * halves && n < CD_PIECES; kk++) {
                struct CdPc *q = &pc[n];
                u32 kx = kk / halves, pw = w / cols, hh = h / halves, w8 = pw >> 3;
                k = kk % halves;
                q->x = (s8)((s8)p[0] + (s32)((fl & 1) ? (cols - 1 - kx) * pw : kx * pw));
                q->y = (s8)((s8)p[1] + (s32)((fl & 2) ? (halves - 1 - k) * hh : k * hh));
                q->sx = (u8)(p[4] + kx * pw);
                q->sy = (u8)(p[5] + k * hh);
                q->w = (u8)pw;
                q->h = (u8)hh;
                q->fl = (u8)fl;
                q->frame = (u8)f;
                q->dup = 0;
                for (m = 0; m < n; m++)
                    if (pc[m].sx == q->sx && pc[m].sy == q->sy && pc[m].w == q->w && pc[m].h == q->h) {
                        q->tile = pc[m].tile;           /* the same cell: its tiles */
                        q->dup = 1;
                        break;
                    }
                if (!q->dup) {
                    if (hh == 16) {
                        if (col + w8 > r0 || col + w8 > r1)
                            continue;                    /* no room left in the slot: not drawn */
                        q->tile = (u8)col;
                        col += w8;
                    } else if (r0 >= r1) {
                        if (r0 < col + w8)
                            continue;
                        r0 -= w8;
                        q->tile = (u8)r0;
                    } else {
                        if (r1 < col + w8)
                            continue;
                        r1 -= w8;
                        q->tile = (u8)(32 + r1);
                    }
                }
                n++;
            }
        }
    }
    return n;
}

/* Round 6's playtest batch (m8-soma-souls.md 51.1; the lead, 2026-11-21: "Creaking Skull wouldn't appear ... in the BOX
 * fight", "Big Golem soul did not appear", "Blue souls not coming out during XBOX"): in a room whose sprite set takes
 * all eight of Fusion's sprite graphics slots (the bosses' rooms) no slot is free, and the companion was not drawn.
 * There it is drawn in the red souls' tiles (0x80-0x9C and 0xA0-0xBC: 29 columns of the slot's 32, so a part with no
 * room left is not drawn) with its colours in OBJ row 2 (soma_gfx.c's row-2 path, combat.c sc_soul_palette), while no
 * red soul or anything else of his holds them (combat.c sc_red_tiles_free); its cells are copied again after. */
#define FB_TILE 0x80
#define FB_COLS 29
#define FB_ROW 2
extern u32 sc_red_tiles_free(void);                      /* combat.c */

/* Its slot can be drawn in: one is free and neither the LEVEL UP sign nor a broken canister holds it now. */
static u32 cd_slot_ok(void)
{
    if (!CD.slot)
        return 0;
    if (LV_N && LV_SLOT == CD.slot)
        return 0;
#ifdef SOMA_PICKUPS
    if (*(volatile u8 *)0x0201A000)                      /* pickups.c struct Cb +0: a canister's sequence runs */
        return 0;
#endif
    return 1;
}

/* ---- Turned objects (lane O2c, Creaking Skull's neck; m8-soma-souls.md 27) ---- */
extern const u16 sa_aria_sine[];                         /* cvaos sSineTable: a quarter sine in 0.16, 0x400 entries */
extern volatile u8 sa_gSpriteData[];

/* Aria's sine of a (0x10000 a turn) in 16.16 (cvaos sub_080009E4, as souls.c reads it). */
static s32 sine16(s32 a)
{
    u32 v, neg;
    a = (a + 8) & 0xFFFF;
    neg = a & 0x8000;
    if (neg)
        a -= 0x8000;
    if (a & 0x4000)
        v = (a & 0xFFFFBFF0) ? sa_aria_sine[(0x800F - a) >> 4] : 0x10000;
    else
        v = sa_aria_sine[a >> 4];
    return neg ? -(s32)v : (s32)v;
}

/* Aria's matrix arithmetic (cvaos sub_0803E058 and the two it calls, read): a 16.16 product kept to 8.8 of each
 * factor (sub_0803E86C), the reciprocal of a scale (sub_0803E8FC; 0x7FFFFF at 1/64 or less), an entry the product's
 * 8.8 with its sign. */
static s32 q8s(s32 v) { return v >= 0 ? v >> 8 : -((-v) >> 8); }
static s32 amul(s32 a, s32 b)
{
    s32 p;
    if (!a || !b)
        return 0;
    if (a == 0x10000)
        return b;
    if (b == 0x10000)
        return a;
    p = q8s(a) * q8s(b);
    if (p < 0)
        p += 0xFF;
    return (p >> 8) << 8;
}
static s32 ainv(s32 x)
{
    if (x <= 0x400)
        return 0x7FFFFF;
    if (x == 0x10000)
        return 0x10000;
    return (0x10000 / q8s(x)) << 8;
}

/* OAM matrix m turned by rot (0x10000 a turn) at scale sc (16.16): Aria's (cos, sin; -sin, cos) / scale, its first row
 * negated when mirrored (measured, blue_soul.py 14 facing right). */
static void cd_matrix(u32 m, u32 rot, s32 sc, u32 mir)
{
    s32 sn = sine16((s32)rot), cs = sine16((s32)rot + 0x4000), iv = ainv(sc), pa, pb;
    pa = q8s(amul(cs, iv));
    pb = q8s(amul(sn, iv));
    if (mir) {
        pa = -pa;
        pb = -pb;
    }
    sa_gOamData[(m * 4 + 0) * 4 + 3] = (u16)pa;
    sa_gOamData[(m * 4 + 1) * 4 + 3] = (u16)pb;
    sa_gOamData[(m * 4 + 2) * 4 + 3] = (u16)q8s(amul(-sn, iv));
    sa_gOamData[(m * 4 + 3) * 4 + 3] = (u16)q8s(amul(cs, iv));
}

/* The k-th Fusion sprite slot from the top that holds no sprite (-1 none): Fusion turns a sprite with the matrix of its
 * own slot (mf sprite.c SpriteDraw: matrixNum = slot, 0-23), so an empty slot's matrix is free this frame. In Main Deck
 * room 13 only 0-16 (lane S's mirror takes 17-23 there, m3-heroes.md 6). */
static s32 cd_free_mtx(u32 k)
{
    s32 i = (F_AREA == 0 && F_ROOM == 13) ? 16 : 23;
    for (; i >= 0; i--)
        if (!(*(volatile u16 *)(sa_gSpriteData + i * 0x38) & 1) && !k--)
            return i;
    return -1;
}

/* A turned object's parts (Aria, measured: each part's middle turned about the object's 16.16 place and scaled, the
 * floor of that its middle on the screen). Each 32-tall part is drawn as its two 32 x 16 halves (the slot's layout),
 * each double size so that no turn clips it (Aria clips its 32 x 32 parts to their square: a picture difference). */
static u32 cd_draw_rot(const struct CdObj *ob, const struct CdPc *pc, u32 n, u32 slot, u32 base, u32 row, u32 prio,
                       s32 bgx, s32 bgy, s16 *fm)
{
    u32 i, mir = ob->fl & CD_MIRROR, m = ob->mtx;
    s32 sn = sine16(ob->rot), cs = sine16(ob->rot + 0x4000), sx = ob->sc ? ob->sc : (s32)CD.sx << 4, m0, m1, m2, m3;
    /* Aria's forward matrix (sub_0803E968, read): 8.8 of the scale times 8.8 of the cosine and sine, exact at the four
     * right angles; the part's middle on the screen the floor of the 16.16 place plus it (fitted to Aria's measured
     * entries: every full-size frame exact, 9 of 51 growing frames one part 1 px off) */
    if (ob->rot == 0) {
        m0 = sx; m1 = 0; m2 = 0; m3 = sx;
    } else if (ob->rot == 0x4000) {
        m0 = 0; m1 = -sx; m2 = sx; m3 = 0;
    } else if (ob->rot == 0x8000) {
        m0 = -sx; m1 = 0; m2 = 0; m3 = -sx;
    } else if (ob->rot == 0xC000) {
        m0 = 0; m1 = sx; m2 = -sx; m3 = 0;
    } else {
        m0 = (sx >> 8) * (cs >> 8);
        m1 = ((-sn) >> 8) * (sx >> 8);
        m2 = (sx >> 8) * (sn >> 8);
        m3 = (cs >> 8) * (sx >> 8);
    }
    if (m >= CD_MTX_FREE) {
        u32 k = m - CD_MTX_FREE;
        if (k >= CD_FREE_N)
            return slot;
        if (fm[k] == -2)
            fm[k] = (s16)cd_free_mtx(k);
        if (fm[k] < 0)
            return slot;                                /* no matrix free: not drawn */
        m = (u32)fm[k];
    }
    cd_matrix(m, ob->rot, sx, mir);
    for (i = 0; i < n && slot < 128; i++) {
        const struct CdPc *q = &pc[i];
        s32 ox, oy, x, y;
        u16 *o;
        if (q->frame != ob->frame)
            continue;
        ox = q->x + q->w / 2;
        oy = q->y + q->h / 2;
        if (mir)
            ox = -ox;
        x = ((ob->fx + m0 * ox + m1 * oy) >> 16) - bgx - q->w;
        y = ((ob->fy + m2 * ox + m3 * oy) >> 16) - bgy - q->h;
        if (x <= -128 || x >= 240 || y <= -64 || y >= 160)
            continue;
        o = sa_gOamData + 4 * slot;
        o[0] = (u16)((y & 0xFF) | (shape_of(q->w, q->h) << 14) | 0x300);
        o[1] = (u16)((x & 0x1FF) | (size_of(q->w, q->h) << 14) | m << 9);
        o[2] = (u16)((base + q->tile) | (prio << 10) | (row << 12));
        slot++;
    }
    return slot;
}

/* combat.c sc_draw (lane O2 hook, after his souls: behind them and him). */
u32 cd_draw(u32 slot, u32 prio)
{
    struct CdPc pc[CD_PIECES];
    struct CdObj ob;
    const struct CdGfx *g;
    u32 n, i, j, base, row, aff, mask = 0, fb = 0;
    s32 hx, hy, bgx, bgy, sx = CD.sx, sy = CD.sy;
    s16 fm[CD_FREE_N];                                  /* the free matrices of this frame, -2 not looked for yet */
    CD.shown = 0;
    if (!CD.kind || CD.kind >= CD_KINDS)
        return slot;
    g = &CD_GFX[CD.kind];
#ifndef BLUES_MUT_NO_RECHOOSE   /* the soma-souls-pe check's breakage: a companion with no slot waits for a new room */
    /* (lane B, third playtest batch, m8-soma-bosses.md 13.3: or Fusion's escape has begun in this room and holds its
     * slot 7, combat.c sc_slot_fusion) */
    if (CD.slotArea != F_AREA || CD.slotRoom != F_ROOM || !CD.slot || sc_slot_fusion(CD.slot)) {
#else
    if (CD.slotArea != F_AREA || CD.slotRoom != F_ROOM) {
#endif
        /* a new room: its set may take the slot, or free a higher; round 6 (lane O2, with lane O's slot owners,
         * m8-soma-souls.md 50.7): and every frame it has none (Red Minotaur's axe may hold the only free one) */
        CD.slot = (u8)sc_free_gfx_slot();
        CD.slotArea = F_AREA;
        CD.slotRoom = F_ROOM;
        CD.copied = 0;
    }
    CD_FB = 0;
    if (!CD.slot) {
#ifndef BLUES_MUT_NO_FALLBACK   /* the soma-souls-fb check's breakage: with no free slot it is not drawn, as before */
        if (!sc_red_tiles_free())
#endif
        {
            if (CD_FB_CELLS)
                CD.copied = 0;                          /* a red soul's tiles there now: copy again after */
            return slot;
        }
        fb = 1;
    } else if (!cd_slot_ok()) {
        CD.copied = 0;                                  /* the sign's or the canister's tiles there: copy again after */
        return slot;
    }
    if (fb != CD_FB_CELLS) {
        CD.copied = 0;                                  /* its cells to the other place */
        CD_FB_CELLS = (u8)fb;
    }
    for (j = 0; j < CD_MAX_OBJS && g->obj(j, &ob); j++)
        if (ob.frame < 32)
            mask |= 1u << ob.frame;
    if (!mask)
        return slot;
    CD_FB = (u8)fb;
    for (j = 0; j < CD_FREE_N; j++)
        fm[j] = -2;
    CD.mask = mask;
    base = fb ? FB_TILE : 0x200 + 0x40 * (CD.slot - 1u);
    row = fb ? FB_ROW : 8 + CD.slot - 1u;
    bgx = sa_gBg1XPosition >> 2;
    bgy = sa_gBg1YPosition >> 2;
    hx = S_X >> 10;
    hy = S_Y >> 10;
    aff = CD.aff;
    n = cd_layout(g->sprite, mask, pc, fb ? FB_COLS : 32);
    for (j = 0; j < CD_MAX_OBJS && (ob.sc = 0, g->obj(j, &ob)); j++) {
        u32 mir = ob.fl & CD_MIRROR;
        if (ob.fl & CD_ROT) {
            slot = cd_draw_rot(&ob, pc, n, slot, base, row, prio, bgx, bgy, fm);
            continue;
        }
        if (aff && j == 0) {
            sa_gOamData[(CD_MATRIX * 4 + 0) * 4 + 3] = (u16)((mir ? -1 : 1) * (0x100000 / sx));
            sa_gOamData[(CD_MATRIX * 4 + 1) * 4 + 3] = 0;
            sa_gOamData[(CD_MATRIX * 4 + 2) * 4 + 3] = 0;
            sa_gOamData[(CD_MATRIX * 4 + 3) * 4 + 3] = (u16)(0x100000 / sy);
        }
        for (i = 0; i < n && slot < 128; i++) {
            struct CdPc *q = &pc[i];
            s32 x, y;
            u16 *o;
            if (q->frame != ob.frame)
                continue;
            x = mir ? -(s32)(q->x + q->w) : q->x;
            y = q->y;
            if (aff) {                                   /* each part's middle scaled about the object's place */
                x = (s32)((x + q->w / 2) * sx >> 12) - q->w / 2;
                y = (s32)((y + q->h / 2) * sy >> 12) - q->h / 2;
            }
            x += ob.x - bgx;
            y += ob.y - bgy;
            if (ob.fl & CD_REL) {
                x += hx;
                y += hy;
            }
            if (x <= -64 || x >= 240 || y <= -64 || y >= 160)
                continue;
            o = sa_gOamData + 4 * slot;
            o[0] = (u16)((y & 0xFF) | (shape_of(q->w, q->h) << 14) | (aff ? 0x100 : 0));
            o[1] = (u16)((x & 0x1FF) | (size_of(q->w, q->h) << 14)
                         | (aff ? CD_MATRIX << 9 : ((q->fl ^ mir) & 3) << 12));
            o[2] = (u16)((base + q->tile) | (prio << 10) | (row << 12));
            slot++;
        }
    }
    CD.shown = 1;
    CD.drawn++;
    return slot;
}

/* A cell of a 16-tile-wide sheet (rows 0x200 apart) into OBJ tiles from t: w8 x h8 tiles (t + 32 a row). Each row of
 * the cell is contiguous in the sheet and in the slot: one DMA 3 transfer a row (immediate, 32 bits), as Fusion moves
 * Samus's tiles: Big Golem's punch changes up to 60 tiles a frame, which the CPU's copy from the cartridge would take
 * about 14 scanlines of the V-blank for (lane E's measure of his own 2 KiB, m8-soma-engine-r4.md 8.5); with it the MARS
 * base lost a frame at the golem's hit (soma-souls-bg-mars-demo, first build). */
static void cell_copy(const u8 *sheet, u32 cx, u32 cy, u32 w8, u32 h8, u32 t)
{
    u32 r;
    for (r = 0; r < h8; r++) {
#ifndef BLUES_MUT_CPU_COPY      /* for measuring: the CPU's copy, as first built */
        *(volatile u32 *)0x040000D4 = (u32)(sheet + (cy + r) * 0x200 + cx * 0x20);
        *(volatile u32 *)0x040000D8 = (u32)(VRAM_OBJ + (t + 32 * r) * 8);
        *(volatile u32 *)0x040000DC = 0x84000000u | (w8 * 8);
#else
        u32 c, w;
        for (c = 0; c < w8; c++) {
            const u32 *src = (const u32 *)(sheet + (cy + r) * 0x200 + (cx + c) * 0x20);
            volatile u32 *d = VRAM_OBJ + (t + 32 * r + c) * 8;
            for (w = 0; w < 8; w++)
                d[w] = src[w];
        }
#endif
    }
}

/* combat.c sc_transfer (lane O2 hook, VBlank, while CD.shown): the cells when the frames drawn (or the room) changed, and
 * its colours. */
void cd_transfer(void)
{
    struct CdPc pc[CD_PIECES];
    const struct CdGfx *g;
    u32 n, i, w, base, row;
    if (!CD.shown)
        return;
    CD.shown = 0;                                       /* only a frame that drew it copies (not a door's frames) */
    g = &CD_GFX[CD.kind];
    base = CD_FB_CELLS ? FB_TILE : 0x200 + 0x40 * (CD.slot - 1u);
    row = 8 + CD.slot - 1u;
    if (CD.copied != CD.mask || CD.area != F_AREA || CD.room != F_ROOM) {
        n = cd_layout(g->sprite, CD.mask, pc, CD_FB_CELLS ? FB_COLS : 32);
        for (i = 0; i < n; i++)
            if (!pc[i].dup)
                cell_copy(g->sheet, pc[i].sx >> 3, pc[i].sy >> 3, pc[i].w >> 3, pc[i].h >> 3, base + pc[i].tile);
        CD.copied = CD.mask;
        CD.area = F_AREA;
        CD.room = F_ROOM;
    }
    if (!CD_FB_CELLS)
        for (w = 0; w < 16; w++)
            OBJ_PAL[16 * row + w] = g->pal[w];          /* (in the red souls' tiles: row 2 by soma_gfx.c) */
}

/* combat.c sc_soul_palette and soma_gfx.c: the colours for OBJ row 2 while the companion is drawn in the red souls'
 * tiles this frame (0 when not). */
const u16 *cd_row2(void)
{
    return CD_FB && CD.kind && CD.kind < CD_KINDS ? CD_GFX[CD.kind].pal : 0;
}

/* ==== The companions' own steps (combat.c guard_step calls blues_step while the blue soul he wears is one of
 * BLUES_BUILT; it returns combat.c's G.on: 1 out, 2 going, 0 away) ==== */

#define KEY_R 0x100
#define KEY_RIGHT 0x10
#define S_MP (*(volatile u16 *)0x03006032)               /* soma.c S.mp */
#define G_STARTS (*(volatile u8 *)0x030061CD)            /* combat.c struct Guard +9: times a blue soul came out */
#define SK_STATE (*(volatile u8 *)0x030065C2)            /* souls.c struct Sk +0: the knight out */
extern volatile u16 sa_gChangedInput, sa_gButtonInput;
extern volatile u8 sa_gSamusData[];
extern volatile u8 sa_gSpriteData[];
extern const u8 soma_am_blue_souls[];                    /* Aria's blue soul records, 12 B: +4 the MP use, +5 bit 1 R toggles */
extern void sc_blue_box(s32 l, s32 r, s32 t, s32 b, u32 base, u32 cool);    /* combat.c, lane O2 hook */
extern void soma_snd_song(u32 id);                       /* sound.c: one of Aria's songs on its own player's group */

/* One of Aria's songs for a blue soul (m8-soma-souls.md 26: the lead's "Souls don't make sounds"). */
static void song(u32 id)
{
#ifndef BLUES_MUT_NO_SONGS      /* the soma-souls checks' breakage: the blue souls' songs not played */
    soma_snd_song(id);              /* (not soma_snd_menu: lane E's menu group 5; round 5's integration). Round 6 (lane E,
                                     * m8-soma-engine-r6.md 5): Alura Une's 0x140 and Great Armor's 0x94, on Aria's
                                     * player 1, go there too: sound.c gives player 1 player 2's group (this file's
                                     * Reading of round 5, now sound.c's for every song on player 1) */
#endif
}
/* souls.c (Alura Une's heal, lane O2): its song through the same rule. */
void blues_song(u32 id) { song(id); }
extern void souls_sk_off(void);
#define DIR (*(volatile u16 *)(sa_gSamusData + 0x12))

#define SOUL_WITCH 5
#define SOUL_BONE_PILLAR 10
#define SOUL_CAGNAZZO 11
#define SOUL_BIG_GOLEM 12
#define SOUL_FINAL_GUARD 7
#define OWN 0x03006C16                                   /* struct Cd +0x16: the companion's own state (42 bytes) */

/* The blue souls built here, bit n for Aria's equipped byte n (combat.c guard_step tests it). */
#define BLUES_BUILT (1u << SOUL_WITCH | 1u << SOUL_BONE_PILLAR | 1u << SOUL_CAGNAZZO | 1u << SOUL_BIG_GOLEM \
                     | 1u << 14 | 1u << 16 /* Creaking Skull, Persephone: lane O2c */ \
                     | 1u << 22 | 1u << 23 | 1u << 24 /* Imp, Alastor, Death: lane O2d */ \
                     | 1u << 21 | 1u << 18 | 1u << 19 | 1u << 20 /* Sky Fish, Devil, Manticore, Curly: round 6 */)
u32 blues_built(void) { return BLUES_BUILT; }

/* ---- Shadow Knight (souls.c, section 9): its one object, from its own state ---- */
static u32 sk_obj(u32 i, struct CdObj *o)
{
    if (i)
        return 0;
    o->x = 0;
    o->y = 0;
    o->frame = *(volatile u8 *)0x030065C5;              /* souls.c struct Sk +3: Aria's frame of this frame */
    o->fl = (u8)(CD_REL | (*(volatile u8 *)0x030065CA ? CD_MIRROR : 0));    /* +8 facing right: its pictures face left */
    return 1;
}

/* Frames a soul takes 1 MP while out: Aria's record +4 is MP a second (60 / +4 frames: Buer's 5 is its measured 12). */
static u32 blue_drain(u32 blue)
{
    u32 r = soma_am_blue_souls[blue * 12 + 4];
    return r ? 60 / r : 60;
}

/* ---- Witch (blue soul 5; m8-soma-souls.md 21): "Repels bullets with shield." (Aria's text) ----
 * Aria (Skill_Witch_GiantGhost_Use 0x0802F96C, its touch handler sub_0802F8CC and its bolt sub_0802F7E8, read; measured
 * with tools/spikes/soma-souls/blue_soul.py 5, facing left and right): R calls it and R again sends it away (its record
 * +5 = 2), 1 MP every 20 frames (+4 = 3); called, song 0x97, the shield at his whole pixel and feet, his flip copied
 * (its pictures face right: mirrored facing left), animation 0 (frames 0, 2, 1, 3, four frames each) from the press
 * frame; it grows for 8 frames (+0x28 by 0x2000 a frame, both axes: matrix 0 affine) and only then is its box live (its
 * +0x72 bit 1 cleared): (16, -32, 16, 32), mirrored by its flip as every box of Aria's is (sub_080415A8, read): 16 to 32 px
 * in front of him, 0 to 32 up. Sent away (R, or MP gone), its box goes at once and it shrinks 8 frames, then is
 * deleted. Its box is of kind 7, which no damage switch of Aria's names (sub_08041864, read): it hurts nothing itself;
 * an enemy's attack meeting it calls sub_0802F8CC, which makes a bolt at the meeting point flying away from the shield's
 * middle (his x, 16 px over his feet less a random 0-3) at 4 px a frame (Aria's sine, 16.16, times 4), song 0x98, its
 * box (-4, -4, 8, 8) of kind 6 (a guardian's hit: base gEwramData + 0x131C2 = 30, set here, re-hit wait 10,
 * sub_08042A54(2, 0xA)); the bolt's own hit does nothing to it (sub_08031F04 is a bare return): it flies through until
 * it is 24 px off the screen (sub_0806D128(e, 2): 0x08118D08's third pair). The bolt is drawn as sparkles (Aria's
 * effect 5, sub_08045B44), not read.
 * On the station: the shield and its states as above, drawn by the drawer (16 of the slot's 64 tiles); while its box is
 * live, every enemy shot (Fusion's secondary sprites below, a list by id: the station's spits, beams and fireballs; not
 * the SA-X's, lane S's) whose hit box meets it is removed and a bolt made at the middle of where they met, flying away
 * from his x, 16 px over his feet, at 4 px a frame; the bolt hurts what it meets through combat.c sc_blue_box (base 30,
 * a sprite once every 11 frames: Buer's wait 24 measured as a hit every 25), until 24 px off the screen. Round 6's
 * second batch (the lead, "Witch: Match Aria"; m8-soma-souls.md 51.7): a bolt for each shot repelled, as Aria makes one
 * entity a shot, up to three flying at once (a fourth takes the first's place: Aria's pool not read). Not drawn: the
 * bolts (their sparkles). */
#define WI_GROW 8
#define WI_BASE 30
#define WI_COOL 11
#define WI_SPEED 4
#define WI_MARGIN 24
#define WI_SONG 0x97
#define WI_BOLT_SONG 0x98
static const u8 WI_SHOTS[] = {
    0x02, 0x04, 0x05, 0x11, 0x16, 0x1A, 0x2E, 0x2F, 0x32, 0x38, 0x39, 0x3A, 0x3C, 0x3E, 0x3F, 0x46,
    0x4E, 0x4F, 0x50, 0x51, 0x52, 0x53, 0x65, 0x66,
};   /* mf SSPRITE_: Hornoad spit, Sciser projectile, Zebesian beam, Kihunter spit, Arachnus beam and fire ball, Namihe
      * and Fune spit, Dessgeega spike, Zeela, Sova, Yard and Evir projectiles, Choot spit, Zebesian ground beam, Gadora
      * beam, the Beam Core-X's four beams, Samus Eater spore, Nettori plasma beam, Genesis spit, Zebesian aqua shot */
#define SP_SECONDARY 0x80

struct Wi {                 /* struct Cd +0x16 (0x03006C16) */
    u8 state;               /* +0 0 away, 1 growing, 2 out (its box live), 3 shrinking */
    u8 t;                   /* +1 frames since it was called (its animation) */
    u8 scale;               /* +2 eighths of its size */
    u8 pad;
    u8 bolt;                /* +4 the bolts flying, bit k bolt k (round 6's second batch: three) */
    u8 repelled;            /* +5 shots repelled (diagnostic) */
    u8 starts;              /* +6 combat.c's G.starts when it was called */
    u8 right;               /* +7 facing right this frame */
    s32 bx, by;             /* +8 +C bolt 0's place, 1/256 px */
    s16 vx, vy;             /* +0x10 +0x12 its speed, 1/256 px a frame */
};
#define WI (*(volatile struct Wi *)OWN)
struct WiBolt { s32 x, y; s16 vx, vy; } __attribute__((packed));   /* as struct Wi +8..+0x13, which is not
                                                         * word-aligned (0x03006C1E): byte accesses */
#ifndef BLUES_MUT_WI_ONEBOLT    /* the soma-souls-witch check's breakage: one bolt at a time, as before */
#define WI_BOLTS 3
#else
#define WI_BOLTS 1
#endif
/* bolt 0 in struct Wi, bolts 1 and 2 in round 6's batch range (r6-ram.md: 0x03006F60-0x03006F77, word-aligned) */
#define WI_B(k) ((volatile struct WiBolt *)((k) ? 0x03006F60u + 12u * ((k) - 1u) : OWN + 8u))

static u32 isqrt(u32 v)
{
    u32 r = 0, b = 1u << 30;
    while (b > v)
        b >>= 2;
    while (b) {
        if (v >= r + b) {
            v -= r + b;
            r = (r >> 1) + b;
        } else {
            r >>= 1;
        }
        b >>= 2;
    }
    return r;
}

static u32 is_shot(u32 id)
{
    u32 i;
    for (i = 0; i < sizeof(WI_SHOTS); i++)
        if (WI_SHOTS[i] == id)
            return 1;
    return 0;
}

/* The shield's box (Fusion sub-pixels): 16 to 32 px in front of him, 0 to 32 px up. */
static void wi_box(s32 *l, s32 *r, s32 *t, s32 *b)
{
    s32 px = S_X >> 10, py = S_Y >> 10;
    if (WI.right) {
        *l = (px + 16) << 2;
        *r = (px + 32) << 2;
    } else {
        *l = (px - 32) << 2;
        *r = (px - 16) << 2;
    }
#ifdef BLUES_MUT_WI_BACK        /* the soma-souls-witch check's breakage: its box behind him */
    if (WI.right) {
        *l = (px - 32) << 2;
        *r = (px - 16) << 2;
    } else {
        *l = (px + 16) << 2;
        *r = (px + 32) << 2;
    }
#endif
    *t = (py - 32) << 2;
    *b = py << 2;
}

/* Lane PT (the lead, 2026-11-21: "Giant Ghost doesn't seem to reflect projectiles like pirate lasers and Scizer balls,
 * he took damage when he should be immune"; m8-soma-souls.md 43.4): the Giant Ghost repels shots as the shield does.
 * Aria's Giant Ghost is the Witch's routine (Skill_Witch_GiantGhost_Use, read: both register the same touch handler
 * sub_0802F8CC with a box of kind 7 before the routine parts on its +0x1C), with its own box (-24, -40, 48, 40): 24 px
 * either side of his whole pixel, 40 px up from his feet (sub_08042884's word: the shield's 0x2010E010, the ghost's
 * 0x2830D8E8, read). Two of its bolts fly at once (a third takes the first's place): struct Gr at IWRAM 0x03006E48 (+0
 * the bolts flying, bit k bolt k; +1 shots repelled; +2 u16 frames its box was live), the bolts at 0x030067A8 and
 * 0x030067B4 (lane PT's ranges, the coordinating session's R1-ram.md). */
struct Gr {                 /* at 0x03006E48 */
    u8 bolt;
    u8 repelled;
    u16 live;
};
#define GR (*(volatile struct Gr *)0x03006E48)
#define GR_BOLTS 2
#define GR_B(k) ((volatile struct WiBolt *)(0x030067A8u + 12u * (k)))
#define GR_HALF 24                                      /* px either side of him */
#define GR_UP 40                                        /* px up from his feet */

/* bolt k of a repeller: which 0 the Witch's, 1 the Giant Ghost's */
static volatile struct WiBolt *bolt_of(u32 which, u32 k)
{
    return which ? GR_B(k) : WI_B(k);
}

/* Enemy shots meeting a repeller's box (Fusion sub-pixels): removed, and a bolt sent back from where they met, away from
 * his x, 16 px over his feet (Aria's sub_0802F8CC). Returns the shots repelled. */
static u32 repel(s32 l, s32 r, s32 t, s32 b, u32 right, volatile u8 *mask, u32 nbolts, u32 which)
{
    s32 i;
    u32 n = 0;
    for (i = 0; i < 24; i++) {
        volatile u8 *s = sa_gSpriteData + i * 0x38;
        s32 sy, sx, ml, mr, mt, mb, dx, dy;
        u32 d, k;
        volatile struct WiBolt *bo;
        if (!(*(volatile u16 *)s & 1) || !(s[0x34] & SP_SECONDARY) || !is_shot(s[0x1D]))
            continue;
        sy = *(volatile u16 *)(s + 2);
        sx = *(volatile u16 *)(s + 4);
        ml = sx + *(volatile s16 *)(s + 0x0E);
        mr = sx + *(volatile s16 *)(s + 0x10);
        mt = sy + *(volatile s16 *)(s + 0x0A);
        mb = sy + *(volatile s16 *)(s + 0x0C);
        if (ml > r || mr < l || mt > b || mb < t)
            continue;
        *(volatile u16 *)s = 0;                         /* the shot is gone */
        ml = ml > l ? ml : l;                           /* where they met: the overlap's middle, px */
        mr = mr < r ? mr : r;
        mt = mt > t ? mt : t;
        mb = mb < b ? mb : b;
        for (k = 0; k < nbolts && (*mask >> k & 1); k++)
            ;
        if (k == nbolts)
            k = 0;                                      /* (all flying: the first's place) */
        bo = bolt_of(which, k);
        bo->x = ((ml + mr) >> 1) << 6;
        bo->y = ((mt + mb) >> 1) << 6;
        dx = (bo->x >> 8) - (S_X >> 10);
        dy = (bo->y >> 8) - ((S_Y >> 10) - 16);
        d = isqrt((u32)(dx * dx + dy * dy));
        if (!d) {
            dx = right ? 1 : -1;
            d = 1;
        }
        bo->vx = (s16)(dx * WI_SPEED * 256 / (s32)d);
        bo->vy = (s16)(dy * WI_SPEED * 256 / (s32)d);
        *mask = (u8)(*mask | 1u << k);
        n++;
        song(WI_BOLT_SONG);
    }
    return n;
}

/* One frame of a repeller's bolts: each moves, hurts what it meets (the soul's one wait per sprite: Aria's kind 6 is
 * shared by all its entities), and ends 24 px off the screen. */
static void bolts_step(volatile u8 *mask, u32 nbolts, u32 which)
{
    u32 k;
    for (k = 0; k < nbolts; k++) {
        volatile struct WiBolt *b = bolt_of(which, k);
        s32 x, y, sx, sy;
        if (!(*mask >> k & 1))
            continue;
        b->x += b->vx;
        b->y += b->vy;
        x = b->x >> 8;
        y = b->y >> 8;
        sx = x - (sa_gBg1XPosition >> 2);
        sy = y - (sa_gBg1YPosition >> 2);
        if (sx < -WI_MARGIN || sx > 240 + WI_MARGIN || sy < -WI_MARGIN || sy > 160 + WI_MARGIN) {
            *mask = (u8)(*mask & ~(1u << k));
            continue;
        }
        sc_blue_box((x - 4) << 2, (x + 4) << 2, (y - 4) << 2, (y + 4) << 2, WI_BASE, WI_COOL);
    }
}

/* Enemy shots meeting the live shield: removed, and a bolt sent back from where they met. */
static void wi_repel(void)
{
    s32 l, r, t, b;
    wi_box(&l, &r, &t, &b);
#ifndef BLUES_MUT_WI_NOREPEL    /* the soma-souls-witch check's breakage: shots pass the shield */
    WI.repelled = (u8)(WI.repelled + repel(l, r, t, b, WI.right, &WI.bolt, WI_BOLTS, 0));
#endif
}

/* One frame of the Witch's bolts. */
static void wi_bolt(void)
{
    bolts_step(&WI.bolt, WI_BOLTS, 0);
}

/* Lane PT: combat.c sc_ghost_late, at the end of his update (his place of the frame: x, y his feet, Fusion sub-pixels),
 * while the Giant Ghost's box is live: the shots meeting it are repelled. */
void blues_ghost_repel(s32 x, s32 y)
{
    GR.live++;
#ifndef BLUES_MUT_GHOST_NOREPEL     /* the soma-pt check's breakage: shots pass the Giant Ghost, as before */
    GR.repelled = (u8)(GR.repelled + repel(x - GR_HALF * 4, x + GR_HALF * 4, y - GR_UP * 4, y, (DIR & KEY_RIGHT) != 0,
                                           &GR.bolt, GR_BOLTS, 1));
#else
    (void)x;
    (void)y;
#endif
}

/* Lane PT: combat.c sc_ghost_late, every frame of his update while a bolt of the Giant Ghost's flies (on after the ghost
 * has gone, as Aria's bolt is its own entity). */
void blues_ghost_bolts(void)
{
    bolts_step(&GR.bolt, GR_BOLTS, 1);
}

static u32 wi_obj(u32 i, struct CdObj *o)
{
    if (i || !WI.state || !WI.scale)
        return 0;                                       /* (shrunk to nothing on its last frame: not drawn) */
    o->x = 0;
    o->y = 0;
    o->frame = (u8)cd_anim_frame(soma_a_witch_sprite, 0, WI.t & 15);
    o->fl = (u8)(CD_REL | (WI.right ? 0 : CD_MIRROR));  /* its pictures face right */
    return 1;
}

/* on: 1 out, 2 going (R again or his MP gone: blues_step), 0 ended from outside (his set changed). */
static u32 witch_step(u32 on)
{
    if (on == 1 && (!WI.state || WI.starts != G_STARTS)) {
        WI.state = 1;                                   /* called this frame (blues_step's R): it begins growing */
        WI.t = 0;
        WI.scale = 0;
        WI.bolt = 0;
        WI.starts = G_STARTS;
        cd_begin(CD_WITCH);
        song(WI_SONG);
    } else if (WI.state) {
        WI.t++;
        if (WI.t >= 16 * 15)
            WI.t -= 16 * 15;                            /* its loop is 16 frames: kept below 255 */
    }
    if (!WI.state) {
        if (WI.bolt)
            wi_bolt();                                  /* a bolt flies on after the shield has gone (its own entity) */
        return 0;
    }
    if (WI.state < 3 && on != 1)
        WI.state = 3;                                   /* its box goes at once and it shrinks */
    if (WI.state == 1) {
        if (WI.scale >= WI_GROW)
            WI.state = 2;                               /* full size on its 8th frame; its box live from the 9th */
        else
            WI.scale++;
    } else if (WI.state == 3) {
        if (WI.scale == 0) {
            WI.state = 0;
            cd_end();
        } else {
            WI.scale--;
        }
    }
    WI.right = (DIR & KEY_RIGHT) != 0;
    if (WI.state == 2)
        wi_repel();
    if (WI.bolt)
        wi_bolt();
    if (!WI.state)
        return 0;
    cd_scale(0x200u * WI.scale, 0x200u * WI.scale, WI.state != 2);
    return WI.state == 3 ? 2 : 1;
}

/* ---- Bone Pillar (blue soul 10; m8-soma-souls.md 22): "Radiates flame." (Aria's text) ----
 * Aria (SkillBonePillarUse 0x0802E730 and its flame sub_0802E638, read; measured held 70 frames, tools/spikes/soma-souls/
 * blue_soul.py 10 --plan "R:70,none:20", build/soma-combat/blue-10H/): held (record +5 = 1; +4 = 30: 1 MP every 2
 * frames, from the press frame: MP fell on frames 1, 3, 5 ...), on his feet and not busy (his flags & 0x1001A2 ==
 * 0x100000, Final Guard's test), else it is deleted. Called: sheet 0x081DC948, colours 0x0820B508, sprite 0x082362B8,
 * the guardians' base 20 (gEwramData + 0x131C2) and wait 15 (sub_08042A54(2, 0xF)); he takes state 10 and animation 53
 * (Final Guard's pose, without its guard), and no sideways speed. Each frame the pillar stands 16 px in front of his
 * whole pixel and 28 over his feet, his flip copied (its pictures face right: mirrored facing left), its frame 0 with no
 * box; every 5 frames from the press (its +0xD) a flame from the pillar's place: 1.5 px a frame forward plus his own
 * sideways speed, 1/64 more each frame; down 1.25 px a frame plus Catoblepas's table by turns (0x080E1A64: 0, -1/8,
 * +1/8), 0x1800/65536 less each frame (it rises); its animation 0 (frames 0, 1, 2 three frames each, 3 and 4 four, 5
 * three, 6 and 7 two), box (-10, -10, 20, 20) of kind 6 (a guardian's hit, base 20), 25 frames, then deleted; song 0x91
 * with the first of each five flames (and half the time with the third, by Aria's random). Let go (or his MP gone),
 * the pillar and every flame are gone at once and he stands again on the next frame.
 * On the station: held in blues_step (R held, MP left, Final Guard's test: souls.c souls_held_off(7)); his pose is
 * Final Guard's (souls.c struct Dk +4 = 2: no control, animation 53; no guard: that one tests the soul); the pillar and
 * up to five flames drawn by the drawer (its six cells fill 60 of the slot's 64 tiles); each flame's box to the sprites
 * through combat.c sc_blue_box (base 20, a sprite once every 16 frames); song 0x91 with the first of each five. Not
 * built: the random song with the third. */
#define BP_EVERY 5
#define BP_LIFE 25
#define BP_FRONT 16
#define BP_UP 28
#define BP_VX 0x18000                                    /* 1.5 px a frame, 16.16 */
#define BP_AX 0x400
#define BP_VY 0x14000                                    /* 1.25 */
#define BP_AY (-0x1800)
#define BP_BASE 20
#define BP_COOL 16
#define BP_SONG 0x91
#define BP_FLAMES 5
#define DK_ON (*(volatile u8 *)0x030065DC)               /* souls.c struct Dk +4: 2 his Final Guard pose (no control) */
#define DK_GUARD 2
#define SS_VX (*(volatile s32 *)0x0300600C)              /* soma.c S.vx */
extern const u8 soma_a_cato_vy[];                        /* 3 x s32: Catoblepas's table of vertical speeds by turns */
extern u32 souls_held_off(u32 blue);                     /* souls.c: 1 when a held soul of lane O2's must let go */

struct BpFlame { s16 x0, y0; u8 age, kind; };            /* its start (world px), frames since, turn | 0x80 left */
struct Bp {                 /* struct Cd +0x16 (0x03006C16) */
    u8 state;               /* +0 1 while held */
    u8 puff;                /* +1 frames to the next flame */
    u8 made;                /* +2 flames made (its turn of the table, its song) */
    u8 left;                /* +3 facing left */
    s16 px, py;             /* +4 +6 the pillar (world px) */
    u16 touches;            /* +8 flame boxes put to the sprites (diagnostic) */
    u8 pad[2];
    struct BpFlame f[BP_FLAMES];   /* +0xC .. +0x29 */
};
#define BP (*(volatile struct Bp *)OWN)

static s32 bp_fx(volatile struct BpFlame *c)
{
    s32 m = (s32)c->age + 1, left = c->kind & 0x80, ax = left ? -BP_AX : BP_AX;
    return ((s32)c->x0 << 16) + m * (left ? -BP_VX : BP_VX) + ax * (m * (m + 1) / 2);
}

static s32 bp_fy(volatile struct BpFlame *c)
{
    s32 m = (s32)c->age + 1, vy = (s32)rd32(soma_a_cato_vy + 4 * (c->kind & 3)) + BP_VY;
    return ((s32)c->y0 << 16) + m * vy + BP_AY * (m * (m + 1) / 2);
}

static u32 bp_obj(u32 i, struct CdObj *o)
{
    u32 k, n = 0;
    if (!BP.state)
        return 0;
    if (i == 0) {
        o->x = BP.px;
        o->y = BP.py;
        o->frame = 0;
        o->fl = (u8)(BP.left ? CD_MIRROR : 0);
        return 1;
    }
    for (k = 0; k < BP_FLAMES; k++) {
        volatile struct BpFlame *c = &BP.f[k];
        if (c->age == 0xFF || ++n != i)
            continue;
        o->x = (s16)(bp_fx(c) >> 16);
        o->y = (s16)(bp_fy(c) >> 16);
        o->frame = (u8)cd_anim_frame(soma_a_bp_sprite, 0, c->age);
        o->fl = (u8)((c->kind & 0x80) ? CD_MIRROR : 0);
        return 1;
    }
    return 0;
}

static void bp_off(void)
{
    u32 k;
    BP.state = 0;
    for (k = 0; k < BP_FLAMES; k++)
        BP.f[k].age = 0xFF;
    if (DK_ON == DK_GUARD)
        DK_ON = 0;
    cd_end();
}

static u32 bone_pillar_step(u32 on)
{
    u32 k;
    if (on != 1) {
        if (BP.state)
            bp_off();
        return 0;
    }
    if (!BP.state) {
        BP.state = 1;
        BP.puff = 0;
        BP.made = 0;
        for (k = 0; k < BP_FLAMES; k++)
            BP.f[k].age = 0xFF;
        cd_begin(CD_BONE_PILLAR);
    }
#ifndef BLUES_MUT_BP_NOPOSE     /* the soma-souls-bp check's breakage: he keeps walking (not Final Guard's pose) */
    DK_ON = DK_GUARD;                                   /* soma.c: no control, soma_gfx.c: animation 53 */
    SS_VX = 0;
#endif
    BP.left = !(DIR & KEY_RIGHT);
    BP.px = (s16)((S_X >> 10) + (BP.left ? -BP_FRONT : BP_FRONT));
    BP.py = (s16)((S_Y >> 10) - BP_UP);
    for (k = 0; k < BP_FLAMES; k++)
        if (BP.f[k].age != 0xFF && ++BP.f[k].age >= BP_LIFE)
            BP.f[k].age = 0xFF;
    if (BP.puff == 0) {                                 /* Aria's +0xD: a flame when it is 0, then 5 again */
        for (k = 0; k < BP_FLAMES && BP.f[k].age != 0xFF; k++)
            ;
        if (k < BP_FLAMES) {
            volatile struct BpFlame *c = &BP.f[k];
            c->age = 0;
            c->kind = (u8)((BP.made % 3) | (BP.left ? 0x80 : 0));
            c->x0 = BP.px;
            c->y0 = BP.py;
        }
        if (BP.made % 5 == 0)
            song(BP_SONG);
        BP.made++;
        BP.puff = BP_EVERY;
    }
    BP.puff--;
    for (k = 0; k < BP_FLAMES; k++)
        if (BP.f[k].age != 0xFF) {
            s32 x = bp_fx(&BP.f[k]) >> 16, y = bp_fy(&BP.f[k]) >> 16;
#ifndef BLUES_MUT_BP_HARMLESS   /* the soma-souls-bp check's breakage: the flames hurt nothing */
            sc_blue_box((x - 10) << 2, (x + 10) << 2, (y - 10) << 2, (y + 10) << 2, BP_BASE, BP_COOL);
#endif
            BP.touches++;
        }
    cd_scale(0x1000, 0x1000, 0);
    return 1;
}

/* ---- Cagnazzo (blue soul 11; m8-soma-souls.md 23): "Punches enemies." (Aria's text) ----
 * Aria (SkillCagnazzoUse 0x0802E4EC, read; measured by lane O2, blue_soul.py 11, facing left, build/soma-combat/blue-11/):
 * R calls it and R again deletes it at once (record +5 = 2), 1 MP every 12 frames (+4 = 5: measured, frame 11 on).
 * Called: sheet 0x081DC144, colours 0x0820B4E4, sprite 0x082361A4, animation 0 looped (16 entries, 40 frames) from the
 * press frame (measured: frames 0, 12, 1, 2 ... at 2, 2, 2, 4 ...), song 0x1AA, the guardians' base 12 and their wait 20
 * (sub_08042A54(2, 0x14)); its box (10, 5, 20, 20) of kind 6 (a guardian's hit) on every frame. Each frame the fist
 * stands 16 px in front of his whole pixel and 32 px over his feet, his flip copied (its pictures face right: mirrored
 * facing left). Its box, mirrored with it (sub_080415A8), is 26 to 45 px in front of him and 8 to 27 px over his feet:
 * a fist that pummels whatever stands before it (section 19's "over his own body" read the box unmirrored).
 * On the station: the same, drawn by the drawer; its box to the sprites through combat.c sc_blue_box (base 12, a sprite
 * once every 21 frames). Not built: nothing. */
#define CG_FRONT 16
#define CG_UP 32
#define CG_BASE 12
#define CG_COOL 21
#define CG_SONG 0x1AA
struct Cg {                 /* struct Cd +0x16 (0x03006C16) */
    u8 state;               /* +0 1 while out */
    u8 t;                   /* +1 frames since it was called (its animation) */
    u8 right;               /* +2 facing right this frame */
    u8 starts;              /* +3 combat.c's G.starts when it was called */
    u16 boxes;              /* +4 frames its box was put to the sprites (diagnostic) */
};
#define CG (*(volatile struct Cg *)OWN)

static u32 cg_obj(u32 i, struct CdObj *o)
{
    if (i || !CG.state)
        return 0;
    o->x = (s16)(CG.right ? CG_FRONT : -CG_FRONT);
    o->y = -CG_UP;
    o->frame = (u8)cd_anim_frame(soma_a_cag_sprite, 0, CG.t % 40u);
    o->fl = (u8)(CD_REL | (CG.right ? 0 : CD_MIRROR));
    return 1;
}

static u32 cagnazzo_step(u32 on)
{
    s32 fx, fy, l, r;
    if (on != 1) {
        if (CG.state) {
            CG.state = 0;                               /* Aria deletes it at once */
            cd_end();
        }
        return 0;
    }
    if (!CG.state || CG.starts != G_STARTS) {
        CG.state = 1;
        CG.t = 0;
        CG.starts = G_STARTS;
        cd_begin(CD_CAGNAZZO);
        song(CG_SONG);
    } else if (++CG.t >= 40 * 6) {
        CG.t -= 40 * 6;                                 /* its loop is 40 frames: kept below 255 */
    }
    CG.right = (DIR & KEY_RIGHT) != 0;
    fx = (S_X >> 10) + (CG.right ? CG_FRONT : -CG_FRONT);
    fy = (S_Y >> 10) - CG_UP;
    if (CG.right) {
        l = fx + 10;
        r = fx + 30;
    } else {
        l = fx - 30;
        r = fx - 10;
    }
#ifdef BLUES_MUT_CG_BACK        /* the soma-souls-cag check's breakage: the box unmirrored (section 19's reading) */
    if (CG.right) {
        l = fx - 30;
        r = fx - 10;
    } else {
        l = fx + 10;
        r = fx + 30;
    }
#endif
    sc_blue_box(l << 2, r << 2, (fy + 5) << 2, (fy + 25) << 2, CG_BASE, CG_COOL);
    CG.boxes++;
    cd_scale(0x1000, 0x1000, 0);
    return 1;
}

/* ---- Big Golem (blue soul 12; m8-soma-souls.md 24): "Punches enemies." (Aria's text) ----
 * Aria (SkillBigGolemUse 0x08031ACC, read; measured with a swing, blue_soul.py 12 --plan "R:3,none:40,B:3,none:60"
 * --tag P, the castle's 00-00 facing left, build/soma-combat/blue-12P/): R calls it and R again deletes it at once
 * (record +5 = 2), 1 MP every 12 frames (+4 = 5; measured on frames 11, 23, 35 ...). Called: sheet 0x0825FB1C (the soul
 * sheets' form: a 4-byte header 00 04 10 04, then 16 tiles a row), colours 0x082664B8, sprite 0x082677B8, animation 0
 * looped (71 frames: its arm swaying), song 0x1A6, the guardians' base 30 and their wait 60 (sub_08042A54(2, 0x3C)).
 * It grows as Shadow Knight does (+0x28 by 0x1000 and +0x2C by 0x800 a frame, matrix 0 measured: x 0x1000000 /
 * (0x1000 (f + 1)) to 1 on its 16th frame, y 0x1000000 / (0x800 (f + 1)) to 1 on its 32nd) and its count of 32 runs out
 * on frame 32 (state 2); in state 2, the frame his weapon's attack entity exists (gEwramData + 0x1311C) it plays
 * animation 1 (64 frames: the punch; its frames 15-19 carry boxes, frame 15's (-61, -26, 45, 19) 27 frames after the
 * press), song 0xC5 when the animation reaches its 5th entry (+0x6E == 4: frame 22), then animation 0 again from its
 * start (state 2). Each frame it stands at his whole pixel -12 (+12 with his flip: facing left), his feet - 4, his flip
 * copied (its pictures face right): **it stands behind him and punches behind him** (measured: facing left, its
 * entries at his x + 0 to + 46 and its punch's box 30 to 95 px to his right).
 * On the station: the same, drawn by the drawer (one object, its widest frame 30 of the slot's 32 columns); the frame's
 * box, mirrored with it, to the sprites through combat.c sc_blue_box (base 30, a sprite once every 61 frames); the punch
 * begins on any frame sc_swing_clock() runs (a weapon's swing, as the knight). Not built: Aria's first frame draws its
 * matrix before its flip is copied (unmirrored for one frame, at 1/16 x 1/32 size). */
#define BG_BEHIND 12
#define BG_UP 4
#define BG_BASE 30
#define BG_COOL 61
#define BG_GROW 32
#define BG_WAIT 0                                        /* its animations */
#define BG_ATTACK 1
#define BG_SONG 0x1A6
#define BG_PUNCH_SONG 0xC5
#define BG_PUNCH_SONG_T 22                               /* animation 1's 5th entry (2 + 3 + 16 + 1) */
extern u32 sc_swing_clock(void);                         /* combat.c: nonzero while his weapon's swing runs */
struct Bg {                 /* struct Cd +0x16 (0x03006C16) */
    u8 state;               /* +0 0 away, 1 growing, 2 waiting, 3 punching */
    u8 t;                   /* +1 frames into its animation */
    u8 age;                 /* +2 frames since it was called (to 255) */
    u8 frame;               /* +3 Aria's frame of this frame */
    u8 right;               /* +4 facing right this frame */
    u8 starts;              /* +5 combat.c's G.starts when it was called */
    u8 attacks;             /* +6 punches begun (diagnostic) */
    u8 pad;
    u16 boxes;              /* +8 frames its box was put to the sprites (diagnostic) */
};
#define BG (*(volatile struct Bg *)OWN)

static u32 bg_obj(u32 i, struct CdObj *o)
{
    if (i || !BG.state)
        return 0;
    o->x = (s16)(BG.right ? -BG_BEHIND : BG_BEHIND);
    o->y = -BG_UP;
    o->frame = BG.frame;
    o->fl = (u8)(CD_REL | (BG.right ? 0 : CD_MIRROR));
    return 1;
}

static u32 big_golem_step(u32 on)
{
    const u8 *bx;
    s32 gx, gy;
    if (on != 1) {
        if (BG.state) {
            BG.state = 0;                               /* Aria deletes it at once */
            cd_end();
        }
        return 0;
    }
    if (!BG.state || BG.starts != G_STARTS) {
        BG.state = 1;
        BG.t = 0;
        BG.age = 0;
        BG.starts = G_STARTS;
        cd_begin(CD_BIG_GOLEM);
        song(BG_SONG);
    } else {
        if (BG.age < 255)
            BG.age++;
        BG.t++;
        if (BG.state == 3 && BG.t >= cd_anim_len(soma_a_bg_sprite, BG_ATTACK)) {
            BG.state = 2;
            BG.t = 0;
        } else if (BG.state != 3 && BG.t >= cd_anim_len(soma_a_bg_sprite, BG_WAIT)) {
            BG.t = 0;
        }
        if (BG.state == 1 && BG.age >= BG_GROW)
            BG.state = 2;
    }
#ifndef BLUES_MUT_BG_IDLE       /* the soma-souls-bg check's breakage: it never punches */
    if (BG.state == 2 && sc_swing_clock()) {
        BG.state = 3;
        BG.t = 0;
        BG.attacks++;
    }
#endif
    if (BG.state == 3 && BG.t == BG_PUNCH_SONG_T)
        song(BG_PUNCH_SONG);
    BG.right = (DIR & KEY_RIGHT) != 0;
    BG.frame = (u8)cd_anim_frame(soma_a_bg_sprite, BG.state == 3 ? BG_ATTACK : BG_WAIT, BG.t);
    if (BG.state == 1) {
        u32 sx = 0x100 * (BG.age + 1u), sy = 0x80 * (BG.age + 1u);
        cd_scale(sx > 0x1000 ? 0x1000 : sx, sy > 0x1000 ? 0x1000 : sy, 1);
    } else {
        cd_scale(0x1000, 0x1000, 0);
    }
    bx = cd_frame_box(soma_a_bg_sprite, BG.frame);
    if (!bx)
        return 1;
    gx = (S_X >> 10) + (BG.right ? -BG_BEHIND : BG_BEHIND);
    gy = (S_Y >> 10) - BG_UP;
    {
        s32 l = (s8)bx[0], r = (s8)bx[0] + bx[2], t = gy + (s8)bx[1], b = gy + (s8)bx[1] + bx[3];
        if (!BG.right) {                                /* mirrored with it facing left (sub_080415A8) */
            s32 m = -r;
            r = -l;
            l = m;
        }
#ifdef BLUES_MUT_BG_FRONT       /* the soma-souls-bg check's breakage: its punch in front of him (not Aria's) */
        { s32 m = -r; r = -l; l = m; }
        gx = (S_X >> 10) - (gx - (S_X >> 10));
#endif
        sc_blue_box((gx + l) << 2, (gx + r) << 2, t << 2, b << 2, BG_BASE, BG_COOL);
        BG.boxes++;
    }
    return 1;
}

/* ---- Creaking Skull (blue soul 14; m8-soma-souls.md 27): its neck of bones and its bite ----
 * Aria (SkillCreakingSkullUse 0x08030A24, its neck sub_08030754, its bite sub_08030650, the matrices sub_0803E058, read;
 * measured with tools/spikes/soma-souls/blue_soul.py 14, facing left with a swing and facing right with a turn,
 * build/soma-combat/blue-14S/, blue-14T/): R calls it and R again deletes it and its pieces at once (record +5 = 2),
 * 1 MP every 12 frames (+4 = 5). Called: sheet 0x081E1970, colours 0x0820B670, sprite 0x0823767C, the guardians' base
 * 40 and wait 30 (sub_08042A54(2, 0x1E)). A main entity at his whole pixel and feet - 20 (each frame), not drawn, its
 * flip the opposite of his at the call and never again (the neck stays on the side it was called on: measured, he
 * turned and it stayed). Its scale +0x28 grows 0x1000 a frame from the call (to 0x10000 on frame 15, state 2 on 16).
 * It runs scripts of records (0x080E1AA8 on, 10 B: u16 frames, u16 the bite, u16 an angle for each neck piece): the
 * waiting script (records 0, 1) and, the first frame his weapon's attack entity exists while it allows it (+0xC, set
 * each time the waiting script begins), the attacking one (records 0, 2, 3, 4, 5, 6, 7, 0) from the record index it
 * had reached (+0xB is not reset); at a script's end two frames pass before the waiting one begins again. Song 0x9B at
 * the end of the attacking script's record 3. Three neck pieces (frames 2, 1, 0 of the sprite by index: 0x080E1AF8),
 * each, on a record's first frame, turns toward the record's angle in its frames (the step (s16)(target - angle) /
 * frames, added each frame: never snapped while records follow each other); each placed from the piece before it (the
 * first at the main) by its radius (0x080E1AFC: 0, 24, 30) x the scale along that piece's angle - 0x8000 (its
 * negative when mirrored), and drawn turned by its angle (negated when mirrored) with its own matrix. A fourth entity,
 * undrawn, is the bite: while the record's bite is set, 48 and 16 px by turns (48 first) beyond the head along the
 * head's direction, a 32 x 32 box of kind 6 (a guardian's hit).
 * On the station: the same state, drawn by the drawer turned (cd_draw_rot): the head with matrix 25, the two other
 * pieces with the matrices of the two highest Fusion sprite slots that hold no sprite; the bite through combat.c
 * sc_blue_box (base 40, a sprite once every 31 frames). */
#define SOUL_CREAKING_SKULL 14
#define CS_BASE 40
#define CS_COOL 31
#define CS_UP 20
#define CS_SONG 0x9B
#define CS_GROW 0x1000                                   /* Aria's +0x28 a frame, 16.16 */
extern const u8 soma_a_cs_records[];                     /* 10 B a record: u16 frames, u16 bite, u16 angles[3] */
extern const u8 soma_a_cs_frames[];                      /* the sprite frame of each piece by its index */
extern const u8 soma_a_cs_radii[];                       /* s16 a piece's distance from the one before it */
static const u8 CS_WAIT[] = {0, 1, 0xFF};                /* the records of Aria's scripts 0x084F13DC and 0x084F13E8 */
static const u8 CS_ATTACK[] = {0, 2, 3, 4, 5, 6, 7, 0, 0xFF};
struct CsNeck { u16 a; s16 step; u8 n, st; };           /* Aria's neck piece: +0x2C, +0x2E, +0x32, its state */
struct Cs {                 /* struct Cd +0x16 (0x03006C16) */
    u8 state;               /* +0 Aria's main state: 0 away, 1 growing, 2 a script ends, 3 the next record, 4 counting */
    u8 b;                   /* +1 the record's index in its script (+0xB) */
    u8 d;                   /* +2 frames left of the record (+0xD) */
    u8 atk;                 /* +3 the attacking script runs */
    u8 allow;               /* +4 an attack may begin (+0xC) */
    u8 bite;                /* +5 the record's bite (+0x31): the bite's box live */
    u8 starts;              /* +6 combat.c's G.starts when it was called */
    u8 right;               /* +7 he faced right at the call (Aria's main unflipped: the neck mirrored) */
    u8 rec;                 /* +8 the record running (an index of soma_a_cs_records) */
    u8 sd;                  /* +9 the bite's count (+0xD): odd 48 px, even 16 */
    u8 bites;               /* +0xA frames the bite's box was put to the sprites (diagnostic, wraps) */
    u8 pad;
    u32 scale;              /* +0xC Aria's +0x28, 16.16 */
    struct CsNeck nk[3];    /* +0x10 .. +0x21 */
};
#define CS (*(volatile struct Cs *)OWN)
struct CsPos { s32 nx[3], ny[3], bx, by; };              /* the pieces' and the bite's places, 16.16 world px */
#define CP (*(volatile struct CsPos *)0x03006E04)        /* the lane's second range, after Great Armor's two bytes */

static u32 cs_rd16(u32 rec, u32 off) { return rd16(soma_a_cs_records + 10 * rec + off); }

static u32 cs_obj(u32 i, struct CdObj *o)
{
    u32 k;
    if (i > 2 || !CS.state)
        return 0;
    k = 2 - i;                                          /* the head first: in Aria's OAM it is before the others */
    o->x = 0;
    o->y = 0;
    o->frame = soma_a_cs_frames[k];
    o->fl = (u8)(CD_ROT | (CS.right ? CD_MIRROR : 0));
    o->rot = (u16)(CS.right ? -CS.nk[k].a : CS.nk[k].a);
    o->mtx = (u8)(k == 2 ? CD_MATRIX : CD_MTX_FREE + k);
    /* about his place when drawn (as the drawer's other companions: the step ran before his own move of the frame) */
    o->fx = CP.nx[k] - CP.nx[0] + ((S_X >> 10) << 16);
    o->fy = CP.ny[k] - CP.ny[0] + (((S_Y >> 10) - CS_UP) << 16);
    return 1;
}

/* A piece's direction from its parent's angle a: a - 0x8000, or -a mirrored (sub_08030754, sub_08030650). */
static u32 cs_dir(u32 a)
{
    return (u16)(CS.right ? -a : a - 0x8000);
}

static u32 creaking_skull_step(u32 on)
{
    u32 k, newrec = 0;
    const u8 *script;
    if (on != 1) {
        if (CS.state) {
            CS.state = 0;                               /* Aria deletes it and its pieces at once */
            cd_end();
        }
        return 0;
    }
    if (!CS.state || CS.starts != G_STARTS) {          /* called: Aria's state 0 */
        CS.state = 1;
        CS.b = 0;
        CS.d = 0;
        CS.atk = 0;
        CS.allow = 0;
        CS.bite = 0;
        CS.sd = 0;
        CS.rec = 0;
        CS.scale = 0;
        CS.starts = G_STARTS;
        CS.right = (DIR & KEY_RIGHT) != 0;
        for (k = 0; k < 3; k++) {                       /* each piece's state 0: the first record's angle */
            CS.nk[k].a = (u16)cs_rd16(0, 4 + 2 * k);
            CS.nk[k].st = 1;
            CS.nk[k].n = 0;
            CS.nk[k].step = 0;
        }
        cd_begin(CD_SKULL);
    }
    /* the main (Aria's slot before its pieces') */
#ifndef BLUES_MUT_CS_IDLE       /* the soma-souls-cs check's breakage: it never attacks */
    if (CS.allow && sc_swing_clock()) {
        CS.atk = 1;
        CS.state = 3;
        CS.allow = 0;
    }
#endif
    switch (CS.state) {
    case 1:
        if (CS.scale <= 0xFFFF)
            CS.scale += CS_GROW;
        else
            CS.state = 2;
        break;
    case 2:
        CS.atk = 0;
        CS.state = 3;
        CS.allow = 1;
        break;
    case 3:
        script = CS.atk ? CS_ATTACK : CS_WAIT;
        if (script[CS.b] == 0xFF) {
            CS.state = 2;
            CS.b = 0;
            break;
        }
        CS.rec = script[CS.b];
        newrec = 1;
        CS.d = (u8)(cs_rd16(CS.rec, 0) - 1);
        CS.bite = (u8)cs_rd16(CS.rec, 2);
        CS.state = 4;
        /* fall through */
    case 4:
        if (CS.d) {
            CS.d--;
        } else {
            if (CS.atk && CS.b == 3)
                song(CS_SONG);
            CS.state = 3;
            CS.b++;
        }
        break;
    }
    /* the neck pieces, in Aria's slot order: each turns, then is placed from the one before it */
    for (k = 0; k < 3; k++) {
        volatile struct CsNeck *p = &CS.nk[k];
        u32 target = cs_rd16(CS.rec, 4 + 2 * k);
        if (p->st && newrec)
            p->st = 2;
        if (p->st == 2) {
            u32 n = cs_rd16(CS.rec, 0);
            p->step = (s16)((s32)(s16)(target - p->a) / (s32)n);
            p->n = (u8)n;
            p->st = 3;
        }
        if (p->st == 3) {
            p->a = (u16)(p->a + p->step);
            if (p->n)
                p->n--;
            else {
                p->a = (u16)target;
                p->st = 1;
            }
        }
        if (k == 0) {
            CP.nx[0] = (S_X >> 10) << 16;
            CP.ny[0] = ((S_Y >> 10) - CS_UP) << 16;
        } else {
            s32 r = ((s32)(s16)rd16(soma_a_cs_radii + 2 * k) * (s32)CS.scale) >> 16;
            u32 a = cs_dir(CS.nk[k - 1].a);
            CP.nx[k] = CP.nx[k - 1] + r * sine16((s32)a + 0x4000);
            CP.ny[k] = CP.ny[k - 1] + r * sine16((s32)a);
        }
    }
    /* the bite: beyond the head while the record's bite is set */
    if (CS.bite) {
        s32 r, x, y;
        u32 a = cs_dir(CS.nk[2].a);
        CS.sd++;
        r = (CS.sd & 1) ? 0x30 : 0x10;
        CP.bx = CP.nx[2] + r * sine16((s32)a + 0x4000);
        CP.by = CP.ny[2] + r * sine16((s32)a);
        x = CP.bx >> 16;
        y = CP.by >> 16;
#ifndef BLUES_MUT_CS_HARMLESS   /* the soma-souls-cs check's breakage: the bite hurts nothing */
        sc_blue_box((x - 16) << 2, (x + 16) << 2, (y - 16) << 2, (y + 16) << 2, CS_BASE, CS_COOL);
#endif
        CS.bites++;
    }
    cd_scale(CS.scale >> 4, CS.scale >> 4, 0);
    return 1;
}

/* ---- Persephone (blue soul 16; m8-soma-souls.md 28): the maid, "absorb enemies' HP" ----
 * Aria (SkillPersephoneUse 0x080300A4, its box's handler sub_08031F28, its frame's box sub_0802E1D0, the held sound
 * sub_08013DA8 and its stop sub_08013E18, read; measured held 60 frames, tools/spikes/soma-souls/blue_soul.py 16 --plan
 * "R:60,none:30" --tag H, build/soma-combat/blue-16H/): held (record +5 = 1), 1 MP every 4 frames (+4 = 15; MP fell on
 * frames 3, 7, 11 ...). Called: sheet 0x081E0968, colours 0x0820B628, sprite 0x08237464, animation 0 looped (frames
 * 0-3, eight frames each), song 0x9C (kept as a held sound: played once), the guardians' base 10 and wait 20; each frame
 * it stands at his whole pixel and feet, his flip copied (its pictures face right: mirrored facing left), its box the
 * frame's (16, -24, 16, 16), mirrored with it: 16 to 32 px in front of him, 8 to 24 px up, live from the first change of
 * frame (frame 8) on. Its box is a guardian's hit (kind 6) whose handler gives him 5 HP (sub_08021FEC(5), Succubus's
 * heal) when the box it meets is an enemy's body (kind 8). Let go (or MP gone): song 0x9C stopped, state 3 for 16
 * frames, where it stands, no longer animated, drawn every other frame (its +0xF 1), its box still live; then deleted.
 * On the station: the same, drawn by the drawer (its four frames' cells take 20 of the slot's 32 columns); its box
 * through combat.c sc_blue_box (base 10, a sprite once every 21 frames). Round 6 (m8-soma-souls.md 50.1; the lead,
 * 2026-11-20: "Persephone: Only sprites with health"): 5 HP for each sprite with health its box hits (combat.c
 * attack_box's BLUE_MET: a sprite Fusion's projectiles meet, with health, that the hit would hurt, whatever the damage
 * after the scale), as Aria's handler heals 5 for each enemy body it meets; not from the free X parasites (they pass
 * projectiles: mf XParasiteInit), a sprite with no health, nor a part immune to his attacks (a boss's armour). */
#define SOUL_PERSEPHONE 16
#define PE_BASE 10
#define PE_COOL 21
#define PE_SONG 0x9C
#define PE_FADE 16
#define PE_HEAL 5
#define PE_LOOP 32                                       /* animation 0's frames */
#define BAL_HITS (*(volatile u8 *)0x030064DE)            /* combat.c struct Bal +0xA: frames a blue soul's box hurt */
#define S_HP (*(volatile u16 *)0x03006030)               /* soma.c S.hp */
#define SH_MAXHP (*(volatile u16 *)0x03006128)           /* his maximum HP (souls.c, as Succubus's heal reads it) */
#define BOX_HP ((volatile u8 *)0x03006130)               /* hud.c's mailbox: +2 HP */
#define BLUE_MET (*(volatile u8 *)0x03006EE1)            /* round 6: combat.c attack_box's sprites with health hit */
extern const u8 soma_a_pe_sheet[], soma_a_pe_sprite[];
extern const u16 soma_a_pe_palette[];
extern void soma_snd_soul_stop(u32 id);                  /* sound.c (lane O): a held song stopped as Aria stops it */
struct Pe {                 /* struct Cd +0x16 (0x03006C16) */
    u8 state;               /* +0 0 away, 2 out, 3 going (Aria's states) */
    u8 t;                   /* +1 frames since it was called (its animation) */
    u8 fade;                /* +2 frames since it was let go */
    u8 right;               /* +3 facing right (its pictures face right) */
    u8 boxed;               /* +4 its box live (from its first change of frame) */
    u8 frame;               /* +5 Aria's frame of this frame */
    u8 starts;              /* +6 combat.c's G.starts when it was called */
    u8 heals;               /* +7 heals given (diagnostic, wraps) */
    s16 x, y;               /* +8 +0xA its place (world px): his whole pixel and feet while out, kept as it goes */
};
#define PE (*(volatile struct Pe *)OWN)

static u32 pe_obj(u32 i, struct CdObj *o)
{
    if (i || !PE.state)
        return 0;
    if (PE.state == 3) {
#ifndef BLUES_MUT_PE_NOFADE     /* the soma-souls-pe check's breakage: drawn every frame as it goes */
        if (PE.fade & 1)
            return 0;                                   /* drawn every other frame as it goes (Aria's +0xF 1) */
#endif
        o->x = PE.x;
        o->y = PE.y;
        o->fl = (u8)(PE.right ? 0 : CD_MIRROR);
    } else {
        o->x = 0;
        o->y = 0;
        o->fl = (u8)(CD_REL | (PE.right ? 0 : CD_MIRROR));
    }
    o->frame = PE.frame;
    return 1;
}

#ifdef BLUES_MUT_PE_ANY
/* The breakage's rule: every sprite in the box (Fusion sub-pixels), once every PE_COOL frames, whatever it is. */
static u32 pe_any(s32 l, s32 r, s32 t, s32 b)
{
    u32 i, n = 0;
    if (PE.t % PE_COOL)
        return 0;
    for (i = 0; i < 24; i++) {
        volatile u8 *s = sa_gSpriteData + i * 0x38;
        s32 sx = *(volatile u16 *)(s + 4), sy = *(volatile u16 *)(s + 2);
        if (!(*(volatile u16 *)s & 1) || (!(*(volatile u16 *)s & 0x8000) && *(volatile u16 *)(s + 0x14)))
            continue;                                   /* (those with health and met by projectiles: counted already) */
        if (sx + *(volatile s16 *)(s + 0x0E) > r || sx + *(volatile s16 *)(s + 0x10) < l
            || sy + *(volatile s16 *)(s + 0x0A) > b || sy + *(volatile s16 *)(s + 0x0C) < t)
            continue;
        n++;
    }
    return n;
}
#endif

static u32 persephone_step(u32 on)
{
    if (on == 1) {
        if (PE.state != 2 || PE.starts != G_STARTS) {   /* called */
            PE.state = 2;
            PE.t = 0;
            PE.boxed = 0;
            PE.frame = (u8)cd_anim_frame(soma_a_pe_sprite, 0, 0);
            PE.starts = G_STARTS;
            cd_begin(CD_PERSEPHONE);
            song(PE_SONG);
        } else if (++PE.t >= PE_LOOP * 7) {
            PE.t -= PE_LOOP * 7;                        /* kept below 255 */
        }
    } else if (PE.state == 2) {
        PE.state = 3;                                   /* let go: where it stands, its frame kept */
        PE.fade = 0;
        soma_snd_soul_stop(PE_SONG);
    } else if (PE.state == 3) {
#ifndef BLUES_MUT_PE_NOFADE
        if (++PE.fade >= PE_FADE)
#endif
        {
            PE.state = 0;
            cd_end();
        }
    }
    if (!PE.state)
        return 0;
    if (PE.state == 2) {
        u32 f = cd_anim_frame(soma_a_pe_sprite, 0, PE.t % PE_LOOP);
        if (f != PE.frame)
            PE.boxed = 1;                               /* Aria sets its box at its first change of frame */
        PE.frame = (u8)f;
        PE.right = (DIR & KEY_RIGHT) != 0;
        PE.x = (s16)(S_X >> 10);
        PE.y = (s16)(S_Y >> 10);
    }
    if (PE.boxed) {
        const u8 *bx = cd_frame_box(soma_a_pe_sprite, PE.frame);
        if (bx) {
            s32 l = (s8)bx[0], r = (s8)bx[0] + bx[2], t = PE.y + (s8)bx[1], b = PE.y + (s8)bx[1] + bx[3];
            u32 h0 = BAL_HITS, m0 = BLUE_MET, n;
            (void)h0;                                   /* (BLUES_MUT_PE_FRAME's) */
            if (!PE.right) {                            /* mirrored with it facing left (sub_080415A8) */
                s32 m = -r;
                r = -l;
                l = m;
            }
            sc_blue_box((PE.x + l) << 2, (PE.x + r) << 2, t << 2, b << 2, PE_BASE, PE_COOL);
            n = (u8)(BLUE_MET - m0);                    /* round 6: the sprites with health its box hit */
#ifdef BLUES_MUT_PE_FRAME       /* the soma-souls-pe check's breakage: round 5's rule, 5 a frame its box dealt damage */
            n = BAL_HITS != h0;
#endif
#ifdef BLUES_MUT_PE_ANY         /* its breakage: Aria's rule unchanged, every sprite its box meets (the free X too) */
            n += pe_any((PE.x + l) << 2, (PE.x + r) << 2, t << 2, b << 2);
#endif
#ifndef BLUES_MUT_PE_NOHEAL     /* the soma-souls-pe check's breakage: its hits heal nothing */
            if (n && S_HP) {
                u32 max = SH_MAXHP ? SH_MAXHP : 320, hp = S_HP + PE_HEAL * n;
                S_HP = (u16)(hp > max ? max : hp);
                BOX_HP[2] = (u8)S_HP;
                BOX_HP[3] = (u8)(S_HP >> 8);
                PE.heals = (u8)(PE.heals + n);
            }
#endif
        }
    }
    cd_scale(0x1000, 0x1000, 0);
    return PE.state == 2 ? 1 : 0;
}

/* ==== Lane O2d (m8-soma-souls.md 32-34): the familiars Imp and Alastor, and Death's sickles ====
 * What they share, Aria's (read): a familiar's home is his place (sub_0806CD38, sub_0806CD78: the player's 16.16 place)
 * 40 px up; it flies toward a point by a part of its distance each frame (sub_0806E43C: the distance between whole pixels
 * by the BIOS's Sqrt, shifted, along the BIOS's ArcTan2 of the whole-pixel difference, its speed the move); it chooses
 * the nearest of Aria's four tracked enemies (sub_0802D484; on the station combat.c sc_blue_target's sprites, by the
 * squared distance between whole pixels, the first of equals); RandomNumberGenerator's draws are the station's chance
 * (his frame count hashed, as reds.c's). Each one's state lives at struct Cd +0x16 (its +0 nonzero while it is out) and,
 * for its 16.16 words, from 0x03006C18 (word-aligned). */
#define FAM_STATE (*(volatile u8 *)OWN)                  /* struct Cd +0x16: the familiar's state, 0 away */
#define FAM_D (*(volatile u8 *)(OWN + 1))                /* +0x17: Aria's +0xD */
#define FAM_BASE 0x03006C18                              /* its words, aligned */
#define S_FRAMES (*(volatile u16 *)0x0300601C)           /* soma.c's frame count */
extern u32 sc_blue_target(u32 i);                        /* combat.c (lane O2d) */

/* The station's RandomNumberGenerator: his frame count and a salt, mixed (reds.c's chance). */
static u32 fam_rand(u32 salt)
{
    u32 h = ((u32)S_FRAMES + 1) * 0x9E3779B1u + salt * 0x85EBCA77u;
    h ^= h >> 15;
    h *= 0x2C1B3C6Du;
    h ^= h >> 12;
    return h;
}

/* The BIOS's ArcTan2 (svc 0xA, as Aria calls it): the angle of (x, y), 0x10000 a turn. */
static u32 fam_atan2(s32 x, s32 y)
{
    register s32 r0 asm("r0") = x;
    register s32 r1 asm("r1") = y;
    asm volatile("swi 0xA" : "+r"(r0), "+r"(r1) : : "r2", "r3", "memory");
    return (u32)r0 & 0xFFFF;
}

static s32 trunc16(s32 v) { return v < 0 ? -((-v) >> 16) : v >> 16; }   /* Aria's whole pixel of a target's 16.16 */

/* sub_0806E43C: a move from (*x, *y) toward (tx, ty) by its whole-pixel distance << 16 >> shift along ArcTan2 of the
 * whole-pixel difference; *vx, *vy the move made; returns its speed. */
static u32 fam_toward(volatile s32 *x, volatile s32 *y, volatile s32 *vx, volatile s32 *vy, s32 tx, s32 ty, u32 shift)
{
    s32 ex = *x, ey = *y, dx = (ex - tx) >> 16, dy = (ey - ty) >> 16, sp;
    u32 a = fam_atan2((s16)(trunc16(tx) - (s16)(ex >> 16)), (s16)(trunc16(ty) - (s16)(ey >> 16)));
    sp = (s32)(((u32)isqrt((u32)(dx * dx + dy * dy)) << 16) >> shift);
    *x = ex + (sp >> 8) * (sine16((s32)a + 0x4000) >> 8);
    *y = ey + (sp >> 8) * (sine16((s32)a) >> 8);
    *vx = *x - ex;
    *vy = *y - ey;
    return (u32)sp;
}

/* sub_0806E3F8: the whole-pixel distance (each difference toward 0) << 16. */
static u32 fam_dist(s32 ex, s32 ey, s32 tx, s32 ty)
{
    s32 dx = tx - ex >= 0 ? (tx - ex) >> 16 : -((ex - tx) >> 16);
    s32 dy = ty - ey >= 0 ? (ty - ey) >> 16 : -((ey - ty) >> 16);
    return isqrt((u32)(dx * dx + dy * dy)) << 16;
}

/* sub_0802D484: the nearest target (sprite slot + 1, 0 none) from the whole pixel (ex, ey). */
static u32 fam_target(s32 ex, s32 ey)
{
    u32 i, best = 0, bd = 0xFFFFFFFFu;
#ifdef BLUES_MUT_FAM_BLIND      /* the soma-souls-imp, -al and -de checks' breakage: no target is ever chosen */
    return 0;
#endif
    for (i = 0; i < 24; i++) {
        volatile u8 *s = sa_gSpriteData + i * 0x38;
        s32 dx, dy;
        u32 d;
        if (!sc_blue_target(i))
            continue;
        dx = (s16)((*(volatile u16 *)(s + 4) >> 2) - ex);
        dy = (s16)((*(volatile u16 *)(s + 2) >> 2) - ey);
        d = (u32)(dx * dx + dy * dy);
        if (bd > d) {
            bd = d;
            best = i + 1;
        }
    }
    return best;
}

/* A target's 16.16 place (its origin, as Aria's entities' +0x40, +0x44), and whether it still has health. */
static u32 fam_tgt(u32 t, s32 *x, s32 *y)
{
    volatile u8 *s;
    if (!t || t > 24)
        return 0;
    s = sa_gSpriteData + (t - 1) * 0x38;
    *x = (s32)*(volatile u16 *)(s + 4) << 14;
    *y = (s32)*(volatile u16 *)(s + 2) << 14;
    return (*(volatile u16 *)s & 1) && *(volatile u16 *)(s + 0x14);
}

/* A door (lane O2d): the familiars' world places are kept about him across a room change, as Aria's entities keep
 * their place on the screen (its entities' places are the screen's) while the station's are the room's (a Reading: no
 * room change was measured in Aria with one out). IWRAM 0x03006E3A-0x03006E3F: the room and his whole pixel at the
 * familiar's last frame. Returns 1 at a room change, with his move in 16.16. */
#define FR_AREA (*(volatile u8 *)0x03006E3A)
#define FR_ROOM (*(volatile u8 *)0x03006E3B)
#define FR_X (*(volatile s16 *)0x03006E3C)
#define FR_Y (*(volatile s16 *)0x03006E3E)
static u32 fam_door(s32 *dx, s32 *dy)
{
    s32 x = S_X >> 10, y = S_Y >> 10;
    u32 moved = FR_AREA != F_AREA || FR_ROOM != F_ROOM;
    *dx = (x - FR_X) << 16;
    *dy = (y - FR_Y) << 16;
    FR_AREA = F_AREA;
    FR_ROOM = F_ROOM;
    FR_X = (s16)x;
    FR_Y = (s16)y;
#ifdef BLUES_MUT_FAM_NODOOR     /* the soma-souls-imp check's breakage: their places not kept about him at a door */
    moved = 0;
#endif
    return moved;
}

/* His home for a familiar: his 16.16 place, 40 px up. */
static void fam_home(s32 *x, s32 *y)
{
    *x = S_X << 6;
    *y = (S_Y << 6) - (40 << 16);
}

/* ---- Imp (blue soul 22; m8-soma-souls.md 32): the familiar that flies at enemies ----
 * Aria (SkillImpUse 0x080310AC, read; measured with tools/spikes/soma-souls/blue_soul.py 22, the castle's first room
 * facing left (--tag M) and the room right of it facing right with its two zombies (--tag Z), build/soma-combat/
 * blue-22M/, blue-22Z/): R calls it and R again sends it away (record +5 = 2), 1 MP every 20 frames (+4 = 3). Called:
 * song 0x19E, sheet 0x081E317C, colours 0x0820B6DC, sprite 0x08237AC4, animation 0 looped (61 frames: frames 2, 3, 4 by
 * turns, then 5, each with its own box), the guardians' base 15 (gEwramData + 0x131C2) and elements Slash and Dark
 * (+0x131C4 = 0x11, measured on the press frame), their wait 60 (sub_08042A54(2, 0x3C)); it starts at his whole pixel
 * and feet - 16, his flip, rising 0.25 px. States: 2 flies home (his place 40 px up) by 1/32 of its distance a frame,
 * its flip by its move (0x40, mirrored: its pictures face left, while it moves right or not at all), until that move is
 * under 0.5 px: state 3 hovers (+0xD counted up: moves sin(d/256 of a turn) / 4 across and sin(d/128 + 3/4) / 4 down, a
 * figure of eight 20 px wide) until more than 48 px from home (state 2); by chance (1 in 256 a frame in state 2, 2 in
 * 256 in state 3) state 4 looks for the nearest enemy: none, state 2 and +0xD 128; one, state 5 flies at a point 16 to
 * 23 px over it by 1/16 of the distance a frame, for +0xD frames (the hover's count) or until its move is under 1/4 px or
 * the enemy has no health, then state 2. Its box is its frame's (sub_0802E1D0), mirrored with it, a guardian's hit
 * (kind 6) live in every state. Sent away (R, or MP gone): state 6 for 16 frames where it is, not animated, drawn every
 * other frame (its +0xF 1) from the first, its box still live; then deleted.
 * On the station: the same (its whole pixel and frame drawn by the drawer, the box through combat.c sc_blue_box: base
 * 15, a sprite once every 61 frames); the enemies Fusion's sprites on the screen that a blue soul hurts (combat.c
 * sc_blue_target), their origin its point; chance the station's. */
#define SOUL_IMP 22
#define IM_BASE 15
#define IM_COOL 61
#define IM_SONG 0x19E
#define IM_LOOP 61                                       /* animation 0's frames */
#define IM_FADE 16
struct Im {                 /* 0x03006C18 (struct Cd +0x18), its state at +0x16 (FAM_STATE), +0xD at +0x17 (FAM_D) */
    s32 x, y;               /* +0 +4 its place, 16.16 world px */
    s32 vx, vy;             /* +8 +0xC its last move, 16.16 */
    u8 t;                   /* +0x10 frames of its animation */
    u8 frame;               /* +0x11 Aria's frame of this frame */
    u8 right;               /* +0x12 its flip (Aria's 0x40): mirrored */
    u8 starts;              /* +0x13 combat.c's G.starts when it was called */
    u8 target;              /* +0x14 the sprite it flies at, slot + 1 */
    s8 off;                 /* +0x15 its point over the sprite, px */
    u8 seeks;               /* +0x16 times it looked for an enemy (diagnostic, wraps) */
    u8 chases;              /* +0x17 times it found one (diagnostic, wraps) */
};
#define IM (*(volatile struct Im *)FAM_BASE)

static u32 im_obj(u32 i, struct CdObj *o)
{
    if (i || !FAM_STATE)
        return 0;
#ifndef BLUES_MUT_IM_NOBLINK    /* the soma-souls-imp check's breakage: drawn every frame as it goes */
    if (FAM_STATE == 6 && !(FAM_D & 1))
        return 0;                                       /* drawn every other frame as it goes, from the first */
#endif
    o->x = (s16)(IM.x >> 16);
    o->y = (s16)(IM.y >> 16);
    o->frame = IM.frame;
    o->fl = (u8)(IM.right ? CD_MIRROR : 0);             /* its pictures face left */
    return 1;
}

static u32 imp_step(u32 on)
{
    s32 hx, hy, tx, ty;
    u32 sp;
    if (on == 1 && (!FAM_STATE || IM.starts != G_STARTS)) {
        IM.starts = G_STARTS;                           /* called: Aria's states 0 and 1 */
        IM.x = (S_X >> 10) << 16;
        IM.y = ((S_Y >> 10) - 16) << 16;
        IM.vx = 0;
        IM.vy = -0x4000;
        IM.right = (DIR & KEY_RIGHT) == 0;              /* his flip (0x40 facing left) */
        IM.t = 0;
        IM.target = 0;
        FAM_D = 0;
        IM.y += IM.vy;
        FAM_STATE = 2;
        fam_door(&hx, &hy);
        cd_begin(CD_IMP);
        song(IM_SONG);
    } else if (!FAM_STATE) {
        return 0;
    } else {
        if (fam_door(&hx, &hy)) {
            IM.x += hx;                                 /* a door: kept about him, its enemy left behind */
            IM.y += hy;
            if (FAM_STATE == 4 || FAM_STATE == 5)
                FAM_STATE = 2;
        }
        if (FAM_STATE < 6 && on != 1) {
            FAM_STATE = 6;                              /* sent away (R, or his MP gone) */
            FAM_D = IM_FADE;
        }
        fam_home(&hx, &hy);
        switch (FAM_STATE) {
        case 2:
            if (!(fam_rand(22) & 0xFF)) {
                FAM_STATE = 4;
                break;
            }
            sp = fam_toward(&IM.x, &IM.y, &IM.vx, &IM.vy, hx, hy, 5);
            IM.right = IM.vx >= 0;
            if (sp <= 0x7FFF)
                FAM_STATE = 3;
            break;
        case 3:
            if ((fam_rand(22) & 0xFF) <= 1) {
                FAM_STATE = 4;
                break;
            }
            FAM_D = (u8)(FAM_D + 1);
            IM.vx = sine16(FAM_D << 8) / 4;
            IM.vy = sine16((FAM_D << 9) + 0xC000) / 4;
            IM.x += IM.vx;
            IM.y += IM.vy;
            if (fam_dist(IM.x, IM.y, hx, hy) > 0x300000)
                FAM_STATE = 2;
            break;
        case 4:
            IM.seeks++;
            IM.target = (u8)fam_target(IM.x >> 16, IM.y >> 16);
            if (!IM.target) {
                FAM_STATE = 2;
                FAM_D = 0x80;
                break;
            }
            IM.chases++;
            IM.off = (s8)-(s32)((fam_rand(23) & 7) + 0x10);
            FAM_STATE = 5;
            /* fall through */
        case 5:
            FAM_D = (u8)(FAM_D - 1);
            if (!fam_tgt(IM.target, &tx, &ty) || !FAM_D) {
                FAM_STATE = 2;
                break;
            }
            sp = fam_toward(&IM.x, &IM.y, &IM.vx, &IM.vy, tx, ty + (IM.off << 16), 4);
            IM.right = IM.vx >= 0;
            if (sp <= 0x3FFF)
                FAM_STATE = 2;
            break;
        case 6:
            if (!FAM_D) {
                FAM_STATE = 0;
                cd_end();
                return 0;
            }
            FAM_D--;
            break;
        }
        if (FAM_STATE != 6 && ++IM.t >= IM_LOOP * 4)
            IM.t -= IM_LOOP * 4;                        /* kept below 255 */
    }
    if (FAM_STATE != 6)
        IM.frame = (u8)cd_anim_frame(soma_a_imp_sprite, 0, IM.t % IM_LOOP);
    {
        const u8 *bx = cd_frame_box(soma_a_imp_sprite, IM.frame);
        if (bx) {
            s32 x = IM.x >> 16, y = IM.y >> 16, l = (s8)bx[0], r = (s8)bx[0] + bx[2];
            if (IM.right) {                             /* mirrored with it (sub_080415A8) */
                s32 m = -r;
                r = -l;
                l = m;
            }
#ifndef BLUES_MUT_FAM_HARMLESS  /* the familiars' checks' breakage: their boxes hurt nothing */
            sc_blue_box((x + l) << 2, (x + r) << 2, (y + (s8)bx[1]) << 2, (y + (s8)bx[1] + bx[3]) << 2, IM_BASE,
                        IM_COOL);
#endif
        }
    }
    cd_scale(0x1000, 0x1000, 0);
    return FAM_STATE == 6 ? 2 : 1;
}

/* ---- Alastor (blue soul 23; m8-soma-souls.md 33): the sword that spins at enemies ----
 * Aria (SkillAlastorUse 0x080314AC, read; measured with tools/spikes/soma-souls/blue_soul.py 23 facing left with no
 * enemy (--tag M) and facing right in the zombies' room (--tag Z), build/soma-combat/blue-23M/, blue-23Z/; the model
 * tools/emu_checks/_familiar.py equals both runs on every step, its matrix and its box): R calls it and R again sends it
 * away (record +5 = 2), 1 MP every 20 frames (+4 = 3). Called (an OAM matrix of its own, sub_0803E654; none free: it
 * deletes itself): song 0x19E, sheet 0x081E3980, colours 0x0820B700, sprite 0x08237AFC (one frame: two 32 x 32 parts,
 * a sword 64 px tall, its point up), the guardians' base 25, elements Slash (+0x131C4 = 1, measured), wait 60; at his
 * whole pixel and feet - 16, its flip the opposite of his (its +0x2E, the spin, 0x100 a frame, -0x100 when he faces
 * left). States: 1 grows (+0x28 by 0x1000 a frame, turning by the spin) until over 0xFFFF; 2 flies home (his place 40
 * px up) by 1/32 of the distance (sub_0806E43C), tilting with its +0xD (+ sin(+0xD << 9) / 512) and with its move (+
 * move >> 8, while that keeps it within 0x2000 of upright); its move under 0.5 px: state 3 hovers (+0xD + 1; down cos(
 * +0xD << 8) / 4, its sideways move 63/64 of the last) until more than 48 px from home; by chance (1 in 128 a frame in
 * state 2, 2 in 128 in 3) state 4 looks for the nearest enemy: none, state 2 and +0xD 128; one, a point 0 to 15 px over
 * it, state 5: by 1/32 of the distance a frame, spinning (+ the move >> 6 + 4 x the spin), for +0xD frames, until its
 * move is under 1/8 px or the enemy has no health (state 2). Its box (kind 6, a guardian's hit) is live only in state
 * 5 and on the frame state 5 ends: 20 x 20 at 16 px along its angle - 1/4 turn (the sword's point), each figure toward
 * 0. Sent away: state 6 shrinks (0x1000 a frame) spinning 16 x the spin, its box as it was, then it is deleted.
 * On the station: the same, drawn by the drawer turned (cd_draw_rot) with OAM matrix 25 and its own scale; the box
 * through combat.c sc_blue_box (base 25, a sprite once every 61 frames); the enemies combat.c sc_blue_target's. */
#define SOUL_ALASTOR 23
#define AL_BASE 25
#define AL_COOL 61
#define AL_SONG 0x19E
struct Al {                 /* 0x03006C18 (struct Cd +0x18), its state at +0x16 (FAM_STATE), +0xD at +0x17 (FAM_D) */
    s32 x, y;               /* +0 +4 its place, 16.16 world px */
    s32 vx, vy;             /* +8 +0xC its last move, 16.16 */
    s32 scale;              /* +0x10 Aria's +0x28, 16.16 */
    u16 rot;                /* +0x14 its angle, Aria's +0x2C */
    s16 spin;               /* +0x16 Aria's +0x2E */
    u8 right;               /* +0x18 its flip (Aria's 0x40): mirrored */
    u8 starts;              /* +0x19 combat.c's G.starts when it was called */
    u8 target;              /* +0x1A the sprite it flies at, slot + 1 */
    s8 off;                 /* +0x1B its point over the sprite, px */
    s8 bx, by;              /* +0x1C +0x1D its box's middle about it, px */
    u8 boxon;               /* +0x1E its box live (Aria's +0x72 bit 1 clear) */
    u8 seeks;               /* +0x1F times it looked for an enemy (diagnostic, wraps) */
};
#define AL (*(volatile struct Al *)FAM_BASE)

static u32 al_obj(u32 i, struct CdObj *o)
{
    if (i || !FAM_STATE || AL.scale <= 0)
        return 0;
    o->x = 0;
    o->y = 0;
    o->frame = 0;
    o->fl = (u8)(CD_ROT | (AL.right ? CD_MIRROR : 0));
    o->rot = AL.rot;
    o->mtx = CD_MATRIX;
    o->fx = AL.x;
    o->fy = AL.y;
    o->sc = AL.scale;
    return 1;
}

static u32 alastor_step(u32 on)
{
    s32 hx, hy, tx, ty, v;
    u32 sp;
    if (on == 1 && (!FAM_STATE || AL.starts != G_STARTS)) {
        u32 left = !(DIR & KEY_RIGHT);
        AL.starts = G_STARTS;                           /* called: Aria's state 0 */
        AL.x = (S_X >> 10) << 16;
        AL.y = ((S_Y >> 10) - 16) << 16;
        AL.vx = 0;
        AL.vy = 0;
        AL.scale = 0;
        AL.rot = 0;
        AL.spin = (s16)(left ? -0x100 : 0x100);
        AL.right = (u8)!left;                           /* the opposite of his flip (0x40 facing left) */
#ifdef BLUES_MUT_AL_SAMEFLIP    /* the soma-souls-al check's breakage: its flip his own (not Aria's opposite) */
        AL.right = (u8)left;
#endif
        AL.target = 0;
        AL.boxon = 0;
        FAM_D = 0;
        FAM_STATE = 1;
        fam_door(&hx, &hy);
        cd_begin(CD_ALASTOR);
        song(AL_SONG);
    } else if (!FAM_STATE) {
        return 0;
    } else {
        if (fam_door(&hx, &hy)) {
            AL.x += hx;                                 /* a door: kept about him, its enemy left behind */
            AL.y += hy;
            if (FAM_STATE == 4 || FAM_STATE == 5) {
                FAM_STATE = 2;
                AL.boxon = 0;
            }
        }
        if (FAM_STATE < 6 && on != 1)
            FAM_STATE = 6;                              /* sent away (R, or his MP gone) */
    }
    fam_home(&hx, &hy);
    switch (FAM_STATE) {
    case 1:
        AL.rot = (u16)(AL.rot + AL.spin);
        if (AL.scale > 0xFFFF)
            FAM_STATE = 2;
        else
            AL.scale += 0x1000;
        break;
    case 2:
        AL.boxon = 0;
        if (!(fam_rand(22) & 0x7F)) {
            FAM_STATE = 4;
            break;
        }
        sp = fam_toward(&AL.x, &AL.y, &AL.vx, &AL.vy, hx, hy, 5);
        FAM_D = (u8)(FAM_D + 1);
        v = sine16(FAM_D << 9);
        v = (v < 0 ? v + 0x1FF : v) >> 9;
        v += AL.rot;
        if (AL.vx >= 0) {
            if ((s16)v <= 0x1FFF)
                v += AL.vx >> 8;                        /* it leans with its move, to 1/8 turn */
        } else if ((s16)v > -0x2000) {
            v += (AL.vx + 0xFF) >> 8;
        }
        AL.rot = (u16)v;
        if (sp <= 0x7FFF)
            FAM_STATE = 3;
        break;
    case 3:
        AL.boxon = 0;
        if ((fam_rand(22) & 0x7F) <= 1) {
            FAM_STATE = 4;
            break;
        }
        FAM_D = (u8)(FAM_D + 1);
        AL.vy = sine16((FAM_D << 8) + 0x4000) / 4;
        AL.vx = AL.vx * 63 / 64;                        /* sub_0806D490(e, 0x40) */
        if (AL.vx > 0x20000)
            AL.vx = 0x20000;
        if (AL.vy > 0x20000)
            AL.vy = 0x20000;
        AL.x += AL.vx;
        AL.y += AL.vy;
        if (fam_dist(AL.x, AL.y, hx, hy) > 0x300000)
            FAM_STATE = 2;
        break;
    case 4:
        AL.seeks++;
        AL.target = (u8)fam_target(AL.x >> 16, AL.y >> 16);
        if (!AL.target) {
            FAM_STATE = 2;
            FAM_D = 0x80;
            break;
        }
        AL.off = (s8)-(s32)(fam_rand(23) & 0xF);
        FAM_STATE = 5;
        /* fall through */
    case 5:
        AL.boxon = 1;                                   /* its box live from here (and on the frame this ends) */
        FAM_D = (u8)(FAM_D - 1);
        if (!fam_tgt(AL.target, &tx, &ty) || !FAM_D) {
            FAM_STATE = 2;
            break;
        }
        sp = fam_toward(&AL.x, &AL.y, &AL.vx, &AL.vy, tx, ty + (AL.off << 16), 5);
        v = AL.vx;
        AL.rot = (u16)(AL.rot + ((v < 0 ? v + 0x3F : v) >> 6) + (AL.spin << 2));
        if (sp <= 0x1FFF)
            FAM_STATE = 2;
        break;
    case 6:
        AL.rot = (u16)(AL.rot + (AL.spin << 4));
        if (AL.scale <= 0) {
            FAM_STATE = 0;
            cd_end();
            return 0;
        }
        AL.scale -= 0x1000;
        break;
    }
    if (FAM_STATE == 5) {                               /* its box at the point: 16 px along rot - 1/4 turn */
        s32 a = (s16)(AL.rot - 0x4000), c = sine16(a + 0x4000) << 4, sn = sine16(a) << 4;
        AL.bx = (s8)(c < 0 ? -((-c) >> 16) : c >> 16);
        AL.by = (s8)(sn < 0 ? -((-sn) >> 16) : sn >> 16);
    }
#ifndef BLUES_MUT_FAM_HARMLESS
    if (AL.boxon) {
        s32 x = (AL.x >> 16) + AL.bx, y = (AL.y >> 16) + AL.by;
        sc_blue_box((x - 10) << 2, (x + 10) << 2, (y - 10) << 2, (y + 10) << 2, AL_BASE, AL_COOL);
    }
#endif
    cd_scale(0x1000, 0x1000, 0);
    return FAM_STATE == 6 ? 2 : 1;
}

/* ---- Death (blue soul 24; m8-soma-souls.md 34): his sickles ----
 * Aria (SkillDeathUse 0x08030518 and its sickle sub_08030238, read; measured with tools/spikes/soma-souls/blue_soul.py
 * 24 facing left with no enemy (--tag M) and facing right in the zombies' room (--tag Z), build/soma-combat/blue-24M/,
 * blue-24Z/; the model tools/emu_checks/_familiar.py equals every sickle's every step of both runs): R calls it and R
 * again deletes it and every sickle at once (record +5 = 2; its upkeep sub_0802DE5C), 1 MP every 6 frames (+4 = 10).
 * Called: the guardians' base 20, elements Slash (+0x131C4 = 1, measured), wait 20 (sub_08042A54(2, 0x14)); its main
 * entity, not drawn, stands at his whole pixel and feet - 32 and counts +0xD from 8: at 0 a sickle (sub_0802DD00: up to
 * seven children) at the main's whole pixel + (chance & 63) - 32 each way, +0xD 56 again. A sickle (sheet 0x081E2174,
 * colours 0x0820B694, sprite 0x08237770, an OAM matrix of its own): its angle and heading one draw of chance, its flip
 * another (spin -0x900 a frame, +0x900 flipped), song 0x96; state 1 grows (+0x28 by 0x2000 to 0x10000) and turns by the
 * spin while its animation 0 plays once (frames 0-6: 26 counts); as it ends (its 25th count) the nearest tracked enemy:
 * state 2 if one, else 3; its box (-8, -8, 16, 16), a guardian's hit, live from then; +0xD 64. Each frame after, its
 * speed + 1/8 px to 2 px, its angle + the spin, and it moves by the speed along its heading: in state 2 the heading
 * turns 0x555 toward the enemy (sub_0802D408 with its s16 heading), for 64 frames or until the enemy has no health
 * (state 3); in state 3 the heading turns spin / 16 a frame (a wide circle). More than 16 px off the screen
 * (sub_0806D128(e, 1)) it is deleted.
 * On the station: the same; seven sickles at once as Aria (round 6, the lead: "7 if it's not too difficult"; round 5
 * held three), each drawn turned by the drawer with its own scale (matrix 25 for the first drawn, the six highest empty
 * Fusion sprite slots' for the others, as Creaking Skull's), its box through combat.c sc_blue_box (base 20, a sprite
 * once every 21 frames). m8-soma-souls.md 34, 50.2. */
#define SOUL_DEATH 24
#define DE_BASE 20
#define DE_COOL 21
#define DE_SONG 0x96
#define DE_EVERY 0x38
#define DE_FIRST 8
#define DE_UP 32
#define DE_ANIM_END 25                                   /* its animation 0's 26 counts end on the 25th */
#define DE_SEEK 0x40
#ifndef BLUES_MUT_DE_THREE      /* the soma-souls-de check's breakage: three at most, as in round 5 */
#define DE_N 7                                           /* round 6 (the lead: "7 if it's not too difficult") */
#else
#define DE_N 3
#endif
struct DeS {                /* a sickle, 20 B (word-aligned) */
    s32 x, y;               /* +0 +4 its place, 16.16 world px */
    u16 rot, head;          /* +8 +0xA its angle (Aria's +0x2C) and heading (+0x34) */
    u8 st;                  /* +0xC 0 none, 1 its animation, 2 at an enemy, 3 on its way */
    u8 right;               /* +0xD its flip (spin +0x900, else -0x900) */
    u8 age;                 /* +0xE counts of its animation */
    u8 sc;                  /* +0xF its scale in 0x2000 steps (8 full) */
    u8 spd;                 /* +0x10 its speed in 0x2000 steps (16: 2 px) */
    u8 d;                   /* +0x11 frames it may still seek (+0xD) */
    u8 target;              /* +0x12 the sprite it seeks, slot + 1 */
    u8 pad;
};
/* two in O2's round-5 range, one in O2b's, four in round 6's (r6-ram.md: 0x03006EF0-0x03006F3F) */
#define DE_S(k) ((volatile struct DeS *)((k) < 2 ? FAM_BASE + 20 * (k) : (k) == 2 ? 0x03006E24 : 0x03006EF0 + 20 * ((k) - 3)))
#define DE_STARTS (*(volatile u8 *)0x03006E38)           /* combat.c's G.starts when it was called */
#define DE_MADE (*(volatile u8 *)0x03006E39)             /* sickles made (diagnostic, wraps) */

static u32 de_obj(u32 i, struct CdObj *o)
{
    u32 k, n = 0;
    if (!FAM_STATE)
        return 0;
    for (k = 0; k < DE_N; k++) {
        volatile struct DeS *s = DE_S(k);
        u32 age;
        if (!s->st || n++ != i)
            continue;
        age = s->age < DE_ANIM_END ? s->age : DE_ANIM_END;
        o->x = 0;
        o->y = 0;
        o->frame = (u8)cd_anim_frame(soma_a_de_sprite, 0, age);
        o->fl = (u8)(CD_ROT | (s->right ? CD_MIRROR : 0));
        o->rot = s->rot;
        o->mtx = (u8)(i ? CD_MTX_FREE + i - 1 : CD_MATRIX);
        o->fx = s->x;
        o->fy = s->y;
        o->sc = (s32)s->sc << 13;
        return 1;
    }
    return 0;
}

static void de_all_off(void)
{
    u32 k;
    for (k = 0; k < DE_N; k++)
        DE_S(k)->st = 0;
}

/* More than 16 px off the screen: deleted (sub_0806D128(e, 1), after each of its frames). */
static u32 de_gone(volatile struct DeS *s)
{
    s32 x = (s->x >> 16) - (sa_gBg1XPosition >> 2), y = (s->y >> 16) - (sa_gBg1YPosition >> 2);
    if (x < -16 || x > 256 || y < -16 || y > 176) {
        s->st = 0;
        return 1;
    }
    return 0;
}

/* One frame of a sickle after its first (sub_08030238's states 1-3). */
static void de_sickle(volatile struct DeS *s)
{
    s32 spin = s->right ? 0x900 : -0x900, sp, vx, vy, tx, ty;
#ifdef BLUES_MUT_DE_HEAVY       /* the soma-souls-de check's breakage: each sickle's step costs about 30,000 cycles more */
    {
        volatile u32 w;
        for (w = 0; w < 2500; w++)
            ;
    }
#endif
    if (s->st == 1) {
        s->age++;
        if (s->sc < 8)
            s->sc++;                                    /* +0x28 + 0x2000 while 0xFFFF or less */
        s->rot = (u16)(s->rot + spin);
        if (s->age == DE_ANIM_END) {                    /* its animation ends: an enemy, and its box from now */
            s->target = (u8)fam_target(s->x >> 16, s->y >> 16);
            s->st = s->target ? 2 : 3;
            s->d = DE_SEEK;
        }
    } else {
        if (s->spd < 16)
            s->spd++;                                   /* +0x1C + 0x2000 while 0x1FFFF or less */
        sp = (s32)s->spd << 13;
        if (s->st == 2) {                               /* sub_0802D408: 0x555 toward it, its heading as an s16 */
            s32 a, ang = (s16)s->head, d;
            fam_tgt(s->target, &tx, &ty);
            a = (s32)fam_atan2((s16)(trunc16(tx) - (s16)(s->x >> 16)), (s16)(trunc16(ty) - (s16)(s->y >> 16)));
            d = a - ang;
            if (d > 0)
                ang = d <= 0x7FFF ? ang + 0x555 : ang - 0x555;
            else
                ang = d >= -0x8000 ? ang - 0x555 : ang + 0x555;
            s->head = (u16)ang;
        } else {
#ifndef BLUES_MUT_DE_STRAIGHT   /* the soma-souls-de check's breakage: it flies straight on its way */
            s->head = (u16)(s->head + ((spin < 0 ? spin + 0xF : spin) >> 4));
#endif
        }
        s->rot = (u16)(s->rot + spin);
        vx = (sine16((s16)s->head + 0x4000) >> 8) * (sp >> 8);
        vy = (sine16((s16)s->head) >> 8) * (sp >> 8);
        s->x += vx > 0x80000 ? 0x80000 : vx;
        s->y += vy > 0x80000 ? 0x80000 : vy;
        if (s->st == 2) {
            s->d--;
            if (!fam_tgt(s->target, &tx, &ty) || !s->d)
                s->st = 3;
        }
    }
    if (de_gone(s))
        return;
#ifndef BLUES_MUT_FAM_HARMLESS
    if (s->st >= 2) {
        s32 x = s->x >> 16, y = s->y >> 16;
        sc_blue_box((x - 8) << 2, (x + 8) << 2, (y - 8) << 2, (y + 8) << 2, DE_BASE, DE_COOL);
    }
#endif
}

static u32 death_step(u32 on)
{
    u32 k;
    s32 dx, dy;
    if (on != 1) {
        if (FAM_STATE) {
            FAM_STATE = 0;                              /* Aria deletes it and every sickle at once */
            de_all_off();
            cd_end();
        }
        return 0;
    }
    if (!FAM_STATE || DE_STARTS != G_STARTS) {
        DE_STARTS = G_STARTS;
        FAM_STATE = 1;
        FAM_D = DE_FIRST;
        de_all_off();
        fam_door(&dx, &dy);
        cd_begin(CD_DEATH);
    } else {
        if (fam_door(&dx, &dy))
            for (k = 0; k < DE_N; k++) {                /* a door: kept about him, their enemies left behind */
                volatile struct DeS *s = DE_S(k);
                s->x += dx;
                s->y += dy;
                if (s->st == 2)
                    s->st = 3;
            }
        for (k = 0; k < DE_N; k++)                      /* the sickles out (each after its first frame) */
            if (DE_S(k)->st)
                de_sickle(DE_S(k));
    }
    FAM_D = (u8)(FAM_D - 1);                            /* the main: a sickle when its count runs out */
    if (!FAM_D) {
        FAM_D = DE_EVERY;
        for (k = 0; k < DE_N && DE_S(k)->st; k++)
            ;
        if (k < DE_N) {                                 /* (seven out: none made, as Aria's sub_0802DD00) */
            volatile struct DeS *s = DE_S(k);
            s32 x = (S_X >> 10) + (s32)(fam_rand(24) & 0x3F) - 32, y = (S_Y >> 10) - DE_UP + (s32)(fam_rand(25) & 0x3F) - 32;
            u32 r = fam_rand(26) & 0xFFFF;
            s->right = (u8)(fam_rand(27) & 1);
            s->x = x << 16;
            s->y = y << 16;
            s->head = (u16)r;
            s->rot = (u16)(r + (s->right ? 0x900 : -0x900));    /* its first frame: + the spin */
            s->st = 1;
            s->age = 0;
            s->sc = 1;
            s->spd = 0;
            s->d = 0;
            s->target = 0;
            DE_MADE++;
            song(DE_SONG);
            de_gone(s);
        }
    }
    cd_scale(0x1000, 0x1000, 0);
    return 1;
}

/* ==== Lane O2, round 6 (m8-soma-souls.md 50): the lead's answers of 2026-11-20 ==== */

/* ---- Sky Fish (blue soul 21; m8-soma-souls.md 50.3): his prayer and its timed STR rise ----
 * The lead, 2026-11-20: "Sky Fish doesn't cost all his MP, it's just very expensive/second. Luck hardly works in vanilla
 * Aria, so disregard it". Aria (SkillSkyFishUse 0x0802F1A4, read; measured with tools/spikes/soma-souls/blue_soul.py 21
 * --plan "R:200,none:300" --mem 020131EE:12 --tag S and --plan "R:50,LEFT:30,none:260" --tag L, the castle's 00-00
 * facing left, build/soma-combat/blue-21S/, blue-21L/): held (record +5 = 1), +4 = 60: **1 MP a frame** while R is
 * held (from the frame after the press: Aria's state 0 runs no upkeep), on the ground and not busy (his flags & 0x82 at
 * the call: none; & 0x1A2 after: it ends). Called: song 0x99, +0xD 16, state 1 (he kneels: his animation 25 on the press
 * frame and the next, then 9). State 1: +0xD - 1 a frame; at 0 state 2 (+0x30 1, song 0x1A8, his animation 52: he
 * prays, no control). State 2: song 0x95 when its count +0x32 % 60 is 0, then +0x32 + 1 (to 300; over 299: the prayer
 * ends). Let go (or MP gone, or hit): state 5 at once with +0xD 240 if he prayed (else 0); state 5: +0xD - 1 a frame,
 * deleted when it is 0. **Every frame it lives his STR (EwramData +0x131F2) gains +0x32 >> 1** (and LCK +0x32,
 * disregarded): measured, STR 10 to 41 after 63 prayer frames, held to 241 frames after the prayer, then 10 again; his
 * ATK with it. His animation after: 10 (standing up) for 6 frames, a walk from the second frame after (L).
 * On the station: the same, at Aria's rate, 1 MP a frame (60 a second: Aria's record, measured; the basis of the lead's
 * "very expensive/second"). The rise goes to his STR where the station reads it (souls.c souls_swing_atk: the swing's
 * ATK; combat.c red_worth and the kick: SF_STR). His pose: struct Dk +4 = DK_POSE (souls.c: no control; a hit ends it)
 * and SOUL_POSE, the Aria animation lane E's soma_gfx.c hook draws. Not built: its own entity's picture (a 128 x 64
 * light of two 64 x 32 cells, wider than the drawer's parts), the sparkles, Aria's song 0x1A2 at the end (its
 * condition, the player's flag 0x20, not read). */
#define SOUL_SKY_FISH 21
#define SF_KNEEL 16
#define SF_MAX 300
#define SF_AFTER 240
#define SF_SONG 0x99
#define SF_PRAY_SONG 0x1A8
#define SF_EVERY_SONG 0x95
#define SF_EVERY 60
#define SF_LOOP 74                                       /* its animation 0: frame 0 for 49, frame 7 for 25 (read) */
#define SF_STAND 6                                       /* Aria's animation 10 when nothing else is pressed */
#define AN_SOUL_USE 25                                   /* Aria's player animations (measured) */
#define AN_KNEEL 9
#define AN_PRAY 52
#define AN_STAND_UP 10
#define DK_POSE 4                                        /* souls.c struct Dk +4: a soul holds his pose (no control) */
#define SOUL_POSE (*(volatile u8 *)0x03006EE0)           /* Aria's player animation + 1 (soma_gfx.c, lane E's hook) */
#define SF_STR (*(volatile u8 *)0x03006EE2)              /* his STR raised now (souls.c, combat.c) */
#define SB ((volatile u8 *)0x03006000)                   /* soma.c struct SomaState */
#define SS_GROUNDED (SB[2])
#define SS_KNOCK (SB[3])
#define SS_MOVE (SB[0x23])
#define SS_RIDE (SB[0x26])
#define LAD_KIND (*(volatile u8 *)0x030061E0)
#define BAT_PHASE (*(volatile u8 *)0x03006380)
#define C_KIND (*(volatile u8 *)0x03006200)              /* combat.c struct Cmb +0: an attack state */
struct Sf {                 /* struct Cd +0x16 (0x03006C16) */
    u8 state;               /* +0 0 away, 1 kneeling, 2 praying, 5 the rise after (Aria's states) */
    u8 d;                   /* +1 Aria's +0xD */
    u16 c;                  /* +2 Aria's +0x32: frames prayed, to 300 */
    u8 prayed;              /* +4 Aria's +0x30 */
    u8 t;                   /* +5 frames since the press (to 255) */
    u8 stand;               /* +6 his standing up: 2 animation 10 on the next frame, 1 its end on the next */
    u8 starts;              /* +7 combat.c's G.starts when it was called */
};
#define SF (*(volatile struct Sf *)OWN)
#ifndef BLUES_MUT_SF_NORISE     /* the soma-souls-sf check's breakage: the prayer raises nothing */
#define SF_RISE(c) ((c) >> 1)                            /* Aria: STR + its +0x32 >> 1 each frame it lives */
#else
#define SF_RISE(c) 0
#endif

/* He may begin: on the ground, not hit, carried, on a ladder, a bat, crouched, sliding or attacking (Aria: flags & 0x82). */
static u32 sf_may(void)
{
    return SS_GROUNDED && !SS_KNOCK && !SS_RIDE && !LAD_KIND && !BAT_PHASE && !SS_MOVE && !C_KIND && !DK_ON;
}

/* Round 6's playtest batch (m8-soma-souls.md 51.3; the lead: "Sky Fish didn't have a visible graphic when used"): its
 * own picture, Aria's (measured, blue_soul.py 21, build/soma-combat/blue-21S/): at his whole pixel and feet, mirrored
 * with him, its animation 1 while he kneels from the frame after the call (frames 1-4), animation 0 while he prays
 * (frame 0, the light, four 64 x 32 parts, for 49 frames, then frame 7 for 25; looped), none in the rise. */
static u32 sf_obj(u32 i, struct CdObj *o)
{
    if (i || (SF.state != 1 && SF.state != 2))
        return 0;                                       /* (drawn from the call's state: Aria draws the frame before's) */
    o->x = 0;
    o->y = 0;
    o->fl = (u8)(CD_REL | ((DIR & KEY_RIGHT) ? 0 : CD_MIRROR));
    o->frame = (u8)(SF.state == 1 ? cd_anim_frame(soma_a_sf_sprite, 1, SF.t)
                                  : cd_anim_frame(soma_a_sf_sprite, 0, SF.c % SF_LOOP));
    return 1;
}

/* The prayer ends (Aria's state 4, then 5 on the same frame): the rise if he prayed. Knelt, he stands up: the frame
 * after, Aria's animation 10 shown and his control back from the next (measured, L: 10 on frame 51, a walk on 52). */
static void sf_end(u32 after)
{
    if (CD.kind == CD_SKYFISH)
        cd_end();                                       /* Aria: no picture of its own in the rise (measured) */
    SF.state = 5;
    SF.d = (u8)(SF.prayed ? after : 0);
    SF_STR = (u8)SF_RISE(SF.c);
    if (SS_KNOCK || (!SF.prayed && SF.t < 2) || DK_ON != DK_POSE) {
        SF.stand = 0;                                   /* a hit (his knockback's own pose) or not yet knelt */
        if (DK_ON == DK_POSE)
            DK_ON = 0;
        SOUL_POSE = 0;
    } else {
        SF.stand = 2;
    }
}

/* Each frame Sky Fish is worn, first: the stand-up's two frames. */
static void sf_stand(void)
{
    if (SF.stand == 2) {
        SF.stand = 1;
        SOUL_POSE = AN_STAND_UP + 1;                    /* drawn this frame; his control from the next */
        if (DK_ON == DK_POSE)
            DK_ON = 0;
    } else if (SF.stand == 1) {
        SF.stand = 0;
        if (SOUL_POSE == AN_STAND_UP + 1)
            SOUL_POSE = 0;                              /* soma_gfx.c plays the rest of it as its own one-shot */
    }
}

static u32 sky_fish_step(u32 on)
{
    if (SF.stand)
        sf_stand();
    if (SF.state == 5) {
        if (!SF.d) {
            SF.state = 0;                               /* deleted: the rise is over */
            SF_STR = 0;
            return 0;
        }
        SF.d--;
        SF_STR = (u8)SF_RISE(SF.c);
        return 0;                                       /* (R does nothing until the rise is over: ASSUMED) */
    }
    if (on == 1 && !SF.state) {
        if (!sf_may())
            return 0;                                   /* Aria: deleted at its call (no MP taken: its state 0) */
        SF.state = 1;
        SF.d = SF_KNEEL;
        SF.c = 0;
        SF.prayed = 0;
        SF.t = 0;
        SF.stand = 0;
        SF.starts = G_STARTS;
        SS_VX = 0;
        DK_ON = DK_POSE;
        SOUL_POSE = AN_SOUL_USE + 1;
        song(SF_SONG);
        SF_STR = 0;
#ifndef BLUES_MUT_SF_NOPIC      /* the soma-souls-sf check's breakage: its picture not drawn, as before */
        cd_begin(CD_SKYFISH);                           /* round 6's playtest batch (51.3): its light */
#endif
        return 1;
    }
    if (!SF.state)
        return 0;
    if (SF.t < 255)
        SF.t++;
#ifndef BLUES_MUT_SF_NOLOCK     /* the soma-souls-sf check's breakage: a hit does not end it */
    if (on != 1 || SS_KNOCK || DK_ON != DK_POSE) {
#else
    if (on != 1) {
#endif
        sf_end(SF_AFTER);
        return 0;
    }
    SS_VX = 0;
    if (SF.state == 1) {
        if (!SF.d) {
            SF.state = 2;                               /* he prays */
            SF.prayed = 1;
            song(SF_PRAY_SONG);
            SOUL_POSE = AN_PRAY + 1;
        } else {
            SF.d--;
            SOUL_POSE = SF.t < 2 ? AN_SOUL_USE + 1 : AN_KNEEL + 1;
        }
    } else {
        if (SF.c % SF_EVERY == 0)
            song(SF_EVERY_SONG);
        if (SF.c >= SF_MAX) {
            sf_end(SF_AFTER + 1);                       /* Aria: state 4 now (no MP), 5 with its 240 on the next */
            return 0;
        }
        SF.c++;
    }
    SF_STR = (u8)SF_RISE(SF.c);
    return 1;
}

/* ---- Devil, Manticore and Curly (blue souls 18-20; m8-soma-souls.md 29, 50.4): his body as the demon, its rush ----
 * Aria (Skill_Devil_Manticore_Curly_Use 0x0802EFB0, its table 0x080E1A74, and his player state 9 at 0x0801A9A4, read;
 * measured with tools/spikes/soma-souls/blue_soul.py 18|19|20 --plan "R:90,none:40" --tag E, the castle's 00-00
 * facing left, build/soma-combat/blue-18E/, 19E/, 20E/): one routine, the variant by the soul; held (record +5 = 1),
 * +4 = 30 (1 MP every 2 frames); it ends at once while his flags & 0x81A2 (in the air, busy). He becomes the demon (his
 * state 9): his animation 25 on the press frame, then 32 for 46 frames and the variant's second (33 / 43 / 76) for 12,
 * still; on frame 59 the rush (34 / 42 / 75): its box (-24, -64, 48, 68) about him, a guardian's hit, wait 15
 * (sub_08042A54(2, 0xF)), the variant's base (60 / 70 / 50) and elements (Slash / none / Slash), its song (0x1B1 /
 * 0x1B2 / 0x1B0; 0x19F when sub_080213F4 says so, not read); from frame 60 his speed + 1/16 px a frame toward his
 * facing, to 6 px (state 9's step 3: +0x48 + 0x1000 to 0x60000), a solid block at his head (55 px up, or 50 up 8 px
 * either side) ends it. Let go (or MP gone): the box gone at once; the frame after, the return (35 / 44 / 77) for 13
 * frames, his speed + 1/16 once more then 3/8 px less a frame to rest (measured: 1.9375, 2.0, 1.625 ... 0.125, 0);
 * his state 0 on the 13th, his animation 0 on the 14th. The three runs are the same but for these figures.
 * On the station: the same through his pose (struct Dk +4 = DK_POSE, SOUL_POSE for soma_gfx.c), his speed (S.vx:
 * soma.c's move and walls), its box through combat.c sc_blue_box (the variant's base, a sprite once every 16 frames;
 * lane R's BLUE_EL elements). Not built: the head's block test (his walls stop him), the afterimages and sparks (his
 * body drawn again: OBJ room), the screen's flash (sub_0803D18C), the alternative song 0x19F; a let-go before the
 * rush returns at once (not measured: ASSUMED). */
#define SOUL_DEVIL 18
#define DV_RUSH_AT 59
#define DV_SECOND_AT 47
#define DV_ACC 64                                        /* 1/16 px a frame, soma.c's 1/1024 px */
#define DV_MAX (6 * 1024)
#define DV_DEC 384                                       /* 3/8 px */
#define DV_BACK 13
#define DV_COOL 16
#define DV_W 24
#define DV_TOP 64
#define DV_BOT 4
static const u8 DV_ANIM[3][4] = {{32, 33, 34, 35}, {32, 43, 42, 44}, {32, 76, 75, 77}};   /* Devil, Manticore, Curly */
static const u8 DV_BASE[3] = {60, 70, 50};
static const u16 DV_SONG[3] = {0x1B1, 0x1B2, 0x1B0};
struct Dv {                 /* struct Cd +0x16 (0x03006C16) */
    u8 state;               /* +0 0 away, 1 becoming the demon, 2 the rush, 3 the return */
    u8 t;                   /* +1 frames since the press (to 255) */
    u8 back;                /* +2 frames of the return left */
    u8 right;               /* +3 his facing at the press */
    s16 spd;                /* +4 his speed (1/1024 px a frame) */
    u8 v;                   /* +6 the variant: 0 Devil, 1 Manticore, 2 Curly */
    u8 hits;                /* +7 its box's frames that hurt (diagnostic) */
};
#define DV (*(volatile struct Dv *)OWN)

static u32 devil_step(u32 blue, u32 on)
{
    u32 v = blue - SOUL_DEVIL;
    /* (DV.spd is his speed on the next frame: soma.c moves him by the S.vx set on the frame before, measured) */
    if (DV.state == 3) {                                /* the return: Aria's state 9 step 4 */
        DV.spd = (s16)(DV.spd > DV_DEC ? DV.spd - DV_DEC : 0);
        SS_VX = DV.right ? DV.spd : -DV.spd;
        if (!DV.back) {
            DV.state = 0;
            SOUL_POSE = 0;                              /* (its 13th frame gave his control back) */
            SS_VX = 0;
            return 0;
        }
        SOUL_POSE = (u8)(DV_ANIM[DV.v][3] + 1);
        if (--DV.back == 0 && DK_ON == DK_POSE)
            DK_ON = 0;                                  /* Aria: his state 0 on its 13th frame */
        return 0;
    }
    if (on == 1 && !DV.state) {
        if (!sf_may())
            return 0;                                   /* Aria: deleted at once (his flags & 0x81A2) */
        DV.state = 1;
        DV.t = 0;
        DV.v = (u8)v;
        DV.spd = 0;
        DV.hits = 0;
        DV.right = (DIR & KEY_RIGHT) != 0;
        SS_VX = 0;
        DK_ON = DK_POSE;
        SOUL_POSE = AN_SOUL_USE + 1;
        return 1;
    }
    if (!DV.state)
        return 0;
    if (DV.t < 255)
        DV.t++;
    if (on != 1 || SS_KNOCK || DK_ON != DK_POSE || !SS_GROUNDED) {
        if (SS_KNOCK || DK_ON != DK_POSE) {
            DV.state = 0;                               /* a hit: his knockback's own pose */
            SOUL_POSE = 0;
            if (DK_ON == DK_POSE)
                DK_ON = 0;
            return 0;
        }
        DV.state = 3;                                   /* let go: the box gone now, the return from the next frame */
        DV.back = DV_BACK;
        if (DV.t > DV_RUSH_AT)
            DV.spd = (s16)(DV.spd + DV_ACC > DV_MAX ? DV_MAX : DV.spd + DV_ACC);   /* its last step (Aria: 2.0) */
        SS_VX = DV.right ? DV.spd : -DV.spd;
        return 0;
    }
    if (DV.t < DV_SECOND_AT) {
        SOUL_POSE = (u8)(DV.t < 1 ? AN_SOUL_USE + 1 : DV_ANIM[DV.v][0] + 1);
        SS_VX = 0;
        return 1;
    }
    if (DV.t < DV_RUSH_AT) {
        SOUL_POSE = (u8)(DV_ANIM[DV.v][1] + 1);
        SS_VX = 0;
        return 1;
    }
    if (DV.t == DV_RUSH_AT) {
        DV.state = 2;                                   /* the rush */
        SOUL_POSE = (u8)(DV_ANIM[DV.v][2] + 1);
        song(DV_SONG[DV.v]);
    }
#ifndef BLUES_MUT_DV_STILL      /* the soma-souls-dv check's breakage: the demon does not rush */
    DV.spd = (s16)(DV.spd + DV_ACC > DV_MAX ? DV_MAX : DV.spd + DV_ACC);    /* + 1/16 px a frame from frame 60 */
#endif
    SS_VX = DV.right ? DV.spd : -DV.spd;
#ifndef BLUES_MUT_DV_HARMLESS   /* the soma-souls-dv check's breakage: its box hurts nothing */
    {
        s32 x = S_X >> 10, y = S_Y >> 10;
        u32 h0 = BAL_HITS;
        sc_blue_box((x - DV_W) << 2, (x + DV_W) << 2, (y - DV_TOP) << 2, (y + DV_BOT) << 2, DV_BASE[DV.v], DV_COOL);
        if (BAL_HITS != h0)
            DV.hits++;
    }
#endif
    return 1;
}

/* ---- Alura Une's flower (blue soul 17; souls.c heals; m8-soma-souls.md 17, 51.3) ----
 * The lead: "Alura Une didn't have a visible graphic when used". Aria (SkillAluraUneUse 0x0802E960, read: sheet
 * 0x081DE154, colours 0x0820B574, sprite 0x082368A8, animation 0, an OAM matrix of its own; measured, blue_soul.py 17
 * --hp 100 --plan "R:70,none:20" --gfx 20,40 --tag F, the castle's 00-00 facing left, build/soma-combat/blue-17F/):
 * while held (and his HP under its maximum: souls.c) the flower, frame 0 (two 64 x 32 parts, a 64 x 64 flower), at
 * 15.75 px behind him (+ facing left) and 26 px up, mirrored with him, drawn affine from the frame after the press (the
 * press frame's state: Aria draws an entity's state of the frame before, as the drawer does); its
 * scale +0x28 0x1000 on the press frame and 0x1000 more a frame to 0x10000 (16 frames); let go, gone the next frame.
 * On the station: drawn by the drawer at his whole pixel + 16 behind and 26 up, affine with OAM matrix 25 at the
 * drawer's scale (the same steps; Aria's matrices while it grows differ by a frame in x, not copied). */
#define AU_T (*(volatile u8 *)0x03006EE5)                /* frames since the flower came out */
#define AU_STARTS (*(volatile u8 *)0x03006EE6)           /* combat.c's G.starts then */
#define GD_ON (*(volatile u8 *)0x030061C4)               /* combat.c struct Guard +0, +1 */
#define GD_BLUE (*(volatile u8 *)0x030061C5)
#define SOUL_ALURA_UNE 17

/* souls.c souls_held_step, each frame Alura Une is held and heals. */
void blues_au_frame(void)
{
    u32 sc;
#ifdef BLUES_MUT_AU_NOPIC       /* the soma-souls-sf check's breakage: no flower, as before */
    return;
#endif
    if (CD.kind != CD_ALURA || AU_STARTS != G_STARTS) {
        cd_begin(CD_ALURA);
        AU_T = 0;
        AU_STARTS = G_STARTS;
    } else if (AU_T < 255) {
        AU_T++;
    }
    sc = (AU_T + 1u) * 0x100;
    cd_scale(sc > 0x1000 ? 0x1000 : sc, sc > 0x1000 ? 0x1000 : sc, 1);
}

static u32 au_obj(u32 i, struct CdObj *o)
{
    u32 right = (DIR & KEY_RIGHT) != 0;
    if (i)
        return 0;
    if (GD_ON != 1 || GD_BLUE != SOUL_ALURA_UNE) {
        cd_end();                                       /* let go (or his HP full): gone */
        return 0;
    }
    o->x = (s16)(right ? -16 : 16);
    o->y = -26;
    o->fl = (u8)(CD_REL | (right ? 0 : CD_MIRROR));
    o->frame = 0;
    return 1;
}

/* combat.c guard_step: the blue soul he wears is one of these (BLUES_BUILT). on is G.on: 1 out, 2 going, 0 away. The
 * toggled souls (record +5 bit 1): R calls (MP left) and R again sends away; the held: out while R is held, he has MP
 * and the soul's own test passes. 1 MP every 60 / +4 frames out, from the frame it comes out (Aria's upkeep,
 * sub_0802DF2C); at 0 MP a toggled soul goes (2) and a held one ends (0). Returns G.on. */
u32 blues_step(u32 blue, u32 on)
{
    u32 toggled = soma_am_blue_souls[blue * 12 + 5] & 2;
#ifdef BLUES_MUT_NONE           /* the companions' checks' breakage: the companions not built (R calls nothing) */
    return 0;
#endif
    if (SK_STATE)
        souls_sk_off();                                 /* the knight was out when another soul was put on */
    if (toggled) {
        if (sa_gChangedInput & KEY_R) {
            if (!on && !*(volatile u8 *)OWN && S_MP > 0) {
                on = 1;
                G_STARTS++;
                CD.drain = 0;
            } else if (on == 1) {
                on = 2;
            }
        }
    } else if (!(sa_gButtonInput & KEY_R) || S_MP == 0
               || (blue == SOUL_BONE_PILLAR && souls_held_off(SOUL_FINAL_GUARD))) {
        on = 0;
    } else if (!on) {
        on = 1;
        G_STARTS++;
        CD.drain = blue == 21 ? 0xFF : 0;              /* round 6: Sky Fish's first MP on the frame after the press */
        if (blue - SOUL_DEVIL < 3u && DV.state == 3)
            on = 0;                                     /* round 6: the demon's return runs out first */
    }
    if (on == 1 && ++CD.drain >= blue_drain(blue)) {
        CD.drain = 0;
        if (S_MP <= 1) {
            S_MP = 0;
            on = toggled ? 2 : 0;
        } else {
            S_MP--;
        }
    }
    if (blue == SOUL_WITCH)
        return witch_step(on);
    if (blue == SOUL_BONE_PILLAR)
        return bone_pillar_step(on);
    if (blue == SOUL_CAGNAZZO)
        return cagnazzo_step(on);
    if (blue == SOUL_BIG_GOLEM)
        return big_golem_step(on);
    if (blue == SOUL_CREAKING_SKULL)
        return creaking_skull_step(on);
    if (blue == SOUL_PERSEPHONE)
        return persephone_step(on);
    if (blue == SOUL_IMP)
        return imp_step(on);
    if (blue == SOUL_ALASTOR)
        return alastor_step(on);
    if (blue == SOUL_DEATH)
        return death_step(on);
    if (blue == SOUL_SKY_FISH)
        return sky_fish_step(on);
    if (blue - SOUL_DEVIL < 3u)
        return devil_step(blue, on);
    return 0;
}

/* combat.c guard_step: another blue soul (not one of these) is worn: whatever companion was out goes at once. */
void blues_off(void)
{
    if (CD.kind == CD_BONE_PILLAR)
        bp_off();
    if (DK_ON == DK_POSE) {
        DK_ON = 0;                                      /* round 6: Sky Fish's pose (another soul worn) */
        SOUL_POSE = 0;
    }
    SF_STR = 0;
    *(volatile u8 *)OWN = 0;
    WI.bolt = 0;
    if (CD.kind != CD_KNIGHT)
        cd_end();
}

/* ==== Round 5 (m8-soma-souls.md 26): the songs of lane O2's held blue souls (the lead, 2026-11-20: "Souls don't make
 * sounds like they are supposed to") ====
 * Aria (read, each soul's Skill...Use): Final Guard plays 0x1A7 as it comes out (SkillFinalGuardUse 0x0802FC5C), Medusa
 * Head 0x8C (SkillMedusaHeadUse 0x08030CC8, its state 0), Great Armor 0x94 on every 32nd frame of its count and, by
 * Aria's random, half the time on the 16th between (SkillGreatArmorUse 0x08031948: +0xD counted up each frame, & 0x1F
 * == 0, else & 0xF == 0 and a random bit), Alura Une 0x140 at each heal (built by lane O2) and, after a heal that leaves
 * his HP at its maximum, 0x1AC when Aria's random & 0x3F is 7 or less (one time in eight; SkillAluraUneUse 0x0802E960).
 * The flag yellows (Succubus, Dead Warrior, Flesh Golem, Erinys, Peeping Eye) play none of their own: Succubus's heal is
 * sub_08021FEC (the recovery mark, no song), Peeping Eye's sparkle sub_08045CEC; Dead Warrior's throw is the red soul's.
 * The station's random for the two random songs: Fusion's frame counter mixed as the LEVEL UP sign seeds its own
 * (ASSUMED equivalent in rate, not in sequence). State: IWRAM 0x03006E00-0x03006E01 (the coordinating session's second
 * range for this lane, r5-ram.md; m3-heroes.md 6): +0 combat.c's G.starts when Great Armor's count began, +1 its count. */
#define HS ((volatile u8 *)0x03006E00)
#define SOUL_MEDUSA_HEAD 15
#define SOUL_GREAT_ARMOR 8
extern volatile u8 sa_gFrameCounter8Bit;

static u32 coin(u32 bits)
{
    return (u32)(sa_gFrameCounter8Bit * 0x6Bu + 0x35u) >> 2 & ((1u << bits) - 1);
}

/* combat.c guard_step, the frame a held soul comes out. */
void blues_held_begin(u32 blue)
{
    if (blue == SOUL_FINAL_GUARD)
        song(0x1A7);
    else if (blue == SOUL_MEDUSA_HEAD)
        song(0x8C);
}

/* souls.c souls_held_step, each frame Great Armor is held: Aria's count and its song. */
void blues_ga_frame(void)
{
    u32 n;
    if (HS[0] != G_STARTS) {
        HS[0] = G_STARTS;
        HS[1] = 0;
    }
    n = (u8)(HS[1] + 1);
    HS[1] = (u8)n;
    if (!(n & 0x1F))
        song(0x94);
    else if (!(n & 0xF) && coin(1))
        song(0x94);
}

/* souls.c souls_held_step: Alura Une's heal left his HP at its maximum. */
void blues_au_full(void)
{
    if (coin(3) == 0)
        song(0x1AC);
}
