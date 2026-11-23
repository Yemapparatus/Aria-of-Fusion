"""The compass's table (the playtest batch after R2, lane CP; docs/design/m15-compass.md): per area, the locations the
number beside each hero's HP counts, as the games' own "taken" flags name them. Read by src/aria/compass.c (the castle,
both heroes) and src/soma/hud.c (the station, both heroes) at every HUD draw.

The generator decides which locations count (SeedSpec "compass", tools/rando/gen/compass.py); this writer finds, for
each one, its area and the flag that says it is taken, from the image itself (no ROM byte in this file):

  a castle pickup   (SeedSpec ref "entity", a vanilla address)  its room's sector (Aria's own "currentArea", EWRAM
                    0x0200009E; the room lists walked from GetRoomPointer's literal, as tools/aria_doors.py walks the
                    ROM) and the entity's collected flag (+8, a bit index into EWRAM 0x02000360, set by every take:
                    Aria's own, Samus's and Soma's of a Fusion item; docs/design/m14-foreign-items.md 4.2)
  a station minor   (ref "minor": area, room, block x, y)  its area and its index in MARS's MinorLocations list (the
                    image's own, through MinorLocationsPointer 0x087FF004): a bit of MARS's TanksCollected (EWRAM
                    0x02037200), set by FinishCollectingTank whoever takes it
  a station major   (ref "major": MARS's source)  MARS's major location number (tools/rando/patch/compose.py
                    MARS_SOURCES) with 0x80 added, its area from tools/soma_pickups.py MAJOR_IDS / SECURITY_SPOTS: a
                    bit of MARS's MiscProgress MajorLocations word (IWRAM 0x030006B4), set by ObtainMajorLocation

Table (version 1; 0x180 bytes used):
  +0x00  u8   version (1)
  +0x01  u8   flags: bit 0 the compass is on (the seed's setting)
  +0x02  u8   castle areas indexed (16)       +0x03  u8   station areas indexed (8)
  +0x04  16 x (u8 first, u8 count)  the castle's list by sector
  +0x24   8 x (u8 first, u8 count)  the station's list by area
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
from .compose import MARS_SOURCES  # noqa: E402

OWNS = ("compass",)
VERSION = 1
ON = 0x01
CASTLE_AREAS, STATION_AREAS = 16, 8
CASTLE_INDEX, STATION_INDEX = 0x04, 0x24
CASTLE_LIST, CASTLE_CAP = 0x40, 0xC0
STATION_LIST, STATION_CAP = 0x100, 0x80
MAJOR = 0x80
USED = 0x180
FIELDS = {"compass": {"version": 0x00, "flags": 0x01}}
DEFINES = {"AOF_SEED_COMPASS_TABLE_VERSION": VERSION, "AOF_SEED_COMPASS_ON": ON,
           "AOF_SEED_COMPASS_CASTLE_N": CASTLE_AREAS, "AOF_SEED_COMPASS_STATION_N": STATION_AREAS,
           "AOF_SEED_COMPASS_CASTLE_INDEX": CASTLE_INDEX, "AOF_SEED_COMPASS_STATION_INDEX": STATION_INDEX,
           "AOF_SEED_COMPASS_CASTLE_LIST": CASTLE_LIST, "AOF_SEED_COMPASS_STATION_LIST": STATION_LIST,
           "AOF_SEED_COMPASS_MAJOR": MAJOR}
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


def castle_entities(img):
    """{entity record (vanilla address): sector} of every room entity of the castle."""
    out = {}
    lst = img.aria_ptr(aria_doors.SECTOR_TABLE_PTR)
    for s, n in enumerate(aria_doors.ROOM_COUNTS):
        rooms = img.aria_ptr(lst + 4 * s)
        for r in range(n):
            p, k = img.aria_ptr(img.aria_ptr(rooms + 4 * r) + 0x14), 0
            while p and img.aria(p, 2) != 0x7FFF and k < 300:
                out[p] = s
                p += 12
                k += 1
    return out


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


def lists(spec, image_of):
    """(castle {sector: [flag]}, station {area: [entry]}) for the SeedSpec's counted locations; image_of() gives the
    image's reader (made only when a location needs it: the unit tests' small layouts have no games)."""
    sec = spec.get("compass") if spec.get("format") == "aof-seedspec" else None
    castle, station = {}, {}
    if not sec or not sec.get("locations"):
        return castle, station
    img = image_of()
    locs = {loc["id"]: loc for loc in spec["locations"]}
    ents, minors = None, None
    for lid in sec["locations"]:
        loc = locs.get(lid)
        if loc is None:
            raise PatchError("compass: %s is not a location of the seed" % lid)
        ref = loc.get("ref", {})
        if loc["world"] == "aria" and "entity" in ref:
            if ents is None:
                ents = castle_entities(img)
            e = int(ref["entity"], 16)
            if e not in ents or img.aria(e + 5, 1) != ENTITY_PICKUP:
                raise PatchError("compass: %s (entity 0x%08X) is not a room pickup of the castle" % (lid, e))
            flag = img.aria(e + 8, 2)
            if not 0 < flag < 0x100:
                raise PatchError("compass: %s has collected flag %d, outside 1-255" % (lid, flag))
            castle.setdefault(ents[e], []).append(flag)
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
    return castle, station


def encode(spec, image_of, size):
    castle, station = lists(spec, image_of)
    on = bool(spec.get("compass", {}).get("on")) if spec.get("format") == "aof-seedspec" else False
    b = bytearray(size)
    b[0], b[1], b[2], b[3] = VERSION, ON if on else 0, CASTLE_AREAS, STATION_AREAS
    for by, n, index, at, cap, what in ((castle, CASTLE_AREAS, CASTLE_INDEX, CASTLE_LIST, CASTLE_CAP, "castle sector"),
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
    """The table's facts from its bytes (for tools and checks): {"on", "castle": {sector: [flag]}, "station": {area:
    [entry]}}."""
    if data[0] != VERSION:
        raise PatchError("compass: version %d, not %d" % (data[0], VERSION))
    out = {"on": bool(data[1] & ON), "castle": {}, "station": {}}
    for key, n, index, at in (("castle", data[2], CASTLE_INDEX, CASTLE_LIST),
                              ("station", data[3], STATION_INDEX, STATION_LIST)):
        for a in range(n):
            first, count = data[index + 2 * a], data[index + 2 * a + 1]
            if count:
                out[key][a] = list(data[at + first:at + first + count])
    return out
