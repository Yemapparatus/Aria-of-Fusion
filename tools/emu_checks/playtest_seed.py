"""The lead's playtest of R2's seed 1 (2026-11-22; docs/design/m15-playtest-seed.md): the station's pickup pictures and
the castle's item boxes, on the seed's own image (the randomizer's composition with the generator's seed 1, built the
build's way: build_combined.rando_build, which the patcher's image equals byte for byte, rando-equal). MARS's base
patch, its patcher and its packages are needed (SKIP without them, as for the mars-* and rando-* checks). The elevator
note of the same playtest is judged by x-elevators-* (x_crossings.py).

seed-station-pictures  "There are wrong pickup graphics on the station. Morph ball looked like a missile tank, speed
        booster looked like a pb tank. Use the sprites from MARS for those pickups", "There was also a pb tank that
        looked like a missile tank". Every station location of the seed against the item its spoiler names there (the
        spoiler's "Every location" lines, each matched to the SeedSpec's location by the id it ends with):
          image  a minor spot (a tank spot) holding one of MARS's items: MARS's minor table (MARS address 0x087FF004's
                 array) holds that item and MARS's own picture of it (its sprite byte; MARS draws a minor spot by it,
                 tank-majors.s LoadTankGfx); a major spot: MARS's major table holds the item (MARS draws a major by its
                 item); a spot of Soma's or the world's (the station's table draws it): MARS's item there is NONE.
          play   New as Samus, then Fusion's own room load (a door of the room) of every room with a minor spot holding
                 one of MARS's items: the room's tank slot for that spot (MARS RoomTanks, its location index) holds,
                 in BG VRAM 0x06004A00 + 0x80 k, one of the four frames of MARS's own item graphics (@TankTiles, read
                 from UpdateTankAnimation's pool in the image) of the spoiler's item. Pictures of the lead's three
                 spots. Every minor spot of Soma's or the world's too (lane D, 2026-11-23, the lead: "I had an issue
                 where Skula appeared as a missile tank"): its tank slot is drawn by the station's table (struct Px
                 at IWRAM 0x03006660: the slot's bit, his picture's code; a soul's is a canister, 0xF0 on, and so
                 is the Charged Swing's, lane P's ability canister), its
                 RoomTanks sprite the one the table sets (1), and its tiles none of MARS's frames of any item.
seed-castle-boxes  "There was a pb tank pickup in corridor with no text label". In the Castle Corridor (the probe's
        hand-over to bound-00-04-left), for each hero (Soma; Samus made the hero by the probe), every kind of Samus item
        the castle can hold (MARS's upgrades 1-26, the infant Metroid, the Charged Swing, and since lane V the vampire
        Metroid) dropped beside the hero as a drop of ours (pickups.c sm_pk_drop, through the probe's CALL) and taken:
        Aria's box asks for a text id of ours,
        the name the text gate gives for it has no "Samus: " (the lead, 2026-11-22), and Aria's box draws all of it:
        the box's text row (BG0 map row 0x13, screen base 0x0600E000) holds ceil(w / 8) text tiles, w the name's width
        by Aria's own glyph table (the user's ROM, 0x080E2EC0 +1, the table cvaos sub_08040C60 reads), and its last
        text tile has ink. A name too wide for the box's one line wraps over itself (seed 1's "Samus: Power Bomb Tank",
        114 px, drew an empty box): fewer tiles. Pictures of the Power Bomb Tank's box.

Mutations:
  AOF_TEST_MUTATE=check:station-sprite   the seed's image built with MARS's patch data naming no minor picture (as
                                         before lane PC): seed-station-pictures fails at every spot whose vanilla tank
                                         differs from its item.
  AOF_TEST_MUTATE=check:soma-pic         the seed's image built with SOMA_MUT_PK_PIC_HERS (MARS's tank for Samus at
                                         his spots, as before R2): seed-station-pictures fails at his spots.
  PLAYTEST_MUTATE=prefix (SM_PK_MUT_PREFIX and SM_PK_MUT_FMSG_NAME)  "Samus: " back before her names in Soma's
                                         take's one-line box, which batch 16's two-line box replaced for her abilities
                                         and tanks (so the old box is built back too): seed-castle-boxes fails at the
                                         Power Bomb Tank (and at every kind the two-line box should show).
  PLAYTEST_MUTATE=fmsg-name (SM_PK_MUT_FMSG_NAME)  batch 16: Aria's one-line name box again for her abilities and
                                         tanks: seed-castle-boxes fails at each of them.
  Batch 16 (m14-foreign-items.md 14): her abilities and tanks show the castle's two-line box of vanilla Fusion's
  message for either hero (src/aria/fmsg.c): for those kinds the box must come up for that kind with two lines and
  close with A (castle-messages compares the text with the vanilla ROM's); the infant Metroid, the security levels
  and the Charged Swing keep Aria's one-line box, judged as above.
seed-canister-slots (batch 14, m15-playtest-seed.md 7-9): the Charged Swing's canister in Catacombs stands whole, the
        Charge Core Arena's canister keeps out of the Charge Beam Core-X's slots and colours, and a canister with no
        slot shows the whole canister halved; its own docstring has the steps and its three mutations
        (SOMA_CANISTERS_MUTATE=swing, =loaders; AOF_TEST_MUTATE=check:half-canister).
seed-swing-break (batch 15, m15-playtest-seed.md 10): the Charged Swing's canister breaks open as a canister breaks,
        with no soul, in three kinds of room, for both heroes; its own docstring has the steps and its mutation
        (SOMA_SWING_MUTATE=nobreak).
seed-soul-break (batch 16, m15-playtest-seed.md 11): a soul canister breaks open where its room's set leaves no slot,
        with and without the box in the set, for both heroes; mutation SOMA_SOUL_MUTATE=noslot.
Emulator: mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py (the kernel's screen).
"""
import json
import os
import struct
from unittest import mock

from . import _common as C
from . import drops as D
from . import frontend_common as F
from . import samus_pickups as SPK
from . import soma_quarantine_bay as Q
from . import soma_visitor as V
from .foreign_items import aria_in_play
from .soma_life import Play

import build_combined  # noqa: E402
import fusion_doors  # noqa: E402
import projconfig  # noqa: E402
import soma_pickups as SOMA_PK  # noqa: E402
from rando.gen import core as gen_core  # noqa: E402
from rando.gen import data as gen_data  # noqa: E402
from rando.gen import spoiler as gen_spoiler  # noqa: E402

