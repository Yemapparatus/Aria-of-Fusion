"""The one item pool of both games (the lead, 2026-11-21: "One pool for both games of all of the items of both
games"), named in each owner's own words and mapped to lane L's item ids (docs/design/m14-logic.md 2).

An Item is (kind, name, id): its kind in the owner's words (Samus: ability, keycard, tank, metroid; Soma: red soul,
blue soul, yellow soul, ability soul, special, weapon, armor, item), the owner's own name (tools/samus_pickups.py
UPGRADES for Samus, Aria's strings for Soma; lane F's naming, lane-F-R1.md 4) and lane L's id. Whose it is (samus,
soma or world) is lane L's W.owner(id).
"""
import os
from collections import namedtuple

MUTATION = os.environ.get("AOF_RANDO_MUTATE", "")     # unit tests' mutations (tools/tests/test_rando.py)
Item = namedtuple("Item", "kind name id")
SOUL_KINDS = ("red soul", "blue soul", "yellow soul", "ability soul")
SOMA_KINDS = SOUL_KINDS + ("special", "weapon", "armor", "item")
CHAOS_CHANCES = {"rare": None, "never": (0, 1), "always": (1, 1)}   # "rare": the pool file's chance (1 in 32)
# Fuse's item code (lane L, m14-logic.md 2): type << 8 | index, with these bases per kind
ARIA_BASE = {"item": 0x200, "weapon": 0x300, "armor": 0x400, "red soul": 0x501, "blue soul": 0x600,
             "yellow soul": 0x701, "ability soul": 0x801}
SPECIAL_IDS = {"Charged Swing": "aria.charged_swing"}
SAMUS_IDS = {"Missiles": "MissileData", "Morph Ball": "MorphBall", "Charge Beam": "ChargeBeam",
             "Bombs": "MorphBallBombData", "Hi-Jump": "Hi-Jump", "Speed Booster": "SpeedBooster",
             "Super Missiles": "SuperMissileData", "Varia Suit": "VariaSuit", "Ice Missiles": "IceMissileData",
             "Wide Beam": "WideBeam", "Power Bombs": "PowerBombData", "Space Jump": "SpaceJump",
             "Plasma Beam": "PlasmaBeam", "Gravity Suit": "GravitySuit", "Diffusion Missiles": "DiffusionMissileData",
             "Wave Beam": "WaveBeam", "Screw Attack": "ScrewAttack", "Ice Beam": "IceBeam",
             "Level 0": "L0Locks", "Level 1": "L1Locks", "Level 2": "L2Locks", "Level 3": "L3Locks",
             "Level 4": "L4Locks", "Energy Tank": "EnergyTank", "Missile Tank": "MissileTank",
             "Power Bomb Tank": "PowerBombTank"}
WORLD_START = ["Level 0"]          # Randovania's Fusion layouts start with the Level 0 keycard (lane L's test layouts)


class PoolError(ValueError):
    pass


def aria_id(kind, index):
    return "aria.%x" % (ARIA_BASE[kind] + index)


def vampire_id(pool_doc):
    """Lane L's id of the vampire Metroid (pool.json "vampire_metroid"; Catalogue.vampire)."""
    return "fusion." + pool_doc["vampire_metroid"]["name"]


