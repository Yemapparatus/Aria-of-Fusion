/* The Samus playtest mode's pickups (docs/design/m7-samus-pickups.md; the lead's request of 2026-11-15, "I'd like all
 * of the Aria pickups to be replaced with Fusion pickups, with upgrades distributed roughly according to the logical
 * progression of vanilla Aria", and the placement table they approved, m7-samus-mode.md section 4).
 *
 * Built only into the mode's image: build_combined.py --samus-pickups SEED defines SM_PICKUPS and adds the generated
 * table (tools/samus_pickups.py); without it this file compiles to nothing and the two patches that reach it are left
 * out (patches.json "define"), so every other image is byte for byte what it was.
 *
 * While she is the hero, every room pickup the table names is a Fusion item:
 *   - made instead of Aria's: Aria's room-entity create (cvaos sub_0800F1FC, case 4) tests the pickup's collected
 *     flag (bit +0x30 of EWRAM 0x02000360) and calls sub_08044054(x, y, kind, value, 1); the gate on that routine
 *     (pickups_hook.s) asks sm_pk_create, which makes an entity of ours in Aria's pickup pool (slots 0x49-0xCF, the
 *     range Aria's own call names). The caller then writes the flag's index into it, as into Aria's own;
 *   - for a soul canister, she breaks it as before (candles.c sm_canister_hit) and the Fusion item is what comes out
 *     of it instead of the soul (sm_pk_from_canister). Reading: the item appears where the canister stood and she
 *     takes it by touching it, as every other Fusion item here; it is not flown into her as Aria flies a soul to Soma;
 *   - drawn as that Fusion item: MARS's own item graphics (@TankTiles of the MARS base in the image's Fusion half,
 *     4 frames of 2 x 2 tiles, stepped every 5 frames as MARS's UpdateTankAnimation steps them), written into a cell
 *     of Aria's own item-icon cache (cvaos unk_115C8/unk_115D8: 8 cells, OBJ tiles 0x1C0 and 0x1E0 of the player's
 *     slot 0 descriptor, uploaded by Aria's sub_08012210), the way Aria's sub_0801232C puts an item's icon there, and
 *     drawn by Aria's own sprite routine with the cell's frame (sub_080124F4), so no OBJ tile is taken that Aria's
 *     own pickups would not have used. Its colours are MARS's (palette 0, Fusion's common BG row 0, or palette 1, its
 *     AltTankPal, as MARS's TankPalettes says) in the nearest colours of one of her own OBJ rows (below);
 *   - collected on touch by Aria's own contact rule: the entity is set up as Aria's sub_08044054 sets up an item
 *     (contact type 0xB, a 16 x 16 box at -8, -8), with this file's handler in place of sub_080441F8, and its update
 *     asks Aria's contact test (sub_080421AC) first, as Aria's item update sub_08043DD0 does; it then falls to the
 *     floor as Aria's does;
 *   - collecting gives her the item by MARS's own figures (life.c sm_life_pickup; ObtainUpgrade in
 *     ref/mars-fusion-asm/src/nonlinear/common.s): a tank adds the seed's TankIncrements (read through MARS's
 *     TankIncrementsPointer at run time: 5 missiles, 100 energy, 2 power bombs in this seed, VERIFIED 2026-11-15); an
 *     upgrade sets its bit in gEquipment and in MARS's PermanentUpgrades, and Missiles and Power Bombs also add the
 *     seed's data increments (10 and 10);
 *   - Fusion's own sound: the item jingle (0x10) for an upgrade and the message pop-up (0x14) for a tank, the two
 *     Fusion's message banner plays (mf sprites_AI/message_banner.c MessageBannerPopUp; MARS's DetermineJingle in
 *     messages.s keeps the split), through her sound bridge (sound.c). For the jingle Aria's music is paused, as
 *     Fusion pauses its own (mf unk_38a8), and continued when the jingle is over;
 *   - a box naming the item: Aria's own item box (sub_0800EF98), with a text id of ours that the text gate answers;
 *   - Aria's collected flag is set, as sub_080441F8 sets it, so the item never comes back.
 * Anything not in the table (and every pickup while Soma is the hero) is Aria's own, unchanged: when one of ours finds
 * it is not hers to be (Soma is the player, or its flag is not in the table) it hands itself back by calling Aria's
 * own create (the gate lets that call through) and removes itself.
 *
 * RAM: EWRAM 0x0203DCC0-0x0203DCFF (given to this stream, m7-samus-mode.md 6; docs/design/m3-heroes.md 6):
 *   +0x00 u8 test switches (checks only; zero in play): bit0 every pickup stays Aria's (the yardstick), bit1 no item
 *         box, bit2 no sound
 *   +0x01 u8 1 while the hand-back calls Aria's own create
 *   +0x02 u8 the jingle: 1 asked for (Aria's music paused), 2 heard playing; 0 again once Aria's music goes on
 *   +0x03 u8 the animation frame now (0-3)
 *   +0x04 u16 room pickups made Fusion items   +0x06 u16 handed back to Aria   +0x08 u16 collected
 *   +0x0A u16 the flag index of the last one collected   +0x0C u8 the last item given (MARS's upgrade id)
 *   +0x0D u8 the cache cell last taken   +0x0E u16 canisters whose Fusion item came out
 *   +0x10 u32 the frame of the last per-frame pass   +0x14 u32 the frame of the last tile upload
 *   +0x18 u16 uploads requested   +0x1A u8 cells refused (the cache full)   +0x1B u8 music continued after a jingle
 *   +0x1C u16 the last box's text id   +0x1E u16 jingles started   +0x20 u16 pop-ups started
 *   +0x22 u8 frames the asked-for jingle has not been heard (it is given up after 8: refused or lost)
 *   +0x23 u8 SM_PK_OWN_ROW only: the palette that row holds this frame (0 or 1)
 *   +0x24 u8 canister souls let out with their item (the seed's "soul", 2026-11-16)
 *   +0x25-+0x27 unused
 *   m14, the one item pool (--one-pool only; R1 lane F, granted 0x0203DCE8-0x0203DCFF; m14-foreign-items.md):
 *   +0x28 u8 1 once her part of the foreign record was looked at in this boot (sm_pk_drain)
 *   +0x29 u8 items of hers Soma took here (into the foreign record)   +0x2A u8 Metroids taken here (either hero)
 *   +0x2B u8 the last upgrade id taken for the foreign record   +0x2C u8 her drains that gave her something
 *   +0x2D u8 foreign-record writes; bit 7 the kernel's result of the last   +0x2E u16 the last box's text id
 *   +0x30 u8 frames with an item of ours drawn for Soma in her rows (rows 2 and 3 filled; to 255)
 *   +0x31-+0x3F unused
 * Zero at every boot of Aria (its start-up clears EWRAM).
 * Entity fields of ours: +0x0A state (bit 0 set up, bit 7 it came out of a canister), +0x0C the frame its tiles show
 * (SM_PK_OWN_ROW: bit 7, drawn for a row holding palette 1);
 * +0x10 is the cache cell (Aria's sub_080124F4 keeps it there), +0x30 the flag, +0x32 and +0x36 the value and kind
 * Aria's create was given. Not +0x0E and +0x0F: Aria's sprite draw (cvaos sub_0803AC40, read 2026-11-15) takes +0x0F
 * as a blink period and +0x0E as its counter, so a non-zero +0x0F draws the sprite one frame in +0x0F + 1 (measured:
 * the first canister item, marked there, was drawn every other frame).
 * No ROM bytes: addresses, offsets and counts only. Addresses are vanilla. */
