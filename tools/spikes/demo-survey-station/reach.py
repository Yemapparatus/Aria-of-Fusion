#!/usr/bin/env python3
"""Station survey, the model half (docs/design/m4-survey-station.md): which rooms, save rooms and boundary ends a hero
reaches from each candidate arrival, on a whole-station door graph.

    python3 tools/spikes/demo-survey-station/reach.py [OUT.json]     (default build/demo-survey-station/reach.json)

Reads the user's vanilla Fusion ROM through tools/spikes/hero-gates/fusion_gates.py (room clip grids, the block-grid
walk) and tools/fusion_doors.py (door lists). Prints and writes room numbers, door numbers, names and counts only,
never ROM bytes. A MODEL: a lower bound on what a room asks (port-hero-gates.md), INFERRED everywhere. It knows nothing
of enemies, event-locked hatches, cutscenes, water, heat or what MARS's base patch changes in a room.

Kits (hatch level = the highest security level the kit opens; 4 = every colour, as on mars-demo):
  soma        jump 3 blocks (54 px measured from src/soma/soma.c: vy0 4.95 px/f, g 0.227), no ball: a one-block gap
              only from the ground (slide), never climbing in it; shot blocks stay solid (his swing on them: not known)
  soma-shot   the same with shot blocks broken
  samus-all   fusion_gates' "all" kit (the mars-demo seed's Samus)
  samus-none  fusion_gates' "none" kit: jump 4, no Morph Ball (a vanilla new game's Samus)
Elevators inside an area: a room with elevator clip joins its elevator doors (two or more blocks wide) to the platform.
"""
import json
import os
import struct
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "hero-gates"))
import fusion_doors  # noqa: E402
import fusion_gates as G  # noqa: E402
import verify_roms  # noqa: E402

SPRITESETS = 0x0879ADD8           # sSpritesetPointers (tools/spikes/soma-combat/fusion_damage.py)
PADS = {"PSPRITE_SAVE_PAD": "save", "PSPRITE_NAVIGATION_PAD": "navigation", "PSPRITE_ENERGY_RECHARGE_PAD": "recharge",
        "PSPRITE_AMMO_RECHARGE_PAD": "recharge", "PSPRITE_ENERGY_AMMO_RECHARGE_PAD": "recharge",
        "PSPRITE_DATA_PAD": "data", "PSPRITE_SECURITY_PAD": "security"}
LEVEL = {"hatch_gray": 0, "hatch_white": 0, "hatch_blue_L1": 1, "hatch_green_L2": 2, "hatch_yellow_L3": 3,
         "hatch_red_L4": 4}
KITS = {
    "soma": dict(J=3, morph=False, slide=True, shot=False),
    "soma-shot": dict(J=3, morph=False, slide=True, shot=True),
    "samus-all": dict(G.KITS["all"], shot=True),
    "samus-none": dict(G.KITS["none"], shot=True),
}


def passable(rm, kit):
    w, h, g = rm["w"], rm["h"], rm["grid"]
    br = {"shot": kit.get("shot"), "bomb": kit.get("bomb"), "bomb_chain": kit.get("bomb"),
          "missile": kit.get("missile"), "pbomb": kit.get("pbomb"), "speed": kit.get("speed"),
          "screw": kit.get("screw")}
    return [[(G.solid_kind(g[y * w + x]) == "air" or bool(br.get(G.solid_kind(g[y * w + x])))) for x in range(w)]
            for y in range(h)]


