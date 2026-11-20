#!/usr/bin/env python3
"""Speed Booster blocks the station's rooms place: which a horizontal dash reaches and which only a strike from
straight below breaks (docs/design/m8-soma-pickups.md 26; the lead, 2026-11-19: "Shinespark blocks that are hit from
straight below: These should be separated logically from horizontal shinespark blocks since Panther can't hit them",
"Instead have Hippogryph break those shinespark blocks and add that to the logic").

    python3 tools/spikes/hero-gates/speed_below.py [OUT.json]     (default build/hero-gates/speed_below.json)

Reads the rooms of the user's vanilla Fusion ROM as fusion_gates.py does (its room reader and clip names from
ref/mf's headers). Prints and writes counts and coordinates only, never ROM bytes.

MODEL (INFERRED, coarse as fusion_gates.py's): 16 px blocks. Soma stands on a solid block with two free blocks over it
(his box is 12 x 28 px). Black Panther's dash (m8-soma-mode.md 30) carries his body sideways: it touches the blocks
level with his body, beside him. A Speed Booster block is **beside** when a place he can stand has it level with his
body (the block or the one below it) on its left or right; once broken, a block counts as air, so a run of them is
followed (a wall of speed blocks is dashed through block by block, as Samus's boost breaks it). The rest of a room's
speed blocks are **below** when the block under one of them is free (a shaft's ceiling, a block in the air struck
from beneath: Fusion's vertical shinespark), again followed upward through a column of them; anything left is
**other** (reached neither way by this model: from above, or behind other gates).
"""
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fusion_gates as G  # noqa: E402

ROOT = G.ROOT


def classify(rm):
    w, h, g = rm["w"], rm["h"], rm["grid"]
    kind = [[G.solid_kind(g[y * w + x]) for x in range(w)] for y in range(h)]
    speed = {(x, y) for y in range(h) for x in range(w) if kind[y][x] == "speed"}
    if not speed:
        return None
    gone = set()

    def free(x, y):
        return 0 <= x < w and 0 <= y < h and (kind[y][x] == "air" or (x, y) in gone)

    def solid(x, y):
        return 0 <= x < w and 0 <= y < h and kind[y][x] != "air" and (x, y) not in gone

    def stand(x, y):                          # his feet on (x, y + 1), his body in rows y and y - 1
        return free(x, y) and free(x, y - 1) and solid(x, y + 1)

    beside, changed = set(), True
    while changed:
        changed = False
        for (x, y) in sorted(speed - beside):
            if any(stand(x + d, yy) for d in (-1, 1) for yy in (y, y + 1)) or \
                    any((x + d, y) in beside for d in (-1, 1)):
                beside.add((x, y))
                gone.add((x, y))
                changed = True
    below = set()
    changed = True
    while changed:
        changed = False
        for (x, y) in sorted(speed - beside - below):
            if free(x, y + 1) or (x, y + 1) in below:
                below.add((x, y))
                gone.add((x, y))
                changed = True
    return {"blocks": len(speed), "beside": sorted(beside), "below": sorted(below),
            "other": sorted(speed - beside - below)}


def main(argv):
    out = argv[1] if len(argv) > 1 else os.path.join(ROOT, "build", "hero-gates", "speed_below.json")
    rom = G.verify_roms.verified_rom("fusion")
    res, tally = {}, Counter()
    for a, n in enumerate(G.ROOMS):
        for r in range(n):
            c = classify(G.room(rom, a, r))
            if not c:
                continue
            res["%d/%d" % (a, r)] = c
            tally["rooms"] += 1
            tally["blocks"] += c["blocks"]
            for k in ("beside", "below", "other"):
                tally[k] += len(c[k])
                if c[k]:
                    tally["rooms_" + k] += 1
    rows = {k: v for k, v in res.items() if v["below"]}
    print("speed blocks: %(blocks)d in %(rooms)d rooms; beside (a dash) %(beside)d in %(rooms_beside)d rooms; "
          "below only %(below)d in %(rooms_below)d rooms; other %(other)d in %(rooms_other)d rooms" % tally)
    for k, v in rows.items():
        print("  %s  below %s" % (k, v["below"]))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        json.dump({"tally": tally, "rooms": res}, f, indent=1)


if __name__ == "__main__":
    main(sys.argv)
