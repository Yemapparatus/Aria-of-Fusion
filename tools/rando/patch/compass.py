"""The compass's table (the playtest batch after R2, lane CP; docs/design/m15-compass.md): per area, the locations the
number beside each hero's HP counts, as the games' own "taken" flags name them. Read by src/aria/compass.c (the castle,
both heroes) and src/soma/hud.c (the station, both heroes) at every HUD draw.

The generator decides which locations count (SeedSpec "compass", tools/rando/gen/compass.py); this writer finds, for
each one, its area and the flag that says it is taken, from the image itself (no ROM byte in this file):

  a castle pickup   (SeedSpec ref "entity", a vanilla address)  its room's area: the sector (Aria's own "currentArea",
                    EWRAM 0x0200009E; the room lists walked from GetRoomPointer's literal, as tools/aria_doors.py walks
                    the ROM), or the Underground Cemetery (below); and the entity's collected flag (+8, a bit index into
                    EWRAM 0x02000360, set by every take: Aria's own, Samus's and Soma's of a Fusion item;
                    docs/design/m14-foreign-items.md 4.2)
  one of the three candles (tools/rando/patch/compose.py CANDLE_FLAGS)  the same, when the image's entity is a room
                    pickup (compose made it one: --seedspec, the patcher); when it is still the ROM's candle (a test
                    image built with --seed-tables, whose castle spots are the caller's tables and the ROM's own, so
                    the seed's thing is not there) it is left out: nothing there can be taken (lane D2, 2026-11-26)
  The Underground Cemetery (the lead, 2026-11-22: "Split the Cemetery"): Aria's own area-name banner (cvaos
  sub_0800FCB8) names area 12 for room 7-13 of sector 7 alone; the Cemetery is that room and every room whose every way
  to the castle's start (0-0) passes through it, by the rooms' own door lists (the image's): 7-13, 16, 22, 34-37, 41,
  51-55 (m15-compass.md 2.3). Those rooms count as area 12, the rest of sector 7 as the Underground Reservoir.
  a station minor   (ref "minor": area, room, block x, y)  its area and its index in MARS's MinorLocations list (the
                    image's own, through MinorLocationsPointer 0x087FF004): a bit of MARS's TanksCollected (EWRAM
                    0x02037200), set by FinishCollectingTank whoever takes it
  a station major   (ref "major": MARS's source)  MARS's major location number (tools/rando/patch/compose.py
                    MARS_SOURCES) with 0x80 added, its area from tools/soma_pickups.py MAJOR_IDS / SECURITY_SPOTS: a
                    bit of MARS's MiscProgress MajorLocations word (IWRAM 0x030006B4), set by ObtainMajorLocation

Table (version 2; 0x180 bytes used):
  +0x00  u8   version (2)
  +0x01  u8   flags: bit 0 the compass is on (the seed's setting)
  +0x02  u8   castle areas indexed (16)       +0x03  u8   station areas indexed (8)
  +0x04  16 x (u8 first, u8 count)  the castle's list by area (0-11 the sectors, 12 the Underground Cemetery)
  +0x24   8 x (u8 first, u8 count)  the station's list by area
  +0x34  u8   the split area (12, 0xFF none)  +0x35  u8   the sector it is taken from (7)
  +0x38  u8[8]  that sector's rooms in the split area, a bit by room (room r: byte r >> 3, bit r & 7)
  +0x40  u8[0xC0]  the castle's list: collected-flag indexes (1-255)
  +0x100 u8[0x80]  the station's list: a minor index (0-103 on the MARS base), or 0x80 | a major number (0-23)
An image built without a SeedSpec, or one whose SeedSpec has no "compass": version, flags 0, empty lists (no number).
"""
import os
import sys

_TOOLS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _TOOLS not in sys.path:
    sys.path.insert(0, _TOOLS)
import aria_doors  # noqa: E402
import layout as layoutlib  # noqa: E402
import soma_pickups  # noqa: E402

from . import PatchError, put, table  # noqa: E402
from .compose import CANDLE_FLAGS, MARS_SOURCES  # noqa: E402

