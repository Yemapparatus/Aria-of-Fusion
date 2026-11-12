#!/usr/bin/env python3
"""Castle-wide door graph per hero kit (docs/design/m4-survey-castle.md): which rooms, save rooms and boundary ends a
hero reaches from each boundary end of the castle, by MODEL. A lower bound on what stops a hero, not a proof of a route.

    python3 tools/spikes/demo-survey-castle/castle_graph.py KIT [OUT.json]
        KIT: soma-new | samus-vanilla | samus-mars      (default out: build/demo-survey-castle/graph-KIT.json)

Reads the user's vanilla Aria ROM through tools/aria_doors.py. Writes names, counts and coordinates only.

MODEL. The cell grid and the walk are those of tools/spikes/hero-gates/aria_gates.py (8 px cells; a full or slope cell
is solid; a one-way top is a floor), with two changes: a walk starts only from cells of the entry door's strip where
the hero stands on something, for a door in a side edge (every cell of the strip for a door in a ceiling or a floor), and an
unlimited jump (Space Jump) does not count its budget. A node is (room, the door the hero came in by). An edge is a
door the walk reaches from that entry; it leads to the destination room's door back (matched by edge and screen row).
The graph is directed, so one-way drops show: a room is a TRAP for a start if the hero reaches it and the model finds
no way from it back to the start room.

NOT MODELLED: breakable walls, boss doors and other objects (listed per room from the entity lists, type 2), enemies,
water physics, moving platforms, switches, story events. Kits:
    soma-new       jump 7 cells (56 px; measured apex of the as-built Soma in the castle: see the document), slide
    samus-vanilla  jump 8 cells (70.75 px), no Morph Ball (a new Samus on the vanilla base)
    samus-mars     Space Jump (unlimited), Morph Ball (the mars-demo seed's kit)
"""
import json
import os
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools", "spikes", "hero-gates"))
import aria_bounds  # noqa: E402
import aria_doors  # noqa: E402
import aria_gates as G  # noqa: E402

KITS = {
    "soma-new": dict(J=7, h=4, ball=True),
    "soma-j8": dict(J=8, h=4, ball=True),
    "samus-vanilla": dict(J=8, h=4, ball=False),
    "samus-mars": dict(J=999, h=4, ball=True),
}
SPECIAL = dict(G.SPECIAL)
NAME = aria_doors.name


def walk(W, H, g, kit, starts, standing=True):
    cw, ch = W * 32, H * 32

    def solid(x, y):
        if x < 0 or x >= cw or y >= ch or y < 0:
            return True
        b = g[y][x]
        return bool(b & 2) or (b >> 4) >= 4

    def floor(x, y):
        if y >= ch:
            return True
        if x < 0 or x >= cw or y < 0:
            return False
        return solid(x, y) or bool(g[y][x] & 1)

    def fits(x, y, h):
        return 0 <= x < cw and y < ch and all(not solid(x, y - k) for k in range(h))

    J, inf = kit["J"], kit["J"] >= 999
    hs = (kit["h"], 2) if kit["ball"] else (kit["h"],)
    stand = [(x, y) for (x, y) in starts if any(fits(x, y, h) for h in hs) and floor(x, y + 1)] if standing else []
    seen, q, cells = set(), deque(), set()
    for (x, y) in (stand or starts):
        for h in hs:
            if fits(x, y, h):
                s = (x, y, h, J)
                if s not in seen:
                    seen.add(s); q.append(s)
    while q:
        x, y, h, bud = q.popleft()
        cells.add((x, y))
        ground = floor(x, y + 1)
        if ground:
            bud = J if h == kit["h"] else 0
        nxt = [(x - 1, y, h, bud), (x + 1, y, h, bud), (x, y + 1, h, bud if (ground or inf) else 0)]
        if ground and h == kit["h"]:
            nxt += [(x - 1, y - 1, h, bud), (x + 1, y - 1, h, bud)]
        if bud > 0:
            nxt.append((x, y - 1, h, bud if inf else bud - 1))
        if kit["ball"]:
            nxt.append((x, y, 2 if h == kit["h"] else kit["h"], bud))
        for s in nxt:
            if s not in seen and fits(s[0], s[1], s[2]):
                seen.add(s); q.append(s)
    return cells


