"""Plain names for the spoiler log (lane R, batch 16; the lead, 2026-11-27: "Change the spoiler log to have more
comprehensible area names"): the castle's areas and the station's sectors by the games' own names, a location as
"area - place", a crossing end by its area, room and side. Pure standard library, no file (the web page runs it); the
crossing ends' facts come from lane X's end table (crossing_ends.world), the rest from lane L's world.

The names (VERIFIED 2026-11-27 in the user's ROMs, offsets only, no byte kept):
  the castle: Aria (USA)'s string table holds the area names as entries "01 00 <name> 06 0A", in the castle's own
    area order from 0x080F8FCE: Castle Corridor, Chapel, Study, Dance Hall, Inner Quarters, Floating Garden, Clock
    Tower, Underground Reservoir, The Arena, Top Floor, Forbidden Area, Chaotic Realm, Underground Cemetery (area 12,
    the area-name banner's own for room 7-13: docs/design/m15-compass.md 2.3); the first twelve also in a second
    list, in another order, from 0x080F8C8A.
  the station: Fusion (USA)'s text (MARS's character map) holds "Main Deck" at 0x086B5AFE and "Sector 1 (SRX)" to
    "Sector 6 (NOC)" in a row from 0x086B5B14: Randovania's region names, the same strings.
Each castle pickup's Fuse area is the area of the room its entity lies in (VERIFIED, run: tools/rando/logic/
convert_aria.Castle on the user's ROM, the Cemetery's thirteen rooms as m15-compass.md lists them), and every enemy's
place's Fuse node lies in its room's area (VERIFIED: aria-drops.json, 0 of its places differ).
"""
from .fill import MUTATION

CASTLE = ("Castle Corridor", "Chapel", "Study", "Dance Hall", "Inner Quarters", "Floating Garden", "Clock Tower",
          "Underground Reservoir", "The Arena", "Top Floor", "Forbidden Area", "Chaotic Realm", "Underground Cemetery")
STATION = ("Main Deck", "Sector 1 (SRX)", "Sector 2 (TRO)", "Sector 3 (PYR)", "Sector 4 (AQA)", "Sector 5 (ARC)",
           "Sector 6 (NOC)")
# Fuse's areas (its graph's and its labels'), each the castle area it lies in; Fuse splits the Underground Reservoir in
# two, its eastern part kept as "(east)" after the area's name
FUSE = {"InnerCorridor": 0, "Chapel": 1, "Study": 2, "DanceHall": 3, "InnerQuarters": 4, "FloatingGardens": 5,
        "ClockTower": 6, "Reservoir": 7, "EasternReservoir": 7, "Arena": 8, "TopFloor": 9, "Forbidden": 10,
        "Chaotic": 11, "Cemetary": 12}
FUSE_PART = {"EasternReservoir": "east"}
ORDER = {n: k for k, n in enumerate(STATION + CASTLE)}       # the station's sectors, then the castle's areas


def castle_area(fuse_area):
    """The castle's name for one of Fuse's areas (None if unknown)."""
    k = FUSE.get(fuse_area)
    return None if k is None else CASTLE[k]


