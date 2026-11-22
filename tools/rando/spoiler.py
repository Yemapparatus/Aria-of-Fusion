"""The spoiler log: a readable account of one seed (what is where, the goal, and a way through from each start)."""
from .expr import HEROES

HERO_NAME = {"samus": "Samus", "soma": "Soma", None: "nobody"}


def _item(it):
    if it.hero is None:
        return it.name
    return "%s (%s's %s)" % (it.name, HERO_NAME[it.hero], it.kind)


def text(spec, world, placement, report):
    L = []
    w = L.append
    w("%s -- spoiler log" % spec["game"])
    w("")
    w("Seed %d    code %s" % (spec["seed"], spec["seed_code"]))
    w("Data version %s; logic: %s" % (spec["data_version"], spec["graph"]))
    s = spec["settings"]
    w("Settings: crossings %s (%d links); %d Metroids; swaps %s (rule byte %d); starts %s; Chaos Ring %s" % (
        s["crossings"]["mode"], len(spec["links"]["links"]), s["metroids"], s["swap"].replace("_", " "),
        spec["swap_rule"], " or ".join(HERO_NAME[h] for h in s["starts"]), "placed" if spec["chaos_ring"] else "not placed"))
    for h in HEROES:
        if s["start_items"][h]:
            w("%s starts with: %s" % (HERO_NAME[h], ", ".join(s["start_items"][h])))
    w("")
    w("The goal")
    g = spec["goal"]
    for b in g["graham"]["books"]:
        w("  %s (%s): \"%s\"   [at %s]" % (b["book"], b["colour"], b["text"],
                                         g["graham"]["souls"][b["colour"]]["location"]))
    w("  Graham with the three souls, and all %d Metroids, in either order; then go mode: the mimic, the destruct "
      "sequence" % g["metroids"]["count"])
    w("  (the point of no return), the Omega, the ship, the sealed room, Julius, the Chaotic Realm, Chaos.")
    if spec["links"]["links"]:
        w("")
        w("Crossings")
        for ln in spec["links"]["links"]:
            w("  %s  ->  %s" % (ln["exit"], ln["arrival"]))
    for sh, r in report.items():
        w("")
        w("A way through from %s's start (spheres: what can be had once the sphere before is had)" % HERO_NAME[sh])
        n = 0
        for sphere in r["spheres"]:
            rows = []
            for e in sphere:
                if e[0] == "event":
                    rows.append("event %s (as %s)" % (e[1], HERO_NAME[HEROES[e[2]]]))
                else:
                    it = placement[e[1]]
                    if (it.hero, it.name) in world.progression:
                        loc = world.locs[e[1]]
                        rows.append("%s at %s (as %s)" % (_item(it), loc.name, HERO_NAME[HEROES[e[2]]]))
            if rows:
                n += 1
                w("  Sphere %d" % n)
                for row in rows:
                    w("    " + row)
        d, c = r["goal"]
        w("  Then go mode: the mimic as %s; Chaos as %s." % (HERO_NAME[HEROES[d]], HERO_NAME[HEROES[c]]))
    w("")
    w("Every location")
    by_region = {}
    for loc in world.locs:
        by_region.setdefault(loc.region, []).append(loc)
    for r in sorted(by_region, key=lambda r: (world.regions[r]["world"], world.regions[r]["id"])):
        reg = world.regions[r]
        w("  %s%s" % (reg["name"], "  [after the point of no return]" if reg["finale"] else ""))
        for loc in by_region[r]:
            it = placement[loc.i]
            mark = "  *foreign*" if it.hero is not None and it.hero != {"fusion": "samus", "aria": "soma"}[loc.world] \
                else ""
            w("    %-44s %s%s" % (loc.name, _item(it), mark))
    w("")
    return "\n".join(L)
