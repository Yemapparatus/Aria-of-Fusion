/* TEST ONLY. Draws Samus in Aria from the Fusion half of the image (docs/design/port-samus-gfx.md, "Prototype").
 *
 * Runs once a frame from Aria's SoftResetCheck, which AgbMain calls right after the previous frame's VBlank work
 * (Aria's shadow OAM is already in OAM). Off unless the mailbox says so:
 *   IWRAM 0x03007FE0 [0] = 'S' (0x53) on; [1] pose: 0 standing, 1 running; [2] OBJ priority (0 = use 2, as Soma).
 *   State: [3] latched pose, [14] animation frame, [15] timer.
 *   Results: [4] OAM entries written, [5] first OAM index used, [6] VCOUNT at entry, [7] VCOUNT at exit,
 *            [8] animation frame, [9] facing left, [10..11] player screen x (s16), [12..13] y.
 * Per frame: picks Samus's animation entry (Fusion's SamusAnimData: top gfx, bottom gfx, OAM frame, timer) and the
 * arm cannon's (ArmCannonAnimData: offset, OAM frame) for "forward" aim and Soma's facing; copies the uncompressed
 * tile strips exactly as Fusion's TransferSamusGraphics does, but to Aria OBJ tile 0x380 (slots B and F: rows 28-31
 * of the 2D OBJ map) instead of tile 0; copies her default palette rows 0 and 1 to Aria OBJ rows 2 and 3; hides
 * Soma (player entity +0x58 |= 0x20); marks Aria's OBJ slot B in use in the slot table 0x02012FF0 if it is free; writes her OAM entries, as Fusion's SamusDraw builds them, into free OAM
 * entries counted down from 127, with tile + 0x380 and palette 0/1 -> 2/3. */

#define BOX ((volatile unsigned char *)0x03007FE0)
#define REG_VCOUNT (*(volatile unsigned short *)0x04000006)
#define OAM ((volatile unsigned short *)0x07000000)
#define OBJ_VRAM ((volatile unsigned char *)0x06010000)
#define OBJ_PAL ((volatile unsigned short *)0x05000200)

#define PLAYER 0x020004E4u
#define P_UPDATE (*(volatile unsigned *)(PLAYER + 0x00))
#define P_X (*(volatile short *)(PLAYER + 0x42))
#define P_Y (*(volatile short *)(PLAYER + 0x46))
#define P_FLAGS (*(volatile unsigned char *)(PLAYER + 0x58))

#define SLOT_B ((volatile unsigned char *)(0x02012FF0 + 0xB * 8))   /* Aria OBJ slot table entry B (8 bytes) */
#define TILE_BASE 0x380u       /* Aria OBJ slot B; slot F is 0x390 (table 0x080E2B04) */
#define PAL_ROW_0 2u            /* Aria OBJ palette rows for Samus rows 0 and 1 */
#define PAL_ROW_1 3u
#define ACD_FORWARD 1

struct SamusAnimData { const unsigned char *top, *bottom; const unsigned short *oam; unsigned char timer; };
struct ArmCannonAnimData { const short *offset; const unsigned short *oam; };

extern const struct SamusAnimData *const sg_anim_standing[][2], *const sg_anim_running[][2];
extern const struct ArmCannonAnimData *const sg_cannon_anim_standing[][2], *const sg_cannon_anim_running[][2];
extern const unsigned char *const sg_cannon_gfx_right_top[], *const sg_cannon_gfx_right_bottom[];
extern const unsigned char *const sg_cannon_gfx_left_top[], *const sg_cannon_gfx_left_bottom[];
extern const unsigned short sg_pal_row0[16], sg_pal_row1[16];

/* State in the mailbox (units have no .bss): [3] latched pose, [14] animation frame, [15] frame timer. */
#define s_pose BOX[3]
#define s_frame BOX[14]
#define s_timer BOX[15]

static void copy16(volatile unsigned char *dst, const unsigned char *src, unsigned n)
{
    volatile unsigned short *d = (volatile unsigned short *)dst;
    const unsigned short *s = (const unsigned short *)src;
    for (n /= 2; n; n--)
        *d++ = *s++;
}

/* Tiles: a Samus graphics block is two counts (tiles in the upper and lower strip) then the tiles, uncompressed. */
static void put_strips(const unsigned char *g, unsigned tile)
{
    unsigned n0 = g[0] * 32u, n1 = g[1] * 32u;
    copy16(OBJ_VRAM + (TILE_BASE + tile) * 32u, g + 2, n0);
    copy16(OBJ_VRAM + (TILE_BASE + tile + 32u) * 32u, g + 2 + n0, n1);
}

static int next_free(int i)
{
    for (; i >= 0; i--) {
        unsigned a0 = OAM[i * 4], a1 = OAM[i * 4 + 1];
        if ((a0 & 0x300) == 0x200 || (a1 & 0x1FF) == 0x1E0 || ((a0 & 0xFF) >= 160 && (a0 & 0xFF) < 192))
            return i;
    }
    return -1;
}

