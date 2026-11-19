#!/usr/bin/env python3
"""soma-pickups spike (research only; docs/design/m8-soma-pickups.md 17): the station's rooms read once in the
playtest image and planned offline with the walker's own planner, door to door, to find which way a leg should take.

    python3 tools/spikes/soma-pickups/doorgraph.py dump AREA [AREA ...]      # rooms' clipdata, one tracer session
    python3 tools/spikes/soma-pickups/doorgraph.py graph [slide] [open] [bomb]   # door-to-door reachability
    python3 tools/spikes/soma-pickups/doorgraph.py route A:DOOR A/ROOM ...   # rooms and doors from a door
    python3 tools/spikes/soma-pickups/doorgraph.py reach A:DOOR              # every room reachable from a door

dump: every room of the areas loaded by Fusion's own room load through its first door (soma_walker.warp), its
clipdata, collision and behaviour tables and live sprites saved (build/soma-pickups/doorgraph/rooms.json; a session
stops after 100 s, run it again to go on). graph: for every door of every room, the doors whose standing blocks the
walker's planner reaches from it (J 4, the double jump, the ledges; the slide with `slide`; with `open` the sprites'
walls and shot blocks taken as open, for routing past gates the walker breaks; with `bomb` bomb blocks too, as Buer
breaks them, m8-soma-mode.md 24). The model's limits: hatches as open,
sprites as they were at the dump, crumble blocks as holes, no enemies, the elevators between areas as listed below.
"""
import collections
import json
import os
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from emu_checks import soma_walker as SW  # noqa: E402

OUT = os.path.join(ROOT, "build", "soma-pickups", "doorgraph")
ELEVATORS = {(0, 67): (1, 0), (1, 0): (0, 67), (0, 68): (2, 0), (2, 0): (0, 68)}   # 0/28-1/41, 0/25-2/29 (read)


class FakeT:
    """A room as the walker's Room reads it, from a dump."""
    def __init__(self, d):
        self.d = d

    def read(self, addr, bits=32):
        return {SW.AREA: self.d["a"], SW.ROOM: self.d["r"], SW.CLIP_W: self.d["w"], SW.CLIP_H: self.d["h"],
                SW.CLIP_PTR: 1, SW.CLIP_POINTERS + 4: 2, SW.CLIP_POINTERS + 8: 3}[addr]

    def mem(self, addr, n):
        return bytes({1: self.d["raw"], 2: self.d["cols"], 3: self.d["behs"]}[addr])[:n]


def dump(areas):
    from emu_checks import adventure_play as AP
    import sram_trace as T
    img = os.environ.get("IMG") or os.path.join(ROOT, "build", "samus-mode", "aria-of-fusion-samus-mode.gba")
    path = os.path.join(OUT, "rooms.json")
    res = json.load(open(path)) if os.path.exists(path) else {}
    t = T.Tracer(img, os.path.join(OUT, "tmp"), timeout=115)
    P, t0 = [], time.time()
    try:
        SW.to_station(t, AP.Play(t, P), P)
        for a in areas:
            ds = SW.doors(a)
            for r in sorted(set(d["room"] for d in ds)):
                if "%d/%d" % (a, r) in res or time.time() - t0 > 100:
                    continue
                d = [d for d in ds if d["room"] == r][0]
                SW.warp(t, a, d["index"])
                if (t.read(SW.AREA, 8), t.read(SW.ROOM, 8)) != (a, r):
                    continue
                rm = SW.Room(t)
                res["%d/%d" % (a, r)] = {
                    "a": a, "r": r, "w": rm.w, "h": rm.h, "door": d["index"],
                    "raw": list(t.mem(t.read(SW.CLIP_PTR, 32), 2 * rm.w * rm.h)),
                    "cols": list(t.mem(t.read(SW.CLIP_POINTERS + 4, 32), 0x100)),
                    "behs": list(t.mem(t.read(SW.CLIP_POINTERS + 8, 32), 0x200)),
                    "sprites": [[hex(s), x, y] for s, x, y in SW.sprites_at(t)]}
    finally:
        t.close()
        json.dump(res, open(path, "w"))
    print("rooms", len(res))