SEED = 1
BASE = "mars-demo"                       # what must be present: MARS's base patch, its patcher, its packages
# MARS's ItemType and ItemSprite (mars_patcher.mf.constants.items; enums.inc Upgrade_* and UpgradeSprite_*)
MARS_ITEMS = ("NONE", "LEVEL_0", "MISSILES", "MORPH_BALL", "CHARGE_BEAM", "LEVEL_1", "BOMBS", "HI_JUMP",
              "SPEED_BOOSTER", "LEVEL_2", "SUPER_MISSILES", "VARIA_SUIT", "LEVEL_3", "ICE_MISSILES", "WIDE_BEAM",
              "POWER_BOMBS", "SPACE_JUMP", "PLASMA_BEAM", "GRAVITY_SUIT", "LEVEL_4", "DIFFUSION_MISSILES", "WAVE_BEAM",
              "SCREW_ATTACK", "ICE_BEAM", "MISSILE_TANK", "ENERGY_TANK", "POWER_BOMB_TANK", "ICE_TRAP",
              "INFANT_METROID")
MARS_SPRITES = ("EMPTY",) + MARS_ITEMS[1:27] + ("ANONYMOUS", "SHINY_MISSILE_TANK", "SHINY_POWER_BOMB_TANK",
                                                "INFANT_METROID")
MAJOR_SOURCES = ("MAIN_DECK_DATA", "ARACHNUS", "CHARGE_CORE_X", "LEVEL_1", "TRO_DATA", "ZAZABI", "SERRIS", "LEVEL_2",
                 "PYR_DATA", "MEGA_X", "LEVEL_3", "ARC_DATA_1", "WIDE_CORE_X", "ARC_DATA_2", "YAKUZA", "NETTORI",
                 "NIGHTMARE", "LEVEL_4", "AQA_DATA", "WAVE_CORE_X", "RIDLEY", "BOILER", "ANIMALS", "AUXILIARY_POWER")
MINOR_ARRAY_PTR, MINOR_SIZE = 0x087FF004, 16     # MARS address: ReservedPointersMF MINOR_LOCS_ARRAY_ADDR
MAJOR_PTR, MAJOR_SIZE = 0x087FF008, 4            # MARS address: MAJOR_LOCS_POINTER_ADDR
ANIM_POOL_TILES = 0x08069AF8                     # MARS UpdateTankAnimation's pool: @TankTiles (soma_pickup_pictures)
ROOM_TANKS = 0x030053DC                          # MARS RoomTanks: 3 x {delay, frame, location index, sprite}
SLOT_VRAM = 0x06004A00
PX = 0x03006660                                  # src/soma/pickups.c struct Px: +0 slots, +1 pic[3]
LAYERS = 0x03000084                              # MARS LevelLayers (BG1: u32 data +8, u16 stride +0xC)
LEAD_SPOTS = ("Reservoir Vault - Pickup (Upper Missile Tank)", "Silo Catwalk - Pickup (Energy Tank)",
              "Crab Rave - Pickup (Missile Tank)")
# the castle's boxes
GLYPH_WIDTHS = 0x080E2EC0                        # Aria: 4 bytes a glyph from 0x20, +1 its advance (cvaos sub_08040C60)
BOX_ID, BOX_DRAW = 0x02000420, 0x02000423        # gEwramData unk_420 (the box's text id), unk_423 (1: to be drawn)
BOX_TEXT_ROW = 0x0600E000 + 0x13 * 0x40          # BG0 screen base 28, the box's middle row (cvaos sub_0800E0E8)
BG0_TILES = 0x06000000
TEXT_FIRST = 0x7F00
KINDS = list(range(1, 27)) + [28, 29, 30]        # MARS's upgrades 1-26, the infant Metroid (28), the Charged Swing (29),
#                                                 the vampire Metroid (30; lane V, 2026-11-27)
CORRIDOR = "bound-00-04-left"                    # a Castle Corridor arrival (the castle's 00-04)
ONCE = 400                                       # drop-once bits used by the check (no seed slot reaches them)
FMSG = 0x0203F200                                # src/kernel/include/fmsg.h: the castle's two-line box (batch 16)
FMSG_KIND = lambda up: up in (2, 3, 4, 6, 7, 8, 10, 11, 13, 14, 15, 16, 17, 18, 20, 21, 22, 23, 24, 25, 26)  # noqa
#                                                  (fmsg.h fmsg_entry: her abilities and tanks)


def _unavailable():
    return C.base_unavailable(BASE)


def seed_spec():
    r = gen_core.generate({}, SEED, gen_data.load_dir())
    return json.loads(r.spec_json()), r.spoiler


def spoiler_items(spec, spoiler):
    """{location id: the item name the spoiler's "Every location" line gives}, each line matched to its location by
    the id it ends with (lane R, batch 16: the log names places in plain words; gen/spoiler.py location_items)."""
    out = gen_spoiler.location_items(spoiler)
    missing = [loc["id"] for loc in spec["locations"] if loc["id"] not in out]
    if missing:
        raise RuntimeError("the spoiler's \"Every location\" has no line for %s" % ", ".join(missing[:5]))
    return out


def seed_image(check, spec, defines=None, sprite_mut=False):
    d = os.path.join(C.out_dir(check), "image")
    opts = {"test_hooks": "hero-probe"}
    if defines:
        opts["defines"] = defines
    if sprite_mut:
        from rando.patch import mars as mars_writes
        real = mars_writes.patch_data

        def no_sprites(s):
            data = real(s)
            for m in data["locations"]["minor_locations"]:
                m.pop("item_sprite", None)
            return data
        with mock.patch.object(mars_writes, "patch_data", no_sprites):
            info = build_combined.rando_build(d, seedspec=spec, **opts)
    else:
        info = build_combined.rando_build(d, seedspec=spec, **opts)
    return os.path.join(d, "combined.gba"), info


# ---------------------------------------------------------------- seed-station-pictures

def minor_index(img, ref):
    arr = struct.unpack_from("<I", img, MINOR_ARRAY_PTR - 0x08000000)[0] - 0x08000000
    for i in range(256):
        o = arr + MINOR_SIZE * i
        if (img[o], img[o + 1], img[o + 3], img[o + 4]) == (ref["area"], ref["room"], ref["block_x"], ref["block_y"]):
            return i, o
    return None, None


def station_image_facts(img, spec, said, P):
    """The image's own data at every station location against the spoiler's item. Returns {location id: facts}."""
    majors = struct.unpack_from("<I", img, MAJOR_PTR - 0x08000000)[0] - 0x08000000
    by_name = {}
    out = {}
    for loc in spec["locations"]:
        ref, it = loc["ref"], loc["item"]
        if ref.get("engine") != "fusion":
            continue
        name = said[loc["id"]]
        if name != it["name"]:
            P.append("%s: the spoiler says %r, the SeedSpec %r" % (loc["id"], name, it["name"]))
        mars = it.get("mars")
        r = out[loc["id"]] = {"label": loc["label"], "spoiler": name, "mars": mars}
        if ref["mars"] == "major":
            got = MARS_ITEMS[img[majors + MAJOR_SIZE * MAJOR_SOURCES.index(ref["source"])]]
            r["table"] = got
            if got != (mars or "NONE"):
                P.append("%s (%s): MARS's major table holds %s, the spoiler says %s" % (loc["id"], loc["label"], got,
                                                                                        name))
            continue
        i, o = minor_index(img, ref)
        if i is None:
            P.append("%s: not in MARS's minor table" % loc["id"])
            continue
        got, spr = MARS_ITEMS[img[o + 5]], MARS_SPRITES[img[o + 6]] if img[o + 6] < len(MARS_SPRITES) else img[o + 6]
        r.update({"index": i, "table": got, "sprite": spr})
        if mars:
            by_name.setdefault(mars, 0)
            by_name[mars] += 1
            if got != mars or spr != mars:
                P.append("%s (%s): MARS's minor table holds %s drawn as %s, the spoiler says %s" % (
                    loc["id"], loc["label"], got, spr, name))
        elif got != "NONE":
            P.append("%s (%s): MARS's minor table holds %s where the spoiler says %s (the station's table's)" % (
                loc["id"], loc["label"], got, name))
    return out, by_name


