#!/usr/bin/env python3
"""soma-mode spike (research only): which of the station's ladders Soma reaches from the floor with his plain jump,
against Samus's (docs/design/m8-soma-mode.md 28). Reads every room's clipdata from the user's Fusion ROM with the
hero-gates room reader. A ceiling ladder is a horizontal run of CEILING_RUNGS (0x18) cells; it is caught when the
feet come within 32 px of the rungs' bottom (the grab's hand two blocks above the feet: mf SamusCheckCollisions), so
from the floor F under it a jump of height J reaches it if the distance D from the rungs' bottom down to the floor
is at most J + 32 (the lowest D of the run). A wall ladder is a vertical run of wall rungs (0x19, 0x1A) with air on a
side; caught while falling with the hand (31 px above the feet) in a rung cell and nothing solid 8 px under the feet:
from the floor F of that side, reachable if the hand's span [F - J - 31, F - 39) meets the run. Jump heights measured
in the docking hall (tools/spikes/soma-mode/ladder.py): Soma 52 px (feet 175.75 to 123.75), Samus 67 px (to 108.75);
shape only, no ledges, platforms or enemies counted: INFERRED. Writes build/soma-mode/ladder/reach.json.

    python3 tools/spikes/soma-mode/ladder_reach.py
"""
import json
import os
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..", "..")
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "hero-gates"))
import fusion_gates as G  # noqa: E402
import verify_roms  # noqa: E402

JUMP = {"soma": 52, "samus": 67}
CEIL, WALLS = 0x18, (0x19, 0x1A)


def solid(g, w, h, x, y):
    if not (0 <= x < w and 0 <= y < h):
        return True
    return G.solid_kind(g[y * w + x]) != "air"


def floor_below(g, w, h, x, y):
    """Top (px) of the first solid cell at or below row y in column x."""
    while y < h and not solid(g, w, h, x, y):
        y += 1
    return y * 16


def main():
    rom = verify_roms.verified_rom("fusion")
    out = {"ceiling": [], "wall": []}
    tally = Counter()
    for a in range(7):
        for r in range(G.ROOMS[a]):
            rm = G.room(rom, a, r)
            w, h, g = rm["w"], rm["h"], rm["grid"]
            for y in range(h):
                x = 0
                while x < w:
                    if g[y * w + x] != CEIL:
                        x += 1
                        continue
                    x0 = x
                    while x < w and g[y * w + x] == CEIL:
                        x += 1
                    bottom = (y + 1) * 16
                    d = min(floor_below(g, w, h, c, y + 1) - bottom for c in range(x0, x))
                    run = {"area": a, "room": r, "row": y, "cols": [x0, x - 1], "floor_distance": d}
                    for hero, j in JUMP.items():
                        run[hero] = d <= j + 32
                        tally["ceiling:" + hero] += run[hero]
                    tally["ceiling"] += 1
                    out["ceiling"].append(run)
            for x in range(w):
                y = 0
                while y < h:
                    if g[y * w + x] not in WALLS:
                        y += 1
                        continue
                    y0 = y
                    while y < h and g[y * w + x] in WALLS:
                        y += 1
                    top, bot = y0 * 16, y * 16
                    for side in (-1, 1):
                        sx = x + side
                        if not (0 <= sx < w) or solid(g, w, h, sx, y - 1):
                            continue
                        f = floor_below(g, w, h, sx, y0)
                        run = {"area": a, "room": r, "col": x, "rows": [y0, y - 1], "side": side, "floor": f}
                        for hero, j in JUMP.items():
                            run[hero] = (f - j - 31) < bot and top < (f - 39)
                            tally["wall:" + hero] += run[hero]
                        tally["wall"] += 1
                        out["wall"].append(run)
    out["tally"] = dict(tally)
    path = os.path.join(ROOT, "build", "soma-mode", "ladder", "reach.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(out, f, indent=0)
    print(json.dumps(out["tally"]))
    rooms = sorted({(c["area"], c["room"]) for k in ("ceiling", "wall") for c in out[k]})
    print(len(rooms), "rooms with rungs")


if __name__ == "__main__":
    main()