def walk(rm, kit, starts):
    """fusion_gates.walk with one more rule for Soma: with "slide" a one-block-high state is entered only on the
    ground and never rises (a slide or a crouch), instead of Samus's ball."""
    w, h = rm["w"], rm["h"]
    free = passable(rm, kit)
    J, slide, morph = kit["J"], kit.get("slide"), kit.get("morph")
    low = morph or slide

    def f(x, y):
        return 0 <= x < w and 0 <= y < h and free[y][x]

    def fits(x, y, ball):
        return f(x, y) and (ball or f(x, y - 1))

    seen, q, cells = set(), deque(), set()
    for (x, y) in starts:
        for ball in (False, True):
            if fits(x, y, ball) and (not ball or low):
                s = (x, y, ball, J if not ball else 0)
                seen.add(s)
                q.append(s)
    while q:
        x, y, ball, bud = q.popleft()
        cells.add((x, y))
        ground = not f(x, y + 1)
        if ground:
            bud = J if not ball else (0 if slide else (J if kit.get("spring") else (99 if kit.get("bomb") else 0)))
        nxt = [(x - 1, y, ball, bud), (x + 1, y, ball, bud)]
        if bud > 0:
            nxt.append((x, y - 1, ball, bud - 1))
        nxt.append((x, y + 1, ball, 0 if not ground else bud))
        if morph or (slide and (ground or ball)):
            nxt.append((x, y, not ball, bud))
        for s in nxt:
            if s not in seen and fits(s[0], s[1], s[2]) and (not s[2] or low):
                seen.add(s)
                q.append(s)
    return cells


def pads(rom, a, r, names):
    """Pad kinds in a room's three spritesets (default, first event, second event), by sprite id name."""
    e = struct.unpack_from("<I", rom, G.ROOM_PTRS - G.BASE + 4 * a)[0] - G.BASE + 0x3C * r
    out = set()
    for off in (0x24, 0x2C, 0x34):
        p = struct.unpack_from("<I", rom, SPRITESETS - G.BASE + 4 * rom[e + off])[0] - G.BASE
        for i in range(15):
            sid = rom[p + 2 * i]
            if sid == 0:
                break
            k = PADS.get(names.get(sid, ""))
            if k:
                out.add(k)
    return sorted(out)


