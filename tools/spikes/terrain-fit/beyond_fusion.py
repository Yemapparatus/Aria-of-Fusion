#!/usr/bin/env python3
"""SP-15 step 3 (Fusion side): the first room beyond each Fusion boundary end.

For every door an end room's hero reaches (fits.json), follow it to its destination door and ask, in the room
behind it: from that arrival, can the hero reach another door of that room and come back? Same model as fits.py,
breakable blocks open. Samus is the control. Usage: python3 -I beyond_fusion.py (after fits.py).
"""
import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fits import ROOT, OUT, Hero, f_room, reach, touches, door_starts  # noqa: E402

conn = json.load(open(os.path.join(ROOT, "build/world-interleave/fusion_connectors.json")))
fits = json.load(open(os.path.join(OUT, "fits.json")))
doors = {(d["area_id"], d["door"]): d for d in conn["doors"]}
heroes = [Hero("Soma", 2, 1, 3, 5), Hero("Soma+double", 2, 1, 5, 5), Hero("Samus", 2, 1, 4, 5)]


def rect(d):
    t = d["trigger_blocks"]
    return (t["x"][0], t["x"][1], t["y"][0], t["y"][1])


res = []
seen = set()
for end in fits["fusion"]:
    a = end["area"]
    for o in end["heroes"]["Samus/break"]["doors_reached"]:
        d = doors[(a, o["door"])]
        dst = doors.get((a, d["dst_door"]))
        if not dst or (a, dst["room"]) in seen:
            continue
        seen.add((a, dst["room"]))
        W, H, g = f_room(a, dst["room"], True)
        others = [x for x in conn["doors"] if x["area_id"] == a and x["room"] == dst["room"] and x["door"] != dst["door"]]
        row = {"from_end": end["end"], "room": "%s room %d" % (dst["area"], dst["room"]), "size": [W, H], "heroes": {}}
        for hero in heroes:
            fw = reach(W, H, g, hero, door_starts(rect(dst), dst["edge"], W, H))
            outs = []
            for x in others:
                f1 = touches(fw, hero, rect(x))
                if not f1:
                    continue
                bk = reach(W, H, g, hero, door_starts(rect(x), x["edge"], W, H))
                outs.append({"door": x["door"], "out": f1, "back": touches(bk, hero, rect(dst))})
            ok = [x for x in outs if x["back"]]
            v = ("fits" if any(x["out"] == "stand" and x["back"] == "stand" for x in ok) else
                 "fits only in low form" if ok else "one way only" if outs else "does not fit")
            row["heroes"][hero.name] = {"verdict": v, "doors": outs, "n_other_doors": len(others)}
        res.append(row)
json.dump(res, open(os.path.join(OUT, "beyond_fusion.json"), "w"), indent=1)
for r in res:
    print("%-36s %-24s %s" % (r["from_end"], r["room"], "  ".join("%s: %s" % (k, v["verdict"]) for k, v in r["heroes"].items())))
