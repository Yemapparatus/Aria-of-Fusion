#!/usr/bin/env python3 -I
"""Review R5b: per Aria sector, room pairs joined by more than one door record in either direction, and whether
door counts are symmetric. A pair with asymmetric counts makes graph_analysis.py fall back to a self-keyed edge,
so one physical opening is counted twice and can never be a bridge.
Usage: python3 -I aria_multidoor.py <dir>
"""
import json, sys
from collections import Counter, defaultdict
A = json.load(open(sys.argv[1] + "/aria_connectors.json"))
ri = A["room_index"]
cnt = Counter()
for r, i in ri.items():
    for d in i["doors"]:
        if d["to"] and ri[d["to"]]["sector"] == i["sector"]:
            cnt[(r, d["to"])] += 1
by = defaultdict(list)
for (a, b), n in cnt.items():
    m = cnt.get((b, a), 0)
    if a < b and (n > 1 or m > 1 or n != m):
        by[ri[a]["sector"]].append((a, b, n, m, [d["side"] for d in ri[a]["doors"] if d["to"] == b]))
for s, v in by.items():
    print(s, v)