def room_door(rom, area, room):
    """A door of the room that is no area connection (Fusion's own room load from it)."""
    ds = [d for d in fusion_doors.doors(rom, area) if d["room"] == room]
    pick = [d for d in ds if d["type"] & 0xF != 1] or ds
    return pick[0]["index"] if pick else None


def bg1_block(t, bx, by):
    data, stride = t.read(LAYERS + 8, 32), t.read(LAYERS + 0xC, 16)
    return t.read(data + 2 * (by * stride + bx), 16)


def station_play(img_path, img, info, spec, facts, out, P):
    """New as Samus, then every room with a minor spot of MARS's: each spot's tank slot shows the spoiler's item."""
    tiles = struct.unpack_from("<I", img, ANIM_POOL_TILES - 0x08000000)[0] - 0x08000000
    with open(C.rom("fusion"), "rb") as f:
        rom = f.read()
    rooms = {}
    for loc in spec["locations"]:
        ref, it = loc["ref"], loc["item"]
        if ref.get("engine") == "fusion" and ref["mars"] == "minor":
            rooms.setdefault((ref["area"], ref["room"]), []).append(loc)
    frames_all = [bytes(img[tiles + 0x200 * spr + 0x80 * n:tiles + 0x200 * spr + 0x80 * (n + 1)])
                  for spr in range(1, len(MARS_SPRITES)) for n in range(4)]
    res = {"rooms": len(rooms), "spots": {}, "hidden_unloaded": [], "his_spots": 0}
    p = Play(img_path, out, "tmp-station")
    t = p.t
    try:
        aid = p.new(soma=False)
        if aid is None or not p.fusion_lit():
            P.append("New as Samus did not reach the station (%r)" % aid)
            return res
        for (area, room), locs in sorted(rooms.items()):
            door = room_door(rom, area, room)
            got = Q.load_room_from(t, area, door)
            if got != [area, room]:
                P.append("room %d/%d: Fusion's room load from door %r gave %r" % (area, room, door, got))
                continue
            t.run(6)
            tanks = [tuple(t.mem(ROOM_TANKS + 4 * k, 4)) for k in range(3)]
            px = [t.read(PX + i, 8) for i in range(4)]
            for loc in locs:
                f = facts[loc["id"]]
                if not loc["item"].get("mars"):          # Soma's or the world's: the station's table draws it
                    k = next((k for k in range(3) if tanks[k][2] == f.get("index")), None)
                    vram = bytes(t.mem(SLOT_VRAM + 0x80 * k, 0x80)) if k is not None else b""
                    r = res["spots"][loc["id"]] = {"room": [area, room], "label": loc["label"],
                                                   "item": loc["item"]["name"], "slot": k}
                    if k is not None:
                        r.update({"his": bool(px[0] >> k & 1), "pic": px[1 + k], "ram_sprite": tanks[k][3],
                                  "a_mars_frame": vram in frames_all})
                    res["his_spots"] += 1
                    soul = loc["item"]["kind"].endswith(" soul") or loc["item"]["kind"] == "special"
                    if k is None or not r["his"] or r["ram_sprite"] != 1 or r["a_mars_frame"] \
                            or soul != (r["pic"] >= 0xF0):
                        P.append("%s (%s): %s is not drawn as the station's table draws it: %r" % (
                            loc["id"], loc["label"], loc["item"]["name"], r))
                    continue
                k = next((k for k in range(3) if tanks[k][2] == f.get("index")), None)
                r = res["spots"][loc["id"]] = {"room": [area, room], "label": loc["label"], "item": f["mars"],
                                               "slot": k}
                if k is None:
                    r["slots"] = tanks
                    P.append("%s (%s): no tank slot of room %d/%d has its location (%r)" % (
                        loc["id"], loc["label"], area, room, tanks))
                    continue
                spr = MARS_SPRITES.index(f["mars"])
                vram = bytes(t.mem(SLOT_VRAM + 0x80 * k, 0x80))
                frames = [bytes(img[tiles + 0x200 * spr + 0x80 * n:tiles + 0x200 * spr + 0x80 * (n + 1)])
                          for n in range(4)]
                r.update({"ram_sprite": tanks[k][3], "mars_frame": vram in frames,
                          "bg1": bg1_block(t, loc["ref"]["block_x"], loc["ref"]["block_y"])})
                if not r["mars_frame"]:
                    P.append("%s (%s): its tank slot %d does not show MARS's picture of %s (RoomTanks sprite %d)" % (
                        loc["id"], loc["label"], k, f["mars"], tanks[k][3]))
                if loc["label"] in LEAD_SPOTS:
                    t.write(Q.F_X, 16, loc["ref"]["block_x"] * 64 + 32 + 2 * 64)
                    t.write(Q.F_Y, 16, loc["ref"]["block_y"] * 64 + 63)
                    t.run(20)
                    t.shot(os.path.join(out, "spot-%d-%02d.png" % (area, room)))
    finally:
        t.close()
    return res


def seed_station_pictures(check="seed-station-pictures"):
    na = _unavailable()
    if na:
        return na
    out = C.out_dir(check)
    P = []
    spec, spoiler = seed_spec()
    mut = C.check_mutation("station-sprite")
    pic_mut = C.check_mutation("soma-pic")
    res = {"seed": SEED, "seed_code": spec["seed_code"],
           "mutation": "no minor picture named" if mut else "MARS's tanks at his spots" if pic_mut else None}
    img_path, info = seed_image(check, spec, defines={"SOMA_MUT_PK_PIC_HERS": 1} if pic_mut else None,
                                sprite_mut=mut)
    with open(img_path, "rb") as f:
        img = f.read()
    said = spoiler_items(spec, spoiler)
    facts, counts = station_image_facts(img, spec, said, P)
    res["image"] = {"locations": len(facts), "mars_items_at_minor_spots": counts}
    res["play"] = station_play(img_path, img, info, spec, facts, out, P)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump({"facts": facts, **res}, f, indent=1, default=str)
    return not P, res


# ---------------------------------------------------------------- seed-castle-boxes

