"""The compass (the playtest batch after R2, lane CP; docs/design/m15-compass.md): the number beside each hero's HP in
each world, before and after a counted item is taken.

One image: the bare MARS base, the front end with the hero question, the hero units, the test unit hero-probe, both
playtest pickup tables (seeds/samus-pickups.json, seeds/soma-pickups.json), --one-pool, and seed 1 of the generator
given to the seed-region writers (--seed-tables) with two locations added to its compass list: the castle pickup of
00-05 whose collected flag is 17 (the castle table's Missile Tank there) and the station spot of Sector 4 room 23,
block (57, 19) (MARS minor location 68; the station table's Pitch Black Suit). What the number should be is worked
out here, not read from the compass table: the seed's counted locations of the area (the SeedSpec's list, each placed
by the vanilla Aria ROM's own room lists, or by its MARS ref and the image's MARS minor list), less those the game's
own records say are taken (Aria's collected flags, MARS's TanksCollected and MajorLocations), read from RAM. What the
HUD shows is read from the screen's own memory: the castle's two BG0 cells (6, 3) and (7, 3) naming tiles 0x39-0x3A
in row 13, whose pixels must be the number in Aria's small font (the ROM's) as the compass draws it; the station's OAM
entry at (100, 10), 8 x 8, row 3, tile 0x3F (Samus) or 0x7B (Soma), whose pixels must be the number in Fusion's ammo
digits (the image's).

The Underground Cemetery (the lead, 2026-11-22: "Split the Cemetery") is worked out here too, from the vanilla ROM's
door lists: room 7-13 (Aria's own banner room for area 12) and the rooms 0-0 reaches only through it; the table's
split must name the same rooms, and the compass list also holds 07-03's pickup (flag 27, the Underground Reservoir)
and 07-51's (flag 104, the Cemetery).

Sessions (each fresh from New, the tracer's session rules):
  A  New as SOMA: the castle's 00-05 (the room request): the number is the area's count; the flag-17 item moved onto
     him and taken: one less, and Aria's flag 17 set. Then 07-03: the Reservoir's number (the Cemetery's left out);
     then 07-51: the Cemetery's (area 12); its flag-104 item taken: one less.
  B  New as SAMUS: the probe's hand-over to Sector 4 room 23: the number; her position on the tank spot, its touch and
     box: one less, MARS's bit 68 set. Then Sector 1's west tube room and LEFT through its crossing into the castle,
     the room request into 00-05: her number there; the flag-17 item moved onto her and taken: one less; then 07-51
     and its flag-104 item, as for him.
  C  New as SOMA, his record written, the probe's hand-over to Sector 4 room 23 with him: the number; his body on the
     tank spot, the touch and box: one less.

The lead (2026-11-24): "Samus picked up a green key and the soul compass didn't decrease". The keycards and Infant
Metroids count (tools/rando/patch/compass.py counted); a spot counts by what it holds (2026-11-26), not by what it held:
here 00-05's flag-17 pickup is the green keycard (Level 2) in both the castle table (a copy of seeds/samus-pickups.json
in the check's folder) and the SeedSpec, and it is not put into the compass list by hand: the table counts it by its
kind, and session A's take of it must lower the number. The worked-out count follows the same rule.

Mutations (COMPASS_MUTATE, each must make the check fail):
  no-keys        tools/rando/patch/compass.py adds no keycard or Metroid (as before 2026-11-24).
  by-vanilla     the writer counts the castle's ten soul canisters whatever they hold (as on 2026-11-24; the lead,
                 2026-11-26: "Major item checks count against the compass even when they've been replaced with minor
                 checks"): 00-05's and 00-16's canisters hold a Missile Tank here, so 00-05's number is two
                 too high.
  castle-flags   ARIA_MUT_CP_NO_FLAGS: the castle's count never reads Aria's flags (nothing is ever taken).
  station-flags  SOMA_MUT_CP_NO_FLAGS: the station's count never reads MARS's records.
  table-area     the built image's compass table with castle sectors 0 and 1 and station areas 3 and 4 exchanged in
                 its index (the writer's area, broken after the build).
  no-split       ARIA_MUT_CP_NO_SPLIT: the castle's lookup ignores the split (the Cemetery counted as sector 7).
Emulator only (mGBA 0.10.5 with its HLE BIOS, through tools/sram_trace.py).
"""
import copy
import json
import os
import struct

