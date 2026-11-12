#!/usr/bin/env python3
"""samus-weapons spike: print a repro.py result compactly (station against castle, probe by probe)."""
import json
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
tag = sys.argv[1] if len(sys.argv) > 1 else "baseline"
r = json.load(open(os.path.join(ROOT, "build", "samus-weapons", tag, "result.json")))
print("image", r.get("image"), "crossed", r.get("crossed"))
for w in ("station", "castle"):
    d = r.get(w)
    if not d:
        continue
    print("==", w, d["equipment"])
    for k, v in d.items():
        if k == "equipment":
            continue
        tr = {t: "first@%d n=%d first=%s last=%s" % (v["first_frame_of_type"][t], len(x), x[0][1:], x[-1][1:])
              for t, x in v["track"].items()}
        print("  %-10s poses %s hl %s mis %s pb %s en %s %s" % (k, v["poses"], v["hl"], v["missiles"], v["pb"],
                                                              v["energy"], {a: b for a, b in v.items() if a in
                                                                            ("y_min", "y_start")}))
        for t, s in tr.items():
            print("      type", t, s)
        if "pbomb_states" in v:
            print("      pbomb", len(v["pbomb_states"]), v["pbomb_states"][:3])