#ifdef SM_PICKUPS
typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
typedef signed short s16;
typedef int s32;
typedef void (*entity_fn)(u8 *e);

/* Colours. The lead's session's decision (2026-11-15): "row 14 stays with freezing ... the items get no row of their
 * own: draw them with her common-sheet rows 2 and 3". So each item is drawn in Aria's OBJ row 2 or 3, which weapons.c
 * sw_palettes fills with Fusion's common OBJ rows 3 and 4 every frame she is drawn, through a map of its 16 colour
 * indices to the nearest colours of whichever of the two fits it best (sm_pk_rows, sm_pk_luts: chosen at build time by
 * tools/samus_pickups.py from MARS's palettes in the image, never copied). The largest error of each item is recorded
 * in m7-samus-pickups.md 3. The choice is a define, to revisit it: SM_PK_OWN_ROW (a row number) draws the items in a
 * row of their own with MARS's own palettes instead (palette 1 only in the rooms of its four items while they are
 * there, an item of the other palette in that row's nearest colours); not defined, the baseline above. */

#define PK             0x0203DCC0u
#define PK8(o)         (*(volatile u8 *)(PK + (o)))
#define PK16(o)        (*(volatile u16 *)(PK + (o)))
#define PK32(o)        (*(volatile u32 *)(PK + (o)))
#define PLAYER         ((u8 *)0x020004E4u)
#define VIS8(o)        (*(volatile u8 *)(0x0203F400u + 0x1C0 + (o)))
#define FRAME          (*(volatile u32 *)0x02000000u)    /* gEwramData->frameCounter */
#define FLAGS          ((volatile u32 *)0x02000360u)     /* the collected flags (cvaos unk_360) */
#define ROOM_NOW       (*(volatile u16 *)0x0200009Eu)     /* Aria's current sector (low byte) and room */
#define ICON_IDS       ((volatile u8 *)0x020115C8u)      /* cvaos unk_115C8: the icon in each of the 8 cells */
#define ICON_BUF       0x020115D8u                       /* unk_115D8: cell n at +0x40 n (top) and +0x200 +0x40 n */
#define ICON_FLAGS     (*(volatile u8 *)0x02011DD9u)     /* unk_11DD9: bit 1 = uploaded this frame */
#define ICON_OURS      0xF0u                             /* our cells' ids: Aria's item icons run to 180 */
#define ARIA_PALBUF    0x020121DCu                       /* Aria's OBJ palette buffer (16 rows) */
#define CAM_X          (*(volatile s16 *)0x0200A09Au)
#define CAM_Y          (*(volatile s16 *)0x0200A09Eu)
#define POOL_FIRST     0x49u
#define POOL_LAST      0xCFu
#define TEXT_FIRST     0x7F00u                           /* pickups_hook.s SM_PK_TEXT_FIRST */
#define SONG_PAUSE_BGM 0x1030u                           /* Aria's AudioCommand MUSIC_PLAYER_STOP(0) */
#define SONG_GO_BGM    0x1038u                           /* MUSIC_PLAYER_RESUME(0) */
#define SND_JINGLE     0x10u                             /* Fusion's MUSIC_ITEM_JINGLE */
#define SND_POPUP      0x14u                             /* Fusion's MUSIC_MESSAGE_POPUP */

/* MARS's Upgrade enum (ref/mars-fusion-asm/inc/enums.inc), the table's values */
#define U_MISSILES     2u
#define U_POWER_BOMBS  15u
#define U_MISSILE_TANK 24u
#define U_ENERGY_TANK  25u
#define U_PB_TANK      26u
#if AOF_ONE_POOL
/* m14 (docs/design/m14-foreign-items.md): an infant Metroid may lie in the castle too. It is the station's (go mode
 * counts it, whoever takes it): it goes into the foreign record, never into her kit. MARS draws it with its item
 * graphic 30 (UpgradeSprite_InfantMetroid, enums.inc), not its upgrade id. */
#include "kernel.h"
#include "foreign.h"
#include "fmsg.h"
#define U_METROID      28u
/* Lane D, 2026-11-22: Soma's charged swing may lie at a castle pickup too (the seed's "special"; tools/samus_pickups.py
 * SPECIALS): id 29, no MARS upgrade's, drawn with MARS's anonymous item graphic 27 (UpgradeSprite_Anonymous). Whoever
 * takes it, it is his (pk_swing_take). */
#define U_SWING        29u
/* Lane V, 2026-11-27 (docs/design/m14-vampire-metroid.md; the lead: "Always replace the vanilla Black Panther canister
 * behind Graham with an 'Evil vampire baby metroid' ... Change the colors of this Metroid to look like a little
 * vampire"): id 30, no MARS upgrade's, the infant Metroid's picture (30) in colours of its own (its own colour map,
 * sm_pk_luts row 30, made by tools/samus_pickups.py from VAMPIRE_COLOURS), taken as an infant Metroid by either hero
 * (the station's count: pk_foreign_take). The generator puts it at 09-00's canister behind Graham in every seed. */
#define U_VAMPIRE      30u
#define U_LAST         30u
#define PK_GFX(up)     ((up) == U_METROID || (up) == U_VAMPIRE ? 30u : (up) == U_SWING ? 27u : (up))
#define PK_METROID(up) ((up) == U_METROID || (up) == U_VAMPIRE)       /* the station's count, whoever takes it */
#else
#define U_LAST         26u
#define PK_GFX(up)     (up)
#endif

extern const u8 sm_pk_table[];        /* generated: by flag index, MARS's upgrade id (0 = Aria's own) */
extern const u32 sm_pk_mars[];        /* generated: [0] item graphics, [1] palette 0, [2] palette 1, [3] the tank
                                         figures' pointer */