class Castle:
    def __init__(self, kit):
        self.kit = KITS[kit]
        self.A = aria_doors.Aria()
        self.rooms = self.A.rooms()
        self.by_ptr = {}
        for k, p in sorted(self.rooms.items()):
            self.by_ptr.setdefault(p, k)
        self._grid, self._doors, self._reach = {}, {}, {}

    def grid(self, key):
        if key not in self._grid:
            self._grid[key] = G.grid(self.A.b, self.rooms[key])
        return self._grid[key]

    def doors(self, key):
        if key not in self._doors:
            self._doors[key] = self.A.doors(self.rooms[key])
        return self._doors[key]

    def side(self, key, d):
        W, H, _ = self.grid(key)
        sx, sy = d["cell"]
        return "L" if sx < 0 else "R" if sx >= W else "U" if sy < 0 else "D" if sy >= H else "in"

    def back_door(self, key, d):
        """The door of d's destination room the hero stands in after using d: (dest key, door index) or None."""
        dk = self.by_ptr.get(d["dest"])
        if dk is None:
            return None
        opp = {"L": "R", "R": "L", "U": "D", "D": "U", "in": "in"}[self.side(key, d)]
        cx, cy = d["dest_camera"]
        cands = [b for b in self.doors(dk) if b["dest"] == self.rooms[key]]
        if not cands:
            return dk, None
        same = [b for b in cands if self.side(dk, b) == opp] or cands

        def dist(b):
            bx, by = b["cell"]
            return abs(by * 256 - cy) + abs(bx * 256 - cx) if opp in "LR" else abs(bx * 256 - cx)
        if opp in "LR":
            return dk, min(same, key=lambda b: abs(max(0, b["cell"][1]) * 256 - cy))["index"]
        return dk, min(same, key=lambda b: abs(max(0, b["cell"][0]) * 256 - cx))["index"]

    def reach(self, key, entry):
        """Door indexes the walk reaches in room `key` having come in by door `entry` (None: every door's strip)."""
        k = (key, entry)
        if k not in self._reach:
            W, H, g = self.grid(key)
            ds = self.doors(key)
            if entry is None:
                st = set().union(*[G.door_cells(d, W, H) for d in ds]) if ds else set()
            else:
                st = G.door_cells(ds[entry], W, H)
            side = self.side(key, ds[entry]) if entry is not None else "in"
            cells = walk(W, H, g, self.kit, st, standing=side in ("L", "R"))
            self._reach[k] = [d["index"] for d in ds if G.door_cells(d, W, H) & cells]
        return self._reach[k]

    def objects(self, key):
        out = {}
        for e in G.entities(self.A, self.rooms[key]):
            if e["type"] == 2:
                n = SPECIAL.get(e["sub"], "special %02X" % e["sub"])
                out[n] = out.get(n, 0) + 1
            elif e["type"] == 1:
                out["enemies"] = out.get("enemies", 0) + 1
        return out

    def flood(self, start, stop_at_boss=False):
        """Forward BFS from node (room key, entry door). Returns {node: (previous node, door used)}. With
        stop_at_boss a room that holds a boss door is entered but not walked through."""
        prev, q = {start: None}, deque([start])
        while q:
            n = q.popleft()
            key, entry = n
            if stop_at_boss and n != start and "boss door" in self.objects(key):
                continue
            for di in self.reach(key, entry):
                nb = self.back_door(key, self.doors(key)[di])
                if nb is None:
                    continue
                if nb not in prev:
                    prev[nb] = (n, di)
                    q.append(nb)
        return prev

    def path(self, prev, node):
        out = []
        while prev[node] is not None:
            p, di = prev[node]
            out.append("%s door %d -> %s" % (NAME(p[0]), di, NAME(node[0])))
            node = p
        return out[::-1]