OWNS = ("compass",)
VERSION = 2
ON = 0x01
CASTLE_AREAS, STATION_AREAS = 16, 8
CASTLE_INDEX, STATION_INDEX = 0x04, 0x24
SPLIT_AREA, SPLIT_SECTOR, SPLIT_ROOMS = 0x34, 0x35, 0x38
CEMETERY = 12                           # Aria's own number for the Underground Cemetery (cvaos sub_0800FCB8)
CEMETERY_ENTRANCE = (7, 13)             # the room sub_0800FCB8 names it for
CASTLE_START = (0, 0)
CASTLE_LIST, CASTLE_CAP = 0x40, 0xC0
STATION_LIST, STATION_CAP = 0x100, 0x80
MAJOR = 0x80
USED = 0x180
FIELDS = {"compass": {"version": 0x00, "flags": 0x01}}
DEFINES = {"AOF_SEED_COMPASS_TABLE_VERSION": VERSION, "AOF_SEED_COMPASS_ON": ON,
           "AOF_SEED_COMPASS_CASTLE_N": CASTLE_AREAS, "AOF_SEED_COMPASS_STATION_N": STATION_AREAS,
           "AOF_SEED_COMPASS_CASTLE_INDEX": CASTLE_INDEX, "AOF_SEED_COMPASS_STATION_INDEX": STATION_INDEX,
           "AOF_SEED_COMPASS_CASTLE_LIST": CASTLE_LIST, "AOF_SEED_COMPASS_STATION_LIST": STATION_LIST,
           "AOF_SEED_COMPASS_MAJOR": MAJOR, "AOF_SEED_COMPASS_SPLIT_AREA": SPLIT_AREA,
           "AOF_SEED_COMPASS_SPLIT_SECTOR": SPLIT_SECTOR, "AOF_SEED_COMPASS_SPLIT_ROOMS": SPLIT_ROOMS}
ENTITY_PICKUP = 4                       # a room entity's type byte (+5): a room pickup (tools/samus_pickups.py)
MINORS = 0x80                           # at most (a station entry's bit 7 marks a major); the list ends at an
                                        # all-zero entry: 104 entries on the MARS base (0-103; VERIFIED, read: its
                                        # inc/structs.inc says 103, but Sector 6 room 39's second spot is entry 103)


class _Image:
    """Reads of the assembled image by vanilla address: Aria through the layout's delta, Fusion as it lies (the
    Fusion half is not relocated)."""

    def __init__(self, image, layout):
        self.b, self.L = image, layoutlib.Layout(layout)
        self.delta = self.L.delta("aria")

    def _at(self, combined, n):
        o = self.L.offset(combined)
        return int.from_bytes(self.b[o:o + n], "little")

    def aria(self, vaddr, n=4):
        return self._at(self.L.to_combined("aria", vaddr), n)

    def aria_ptr(self, vaddr):
        """An Aria pointer word, back to a vanilla address (0 stays 0)."""
        p = self.aria(vaddr)
        if p == 0:
            return 0
        g, v = self.L.from_combined(p)
        if g != "aria":
            raise PatchError("compass: the Aria pointer at 0x%08X (0x%08X) is not into Aria" % (vaddr, p))
        return v

    def fusion(self, addr, n=4):
        return self._at(addr, n)


def castle_rooms(img):
    """({entity record (vanilla address): (sector, room)}, {(sector, room): set of rooms its doors lead to}) of the
    castle, from the image's room lists, entity lists and door lists (door records of 16 bytes, +0 the room led to)."""
    ents, hdrs, doors = {}, {}, {}
    lst = img.aria_ptr(aria_doors.SECTOR_TABLE_PTR)
    for s, n in enumerate(aria_doors.ROOM_COUNTS):
        rooms = img.aria_ptr(lst + 4 * s)
        for r in range(n):
            h = img.aria_ptr(rooms + 4 * r)
            hdrs[h] = (s, r)
            p, k = img.aria_ptr(h + 0x14), 0
            while p and img.aria(p, 2) != 0x7FFF and k < 300:
                ents[p] = (s, r)
                p += 12
                k += 1
            d = img.aria_ptr(h + 0x18)
            doors[(s, r)] = [img.aria_ptr(d + 16 * i) for i in range(img.aria(h + 0x1C, 2))] if d else []
    adj = {k: set() for k in hdrs.values()}
    for k, dests in doors.items():
        for h in dests:
            if h in hdrs:
                adj[k].add(hdrs[h])
                adj[hdrs[h]].add(k)
    return ents, adj


def behind(adj, start, gate):
    """The room `gate` and the rooms every way from `start` to which passes through it (the door graph, both ways)."""
    def reach(cut):
        seen, todo = {start}, [start]
        while todo:
            for o in adj[todo.pop()]:
                if o not in seen and o != cut:
                    seen.add(o)
                    todo.append(o)
        return seen
    return reach(None) - reach(gate)