extern const u8 sm_pk_rows[];         /* generated: by upgrade id, her common-sheet row it is drawn in (2 or 3) */
extern const u8 sm_pk_luts[];         /* generated: by upgrade id, 16 bytes: its colour indices in that row */
extern const u8 sm_pk_lut[];          /* generated, SM_PK_OWN_ROW only: [0-15] palette 1 -> 0, [16-31] 0 -> 1 */
extern const u32 sm_pk_pal1_rooms[];  /* generated: count, then words of sector, room, u16 flag */
extern const u8 sm_pk_pal1[];         /* generated: by upgrade id, 1 = palette 1 */
extern u8 *sm_aria_entity_new(u32 first, u32 last, void *update);       /* 0x08000DA0 EntityCreateInRange */
extern void sm_aria_icon_frame(u8 *e, u32 cell, s32 pal);              /* 0x080124F4 */
extern void sm_aria_icon_upload(void);                                 /* 0x08012210 */
extern void sm_aria_contact(u8 *e, u32 type, void *handler, u32 arg);  /* 0x0804277C */
extern void sm_aria_hitbox(u8 *e, u32 box);                            /* 0x08042884 */
extern void sm_aria_sprite_draw(u8 *e);                                /* 0x0803B9D0 */
extern void sm_aria_item_box(u32 text_id);                             /* 0x0800EF98 */
extern u32 sm_aria_overlap(u8 *buf16, u8 *e);                          /* 0x080421AC */
extern s32 sm_aria_floor_at(s32 x, s32 y);                             /* 0x08001D94 */
extern u8 *sm_aria_drop_item(s32 x, s32 y, u32 kind, s32 v, u32 room);  /* 0x08044054 (through the gate) */
extern u8 *sm_aria_drop_soul(s32 x, s32 y, u32 kind, s32 v, u32 z);     /* 0x0804459C */
extern void sm_aria_play_song(u32 id);                                 /* PlaySong */
extern void sm_update(u8 *e);
extern void sm_snd_request(u32 id);
extern void sm_life_pickup(u32 kind, u32 word, u32 mask, s32 n);       /* life.c */

void sm_pk_update(u8 *e);
void sm_pk_touch(u8 *e);

/* Each upgrade's bit (MARS's MajorUpgradeInfo, common.s, with the bit enums of enums.inc): the word of gEquipment
 * (0 beams +0x0A, 1 explosives +0x0B, 2 suits +0x0C; PermanentUpgrades +0, +1, +2 the same) and its mask. */
static const u8 up_word[U_LAST + 1] = {
    [2] = 1, [3] = 2, [4] = 0, [6] = 1, [7] = 2, [8] = 2, [10] = 1, [11] = 2, [13] = 1, [14] = 0, [15] = 1,
    [16] = 2, [17] = 0, [18] = 2, [20] = 1, [21] = 0, [22] = 2, [23] = 0,
};
static const u8 up_mask[U_LAST + 1] = {
    [2] = 0x01, [3] = 0x40, [4] = 0x01, [6] = 0x10, [7] = 0x01, [8] = 0x02, [10] = 0x02, [11] = 0x10, [13] = 0x04,
    [14] = 0x02, [15] = 0x20, [16] = 0x04, [17] = 0x04, [18] = 0x20, [20] = 0x08, [21] = 0x08, [22] = 0x08,
    [23] = 0x10,
};

/* The box's names, in Aria's text format (a two-byte head, the letters, 0x06 0x0A and a zero, as Aria's own item
 * names are laid out), by upgrade id: text id TEXT_FIRST + id (the gate's table, sm_pk_texts). */
#define NAME(s)        ("\x01\x00" s "\x06\x0a")
static const char n_none[] = NAME("?");
const char *const sm_pk_texts[32] = {
    n_none, n_none, NAME("Missiles"), NAME("Morph Ball"), NAME("Charge Beam"), n_none, NAME("Bombs"),
    NAME("Hi-Jump"), NAME("Speed Booster"), n_none, NAME("Super Missiles"), NAME("Varia Suit"), n_none,
    NAME("Ice Missiles"), NAME("Wide Beam"), NAME("Power Bombs"), NAME("Space Jump"), NAME("Plasma Beam"),
    NAME("Gravity Suit"), n_none, NAME("Diffusion Missiles"), NAME("Wave Beam"), NAME("Screw Attack"),
    NAME("Ice Beam"), NAME("Missile Tank"), NAME("Energy Tank"), NAME("Power Bomb Tank"), n_none, n_none, n_none,
    n_none, n_none,
};
#if AOF_ONE_POOL
/* m14: the same names as Soma's box shows them when he takes one of hers (text id TEXT_FIRST + 32 + id; the gate
 * answers 64 ids in a --one-pool image, pickups_hook.s), and the Metroid's. The table above stays as it was. */
/* (2026-11-22: no "Samus: " before her items' names any more, the lead: "Every item and pickup is pretty explicitly
 * Samus or Soma's"; the ids stay, so the box of his take of hers is this table's, its names now hers alone) */
static const char n_metroid[] = NAME("Infant Metroid");
/* R2 (lane D): the security levels (MARS's upgrades 1, 5, 9, 12, 19) may lie in the castle too; shared by both heroes
 * (the lead, 2026-11-21), so their box names the level alone, as the Metroid's does */
static const char n_l0[] = NAME("Security Level 0"), n_l1[] = NAME("Security Level 1"),
                  n_l2[] = NAME("Security Level 2"), n_l3[] = NAME("Security Level 3"),
                  n_l4[] = NAME("Security Level 4");
/* lane D, 2026-11-22: the charged swing, whoever takes it; the lead: "The charged attack box should probably mention
 * about how it only works on the station". Aria's box holds one short line (measured: "Charged Swing: station only"
 * wrapped and showed its last letters; a first letter "C" lost its left edge), so it is named as the station's, as
 * the keycards' are; the station's box gives the whole sentence (src/soma/pickups.c) */
static const char n_swing[] = NAME("Station: Charged Swing");
/* lane V, 2026-11-27: the vampire Metroid's box (Reading: its own name, the lead's "vampire baby metroid") */
static const char n_vampire[] = NAME("Vampire Metroid");
/* Lane PC (2026-11-22, docs/design/m15-playtest-seed.md 2): the lead's "pb tank pickup in corridor with no text label"
 * was this table's "Samus: Power Bomb Tank" before batch 3: 114 px by Aria's glyph widths, more than Aria's one-line
 * box holds (measured: "Samus: Diffusion Missiles", 110 px, drawn whole; 114 px drawn as an empty box; cvaos
 * sub_08040C60 wraps past its window's 19th 6-px cell, so 113 px is the most, INFERRED). seed-castle-boxes measures
 * every name here. SM_PK_MUT_PREFIX (its breakage) puts the prefix back. */
#ifdef SM_PK_MUT_PREFIX
#define HNAME(s)       NAME("Samus: " s)
#else
#define HNAME(s)       NAME(s)
#endif
const char *const sm_pk_texts_more[32] = {
    n_none, n_l0, HNAME("Missiles"), HNAME("Morph Ball"), HNAME("Charge Beam"), n_l1, HNAME("Bombs"),
    HNAME("Hi-Jump"), HNAME("Speed Booster"), n_l2, HNAME("Super Missiles"), HNAME("Varia Suit"), n_l3,
    HNAME("Ice Missiles"), HNAME("Wide Beam"), HNAME("Power Bombs"), HNAME("Space Jump"), HNAME("Plasma Beam"),
    HNAME("Gravity Suit"), n_l4, HNAME("Diffusion Missiles"), HNAME("Wave Beam"), HNAME("Screw Attack"),
    HNAME("Ice Beam"), HNAME("Missile Tank"), HNAME("Energy Tank"), HNAME("Power Bomb Tank"), n_none, n_metroid,
    n_swing, n_vampire, n_none,
};
#endif