def build(rom):
    names = G.enum_names(os.path.join(ROOT, "ref", "mf", "include", "constants", "sprite.h"), "PrimarySpriteId")
    doors = {a: fusion_doors.doors(rom, a) for a in range(7)}
    rooms = {(a, r): G.room(rom, a, r) for a in range(7) for r in range(G.ROOMS[a])}
    conn = {(sa, sd): da for sa, sd, da in G.connections(rom)}
    info = {}
    for (a, r), rm in rooms.items():
        info["%d/%d" % (a, r)] = {"pads": pads(rom, a, r, names), "effect": rm["effect_name"],
                                  "size": [rm["w"], rm["h"]]}
    # hatch level of each door: the hatch clip in or beside its trigger box
    for a in range(7):
        for d in doors[a]:
            rm = rooms.get((a, d["room"]))
            lv, col = -1, None
            if rm:
                for (x, y) in G.door_cells(d, rm):
                    if 0 <= y < rm["h"]:
                        g = G.gate_of(rm["grid"][y * rm["w"] + x])
                        if g in LEVEL and LEVEL[g] >= lv:
                            lv, col = LEVEL[g], g
            d["level"], d["hatch"] = lv, col
            d["elev"] = d["x"][1] - d["x"][0] + 1 != 1
            d["to_area"] = conn.get((a, d["index"]), a) if d["kind"] == "AREA_CONNECTION" else a
    edges = {}
    for kname, kit in KITS.items():
        E = {}
        for (a, r), rm in rooms.items():
            rd = [d for d in doors[a] if d["room"] == r]
            w = rm["w"]
            plat = {(i % w, i // w - 1) for i, v in enumerate(rm["grid"]) if G.gate_of(v) == "elevator"}
            plat |= {(x, y - 1) for (x, y) in plat} | {(x, y + 1) for (x, y) in plat}
            for d in rd:
                st = G.door_cells(d, rm)
                if d["elev"] and plat:
                    st = st | plat
                cells = walk(rm, kit, st)
                on_plat = bool(cells & plat)
                E[(a, d["index"])] = [o["index"] for o in rd if o is not d and (
                    G.door_cells(o, rm) & cells or (o["elev"] and on_plat))]
        edges[kname] = E
    return doors, rooms, info, edges


def reach(doors, edges, start, hatch_level):
    """BFS over (area, door) = "just came into the room through this door". Returns per state the hop count and the
    state before it; leaving through a door needs its hatch level."""
    dist, prev, q = {start: 0}, {}, deque([start])
    ends = {}
    while q:
        a, di = q.popleft()
        for oi in [di] + list(edges.get((a, di), ())):      # the door he came in by is always a way out
            o = doors[a][oi]
            if o["level"] > hatch_level:
                continue
            if o["kind"] == "AREA_CONNECTION":
                ends.setdefault((a, oi), dist[(a, di)])
            na = o["to_area"]
            if na > 6 or o["dst_door"] >= len(doors[na]):
                continue
            n = (na, o["dst_door"])
            if n not in dist:
                dist[n] = dist[(a, di)] + 1
                prev[n] = (a, di)
                q.append(n)
    return dist, prev, ends


def path(prev, doors, s):
    out = []
    while s in prev:
        out.append("%d/%d" % (s[0], doors[s[0]][s[1]]["room"]))
        s = prev[s]
    out.append("%d/%d" % (s[0], doors[s[0]][s[1]]["room"]))
    return out[::-1]


def main(argv):
    out = argv[1] if len(argv) > 1 else os.path.join(ROOT, "build", "demo-survey-station", "reach.json")
    rom = verify_roms.verified_rom("fusion")
    doors, rooms, info, edges = build(rom)
    with open(os.path.join(ROOT, "crossings", "fusion.json"), encoding="utf-8") as f:
        fj = json.load(f)
    endname = {(e["area"], e["door"]): e["name"] for e in fj["exits"]}
    cands = [a for a in fj["arrivals"]]
    cases = [("soma", 4, "soma on mars-demo"), ("soma-shot", 4, "soma on mars-demo, shot blocks broken"),
             ("soma", 0, "soma on vanilla"), ("samus-all", 4, "samus on mars-demo"),
             ("samus-none", 0, "samus on vanilla")]
    rep = {"rooms": info, "candidates": {}}
    for c in cands:
        start = (c["area"], c["door"])
        row = {}
        for kname, lvl, label in cases:
            dist, prev, ends = reach(doors, edges[kname], start, lvl)
            rr = {}
            for s, n in dist.items():
                k = "%d/%d" % (s[0], doors[s[0]][s[1]]["room"])
                if k not in rr or n < rr[k][0]:
                    rr[k] = (n, s)
            near = {}
            for kind in ("save", "navigation", "recharge", "data", "security"):
                best = min(((n, k, s) for k, (n, s) in rr.items() if kind in info[k]["pads"]), default=None)
                if best:
                    near[kind] = {"room": best[1], "doors": best[0], "path": path(prev, doors, best[2])}
            # can the hero get back to the arrival room from every room reached?
            back = set()
            for k, (n, s) in rr.items():
                d2, _, e2 = reach(doors, edges[kname], s, lvl)
                if start in d2 or any(doors[x[0]][x[1]]["room"] == c["room"] and x[0] == c["area"] for x in d2):
                    back.add(k)
            row[label] = {"rooms": sorted(rr, key=lambda k: [int(v) for v in k.split("/")]), "count": len(rr),
                          "nearest": near,
                          "ends": sorted(endname.get(e, "%d/d%d" % e) for e in ends),
                          "no_way_back_from": sorted(set(rr) - back)}
        rep["candidates"][c["name"]] = row
        print("== %s (%d/%d)" % (c["name"], c["area"], c["room"]))
        for label, v in row.items():
            sv = v["nearest"].get("save")
            print("  %-38s rooms %3d  save %-28s ends %s%s" % (
                label, v["count"], ("%s in %d doors" % (sv["room"], sv["doors"])) if sv else "none",
                ",".join(v["ends"]) or "-",
                ("  NO WAY BACK from %d rooms" % len(v["no_way_back_from"])) if v["no_way_back_from"] else ""))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        json.dump(rep, f, indent=1)
    print("wrote", os.path.relpath(out, ROOT))


if __name__ == "__main__":
    main(sys.argv)
