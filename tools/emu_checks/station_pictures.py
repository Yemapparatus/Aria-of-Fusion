"""The station's pictures, room by room (lane G, batch 16; docs/design/m14-foreign-items.md 15).

The lead's playtest of release 344b (00-lead-directives.md, 2026-11-27, seed AOF1-zKqLNrEwtDQwNjI3NzO0NDE1NNapVkpOLC7J
SY0vSMxJLSlJVbJSKq7MLcjIz6tUqtVRMjYxSVKKBQA):

> * There was a bad cansiter graphic in the following rooms: Arachnus arena, Under lava in Sector 1, above lava in
>   Sector 3 bottom right corner
> * The yellow keycard in Zazabi speedway appeared red
> * The Metroid in Crumble City top had wrong colors

Every station room of a seed is loaded by Fusion's own room load (a door of the room) with Samus the hero (in the one
item pool the pictures are the same for either hero), and every tank spot of the room (MARS's minor locations) is
judged against what the games themselves draw, read from the image's own data:

  MARS's item (a minor spot holding one of MARS's items: the spoiler's line, MARS's minor table): its room tank slot
      holds one of the four frames of MARS's own graphics of the item (@TankTiles, the pointer in UpdateTankAnimation's
      pool, MARS address 0x08069AF8), its RoomTanks sprite is the item's, and the BG palette row its block's metatile
      names (MARS's alternate metatile 0x53 + k for the items of its second palette, TankPalettes 1, tank-majors.s;
      the tank's own metatile else) holds, at every index those frames use, the colour the room's tileset loads there
      (sTilesetEntries' palette in the image, rows 2-15): MARS's own colours (the keycard's yellow, the Metroid's
      green). A hidden spot's second-palette row is judged too; a hidden spot of the first palette is not (its block is
      not a tank yet).
  Aria's icon (an item, weapon, armour or accessory of Soma's at a minor spot): the slot's tiles drawn in the row
      metatile 0x53 + k names show Aria's own icon (Aria's icon table and sheets in the image's Aria half: the icon
      id of the thing, cvaos sub_0801232C's cut) in Aria's own OBJ row 6, pixel for pixel; where one of MARS's items
      of that row stands in the room too, the row cannot hold both: MARS's item must be exact and the icon's colours
      exact as far as the free indices go (at least min(its colours, the indices MARS's items leave)).
  A canister (a soul, or the Charged Swing): where the room's sprites leave a graphics slot (the set's sprites, their
      graphics lengths, sSpritesGraphicsLength; a boss's run-time loads while the boss lives, below; the box's second
      slot where the set holds the box), it stands whole: five OAM entries on the spot's foot in one slot, rendered from
      OAM, OBJ VRAM and the palette, equal to Aria's own canister (its body, Aria's common sheet column 9, rows 8-11,
      the left half flipped, in Aria's OBJ row 8; its soul, cells 5-6 x 9-10, 2 px to a side and one row down, flipped
      on the right, in the row of its kind: red 7, blue 6, yellow 8, ability 9; all from the image's Aria half), pixel
      for pixel. Where no slot is left, the spot's BG picture is the canister (its picture in the station's table).
      A hidden spot is revealed for the look (its BG1 block written as MARS's RevealTank writes it).
  Major spots: drawn by MARS's own Core-X or ability sprites; listed, not judged.

The boss's loads (mf SpriteLoadGfx(id, 0, ...) by a few sprites: the Chozo statue, a Core-X forming its boss, the
bosses' Core-X) count while a primary sprite of the loader's or the loaded sprite's id lives (the same list as
src/soma/pickups.c SET_LOADS, read in mf by lane PC).

Checks:
  station-pictures-lead   seed 1's SeedSpec with the lead's rooms as the lead's seed holds them (the items moved in:
        Arachnus Arena's Energy Tank Bat; Lava Lake Cockatrice, Siren, Ancient Book 3; Sova Processing Man-Eater,
        Biphron; Zazabi Speedway the Level 3 keycard, Disc Armor; Crumble City an Infant Metroid, Rune Ring), for Samus
        (New as Samus) and Soma (New as Soma, the probe's hand-over to the station); Arachnus's arena also with MARS's
        major-location bit of Arachnus set (MiscProgress +8 bit 1, as after the fight): its canister whole. Before the
        fight its arena leaves no slot (the formation takes all eight): the BG picture, allowed.
  station-pictures-sweep  every station location of seeds 1 and 2 (the generator's SeedSpecs), Samus; the table of all
        rooms is build/test/station-pictures-sweep/table.txt.

Mutations (STATION_PICTURES_MUTATE=<name>, image defines):
  row     SOMA_MUT_PK_ROW_OVER         Aria's row 6 over the whole spare row, as before: Zazabi's keycard and Crumble
                                        City's Metroid in Aria's colours.
  one     SOMA_MUT_PK_ONE_CANISTER     one canister a room whole, as before: Lava Lake's Siren and Sova Processing's
                                        Man-Eater show the BG picture with a slot free.
  static  SOMA_MUT_PK_LOADERS_STATIC   a boss's loads counted for good, as before: Arachnus's arena after the fight
                                        leaves its canister no slot.
Emulator: mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py.
"""
import json
import os
import struct