/* She is the hero: the player slot runs her update. */
static int pk_her(void)
{
    return *(entity_fn *)PLAYER == (entity_fn)sm_update;
}

/* A table spot is a Fusion item of ours: while she is the hero, or (m14, --one-pool) whoever is: the spot holds her
 * item for both heroes, and Soma's touch puts it in the foreign record (sm_pk_touch). */
static int pk_may(void)
{
#if AOF_ONE_POOL && !defined(SM_PK_MUT_FR_ARIA)    /* the foreign-items check's breakage: Soma gets Aria's own */
    return 1;
#else
    return pk_her();
#endif
}

/* The lead (2026-11-16): the 08-00 canister (Giant Bat's) gives her both the Screw Attack and the Giant Bat soul, and,
 * after playing, "Giant Bat did not spawn from the canister after Balore in addition to Screw Attack". A table entry
 * with bit 7 (the seed's "soul": true, tools/samus_pickups.py) marks such a canister: when she takes its item, the
 * canister's own soul comes out at the item, made by Aria's own routine (sub_0804459C) from the canister's kind and
 * value as when Soma breaks it, and it flies to the hero and is absorbed as Aria's souls are, its message included.
 * It carries no collected flag (the item's is set by the take). SM_PK_MUT_NO_SOUL is the check's breakage. */
#define PK_SOUL_TOO    0x80

#if AOF_ONE_POOL
/* R2 (lane D, docs/design/m14-drops.md): a Samus item an enemy dropped at an item drop slot (drops.c sm_pk_drop): state
 * bit 6; +0x36 its MARS id, +0x32 its once-flag index (the drops row), +0x30 0 (no collected flag). The bosses' certain
 * drops hold only souls (the lead, 2026-11-22), so no Samus item carries a boss's flag. */
#define PK_DROP        0x40
extern u32 sm_drop_claim(u8 *e);                        /* drops.c: 1 = this drop is given now (its bit set) */
#endif

static u32 pk_item(const u8 *e)
{
    u32 f = *(const volatile u16 *)(e + 0x30), u;
#if AOF_ONE_POOL
    if (e[0x0A] & PK_DROP)
        return e[0x36] && e[0x36] <= U_LAST ? e[0x36] : 0;
#endif
    if (f >= 256)
        return 0;
    u = sm_pk_table[f] & ~PK_SOUL_TOO;
    return u <= U_LAST ? u : 0;
}

#if AOF_ONE_POOL
static u32 vamp_row(void);              /* lane V, below */
#define VAMP_ROW       13u                               /* Aria's OBJ palette row (granted, R2-ram.md) */
#endif

static u32 pk_row(u32 up)
{
#ifdef SM_PK_OWN_ROW
    (void)up;
    return SM_PK_OWN_ROW;
#else
#if AOF_ONE_POOL
    if (up == U_VAMPIRE && vamp_row())
        return VAMP_ROW;
#endif
    return sm_pk_rows[up];
#endif
}

static void copy32(u32 src, u32 dst, u32 bytes)
{
    u32 i;
    for (i = 0; i < bytes; i += 4)
        *(volatile u32 *)(dst + i) = *(const volatile u32 *)(src + i);
}

#if AOF_ONE_POOL
/* Lane V, 2026-11-27 (the lead chose "pale, red eyes"; R2-ram.md's grant: Aria's OBJ palette row 13, in room 09-00
 * only, while the vampire Metroid stands there untaken; docs/design/m14-vampire-metroid.md 5.3): the vampire Metroid
 * in its exact colours (sm_pk_vampire_pal, made by tools/samus_pickups.py from VAMPIRE_COLOURS) in row 13, Aria's
 * graphics slot 5's row (8 + slot). In 09-00 nothing drew with it and it stayed zero, for both heroes, with Soma's red
 * souls and familiars out and a canister broken there (measured, tools/spikes/vampire-metroid/rows.py). Whenever
 * anything else holds it (slot 5 in use in Aria's OBJ slot table, or its base colours neither zero nor ours) the
 * vampire Metroid is drawn through its row-2 map that frame and row 13 is left alone. Its colours go into Aria's base
 * copy (from which Aria makes each frame's rows, fades included), its made copy and the hardware, as the ship's rows do
 * (src/aria/ship.c colours()); they are taken out when it is taken, and when one of our items updates in another room.
 * SM_PK_MUT_VAMPIRE_ROW2 (vampire-metroid's breakage): the row-2 map always. */
#define VAMP_SLOT      5u
#define VAMP_ROOM      0x0009u                           /* ROOM_NOW in 09-00: sector 9 (low byte), room 0 */
#define OBJ_PALBASE    0x02011DDCu                       /* Aria's base copy of the OBJ rows (src/aria/ship.c) */
#define OBJ_USED(i)    (*(volatile u8 *)(0x02012FF0u + (i) * 8))   /* Aria's OBJ slot table (src/aria/ship.c) */
#define OBJ_PAL_HW     0x05000200u
extern const u16 sm_pk_vampire_pal[16];

/* Row 13 of a copy of Aria's OBJ rows holds `pal` (0: all zero). */
static u32 vamp_row_is(u32 copy, const u16 *pal)
{
    u32 i;
    for (i = 0; i < 16; i++)
        if (*(const volatile u16 *)(copy + VAMP_ROW * 32 + 2 * i) != (pal ? pal[i] : 0))
            return 0;
    return 1;
}

/* 1 when the vampire Metroid is drawn in row 13 this frame (its colours put there first when the row is empty). */
static u32 vamp_row(void)
{
#ifdef SM_PK_MUT_VAMPIRE_ROW2
    return 0;
#else
    if (ROOM_NOW != VAMP_ROOM || OBJ_USED(VAMP_SLOT))
        return 0;
    if (!vamp_row_is(OBJ_PALBASE, sm_pk_vampire_pal)) {
        if (!vamp_row_is(OBJ_PALBASE, 0))
            return 0;                    /* another's colours: left alone, the row-2 map this frame */
        copy32((u32)sm_pk_vampire_pal, OBJ_PALBASE + VAMP_ROW * 32, 32);
        copy32((u32)sm_pk_vampire_pal, ARIA_PALBUF + VAMP_ROW * 32, 32);
        copy32((u32)sm_pk_vampire_pal, OBJ_PAL_HW + VAMP_ROW * 32, 32);
    }
    return 1;
#endif
}

/* Its colours taken out of row 13 again (only when they are ours). */
static void vamp_row_clear(void)
{
    u32 i;
    if (!vamp_row_is(OBJ_PALBASE, sm_pk_vampire_pal))
        return;
    for (i = 0; i < 32; i += 4) {
        *(volatile u32 *)(OBJ_PALBASE + VAMP_ROW * 32 + i) = 0;
        *(volatile u32 *)(ARIA_PALBUF + VAMP_ROW * 32 + i) = 0;
        *(volatile u32 *)(OBJ_PAL_HW + VAMP_ROW * 32 + i) = 0;
    }
}
#endif