from . import _common as C
from . import samus_pickups as SPK
from . import soma_pickups as SOP
from .foreign_items import aria_in_play, own_trace, take_onto_him, to_room, TUBE_ROOM
from .soma_life import Play
from . import frontend_common as F

import aria_doors  # noqa: E402
import crossings  # noqa: E402
import layout  # noqa: E402
import savelayout  # noqa: E402
import verify_roms  # noqa: E402
from rando.patch import compass as CW  # noqa: E402
from rando.patch.compose import MARS_SOURCES  # noqa: E402
import soma_pickups as SP  # noqa: E402

BASE = "mars"
MUT_DEFINES = {"castle-flags": "ARIA_MUT_CP_NO_FLAGS", "station-flags": "SOMA_MUT_CP_NO_FLAGS",
               "no-split": "ARIA_MUT_CP_NO_SPLIT"}
CASTLE_ROOM, CASTLE_FLAG = (0, 5), 17                  # 00-05's Missile Tank of the castle table (a keycard here)
KEYCARD = {"hero": "world", "kind": "keycard", "name": "Level 2"}     # the lead's "green key"
MINOR_AT_CANISTERS = ("aria.loc.item_05", "aria.loc.item_0b")      # 00-05's and 00-16's soul canisters
CANDLES = ("aria.loc.item_73", "aria.loc.item_74", "aria.loc.item_75")
# the castle's places the check visits: (room, collected flag) of a room pickup there, and the hero's place in the room
CASTLE_TAKES = {"castle": ((0, 5), 17), "reservoir": ((7, 3), 27), "cemetery": ((7, 51), 104)}
PLACES = {"castle": (215, 300), "reservoir": (112, 88), "cemetery": (100, 136)}   # 07-51: beside the item
CEMETERY = 12                                          # Aria's own area number for it (cvaos sub_0800FCB8)
STATION_KEY = (SOP.AREA, SOP.ROOM, SOP.BX, SOP.BY)    # Sector 4 room 23, block (57, 19)
FLAGS = 0x02000360                                     # Aria's collected flags
TANKS, MAJORS = 0x02037200, 0x030006B4                 # MARS TanksCollected, MiscProgress +8 MajorLocations
CUR_SECTOR, CUR_AREA = 0x0200009E, 0x0300002C
BG0_MAP, BG_PAL, OBJ_VRAM, OAM = 0x0600E000, 0x05000000, 0x06010000, 0x07000000
TILE, ROW, CELL = 0x39, 13, (6, 3)
FONT, WIDTHS = 0x08509876, 0x080E2EC0                  # Aria's small font and its widths (src/aria/symbols.txt)
AMMO_DIGITS = 0x083E7A9C                               # Fusion's sAmmoDigitsGfx (src/soma/symbols.txt)
OBJ_TILE = {"samus": 0x3F, "soma": 0x7B}
OBJ_X, OBJ_Y = 100, 10
FMSG = 0x0203F200                                      # src/kernel/include/fmsg.h: the two-line box's phase


def mutation():
    m = os.environ.get("COMPASS_MUTATE", "")
    return m, ({MUT_DEFINES[m]: 1} if m in MUT_DEFINES else None)


# ---------------------------------------------------------------- the seed and what counts where

