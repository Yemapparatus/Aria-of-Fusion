#!/usr/bin/env python3 -I
"""Review R4: split the study's 257 Fusion non-bridge horizontal pairs by hatch type of both ends, and drop pairs
touching LOAD_EVENT_BASED_ROOM doors or event-connection targets. Reads the study's fusion_connectors.json.
Usage: python3 -I fusion_promote_pool.py <dir with fusion_connectors.json>
"""
import json, os, sys
from collections import Counter, defaultdict
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "world-interleave"))
from graph_analysis import bridges  # noqa: E402

F = json.load(open(sys.argv[1] + "/fusion_connectors.json"))
fd = {(x["area_id"], x["door"]): x for x in F["doors"]}
ev_dst = {(["Main Deck", "Sector 1 (SRX)", "Sector 2 (TRO)", "Sector 3 (PYR)", "Sector 4 (AQA)", "Sector 5 (ARC)",
            "Sector 6 (NOC)"].index(e["area"]), e["dst_door"]) for e in F["event_based_connections"] if isinstance(e["area"], str)}
res = {}
for a in range(7):
    rooms = {x["room"] for (aa, i), x in fd.items() if aa == a and x["type"] != 0}
    edges, seen = [], set()
    for (aa, i), x in fd.items():
        if aa != a or x["type"] in (0, "AREA_CONNECTION"):
            continue
        y = fd.get((a, x["dst_door"]))
        if not y or y["type"] == 0:
            continue
        p = tuple(sorted(((a, i), (a, x["dst_door"]))))
        if p in seen:
            continue
        seen.add(p)
        edges.append((x["room"], y["room"], p, x["edge"], x, y))
    br = bridges(rooms, [(u, v, p) for u, v, p, *_ in edges])
    c = Counter()
    for u, v, p, side, x, y in edges:
        if side not in ("left", "right") or p in br:
            continue
        c["nonbridge_h"] += 1
        evt = any("LOAD_EVENT_BASED_ROOM" in z["flags"] or z["has_event_override"] or (a, z["door"]) in ev_dst for z in (x, y))
        hatchless = all(z["type"] in ("NO_HATCH", "OPEN_HATCH") for z in (x, y))
        oneway = x["dst_door"] != y["door"] or y["dst_door"] != x["door"]
        if evt:
            c["touches_event"] += 1
        elif oneway:
            c["not_mutual"] += 1
        elif hatchless:
            c["clean_hatchless"] += 1
        else:
            c["clean_with_lockable_hatch"] += 1
    res[a] = dict(c)
print(json.dumps(res))
tot = Counter()
for v in res.values():
    tot.update(v)
print("total", dict(tot))
os.makedirs(sys.argv[2], exist_ok=True)
json.dump(res, open(sys.argv[2] + "/r4-promote-pool.json", "w"), indent=1)