#ifdef SM_PK_OWN_ROW
/* The palette the own row holds in this room: 1 while the room's palette-1 item is there to be taken. */
static u32 pk_room_palette(void)
{
    u32 n = sm_pk_pal1_rooms[0], i, w, f, room = ROOM_NOW;
    for (i = 1; i <= n; i++) {
        w = sm_pk_pal1_rooms[i];
        f = w >> 16;
        if ((w & 0xFFFF) == room && !((FLAGS[f >> 5] >> (f & 31)) & 1))
            return 1;
    }
    return 0;
}
#endif

/* Once a frame (the first of our entities to update): the animation's frame, and (SM_PK_OWN_ROW) that row's colours,
 * written into Aria's palette buffer and the hardware as her other rows are. Her rows 2 and 3 are hers to fill. */
static void pk_frame(void)
{
    u32 f = FRAME;
    if (PK32(0x10) == f)
        return;
    PK32(0x10) = f;
#ifdef SM_PK_OWN_ROW
    {
        u32 rp = pk_room_palette();
        PK8(0x23) = (u8)rp;
        copy32(sm_pk_mars[1 + rp], ARIA_PALBUF + SM_PK_OWN_ROW * 32, 32);
        copy32(sm_pk_mars[1 + rp], 0x05000200u + SM_PK_OWN_ROW * 32, 32);
    }
#endif
#if AOF_ONE_POOL
    /* m14: while Soma is the hero nothing of hers fills her rows 2 and 3, which Aria leaves unused (the survey of
     * m3-heroes.md 6: rows 2, 3, 5, 14 and 15 free in the castle): an item of hers on his screen fills them as
     * weapons.c sw_palettes does for her, with Fusion's common OBJ rows 3 and 4, so it is drawn in her colours */
    if (!pk_her()) {
        extern const u16 sm_common_pal[];
        copy32((u32)sm_common_pal + 32, ARIA_PALBUF + 2 * 32, 32);
        copy32((u32)sm_common_pal + 32, 0x05000200u + 2 * 32, 32);
        copy32((u32)sm_common_pal + 64, ARIA_PALBUF + 3 * 32, 32);
        copy32((u32)sm_common_pal + 64, 0x05000200u + 3 * 32, 32);
        if (PK8(0x30) != 0xFF)
            PK8(0x30)++;
    }
    if (ROOM_NOW != VAMP_ROOM)
        vamp_row_clear();                /* lane V: row 13 is the vampire Metroid's in 09-00 only */
#endif
    PK8(3) = (u8)((f / 5) & 3);
}

/* What the entity's tiles must show now: the animation frame (and, SM_PK_OWN_ROW, the palette that row holds; and,
 * lane V, bit 6: the vampire Metroid drawn in row 13). */
static u32 pk_want(u32 up)
{
#ifdef SM_PK_OWN_ROW
    (void)up;
    return PK8(3) | (PK8(0x23) ? 0x80u : 0u);
#elif AOF_ONE_POOL
    return PK8(3) | (up == U_VAMPIRE && vamp_row() ? 0x40u : 0u);
#else
    (void)up;
    return PK8(3);
#endif
}

/* The entity's frame of its item into its cache cell: 2 x 2 tiles, the top two at +0x40 n and the bottom two at
 * +0x200 + 0x40 n of Aria's cache buffer (Aria's OBJ grid is 32 tiles wide), each pixel's colour index through the
 * item's map; then the cache's upload once a frame (sub_08012210 queues it; the queue reads the buffer at the
 * vertical blank, so a later write this frame is in it). */
static void pk_tiles(u8 *e, u32 up)
{
    u32 cell = e[0x10] & 7, ph = PK8(3), src = sm_pk_mars[0] + PK_GFX(up) * 512 + ph * 128, i;
    u32 top = ICON_BUF + cell * 0x40, bot = ICON_BUF + 0x200 + cell * 0x40;
#if AOF_ONE_POOL && !defined(SM_PK_OWN_ROW)
    u32 want = pk_want(up);
#endif
#ifdef SM_PK_OWN_ROW
    const u8 *lut = sm_pk_pal1[up] != PK8(0x23) ? sm_pk_lut + 16 * PK8(0x23) : (const u8 *)0;
#elif AOF_ONE_POOL
    const u8 *lut = (want & 0x40) ? (const u8 *)0 : sm_pk_luts + 16 * up;     /* lane V: row 13, its own colours */
#else
    const u8 *lut = sm_pk_luts + 16 * up;
#endif
    if (lut) {
        for (i = 0; i < 128; i++) {
            u32 b = *(const volatile u8 *)(src + i);
            b = lut[b & 15] | (u32)lut[b >> 4] << 4;
            *(volatile u8 *)((i < 64 ? top : bot - 64) + i) = (u8)b;
        }
    } else {
        copy32(src, top, 64);
        copy32(src + 64, bot, 64);
    }
#if AOF_ONE_POOL && !defined(SM_PK_OWN_ROW)
    /* lane V: row 13 taken or given up: drawn in the other row from now. The row is the entity's +0x5A bits 3-6,
     * where Aria's sub_0803B924 puts it when the frame is set up (read in cvaos; it sets it only once) */
    if (e[0x0C] != 0xFF && ((e[0x0C] ^ want) & 0x40))
        e[0x5A] = (u8)((e[0x5A] & ~0x78u) | (((want & 0x40) ? VAMP_ROW : sm_pk_rows[up]) & 15) << 3);
    e[0x0C] = (u8)want;
#else
    e[0x0C] = (u8)pk_want(up);
#endif
    if (PK32(0x14) != FRAME || !(ICON_FLAGS & 2)) {
        PK32(0x14) = FRAME;
        ICON_FLAGS &= (u8)~2;
        sm_aria_icon_upload();
        PK16(0x18)++;
    }
}

static void pk_free_cell(u8 *e)
{
    u32 cell = e[0x10] & 7;
    if ((e[0x0A] & 1) && ICON_IDS[cell] == ICON_OURS + cell)
        ICON_IDS[cell] = 0;
}

/* Not hers to be: Aria's own pickup in its place (Aria's create, let through by the gate), then this one goes. */
static void pk_hand_back(u8 *e)
{
    s32 x = *(volatile s16 *)(e + 0x42), y = *(volatile s16 *)(e + 0x46), v = *(volatile s16 *)(e + 0x32);
    u8 *a;
    PK8(1) = 1;
    if (e[0x0A] & 0x80)
        a = sm_aria_drop_soul(x, y + 8, e[0x36], v, 0);
    else
        a = sm_aria_drop_item(x, y, e[0x36], v, 1);
    PK8(1) = 0;
    if (a)
        *(volatile u16 *)(a + 0x30) = *(volatile u16 *)(e + 0x30);
    pk_free_cell(e);
    e[0x59] |= 8;                        /* removed at the end of the frame, as Aria removes a taken pickup */
    PK16(6)++;
}

/* The gate on sub_08044054 (pickups_hook.s), for a room pickup: 1 = not ours (Aria's own code goes on), else the
 * entity (0 when the pool is full, as Aria returns). Its flag is written by the caller after this returns, so whether
 * the table names it is the update's first question. */