def castle_rooms_of_entities():
    """({entity record: (sector, room)}, the Aria ROM) from the vanilla Aria ROM's own room lists."""
    A = aria_doors.Aria()
    out = {}
    for (s, r), hdr in A.rooms().items():
        p, n = A.w(hdr + 0x14), 0
        while p and struct.unpack_from("<h", A.b, p - 0x08000000)[0] != 0x7FFF and n < 300:
            out[p] = (s, r)
            p += 12
            n += 1
    return out, A


def cemetery_rooms(A):
    """Sector 7's rooms of the Underground Cemetery, worked out here from the vanilla ROM's door lists: room 7-13 (Aria's
    own banner room for area 12, cvaos sub_0800FCB8) and the rooms no way from 0-0 reaches without it."""
    rooms = A.rooms()
    by_hdr = {h: k for k, h in rooms.items()}
    adj = {k: set() for k in rooms}
    for k, h in rooms.items():
        for d in A.doors(h):
            if d["dest"] in by_hdr:
                adj[k].add(by_hdr[d["dest"]])
                adj[by_hdr[d["dest"]]].add(k)

    def reach(cut):
        seen, todo = {(0, 0)}, [(0, 0)]
        while todo:
            for o in adj[todo.pop()]:
                if o not in seen and o != cut:
                    seen.add(o)
                    todo.append(o)
        return seen
    return {r for s, r in reach(None) - reach((7, 13))}


def area_of(sector, room, cem):
    return CEMETERY if sector == 7 and room in cem else sector


def seedspec(out):
    """Seed 1 with the check's castle and station locations in its compass list (00-05's flag 17, the Reservoir's
    07-03 flag 27, the Cemetery's 07-51 flag 104; Sector 4 room 23's spot). Returns (path, spec, {name: id})."""
    import rando.gen.core as core
    import rando.gen.data as gdata
    spec = copy.deepcopy(core.generate({}, 1, gdata.load_dir()).spec)
    rooms, A = castle_rooms_of_entities()
    ids = {}
    for loc in spec["locations"]:
        ref = loc.get("ref", {})
        if "entity" in ref:
            e = int(ref["entity"], 16)
            for name, (room, flag) in CASTLE_TAKES.items():
                if rooms.get(e) == room and A.h(e + 8) == flag:
                    ids[name] = loc["id"]
        if ref.get("mars") == "minor" and (ref["area"], ref["room"], ref["block_x"], ref["block_y"]) == STATION_KEY:
            ids["station"] = loc["id"]
    if set(ids) != set(CASTLE_TAKES) | {"station"}:
        raise RuntimeError("seed 1 names no location for some of the check's places: %r" % ids)
    key = next(l["item"] for l in spec["locations"] if l["item"].get("name") == KEYCARD["name"])
    tank = next(l["item"] for l in spec["locations"] if l["item"].get("name") == "Missile Tank")
    for loc in spec["locations"]:                # 2026-11-26: sector 0's two vanilla soul canisters hold a minor item
        if loc["id"] in MINOR_AT_CANISTERS:     # (not counted: the breakage by-vanilla counts them, two too many)
            loc["item"] = dict(tank)
            loc["foreign"] = True
    potion = next(l["item"] for l in spec["locations"] if l["item"].get("name") == "Potion")
    for loc in spec["locations"]:                # the castle's three candles: this image is no patcher's, so they stay
        if loc["id"] in CANDLES:                 # Aria's candles (rando-candles reads the patcher's): nothing counted
            loc["item"] = dict(potion)
            loc["foreign"] = False
    spec["compass"]["locations"] = [i for i in spec["compass"]["locations"] if i not in CANDLES]
    for loc in spec["locations"]:
        if loc["id"] == ids["castle"]:
            loc["item"] = dict(key)              # the green keycard at 00-05's flag 17 (counted by its kind)
            loc["foreign"] = False
    for name, lid in ids.items():
        if name != "castle" and lid not in spec["compass"]["locations"]:
            spec["compass"]["locations"].append(lid)
    path = os.path.join(out, "seedspec.json")
    with open(path, "w") as f:
        json.dump(spec, f, indent=1)
    return path, spec, ids


