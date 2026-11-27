"""The spoiler log: a readable account of one seed (what is where, the goal, and a way through from each start)."""
from ..logic import spheres

HERO_NAME = {"samus": "Samus", "soma": "Soma", "world": "the world"}


def _item(d):
    return "%s (%s's %s)" % (d["name"], HERO_NAME[d["hero"]], d["kind"])


def text(spec, W, placement, report, prog, starting, counted):
    L = []
    w = L.append
    s = spec["settings"]
    w("%s -- spoiler log" % spec["game"])
    w("")
    w("Seed %d    code %s" % (spec["seed"], spec["seed_code"]))
    w("Data version %s; logic: %s" % (spec["data_version"], spec["graph"]))
    w("Settings: crossings %s (%d one-way links); %d Metroids scattered, %d needed; swaps %s (rule byte %d); starts %s; "
      "Chaos Ring %s" % (
        s["crossings"].get("preset", s["crossings"].get("mode")), len(spec["links"]["links"]), s["metroids"],
        spec["goal"]["metroids"]["required"], s["swap"].replace("_", " "),
        spec["swap_rule"], " or ".join(HERO_NAME[h] for h in s["starts"]),
        "placed" if spec["chaos_ring"] else "not placed"))
    if s.get("castle_palette", "aria") != "aria":     # batch 8, lane P: the recolour and its credit
        w("Castle palette: Symphony of the Colors v1.0 by JonataGuitar, re-encoded for this project (the same "
          "colours)")
    for h in ("samus", "soma"):
        if s["start_items"][h]:
            w("%s starts with: %s" % (HERO_NAME[h], ", ".join(s["start_items"][h])))
    by_id = {l["id"]: l for l in spec["locations"]}
    w("")
    w("The goal")
    g = spec["goal"]
    for b in g["graham"]["books"]:
        w("  %s (%s): \"%s\"   [at %s]" % (b["book"], b["colour"], b["text"],
                                         g["graham"]["souls"][b["colour"]]["location"]))
    vampire = g["metroids"].get("vampire")          # lane V, 2026-11-27: the vampire Metroid behind Graham
    if vampire:
        w("  The vampire Metroid: %s (behind Graham), one of the %d" % (by_id[vampire]["label"],
                                                                       g["metroids"]["count"]))
    w("  Graham with the three souls, and all %d Metroids, in either order; then go mode: the mimic, the destruct "
      "sequence" % g["metroids"]["count"])
    w("  (the point of no return), the Omega, the ship, the sealed room, Julius, the Chaotic Realm, Chaos.")
    if spec["links"]["links"]:
        w("")
        w("Crossings")
        for ln in spec["links"]["links"]:
            w("  %s  ->  %s" % (ln["exit"], ln["arrival"]))
    ids = {lid: it.id for lid, it in placement.items()}
    for sh in report:
        sph, _ = spheres(W, ids, start_hero=sh, starting=starting, swap=s["swap"])
        w("")
        w("A way through from %s's start (lane L's spheres: what each sphere's items open; progression items only)"
          % HERO_NAME[sh])
        for k, sphere in enumerate(sph):
            rows = [l for l in sphere if placement[l].id in prog or l == vampire]
            if rows:
                w("  Sphere %d" % k)
                for lid in rows:
                    w("    %s at %s" % (_item(by_id[lid]["item"]), by_id[lid]["label"]))
        w("  Then go mode, the destruct sequence and the finale to Chaos.")
    if counted:
        w("")
        w("Copies the logic can need (the rest are surplus and may be at drops): %s" % ", ".join(
            "%s %d" % (W.items.get(i, {}).get("name", i), n) for i, n in counted.items()))
    if spec["left_out"]:
        w("")
        w("Left out of the pool (more items than locations): %s" % ", ".join(d["name"] for d in spec["left_out"]))
    w("")
    w("Every location")
    for l in spec["locations"]:
        mark = "  *foreign*" if l["foreign"] else ""
        after = "  [after the point of no return]" if W.locations[l["id"]]["node"] in W.after_ponr else ""
        w("  %-60s %s%s%s" % (l["label"] or l["id"], _item(l["item"]), mark, after))
    w("")
    return "\n".join(L)