def cemetery(adj):
    """(sector, set of its rooms) of the Underground Cemetery."""
    rooms = behind(adj, CASTLE_START, CEMETERY_ENTRANCE)
    if {s for s, r in rooms} != {CEMETERY_ENTRANCE[0]} or max(r for s, r in rooms) >= 64:
        raise PatchError("compass: the rooms behind 7-13 are not sector 7's first 64: %s" % sorted(rooms))
    return CEMETERY_ENTRANCE[0], {r for s, r in rooms}


def mars_minors(img):
    """{(area, room, block x, block y): index} of MARS's minor locations in the image."""
    base = img.fusion(soma_pickups.MINOR_LOCATIONS_PTR)
    if not 0x08000000 <= base < 0x08800000 - MINORS * soma_pickups.MINOR_SIZE:
        raise PatchError("compass: the image has no MARS minor location list (its Fusion half is not MARS's)")
    out = {}
    for j in range(MINORS):
        a = base + j * soma_pickups.MINOR_SIZE
        if not any(img.fusion(a + k, 4) for k in range(0, soma_pickups.MINOR_SIZE, 4)):
            break                                                   # the list's end
        key = (img.fusion(a, 1), img.fusion(a + 1, 1), img.fusion(a + 3, 1), img.fusion(a + 4, 1))
        out.setdefault(key, j)
    return out


def major_area(k):
    m = soma_pickups.MAJOR_IDS[k] if soma_pickups.MAJOR_IDS[k] is not None else soma_pickups.SECURITY_SPOTS.get(k)
    if m is None:
        raise PatchError("compass: MARS major location %d has no room" % k)
    return m[0]


# The lead (2026-11-24): "Samus picked up a green key and the soul compass didn't decrease": the keycards and the
# Infant Metroids count too. Added here, at the table, to the SeedSpec's list (tools/rando/gen/compass.py), whose file
# is one of the data version's sources: changing it there would move every placement.
# The lead (2026-11-26): "Major item checks count against the compass even when they've been replaced with minor
# checks. Ensure that the compass only goes down when progression items or soul canisters are picked up": a spot
# counts by what it holds, never by what it held in vanilla, so the castle's ten soul canisters no longer count
# whatever they hold (2026-11-24's Reading, withdrawn): a canister counts when it holds a soul (the generator's list).
# Breakages (COMPASS_MUTATE): no-keys adds no keycard or Metroid; by-vanilla counts the ten canisters whatever they
# hold, as on 2026-11-24.
WORLD_KINDS = ("keycard", "metroid")
# the castle's vanilla soul canisters (m7-samus-mode.md 2), for the breakage only
CASTLE_CANISTERS = frozenset("aria.loc.item_%s" % k for k in ("05", "0b", "23", "30", "39", "43", "51", "5e", "66",
                                                               "69"))


def counted(spec):
    """The SeedSpec's counted locations, as listed, then the keycards and Metroids it does not list, in SeedSpec
    order."""
    listed = list((spec.get("compass") or {}).get("locations") or ())
    mut = os.environ.get("COMPASS_MUTATE")
    if mut == "no-keys":
        return listed
    have = set(listed)
    return listed + [loc["id"] for loc in spec.get("locations", ()) if loc["id"] not in have and (
        (mut == "by-vanilla" and loc["id"] in CASTLE_CANISTERS)
        or (not loc["id"].startswith("aria.drop.") and loc.get("item", {}).get("kind") in WORLD_KINDS))]


