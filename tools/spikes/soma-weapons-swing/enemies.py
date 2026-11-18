#!/usr/bin/env python3
"""Lane W, W2: which entities appear (slot, update function, place, boxes) while he walks from a castle arrival.
    python3 tools/spikes/soma-weapons-swing/enemies.py [--walk N]"""
import argparse, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "soma-combat"))
import lab as L  # noqa: E402
from aria_swing import ents  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--walk", type=int, default=600)
ap.add_argument("--arrival", type=lambda s: int(s, 0), default=None)
ap.add_argument("--dir", default="RIGHT")
a = ap.parse_args()
lab = L.Lab("w2-enemies", None, variant="lab-w1")
t = lab.t
try:
    lab.new_soma()
    if a.arrival:
        lab.aria_goto(a.arrival)
    seen = {}
    for f in range(a.walk):
        t.keys(a.dir)
        t.run(1)
        e0 = t.mem(L.ENT, 0x84)
        px, py = int.from_bytes(e0[0x42:0x44], "little", signed=True), int.from_bytes(e0[0x46:0x48], "little", signed=True)
        for e in ents(t):
            if e["slot"] > 2:
                k = (e["slot"], e["upd"])
                if k not in seen:
                    seen[k] = (f, px, py, e)
                    print("f%d player %d,%d slot %d upd %s at %d,%d hp %d hurt %s hit %s" % (
                        f, px, py, e["slot"], e["upd"], e["x"], e["y"], e["hp"], e["hurt"], e["hit"]))
    t.shot(os.path.join(lab.out, "end.png"))
finally:
    lab.close()
