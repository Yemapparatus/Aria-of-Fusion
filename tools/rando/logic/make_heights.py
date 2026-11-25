#!/usr/bin/env python3
"""Soma's height on the station's edges (lane PB, m15-playtest-station.md 8; the lead's playtest of 2026-11-24: "Soma
can't reach Arachnus as he can't jump high enough to make it through the first half of his room"). A build-time tool
(make_caps.py writes its result into capabilities.json "height_edges"); not a run-time one.

Fusion's database (Randovania's) asks nothing for what Samus's base jump climbs, and through the capability table a
requirement of nothing stays nothing for Soma. For every edge inside one station room, this walks the room with
tools/soma_logic.py's model of him (two blocks tall, a jump of four blocks up and four across, ladders, the slide;
the room's clipdata read from the MARS base at run time, nothing kept) from the edge's start to its end, with every
soul but his height (low), with Malphas's double jump (dj), with flight (fly: the Giant Bat, Hippogryph), with both:
  "hi"   low fails, dj and fly each pass: the table's fusion.Hi-Jump (Malphas, or flight)
  "fly"  low and dj fail, fly passes: the table's fusion.SpaceJump (the Giant Bat or Hippogryph)
  "dj"   low and fly fail, dj passes (none expected): Malphas
On the coordinating session's rule (2026-11-24: the side we always take when unsure): an edge in an elevator's room
(its platform cells: the walker does not ride; he rides as Samus does, VERIFIED by the soma-elevator check) stays as
it is; any other edge the model does not pass even with both (its geometry beyond the model: a node in the air over a pit, an event's platform) is "none",
Samus's only; one whose places the model cannot set is "unplaced", asked flight. Node places: Randovania's coordinates (pixels in the room; its
database under ref/randovania, read at run time), a door node by its door record (fusion_doors, the node's
door_idx); a point is dropped to the floor below it. INFERRED throughout: a model of his moves, not a measurement.

    python3 tools/rando/logic/make_heights.py            # counts; make_caps.py writes the table
"""
import collections
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", ".."))
ROOT = os.path.normpath(os.path.join(TOOLS, ".."))
sys.path.insert(0, TOOLS)

RDV = os.path.join(ROOT, "ref", "randovania", "randovania", "games", "fusion", "logic_database")
GRAPH = os.path.join(ROOT, "third_party", "randovania-fusion", "fusion-graph.json")


def rdv_nodes():
    """{our node id: (area_id, room, x_px, y_px, door_idx or None)} from Randovania's database."""
    out = {}
    for f in sorted(glob.glob(os.path.join(RDV, "*.json"))):
        d = json.load(open(f, encoding="utf-8"))
        if "areas" not in d:
            continue
        for an, a in d["areas"].items():
            rooms = (a.get("extra") or {}).get("room_id") or []
            for nn, n in a["nodes"].items():
                c = n.get("coordinates")
                if not c or not rooms:
                    continue
                di = (n.get("extra") or {}).get("door_idx")
                out["fusion:%s/%s/%s" % (d["name"], an, nn)] = (rooms[0], int(c["x"]), int(c["y"]), di[0] if di else None)
    return out


def kits(L):
    base = {g: True for g in L.GATE_SOULS}
    base.update(slide_breaks=True, wave=True, levels=frozenset({1, 2, 3, 4}), charged=True, geron_missile=True,
                geron_super=True)
    low = dict(base, dj=False, kick=False, kicker=False, fly=False, speed_below=False)
    return {"low": low, "dj": dict(low, dj=True, kick=True, kicker=True), "fly": dict(low, fly=True, speed_below=True),
            "both": dict(low, dj=True, kick=True, kicker=True, fly=True, speed_below=True)}


