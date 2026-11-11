#!/usr/bin/env python3
"""test-xsound: compare a test run with its control run (same frames and keys, no commands).
usage: compare.py TEST.json CONTROL.json"""
import json, sys
from collections import defaultdict

t, c = (json.load(open(p)) for p in sys.argv[1:3])
for x in t["cmds"]:
    print("cmd", x["tag"], "status", x["status"], "slot", x["slot"], "prio", x["prio"], "tr", x["tracks"], "cap", x["cap"])
per = defaultdict(lambda: {"n": 0, "pcm_diff": 0, "music_t": 0, "music_c": 0, "slot_frames": 0, "rev": set(),
                           "e_t": 0, "e_c": 0})
for a, b in zip(t["frames"], c["frames"]):
    p = per[a["tag"].split("-")[0] if a["tag"] != "idle" else "idle"]
    p["n"] += 1
    p["pcm_diff"] += a["pcm_energy"] != b["pcm_energy"]
    p["music_t"] += 0 in a["groups"]
    p["music_c"] += 0 in b["groups"]
    p["slot_frames"] += any(g in (2, 3, 7) for g in a["groups"]) and not any(g in (2, 3, 7) for g in b["groups"])
    p["rev"].add((a["reverb"], b["reverb"]))
    p["e_t"] += a["pcm_energy"]; p["e_c"] += b["pcm_energy"]
for k, v in per.items():
    v["rev"] = sorted(v["rev"])
    print(k, v)
print("last reverb test/control", t["frames"][-1]["reverb"], c["frames"][-1]["reverb"])
