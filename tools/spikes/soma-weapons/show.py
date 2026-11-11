#!/usr/bin/env python3
"""Print the changes in a soma-weapons run log: python3 tools/spikes/soma-weapons/show.py build/soma-weapons/<run>.json"""
import json
import sys

d = json.load(open(sys.argv[1]))
for i, c in enumerate(d.get("census", [])):
    print("census", i, [(s["slot"], s["id"], s["hp"], s["x"], s["y"], s["props"]) for s in c])
KEYS = ["room", "s1status", "s1hp", "s1id", "wcls", "watk", "blocked", "lastdmg", "lastweak", "dealt", "kills", "souls",
        "soulslot", "hatches", "hits"]
prev = None
for r in d["log"]:
    k = tuple(r[n] for n in KEYS)
    if k != prev:
        print(r["f"], r["k"], "x=%d y=%d" % (r["x"], r["y"]), dict(zip(KEYS, k)))
        prev = k
print("end", [(s.get("slot"), s.get("id"), s.get("hp")) for s in d["end_sprites"][:-1]])
