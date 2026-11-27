"""The spoiler log: a readable account of one seed (what is where, the goal, and a way through from each start).

Lane R, batch 16 (the lead, 2026-11-27: "Change the spoiler log to have more comprehensible area names"): areas by
the games' own names, locations as "area - place", crossings by area, room and side (gen/names.py). The ids stay in
the log for tools: each line of "Every location" ends with its location's id in brackets (location_items reads them),
and the last section is the link table by end id, as SeedSpec "links" has it.
"""
import re

from ..logic import spheres
from .names import Names, ORDER

HERO_NAME = {"samus": "Samus", "soma": "Soma", "world": "the world"}
EVERY_LOCATION = "Every location, by area (the location's id in brackets)"
LINK_IDS = "The link table by end id (for tools; the same as SeedSpec \"links\")"
PLACE_WIDTH = 72


def _item(d):
    return "%s (%s's %s)" % (d["name"], HERO_NAME[d["hero"]], d["kind"])


def _row(place, rest):
    """Two spaces at least between the columns, so location_items can split them."""
    return "%s  %s" % (place.ljust(PLACE_WIDTH - 2), rest)


def text(spec, W, placement, report, prog, starting, counted, ends=None):
    """ends: lane X's crossing end table (crossing_ends.world), for the crossings in words (None: by end id)."""
    N = Names(W, ends)
    L = []
    w = L.append
    s = spec["settings"]
    w("%s -- spoiler log" % spec["game"])
    w("")
    w("Seed %d    code %s" % (spec["seed"], spec["seed_code"]))
    w("Data version %s; logic: %s" % (spec["data_version"], spec["graph"]))
    w("Settings: crossings %s (%d crossings, each both ways); %d Metroids scattered, %d needed; swaps %s (rule byte "
      "%d); starts %s; Chaos Ring %s" % (
        s["crossings"].get("preset", s["crossings"].get("mode")), len(spec["links"]["links"]) // 2, s["metroids"],
        spec["goal"]["metroids"]["required"], s["swap"].replace("_", " "), spec["swap_rule"],
        " or ".join(HERO_NAME[h] for h in s["starts"]),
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
        at = g["graham"]["souls"][b["colour"]]["location"]
        w("  %s (%s): \"%s\"   [at %s]" % (b["book"], b["colour"], b["text"], N.location(at) if at in W.locations
                                         else at))
    w("  Graham with the three souls, and all %d Metroids, in either order; then go mode: the mimic, the destruct "
      "sequence" % g["metroids"]["count"])
    w("  (the point of no return), the Omega, the ship, the sealed room, Julius, the Chaotic Realm, Chaos.")
    vampire = g["metroids"].get("vampire")          # lane V, 2026-11-27: the vampire Metroid behind Graham
    if vampire:
        w("  The vampire Metroid: %s (behind Graham), one of the %d" % (N.location(vampire), g["metroids"]["count"]))
    if spec["links"]["links"]:
        w("")
        w("Crossings, by area: each door, and where walking through it puts you (every crossing works both ways)")
        w("  (a hallway is one of the castle's transition rooms; \"room 01-00, right door (into hallway 01-13)\" is the")
        w("  door of room 01-00 that leads into hallway 01-13 in the vanilla castle)")
        groups = {}
        for ln in spec["links"]["links"]:
            groups.setdefault(N.end_area(ln["exit"]), []).append((N.end(ln["exit"]), N.end(ln["arrival"])))
        for area in sorted(groups, key=lambda a: (a == "Hallways", ORDER.get(a, len(ORDER)), a)):
            w("  %s" % (area or "Other ends"))
            for x, a in sorted(groups[area]):
                w("    %s  ->  %s" % (x, a))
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
                    w("    %s at %s" % (_item(by_id[lid]["item"]), N.location(lid)))
        w("  Then go mode, the destruct sequence and the finale to Chaos.")
    if counted:
        w("")
        w("Copies the logic can need (the rest are surplus and may be at drops): %s" % ", ".join(
            "%s %d" % (W.items.get(i, {}).get("name", i), n) for i, n in counted.items()))
    if spec["left_out"]:
        w("")
        w("Left out of the pool (more items than locations): %s" % ", ".join(d["name"] for d in spec["left_out"]))
    w("")
    gone = {h: r.get("unreached", []) for h, r in report.items()}
    if not any(gone.values()):
        w("All locations are reachable from %s, with the seed's items." % " and from ".join(
            "%s's start" % HERO_NAME[h] for h in report))
    for h, lids in gone.items():
        if lids:
            w("Not reachable from %s's start with these settings (the world without crossings does not reach them "
              "either): %s" % (HERO_NAME[h], "; ".join(N.location(l) for l in lids)))
    w("")
    w(EVERY_LOCATION)
    drops = [l for l in spec["locations"] if W.locations[l["id"]].get("kind") == "drop"]
    spots = [l for l in spec["locations"] if W.locations[l["id"]].get("kind") != "drop"]
    area = {l["id"]: N.area_of(l["id"]) for l in spots}
    order = sorted(range(len(spots)), key=lambda k: (ORDER.get(area[spots[k]["id"]], len(ORDER)), k))
    last = None
    for k in order:
        l = spots[k]
        if area[l["id"]] != last:
            w("  %s" % area[l["id"]])
            last = area[l["id"]]
        w("    " + _row(N.location(l["id"]), _marks(W, l)))
    w("  Enemy drops (each enemy's soul drop and item drops, found by chance)")
    for l in sorted(drops, key=lambda l: (W.locations[l["id"]].get("enemy_name", ""), l["id"])):
        w("    " + _row(N.location(l["id"]), _marks(W, l)))
    if spec["links"]["links"]:
        w("")
        w(LINK_IDS)
        for ln in spec["links"]["links"]:
            w("  %s  ->  %s" % (ln["exit"], ln["arrival"]))
    w("")
    return "\n".join(L)


def _marks(W, l):
    mark = "  *foreign*" if l["foreign"] else ""
    after = "  [after the point of no return]" if W.locations[l["id"]]["node"] in W.after_ponr else ""
    return "%s%s%s  [%s]" % (_item(l["item"]), mark, after, l["id"])


def location_items(spoiler_text):
    """{location id: the item's name} as the spoiler's "Every location" lines give them (each line ends with its
    location's id in brackets; the columns are two spaces apart or more)."""
    lines = spoiler_text.splitlines()
    at = lines.index(EVERY_LOCATION)
    out = {}
    for ln in lines[at + 1:]:
        if not ln.startswith("  "):
            break
        m = re.search(r"\[([^\[\]]+)\]$", ln)
        if not m:
            continue                                  # an area's heading
        cols = re.split(r" {2,}", ln.strip())
        item = cols[1]
        out[m.group(1)] = item[:item.index(" (")] if " (" in item else item
    return out
