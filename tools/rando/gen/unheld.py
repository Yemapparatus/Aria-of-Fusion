"""The patcher's placement rule (round R2, lane P; docs/design/m14-patcher.md 12): the locations it cannot hold yet
take no item of the pool, so a seed never loses one. The list is data (data/patcher.json, part of the data version).

    Rules(doc).allowed(location id, Item)    False for an unheld location (it takes the filler only), and for a
                                             "special" thing at a location whose id starts with special_not_at
"""


class Rules:
    def __init__(self, doc=None):
        doc = doc or {}
        self.unheld = frozenset(doc.get("unheld", {}))
        self.special_not_at = tuple(doc.get("special_not_at", ()))

    def allowed(self, lid, item):
        if lid in self.unheld:
            return False
        return not (item.kind == "special" and self.special_not_at and lid.startswith(self.special_not_at))
