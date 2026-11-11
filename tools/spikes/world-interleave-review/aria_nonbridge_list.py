#!/usr/bin/env python3 -I
"""Review R5c: list the exact edges graph_analysis.py counts as Aria non-bridge horizontal pairs, per sector,
using the study's own keying, so each can be inspected (double doors vs real cycles).
Usage: python3 -I aria_nonbridge_list.py <dir>
"""
import json, os, sys
from collections import defaultdict
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "world-interleave"))
from graph_analysis import bridges  # noqa: E402
A = json.load(open(sys.argv[1] + "/aria_connectors.json"))
ri = A["room_index"]
rba, dla = defaultdict(set), defaultdict(list)
for r, info in ri.items():
    rba[info["sector"]].add(r)
for r, info in ri.items():
    for dd in info["doors"]:
        to = dd["to"]
        if to and ri[to]["sector"] == info["sector"]:
            back = [x["i"] for x in ri[to]["doors"] if x["to"] == r]
            dla[info["sector"]].append((r, dd["side"], to, (r, dd["i"]), (to, back[0]) if len(back) == 1 else None))
for s, rooms in rba.items():
    edges, seen = [], set()
    for (r, side, to, key, pkey) in dla[s]:
        pair = tuple(sorted((key, pkey or key)))
        if pair in seen:
            continue
        seen.add(pair)
        edges.append((r, to, pair, side))
    br = bridges(rooms, [(u, v, p) for u, v, p, _ in edges])
    nb = [(u, sd, v, p) for u, v, p, sd in edges if sd in ("left", "right") and p not in br]
    if nb:
        print(s, len(nb))
        for e in nb:
            print("   ", e)
