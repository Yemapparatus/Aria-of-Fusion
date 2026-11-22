"""The one item pool of both games (the lead, 2026-11-21: "One pool for both games of all of the items of both
games"), and who owns each item: a Samus item picked up by Soma goes into Samus's inventory, and the other way round.

An item is (hero, kind, name): its owner, its kind in the owner's own words (Samus: ability, keycard, tank, metroid; Soma:
red soul, blue soul, yellow soul, ability soul, special, weapon, armor, item) and the owner's own name for it
(tools/samus_pickups.py UPGRADES for Samus, Aria's strings for Soma; lane F's naming, lane-F-R1.md 4).
"""
from collections import namedtuple

Item = namedtuple("Item", "hero kind name")
NOTHING = Item(None, "nothing", "Nothing")       # a spot that gives nothing (an enemy without a soul to drop)
SOUL_KINDS = ("red soul", "blue soul", "yellow soul", "ability soul")
SOMA_KINDS = SOUL_KINDS + ("special", "weapon", "armor", "item")
CHAOS_CHANCES = {"rare": None, "never": (0, 1), "always": (1, 1)}   # "rare": the pool file's chance (1 in 32)


class PoolError(ValueError):
    pass


class Catalogue:
    """Every item of the pool file once, found by (hero, name)."""

    def __init__(self, pool_doc):
        self.doc = pool_doc
        self.by_key = {}
        s = pool_doc["samus"]
        for n in s["ability"]:
            self._add(Item("samus", "ability", n))
        for n in s["keycard"]:
            self._add(Item("samus", "keycard", n))
        for n in s["tank"]:
            self._add(Item("samus", "tank", n))
        self._add(Item("samus", "metroid", s["metroid"]))
        for kind in SOMA_KINDS:
            for n in pool_doc["soma"].get(kind, []):
                self._add(Item("soma", kind, n))
        cr = pool_doc["chaos_ring"]
        self._add(Item("soma", cr["kind"], cr["name"]))
        f = pool_doc["filler"]
        self._add(Item(f["hero"], f["kind"], f["name"]))

    def _add(self, it):
        old = self.by_key.get((it.hero, it.name))
        if old is not None and old != it:
            raise PoolError("%s's %r is both %s and %s" % (it.hero, it.name, old.kind, it.kind))
        self.by_key[(it.hero, it.name)] = it

    def get(self, hero, name):
        it = self.by_key.get((hero, name))
        if it is None:
            raise PoolError("%s has no item %r in the pool" % (hero, name))
        return it

    def souls(self, kind):
        return [self.get("soma", n) for n in self.doc["soma"][kind]]

    @property
    def metroid(self):
        return self.get("samus", self.doc["samus"]["metroid"])

    @property
    def filler(self):
        f = self.doc["filler"]
        return self.get(f["hero"], f["name"])

    def book(self, colour):
        return self.get("soma", self.doc["books"][colour])


def build_pool(cat, settings, chaos_draw):
    """The seed's pool as a list (a multiset) of Items, and facts about it. chaos_draw: a float in [0, 1) drawn from
    the seed for the Chaos Ring (the pool file's chance, or the setting's)."""
    doc = cat.doc
    pool = []
    for n in doc["samus"]["ability"] + doc["samus"]["keycard"]:
        pool.append(cat.get("samus", n))
    for n, count in doc["samus"]["tank"].items():
        pool += [cat.get("samus", n)] * count
    pool += [cat.metroid] * settings["metroids"]
    for kind in SOMA_KINDS:
        pool += [cat.get("soma", n) for n in doc["soma"].get(kind, [])]
    cr = doc["chaos_ring"]
    num, den = CHAOS_CHANCES[settings["chaos_ring"]] or cr["chance"]
    chaos = chaos_draw * den < num
    if chaos:
        rk, rn = cr["replaces"]
        old = cat.get("soma", rn)
        if old.kind != rk or old not in pool:
            raise PoolError("the Chaos Ring replaces %r, which the pool lacks" % (rn,))
        pool[pool.index(old)] = cat.get("soma", cr["name"])
    for hero in ("samus", "soma"):
        for n in settings["start_items"][hero]:
            it = cat.get(hero, n)
            if it not in pool:
                raise PoolError("start item %s's %r is not in the pool" % (hero, n))
            pool.remove(it)
    return pool, {"chaos_ring": chaos}


def mars_name(item):
    """MARS's patcher's name for a Samus item (its schema's valid_items: "Hi-Jump" -> "HI_JUMP")."""
    if item.hero != "samus":
        return None
    return item.name.upper().replace("-", "_").replace(" ", "_")