class Names:
    """The plain names of one seed's world W (lane L's) and lane X's end table xw (crossing_ends.world; None: the ends
    are given by their ids)."""

    def __init__(self, W, xw=None):
        self.W, self.xw = W, xw
        self._drop_src = {}
        for e in W.edges:
            if e.get("kind") == "drop":
                self._drop_src.setdefault(e["to"], set()).add(e["from"])

    def area_of(self, lid):
        """The area a location lies in: a castle pickup's or a station spot's (one name), an enemy's drop's (the
        areas of the rooms it lives in, in the games' order)."""
        W = self.W
        L = W.locations[lid]
        if L.get("kind") == "drop":
            names = {castle_area(W.nodes[n].get("area")) for n in self._drop_src.get(L["node"], ())} - {None}
            return ", ".join(sorted(names, key=ORDER.get)) or ", ".join(L.get("areas", ()))
        n = W.nodes[L["node"]]
        if lid.startswith("aria."):
            return castle_area(n.get("area")) or n.get("area", "")
        return n.get("region", "")

    def location(self, lid):
        """A location as "area - place": the castle's "Chapel - Below Teleport Anti-Venom" (Fuse's own place, its
        vanilla item named last), the station's "Sector 1 (SRX) - Ripper Maze, Pickup (Hidden Energy Tank)"
        (Randovania's room and pickup), an enemy's "Bat's soul drop (Castle Corridor, Chapel, Underground
        Reservoir)"."""
        L = self.W.locations[lid]
        label = L.get("label") or lid
        if MUTATION == "fuse_names":          # a unit test's mutation: the labels as the log gave them before batch 16
            return label
        if L.get("kind") == "drop":
            what = "soul drop" if L.get("slot") == "soul" else "item drop %s" % L.get("slot", "")[4:]
            return "%s's %s (%s)" % (L.get("enemy_name", lid), what, self.area_of(lid))
        if lid.startswith("aria."):
            fuse, _, place = label.partition(" - ")
            area = castle_area(fuse)
            if area is None or not place:
                return "%s - %s" % (self.area_of(lid), label)
            if fuse in FUSE_PART:
                area = "%s (%s)" % (area, FUSE_PART[fuse])
            return "%s - %s" % (area, place)
        return "%s - %s" % (self.area_of(lid), label.replace(" - ", ", ", 1))

    def _end(self, name):
        xw = self.xw
        if xw is None:
            return None, None
        key = xw.by_ref.get(("exit", name)) or xw.by_ref.get(("arrival", name))
        return key, xw.table.get(key) if key is not None else None

    def end(self, name):
        """A crossing end in words: "Chapel, hallway 01-13, right door" (a transition room's own door), "Study, room
        02-06, left door (into hallway 01-13)" (the neighbour's door into it), "Underground Cemetery, room 07-13, left
        door", "Sector 3 (PYR), the tube to Sector 5 (ARC)", "Main Deck, the elevator to Sector 1 (SRX)". An end the
        table does not know is given by its id."""
        key, e = self._end(name)
        if e is None or MUTATION == "fuse_names":
            return name
        here, there = _plain_area(e.get("area_from")), _plain_area(e.get("area_to"))
        if e["engine"] == "fusion":
            g, c = e.get("group"), e.get("class")
            if g == "lab-elevator":
                return "%s, the Restricted Lab elevator" % here
            if c == "elevator":
                return "%s, the elevator to %s" % (here, _the(there))
            if c == "passage":
                late = " (its version after Nettori)" if g == "passage-late" else ""
                return "%s, the one-block passage to %s%s" % (here, _the(there), late)
            if g == "side-link":
                return "%s, the side link to %s" % (here, there)
            return "%s, the tube to %s" % (here, there)
        room, side = key[1], e.get("out") or (key[2] if len(key) > 2 else "")
        if e.get("class") == "transition":
            return "%s, hallway %s, %s door" % (_sector(room) or here, room, side)
        if e.get("class") == "neighbour":
            return "%s, room %s, %s door (into hallway %s)" % (here, e.get("neighbour") or "?", side, room)
        return "%s, room %s, %s door (into the %s)" % (here, room, side, there)     # the Cemetery's boundary

    def end_area(self, name):
        """Where an end's door is, for grouping: its area, or "Hallways" for a transition room's own door (in the
        seed's world a hallway leads from one crossing to another); "" if the end is unknown."""
        key, e = self._end(name)
        if e is None:
            return ""
        if e["engine"] == "aria" and e.get("class") == "transition":
            return "Hallways"
        return _plain_area(e.get("area_from"))


def _sector(room):
    try:
        return CASTLE[int(room.split("-")[0])]
    except (ValueError, IndexError):
        return None


def _plain_area(a):
    return a.split(":", 1)[1] if a and ":" in a else (a or "")


def _the(sector):
    return "the Main Deck" if sector == "Main Deck" else sector