def text_of(img, info, tid):
    """The string the text gate gives for one of our ids (pickups_hook.s sm_pk_text_gate: TEXT_FIRST + n, n < 32 the
    first table, else the second), from the image: its letters between the two-byte head and the 0x06 end."""
    elf = os.path.join(C.projconfig.ROOT, info["units"]["samus"]["elf"])
    n = tid - TEXT_FIRST
    tab = SPK._symbol(elf, "sm_pk_texts" if n < 32 else "sm_pk_texts_more")
    p = struct.unpack_from("<I", img, tab - 0x08000000 + 4 * (n % 32))[0] - 0x08000000
    s = bytes(img[p + 2:p + 64])
    return s[:s.index(b"\x06")].decode("ascii")


def aria_width(rom, s):
    return sum(rom[GLYPH_WIDTHS - 0x08000000 + 4 * (ord(c) - 0x20) + 1] for c in s)


def box_drawn(t):
    """The box's text tiles in its middle row (after the left edge's two entries) and whether its last one has ink."""
    row = [t.read(BOX_TEXT_ROW + 2 * i, 16) for i in range(32)]
    tiles = []
    for e in row[2:]:
        if e & 0xFF00 == 0xE200 and 0x80 <= e & 0xFF < 0xC0:
            tiles.append(e & 0x3FF)
        else:
            break
    ink = bool(tiles) and any(t.mem(BG0_TILES + 32 * tiles[-1], 32))
    return row[:2], tiles, ink