u32 sm_pk_create(s32 x, s32 y, u32 kind, s32 value)
{
    u8 *e;
#ifdef SM_PK_MUT_ARIA                    /* the check's deliberate breakage: every room pickup stays Aria's */
    return 1;
#endif
    if ((PK8(0) & 1) || PK8(1) || !pk_may())
        return 1;
    e = sm_aria_entity_new(POOL_FIRST, POOL_LAST, (void *)sm_pk_update);
    if (!e)
        return 0;
    *(volatile s16 *)(e + 0x42) = (s16)x;
    *(volatile s16 *)(e + 0x46) = (s16)y;
    *(volatile s16 *)(e + 0x32) = (s16)value;
    e[0x36] = (u8)kind;
    e[0x0A] = 0;
    e[0x0C] = 0xFF;
    e[0x59] |= 2;                        /* placed in the room, as Aria's create marks its own */
    PK16(4)++;
    return (u32)e;
}

/* candles.c sm_canister_hit, when her weapon has broken a canister: the Fusion item the table gives its flag, where
 * the canister stood, or 0 (then Aria's own soul comes out, as before). */
u8 *sm_pk_from_canister(u8 *can)
{
    u8 *e;
    if ((PK8(0) & 1) || !pk_item(can))
        return 0;
    e = sm_aria_entity_new(POOL_FIRST, POOL_LAST, (void *)sm_pk_update);
    if (!e)
        return 0;
    *(volatile s16 *)(e + 0x42) = *(volatile s16 *)(can + 0x42);
    *(volatile s16 *)(e + 0x46) = (s16)(*(volatile s16 *)(can + 0x46) - 8);   /* standing on the canister's floor */
    *(volatile s16 *)(e + 0x32) = *(volatile s16 *)(can + 0x32);
    *(volatile u16 *)(e + 0x30) = *(volatile u16 *)(can + 0x30);
    e[0x36] = can[0x36];
    e[0x0A] = 0x80;
    e[0x0C] = 0xFF;
    e[0x59] |= 2;
    PK16(0x0E)++;
    return e;
}

#if AOF_ONE_POOL
/* R2 (lane D, docs/design/m14-drops.md): a Samus item an enemy drops at an item drop slot (drops.c), where Aria drops
 * its own (the enemy's x, its y - 8): an entity of ours as a room pickup's, set up by its first update and falling to
 * the floor as Aria's own drop falls. Its once-flag index at +0x32. 0 when the pool is full (as Aria's create
 * returns). */
u8 *sm_pk_drop(s32 x, s32 y, u32 up, u32 once)
{
    u8 *e;
    if (!up || up > U_LAST)
        return 0;
    e = sm_aria_entity_new(POOL_FIRST, POOL_LAST, (void *)sm_pk_update);
    if (!e)
        return 0;
    *(volatile s16 *)(e + 0x42) = (s16)x;
    *(volatile s16 *)(e + 0x46) = (s16)y;
    *(volatile u16 *)(e + 0x32) = (u16)once;
    *(volatile u16 *)(e + 0x30) = 0;
    e[0x0B] = 0;
    e[0x36] = (u8)up;
#ifndef SM_PK_MUT_DROP_ON_SCREEN         /* the drops check's breakage: it stays on the screen, as before 2026-11-23 */
    e[0x59] |= 2;                        /* placed in the room: Aria moves it with the camera (cvaos sub_08000F60), as
                                          * its own create marks its pickups; without it the drop kept its place on
                                          * the screen and followed Samus (the lead's playtest, 2026-11-23) */
#endif
    e[0x0A] = PK_DROP;
    e[0x0C] = 0xFF;
    PK16(4)++;
    return e;
}

/* The soul canister's break (drops_hook.s, site 0x080448F0): Aria's own canister, broken by Soma's weapon (hers goes
 * through candles.c). A canister the castle table names gives its Fusion item, as hers does (sm_pk_from_canister),
 * whoever breaks it (F's section 9); any other its own soul, made as Aria makes it there. Returns the entity Aria's
 * code goes on with (it sets +0x30 and plays the canister's sound). SM_PK_MUT_CAN_SOUL (the check's breakage): Aria's
 * own soul always, as before R2. */
u8 *sm_pk_canister_soul(u8 *can)
{
    u8 *e = 0;
#ifndef SM_PK_MUT_CAN_SOUL
    e = sm_pk_from_canister(can);
#endif
    if (e)
        return e;
    PK8(1) = 1;                          /* Aria's own create, let through by the gate */
    e = sm_aria_drop_soul(*(volatile u16 *)(can + 0x42), *(volatile u16 *)(can + 0x46), can[0x36],
                          *(volatile s16 *)(can + 0x32), 0);
    PK8(1) = 0;
    return e;
}
#endif

/* Set up as Aria's sub_08044054 sets up an item: a cache cell, the cell's frame in our row, Aria's sprite draw, the
 * contact rule (type 0xB, the touch handler) and a 16 x 16 box at -8, -8. 0 when the cache has no free cell. */
static int pk_setup(u8 *e, u32 up)
{
    u32 c;
    for (c = 0; c < 8 && ICON_IDS[c]; c++)
        ;
    if (c == 8) {
        PK8(0x1A)++;
        return 0;
    }
    ICON_IDS[c] = (u8)(ICON_OURS + c);
    PK8(0x0D) = (u8)c;
    e[0x5C] = 0x13;
    sm_aria_icon_frame(e, c, (s32)pk_row(up));
    *(entity_fn *)(e + 4) = (entity_fn)sm_aria_sprite_draw;
    sm_aria_contact(e, 0x0B, (void *)sm_pk_touch, 0);
    e[0x72] |= 4;
    sm_aria_hitbox(e, 0x1010F8F8u);
    e[0x0A] |= 1;
    e[0x0C] = 0xFF;
    return 1;
}

/* Down to the floor as Aria's own item falls (sub_08043DD0, kinds 2-4: +0x4C the fall in 16.16, 0x2000 more a frame
 * up to 0x40000, and sub_08001D94 asked at the sprite's bottom +0x56 in room pixels; read 2026-11-15), so a Fusion
 * item rests where Aria's own would have rested (measured: 7 px below the room data's y for Aria's). */
static void pk_fall(u8 *e)
{
    s32 vy = *(volatile s32 *)(e + 0x4C), d;
    *(volatile s32 *)(e + 0x44) += vy;
    d = (s16)sm_aria_floor_at(*(volatile s16 *)(e + 0x42) + CAM_X,
                              *(volatile s16 *)(e + 0x46) + CAM_Y + *(volatile s16 *)(e + 0x56));
    vy += 0x2000;
    if (vy > 0x40000)
        vy = 0x40000;
    if (d) {
        *(volatile s16 *)(e + 0x46) = (s16)(*(volatile s16 *)(e + 0x46) + d);
        vy = 0;
    }
    *(volatile s32 *)(e + 0x4C) = vy;
}

