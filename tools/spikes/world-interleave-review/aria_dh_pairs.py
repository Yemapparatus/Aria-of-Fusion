#!/usr/bin/env python3 -I
"""Review R5: list Dance Hall (sector 3) non-bridge horizontal door pairs, i.e. places where a walk-right arrival
into the Dance Hall could be made by data (the study's option B). Reads the study's aria_connectors.json.
Usage: python3 -I aria_dh_pairs.py <dir>
"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "world-interleave"))
from graph_analysis import bridges  # noqa: E402
A = json.load(open(sys.argv[1] + "/aria_connectors.json"))
ri = A["room_index"]
sec = "Dance Hall"
rooms = {r for r, i in ri.items() if i["sector"] == sec}
edges, seen = [], set()
for r in rooms:
    for d in ri[r]["doors"]:
        to = d["to"]
        if to in rooms:
            p = tuple(sorted((r, to)))  # rooms joined; multi-door joins are rare
            key = (p, d["side"] if r == p[0] else {"left": "right", "right": "left", "up": "down", "down": "up"}.get(d["side"], d["side"]))
            if key in seen:
                continue
            seen.add(key)
            edges.append((r, to, key, d["side"]))
br = bridges(rooms, [(u, v, k) for u, v, k, s in edges])
for u, v, k, s in edges:
    if s in ("left", "right") and k not in br:
        print(u, s, "->", v, "| enemies", ri[u]["enemies"], ri[v]["enemies"], "| specials", ri[u]["specials"], ri[v]["specials"])