def take_box(s, fn, k, up, img, info, rom):
    """A drop of ours of kind `up` beside the hero, taken; then Aria's box. Returns facts."""
    t = s.t
    before = s.pool()
    x, y = t.read(D.P0 + 0x42, 16), t.read(D.P0 + 0x46, 16)
    x = x + 48 if x < 120 else x - 48                # beside the hero, not on him (a touch takes it at once)
    e = s.call(fn, x, (y - 8) & 0xFFFF, up, ONCE + k)
    t.run(3)
    new = [slot for slot, v in s.pool().items() if slot not in before and v[0] == "ours"]
    r = {"up": up, "made": bool(e) and len(new) == 1}
    if not r["made"]:
        return r
    r["taken"] = s.onto_him(new[0], 60)
    if FMSG_KIND(up):
        # batch 16 (m14-foreign-items.md 14): her abilities and tanks show the castle's two-line box of vanilla
        # Fusion's message (src/aria/fmsg.c), for either hero; castle_messages.py compares its text with the vanilla
        # ROM's. Here: it comes up for this kind with two lines of ink, and A closes it.
        for _ in range(30):
            if t.read(FMSG, 8) == 2:
                break
            t.run(1)
        t.run(4)
        b = bytes(t.mem(FMSG, 0x70))
        r["fmsg"] = {"phase": b[0], "up": b[3], "cols": b[8],
                     "lines": [b[o:o + 48].split(b"\x0a")[0][2:].decode("latin-1") for o in (0x10, 0x40)]}
        t.run(30)
        t.keys("A")
        t.run(2)
        t.keys("none")
        t.run(6)
        r["fmsg"]["closed"] = t.read(FMSG, 8) == 0
        return r
    for _ in range(30):
        if not t.read(BOX_DRAW, 8) and t.read(BOX_ID, 16) >= TEXT_FIRST:
            break
        t.run(1)
    t.run(3)
    tid = t.read(BOX_ID, 16)
    r["id"] = "0x%04X" % tid
    if not TEXT_FIRST <= tid < TEXT_FIRST + 64:
        return r
    r["text"] = text_of(img, info, tid)
    r["width"] = aria_width(rom, r["text"])
    edge, tiles, ink = box_drawn(t)
    r.update({"edge": ["0x%04X" % v for v in edge], "tiles": len(tiles), "want_tiles": -(-r["width"] // 8),
              "ink": ink})
    return r


def castle_boxes_session(img, img_bytes, info, out, hero, P, rom):
    elf = os.path.join(C.projconfig.ROOT, info["units"]["samus"]["elf"])
    fn = SPK._symbol(elf, "sm_pk_drop") | 1
    arr = next(a for a in info["arrivals"]["aria"]["arrivals"] if a["name"] == CORRIDOR)
    s = D.Session(img, info, out, "tmp-boxes-" + hero)
    t = s.t
    rows = []
    try:
        aid = s.p.new(soma=True)
        if aid is None or not aria_in_play(t):
            P.append("%s: New as Soma did not reach the castle (%r)" % (hero, aid))
            return rows
        if hero == "samus":
            ok, box = F.probe(t, 10, V.SAMUS)
            if not (ok and box[4] == 1):
                P.append("samus: the probe could not make Samus active")
                return rows
        got = s.p.exit_to(int(arr["id"], 16))
        if got is None or not aria_in_play(t, 60):
            P.append("%s: no arrival in the Castle Corridor (%s, %r)" % (hero, CORRIDOR, got))
            return rows
        t.run(30)
        for k, up in enumerate(KINDS):
            r = take_box(s, fn, k, up, img_bytes, info, rom)
            rows.append(r)
            what = "%s, kind %d" % (hero, up)
            if not r["made"] or not r.get("taken"):
                P.append("%s: the drop was not made or not taken: %r" % (what, r))
                continue
            if FMSG_KIND(up):
                f = r.get("fmsg", {})
                if f.get("phase") != 2 or f.get("up") != up or not all(f.get("lines", ["", ""])) \
                        or not f.get("closed"):
                    P.append("%s: no two-line box of its message, or A did not close it: %r" % (what, f))
                if up == 26:
                    t.shot(os.path.join(out, "%s-power-bomb-tank.png" % hero))
                continue
            if "text" not in r:
                P.append("%s: Aria's box asks for no text id of ours: %r" % (what, r))
                continue
            if r["text"].startswith("Samus: "):
                P.append("%s: the box's name %r has the prefix the lead dropped" % (what, r["text"]))
            if r["tiles"] != r["want_tiles"] or not r["ink"]:
                P.append("%s: the box draws %d text tiles (ink in the last: %s) for %r, %d px wide: %d wanted" % (
                    what, r["tiles"], r["ink"], r["text"], r["width"], r["want_tiles"]))
            if up == 26:
                t.shot(os.path.join(out, "%s-power-bomb-tank.png" % hero))
    finally:
        s.close()
    return rows


def seed_castle_boxes(check="seed-castle-boxes"):
    na = _unavailable()
    if na:
        return na
    out = C.out_dir(check)
    P = []
    spec, _ = seed_spec()
    mut = os.environ.get("PLAYTEST_MUTATE") or None
    defs = {"prefix": {"SM_PK_MUT_PREFIX": 1, "SM_PK_MUT_FMSG_NAME": 1}, "fmsg-name": {"SM_PK_MUT_FMSG_NAME": 1}}
    if mut and mut not in defs:
        raise ValueError("PLAYTEST_MUTATE must be one of %s" % ", ".join(defs))
    img, info = seed_image(check, spec, defines=defs[mut] if mut else None)
    with open(img, "rb") as f:
        img_bytes = f.read()
    rom = SOMA_PK.aria_rom()
    res = {"seed": SEED, "seed_code": spec["seed_code"], "mutation": mut}
    for hero in ("soma", "samus"):
        res[hero] = castle_boxes_session(img, img_bytes, info, out, hero, P, rom)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


# ---------------------------------------------------------------- seed-canister-slots (batch 14)

CN = 0x03006500                                  # src/soma/pickups.c struct Cn: +0 on, +1 its slot, +0xC entries
OBJ_SLOTS = 0x06014000                           # sprite graphics slot s at + 0x800 s (mf SpriteLoadGfx)
OBJ_ROW8 = 0x05000300                            # OBJ palette row 8 (mf SpriteLoadPal: PALRAM_OBJ + 0x100)
GFX_PTRS, PAL_PTRS = 0x0879A5D8, 0x0879A8D4      # sSpritesGraphicsPointers, sSpritesPalettePointers (by id - 0x10;
                                                 # SpriteLoadGfx's and SpriteLoadPal's literal pools, both bases)
GFX_LEN = 0x082E4A50                             # sSpritesGraphicsLength
LOAD_GFX, LOAD_PAL = 0x0800F8AC, 0x0800F8F0      # mf SpriteLoadGfx(id, row, offset), SpriteLoadPal(id, row, rows)
CHARGE_CORE_X, CHARGE_CORE_PAL = 0x56, 5         # chozo_statue.c: PSPRITE_CHARGE_BEAM_CORE_X, sChargeBeamCoreXPal rows
CATACOMBS, ARENA, COURTYARD = (6, 26), (1, 40), (2, 31)
MISC_MAJORS = 0x030006B4                         # MARS MiscProgress +8, the major locations taken (structs.inc)
YAKUZA_BIT = 1 << 14                             # MajorLocation_Yakuza: MARS's event 0x47 (ReactorOutage) holds
COMMON_SHEET = 0x081C15F8                        # Aria's common sheet (tools/soma_pickups.py): the canister's body is
                                                 # its column 9, cell rows 8-11


def canister_spec():
    """Seed 1 with its Charged Swing swapped with Catacombs' Energy Tank spot's item (the lead's spot), and a soul
    (from another station tank spot) at the Charge Core Arena's and at Data Courtyard's spots, whatever seed 1 puts
    there (its placement moves with the data version)."""
    spec, _ = seed_spec()
    locs = spec["locations"]

    def spot(room):
        return next(x for x in locs if x["ref"].get("mars") == "minor" and (x["ref"]["area"], x["ref"]["room"]) == room)

    def swap(a, b):
        if a is not b:
            a["item"], b["item"] = b["item"], a["item"]
            a["foreign"], b["foreign"] = b["foreign"], a["foreign"]
    swap(spot(CATACOMBS), next(x for x in locs if x["item"]["id"] == "aria.charged_swing"))
    for room in (ARENA, COURTYARD):
        if not spot(room)["item"]["kind"].endswith("soul"):
            swap(spot(room), next(x for x in locs if x["ref"].get("mars") == "minor" and x["item"]["kind"] == "red soul"
                                  and (x["ref"]["area"], x["ref"]["room"]) not in (CATACOMBS, ARENA, COURTYARD)))
    return spec


def cn(t):
    b = bytes(t.mem(CN, 0x10))
    return {"on": b[0], "slot": b[1], "k": b[2], "entries": b[0xC], "held": b[0xD]}


def body_rows(rom, ys):
    """Aria's canister body column at rows ys (of 32), each as the set of x (0-15) with a pixel, the left half the
    column flipped (as cvaos sub_08044980 draws it twice)."""
    out = []
    for y in ys:
        a = COMMON_SHEET - 0x08000000 + 0x20 * (16 * (8 + y // 8) + 9) + 4 * (y % 8)
        px = [(rom[a + x // 2] >> (4 * (x & 1))) & 15 for x in range(8)]
        out.append({x for x in range(16) if (px[7 - x] if x < 8 else px[x - 8])})
    return out


def bg_rows(t, k):
    """The spot's 16 x 16 BG picture (tank slot k, MARS's metatile tiles: TL, TR, BL, BR) as rows of x with a pixel."""
    b = bytes(t.mem(SLOT_VRAM + 0x80 * k, 0x80))
    rows = []
    for y in range(16):
        s = set()
        for x in range(16):
            tile = (y // 8) * 2 + x // 8
            v = (b[32 * tile + 4 * (y % 8) + (x % 8) // 2] >> (4 * (x & 1))) & 15
            if v:
                s.add(x)
        rows.append(s)
    return rows


def canister_session(img, img_bytes, info, out, hero, P, aria):
    s = D.Session(img, info, out, "tmp-slots-" + hero)
    t = s.t
    r = {}
    u32 = lambda a: struct.unpack_from("<I", img_bytes, a - 0x08000000)[0]  # noqa: E731
    try:
        aid = s.p.new(soma=(hero == "soma"))
        if hero == "soma":
            aria_in_play(t)
            arr = next(a for a in info["arrivals"]["fusion"]["arrivals"] if a["name"] == "s4-s5-tube-s4")
            s.p.exit_to(int(arr["id"], 16))
        if not s.p.fusion_lit():
            P.append("%s: not on the station (%r)" % (hero, aid))
            return r
        # 1. the Charged Swing in Catacombs stands whole, as sprites
        r["catacombs"] = {"loaded": Q.load_room_from(t, CATACOMBS[0], room_door(img_bytes, *CATACOMBS))}
        t.run(60)
        r["catacombs"]["cn"] = c = cn(t)
        t.shot(os.path.join(out, "%s-catacombs.png" % hero))
        if not (c["on"] and c["slot"] < 8 and c["entries"] == 5):
            P.append("%s: Catacombs' Charged Swing does not stand whole as sprites: %r" % (hero, c))
        # 2. the Charge Core Arena's canister keeps out of the Charge Beam Core-X's slots and colours
        n = (u32(GFX_LEN + 4 * (CHARGE_CORE_X - 0x10)) + 0x7FF) >> 11
        r["arena"] = {"loaded": Q.load_room_from(t, ARENA[0], room_door(img_bytes, *ARENA)), "core_slots": n}
        t.run(30)
        r["arena"]["cn"] = c = cn(t)
        if not c["on"] or c["slot"] < n:
            P.append("%s: the Charge Core Arena's canister stands in slot %d, among the Charge Beam Core-X's 0-%d (%r)"
                     % (hero, c["slot"], n - 1, c))
        for k in range(4 * n):                       # the Chozo statue's load (mf chozo_statue.c), a part a call
            s.call(LOAD_GFX | 1, CHARGE_CORE_X, 0, k)
        s.call(LOAD_PAL | 1, CHARGE_CORE_X, 0, CHARGE_CORE_PAL)
        t.run(40)                                    # the canister's tiles every 16 frames, its colours every frame
        gfx, pal = u32(GFX_PTRS + 4 * (CHARGE_CORE_X - 0x10)), u32(PAL_PTRS + 4 * (CHARGE_CORE_X - 0x10))
        want_g = img_bytes[gfx - 0x08000000:gfx - 0x08000000 + 0x800 * n]
        want_p = img_bytes[pal - 0x08000000:pal - 0x08000000 + 32 * CHARGE_CORE_PAL]
        got_g, got_p = bytes(t.mem(OBJ_SLOTS, 0x800 * n)), bytes(t.mem(OBJ_ROW8, 32 * CHARGE_CORE_PAL))
        bad = [i for i in range(n) if got_g[0x800 * i:0x800 * (i + 1)] != want_g[0x800 * i:0x800 * (i + 1)]]
        badp = [8 + i for i in range(CHARGE_CORE_PAL) if got_p[32 * i:32 * (i + 1)] != want_p[32 * i:32 * (i + 1)]]
        r["arena"].update({"slots_changed": bad, "rows_changed": badp})
        if bad or badp:
            P.append("%s: after the Charge Beam Core-X's load, slots %s and OBJ rows %s are not its own" % (hero, bad,
                                                                                                         badp))
        # 3. Data Courtyard under MARS's reactor outage: no slot for its canister; the BG picture is the whole canister
        t.write(MISC_MAJORS, 32, t.read(MISC_MAJORS, 32) | YAKUZA_BIT)
        r["courtyard"] = {"loaded": Q.load_room_from(t, COURTYARD[0], room_door(img_bytes, *COURTYARD))}
        t.run(30)
        r["courtyard"]["cn"] = c = cn(t)
        t.shot(os.path.join(out, "%s-courtyard.png" % hero))
        rows = bg_rows(t, c["k"])
        # its lower half (no soul there) is Aria's body's rows 18, 20, ..., 30 of 32: the halved whole canister
        want = body_rows(aria, range(18, 32, 2))
        r["courtyard"]["picture"] = {"rows_9_15": [sorted(x) for x in rows[9:]],
                                     "aria_rows_18_30": [sorted(x) for x in want]}
        if not c["on"] or c["slot"] != 0xFE:
            P.append("%s: Data Courtyard's canister under the reactor outage's set: %r (no slot wanted)" % (hero, c))
        if rows[9:] != want:
            P.append("%s: Data Courtyard's BG picture is not the whole canister (its lower half against Aria's body):"
                     " %r" % (hero, r["courtyard"]["picture"]))
    finally:
        s.close()
    return r


def seed_canister_slots(check="seed-canister-slots"):
    """Batch 14 (the lead, 2026-11-26: "There was a broken charged swing canister pre-Mega X E-tank check in sector
    6", "Charge Core boss had a broken graphic"; m15-playtest-seed.md 7 and 8). Seed 1's image (the probe) with its
    Charged Swing at Catacombs' Energy Tank spot (Sector 6 room 26, on the way to the Varia Core-X); for Soma (the
    probe's hand-over to the station) and Samus (New as Samus), Fusion's own room loads:
      Catacombs: the Charged Swing stands whole as sprites (struct Cn: on, a graphics slot, five entries drawn);
      the Charge Core Arena (Sector 1 room 40; seed 1's Arachne at its Energy Tank spot): the canister's graphics slot
        is past the Charge Beam Core-X's (its graphics length in the image); then the Chozo statue's load done as the
        statue does it (mf SpriteLoadGfx(0x56, 0, k), SpriteLoadPal(0x56, 0, 5), through the probe's CALL) and 40
        frames: the Core-X's slots and OBJ rows 8-12 hold its own graphics and colours, as the image has them;
      Data Courtyard (Sector 2 room 31; seed 1's Fish Head) under MARS's reactor outage (its MiscProgress bit of
        Yakuza): the room's set leaves no slot and holds no message box, so the canister has none (0xFE), and its BG
        picture is the whole canister halved: its lower half (rows 9-15, no soul there) has its pixels where Aria's
        canister body has them in its rows 18, 20, ..., 30 of 32 (the user's ROM; the left half flipped).
    Mutations: SOMA_CANISTERS_MUTATE=swing (SOMA_MUT_PK_SWING_HALF): Catacombs fails; =loaders (SOMA_MUT_PK_LOADERS):
    the arena fails; AOF_TEST_MUTATE=check:half-canister (the image's BG canister pictures put back to the half ones,
    tools/soma_pickups.py canister_pictures(half=True)): Data Courtyard fails."""
    na = _unavailable()
    if na:
        return na
    out = C.out_dir(check)
    P = []
    mut = os.environ.get("SOMA_CANISTERS_MUTATE")
    defines = {"swing": {"SOMA_MUT_PK_SWING_HALF": 1}, "loaders": {"SOMA_MUT_PK_LOADERS": 1}}.get(mut)
    spec = canister_spec()
    img, info = seed_image(check, spec, defines=defines)
    aria = SOMA_PK.aria_rom()
    res = {"seed": SEED, "mutation": mut}
    if C.check_mutation("half-canister"):
        pics, _ = SOMA_PK.canister_pictures(aria, half=True)
        a = int(info["seed"]["symbols"]["soma_pk_canisters"], 16) - 0x08000000
        with open(img, "r+b") as f:
            f.seek(a)
            f.write(b"".join(pics))
        res["mutation"] = "half-canister"
    with open(img, "rb") as f:
        img_bytes = f.read()
    for hero in ("soma", "samus"):
        res[hero] = canister_session(img, img_bytes, info, out, hero, P, aria)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


# ---------------------------------------------------------------- seed-swing-break (batch 15)

CB_ = 0x0201A000                                 # src/soma/pickups.c struct Cb: +0 on, +1 souls, +4 t, +8 held,
                                                 # +9 puffs, +0x20 starts, +0x24 entries, +0xBC slots
HABITATION = (0, 69)                             # its set leaves no slot and holds the box (sprite 0x21, slots 2-3)
SWING_ROOMS = (CATACOMBS, COURTYARD, HABITATION)
REC_CHG = 0x0203E800 + 0x10 + 0x190 + 8          # src/soma/charge.c R_CHG: his record's status byte +8, bit 0 the swing
BANNER_ID, BANNER_POPUP = 0x21, 2                # mf PSPRITE_MESSAGE_BANNER and its pop-up pose
LAST_TANK = 0x03004FA4                           # MARS LastTankCollected
F_POSE, SPOSE_STANDING, SPOSE_ON_SAVE_PAD = 0x03001245, 0, 32   # mf gSamusData.pose; its poses


def swing_spec():
    """Seed 1 with the Charged Swing (the SeedSpec's item, copied) at the first tank spot of each of SWING_ROOMS."""
    spec, _ = seed_spec()
    swing = next(x for x in spec["locations"] if x["item"]["id"] == "aria.charged_swing")["item"]
    for room in SWING_ROOMS:
        loc = next(x for x in spec["locations"] if x["ref"].get("mars") == "minor" and
                   (x["ref"]["area"], x["ref"]["room"]) == room)
        loc["item"], loc["foreign"] = dict(swing), True
    return spec


def her_shot(t, bx, by):
    """Samus two blocks beside the canister, the camera at rest, facing it, and her beam (foreign-canister-break's
    way)."""
    side = next((d for d in (-2, 2, -3, 3) if Q.block(t, 0x18, bx + d, by) == 0), -2)
    t.write(Q.F_X, 16, (bx + side) * 64 + 32)
    t.write(Q.F_Y, 16, (by + 1) * 64 - 1)
    if t.read(F_POSE, 8) == SPOSE_ON_SAVE_PAD:      # New as Samus on a randomizer image: the ship's pad pose, kept
        t.write(F_POSE, 8, SPOSE_STANDING)          # through the room loads; she stands, as after any step off it
    still, last = 0, None
    for _ in range(150):
        t.run(1)
        cam = (t.read(0x03001228, 16), t.read(0x0300122A, 16))
        still = still + 1 if cam == last else 0
        last = cam
        if still >= 10:
            break
    t.keys("RIGHT" if side < 0 else "LEFT")
    t.run(1)
    t.keys("none")
    t.run(4)
    t.keys("B")
    t.run(2)
    t.keys("none")
    return side


def box_sprite(t):
    for i in range(24):
        a = 0x03000140 + 0x38 * i
        if t.read(a, 16) & 1 and t.read(a + 0x1D, 8) == BANNER_ID:
            return a
    return None


SOUL_KINDS = {4: "red soul", 5: "blue soul", 6: "yellow soul", 7: "ability soul"}   # the station table's kind codes


def spot_souls(img_bytes, info, idx):
    """The souls the station's table gives at minor spot idx, as (kind, index) (soma_canister_break.give_model's)."""
    sym = {k: int(v, 16) - 0x08000000 for k, v in info["seed"]["symbols"].items()}
    first, n = img_bytes[sym["soma_pk_minor"] + 2 * idx], img_bytes[sym["soma_pk_minor"] + 2 * idx + 1]
    t = img_bytes[sym["soma_pk_things"] + 2 * first:sym["soma_pk_things"] + 2 * (first + n)]
    return [(SOUL_KINDS[t[2 * i]], t[2 * i + 1]) for i in range(n) if t[2 * i] in SOUL_KINDS]


def swing_break_room(s, hero, room, ref, img_bytes, out, P, S, idx, souls=()):
    """One room: the canister struck (his swing) or shot (her beam); the break watched to its end; then the take, the
    box and what is left drawn. souls: the souls the spot gives (none: the Charged Swing's canister). Returns facts."""
    from .soma_pickups import strike
    from .foreign_items import foreign
    from .soma_canister_break import give_model
    t = s.t
    tag = "%s %d/%d" % (hero, room[0], room[1])
    r = {"loaded": Q.load_room_from(t, room[0], room_door(img_bytes, *room))}
    t.run(20)
    r["cn"] = cn(t)
    starts0 = t.read(CB_ + 0x20, 16)
    rec0 = bytes(t.mem(REC_CHG - 0x1A8 + 0x10, 0x190))
    bx, by = ref["block_x"], ref["block_y"]
    r["hit"] = strike(t, bx, by) if hero == "soma" else {"side": her_shot(t, bx, by)}
    seen = {"on": 0, "n": 0, "arrived": 0, "bursts": 0, "puffs": 0, "slots": None, "held": 0, "frames": 0}
    ended = None
    for f in range(400):
        cb = bytes(t.mem(CB_, 0x100))
        if cb[0]:
            seen["on"] = 1
            seen["frames"] += 1
            seen["n"] = max(seen["n"], cb[1])
            seen["arrived"] = max(seen["arrived"], cb[3])
            seen["bursts"] = max(seen["bursts"], cb[0xC])
            seen["puffs"] = max(seen["puffs"], cb[9])
            seen["held"] = max(seen["held"], cb[8])
            seen["slots"] = "%02X" % cb[0xBC]
            if seen["frames"] == 12:
                t.shot(os.path.join(out, "%s-%d-%02d-break.png" % (hero, room[0], room[1])))
        elif seen["on"]:
            ended = f
            break
        t.run(1)
    seen["starts"] = t.read(CB_ + 0x20, 16) - starts0
    r["break"] = seen
    # the box: it shows, with its own graphics in its slots (the break may have drawn there), then closes with A
    box, popped = None, None
    for f in range(240):
        a = box_sprite(t)
        if a and t.read(a + 0x24, 8) == BANNER_POPUP and t.read(a + 6, 16) == 0:
            box, popped = a, f
            break
        t.run(1)
    if box:
        g = t.read(box + 0x1F, 8) & 7
        u32 = lambda x: struct.unpack_from("<I", img_bytes, x - 0x08000000)[0]  # noqa: E731
        p = u32(GFX_PTRS + 4 * (BANNER_ID - 0x10)) - 0x08000000
        want = img_bytes[p:p + 0x1000]
        r["box"] = {"slot": g, "own_graphics": bytes(t.mem(OBJ_SLOTS + 0x800 * g, 0x1000)) == want}
    for _ in range(12):
        if not box_sprite(t):
            break
        t.press("A", 4, 20)
    t.run(30)
    k = r["cn"]["k"]
    r["after"] = {"cn": cn(t), "cb_on": t.read(CB_, 8), "cb_entries": t.read(CB_ + 0x24, 16),
                  "bg_picture_blank": not any(t.mem(SLOT_VRAM + 0x80 * k, 0x80)), "taken": bool(t.read(LAST_TANK, 16))}
    t.shot(os.path.join(out, "%s-%d-%02d-after.png" % (hero, room[0], room[1])))
    if hero == "soma" and souls:
        r["given"] = bytes(t.mem(REC_CHG - 0x1A8 + 0x10, 0x190)) == give_model(rec0, list(souls))
    elif hero == "soma":
        r["given"] = bool(t.read(REC_CHG, 8) & 1)
    else:
        _, fr = foreign(S, t.sram())
        r["given"] = bool(fr and fr[0x10 + idx // 8] >> (idx % 8) & 1)
    # judged
    b, n = r["break"], len(souls)
    what = "the soul canister" if souls else "the swing's canister"
    if not (b["starts"] == 1 and b["n"] == n and b["arrived"] == n and b["bursts"] == n and b["puffs"] == 9
            and ended is not None):
        P.append("%s: %s did not break open as a canister breaks (%d soul(s) flying out): %r" % (tag, what, n, b))
    if not r["given"]:
        P.append("%s: %s was not given (%s)" % (tag, "its souls" if souls else "the Charged Swing", (
            "his record, as Aria's own taking gives them" if souls else "his record's status byte +8")
            if hero == "soma" else "the foreign record's spot %d" % idx))
    if box is None or not r["box"]["own_graphics"]:
        P.append("%s: MARS's box did not show with its own graphics after the break: %r" % (tag, r.get("box")))
    a = r["after"]
    if a["cn"]["entries"] or a["cb_on"] or a["cb_entries"] or not a["bg_picture_blank"]:
        P.append("%s: something of %s is left drawn after the break: %r" % (tag, what, a))
    return r


def break_sessions(img, info, spec, rooms, out, P, res, souls):
    """For Soma (his record made valid, the probe's hand-over to the station) and Samus (New as Samus), each room's
    first tank spot broken and judged (swing_break_room); MARS's Yakuza bit set first (Data Courtyard's second set)."""
    import savelayout
    with open(img, "rb") as f:
        img_bytes = f.read()
    S = savelayout.load(one_pool=True)
    refs = {room: next(x["ref"] for x in spec["locations"] if x["ref"].get("mars") == "minor" and
                       (x["ref"]["area"], x["ref"]["room"]) == room) for room in rooms}
    for hero in ("soma", "samus"):
        s = D.Session(img, info, out, "tmp-break-" + hero)
        t = s.t
        r = res[hero] = {}
        try:
            aid = s.p.new(soma=(hero == "soma"))
            if hero == "soma":
                aria_in_play(t)
                s.p.put_record(bytes(t.mem(V.ARIA_PLAYER, 0x190)), 320, 80)   # his record valid (his own take)
                arr = next(a for a in info["arrivals"]["fusion"]["arrivals"] if a["name"] == "s4-s5-tube-s4")
                s.p.exit_to(int(arr["id"], 16))
            if not s.p.fusion_lit():
                P.append("%s: not on the station (%r)" % (hero, aid))
                continue
            t.write(MISC_MAJORS, 32, t.read(MISC_MAJORS, 32) | YAKUZA_BIT)     # Data Courtyard's second set
            for room in rooms:
                idx, _ = minor_index(img_bytes, refs[room])
                things = spot_souls(img_bytes, info, idx) if souls else ()
                if souls and not things:
                    P.append("%s %d/%d: the spot gives no soul" % ((hero,) + room))
                    continue
                r["%d/%d" % room] = swing_break_room(s, hero, room, refs[room], img_bytes, out, P, S, idx, things)
        finally:
            s.close()


def seed_swing_break(check="seed-swing-break"):
    """Batch 15 (the lead, 2026-11-26: taking the Charged Swing's canister breaks it open, as a soul canister breaks,
    with no soul flying out; m15-playtest-seed.md 10). Seed 1's image (the probe) with the Charged Swing at the tank
    spots of three kinds of room: Catacombs (Sector 6 room 26: free slots), Data Courtyard (Sector 2 room 31 with
    MARS's Yakuza bit: no slot and no box in the set, the whole canister halved in the BG) and Habitation Deck (Main
    Deck room 69: no slot, the box in the set). For Soma (his swing, src/soma: the probe's hand-over to the station)
    and Samus (her beam from two blocks, New as Samus), in each room: struck, the break runs as a canister's (struct Cb:
    begun once, no soul, nine puffs, to its end); MARS's box then shows with its own graphics in its slots (the
    image's) and closes; the swing is given (his record's status byte +8 bit 0, or the foreign record's bit of the
    spot for her); and nothing of the canister is left drawn (struct Cn's and Cb's entries none, the spot's BG
    picture blank). Mutation SOMA_SWING_MUTATE=nobreak (SOMA_MUT_PK_SWING_NO_BREAK, as before batch 15): fails."""
    na = _unavailable()
    if na:
        return na
    out = C.out_dir(check)
    P = []
    mut = os.environ.get("SOMA_SWING_MUTATE")
    defines = {"SOMA_MUT_PK_SWING_NO_BREAK": 1} if mut == "nobreak" else None
    spec = swing_spec()
    img, info = seed_image(check, spec, defines=defines)
    res = {"seed": SEED, "mutation": mut}
    break_sessions(img, info, spec, SWING_ROOMS, out, P, res, souls=False)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


# ---------------------------------------------------------------- seed-soul-break (batch 16)

SOUL_ROOMS = (COURTYARD, HABITATION)


def soul_spec():
    """Seed 1 with a red soul at the first tank spot of each of SOUL_ROOMS: swapped in from other station tank spots
    (a soul is given once in a seed, so none is copied)."""
    spec, _ = seed_spec()
    locs = spec["locations"]
    for room in SOUL_ROOMS:
        loc = next(x for x in locs if x["ref"].get("mars") == "minor" and (x["ref"]["area"], x["ref"]["room"]) == room)
        if loc["item"]["kind"] == "red soul":
            continue
        src = next(x for x in locs if x["ref"].get("mars") == "minor" and x["item"]["kind"] == "red soul" and
                   (x["ref"]["area"], x["ref"]["room"]) not in SOUL_ROOMS)
        loc["item"], src["item"] = src["item"], loc["item"]
        loc["foreign"], src["foreign"] = src["foreign"], loc["foreign"]
    return spec


def seed_soul_break(check="seed-soul-break"):
    """Batch 16 (the lead, 2026-11-26: "Yes", soul canisters break open in every station room, the rooms whose sprite
    set leaves no slot included, in the message box's slots as the swing's break; m15-playtest-seed.md 11). Seed 1's
    image (the probe) with a red soul at the tank spots of Data Courtyard (Sector 2 room 31 with MARS's Yakuza bit: no
    slot, no box in the set) and Habitation Deck (Main Deck room 69: no slot, the box in the set at slot 2); for Soma
    (his swing) and Samus (her beam), each room: the break runs as a canister's (begun once, one soul, which flies out
    and is taken, its burst, nine puffs, to its end); MARS's box then shows with its own graphics in its slots and
    closes; the soul is given (his record as Aria's own taking gives it, or the foreign record's bit of the spot for
    her); nothing of the canister is left drawn. Mutation SOMA_SOUL_MUTATE=noslot (SOMA_MUT_PK_SOULS_NO_SLOT: souls keep
    P9's rule, no break where no slot is free, as before batch 16): fails."""
    na = _unavailable()
    if na:
        return na
    out = C.out_dir(check)
    P = []
    mut = os.environ.get("SOMA_SOUL_MUTATE")
    defines = {"SOMA_MUT_PK_SOULS_NO_SLOT": 1} if mut == "noslot" else None
    spec = soul_spec()
    img, info = seed_image(check, spec, defines=defines)
    res = {"seed": SEED, "mutation": mut}
    break_sessions(img, info, spec, SOUL_ROOMS, out, P, res, souls=True)
    res["problems"] = P
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not P, res


CHECKS = {"seed-station-pictures": seed_station_pictures, "seed-castle-boxes": seed_castle_boxes,
          "seed-canister-slots": seed_canister_slots, "seed-swing-break": seed_swing_break,
          "seed-soul-break": seed_soul_break}
