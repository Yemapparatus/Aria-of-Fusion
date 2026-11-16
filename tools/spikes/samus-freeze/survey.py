#!/usr/bin/env python3
"""samus-freeze spike 4: the castle rooms' live enemies near the demo's route (id, var A, HP, box, own entry),
to choose the check's rooms. python3 tools/spikes/samus-freeze/survey.py [sector-room ...]"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools", "spikes", "samus-castle"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import lib as L  # noqa: E402
from castle_freeze import box  # noqa: E402

OUT = os.path.join(ROOT, "build", "samus-freeze", "survey")


def main():
    os.makedirs(OUT, exist_ok=True)
    rooms = [tuple(int(v) for v in a.split("-")) for a in sys.argv[1:]] or [
        (0, 0), (0, 1), (0, 2), (0, 3), (0, 5), (0, 7), (0, 8), (0, 9), (0, 11), (0, 12), (0, 13)]
    img, _ = L.build("freeze-survey", "samus", base="mars-demo")
    s = L.Sess(img, OUT, "s", timeout=120)
    res = {}
    try:
        L.wait_play(s.t, True)
        for sec, rm in rooms:
            if not L.goto(s, True, sec, rm, 120, 120):
                res["%02d-%02d" % (sec, rm)] = "not reached"
                continue
            s.t.run(60)
            rows = []
            for e in L.entities(s.t, alive_only=True):
                ent = L.P0 + e["slot"] * 0x84
                rows.append({"slot": e["slot"], "id": s.t.read(ent + 0x36, 8), "varA": s.t.read(ent + 0x30, 16),
                             "hp": e["hp"], "i73": s.t.read(ent + 0x73, 8), "box": box(s.t, ent),
                             "f72": s.t.read(ent + 0x72, 8), "upd": "0x%08X" % e["upd"]})
            res["%02d-%02d" % (sec, rm)] = rows
            print("%02d-%02d" % (sec, rm), [(r["slot"], r["id"], r["hp"], r["i73"], r["box"]) for r in rows])
    finally:
        s.close()
    L.dump(os.path.join(OUT, "survey.json"), res)


if __name__ == "__main__":
    main()