def cells_of(L, W, area, room, x, y, door):
    rm = W["rooms"].get((area, room))
    if rm is None:
        return None, set()
    if door is not None and door < len(W["doors"][area]) and W["doors"][area][door]["room"] == room:
        return rm, L.door_cells(W["doors"][area][door], rm)
    w, h, k = rm["w"], rm["h"], rm["k"]
    bx, by = x // 16, y // 16
    if not (0 <= bx < w and 0 <= by < h):
        return rm, set()
    if k[by * w + bx] not in ("air", "ladder"):
        # a point inside a block (Randovania's coordinates are a map's, not exact): the nearest open cell within
        # three blocks, nearest first
        near = sorted(((dx * dx + dy * dy, bx + dx, by + dy) for dx in range(-3, 4) for dy in range(-3, 4)
                       if 0 <= bx + dx < w and 0 <= by + dy < h and k[(by + dy) * w + bx + dx] in ("air", "ladder")))
        if not near:
            return rm, set()
        _, bx, by = near[0]
    while by < h - 1 and k[(by + 1) * w + bx] in ("air", "ladder"):
        by += 1                                     # in the air: down to the floor (any block: a breakable one too)
    return rm, {(bx + dx, by) for dx in (-1, 0, 1) if 0 <= bx + dx < w}


def compute(fusion_rom=None):
    import fusion_base
    import soma_logic as L
    rom = fusion_rom or fusion_base.rom("mars")
    W = L.station(rom)
    pos = rdv_nodes()
    g = json.load(open(GRAPH, encoding="utf-8"))
    nodes = g["nodes"]
    K = kits(L)
    out, counts, cache, beyond = {}, collections.Counter(), {}, []
    for e in g["edges"]:
        a, b = nodes.get(e["from"]), nodes.get(e["to"])
        if not a or not b or a.get("area") != b.get("area") or a.get("region") != b.get("region") or e["from"] == e["to"]:
            continue
        if e["from"] not in pos or e["to"] not in pos:
            counts["no place"] += 1
            continue
        area = a["area_id"]
        ra, xa, ya, da = pos[e["from"]]
        rb, xb, yb, db = pos[e["to"]]
        if ra != rb:
            counts["two rooms"] += 1
            continue
        rm, sa = cells_of(L, W, area, ra, xa, ya, da)
        _, sb = cells_of(L, W, area, rb, xb, yb, db)
        if not rm or not sa or not sb:
            counts["no cells"] += 1
            out["%s|%s" % (e["from"], e["to"])] = "unplaced"    # the safe side: asked flight (world.py)
            continue
        got = {}
        for kn, kit in K.items():
            key = (area, ra, frozenset(sa), kn)
            if key not in cache:
                cache[key] = L.walk(rm, kit, sa, W["gates"].get((area, ra)), W.get("powamps", {}).get((area, ra)),
                                    W.get("gerons", {}).get((area, ra)))
            got[kn] = bool(cache[key] & sb)
        if got["low"]:
            counts["low"] += 1
            continue
        need = "hi" if got["dj"] and got["fly"] else "fly" if got["fly"] else "dj" if got["dj"] else None
        if need is None and W["plat"].get((area, ra)):
            counts["elevator"] += 1                 # an elevator's room: he rides it as Samus does (soma-elevator);
            continue                                # the walker does not ride, so its ends stay as they are
        if need is None:
            counts["beyond the model"] += 1
            beyond.append("%s|%s" % (e["from"], e["to"]))
            out["%s|%s" % (e["from"], e["to"])] = "none"        # the safe side: Samus's only (world.py)
            continue
        counts[need] += 1
        out["%s|%s" % (e["from"], e["to"])] = need
    compute.beyond = beyond
    return out, counts


def main():
    out, counts = compute()
    rooms = {k.split("|")[0].rsplit("/", 1)[0] for k in out}
    print("edges asking his height: %d in %d rooms; %s" % (len(out), len(rooms), dict(counts)))
    for k, v in sorted(out.items()):
        if "Arachnus Arena" in k:
            print("  ", v, k)
    for k in compute.beyond:
        if "Arachnus Arena" in k:
            print("   beyond", k)
    return 0


if __name__ == "__main__":
    sys.exit(main())
