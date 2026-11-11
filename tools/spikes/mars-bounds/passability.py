#!/usr/bin/env python3
"""Per-boundary passability table from build/mars-bounds/bounds.json (run bounds.py first).

For each end: the cheapest item set (order: none, bomb, missile, bomb+missile, power-bomb, screw, speed, all) with
which a gravity-free flood fill gets from the boundary door to some door of the station beyond it, through the
boundary room and, when the boundary room's own exit is an ordinary door, the room behind it. "stand" = Samus
standing (two open cells), "morph" = Morph Ball (one cell). Gravity, jump height and one-way drops are NOT modelled:
the result is an upper bound ("at best needs X"). Hatches of security level 1-4 count as needing "all".

    python3 tools/spikes/mars-bounds/passability.py [LABEL]     # LABEL: vanilla, mars (default), mars-demo, ...
"""
import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
ORDER = ["none", "bomb", "missile", "bomb+missile", "power-bomb", "screw", "speed", "all", "unreachable"]


def best(paths, mode):
    out = "unreachable"
    for p in paths:
        need = p[mode]
        n = p.get("next_room")
        if n is not None:
            inner = "unreachable"
            for q in n["from_boundary_door_to"]:
                if ORDER.index(q[mode]) < ORDER.index(inner):
                    inner = q[mode]
            if not n["from_boundary_door_to"]:
                inner = "unreachable"
            need = max(need, inner, key=ORDER.index)
        if ORDER.index(need) < ORDER.index(out):
            out = need
    return out


def main(argv):
    lab = argv[0] if argv else "mars"
    d = json.load(open(os.path.join(ROOT, "build", "mars-bounds", "bounds.json")))
    rows = []
    for b in d["boundaries"]:
        names = []
        for e in b["ends"]:
            x = e["per_rom"][lab]
            paths = x["room"]["from_boundary_door_to"]
            names.append("%s r%d d%d: stand %s, morph %s" % (e["area_name"].split(" (")[0], e["room"], e["door"],
                                                            best(paths, "stand"), best(paths, "morph")))
        rows.append("%-8s | %s" % (b["kind"], " || ".join(names)))
    print("\n".join(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