from . import _common as C
from . import drops as D
from . import soma_canisters as K
from . import soma_quarantine_bay as Q
from .foreign_items import aria_in_play
from .soma_pickup_pictures import DIMS, aria_rows, render, tile_px, pic_px

import build_combined  # noqa: E402
import layout  # noqa: E402
import soma_pickups as SP  # noqa: E402
from rando.gen import core as gen_core  # noqa: E402
from rando.gen import data as gen_data  # noqa: E402

BASE = "mars-demo"                       # what must be present: MARS's base patch, its patcher, its packages
MINORS_PTR, MINOR_SIZE = 0x087FF004, 16  # MARS address: the minor locations (+0 area, +1 room, +3 x, +4 y, +5 item,
                                         # +6 sprite)
ANIM_POOL_TILES = 0x08069AF8             # MARS UpdateTankAnimation's pool: @TankTiles (0x200 an item graphic)
TILESETS = 0x083BF888                    # mf sTilesetEntries: 0x14 bytes, +4 the palette (BG rows 2-15)
COMMON_TILES_PAL = 0x083734D0            # mf sCommonTilesPal (BG rows 0-2 at every room load; found by its colours:
                                         # tools/spikes/station-pictures/common_rows.py; the same in the MARS bases)
GFX_LEN = 0x082E4A50                     # mf sSpritesGraphicsLength (by sprite id - 0x10)
ROOM_TANKS = 0x030053DC                  # MARS RoomTanks: 3 x {delay, frame, location index, sprite}
TILEMAP_PTR = 0x03004DDC                 # MARS TilemapAndClipdataPtrs +0: the metatiles (4 u16 each)
LAYERS = 0x03000084                      # MARS LevelLayers (BG1: u32 data +8, u16 stride +0xC)
ROOM_TILESET = 0x030000A4                # mf gCurrentRoomEntry.tilesetNumber
CAMERA, BG1_POS = 0x03000124, 0x03001228  # mf gCamera (x, prevX, y), gBg1XPosition and gBg1YPosition
SPRITES, SPR = 0x03000140, 0x38          # mf gSpriteData: +0 status, +0x1D id, +0x2A bit 7 a secondary sprite
SET_IDS, SET_SLOTS = 0x03000680, 0x0300068F
MISC_MAJORS = 0x030006B4                 # MARS MiscProgress +8: the major locations taken (bit 1 Arachnus)
SLOT_VRAM, OBJ_VRAM = 0x06004A00, 0x06010000
CN, PX = 0x03006500, 0x03006660          # src/soma/pickups.c struct Cn (+0 on, +1 slot, +2 k), struct Px
ALT_META = 0x53
DEBUG_ID, BANNER_ID = 0x10, 0x21
REVEAL_BL = 0x0806AEC4                   # MARS tank-majors.s: .org 0806AEC4h, bl RevealTank
TANK_SPRITES = 36                        # MARS UpgradeSprite_END
MARS_SPRITES = ("EMPTY", "LEVEL_0", "MISSILES", "MORPH_BALL", "CHARGE_BEAM", "LEVEL_1", "BOMBS", "HI_JUMP",
                "SPEED_BOOSTER", "LEVEL_2", "SUPER_MISSILES", "VARIA_SUIT", "LEVEL_3", "ICE_MISSILES", "WIDE_BEAM",
                "POWER_BOMBS", "SPACE_JUMP", "PLASMA_BEAM", "GRAVITY_SUIT", "LEVEL_4", "DIFFUSION_MISSILES",
                "WAVE_BEAM", "SCREW_ATTACK", "ICE_BEAM", "MISSILE_TANK", "ENERGY_TANK", "POWER_BOMB_TANK",
                "ANONYMOUS", "SHINY_MISSILE_TANK", "SHINY_POWER_BOMB_TANK", "INFANT_METROID")
# The sprites that load another sprite's graphics into graphics slot 0 on at run time (src/soma/pickups.c SET_LOADS)
SET_LOADS = ((0x52, 0x56), (0x3F, 0x3A), (0x44, 0x4B), (0x3A, 0x3F), (0x54, 0x58), (0xCE, 0x48), (0xCB, 0x49),
             (0xCC, 0xCB), (0xA6, 0x45), (0x53, 0x57), (0xC1, 0xC2), (0x55, 0x59), (0xC3, 0xC4), (0x4D, 0xC9))