void sm_pk_update(u8 *e)
{
    u32 up = pk_item(e);
    u8 buf[16];
    if (e[0x59] & 8)
        return;                          /* taken or handed back this frame: nothing more of ours runs for it */
#if AOF_ONE_POOL
    if ((e[0x0A] & PK_DROP) && (!up || (PK8(0) & 1))) {
        pk_free_cell(e);                 /* a drop has no Aria pickup to hand back to: it goes */
        e[0x59] |= 8;
        return;
    }
#endif
    if (!up || !pk_may() || (PK8(0) & 1)) {
        pk_hand_back(e);
        return;
    }
    pk_frame();
    if (!(e[0x0A] & 1) && !pk_setup(e, up))
        return;                          /* no cell this frame: asked again next frame */
    sm_aria_overlap(buf, e);             /* Aria's contact test, as its own item's update begins: on her touch it
                                            calls sm_pk_touch */
    if (e[0x59] & 8)
        return;
    pk_fall(e);
    if (e[0x0C] != pk_want(up))
        pk_tiles(e, up);
}

#if AOF_ONE_POOL
#define SND_ARIA_ITEM  0xB6u                             /* Aria's sound for a consumable taken (cvaos sub_080441F8:
                                                          * PlaySong(0xB6) after its box; ASSUMED the right one of its
                                                          * five, not compared by ear) */
/* m14 (docs/design/m14-foreign-items.md 4): one of hers taken by Soma, or a Metroid taken by either hero. Into the
 * foreign record (fr_add_samus: her part, or the station's Metroid count), written to the kernel at once; her kit is
 * not touched (she is not in play, or the Metroid is not hers). The box names it ("Missile Tank": no "Samus: " since
 * 2026-11-22) or as the Metroid; Aria's own item sound for him, her jingle for her Metroid; Aria's flag set as for every take, and a
 * canister's own soul let out too (it flies to whoever plays, as Aria's souls do). Her part reaches her when she is
 * next built in play: Fusion's arrival (src/fusion/crossing.c fusion_foreign_drain) or the castle's (sm_pk_drain). */
static void pk_foreign_take(u8 *e, u32 up, u32 f)
{
    u32 r32[FR_SIZE / 4];
    u8 *r = (u8 *)r32;
    u32 id = TEXT_FIRST + 32 + up;
    e[0x59] |= 8;
    kernel_hero_read(KERNEL_HERO_FOREIGN, r);
    r[FR_FORMAT_OFF] = FR_FORMAT;
#ifndef SM_PK_MUT_FR_LOST                /* the foreign-items check's breakage: his take of her item is lost */
#ifdef SM_PK_MUT_VAMPIRE_UNCOUNTED       /* vampire-metroid's breakage: the vampire Metroid counts nothing */
    if (up != U_VAMPIRE)
#endif
    fr_add_samus(r, up == U_VAMPIRE ? U_METROID : up);   /* lane V: the vampire one is an infant Metroid */
#endif
    if (up == U_VAMPIRE)
        vamp_row_clear();                /* lane V: row 13 is the vampire Metroid's only while it stands there */
    PK8(0x2D) = (u8)(((PK8(0x2D) + 1) & 0x7F)
                     | (kernel_hero_write(KERNEL_ENGINE_ARIA, KERNEL_HERO_FOREIGN, r) ? 0x80 : 0));
    PK8(0x2B) = (u8)up;
    if (PK_METROID(up) || fr_level(up) >= 0)     /* the station's things: Metroids and (R2) keycards */
        PK8(0x2A)++;
    else
        PK8(0x29)++;
    if (!(PK8(0) & 4)) {
        if (pk_her()) {                      /* her Metroid: the jingle, as an upgrade of hers */
            sm_aria_play_song(SONG_PAUSE_BGM);
            PK8(2) = 1;
            PK8(0x22) = 0;
            sm_snd_request(SND_JINGLE);
            PK16(0x1E)++;
        } else
            sm_aria_play_song(SND_ARIA_ITEM);
    }
    if (!(PK8(0) & 2)) {
#ifndef SM_PK_MUT_FMSG_NAME             /* batch 16's breakage: Aria's one-line name box, as before */
        if (fmsg_entry(up)) {           /* batch 16 (fmsg.h): her item's vanilla Fusion message, the castle's two-line
                                         * box (src/aria/fmsg.c); keycards and the Metroid keep their own boxes */
            fmsg_ask(up);
            PK16(0x2E) = (u16)(0xF000 | up);
        } else
#endif
        {
            sm_aria_item_box(id);
            PK16(0x2E) = (u16)id;
        }
    }
    if (f && !(e[0x0B] & 2))
        FLAGS[f >> 5] |= 1u << (f & 31);
    if ((e[0x0A] & 0x80) && f < 256 && (sm_pk_table[f] & PK_SOUL_TOO)) {
        u8 *soul;
        PK8(1) = 1;
        soul = sm_aria_drop_soul(*(volatile s16 *)(e + 0x42), *(volatile s16 *)(e + 0x46) + 8, e[0x36],
                                 *(volatile s16 *)(e + 0x32), 0);
        PK8(1) = 0;
        if (soul) {
            *(volatile u16 *)(soul + 0x30) = 0;
            PK8(0x24)++;
        }
    }
    pk_free_cell(e);
    PK16(8)++;
    PK16(0x0A) = (u16)f;
    PK8(0x0C) = (u8)up;
}

/* m14: once per boot in play, from her update (samus.c, the frame after she is built from her record or new): her
 * part of the foreign record, what Soma took of hers, into her kit by MARS's figures (sm_life_pickup, as her own take
 * of each would give it), then cleared in the kernel's live copy. Her record follows at her next exit or save
 * (VEV_RECORD), as for anything she takes. */
void sm_pk_drain(void)
{
    u32 r32[FR_SIZE / 4];
    u8 *r = (u8 *)r32;
    const volatile s16 *ti;
    u32 i, majors;

    if (PK8(0x28) || !VIS8(4))
        return;
    PK8(0x28) = 1;
#ifdef SM_PK_MUT_FR_NO_DRAIN             /* the foreign-items check's breakage: she never gets them in the castle */
    return;
#endif
    if (!kernel_hero_read(KERNEL_HERO_FOREIGN, r) || !fr_samus_pending(r))
        return;
    ti = (const volatile s16 *)*(const volatile u32 *)sm_pk_mars[3];
    for (i = 0; i < r[FR_MISSILE_TANKS]; i++)
        sm_life_pickup(2, 0, 0, ti[0]);
    for (i = 0; i < r[FR_ENERGY_TANKS]; i++)
        sm_life_pickup(1, 0, 0, ti[1]);
    for (i = 0; i < r[FR_PB_TANKS]; i++)
        sm_life_pickup(3, 0, 0, ti[2]);
    majors = fr_get32(r, FR_MAJORS);
    for (i = 0; i <= U_PB_TANK; i++)
        if ((majors >> i & 1) && up_mask[i])
            sm_life_pickup(0, up_word[i], up_mask[i], i == U_MISSILES ? ti[3] : i == U_POWER_BOMBS ? ti[4] : 0);
    r[FR_MISSILE_TANKS] = r[FR_ENERGY_TANKS] = r[FR_PB_TANKS] = 0;
    fr_put32(r, FR_MAJORS, 0);
    fr_inc8(r, FR_N_DRAIN_SAMUS_A);
    PK8(0x2D) = (u8)(((PK8(0x2D) + 1) & 0x7F)
                     | (kernel_hero_write(KERNEL_ENGINE_ARIA, KERNEL_HERO_FOREIGN, r) ? 0x80 : 0));
    PK8(0x2C)++;
}
#endif