def main(argv):
    kit = argv[1] if len(argv) > 1 else "soma-new"
    out = argv[2] if len(argv) > 2 else os.path.join(ROOT, "build", "demo-survey-castle", "graph-%s.json" % kit)
    C = Castle(kit)
    trans = {}
    for e in aria_bounds.ends(C.A):
        trans.setdefault(e["room_key"], {})[e["side"]] = e["door"]["index"]
    starts = {}
    for e in aria_bounds.ends(C.A):
        starts["bound-%s-%s" % (NAME(e["room_key"]), e["side"])] = (e["room_key"], e["door"]["index"])
    starts["castle-corridor-00-00"] = ((0, 0), 0)
    starts["dance-hall-03-20"] = ((3, 20), 1)
    rep = {"kit": kit, "model": KITS[kit], "starts": {}}
    saves = {k for k in C.rooms if "save point" in C.objects(k)}
    rep["save_rooms"] = sorted(NAME(k) for k in saves)
    rep["warp_rooms"] = sorted(NAME(k) for k in C.rooms if "warp point" in C.objects(k))
    rep["boss_door_rooms"] = sorted(NAME(k) for k in C.rooms if "boss door" in C.objects(k))
    floods = {}
    for name, st in starts.items():
        floods[name] = C.flood(st)
    for name, st in starts.items():
        prev = floods[name]
        rooms = sorted({n[0] for n in prev})
        # which nodes can get back to the start room (any entry)? forward flood from each reached node is costly:
        # use the reverse graph of the reached nodes.
        rev = {}
        for n, pv in prev.items():
            key, entry = n
            for di in C.reach(key, entry):
                nb = C.back_door(key, C.doors(key)[di])
                if nb is not None:
                    rev.setdefault(nb, set()).add(n)
        # leaving through the start end = reaching the start door from some node of the start room
        sroom, sdoor = st
        goal = {n for n in prev if n[0] == sroom and sdoor in C.reach(*n)}
        back, q = set(goal), deque(goal)
        while q:
            n = q.popleft()
            for p in rev.get(n, ()):
                if p not in back:
                    back.add(p); q.append(p)
        traps = sorted({NAME(n[0]) for n in prev if n not in back} - {NAME(n[0]) for n in back})
        sv = {}
        for n in prev:
            if n[0] in saves:
                p = C.path(prev, n)
                if NAME(n[0]) not in sv or len(p) < len(sv[NAME(n[0])]["path"]):
                    sv[NAME(n[0])] = {"doors": len(p), "path": p, "can_return": n in back}
        ends_out = []
        for n in prev:
            if n[0] in trans:
                for side, di in trans[n[0]].items():
                    if di in C.reach(*n):
                        nm = "bound-%s-%s" % (NAME(n[0]), side)
                        if nm not in ends_out:
                            ends_out.append(nm)
        objs = {}
        for k in rooms:
            o = {a: b for a, b in C.objects(k).items() if a not in ("enemies",)}
            if o:
                objs[NAME(k)] = o
        rep["starts"][name] = {
            "rooms": [NAME(k) for k in rooms], "room_count": len(rooms),
            "by_area": {aria_bounds.SECTORS[s]: sum(1 for k in rooms if k[0] == s) for s in sorted({k[0] for k in rooms})},
            "saves": dict(sorted(sv.items(), key=lambda kv: kv[1]["doors"])),
            "before_boss_doors": sorted({NAME(n[0]) for n in C.flood(st, True)}),
            "exits_reached": sorted(ends_out), "leave_by_same_end": bool(goal),
            "trap_rooms": traps, "objects": objs,
        }
        nearest = next(iter(rep["starts"][name]["saves"].items()), None)
        nb = rep["starts"][name]["before_boss_doors"]
        rep["starts"][name]["before_boss_saves"] = [r for r in nb if r in rep["save_rooms"]]
        rep["starts"][name]["before_boss_ends"] = [r for r in nb if tuple(int(v) for v in r.split("-")) in trans]
        print("   before a boss door: %d rooms, saves %s, transition rooms %s" % (
            len(nb), rep["starts"][name]["before_boss_saves"], rep["starts"][name]["before_boss_ends"]))
        print("%-22s rooms %3d  saves %-28s nearest %-18s ends %2d traps %2d" % (
            name, len(rooms), ",".join(list(rep["starts"][name]["saves"])[:4]),
            "%s (%d doors)" % (nearest[0], nearest[1]["doors"]) if nearest else "-", len(ends_out), len(traps)))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        json.dump(rep, f, indent=1)
    print("save rooms", rep["save_rooms"])
    print("warp rooms", rep["warp_rooms"])
    print("boss door rooms", rep["boss_door_rooms"])
    print("wrote", os.path.relpath(out, ROOT))


if __name__ == "__main__":
    main(sys.argv)
