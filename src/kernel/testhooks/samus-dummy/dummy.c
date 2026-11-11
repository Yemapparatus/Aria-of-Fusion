/* TEST ONLY. A third hero for Aria's player slot (docs/design/port-samus-slot0.md; architecture AD-13, spike SP-06).
 *
 * Aria's player-init routine (vanilla 0x0801487C) reads the hero byte 0x02013266 twice: update[hero] goes to
 * GetEntitySlot(0, 0, update) and create[hero](slot 0) follows. This unit repoints both table literals to the
 * three-entry tables below, so hero byte 2 selects the dummy. Entries 0 and 1 go through Aria's own tables at run time
 * (entry 0 is the Aria unit's arrival wrapper in a combined image).
 *
 * The dummy: Soma's create sets up every default field of slot 0 (sprite, hitbox, the second routine at +4, flags),
 * then the dummy's update owns movement. Position in Aria's own fields: +0x40/+0x44 screen x/y (16.16), which the
 * camera, doors, enemies and the scroll pass read and adjust; velocity in +0x48/+0x4C (16.16), where Soma keeps it and
 * where enemy knockback writes. The d-pad moves it at 2 px a frame, UP jumps; floors and walls come from Aria's own
 * tile-attribute routine (cvaos sub_08001A00, bit 1 = solid). Each frame it also does what Soma's update does for the
 * rest of the engine: scroll the camera, run the animation step and publish the hurtbox enemies test (IWRAM
 * 0x03001A50). HP stays Aria's (0x0201327A); enemy hits lower it through engine code (measured).
 *
 * Trigger for a test: a fresh game creates the player with hero byte 0; if the test wrote SD_MAILBOX_MAGIC to
 * SD_MAILBOX first, create entry 0 sets the hero byte to 2 and creates the dummy instead (the mailbox is cleared). */
typedef unsigned char u8;
typedef unsigned short u16;
typedef signed short s16;
typedef int s32;
typedef unsigned u32;

typedef void (*entity_fn)(u8 *e);

extern entity_fn const sd_create_orig[2];
extern void sd_soma_update(u8 *e);
extern void sd_julius_update(u8 *e);
extern u8 sd_tile_attr(s32 x, s32 y);
extern s16 sd_room_x(u8 *e);
extern s16 sd_room_y(u8 *e);
extern void sd_bg_scroll(s32 bg, s32 dx, s32 dy);
extern void sd_entities_scroll(s32 bg);
extern void sd_room_stream(void);
extern void sd_animate(u8 *e);
extern void sd_player_hurtbox(void);
extern volatile u8 sd_hero;
extern volatile u16 sd_keys_held;

#define SD_MAILBOX (*(volatile u32 *)0x0203F810)
#define SD_MAILBOX_MAGIC 0x53414D44u /* "DMAS" */
#define SD_STATS ((volatile u32 *)0x0203F814) /* [0] dummy updates run, [1] dummy creates */

#define KEY_RIGHT 0x10
#define KEY_LEFT 0x20
#define KEY_UP 0x40

#define F32(e, o) (*(volatile s32 *)((e) + (o)))
#define HALF 6   /* half width of the box, pixels */
#define HEIGHT 28

static void create0(u8 *e);
static void create1(u8 *e);
static void dummy_create(u8 *e);
void sd_dummy_update(u8 *e);

entity_fn const sd_create_table[3] = {create0, create1, dummy_create};
entity_fn const sd_update_table[3] = {sd_soma_update, sd_julius_update, sd_dummy_update};

static void create0(u8 *e)
{
    if (SD_MAILBOX == SD_MAILBOX_MAGIC) {
        SD_MAILBOX = 0;
        sd_hero = 2;
        *(entity_fn *)e = (entity_fn)sd_dummy_update;
        dummy_create(e);
        return;
    }
    sd_create_orig[0](e);
}

