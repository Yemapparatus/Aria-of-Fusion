"""Spike (test-soma-gfx): per screenshot pair, count differing pixels and their bounding box (stdlib only).
python3 tools/spikes/test-soma-gfx/pxdiff.py DIR_A DIR_B PREFIX"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "soma-gfx"))
from zoom import read_png  # noqa: E402


def main(a, b, prefix):
    for n in sorted(f for f in os.listdir(a) if f.startswith(prefix) and f.endswith(".png")):
        pa, pb = read_png(os.path.join(a, n)), read_png(os.path.join(b, n))
        w, h, da = pa[0], pa[1], b"".join(bytes(r) for r in pa[2])
        db = b"".join(bytes(r) for r in pb[2])
        pts = [(i % w, i // w) for i in range(w * h) if da[3 * i:3 * i + 3] != db[3 * i:3 * i + 3]]
        bb = (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)) if pts else None
        print(n, len(pts), bb)


if __name__ == "__main__":
    main(*sys.argv[1:])