def castle_seed(out):
    """seeds/samus-pickups.json with 00-05's Missile Tank of flag 17 (x 208, y 248) the green keycard."""
    import samus_pickups as SAP  # noqa: E402
    s = SAP.load("seeds/samus-pickups.json")
    rows = [r for r in s["pickups"] if r["room"] == "00-05" and (r["x"], r["y"]) == (208, 248)]
    if len(rows) != 1:
        raise RuntimeError("the castle seed has no single pickup at 00-05 (208, 248)")
    rows[0]["gets"] = KEYCARD["name"]
    s["name"] = "compass-test"
    path = os.path.join(out, "castle-seed.json")
    with open(path, "w") as f:
        json.dump(s, f, indent=1)
    return path


def counted(spec, img_bytes):
    """(castle {area: [flag]}, station {area: [minor index | 0x80 | major]}, the Cemetery's rooms) as this check works
    them out."""
    rooms, A = castle_rooms_of_entities()
    cem = cemetery_rooms(A)
    p = struct.unpack_from("<I", img_bytes, SP.MINOR_LOCATIONS_PTR - 0x08000000)[0] - 0x08000000
    minors = {}
    for i in range(0x80):
        e = img_bytes[p + 16 * i:p + 16 * i + 16]
        if not any(e):
            break
        minors.setdefault((e[0], e[1], e[3], e[4]), i)
    locs = {loc["id"]: loc for loc in spec["locations"]}
    castle, station = {}, {}
    base = set(spec["compass"]["locations"])
    # what should count, by what a spot holds (the lead, 2026-11-26): the generator's list, the keycards and Metroids;
    # never a spot for what it held in vanilla (00-05's and 00-16's canisters hold a Missile Tank here)
    for lid in [loc["id"] for loc in spec["locations"] if loc["id"] in base or (
            not loc["id"].startswith("aria.drop.") and loc["item"].get("kind") in ("keycard", "metroid"))]:
        ref = locs[lid]["ref"]
        if "entity" in ref:
            e = int(ref["entity"], 16)
            castle.setdefault(area_of(rooms[e][0], rooms[e][1], cem), []).append(A.h(e + 8))
        elif ref.get("mars") == "minor":
            station.setdefault(ref["area"], []).append(minors[(ref["area"], ref["room"], ref["block_x"],
                                                               ref["block_y"])])
        else:
            k = MARS_SOURCES.index(ref["source"])
            m = SP.MAJOR_IDS[k] or SP.SECURITY_SPOTS[k]
            station.setdefault(m[0], []).append(0x80 | k)
    return castle, station, cem


def want_castle(t, castle, cem):
    a = area_of(t.read(CUR_SECTOR, 8), t.read(CUR_SECTOR + 1, 8), cem)
    fl = bytes(t.mem(FLAGS, 32))
    return a, sum(1 for f in castle.get(a, []) if not (fl[f >> 3] >> (f & 7)) & 1)


def want_station(t, station):
    a = t.read(CUR_AREA, 8)
    tanks, majors = bytes(t.mem(TANKS, 16)), t.read(MAJORS, 32)
    left = 0
    for e in station.get(a, []):
        taken = (majors >> (e & 31)) & 1 if e & 0x80 else (tanks[e >> 3] >> (e & 7)) & 1
        left += not taken
    return a, left


# ---------------------------------------------------------------- what the HUD shows

def close_fmsg(t):
    """Batch 16 (src/aria/fmsg.c): a Samus item taken on the way (a room request can set the hero down on one) shows
    the castle's two-line box, which stops the world until A; A, as a player would, before the check goes on. Returns
    the boxes closed."""
    n = 0
    while t.read(FMSG, 8) and n < 4:
        t.run(25)
        t.keys("A")
        t.run(2)
        t.keys("none")
        t.run(6)
        n += 1
    return n