KIND_ROW = {4: 7, 5: 6, 6: 8, 7: 9}      # the station table's soul kinds (red, blue, yellow, ability) -> Aria's row
PIC_CANISTER = 0xF0
COMMON_SHEET = 0x081C15F8                # Aria's common sheet's tiles (tools/soma_pickups.py)
ICON_KIND = {1: "item", 2: "weapon", 3: "armor"}
SEEDS = (1, 2)
# The lead's rooms as the lead's seed holds them (its SeedSpec, data version 344bdc01f5aded68): location label -> the
# item's kind and id (Bat, Cockatrice, Siren, Ancient Book 3, Man-Eater, Biphron, the Level 3 keycard, Disc Armor, an
# Infant Metroid, Rune Ring)
LEAD = {
    "Arachnus Arena - Pickup (Energy Tank)": ("red soul", "aria.502"),
    "Lava Lake - Pickup (Missile Tank on Cliffside)": ("red soul", "aria.516"),
    "Lava Lake - Pickup (Missile Tank in Lava)": ("red soul", "aria.50b"),
    "Lava Lake - Pickup (Missile Tank on Platform)": ("item", "aria.21c"),
    "Sova Processing - Pickup (Energy Tank)": ("red soul", "aria.51b"),
    "Sova Processing - Pickup (Missile Tank)": ("red soul", "aria.525"),
    "Zazabi Speedway - Pickup (Power Bomb Tank)": ("keycard", "fusion.L3Locks"),
    "Zazabi Speedway - Pickup (Hidden Missile Tank)": ("red soul", "aria.51e"),
    "Crumble City - Pickup (Energy Tank)": ("metroid", None),
    "Crumble City - Pickup (Power Bomb Tank)": ("armor", "aria.429"),
}
ARACHNUS = (0, 38)
MUTATIONS = {"row": "SOMA_MUT_PK_ROW_OVER", "one": "SOMA_MUT_PK_ONE_CANISTER", "static": "SOMA_MUT_PK_LOADERS_STATIC"}


def _unavailable():
    return C.base_unavailable(BASE)


def u16s(b, a, n):
    return list(struct.unpack_from("<%dH" % n, b, a - 0x08000000))


def u32(b, a):
    return struct.unpack_from("<I", b, a - 0x08000000)[0]


def tank_palettes(img):
    """MARS's TankPalettes in the image (36 bytes, 1 = the item graphic is drawn in the tileset's spare row), read
    where MARS's RevealTank loads it: the BL at 0x0806AEC4, then the function's first pc-relative literal that points
    into the ROM at 36 bytes of 0 and 1 (tools/spikes/station-pictures/tank_palettes.py)."""
    h = lambda a: struct.unpack_from("<H", img, a - 0x08000000)[0]  # noqa: E731
    b0, b1 = h(REVEAL_BL), h(REVEAL_BL + 2)
    off = ((b0 & 0x7FF) << 12) | ((b1 & 0x7FF) << 1)
    f = REVEAL_BL + 4 + (off - 0x800000 if off & 0x400000 else off)
    for i in range(32):
        ins = h(f + 2 * i)
        if ins & 0xF800 != 0x4800:
            continue
        lit = u32(img, ((f + 2 * i + 4) & ~3) + ((ins & 0xFF) << 2))
        if 0x08000000 <= lit < 0x0A000000 and all(v <= 1 for v in img[lit - 0x08000000:lit - 0x08000000 + 36]):
            return bytes(img[lit - 0x08000000:lit - 0x08000000 + TANK_SPRITES])
    raise RuntimeError("MARS's TankPalettes was not found through RevealTank")


def seed_spec(seed):
    r = gen_core.generate({}, seed, gen_data.load_dir())
    return json.loads(r.spec_json())


def lead_spec():
    """Seed 1 with the lead's rooms' items (LEAD) moved in: each swapped with a station location, else a castle
    pickup, of seed 1 holding the same item (by its id; an Infant Metroid by its kind), so that every count stays the
    seed's and no drop slot gets a thing of another kind; with none, the item is written there (a second copy)."""
    spec = seed_spec(1)
    locs = spec["locations"]
    by_label = {x["label"]: x for x in locs}
    for label, (kind, iid) in LEAD.items():
        here = by_label[label]
        pred = (lambda x: x["item"]["kind"] == "metroid") if kind == "metroid" else (lambda x: x["item"]["id"] == iid)
        there = here if pred(here) else None
        for engine in ("fusion", "aria"):
            there = there or next((x for x in locs if pred(x) and x["ref"].get("engine") == engine
                                   and "enemy" not in x["ref"] and x["label"] not in LEAD), None)
        if there is None:
            # the integration of batch 16 (lane I3): seed 1 changed with lanes R and V (the link table's rule, the
            # vampire Metroid), and now holds Disc Armor at an enemy's drop alone; as the docstring says, the item is
            # then written there, a second copy of the one the seed holds anywhere
            src = next((x for x in locs if pred(x)), None)
            if src is None:
                raise RuntimeError("seed 1 holds no %r to move to %s" % (iid or kind, label))
            here["item"] = dict(src["item"])
            native = "samus" if here["ref"].get("engine") == "fusion" else "soma"
            here["foreign"] = here["item"]["hero"] not in (native, "world")
            continue
        if there is not here:
            here["item"], there["item"] = there["item"], here["item"]
            here["foreign"], there["foreign"] = there["foreign"], here["foreign"]
    return spec


