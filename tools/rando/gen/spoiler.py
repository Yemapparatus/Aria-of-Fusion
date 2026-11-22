"""The spoiler log: a readable account of one seed (what is where, the goal, and a way through from each start)."""

HERO_NAME = {"samus": "Samus", "soma": "Soma", "world": "the world"}


def _item(d):
    return "%s (%s's %s)" % (d["name"], HERO_NAME[d["hero"]], d["kind"])


def text(spec, W, placement, report, prog):
    L = []
    w = L.append
    s = spec["settings"]
    w("%s -- spoiler log" % spec["game"])
    w("")
    w("Seed %d    code %s" % (spec["seed"], spec["seed_code"]))
    w("Data version %s; logic: %s" % (spec["data_version"], spec["graph"]))
    w("Settings: crossings %s (%d links); %d Metroids; swaps %s (rule byte %d); starts %s; Chaos Ring %s" % (
        s["crossings"]["mode"], len(spec["links"]["links"]), s["metroids"], s["swap"].replace("_", " "),
        spec["swap_rule"], " or ".join(HERO_NAME[h] for h in s["starts"]),
        "placed" if spec["chaos_ring"] else "not placed"))
    for h in ("samus", "soma"):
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
    by_id = {l["id"]: l for l in spec["locations"]}
    for sh, r in report.items():
        w("")
        w("A way through from %s's start (progression items in the order a sweep collects them)" % HERO_NAME[sh])
        n = 0
        for lid in r["collected"]:
            if placement[lid].id in prog:
                n += 1
                w("  %3d. %s at %s" % (n, _item(by_id[lid]["item"]), by_id[lid]["label"]))
        w("  Then go mode, the destruct sequence and the finale to Chaos.")
    if spec["souls_at_enemies"]:
        w("")
        w("Souls left with their own enemies (no requirement names them): %d" % len(spec["souls_at_enemies"]))
    if spec["left_out"]:
        w("Left out of the pool (more items than locations): %s" % ", ".join(d["name"] for d in spec["left_out"]))
    w("")
    w("Every location")
    for l in spec["locations"]:
        mark = "  *foreign*" if l["foreign"] else ""
        after = "  [after the point of no return]" if W.locations[l["id"]]["node"] in W.after_ponr else ""
        w("  %-60s %s%s%s" % (l["label"] or l["id"], _item(l["item"]), mark, after))
    w("")
    return "\n".join(L)
