"""The world: both games' logic graph joined by the seed's link table, with the default goal (m14-randomizer.md 6).

The graph format ("aof-logic/1") is the interface lane L's graph meets; docs/design/m14-seedspec.md section 7
describes it. A requirement R is one expression for both heroes or {"samus": expr, "soma": expr} (tools/rando/expr.py).
"""
from . import expr as E

FORMAT = "aof-logic/1"
WORLDS = ("fusion", "aria")
NATIVE = {"fusion": "samus", "aria": "soma"}      # whose world it is: a placement is foreign when its owner is not


class GraphError(ValueError):
    pass


class Loc:
    __slots__ = ("i", "id", "region", "f", "kind", "name", "holder", "ref", "world", "finale", "accepts_any",
                 "accepts_kinds", "req")

    def accepts(self, item):
        return item.kind == "nothing" or self.accepts_any or item.kind in self.accepts_kinds


class World:
    """graph: the graph document; settings: resolved settings; goal_souls: {colour: soul}; cat: the item catalogue."""

    def __init__(self, graph, settings, goal_souls, cat):
        if graph.get("format") != FORMAT:
            raise GraphError("the graph's format is %r, not %r" % (graph.get("format"), FORMAT))
        self.graph, self.settings, self.goal_souls = graph, settings, goal_souls
        values = {"metroids": settings["metroids"]}
        self.comp = E.Compiler(graph.get("defs", {}), values, goal_souls)
        self.progression = set()
        self.rid = {}
        self.regions = []
        for name, r in graph["regions"].items():
            if r.get("world") not in WORLDS:
                raise GraphError("region %s: world must be fusion or aria" % name)
            self.rid[name] = len(self.regions)
            self.regions.append({"id": name, "world": r["world"], "name": r.get("name", name),
                                 "save": bool(r.get("save")), "finale": bool(r.get("finale"))})
        self.save = [r["save"] for r in self.regions]
        self.finale = [r["finale"] for r in self.regions]
        self.adj = [[] for _ in self.regions]
        for e in graph["edges"]:
            self._edge(e["from"], e["to"], e.get("req", True))
        self.links = self._links(settings["crossings"], graph.get("ends", {}))
        self.locs = []
        for lid, l in graph["locations"].items():
            loc = Loc()
            loc.i, loc.id = len(self.locs), lid
            loc.region = self._r(l["region"], "location " + lid)
            loc.req = l.get("req", True)
            loc.f = self._fn(loc.req)
            loc.kind = l.get("kind", "item")
            loc.name = l.get("name", lid)
            loc.holder = l.get("holder", loc.name)
            loc.ref = l.get("ref", {})
            loc.world = self.regions[loc.region]["world"]
            loc.finale = self.finale[loc.region]
            acc = l.get("accepts")
            if acc is None and loc.kind == "drop" and settings["drops_hold"] == "souls":
                acc = ["red soul", "blue soul", "yellow soul", "ability soul"]
            loc.accepts_any = acc is None
            loc.accepts_kinds = frozenset(acc or ())
            self.locs.append(loc)
        self.events = []
        g = graph["goal"]
        graham = g["graham"]
        books = [{"has": cat.book(c).name, "of": "soma"} for c in E.COLOURS]
        souls = [{"goal_soul": c} for c in E.COLOURS]
        for name, ev in graph.get("events", {}).items():
            req = E.per_hero(ev.get("req", True))
            if name == graham:      # the lead: the books and Graham's three rolled souls, then Graham
                req = {h: {"all": [req[h]] + books + souls} for h in E.HEROES}
            self.events.append((name, self._r(ev["region"], "event " + name), self._fn(req)))
        if graham not in graph.get("events", {}):
            raise GraphError("the goal's Graham event %r is not an event" % graham)
        metroids = {"has": cat.metroid.name, "count": "metroids", "of": "samus"}
        self.go_mode = {"all": [{"event": graham}, metroids]}       # both done, in either order
        mreq = E.per_hero(g["mimic"].get("req", True))
        self.mimic_region = self._r(g["mimic"]["region"], "the mimic")
        self.mimic = self._fn({h: {"all": [self.go_mode, mreq[h]]} for h in E.HEROES})
        self.finale_entry = self._r(g["finale_entry"], "the finale's entry")
        self.end_region = self._r(g["end"]["region"], "the end")
        self.end = self._fn(g["end"].get("req", True))
        if self.finale[self.mimic_region] or not self.finale[self.finale_entry] or not self.finale[self.end_region]:
            raise GraphError("the mimic must be before the point of no return, the finale's entry and end after it")
        self.starts = {}
        for h, st in graph["starts"].items():
            self.starts[h] = (self._r(st["region"], "start " + h), st.get("arrival"))
        for h in settings["starts"]:
            if h not in self.starts:
                raise GraphError("the graph has no start for %s" % h)

    # ---------------------------------------------------------------- building

    def _r(self, name, what):
        if name not in self.rid:
            raise GraphError("%s: unknown region %r" % (what, name))
        return self.rid[name]

    def _fn(self, req):
        req = E.per_hero(req)
        for h in E.HEROES:
            self.progression |= E.items_named(req[h], self.comp.defs, h, self.goal_souls)
        return tuple(self.comp.compile(req[h], h) for h in E.HEROES)

    def _edge(self, a, b, req):
        self.adj[self._r(a, "edge")].append((self._r(b, "edge"), self._fn(req)))

    def _links(self, crossings, ends):
        """Each end's vanilla way out unless the seed links it; a linked end leads into the other end's region."""
        by_exit = {e["exit"]: k for k, e in ends.items() if e.get("exit")}
        by_arrival = {e["arrival"]: k for k, e in ends.items() if e.get("arrival")}
        linked = {}
        table = crossings.get("links", []) if crossings["mode"] == "links" else []
        for ln in table:
            a, b = by_exit.get(ln["exit"]), by_arrival.get(ln["arrival"])
            if a is None or b is None:
                raise GraphError("link %s -> %s: not a crossing end of the graph" % (ln["exit"], ln["arrival"]))
            if a in linked:
                raise GraphError("exit %s is linked twice" % ln["exit"])
            if ends[a].get("linkable") is False or ends[b].get("linkable") is False:
                raise GraphError("link %s -> %s: an end the graph marks not linkable" % (ln["exit"], ln["arrival"]))
            linked[a] = b
        for k, e in ends.items():
            leave = E.per_hero(e.get("leave", True))
            if k in linked:
                o = ends[linked[k]]
                arrive = E.per_hero(o.get("arrive", True))
                self._edge(e["region"], o["region"], {h: {"all": [leave[h], arrive[h]]} for h in E.HEROES})
            elif e.get("vanilla_to"):
                self._edge(e["region"], e["vanilla_to"], e.get("vanilla_req", True))
        return [{"exit": ln["exit"], "arrival": ln["arrival"]} for ln in table]

    # ---------------------------------------------------------------- queries

    def swap_at(self, r):
        rule = self.settings["swap"]
        return rule == "save_rooms" and self.save[r]

    def region_name(self, r):
        return self.regions[r]["id"]
