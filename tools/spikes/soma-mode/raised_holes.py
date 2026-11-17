#!/usr/bin/env python3
"""soma-mode spike (m8 4.1, the raised one-block holes): every one-block-high passage of the station (the hero-gates
model: a horizontal run of two or more free blocks with something solid or breakable directly above and below), each
mouth judged from outside: closed (solid there), at floor level (the cell outside has floor under it: he slides in
standing), or raised (air under it: he must be in the air to enter), with the drop to the floor below in blocks and
whether a block right above the outside cell would stop a jump. Also one-block-wide vertical shafts (three or more free
cells with solid or breakable on both sides). Reads the user's Fusion ROM; prints counts; writes
build/soma-mode/raised_holes.json (rooms, positions, heights only).

    python3 tools/spikes/soma-mode/raised_holes.py"""
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "spikes", "hero-gates"))
import fusion_gates as G  # noqa: E402
import verify_roms  # noqa: E402

rom = verify_roms.verified_rom("fusion")
rows, shafts = [], []
for a in range(7):
    for r in range(G.ROOMS[a]):
        rm = G.room(rom, a, r)
        w, h, g = rm["w"], rm["h"], rm["grid"]
        sk = [[G.solid_kind(g[y * w + x]) for x in range(w)] for y in range(h)]
        free = lambda x, y: 0 <= x < w and 0 <= y < h and sk[y][x] == "air"  # noqa: E731
        for y in range(1, h - 1):
            run = []
            for x in range(w + 1):
                if x < w and sk[y][x] == "air" and sk[y - 1][x] != "air" and sk[y + 1][x] != "air":
                    run.append(x)
                    continue
                if len(run) >= 2:
                    for side, xo in (("left", run[0] - 1), ("right", run[-1] + 1)):
                        if not free(xo, y):
                            kind, drop = "closed", None
                        elif not free(xo, y + 1):
                            kind, drop = "floor", 0
                        else:
                            drop = 0
                            yy = y + 1
                            while free(xo, yy):
                                drop += 1
                                yy += 1
                            kind = "raised"
                        rows.append({"area": a, "room": r, "x": run[0], "y": y, "len": len(run), "side": side,
                                     "kind": kind, "drop": drop, "lid": not free(xo, y - 1)})
                run = []
        for x in range(w):
            n = 0
            for y in range(h + 1):
                if y < h and sk[y][x] == "air" and not free(x - 1, y) and not free(x + 1, y):
                    n += 1
                    continue
                if n >= 3:
                    shafts.append({"area": a, "room": r, "x": x, "y": y - n, "len": n})
                n = 0
kinds = Counter(r["kind"] for r in rows)
raised = [r for r in rows if r["kind"] == "raised"]
drops = Counter(min(r["drop"], 9) for r in raised)
lid = sum(1 for r in raised if r["lid"])
rooms_raised = len({(r["area"], r["room"]) for r in raised})
res = {"mouths": dict(kinds), "raised_drops_blocks": dict(sorted(drops.items())), "raised_with_lid": lid,
       "rooms_with_raised": rooms_raised, "shafts": len(shafts),
       "shaft_rooms": len({(s["area"], s["room"]) for s in shafts}), "raised": raised, "shaft_list": shafts}
os.makedirs(os.path.join(TOOLS, "..", "build", "soma-mode"), exist_ok=True)
json.dump(res, open(os.path.join(TOOLS, "..", "build", "soma-mode", "raised_holes.json"), "w"), indent=1)
print({k: v for k, v in res.items() if k not in ("raised", "shaft_list")})