static int emit(const unsigned short *src, unsigned count, int slot, int x, int y, unsigned prio, unsigned char *n)
{
    for (; count; count--, src += 3) {
        unsigned a0 = src[0], a1 = src[1], a2 = src[2], pal;
        slot = next_free(slot);
        if (slot < 0)
            return -1;
        a0 = (a0 & 0xFF00) | ((a0 + y) & 0xFF);
        a1 = (a1 & 0xFE00) | ((a1 + x) & 0x1FF);
        pal = a2 >> 12;
        pal = pal == 0 ? PAL_ROW_0 : pal == 1 ? PAL_ROW_1 : pal;
        a2 = (pal << 12) | (prio << 10) | ((a2 + TILE_BASE) & 0x3FF);
        OAM[slot * 4] = (unsigned short)a0;
        OAM[slot * 4 + 1] = (unsigned short)a1;
        OAM[slot * 4 + 2] = (unsigned short)a2;
        BOX[5] = (unsigned char)slot;
        (*n)++;
        slot--;
    }
    return slot;
}

void sgfx_aria_step(void)
{
    const struct SamusAnimData *anim;
    const struct ArmCannonAnimData *can;
    unsigned dir, prio, i, flags;
    unsigned char n = 0;
    int slot, x, y;

    if (BOX[0] != 'S' || P_UPDATE == 0)
        return;
    BOX[6] = (unsigned char)REG_VCOUNT;
    if (BOX[1] != s_pose) {
        s_pose = BOX[1];
        s_frame = 0;
        s_timer = 0;
    }
    P_FLAGS |= 0x20;                                    /* Soma not drawn */
    if (SLOT_B[0] == 0) {                               /* claim slot B as Soma's F is held: in use, 1 slot */
        SLOT_B[0] = 1;
        SLOT_B[1] = 1;
        SLOT_B[2] = 1;
    }
    dir = (P_FLAGS & 0x40) ? 1 : 0;                     /* Fusion's tables: [acd][0 right, 1 left] */
    prio = BOX[2] ? BOX[2] & 3 : 2;           /* Soma's own OAM priority, measured in 03-23 */
    if (s_pose == 1) {
        anim = sg_anim_running[ACD_FORWARD][dir];
        can = sg_cannon_anim_running[ACD_FORWARD][dir];
    } else {
        anim = sg_anim_standing[ACD_FORWARD][dir];
        can = sg_cannon_anim_standing[ACD_FORWARD][dir];
    }
    if (anim[s_frame].timer == 0)
        s_frame = 0;
    if (++s_timer >= anim[s_frame].timer) {
        s_timer = 0;
        if (anim[++s_frame].timer == 0)
            s_frame = 0;
    }
    anim += s_frame;
    can += s_frame;

    /* Fusion's TransferSamusGraphics strips: body 0/32, legs 20/52, arm cannon 64/96, all + TILE_BASE. */
    put_strips(anim->top, 0);
    put_strips(anim->bottom, 20);
    copy16(OBJ_VRAM + (TILE_BASE + 64) * 32u, (dir ? sg_cannon_gfx_left_top : sg_cannon_gfx_right_top)[ACD_FORWARD], 0xC0);
    copy16(OBJ_VRAM + (TILE_BASE + 96) * 32u, (dir ? sg_cannon_gfx_left_bottom : sg_cannon_gfx_right_bottom)[ACD_FORWARD], 0xC0);
    for (i = 0; i < 16; i++) {
        OBJ_PAL[PAL_ROW_0 * 16 + i] = sg_pal_row0[i];
        OBJ_PAL[PAL_ROW_1 * 16 + i] = sg_pal_row1[i];
    }

    /* SamusDraw's order: arm cannon first if its frame says 0x2000, body, arm cannon after if 0x1000. */
    x = P_X;
    y = P_Y + 2;
    slot = 127;
    flags = can->oam[0];
    if ((flags & 0x2000) && slot >= 0)
        slot = emit(can->oam + 1, flags & 0xFF, slot, x, y, prio, &n);
    if (slot >= 0)
        slot = emit(anim->oam + 1, anim->oam[0], slot, x, y, prio, &n);
    if ((flags & 0x1000) && slot >= 0)
        slot = emit(can->oam + 1, flags & 0xFF, slot, x, y, prio, &n);

    BOX[4] = n;
    BOX[8] = s_frame;
    BOX[9] = (unsigned char)dir;
    BOX[10] = (unsigned char)x; BOX[11] = (unsigned char)(x >> 8);
    BOX[12] = (unsigned char)y; BOX[13] = (unsigned char)(y >> 8);
    BOX[7] = (unsigned char)REG_VCOUNT;
}
