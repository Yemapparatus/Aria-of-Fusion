#!/usr/bin/env python3
"""Spike (lane X2, round R2): add crossings/boundary-facts.json rows for the 32 neighbour-door ends (nbr-SS-RR-side).

    python3 tools/spikes/x2-neighbour-ends/facts.py          # adds the missing rows in place (names and words only)

An nbr end arrives in the neighbour room on that side of the transition room, walking away from it, and leaves the
neighbour through its door into the room. That is the walk the transition room's OTHER end already describes: the
arrival at bound-SS-RR-<other side> walks across the room and through its <side> door into the same neighbour
("walks_into"). So each nbr row takes that row's needs (the same room, the same walk; its sources say how they were
found), kind "neighbour door". Rows already present are left as they are.
"""
import copy
import json
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
FACTS = os.path.join(ROOT, "crossings", "boundary-facts.json")


def main():
    with open(FACTS, encoding="utf-8") as f:
        doc = json.load(f)
    ends = doc["ends"]
    added = 0
    for name in sorted(n for n in list(ends) if n.startswith("bound-")):
        r = ends[name]
        room, side = name[len("bound-"):].rsplit("-", 1)
        other = "right" if side == "left" else "left"
        nbr = "nbr-%s-%s" % (room, other)             # the neighbour this row's arrival walks into
        if nbr in ends:
            continue
        row = {"world": "aria", "areas": list(r["areas"]), "kind": "neighbour door",
               "facing": "left" if other == "left" else "right", "room": r["walks_into"], "transition_room": room}
        for hero in ("samus", "soma"):
            row[hero] = copy.deepcopy(r[hero])
            for d in ("arrive", "leave"):
                n = row[hero][d]
                n["note"] = ("the walk of %s (into %s), whose row this is copied from; " % (name, r["walks_into"])
                             + n.get("note", "")).rstrip("; ")
        row["disagreement"] = r.get("disagreement", "")
        ends[nbr] = row
        added += 1
    # new rows go after the existing ones (whose order is kept)
    with open(FACTS, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1)
        f.write("\n")
    print("added %d neighbour-door rows" % added)


if __name__ == "__main__":
    sys.exit(main())
