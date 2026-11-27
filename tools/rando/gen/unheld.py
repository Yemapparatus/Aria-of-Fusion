"""The patcher's placement rule (round R2, lane P; docs/design/m14-patcher.md 12): the locations it cannot hold yet
take no item of the pool, so a seed never loses one. The list is data (data/patcher.json, part of the data version).

    Rules(doc).allowed(location id, Item)    False for an unheld location (it takes the filler only), for one of
                                             Samus's or the world's things or a "special" one at an aria_only
                                             location (lane D, 2026-11-26: the castle's three candles, which the
                                             patcher makes Aria's room pickups; the list is empty since lane D2 gave
                                             them rows in the castle's table the same day), and for a "special" thing
                                             at a location whose id starts with special_not_at
"""


class Rules:
    def __init__(self, doc=None):
        doc = doc or {}
        self.unheld = frozenset(doc.get("unheld", {}))
        self.special_not_at = tuple(doc.get("special_not_at", ()))
        self.aria_only = frozenset(doc.get("aria_only", {}))

    def allowed(self, lid, item):
        if lid in self.unheld:
            return False
        if lid in self.aria_only and not (item.id.startswith("aria.") and item.kind != "special"):
            return False
        return not (item.kind == "special" and self.special_not_at and lid.startswith(self.special_not_at))
