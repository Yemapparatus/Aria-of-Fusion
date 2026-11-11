#!/usr/bin/env python3 -I
"""Review R6: how many door pairs can be cut *at the same time* per area while it stays connected.
That number is the cycle rank E - V + C of the area's room multigraph (each physical opening counted once), not the
count of individually non-bridge pairs. Aria openings are de-duplicated per room pair as max(doors a->b, doors b->a);
Fusion openings as mutual door pairs (non-mutual one-way doors counted once each).
Usage: python3 -I cycle_rank.py <dir with *_connectors.json> <outdir>
"""
import json, os, sys
from collections import Counter, defaultdict

def comps(nodes, edges):
    par = {n: n for n in nodes}
    def f(x):
        while par[x] != x:
            par[x] = par[par[x]]; x = par[x]
        return x
    for u, v in edges:
        par[f(u)] = f(v)
    return len({f(n) for n in nodes})

d = sys.argv[1]
A = json.load(open(d + "/aria_connectors.json")); F = json.load(open(d + "/fusion_connectors.json"))
out = {"aria": {}, "fusion": {}}
ri = A["room_index"]
cnt = Counter()
for r, i in ri.items():
    for x in i["doors"]:
        if x["to"] and ri[x["to"]]["sector"] == i["sector"]:
            cnt[(r, x["to"])] += 1
secs = defaultdict(set)
for r, i in ri.items():
    secs[i["sector"]].add(r)
for s, rooms in secs.items():
    edges = []
    for (a, b), n in cnt.items():
        if a in rooms and a < b or (a in rooms and (b, a) not in cnt):
            k = max(n, cnt.get((b, a), 0))
            edges += [(a, b)] * k
    out["aria"][s] = {"V": len(rooms), "E": len(edges), "C": comps(rooms, edges),
                      "cycle_rank": len(edges) - len(rooms) + comps(rooms, edges)}
fd = {(x["area_id"], x["door"]): x for x in F["doors"]}
for a in range(7):
    rooms = {x["room"] for (aa, i), x in fd.items() if aa == a and x["type"] != 0}
    seen, edges = set(), []
    for (aa, i), x in fd.items():
        if aa != a or x["type"] in (0, "AREA_CONNECTION"):
            continue
        y = fd.get((a, x["dst_door"]))
        if not y or y["type"] == 0:
            continue
        p = tuple(sorted((i, x["dst_door"])))
        if p in seen:
            continue
        seen.add(p); edges.append((x["room"], y["room"]))
    c = comps(rooms, edges)
    out["fusion"][a] = {"V": len(rooms), "E": len(edges), "C": c, "cycle_rank": len(edges) - len(rooms) + c}
print(json.dumps(out, indent=0))
os.makedirs(sys.argv[2], exist_ok=True)
json.dump(out, open(sys.argv[2] + "/r6-cycle-rank.json", "w"), indent=1)
