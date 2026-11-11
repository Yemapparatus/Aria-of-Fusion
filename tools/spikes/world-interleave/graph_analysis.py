#!/usr/bin/env python3 -I
"""E4: graph analysis over the JSON written by connectors.py (no ROM access).

* Aria: distance in room hops from every transition room to the nearest save room and warp room; neighbour rooms'
  special objects (boss doors etc.).
* Both games: per area/sector, horizontal (left/right edge) door pairs that are NOT bridges of the area's room graph.
  Cutting such a pair leaves the area connected (ignoring item logic and one-way geometry), so both ends could become
  extra cross-game connectors with data edits only.
* Fusion: event-based connections that touch a connector room (sAreaConnections rooms).
Usage: python3 -I graph_analysis.py build/world-interleave
"""
import json
import sys
from collections import defaultdict, deque


def bridges(nodes, edges):
    """edges: list of (u, v, id). Returns set of edge ids that are bridges (multigraph aware)."""
    adj = defaultdict(list)
    for u, v, i in edges:
        adj[u].append((v, i))
        adj[v].append((u, i))
    disc, low, out, t = {}, {}, set(), [0]
    for s in nodes:
        if s in disc:
            continue
        stack = [(s, None, iter(adj[s]))]
        disc[s] = low[s] = t[0]; t[0] += 1
        while stack:
            u, pe, it = stack[-1]
            nxt = next(it, None)
            if nxt is None:
                stack.pop()
                if stack:
                    p = stack[-1][0]
                    low[p] = min(low[p], low[u])
                    if low[u] > disc[p]:
                        out.add(pe)
                continue
            v, i = nxt
            if i == pe:
                continue
            if v in disc:
                low[u] = min(low[u], disc[v])
            else:
                disc[v] = low[v] = t[0]; t[0] += 1
                stack.append((v, i, iter(adj[v])))
    return out


def main(d):
    A = json.load(open(d + "/aria_connectors.json"))
    F = json.load(open(d + "/fusion_connectors.json"))
    res = {}
    # ---------------- Aria
    ri = A["room_index"]
    adj = defaultdict(set)
    for r, info in ri.items():
        for dd in info["doors"]:
            if dd["to"]:
                adj[r].add(dd["to"]); adj[dd["to"]].add(r)

    def dist(src, targets):
        q, seen = deque([(src, 0)]), {src}
        while q:
            u, k = q.popleft()
            if u in targets:
                return k, u
            for v in adj[u]:
                if v not in seen:
                    seen.add(v); q.append((v, k + 1))
        return None, None
    saves, warps = set(A["save_rooms"]), set(A["warp_rooms"])
    trows = []
    for t in A["transition_rooms"]:
        row = {"T": t["room"], "sector": t["sector"], "sides": []}
        for dd in t["doors"]:
            nb = ri[dd["to"]]
            row["sides"].append({"side": dd["side"], "to": dd["to"], "to_sector": dd["to_sector"],
                                 "to_size": nb["size"], "to_enemies": nb["enemies"],
                                 "to_specials": sorted(set(nb["specials"])),
                                 "boss_door_in_neighbour": "boss door" in nb["specials"]})
        row["save_hops"], row["nearest_save"] = dist(t["room"], saves)
        row["warp_hops"], row["nearest_warp"] = dist(t["room"], warps)
        trows.append(row)
    res["aria_transition_rooms"] = trows

    def nonbridge_h(rooms_by_area, door_list):
        out = {}
        for area, rooms in rooms_by_area.items():
            edges, seenpair = [], set()
            for (r, side, to, key, pkey) in door_list[area]:
                pair = tuple(sorted((key, pkey or key)))
                if pair in seenpair:
                    continue
                seenpair.add(pair)
                edges.append((r, to, pair, side))
            br = bridges(rooms, [(u, v, p) for u, v, p, s in edges])
            h = [e for e in edges if e[3] in ("left", "right")]
            out[area] = {"rooms": len(rooms), "door_pairs": len(edges), "horizontal_pairs": len(h),
                         "horizontal_non_bridge_pairs": sum(1 for e in h if e[2] not in br),
                         "bridges": len(br)}
        return out

    # Aria per sector (intra-sector doors only)
    rba, dla = defaultdict(set), defaultdict(list)
    for r, info in ri.items():
        rba[info["sector"]].add(r)
    for r, info in ri.items():
        for dd in info["doors"]:
            to = dd["to"]
            if to and ri[to]["sector"] == info["sector"]:
                # partner key: (to, door index in 'to' that points back to r)
                back = [x["i"] for x in ri[to]["doors"] if x["to"] == r]
                dla[info["sector"]].append((r, dd["side"], to, (r, dd["i"]), (to, back[0]) if len(back) == 1 else None))
    res["aria_nonbridge"] = nonbridge_h(rba, dla)
    # Fusion per area (normal doors; area-connection doors excluded)
    fd = {(x["area_id"], x["door"]): x for x in F["doors"]}
    rbf, dlf = defaultdict(set), defaultdict(list)
    for (a, i), x in fd.items():
        if x["type"] == 0:
            continue
        rbf[x["area"]].add(x["room"])
    for (a, i), x in fd.items():
        if x["type"] in (0, "AREA_CONNECTION"):
            continue
        y = fd.get((a, x["dst_door"]))
        if not y or y["type"] == 0:
            continue
        dlf[x["area"]].append((x["room"], x["edge"], y["room"], (a, i), (a, x["dst_door"])))
    res["fusion_nonbridge"] = nonbridge_h(rbf, dlf)
    # Fusion event-based connections touching connector rooms
    conn_rooms = set()
    for c in F["area_connections"]:
        conn_rooms.add((c["src"]["area"], c["src"]["room"]))
    names = {"Main Deck": 0}
    evhits = []
    for ev in F["event_based_connections"]:
        a = ev["area"]
        aid = [k for k, v in enumerate(["Main Deck", "Sector 1 (SRX)", "Sector 2 (TRO)", "Sector 3 (PYR)",
                                        "Sector 4 (AQA)", "Sector 5 (ARC)", "Sector 6 (NOC)"]) if v == a]
        if not aid:
            continue
        s = fd.get((aid[0], ev["src_door"])); t = fd.get((aid[0], ev["dst_door"]))
        for tag, x in (("src", s), ("dst", t)):
            if x and (a, x["room"]) in conn_rooms:
                evhits.append({"event": ev["event"], "area": a, "which": tag, "door": x["door"], "room": x["room"]})
    res["fusion_event_conn_touching_connector_rooms"] = evhits
    res["fusion_event_based_door_flag_count"] = sum(1 for x in F["doors"] if "LOAD_EVENT_BASED_ROOM" in x["flags"])
    json.dump(res, open(d + "/graph_analysis.json", "w"), indent=1)
    for t in trows:
        print(t["T"], t["sector"][:14], "save", t["save_hops"], t["nearest_save"], "warp", t["warp_hops"],
              [(s["side"], s["to"], s["to_enemies"], s["to_specials"]) for s in t["sides"]])
    print("ARIA non-bridge horizontal pairs per sector:")
    for k, v in res["aria_nonbridge"].items():
        print("  ", k, v)
    print("FUSION non-bridge horizontal pairs per area:")
    for k, v in res["fusion_nonbridge"].items():
        print("  ", k, v)
    print("event-based connections touching connector rooms:", evhits)
    print("LOAD_EVENT_BASED_ROOM doors:", res["fusion_event_based_door_flag_count"])


if __name__ == "__main__":
    main(sys.argv[1])
