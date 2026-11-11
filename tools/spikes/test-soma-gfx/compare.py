"""Spike (test-soma-gfx): compare palette RAM, OBJ VRAM and OAM between two poses.py runs (with and without the unit).

    python3 tools/spikes/test-soma-gfx/compare.py DIR_WITH DIR_WITHOUT
"""
import json
import os
import sys


def main(a, b):
    steps = json.load(open(os.path.join(a, "steps.json")))
    soma_tiles = {r * 32 + c for r in range(4) for c in range(16)}
    for s in steps:
        n = s["name"]
        pa, pb = open(os.path.join(a, n + ".pal"), "rb").read(), open(os.path.join(b, n + ".pal"), "rb").read()
        rows = [i for i in range(32) if pa[i * 32:(i + 1) * 32] != pb[i * 32:(i + 1) * 32]]
        oa, ob = open(os.path.join(a, n + ".obj"), "rb").read(), open(os.path.join(b, n + ".obj"), "rb").read()
        tiles = [i for i in range(1024) if oa[i * 32:(i + 1) * 32] != ob[i * 32:(i + 1) * 32]]
        out = [t for t in tiles if t not in soma_tiles]
        print("%-14s pal rows differ (0-15 BG, 16-31 OBJ): %s | OBJ tiles differ: %d, outside Soma block: %s"
              % (n, rows, len(tiles), [hex(t) for t in out][:24]))


if __name__ == "__main__":
    main(*sys.argv[1:])
