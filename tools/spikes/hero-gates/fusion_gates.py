#!/usr/bin/env python3
"""Hero gates on the station (docs/design/port-hero-gates.md): what Fusion's rooms ask of a hero, read by script.

    python3 tools/spikes/hero-gates/fusion_gates.py [OUT.json]     (default build/hero-gates/fusion_gates.json)

Reads the user's vanilla Fusion ROM (checked by verify_roms). Prints and writes counts, coordinates and names only,
never ROM bytes.

Formats: metroidret/mf (MIT, read-only clone in ref/mf). Room entry 0x3C bytes (include/structs/room.h), clipdata
blob = width, height, then RoomRleDecompress type 1 (src/room.c: two passes, low byte then high byte of each u16).
Clip value names are parsed at run time from ref/mf/include/constants/clipdata.h (enum Clipdata), so nothing of
the decomp is copied here. Room effect (hazard) names from ref/mf/include/constants/room.h.

Per room: block counts per gate kind, one-block-high passages (morph tunnels, INFERRED by shape), hatch colours,
hazard effect. Per boundary end (every AREA_CONNECTION door of areas 0-6): a block-grid reachability walk inside the
end's room, from the end's door to the room's other doors, for several kits. The walk model is coarse on purpose
(see MODEL below): it answers "which abilities does this room ask for", not "is this route frame-perfect".
"""
import json
import os
import re
import struct
import sys
from collections import Counter, deque

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import fusion_doors  # noqa: E402
import verify_roms  # noqa: E402

BASE = 0x08000000
ROOM_PTRS = 0x0879B8BC                       # sAreaRoomEntryPointers (tools/spikes/world-interleave/connectors.py)
AREA_CONNECTIONS = 0x083C8B90                # tools/fusion_bounds.py
ROOMS = [87, 54, 61, 39, 48, 52, 41]         # report 01; connectors.py checks them by table spacing
AREA = ["Main Deck", "Sector 1 SRX", "Sector 2 TRO", "Sector 3 PYR", "Sector 4 AQA", "Sector 5 ARC", "Sector 6 NOC"]
TAG = ["md", "s1", "s2", "s3", "s4", "s5", "s6"]


def enum_names(path, enum):
    """Values of a MAKE_ENUM/enum in a decomp header, by counting members (explicit '= N' honoured)."""
    txt = open(path, encoding="utf-8").read()
    m = re.search(r"(?:MAKE_ENUM\(u16, %s\)|enum %s)\s*\{(.*?)\};" % (enum, enum), txt, re.S)
    out, v = {}, 0
    for line in m.group(1).split("\n"):
        line = line.split("//")[0].strip().rstrip(",")
        if not line or line.startswith("CLIP_BEHAVIOR_MAKE"):
            continue
        if "=" in line:
            name, val = [s.strip() for s in line.split("=", 1)]
            byname = {n: k for k, n in out.items()}
            try:
                v = int(val, 0)
            except ValueError:
                if val not in byname:
                    continue
                v = byname[val]
        else:
            name = line
        out[v] = name
        v += 1
    return out


CLIP = enum_names(os.path.join(ROOT, "ref", "mf", "include", "constants", "clipdata.h"), "Clipdata")
EFFECT = enum_names(os.path.join(ROOT, "ref", "mf", "include", "constants", "room.h"), "RoomEffect") \
    if os.path.exists(os.path.join(ROOT, "ref", "mf", "include", "constants", "room.h")) else {}


def gate_of(v):
    """Gate kind of one clip value: None for plain air/solid."""
    n = CLIP.get(v, "UNKNOWN_%02X" % v)
    for key, kind in (("SCREW_ATTACK", "screw"), ("SPEEDBOOST", "speed"), ("POWER_BOMB_BLOCK", "pbomb"),
                      ("BOMB_CHAIN", "bomb_chain"), ("BOMB_BLOCK", "bomb"), ("MISSILE_BLOCK", "missile"),
                      ("SHOT_BLOCK", "shot"), ("CRUMBLE", "crumble"), ("WATER", "water_clip"),
                      ("RUNGS", "ladder"), ("ELEVATOR", "elevator"), ("GRAY_DOOR", "hatch_gray"),
                      ("WHITE_DOOR", "hatch_white"), ("BLUE_DOOR", "hatch_blue_L1"),
                      ("GREEN_DOOR", "hatch_green_L2"), ("YELLOW_DOOR", "hatch_yellow_L3"),
                      ("RED_DOOR", "hatch_red_L4"), ("TANK", "tank")):
        if key in n:
            return kind
    return None


