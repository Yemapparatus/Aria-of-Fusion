#!/usr/bin/env python3
"""Independent re-implementation of the world-link rules and a room-level strand search (tester's spike).

    python3 tools/spikes/test-world-links/indep.py LINKS.json [...]

Ends are derived without world_links.py: Fusion exits/arrivals by (area, room, door) against the connector inventory;
Aria exits by reading each transition room's door list pointer (room header +0x18) from the user's ROM; Aria arrivals
by room pointer and x position (x >= 128: right door). Prints errors per file; exit code 1 if any file has errors.
"""
import json
import os
import struct
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OPP = {"left": "right", "right": "left", "up": "down", "down": "up"}
EDGE = {"left": "left", "right": "right", "top": "up", "bottom": "down"}


def load():
    fc = json.load(open(os.path.join(ROOT, "build/world-interleave/fusion_connectors.json")))
    ac = json.load(open(os.path.join(ROOT, "build/world-interleave/aria_connectors.json")))
    fr = json.load(open(os.path.join(ROOT, "crossings/fusion.json")))
    ar = json.load(open(os.path.join(ROOT, "crossings/aria.json")))
    romdir = os.path.join(ROOT, "roms/aria-of-sorrow-usa")
    rom = open(os.path.join(romdir, [n for n in os.listdir(romdir) if n.endswith(".gba")][0]), "rb").read()
    ends = {}
    for c in fc["area_connections"]:
        s, d = c["src"], c["dst"]
        k = ("F", s["area_id"], s["room"], s["door"])
        kind = "elev" if c["shape"].startswith("elevator") else "pass" if c["shape"].startswith("square") else "tube"
        ends[k] = dict(engine="F", kind=kind, out=EDGE[s["edge"]], area=s["area_id"],
                       partner=("F", d["area_id"], d["room"], d["door"]), far=d["area_id"])
    door_addr = {}
    room_by_ptr = {}
    for t in ac["transition_rooms"]:
        ptr = int(t["ptr"], 16)
        room_by_ptr[ptr] = t["room"]
        lst = struct.unpack_from("<I", rom, ptr - 0x08000000 + 0x18)[0]
        sides = {}
        for dd in t["doors"]:
            k = ("A", t["room"], dd["side"])
            door_addr[lst + 16 * dd["door_index"]] = k
            sides[dd["side"]] = dd["to_sector"]
        for side in ("left", "right"):
            ends[("A", t["room"], side)] = dict(engine="A", kind="horiz", out=side, sector_out=sides[side],
                                                sector_in=sides[OPP[side]], partner=None)
    ex, arr = {}, {}
    for r in fr["exits"]:
        k = ("F", r["area"], r["room"], r["door"])
        if k in ends:
            ex.setdefault("fusion/" + r["name"], k)
    for r in fr["arrivals"]:
        k = ("F", r["area"], r["room"], r["door"])
        if k in ends:
            arr["fusion/" + r["name"]] = k
    first_exit = {}
    for r in ar["exits"]:
        k = door_addr.get(int(r["door"], 16))
        if k:
            ex["aria/" + r["name"]] = k
            first_exit.setdefault(k, "aria/" + r["name"])
    for r in ar["arrivals"]:
        room = room_by_ptr.get(int(r["room"], 16))
        if room:
            arr["aria/" + r["name"]] = ("A", room, "right" if r["x"] >= 128 else "left")
    return ends, ex, arr, first_exit


EXCL = {("F", 0, 67, 154), ("F", 1, 31, 65), ("A", "02-13", "left"), ("A", "02-13", "right"),
        ("A", "10-07", "left"), ("A", "10-07", "right")}