class Catalogue:
    """Every item the pool file names, by id and by (owner side, name)."""

    def __init__(self, pool_doc):
        self.doc = pool_doc
        self.by_id, self.by_name = {}, {}
        s = pool_doc["samus"]
        for kind, names in (("ability", s["ability"]), ("keycard", s["keycard"] + WORLD_START), ("tank", s["tank"])):
            for n in names:
                self._add(Item(kind, n, "fusion." + SAMUS_IDS[n]), "samus")
        for k in range(1, 21):
            self._add(Item("metroid", "%s %d" % (s["metroid"], k), "fusion.%s %d" % (s["metroid"], k)), "samus")
        for kind in SOMA_KINDS:
            for idx, n in pool_doc["soma"].get(kind, []):
                self._add(Item(kind, n, SPECIAL_IDS[n] if kind == "special" else aria_id(kind, idx)), "soma")
        cr, f = pool_doc["chaos_ring"], pool_doc["filler"]
        self._add(Item(cr["kind"], cr["name"], aria_id(cr["kind"], cr["index"])), "soma")
        self._add(Item(f["kind"], f["name"], aria_id(f["kind"], f["index"])), "soma")
        self._add(Item("metroid", pool_doc["vampire_metroid"]["name"], vampire_id(pool_doc)), "samus")

    def _add(self, it, side):
        old = self.by_id.get(it.id)
        if old is not None and old != it:
            raise PoolError("%s is both %r and %r" % (it.id, old, it))
        self.by_id[it.id] = it
        self.by_name[(side, it.name)] = it

    def get(self, side, name):
        it = self.by_name.get((side, name))
        if it is None:
            raise PoolError("%s has no item %r in the pool" % (side, name))
        return it

    def souls(self, kind):
        return [self.get("soma", n) for _, n in self.doc["soma"][kind]]

    def metroid(self, k):
        return self.get("samus", "%s %d" % (self.doc["samus"]["metroid"], k))

    @property
    def filler(self):
        return self.get("soma", self.doc["filler"]["name"])

    def book(self, colour):
        return self.get("soma", self.doc["books"][colour])

    @property
    def vampire(self):
        """The vampire Metroid (lane V, 2026-11-27): the Item, the world's metroid, never in the pool."""
        return self.get("samus", self.doc["vampire_metroid"]["name"])

    @property
    def vampire_location(self):
        """Where every seed with the vampire Metroid holds it (pool.json: Fuse's TopFloor - Boss Black Panther)."""
        return self.doc["vampire_metroid"]["location"]

    def fixed(self, settings):
        """The placements made before the fill, {location: Item}: the vampire Metroid behind Graham when the seed has
        it (settings.vampire)."""
        from .settings import vampire
        if MUTATION == "vampire_in_pool" or not vampire(settings):
            return {}
        return {self.vampire_location: self.vampire}

    def start_items(self, settings):
        """Everything owned from New: Randovania's Level 0 keycard and each hero's start items."""
        out = [self.get("samus", n) for n in WORLD_START]
        for side in ("samus", "soma"):
            out += [self.get(side, n) for n in settings["start_items"][side]]
        return out


def build_pool(cat, settings, chaos_draw):
    """The seed's pool as a list (a multiset) of Items, and facts about it. chaos_draw: a float in [0, 1)."""
    doc = cat.doc
    pool = [cat.get("samus", n) for n in doc["samus"]["ability"] + doc["samus"]["keycard"]]
    for n, count in doc["samus"]["tank"].items():
        pool += [cat.get("samus", n)] * count
    pool += [cat.metroid(k) for k in range(1, settings["metroids"] + 1)]
    if MUTATION == "vampire_in_pool":     # a unit test's mutation: the vampire Metroid placed by the fill, anywhere
        from .settings import vampire
        pool += [cat.vampire] if vampire(settings) else []
    for kind in SOMA_KINDS:
        pool += [cat.get("soma", n) for _, n in doc["soma"].get(kind, [])]
    cr = doc["chaos_ring"]
    num, den = CHAOS_CHANCES[settings["chaos_ring"]] or cr["chance"]
    chaos = chaos_draw * den < num
    if chaos:
        old = cat.get("soma", cr["replaces"][1])
        if old not in pool:
            raise PoolError("the Chaos Ring replaces %r, which the pool lacks" % (old.name,))
        pool[pool.index(old)] = cat.get("soma", cr["name"])
    for side in ("samus", "soma"):
        for n in settings["start_items"][side]:
            it = cat.get(side, n)
            if it not in pool:
                raise PoolError("start item %s's %r is not in the pool" % (side, n))
            pool.remove(it)
    return pool, {"chaos_ring": chaos}


def removable(it, cat):
    """A restorative (Aria's kind item, not a book): what the pool sheds when it outnumbers the locations."""
    return it.kind == "item" and it not in [cat.book(c) for c in ("red", "blue", "yellow")]


def owner(W, iid):
    """Lane L's owner of an item; an Aria code its tables do not name is Soma's (m14-logic.md: "any aria.<hex code>
    works as a Soma item"; its W.owner gives None for those)."""
    o = W.owner(iid)
    if o is None and iid.startswith("aria."):
        return "soma"
    return o


def mars_name(it):
    """MARS's patcher's name for a Samus item (its schema's valid_items: "Hi-Jump" -> "HI_JUMP")."""
    if not it.id.startswith("fusion."):
        return None
    if it.kind == "metroid":
        return "INFANT_METROID"
    if it.kind == "keycard":
        return "LEVEL_" + it.name[-1]
    return it.name.upper().replace("-", "_").replace(" ", "_")