def solid_kind(v):
    """'solid', 'air', or a breakable gate kind (solid until the kit breaks it)."""
    n = CLIP.get(v)
    if n is None:
        return "solid"                        # values past the enum: none expected (counted separately)
    g = gate_of(v)
    if g in ("screw", "speed", "pbomb", "bomb", "bomb_chain", "missile", "shot"):
        return g
    if g and g.startswith("hatch"):
        return "air"                          # a hatch is opened, not climbed; colour is reported separately
    if "SOLID" in n and "UNUSED" not in n or "SLOPE" in n and "CEILING" not in n or n in (
            "CLIPDATA_PASS_THROUGH_BOTTOM",):
        return "solid"
    if "CEILING_SLOPE" in n or "UNUSED_SOLID" in n:
        return "solid"
    return "air"


def rle1(rom, o, n):
    """RoomRleDecompress(type 1) into n u16 values (mf src/room.c)."""
    out = bytearray(2 * n)
    for p in range(2):
        d = p
        if rom[o] == 1:
            o += 1
            val = rom[o]; o += 1
            while val:
                if val & 0x80:
                    for _ in range(val & 0x7F):
                        if d < len(out):
                            out[d] = rom[o]
                        d += 2
                    o += 1
                else:
                    for _ in range(val):
                        if d < len(out):
                            out[d] = rom[o]
                        d += 2
                        o += 1
                val = rom[o]; o += 1
        else:
            o += 1
            val = (rom[o] << 8) | rom[o + 1]; o += 2
            while val:
                if val & 0x8000:
                    for _ in range(val & 0x7FFF):
                        if d < len(out):
                            out[d] = rom[o]
                        d += 2
                    o += 1
                else:
                    for _ in range(val):
                        if d < len(out):
                            out[d] = rom[o]
                        d += 2
                        o += 1
                val = (rom[o] << 8) | rom[o + 1]; o += 2
    return list(struct.unpack("<%dH" % n, out))


def room(rom, a, r):
    e = struct.unpack_from("<I", rom, ROOM_PTRS - BASE + 4 * a)[0] - BASE + 0x3C * r
    clip = struct.unpack_from("<I", rom, e + 0x14)[0] - BASE
    w, h = rom[clip], rom[clip + 1]
    effect = rom[e + 0x37]
    return {"w": w, "h": h, "grid": rle1(rom, clip + 2, w * h), "effect": effect,
            "effect_name": EFFECT.get(effect, str(effect))}


def tunnels(rm):
    """Horizontal runs (>= 2 blocks) of non-solid cells with solid-or-breakable directly above and below: the
    one-block-high passages that need Morph Ball (Soma: slide or bat). Shape only: INFERRED."""
    w, h, g = rm["w"], rm["h"], rm["grid"]
    sk = [[solid_kind(g[y * w + x]) for x in range(w)] for y in range(h)]
    n = 0
    for y in range(1, h - 1):
        run = 0
        for x in range(w + 1):
            ok = x < w and sk[y][x] == "air" and sk[y - 1][x] != "air" and sk[y + 1][x] != "air"
            if ok:
                run += 1
            else:
                if run >= 2:
                    n += 1
                run = 0
    return n


# MODEL. Grid of 16 px blocks. Upright hero needs 2 free blocks (Samus is about 2.5 tall: generous), ball 1 block.
# Upright: on ground the jump budget resets to J blocks; in the air it may rise while budget lasts, drift sideways,
# fall. Space Jump: unlimited budget. Ball: no jump unless "ballspring" (Hi-Jump in Fusion) or bombs (bomb jump,
# treated as unlimited climb in a one-wide shaft only when bombs are held: generous). A breakable block is air once
# the kit holds what breaks it ("shot" needs nothing: every hero can shoot or swing).
KITS = {
    "none": dict(J=4, morph=False),
    "morph": dict(J=4, morph=True),
    "bombs": dict(J=4, morph=True, bomb=True),
    "missiles": dict(J=4, morph=True, bomb=True, missile=True),
    "hijump": dict(J=6, morph=True, bomb=True, missile=True, spring=True),
    "speed": dict(J=6, morph=True, bomb=True, missile=True, spring=True, speed=True),
    "screw": dict(J=6, morph=True, bomb=True, missile=True, spring=True, speed=True, screw=True),
    "pbombs": dict(J=6, morph=True, bomb=True, missile=True, spring=True, speed=True, screw=True, pbomb=True),
    "all": dict(J=99, morph=True, bomb=True, missile=True, spring=True, speed=True, screw=True, pbomb=True),
}
ABILITIES = ["morph", "bomb", "missile", "spring", "speed", "screw", "pbomb", "space"]


def kit_minus(ab):
    k = dict(KITS["all"])
    if ab == "space":
        k["J"] = 6
    else:
        k[ab] = False
    return k


