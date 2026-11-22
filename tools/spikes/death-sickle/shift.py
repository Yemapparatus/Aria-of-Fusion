#!/usr/bin/env python3
"""Spike helper: for the capture's differing frames, the shift (dx, dy) that makes the station's weapon picture equal
the castle's, if one does, and his body's place on screen in each world.

    python3 tools/spikes/death-sickle/shift.py build/death-sickle/<run>/capture.json RUN [RUN ...]
"""
import json
import sys


def main():
    d = json.load(open(sys.argv[1]))
    if sys.argv[2] == "--match":        # each station frame's picture: which castle frames show the same (a lag)
        for lb in sys.argv[3:]:
            a, s = d["aria"][lb], d["station"][lb]
            m = [[g for g, x in enumerate(a) if x["px"] == y["px"]] if y["px"] else None for y in s]
            print(lb, "station frames equal to no castle frame:", [f for f, q in enumerate(m) if q == []])
            print("  ", [(f, q[:2]) for f, q in enumerate(m) if q])
        return
    for lb in sys.argv[2:]:
        a, s = d["aria"][lb], d["station"][lb]
        for f, (x, y) in enumerate(zip(a, s)):
            if x["px"] == y["px"]:
                continue
            pa = {tuple(map(int, k.split(","))): v for k, v in x["px"].items()}
            ps = {tuple(map(int, k.split(","))): v for k, v in y["px"].items()}
            found = [(dx, dy) for dx in range(-4, 5) for dy in range(-8, 9)
                     if pa and {(u + dx, v + dy): c for (u, v), c in pa.items()} == ps]
            print(lb, "frame", f, "pixels", len(pa), len(ps), "station = castle moved by", found or "none")


if __name__ == "__main__":
    main()