def build(check, tag, spec, mut):
    d = os.path.join(C.out_dir(check), "image-" + tag)
    opts = {"test_hooks": "hero-probe"}
    if mut:
        opts["defines"] = {MUTATIONS[mut]: 1}
    info = build_combined.rando_build(d, seedspec=spec, **opts)
    with open(os.path.join(d, "combined.gba"), "rb") as f:
        img = f.read()
    return os.path.join(d, "combined.gba"), img, info


class Image:
    """The image's own data the judgement reads: MARS's minor table and item graphics, the station's table, Aria's
    icons, canister and rows (the image's Aria half), the tilesets' palettes."""

    def __init__(self, img, info):
        self.img = img
        self.delta = layout.load().aria_delta
        sym = {k: int(v, 16) for k, v in info["seed"]["symbols"].items()}
        self.count = u32(img, sym["soma_pk_count"])
        self.pk_minor, self.pk_things, self.pk_pic = sym["soma_pk_minor"], sym["soma_pk_things"], sym["soma_pk_pic"]
        self.minors = u32(img, MINORS_PTR) - 0x08000000
        self.tank_tiles = u32(img, ANIM_POOL_TILES)
        self.rows = aria_rows(img, self.delta)
        self.tank_palettes = tank_palettes(img)

    def alt(self, spr):
        """MARS draws item graphic spr in the tileset's spare row (its TankPalettes byte is 1)."""
        return spr < len(self.tank_palettes) and self.tank_palettes[spr] == 1

    def minor(self, idx):
        return self.img[self.minors + MINOR_SIZE * idx:self.minors + MINOR_SIZE * (idx + 1)]

    def minor_index(self, area, room, x, y):
        for i in range(256):
            e = self.minor(i)
            if (e[0], e[1], e[3], e[4]) == (area, room, x, y):
                return i
        return None

    def things(self, idx):
        if idx >= self.count:
            return []
        first, n = self.img[self.pk_minor - 0x08000000 + 2 * idx], self.img[self.pk_minor - 0x08000000 + 2 * idx + 1]
        a = self.pk_things - 0x08000000 + 2 * first
        return [(self.img[a + 2 * i], self.img[a + 2 * i + 1]) for i in range(n)]

    def pic(self, idx):
        return self.img[self.pk_pic - 0x08000000 + idx] if idx < self.count else 0

    def frames(self, spr):
        a = self.tank_tiles - 0x08000000 + 0x200 * spr
        return [bytes(self.img[a + 0x80 * n:a + 0x80 * (n + 1)]) for n in range(4)]

    def used(self, spr):
        m = 0
        for fr in self.frames(spr):
            for b in fr:
                m |= 1 << (b & 15) | 1 << (b >> 4)
        return m & ~1

    def tileset_row(self, tileset, row):
        """BG row `row` as a room's load leaves it (mf room.c: the tileset's 14 rows into rows 2-15, then
        sCommonTilesPal's three into rows 0-2)."""
        if row < 3:
            return u16s(self.img, COMMON_TILES_PAL + 32 * row, 16)
        pal = u32(self.img, TILESETS + 0x14 * tileset + 4)
        return u16s(self.img, pal + 32 * (row - 2), 16)

    def icon(self, kind, n):
        """Aria's own icon of the thing (its id from Aria's table, its tiles cut as cvaos sub_0801232C cuts them)."""
        base, size = SP.ICON_TABLES[ICON_KIND[kind]]
        icon = self.img[base + self.delta - 0x08000000 + size * n + 2]
        q = icon - 1
        s = SP.ICON_SHEETS[q >> 6] + self.delta - 0x08000000 + 4 + (((q & 63) >> 3) << 10) + ((q & 7) << 6)
        return icon, pic_px(bytes(self.img[s:s + 0x40] + self.img[s + 0x200:s + 0x240]))

    def aria_canister(self, row, dx):
        """Aria's canister as it stands (cvaos sub_08044980; its sway measured in 00-05 by soma-pickup-pictures): a
        20 x 32 canvas from 2 px left of its body, colours (BGR555) or None."""
        sheet = COMMON_SHEET + self.delta - 0x08000000
        cell = lambda r, c: tile_px(self.img[sheet + 0x20 * (16 * r + c):sheet + 0x20 * (16 * r + c) + 32])  # noqa
        body = [px for r in (8, 9, 10, 11) for px in cell(r, 9)]
        soul = [[0] * 16 for _ in range(16)]
        for r in (0, 1):
            for c in (0, 1):
                t = cell(5 + r, 9 + c)
                for y in range(8):
                    soul[8 * r + y][8 * c:8 * c + 8] = t[y]
        canvas = [[None] * 20 for _ in range(32)]
        for y in range(32):
            for x in range(16):
                v = body[y][7 - x] if x < 8 else body[y][x - 8]
                if v:
                    canvas[y][x + 2] = self.rows[8][v] & 0x7FFF
        for y in range(16):
            for x in range(16):
                v = soul[y][15 - x] if dx > 0 else soul[y][x]
                if v:
                    canvas[y + 1][x + 2 + dx] = self.rows[row][v] & 0x7FFF
        return canvas