/* Aria's contact rule calls this when the player touches the item (as it calls sub_080441F8 for its own). */
#if AOF_ONE_POOL
/* Lane D, 2026-11-22: Soma's charged swing at a castle pickup, taken by either hero, is his: bit 0 of his record's
 * status byte +8 (lane C, docs/design/m13-charged-swing.md 6), through the castle's copy of that byte, the Aria unit's
 * struct Dg +0xF (src/aria/doppel.c; EWRAM 0x0203F2FF), which goes into his record at every store
 * (src/aria/crossing.c soma_native_store: aria_dg_status while he plays; while she plays, its bit 0 ORed into the
 * record's byte). Aria's own item sound, the box "Station: Charged Swing", Aria's flag set as for every take. */
#define DG_ST8         (*(volatile u8 *)0x0203F2FFu)
static void pk_swing_take(u8 *e, u32 f)
{
    u32 id = TEXT_FIRST + 32 + U_SWING;
    e[0x59] |= 8;
#ifndef SM_PK_MUT_SWING_LOST             /* the foreign-swing check's breakage: the castle's swing is lost, as before */
    DG_ST8 |= 1;
#endif
    PK8(0x2B) = (u8)U_SWING;
    if (!(PK8(0) & 4))
        sm_aria_play_song(SND_ARIA_ITEM);
    if (!(PK8(0) & 2)) {
        sm_aria_item_box(id);
        PK16(0x2E) = (u16)id;
    }
    if (f && !(e[0x0B] & 2))
        FLAGS[f >> 5] |= 1u << (f & 31);
    pk_free_cell(e);
    PK16(8)++;
    PK16(0x0A) = (u16)f;
    PK8(0x0C) = (u8)U_SWING;
}
#endif

void sm_pk_touch(u8 *e)
{
    u32 up = pk_item(e), f = *(volatile u16 *)(e + 0x30);
    const volatile s16 *ti;
    if (e[0x59] & 8)
        return;
#if AOF_ONE_POOL
    if (e[0x0A] & PK_DROP) {
        if (!up || (pk_her() && !VIS8(4)))
            return;                      /* not yet (she is not built this frame): it waits */
        if (!sm_drop_claim(e)) {         /* drops.c: a copy of it was taken already: it goes, giving nothing */
            e[0x59] |= 8;
            pk_free_cell(e);
            return;
        }
    }
    if (up == U_SWING) {                 /* lane D, 2026-11-22: his charged swing, whoever takes it */
        pk_swing_take(e, f);
        return;
    }
    if (up && (!pk_her() || PK_METROID(up) || fr_level(up) >= 0)) {   /* R2: keycards are the station's too */
        pk_foreign_take(e, up, f);
        return;
    }
#endif
    if (!up || !pk_her() || !VIS8(4)) {
        pk_hand_back(e);
        return;
    }
    e[0x59] |= 8;                        /* as sub_080441F8 does first: the pickup goes at the end of the frame */
    ti = (const volatile s16 *)*(const volatile u32 *)sm_pk_mars[3];   /* MARS's TankIncrements: missile tank,
                                                                          energy tank, power bomb tank, missile data,
                                                                          power bomb data */
    if (up == U_ENERGY_TANK)
        sm_life_pickup(1, 0, 0, ti[1]);
    else if (up == U_MISSILE_TANK)
        sm_life_pickup(2, 0, 0, ti[0]);
    else if (up == U_PB_TANK)
        sm_life_pickup(3, 0, 0, ti[2]);
    else
        sm_life_pickup(0, up_word[up], up_mask[up], up == U_MISSILES ? ti[3] : up == U_POWER_BOMBS ? ti[4] : 0);
    if (!(PK8(0) & 4)) {
        if (up >= U_MISSILE_TANK) {
            sm_snd_request(SND_POPUP);
            PK16(0x20)++;
        } else {
            sm_aria_play_song(SONG_PAUSE_BGM);
            PK8(2) = 1;
            PK8(0x22) = 0;
            sm_snd_request(SND_JINGLE);
            PK16(0x1E)++;
        }
    }
    if (!(PK8(0) & 2)) {
#if AOF_ONE_POOL && !defined(SM_PK_MUT_FMSG_NAME)
        if (fmsg_entry(up)) {           /* batch 16 (the lead, 2026-11-27: "Yes, same box"): her own take shows the
                                         * same two-line box of the vanilla message as his (src/aria/fmsg.c) */
            fmsg_ask(up);
            PK16(0x1C) = (u16)(0xF000 | up);
        } else
#endif
        {
            sm_aria_item_box(TEXT_FIRST + up);
            PK16(0x1C) = (u16)(TEXT_FIRST + up);
        }
    }
#ifndef SM_PK_MUT_NO_FLAG                /* the check's deliberate breakage: the flag is not set, so it comes back */
    if (f && !(e[0x0B] & 2))             /* as sub_080441F8 sets it (cvaos 0x08044508) */
        FLAGS[f >> 5] |= 1u << (f & 31);
#endif
#ifndef SM_PK_MUT_NO_SOUL
    if ((e[0x0A] & 0x80) && f < 256 && (sm_pk_table[f] & PK_SOUL_TOO)) {
        u8 *soul;
        PK8(1) = 1;                      /* Aria's own create, let through by the gate */
        soul = sm_aria_drop_soul(*(volatile s16 *)(e + 0x42), *(volatile s16 *)(e + 0x46) + 8, e[0x36],
                                 *(volatile s16 *)(e + 0x32), 0);
        PK8(1) = 0;
        if (soul) {
            *(volatile u16 *)(soul + 0x30) = 0;
            PK8(0x24)++;                 /* souls let out with an item */
        }
    }
#endif
    pk_free_cell(e);
    PK16(8)++;
    PK16(0x0A) = (u16)f;
    PK8(0x0C) = (u8)up;
}

/* sound.c sm_snd_frame, after it has started this frame's sounds: once the item jingle no longer plays on Aria's
 * five-track player, Aria's music goes on from where it was paused. */
void sm_pk_sound_frame(u32 jingle_playing)
{
    /* Aria's MPlayStart leaves the player's status word at 0 and its driver sets the track bits at its next tick
     * (cvaos m4a.c, read), so on the frame the jingle starts it does not read as playing yet: it is waited for. */
    if (PK8(2) == 1) {
        if (jingle_playing) {
            PK8(2) = 2;
            return;
        }
        if (++PK8(0x22) < 8)
            return;
    } else if (PK8(2) != 2 || jingle_playing)
        return;
    PK8(2) = 0;
    PK8(0x22) = 0;
    sm_aria_play_song(SONG_GO_BGM);
    PK8(0x1B)++;
}
#endif