def passable(rm, kit):
    w, h, g = rm["w"], rm["h"], rm["grid"]
    br = {"shot": True, "bomb": kit.get("bomb"), "bomb_chain": kit.get("bomb"), "missile": kit.get("missile"),
          "pbomb": kit.get("pbomb"), "speed": kit.get("speed"), "screw": kit.get("screw")}
    free = [[False] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            s = solid_kind(g[y * w + x])
            free[y][x] = s == "air" or bool(br.get(s))
    return free


def walk(rm, kit, starts):
    """Set of reachable (x, y) foot cells. State (x, y, ball, budget)."""
    w, h = rm["w"], rm["h"]
    free = passable(rm, kit)
    J = kit["J"]

    def f(x, y):
        return 0 <= x < w and 0 <= y < h and free[y][x]

    def fits(x, y, ball):
        return f(x, y) and (ball or f(x, y - 1))

    seen, q, cells = set(), deque(), set()
    for (x, y) in starts:
        for ball in (False, True):
            if fits(x, y, ball) and (not ball or kit["morph"]):
                s = (x, y, ball, J if not ball else 0)
                seen.add(s); q.append(s)
    while q:
        x, y, ball, bud = q.popleft()
        cells.add((x, y))
        ground = not f(x, y + 1)
        if ground:
            bud = J if not ball else (J if kit.get("spring") else (99 if kit.get("bomb") else 0))
        nxt = []
        for dx in (-1, 1):
            nxt.append((x + dx, y, ball, bud))
        if bud > 0:
            nxt.append((x, y - 1, ball, bud - 1))
        nxt.append((x, y + 1, ball, 0 if not ground else bud))
        if kit["morph"]:
            nxt.append((x, y, not ball, bud))
        for s in nxt:
            if s not in seen and fits(s[0], s[1], s[2]) and (not s[2] or kit["morph"]):
                seen.add(s); q.append(s)
    return cells


def door_cells(d, rm):
    xs = range(max(0, d["x"][0] - 1), min(rm["w"], d["x"][1] + 2))
    ys = range(d["y"][0], d["y"][1] + 1)
    return {(x, y) for x in xs for y in ys}


def connections(rom):
    o, out = AREA_CONNECTIONS - BASE, []
    while rom[o] != 0xFF:
        out.append(tuple(rom[o:o + 3]))
        o += 3
    return out


def main(argv):
    out = argv[1] if len(argv) > 1 else os.path.join(ROOT, "build", "hero-gates", "fusion_gates.json")
    rom = verify_roms.verified_rom("fusion")
    doors = {a: fusion_doors.doors(rom, a) for a in range(7)}
    rooms, per_area, unknown = {}, {}, Counter()
    for a in range(7):
        tot = Counter()
        for r in range(ROOMS[a]):
            rm = room(rom, a, r)
            c = Counter()
            for v in rm["grid"]:
                if v not in CLIP:
                    unknown[v] += 1
                k = gate_of(v)
                if k:
                    c[k] += 1
            c["tunnels"] = tunnels(rm)
            hz = rm["effect_name"]
            rooms[(a, r)] = rm
            rm["counts"] = c
            for k, n in c.items():
                if n:
                    tot["blocks:" + k] += n
                    tot["rooms:" + k] += 1
            if rm["effect"] and rm["effect"] < 7:
                tot["rooms:hazard:" + hz] += 1
            tot["rooms"] += 1
        hatch = Counter(d["kind"] for d in doors[a])
        per_area[AREA[a]] = {"counts": dict(sorted(tot.items())), "door_types": dict(hatch)}

    # boundary ends: every AREA_CONNECTION door in areas 0-6 whose destination area is 0-6
    ends = []
    for sa, sd, da in connections(rom):
        if sa > 6 or da > 6:
            continue
        d = doors[sa][sd]
        rm = rooms[(sa, d["room"])]
        others = [o for o in doors[sa] if o["room"] == d["room"] and o["index"] != sd]
        st = door_cells(d, rm)
        res = {}
        for kname, kit in list(KITS.items()) + [("all-minus-" + ab, kit_minus(ab)) for ab in ABILITIES]:
            cells = walk(rm, kit, st)
            res[kname] = [o["index"] for o in others if door_cells(o, rm) & cells]
        need_any = [ab for ab in ABILITIES if res["all"] and not res["all-minus-" + ab]]
        first = next((k for k in KITS if res[k]), None)
        kind = "elevator" if d["x"][1] - d["x"][0] + 1 != 1 else ("tube" if d["y"][1] - d["y"][0] >= 1 else "passage")
        # one room further: through every other door of the end's room (the gates of tubes and elevators sit in
        # the room behind them, as m1-mars-base.md 19.3 found for room 20)
        beyond = []
        for o in others:
            if o["kind"] == "AREA_CONNECTION":
                continue
            nd = doors[sa][o["dst_door"]]
            nrm = rooms[(sa, nd["room"])]
            nothers = [x for x in doors[sa] if x["room"] == nd["room"] and x["index"] != nd["index"]]
            nst = door_cells(nd, nrm)
            nres = {}
            for kname, kit in list(KITS.items()) + [("all-minus-" + ab, kit_minus(ab)) for ab in ABILITIES]:
                cells = walk(nrm, kit, nst)
                nres[kname] = [x["index"] for x in nothers if door_cells(x, nrm) & cells]
            beyond.append({"via_door": o["index"], "room": nd["room"], "enter_door": nd["index"],
                           "room_size": [nrm["w"], nrm["h"]], "effect": nrm["effect_name"],
                           "room_gates": {k: v for k, v in nrm["counts"].items() if v},
                           "first_kit_out": next((k for k in KITS if nres[k]), None),
                           "needed_for_any_exit": [ab for ab in ABILITIES
                                                   if nres["all"] and not nres["all-minus-" + ab]],
                           "exits_with_nothing": nres["none"], "exits_with_all": nres["all"]})
        ends.append({"beyond": beyond, "area": sa, "area_name": AREA[sa], "door": sd, "room": d["room"], "to_area": da, "kind": kind,
                     "room_size": [rm["w"], rm["h"]], "effect": rm["effect_name"],
                     "room_gates": {k: v for k, v in rm["counts"].items() if v},
                     "other_doors": [o["index"] for o in others], "reach_by_kit": res,
                     "first_kit_out": first, "needed_for_any_exit": need_any})
    # every room: door-to-door requirements (the start of a logic graph). For each door, the first cumulative kit
    # that reaches each other door of the same room, and the abilities without which "all" no longer reaches it.
    graph = []
    for (a, r), rm in sorted(rooms.items()):
        rd = [d for d in doors[a] if d["room"] == r]
        for d in rd:
            reach = {}
            for kname, kit in list(KITS.items()) + [("all-minus-" + ab, kit_minus(ab)) for ab in ABILITIES]:
                cells = walk(rm, kit, door_cells(d, rm))
                reach[kname] = {o["index"] for o in rd if o is not d and door_cells(o, rm) & cells}
            for o in rd:
                if o is d:
                    continue
                first = next((k for k in KITS if o["index"] in reach[k]), None)
                need = [ab for ab in ABILITIES if first and o["index"] not in reach["all-minus-" + ab]]
                graph.append({"area": a, "room": r, "from": d["index"], "to": o["index"], "first_kit": first,
                              "needs": need})
    with open(os.path.join(os.path.dirname(out), "fusion_door_graph.json"), "w") as f:
        json.dump(graph, f, indent=0)
    gc = Counter((g["first_kit"] or "unreached") for g in graph)
    nc = Counter(ab for g in graph for ab in g["needs"])
    print("door-to-door edges:", len(graph), "by first kit:", dict(gc), "edges needing:", dict(nc))
    rep = {"rom": "AMTE", "clip_values_not_in_enum": {str(k): v for k, v in unknown.items()},
           "per_area": per_area, "ends": ends,
           "model": "block grid, upright 2 blocks, ball 1, jump 4 (Hi-Jump 6, Space Jump unlimited); see script"}
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as f:
        json.dump(rep, f, indent=1)
    for a, v in per_area.items():
        c = v["counts"]
        print("%-14s rooms %2d  " % (a, c["rooms"]) + " ".join(
            "%s=%d/%d" % (k[6:], c[k], c.get("blocks:" + k[6:], 0)) for k in c if k.startswith("rooms:")))
        print("   doors", v["door_types"])
    print("ends:", len(ends))
    for e in ends:
        print("%s d%-3d r%-2d ->%s %-8s %-22s first:%-8s needs:%s  gates:%s" % (
            TAG[e["area"]], e["door"], e["room"], TAG[e["to_area"]], e["kind"], e["effect"][:22], e["first_kit_out"],
            ",".join(e["needed_for_any_exit"]) or "-", e["room_gates"]))
        for b in e["beyond"]:
            print("      beyond r%-2d %-12s first:%-8s needs:%-14s gates:%s" % (
                b["room"], b["effect"][7:19], b["first_kit_out"], ",".join(b["needed_for_any_exit"]) or "-",
                b["room_gates"]))
    print("unknown clip values:", dict(unknown))
    print("wrote", os.path.relpath(out, ROOT))


if __name__ == "__main__":
    main(sys.argv)