def live_loaders(t, img, ids):
    """The slots a boss's run-time loads take while the loader or the loaded sprite lives (a primary sprite)."""
    alive = set()
    for i in range(24):
        a = SPRITES + SPR * i
        if t.read(a, 16) & 1 and not t.read(a + 0x2A, 8) & 0x80:
            alive.add(t.read(a + 0x1D, 8))
    used = 0
    for sid in ids:
        for a, b in SET_LOADS:
            if a == sid and (a in alive or b in alive):
                used |= (1 << min(8, (u32(img, GFX_LEN + 4 * (b - 0x10)) + 0x7FF) >> 11)) - 1
    return used


def free_slots(t, img):
    """The graphics slots the room's sprites leave free: the set's (K.set_usage), a live boss's loads; and the box's
    second slot where the set leaves none but holds the box (src/soma/pickups.c cn_choose)."""
    used, banner, ents = K.set_usage(t, img)
    used |= live_loaders(t, img, [e[0] for e in ents])
    free = [s for s in range(8) if not used >> s & 1]
    if not free:
        b = next((s for s in range(7) if banner >> s & 1), None)
        if b is not None:
            free = [b + 1]
    return free, used


def obj_parts(t, slot):
    oam = bytes(t.mem(0x07000000, 1024))
    parts = []
    for i in range(128):
        a0, a1, a2 = (oam[i * 8 + k] | oam[i * 8 + k + 1] << 8 for k in (0, 2, 4))
        if (a0 & 0x300) == 0x200 or not (0x200 + 0x40 * slot <= (a2 & 0x3FF) < 0x240 + 0x40 * slot):
            continue
        x, y = a1 & 0x1FF, a0 & 0xFF
        parts.append({"i": i, "x": x - 512 if x >= 256 else x, "y": y - 256 if y >= 160 else y,
                      "w": DIMS[a0 >> 14][0][a1 >> 14], "h": DIMS[a0 >> 14][1][a1 >> 14], "tile": a2 & 0x3FF,
                      "pal": a2 >> 12, "hflip": (a1 >> 12) & 1})
    return parts


def look_at(t, bx, by):
    """Samus two blocks to the left of block (bx, by), the camera on it, four frames."""
    t.write(Q.F_X, 16, max(32, bx * 64 - 2 * 64))
    t.write(Q.F_Y, 16, by * 64 + 63)
    cx, cy = max(0, bx * 64 + 32 - 120 * 4), max(0, by * 64 + 32 - 80 * 4)
    for a, v in ((CAMERA, cx), (CAMERA + 2, cx), (CAMERA + 4, cy), (BG1_POS, cx), (BG1_POS + 2, cy)):
        t.write(a, 16, v)
    t.run(4)