def castle_glyphs(rom, pal, v):
    """The compass's two tiles for v (16 words), from the ROM's small font and palette row `pal` (16 colours)."""
    hi, lo, fill, edge = 0, 1 << 30, 1, 1
    for k in range(1, 16):
        c = pal[k]
        lum = (c & 31) + (c >> 5 & 31) + (c >> 10 & 31)
        if lum > hi:
            hi, fill = lum, k
        if lum < lo:
            lo, edge = lum, k
    rows, x = [0] * 8, 0
    for d in ([v // 10, v % 10] if v >= 10 else [v]):
        c = 0x30 + d - 0x20
        g = rom[FONT - 0x08000000 + 10 * c:FONT - 0x08000000 + 10 * c + 7]
        w = rom[WIDTHS - 0x08000000 + 4 * c:WIDTHS - 0x08000000 + 4 * c + 2]
        mask = (0xFF00 >> w[1]) & 0xFF
        for r in range(7):
            rows[r + 1] |= ((((g[r] << w[0]) & mask) << 8) >> x)
        x += w[1]
    out = [0] * 16
    for r in range(8):
        ink, near = rows[r], 0
        for k in range(max(0, r - 1), min(7, r + 1) + 1):
            near |= rows[k] | rows[k] << 1 | rows[k] >> 1
        near &= 0xFFFF & ~ink
        for px in range(16):
            bit = 0x8000 >> px
            p = fill if ink & bit else edge if near & bit else 0
            out[(px >> 3) * 8 + r] |= p << (4 * (px & 7))
    return out


def castle_shown(t, rom):
    """(the number the castle's cells show, or None, and what was read)."""
    m = [t.read(BG0_MAP + 2 * (CELL[1] * 32 + CELL[0] + i), 16) for i in range(2)]
    got = {"cells": ["0x%04X" % c for c in m]}
    if m != [ROW << 12 | TILE, ROW << 12 | (TILE + 1)]:
        return None, got
    pal = [t.read(BG_PAL + ROW * 32 + 2 * k, 16) for k in range(16)]
    words = list(struct.unpack("<16I", bytes(t.mem(0x06000000 + TILE * 32, 64))))
    for v in range(100):
        if castle_glyphs(rom, pal, v) == words:
            return v, got
    got["tiles"] = [hex(w) for w in words]
    return None, got


def station_tile(img_bytes, v):
    g = img_bytes[AMMO_DIGITS - 0x08000000:AMMO_DIGITS - 0x08000000 + 11 * 32]
    t, o = (v // 10 if v >= 10 else 10) * 32, (v % 10) * 32
    out = bytearray()
    for r in range(8):
        out += g[t + 4 * r:t + 4 * r + 2] + g[o + 4 * r:o + 4 * r + 2]
    return bytes(out)


def station_shown(t, img_bytes, hero):
    tile = OBJ_TILE[hero]
    oam = bytes(t.mem(OAM, 1024))
    ent = None
    for i in range(128):
        a0, a1, a2 = struct.unpack_from("<HHH", oam, 8 * i)
        if a0 & 0x300 == 0x200:
            continue
        if (a0 & 0xFF, a1 & 0x1FF, a2 & 0x3FF, a2 >> 12, a0 >> 14, a1 >> 14) == (OBJ_Y, OBJ_X, tile, 3, 0, 0):
            ent = i
            break
    got = {"oam_entry": ent}
    if ent is None:
        return None, got
    pix = bytes(t.mem(OBJ_VRAM + tile * 32, 32))
    for v in range(100):
        if station_tile(img_bytes, v) == pix:
            return v, got
    got["tile"] = pix.hex()
    return None, got


# ---------------------------------------------------------------- the check

def compass(check="compass"):
    if C.base_unavailable(BASE):
        return C.base_unavailable(BASE)
    out = C.out_dir(check)
    mut, defines = mutation()
    path, spec, ids = seedspec(out)
    o = dict(C.base_opts(BASE))
    o.update(units="all", front_end=True, hero_screen=True, hero_units=True, test_hooks="hero-probe",
             samus_pickups=castle_seed(out), soma_pickups="seeds/soma-pickups.json", one_pool=True,
             defines=defines, seed_tables=path)
    img, info = C.build_variant("compass" + ("-" + mut if mut else ""), **o)
    lay = layout.load()
    start, end = lay.seed_table("compass")
    if mut == "table-area":
        b = bytearray(open(img, "rb").read())
        at = start - lay.image_base
        for i, j in ((CW.CASTLE_INDEX, CW.CASTLE_INDEX + 2), (CW.STATION_INDEX + 6, CW.STATION_INDEX + 8)):
            b[at + i:at + i + 2], b[at + j:at + j + 2] = b[at + j:at + j + 2], b[at + i:at + i + 2]
        open(img, "wb").write(b)
    img_bytes = open(img, "rb").read()
    rom = verify_roms.verified_rom("aria")
    castle, station, cem = counted(spec, img_bytes)
    res = {"base": BASE, "mutation": mut or None, "locations": ids, "cemetery_rooms": sorted(cem),
           "castle_counted": {str(k): v for k, v in sorted(castle.items())},
           "station_counted": {str(k): v for k, v in sorted(station.items())},
           "table": CW.decode(img_bytes[start - lay.image_base:start - lay.image_base + CW.USED])}
    problems = []

    def want(cond, msg, *a):
        if not cond:
            problems.append(msg % a if a else msg)

    want(CASTLE_FLAG in castle.get(0, []) and 27 in castle.get(7, []) and 104 in castle.get(CEMETERY, [])
         and 68 in station.get(4, []), "the seed's counted lists lack the check's locations: %r", res)
    tsplit = res["table"]["split"]
    want(tsplit == {"area": CEMETERY, "sector": 7, "rooms": sorted(cem)},
         "the table's split %r is not the Cemetery as worked out here (%r)", tsplit, sorted(cem))
    S = savelayout.load(one_pool=True)
    delta = lay.aria_delta
    elf = os.path.join(C.projconfig.ROOT, info["units"]["samus"]["elf"])
    ours = SPK._symbol(elf, "sm_pk_update")

    def castle_step(t, tag, place="castle", take=True):
        r = res[tag] = {}
        (sector, room), flag = CASTLE_TAKES[place]
        want(to_room(t, sector, room, *PLACES[place]), "%s: %02d-%02d was not entered", tag, sector, room)
        t.run(10)
        r["boxes_closed"] = close_fmsg(t)
        r["want_before"] = want_castle(t, castle, cem)
        r["shown_before"] = castle_shown(t, rom)
        t.shot(os.path.join(out, "%s-before.png" % tag))
        want(r["want_before"][0] == area_of(sector, room, cem), "%s: the area is %r", tag, r["want_before"])
        want(r["shown_before"][0] is not None and r["shown_before"][0] == r["want_before"][1],
             "%s: before the take the castle's number is %r, wanted %r", tag, r["shown_before"], r["want_before"])
        if not take:
            return
        want(take_onto_him(t, delta, ours, flag), "%s: the flag-%d item was not taken", tag, flag)
        t.run(6)
        want(SPK.flag_set(t, flag), "%s: Aria's flag %d not set", tag, flag)
        r["want_after"] = want_castle(t, castle, cem)
        r["shown_after"] = castle_shown(t, rom)
        t.shot(os.path.join(out, "%s-after.png" % tag))
        want(r["want_after"][1] == r["want_before"][1] - 1 and r["shown_after"][0] == r["want_after"][1],
             "%s: after the take the castle's number is %r, wanted %r (before %r)", tag, r["shown_after"],
             r["want_after"], r["want_before"])

    def station_step(t, tag, hero):
        r = res[tag] = {}
        want((t.read(CUR_AREA, 8), t.read(0x0300002D, 8)) == (SOP.AREA, SOP.ROOM), "%s: not in Sector 4 room 23",
             tag)
        want(t.read(0x03006000, 8) == (hero == "soma"), "%s: not %s on the station", tag, hero)
        r["want_before"] = want_station(t, station)
        r["shown_before"] = station_shown(t, img_bytes, hero)
        t.shot(os.path.join(out, "%s-before.png" % tag))
        want(r["shown_before"][0] is not None and r["shown_before"][0] == r["want_before"][1],
             "%s: before the take the station's number is %r, wanted %r", tag, r["shown_before"], r["want_before"])
        SOP.to_tank(t)
        touched, closed = SOP.wait_box(t, r, "box")
        want(touched is not None and closed is not None, "%s: no touch of the tank spot, or its box stayed", tag)
        t.run(4)
        want((t.read(TANKS + 68 // 8, 8) >> (68 % 8)) & 1, "%s: MARS's bit 68 not set", tag)
        r["want_after"] = want_station(t, station)
        r["shown_after"] = station_shown(t, img_bytes, hero)
        t.shot(os.path.join(out, "%s-after.png" % tag))
        want(r["want_after"][1] == r["want_before"][1] - 1 and r["shown_after"][0] == r["want_after"][1],
             "%s: after the take the station's number is %r, wanted %r (before %r)", tag, r["shown_after"],
             r["want_after"], r["want_before"])

    model = crossings.resolve(crossings.load(), lay)
    arrival = crossings.parse_arrival(SOP.ARRIVAL, model)
    # A: Soma in the castle
    p = Play(img, out, "tmp-a")
    t = p.t
    try:
        aid = p.new(soma=True)
        want(aid is not None and aria_in_play(t), "A: New as Soma did not reach the castle (%r)", aid)
        castle_step(t, "A-castle-soma")
        castle_step(t, "A-reservoir-soma", "reservoir", take=False)
        castle_step(t, "A-cemetery-soma", "cemetery")
        own_trace(t, out, "a", info, S, want, res)
    finally:
        t.close()
    # B: Samus on the station, then in the castle
    p = Play(img, out, "tmp-b")
    t = p.t
    try:
        aid = p.new(soma=False)
        want(aid is not None and p.fusion_lit(), "B: New as Samus did not reach the station (%r)", aid)
        aid = p.exit_to(arrival)
        want(aid is not None and p.fusion_lit(), "B: no arrival in Sector 4's tube room (%r)", aid)
        station_step(t, "B-station-samus", "samus")
        aid = p.exit_to(TUBE_ROOM)
        want(aid == TUBE_ROOM and p.fusion_lit(), "B: no arrival in Sector 1's tube room (%r)", aid)
        t.keys("LEFT")
        aid = F.catch_entry(t, 400)
        t.keys("none")
        want(aid is not None and aid & 0x8000, "B: LEFT made no crossing into the castle (%r)", aid)
        want(aria_in_play(t), "B: the castle is not in play")
        castle_step(t, "B-castle-samus")
        castle_step(t, "B-cemetery-samus", "cemetery")
        own_trace(t, out, "b", info, S, want, res)
    finally:
        t.close()
    # C: Soma on the station
    p = Play(img, out, "tmp-c")
    t = p.t
    try:
        p.new()
        p.wait_aria()
        block = bytearray(t.mem(0x0201325C, 0x190))
        want(p.put_record(bytes(block), 100, 10) is not None, "C: the probe could not write his record")
        aid = p.exit_to(arrival)
        want(aid is not None and p.fusion_lit(), "C: no arrival in Sector 4's tube room (%r)", aid)
        station_step(t, "C-station-soma", "soma")
        own_trace(t, out, "c", info, S, want, res)
    finally:
        t.close()
    res["problems"] = problems
    with open(os.path.join(out, "result.json"), "w") as f:
        json.dump(res, f, indent=1, default=str)
    return not problems, res


CHECKS = {"compass": compass}