def check(links, ends, ex, arr, first_exit, allow_passages=False):
    errs = []
    used_x, used_a = {}, {}
    pairs = set()
    for i, ln in enumerate(links):
        x, y = ex.get(ln.get("exit")), arr.get(ln.get("arrival"))
        if x is None or y is None:
            errs.append("%d unknown/non-boundary %s" % (i, ln))
            continue
        for k in (x, y):
            if k in EXCL or (ends[k]["kind"] == "pass" and not allow_passages):
                errs.append("%d excluded %s" % (i, k))
        if x in used_x:
            errs.append("%d end %s exits twice" % (i, x))
        if y in used_a:
            errs.append("%d end %s arrived twice" % (i, y))
        if x[0] == "A" and first_exit.get(x) != ln["exit"]:
            errs.append("%d shadowed exit %s" % (i, ln["exit"]))
        used_x[x] = i
        used_a[y] = i
        if x == y:
            errs.append("%d self link" % i)
        ex_, ey = ends[x], ends[y]
        el = (ex_["kind"] == "elev", ey["kind"] == "elev")
        if el == (True, True):
            ok = ex_["out"] == OPP[ey["out"]]
        elif any(el):
            ok = (ey if el[0] else ex_)["engine"] == "A"
        else:
            ok = ex_["out"] == OPP[ey["out"]]
        if not ok:
            errs.append("%d facing %s(out %s) -> %s(in %s)" % (i, x, ex_["out"], y, OPP[ey["out"]]))
        pairs.add((x, y))
    for x, y in pairs:
        if (y, x) not in pairs:
            errs.append("one-way %s -> %s" % (x, y))
    # an end may be an exit in one pair and arrival in another pair; with coupling that means it is in two pairs
    return errs, pairs


def strand(pairs, ends):
    """Room-level graph. Node per area (Fusion area id / Aria sector) plus one node per Aria transition room.
    An Aria transition room is entered from either neighbour sector by its vanilla door (those doors are untouched);
    inside the room the hero may walk out of either side. Returns (reachable, stranded areas)."""
    tgt = {x: y for x, y in pairs}
    E = {}

    def add(a, b):
        E.setdefault(a, set()).add(b)

    def arrive_node(y):
        e = ends[y]
        return ("Froom", y) if e["engine"] == "F" else ("Aroom", y[1])

    for k, e in ends.items():
        if e["engine"] == "F":
            # hero in area walks through door k: vanilla -> partner's room in far area; linked -> arrival node
            # Fusion arrival room: model as the area it is in
            src = ("Farea", e["area"])
            dst = ("Farea", e["far"]) if k not in tgt else node_of(tgt[k], ends)
            add(src, dst)
        else:
            room = ("Aroom", k[1])
            add(("Asec", e["sector_in"]), room)      # vanilla neighbour door on the far side leads into the room
            dst = ("Asec", e["sector_out"]) if k not in tgt else node_of(tgt[k], ends)
            add(room, dst)
    start = ("Farea", 0)
    seen, todo = {start}, [start]
    while todo:
        a = todo.pop()
        for b in E.get(a, ()):
            if b not in seen:
                seen.add(b)
                todo.append(b)
    back = {start}
    nodes = set(E) | {b for v in E.values() for b in v}
    ch = True
    while ch:
        ch = False
        for n in nodes:
            if n not in back and E.get(n, set()) & back:
                back.add(n)
                ch = True
    return seen, sorted(map(str, seen - back)), nodes


def node_of(y, ends):
    e = ends[y]
    return ("Farea", e["area"]) if e["engine"] == "F" else ("Aroom", y[1])


def main():
    ends, ex, arr, fe = load()
    bad = 0
    for p in sys.argv[1:]:
        d = json.load(open(p))
        errs, pairs = check(d.get("links", []), ends, ex, arr, fe)
        seen, stranded, nodes = strand(pairs, ends)
        print("%s: %d links, %d errors, reach %d/%d nodes, no-way-back %s" % (
            os.path.basename(p), len(d.get("links", [])), len(errs), len(seen), len(nodes), stranded or "none"))
        print("    unreachable:", ", ".join(sorted(str(n[1]) for n in nodes - seen)) or "none")
        for e in errs[:8]:
            print("   ", e)
        bad |= bool(errs)
    return bad


if __name__ == "__main__":
    sys.exit(main())


FIRST = {}


def ends_ok(k):
    return k not in EXCL