def judge_room(t, I, area, room, locs, P, tag):
    """Every tank spot of the loaded room. Returns the table's rows."""
    img = I.img
    tm = t.read(TILEMAP_PTR, 32)
    data, stride = t.read(LAYERS + 8, 32), t.read(LAYERS + 0xC, 16)
    tileset = t.read(ROOM_TILESET, 8)
    tanks = [tuple(t.mem(ROOM_TANKS + 4 * k, 4)) for k in range(3)]
    pal = bytes(t.mem(0x05000000, 512))
    row_of = lambda meta: t.read(tm + 8 * meta, 16) >> 12  # noqa: E731
    bg_row = lambda r: [pal[32 * r + 2 * i] | pal[32 * r + 2 * i + 1] << 8 for i in range(16)]  # noqa: E731
    block = lambda x, y: t.read(data + 2 * (y * stride + x), 16)  # noqa: E731
    # MARS's items of the spare row standing in the room, and the indices they hold
    owned = 0
    for k in range(3):
        idx, spr = tanks[k][2], tanks[k][3]
        if idx == 0xFF or I.pic(idx):
            continue
        e = I.minor(idx)
        if I.alt(spr) and block(e[3], e[4]):          # hidden or not, untaken
            owned |= I.used(spr)
    rows = []
    for loc in locs:
        ref, item = loc["ref"], loc["item"]
        r = {"spec": tag.split()[0], "room": "%d/%d" % (area, room), "label": loc["label"], "item": item["name"],
             "kind": item["kind"]}
        rows.append(r)
        idx = I.minor_index(area, room, ref["block_x"], ref["block_y"])
        k = next((k for k in range(3) if tanks[k][2] == idx), None) if idx is not None else None
        if k is None:
            r.update(drawn="no tank slot", ok=False)
            P.append("%s %s: no room tank slot holds MARS minor location %r (%r)" % (tag, loc["label"], idx, tanks))
            continue
        bx, by = ref["block_x"], ref["block_y"]
        vis = block(bx, by)
        r["slot"] = k
        code = I.pic(idx)
        if not code:                                  # MARS's own item
            spr = tanks[k][3]
            want_spr = MARS_SPRITES.index(item["mars"]) if item.get("mars") in MARS_SPRITES else None
            tiles = bytes(t.mem(SLOT_VRAM + 0x80 * k, 0x80))
            alt = I.alt(spr)
            meta = ALT_META + k if alt else vis
            row = row_of(meta) if alt or 0x40 <= vis < 0x50 else None
            r.update(drawn="MARS %s" % (MARS_SPRITES[spr] if spr < len(MARS_SPRITES) else spr),
                     palette="alt" if alt else "tank")
            bad = []
            if want_spr is not None and spr != want_spr:
                bad.append("RoomTanks sprite %d, the item's %d" % (spr, want_spr))
            if tiles not in I.frames(spr):
                bad.append("its tiles are not MARS's frames of sprite %d" % spr)
            if row is not None:
                got, want = bg_row(row), I.tileset_row(tileset, row)
                wrong = [i for i in range(1, 16) if I.used(spr) >> i & 1 and got[i] & 0x7FFF != want[i] & 0x7FFF]
                r["row"] = row
                if wrong:
                    bad.append("row %d's colours %r are not the tileset's (MARS's) %r" % (
                        row, ["%04X" % got[i] for i in wrong], ["%04X" % want[i] for i in wrong]))
            else:
                r["row"] = "hidden"
            r["ok"] = not bad
            if bad:
                r["wrong"] = bad
                P.append("%s %s (%s): %s" % (tag, loc["label"], item["name"], "; ".join(bad)))
            continue
        things = I.things(idx)
        if code < PIC_CANISTER:                       # Aria's icon
            kind, n = things[0]
            icon, want_px = I.icon(kind, n)
            got_px = pic_px(bytes(t.mem(SLOT_VRAM + 0x80 * k, 0x80)))
            row = row_of(ALT_META + k)
            got_row = bg_row(row)
            want_row = I.rows[6]
            colours = {want_px[y][x] for y in range(16) for x in range(16)} - {0}
            exact_c = {c for c in colours
                       if all(got_row[got_px[y][x]] == want_row[c] for y in range(16) for x in range(16)
                              if want_px[y][x] == c)}
            wrong = sum(1 for y in range(16) for x in range(16)
                        if (want_px[y][x] == 0) != (got_px[y][x] == 0)
                        or want_px[y][x] and got_row[got_px[y][x]] != want_row[want_px[y][x]])
            r.update(drawn="Aria icon %d" % icon, row=row, colours=len(colours), exact=len(exact_c),
                     wrong_pixels=wrong)
            free = 15 - bin(owned).count("1")
            if owned:
                r["shares_row_with_mars"] = True
                ok = all((want_px[y][x] == 0) == (got_px[y][x] == 0) for y in range(16) for x in range(16)) \
                    and len(exact_c) >= min(len(colours), free)
            else:
                ok = wrong == 0
            r["ok"] = ok
            if not ok:
                P.append("%s %s (%s): Aria's icon %d drawn with %d wrong pixels, %d of its %d colours exact (row %d)"
                         % (tag, loc["label"], item["name"], icon, wrong, len(exact_c), len(colours), row))
            continue
        # a canister
        kinds = [KIND_ROW[kd] for kd, _ in things if kd in KIND_ROW] or [{0: 7, 1: 6, 2: 8, 3: 9}[code - PIC_CANISTER]]
        cn = bytes(t.mem(CN, 0x10))
        free, used = free_slots(t, img)
        hidden = vis != ALT_META + k
        if hidden:                                    # revealed for the look, as RevealTank would
            t.write(data + 2 * (by * stride + bx), 16, ALT_META + k)
        look_at(t, bx, by)
        cn = bytes(t.mem(CN, 0x10))
        r.update(hidden=hidden, free=free)
        if cn[1] >= 8:
            r["drawn"] = "BG picture (no slot)"
            bg = bytes(t.mem(SLOT_VRAM + 0x80 * k, 0x80))
            r["ok"] = not free and any(bg)
            if not r["ok"]:
                P.append("%s %s (%s): the canister is not whole (Cn slot 0x%02X) though slots %r are free%s" % (
                    tag, loc["label"], item["name"], cn[1], free, "" if any(bg) else "; its BG picture blank"))
            continue
        slot = cn[1]
        # where its block is on the screen (the camera may have moved by a few pixels since the frame was drawn: the
        # entries are found near it and their own place is judged against each other and the block within 16 px)
        cam = (t.read(BG1_POS, 16) >> 2, t.read(BG1_POS + 2, 16) >> 2)
        ex, ey = bx * 16 - cam[0], (by + 1) * 16 - 32 - cam[1]
        parts = [p for p in obj_parts(t, slot) if ex - 24 <= p["x"] <= ex + 40 and ey - 20 <= p["y"] <= ey + 36]
        r.update(drawn="whole, slot %d" % slot, entries=len(parts))
        bad = []
        if slot not in free:
            bad.append("slot %d is not free (free %r)" % (slot, free))
        if any(t.mem(SLOT_VRAM + 0x80 * k, 0x80)):
            bad.append("its BG picture is not blank")
        body = [p for p in parts if (p["w"], p["h"]) == (8, 16)]
        souls = [p for p in parts if (p["w"], p["h"]) == (16, 16)]
        if len(parts) != 5 or len(body) != 4 or len(souls) != 1 or any(p["pal"] != 8 + slot for p in parts):
            bad.append("%d entries near its block (rows %r)" % (len(parts), [p["pal"] for p in parts]))
        else:
            soul = souls[0]
            x0, y0 = min(p["x"] for p in body), min(p["y"] for p in body)
            dx = soul["x"] - x0
            if abs(x0 - ex) > 16 or abs(y0 - ey) > 16 or soul["i"] > min(p["i"] for p in body) \
                    or sorted((p["x"] - x0, p["y"] - y0, p["hflip"]) for p in body) != [(0, 0, 1), (0, 16, 1), (8, 0, 0),
                                                                                        (8, 16, 0)] \
                    or soul["y"] - y0 != 1 or dx not in (-2, 2) or soul["hflip"] != (dx > 0):
                bad.append("its entries are not a canister on its block: %r (the block at %r)" % (parts, (ex, ey)))
            vram, opal = bytes(t.mem(OBJ_VRAM, 0x8000)), bytes(t.mem(0x05000200, 512))
            ours = render(parts, vram, lambda p, c: (opal[32 * p["pal"] + 2 * c] | opal[32 * p["pal"] + 2 * c + 1] << 8)
                          & 0x7FFF, x0 - 2, y0, 20, 32)
            wrong_k = None
            for krow in kinds:
                aria = I.aria_canister(krow, dx)
                wrong = sum(1 for yy in range(32) for xx in range(20) if aria[yy][xx] != ours[yy][xx])
                if wrong == 0:
                    wrong_k = 0
                    r["soul_row"] = krow
                    break
                wrong_k = wrong if wrong_k is None else min(wrong_k, wrong)
            r["wrong_pixels"] = wrong_k
            if wrong_k:
                bad.append("%d pixels differ from Aria's canister in the rows of its kinds %r" % (wrong_k, kinds))
        r["ok"] = not bad
        if bad:
            r["wrong"] = bad
            P.append("%s %s (%s): %s" % (tag, loc["label"], item["name"], "; ".join(bad)))
    return rows