static void create1(u8 *e)
{
    sd_create_orig[1](e);
}

static void dummy_create(u8 *e)
{
    entity_fn upd = *(entity_fn *)e;
    sd_create_orig[0](e); /* Soma's defaults for every field Aria's other code reads */
    *(entity_fn *)e = upd;
    F32(e, 0x48) = 0;
    F32(e, 0x4C) = 0;
    SD_STATS[1]++;
}

/* Solid pixel: the tile collision attribute (cvaos sub_08001A00) has bit 1 set (as sub_08001C1C tests it); 0xFF and
 * the slope forms (bits 6-7) also have it. Measured at the first room's floor: 0 above, 3 inside. */
static int solid(s32 x, s32 y)
{
    return (sd_tile_attr(x, y) & 2) != 0;
}

/* Feet: slot 0's y is FEET pixels above the first solid row under a standing Soma (measured: y 701 room, floor 704). */
#define FEET 3

static int solid_col(s32 x, s32 y)
{
    return solid(x, y + FEET - 4) || solid(x, y + FEET - HEIGHT / 2) || solid(x, y + FEET - HEIGHT);
}

void sd_dummy_update(u8 *e)
{
    u16 k = sd_keys_held;
    s32 sx = F32(e, 0x40) >> 16, sy = F32(e, 0x44) >> 16;
    s32 rx = sd_room_x(e), ry = sd_room_y(e);
    s32 vx = (k & KEY_RIGHT) ? 2 : (k & KEY_LEFT) ? -2 : 0;
    s32 vy = F32(e, 0x4C);
    s32 n;

    SD_STATS[0]++;
    SD_STATS[2] = rx | (ry << 16);
    /* embedded in a floor (slope, landing): step up at most 8 px */
    for (n = 0; n < 8 && solid(rx, ry + FEET - 1); ++n) {
        --ry, --sy;
    }
    for (n = vx < 0 ? -vx : vx; n > 0; --n) {
        s32 step = vx > 0 ? 1 : -1;
        s32 cx = rx + step * (HALF + 1), up = 0;
        if (solid_col(cx, ry)) { /* a step or stair of at most 15 px: climb it, as Soma walks up stairs */
            while (up < 16 && solid(cx, ry + FEET - 1 - up)) ++up;
            if (up >= 16 || solid_col(cx, ry - up)) {
                vx = 0;
                break;
            }
            ry -= up, sy -= up;
        }
        rx += step, sx += step;
    }
    if (solid(rx, ry + FEET)) {
        vy = (k & KEY_UP) ? -(5 << 16) : 0;
    } else {
        vy += 0x4000;
        if (vy > (4 << 16)) vy = 4 << 16;
    }
    for (n = (vy < 0 ? -vy : vy) >> 16; n > 0; --n) {
        if (vy > 0 ? solid(rx, ry + FEET) : solid(rx, ry + FEET - HEIGHT - 1)) {
            vy = 0;
            break;
        }
        ry += vy > 0 ? 1 : -1;
        sy += vy > 0 ? 1 : -1;
    }
    F32(e, 0x40) = sx << 16;
    F32(e, 0x44) = sy << 16;
    F32(e, 0x48) = vx << 16;
    F32(e, 0x4C) = vy;
    /* Camera: Aria's camera does not follow slot 0 by itself; Soma's update scrolls it (sub_0800ED24's three calls).
     * Keep the box at screen (120, 112) as far as the room allows; the scroll pass then moves slot 0 back. */
    sd_bg_scroll(1, (sx - 120) << 16, (sy - 112) << 16);
    sd_entities_scroll(1);
    sd_room_stream();
    /* Aria's per-frame animation step (Soma calls it): the sprite frame carries the hurtbox enemies test. */
    sd_animate(e);
    /* The hurtbox the enemies' hit test reads (IWRAM 0x03001A50), from slot 0's position and its +0x73 box index. */
    sd_player_hurtbox();
}
