#!/usr/bin/env python3
"""SP-15 step 3 (Aria side): for each of Aria's 32 boundary ends, the neighbour room beyond the transition room.

From the door that leads back to the transition room, can the hero reach every other side door of the neighbour
room and come back? Same grid model as fits.py (8 px cells). Soma, who is native to Aria, is the control: where
the model says Soma cannot pass, the model (not the room) is at fault. Up/down doors are not evaluated.
Usage: python3 -I neighbours.py (writes build/terrain-fit/neighbours.json)
"""
import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fits import ROOT, OUT, Hero, a_room, reach, touches

conn = json.load(open(os.path.join(ROOT, "build/world-interleave/aria_connectors.json")))
idx = conn["room_index"]
heroes = [Hero("Samus", 4, 2, 8, 12, w=2), Hero("Samus-no-ball", 4, 4, 8, 12, w=2, low=False),
          Hero("Soma(control)", 4, 2, 6, 10, w=3)]


def rect(d, W, H):
    sx, sy = d["xy"]
    if sx >= 128:
        sx -= 256
    if sy >= 128:
        sy -= 256
    if d["side"] not in ("left", "right"):
        return None
    x = -1 if d["side"] == "left" else W
    y0 = max(0, sy * 32)
    return (x, x, y0, min(H - 1, y0 + 31))


def starts(r, hero, W):
    x = 0 if r[0] < 0 else W - hero.w
    return [(x, y) for y in range(r[2], r[3] + 1)]


res = []
cache = {}
for t in conn["transition_rooms"]:
    for td in t["doors"]:
        nb = td["to"]
        info = idx[nb]
        if nb not in cache:
            cache[nb] = a_room(int(info["ptr"], 16))
        W, H, g = cache[nb]
        back = [d for d in info["doors"] if d["to"] == t["room"]]
        others = [d for d in info["doors"] if d["to"] != t["room"]]
        row = {"end": "%s %s -> %s" % (t["room"], td["side"], nb), "neighbour_screens": info["size"], "heroes": {}}
        if not back or rect(back[0], W, H) is None:
            row["note"] = "entry door not a side door; not evaluated"
            res.append(row)
            continue
        er = rect(back[0], W, H)
        for hero in heroes:
            fw = reach(W, H, g, hero, starts(er, hero, W))
            outs = []
            for d in others:
                dr = rect(d, W, H)
                if dr is None:
                    outs.append({"to": d["to"], "side": d["side"], "out": "n/a (vertical door)"})
                    continue
                f1 = touches(fw, hero, dr)
                f2 = touches(reach(W, H, g, hero, starts(dr, hero, W)), hero, er) if f1 else None
                outs.append({"to": d["to"], "side": d["side"], "out": f1, "back": f2})
            ok = [o for o in outs if o.get("back")]
            v = ("no other door" if not outs else
                 "fits" if any(o["out"] == "stand" and o["back"] == "stand" for o in ok) else
                 "fits only in low form" if ok else "does not fit")
            row["heroes"][hero.name] = {"verdict": v, "doors": outs}
        res.append(row)
json.dump(res, open(os.path.join(OUT, "neighbours.json"), "w"), indent=1)
for r in res:
    print("%-22s %-6s %s %s" % (r["end"], r["neighbour_screens"], r.get("note", ""),
                                "  ".join("%s: %s" % (k, v["verdict"]) for k, v in r["heroes"].items())))