def session(img_path, img, info, spec, out, hero, P, tag, rooms=None, arachnus_beaten=False):
    I = Image(img, info)
    by_room = {}
    for loc in spec["locations"]:
        ref = loc["ref"]
        if ref.get("engine") == "fusion" and ref.get("mars") == "minor":
            by_room.setdefault((ref["area"], ref["room"]), []).append(loc)
    majors = [loc for loc in spec["locations"] if loc["ref"].get("engine") == "fusion" and loc["ref"].get("mars")
              == "major"]
    want_rooms = sorted(by_room) if rooms is None else [r for r in sorted(by_room) if r in rooms]
    table = []
    s = D.Session(img_path, info, out, "tmp-%s-%s" % (tag, hero))
    t = s.t
    try:
        s.p.new(soma=(hero == "soma"))
        if hero == "soma":
            aria_in_play(t)
            arr = next(a for a in info["arrivals"]["fusion"]["arrivals"] if a["name"] == "s4-s5-tube-s4")
            s.p.exit_to(int(arr["id"], 16))
        if not s.p.fusion_lit():
            P.append("%s %s: not on the station" % (tag, hero))
            return table
        passes = [(r, False) for r in want_rooms]
        if arachnus_beaten and ARACHNUS in want_rooms:
            passes.append((ARACHNUS, True))
        for (area, room), beaten in passes:
            if beaten:
                t.write(MISC_MAJORS, 32, t.read(MISC_MAJORS, 32) | 2)
            door = K.door_into(img, area, room)
            got = Q.load_room_from(t, area, door)
            if got != [area, room]:
                P.append("%s %s: room %d/%d: Fusion's room load from door %r gave %r" % (tag, hero, area, room, door,
                                                                                        got))
                continue
            t.run(20)
            sub = "%s %s%s" % (tag, hero, " (Arachnus beaten)" if beaten else "")
            rows = judge_room(t, I, area, room, by_room[(area, room)], P, sub)
            for r in rows:
                r["hero"] = hero
                if beaten:
                    r["note"] = "Arachnus beaten"
            table += rows
            t.shot(os.path.join(out, "%s-%s-%d-%02d%s.png" % (tag, hero, area, room, "-beaten" if beaten else "")))
    finally:
        s.close()
    if rooms is None:
        for loc in majors:
            table.append({"spec": tag, "hero": hero, "room": "major", "label": loc["label"],
                          "item": loc["item"]["name"], "kind": loc["item"]["kind"],
                          "drawn": "MARS's own (Core-X or ability sprite): not judged", "ok": None})
    return table