def room(rooms, key):
    return SW.Room(FakeT(rooms[key]))


def graph(slide, opened, bomb=False):
    rooms = json.load(open(os.path.join(OUT, "rooms.json")))
    path = os.path.join(OUT, "graph%s%s%s.json" % ("-slide" if slide else "", "-open" if opened else "",
                                                   "-bomb" if bomb else ""))
    res = json.load(open(path)) if os.path.exists(path) else {}
    for key in sorted(rooms, key=lambda k: tuple(map(int, k.split("/")))):
        if key in res:
            continue
        rm = room(rooms, key)
        if opened:
            for i, v in enumerate(rm.v):
                if (v & 0x8000 and rm.k[i] == "solid") or rm.b[i] in SW.BEH_SHOT or (bomb and rm.b[i] in (0x17, 0x18)):
                    rm.k[i] = "air"
        goals = {db["index"]: SW.door_goals(rm, db)[0] for db in rm.doors}
        row = {}
        for da in rm.doors:
            reach = set()
            for s in sorted(goals[da["index"]]):
                if s not in reach:
                    reach |= {n for n in SW.plan(rm, s, set(), 4, set(), True, slide)[1] if len(n) == 2}
            row[da["index"]] = ([db["index"] for db in rm.doors if db is not da and goals[db["index"]] & reach]
                                if goals[da["index"]] else None)
        res[key] = row
        print(key, row, flush=True)
        json.dump(res, open(path, "w"))


def neighbours(g, n):
    a, d = n
    dd = SW.doors(a)[d]
    out = [(a, e) for e in (g.get("%d/%d" % (a, dd["room"]), {}).get(str(d)) or [])]
    if n in ELEVATORS:
        out.append(ELEVATORS[n])
    elif dd["kind"] != "AREA_CONNECTION":
        out.append((a, dd["dst_door"]))
    return out


def walk(g, start, goal_room=None):
    q, prev = collections.deque([start]), {start: None}
    while q:
        n = q.popleft()
        if goal_room and "%d/%d" % (n[0], SW.doors(n[0])[n[1]]["room"]) == goal_room:
            path = []
            while n is not None:
                path.append(n)
                n = prev[n]
            return path[::-1]
        for m in neighbours(g, n):
            if m not in prev:
                prev[m] = n
                q.append(m)
    return None if goal_room else prev


def main():
    args = sys.argv[1:]
    os.makedirs(OUT, exist_ok=True)
    if not args:
        print(__doc__)
        return
    if args[0] == "dump":
        dump([int(a) for a in args[1:]])
    elif args[0] == "graph":
        graph("slide" in args[1:], "open" in args[1:], "bomb" in args[1:])
    elif args[0] in ("route", "reach"):
        name = os.environ.get("GRAPH", "graph")
        g = json.load(open(os.path.join(OUT, name + ".json")))
        start = tuple(map(int, args[1].split(":")))
        if args[0] == "reach":
            seen = walk(g, start)
            print(" ".join(sorted(set("%d/%d" % (a, SW.doors(a)[d]["room"]) for a, d in seen),
                                  key=lambda k: tuple(map(int, k.split("/"))))))
            return
        for tgt in args[2:]:
            p = walk(g, start, tgt)
            if not p:
                print(tgt, "no route")
                continue
            rooms = []
            for a, d in p:
                r = "%d/%d" % (a, SW.doors(a)[d]["room"])
                if rooms and rooms[-1][0] == r:
                    rooms[-1][1].append(d)
                else:
                    rooms.append([r, [d]])
            print(tgt, " ".join("%s%s" % (r, ds) for r, ds in rooms))


if __name__ == "__main__":
    main()