def lists(spec, image_of):
    """(castle {area: [flag]}, station {area: [entry]}, split (area, sector, rooms) or None) for the SeedSpec's counted
    locations; image_of() gives the image's reader (made only when a location needs it: the unit tests' small layouts
    have no games)."""
    sec = spec.get("compass") if spec.get("format") == "aof-seedspec" else None
    castle, station = {}, {}
    if not sec or not sec.get("locations"):
        return castle, station, None
    img = image_of()
    locs = {loc["id"]: loc for loc in spec["locations"]}
    ents, adj = castle_rooms(img)
    split_sector, split_rooms = cemetery(adj)
    minors = None
    for lid in counted(spec):
        loc = locs.get(lid)
        if loc is None:
            raise PatchError("compass: %s is not a location of the seed" % lid)
        ref = loc.get("ref", {})
        if loc["world"] == "aria" and "entity" in ref:
            e = int(ref["entity"], 16)
            if (lid in CANDLE_FLAGS and e in ents and img.aria(e + 5, 1) != ENTITY_PICKUP
                    and os.environ.get("COMPASS_MUTATE") != "candles-refused"):
                continue                     # a candle the image keeps as the ROM's (--seed-tables): nothing to take
            if e not in ents or img.aria(e + 5, 1) != ENTITY_PICKUP:
                raise PatchError("compass: %s (entity 0x%08X) is not a room pickup of the castle" % (lid, e))
            flag = img.aria(e + 8, 2)
            if not 0 < flag < 0x100:
                raise PatchError("compass: %s has collected flag %d, outside 1-255" % (lid, flag))
            s, r = ents[e]
            castle.setdefault(CEMETERY if (s == split_sector and r in split_rooms) else s, []).append(flag)
        elif loc["world"] == "fusion" and ref.get("mars") == "minor":
            if minors is None:
                minors = mars_minors(img)
            key = (ref["area"], ref["room"], ref["block_x"], ref["block_y"])
            if key not in minors:
                raise PatchError("compass: %s (area %d room %d block %d, %d) is not one of MARS's minor locations"
                                 % ((lid,) + key))
            station.setdefault(ref["area"], []).append(minors[key])
        elif loc["world"] == "fusion" and ref.get("mars") == "major":
            k = MARS_SOURCES.index(ref["source"])
            station.setdefault(major_area(k), []).append(MAJOR | k)
        else:
            raise PatchError("compass: %s is neither a castle pickup nor a station spot (a drop counts nowhere)" % lid)
    return castle, station, (CEMETERY, split_sector, split_rooms)


def encode(spec, image_of, size):
    castle, station, split = lists(spec, image_of)
    on = bool(spec.get("compass", {}).get("on")) if spec.get("format") == "aof-seedspec" else False
    b = bytearray(size)
    b[0], b[1], b[2], b[3] = VERSION, ON if on else 0, CASTLE_AREAS, STATION_AREAS
    b[SPLIT_AREA] = 0xFF
    if split:
        b[SPLIT_AREA], b[SPLIT_SECTOR] = split[0], split[1]
        for r in split[2]:
            b[SPLIT_ROOMS + (r >> 3)] |= 1 << (r & 7)
    for by, n, index, at, cap, what in ((castle, CASTLE_AREAS, CASTLE_INDEX, CASTLE_LIST, CASTLE_CAP, "castle area"),
                                        (station, STATION_AREAS, STATION_INDEX, STATION_LIST, STATION_CAP,
                                         "station area")):
        first = 0
        for a in range(n):
            entries = by.pop(a, [])
            if first + len(entries) > cap:
                raise PatchError("compass: more than %d counted locations in the %ss" % (cap, what))
            b[index + 2 * a], b[index + 2 * a + 1] = first, len(entries)
            b[at + first:at + first + len(entries)] = bytes(entries)
            first += len(entries)
        if by:
            raise PatchError("compass: a %s outside 0-%d: %s" % (what, n - 1, sorted(by)))
    return bytes(b)


def write(image, spec, layout):
    start, end = table(layout, "compass")
    if end - start < USED:
        raise PatchError("compass: the table needs 0x%X bytes" % USED)
    put(image, layout, "compass", encode(spec, lambda: _Image(image, layout), end - start))


def decode(data):
    """The table's facts from its bytes (for tools and checks): {"on", "castle": {area: [flag]}, "station": {area:
    [entry]}, "split": None or {"area", "sector", "rooms"}}."""
    if data[0] != VERSION:
        raise PatchError("compass: version %d, not %d" % (data[0], VERSION))
    out = {"on": bool(data[1] & ON), "castle": {}, "station": {}, "split": None}
    if data[SPLIT_AREA] != 0xFF:
        out["split"] = {"area": data[SPLIT_AREA], "sector": data[SPLIT_SECTOR],
                        "rooms": [r for r in range(64) if data[SPLIT_ROOMS + (r >> 3)] >> (r & 7) & 1]}
    for key, n, index, at in (("castle", data[2], CASTLE_INDEX, CASTLE_LIST),
                              ("station", data[3], STATION_INDEX, STATION_LIST)):
        for a in range(n):
            first, count = data[index + 2 * a], data[index + 2 * a + 1]
            if count:
                out[key][a] = list(data[at + first:at + first + count])
    return out