def write_table(out, table):
    lines = ["%-10s %-6s %-6s %-62s %-24s %-14s %-28s %s" % ("spec", "hero", "room", "location", "item", "kind",
                                                             "drawn", "result")]
    for r in table:
        res = "PASS" if r.get("ok") else "-" if r.get("ok") is None else "FAIL: " + "; ".join(r.get("wrong", []))
        extra = ""
        if "exact" in r:
            extra = " (%d/%d colours exact%s)" % (r["exact"], r["colours"], ", shares MARS's row"
                                                  if r.get("shares_row_with_mars") else "")
        lines.append("%-10s %-6s %-6s %-62s %-24s %-14s %-28s %s%s" % (
            r["spec"], r.get("hero", ""), r["room"], r["label"][:62], r["item"][:24], r["kind"][:14],
            str(r.get("drawn", ""))[:28], res, extra))
    with open(os.path.join(out, "table.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")


def station_pictures_lead(check="station-pictures-lead"):
    """The lead's five rooms (the module's docstring), both heroes, and Arachnus's arena after the fight."""
    na = _unavailable()
    if na:
        return na
    out = C.out_dir(check)
    mut = os.environ.get("STATION_PICTURES_MUTATE")
    P = []
    spec = lead_spec()
    img_path, img, info = build(check, "lead", spec, mut)
    rooms = sorted({(x["ref"]["area"], x["ref"]["room"]) for x in spec["locations"] if x["label"] in LEAD})
    table = []
    for hero in ("samus", "soma"):
        table += session(img_path, img, info, spec, out, hero, P, "lead", rooms=rooms, arachnus_beaten=True)
    beaten = [r for r in table if r.get("note") == "Arachnus beaten"]
    if not any(r.get("drawn", "").startswith("whole") for r in beaten):
        P.append("Arachnus's arena after the fight: its canister is not whole (%r)" % [r.get("drawn") for r in beaten])
    write_table(out, table)
    res = {"mutation": mut, "seed_code": spec["seed_code"], "rows": table, "problems": P}
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, {"mutation": mut, "rows": len(table), "problems": P}


def station_pictures_sweep(check="station-pictures-sweep"):
    """Every station location of seeds 1 and 2, Samus; the table."""
    na = _unavailable()
    if na:
        return na
    out = C.out_dir(check)
    mut = os.environ.get("STATION_PICTURES_MUTATE")
    P = []
    table, codes = [], {}
    for seed in SEEDS:
        spec = seed_spec(seed)
        codes[seed] = spec["seed_code"]
        img_path, img, info = build(check, "seed%d" % seed, spec, mut)
        table += session(img_path, img, info, spec, out, "samus", P, "seed%d" % seed)
    write_table(out, table)
    judged = [r for r in table if r.get("ok") is not None]
    res = {"mutation": mut, "seed_codes": codes, "rows": table, "problems": P,
           "summary": {"locations": len(table), "judged": len(judged),
                       "pass": sum(1 for r in judged if r["ok"]),
                       "rooms": len({(r["spec"], r["room"]) for r in judged})}}
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, {"mutation": mut, "summary": res["summary"], "problems": P}


CHECKS = {"station-pictures-lead": station_pictures_lead, "station-pictures-sweep": station_pictures_sweep}
