#!/usr/bin/env python3
"""mars-bounds spike: what MARS does to Fusion's 17 sector boundaries (docs/design/port-mars-bounds.md).

    python3 tools/spikes/mars-bounds/bounds.py [ROM ...]

Default ROMs (label=path): vanilla (the verified user ROM), mars (build/mars-bounds/mars.gba), mars-demo
(build/mars-bounds/mars-demo.gba), mars-shuffle (build/mars-bounds/mars-shuffle.gba, built from shuffle-seed.json).
Writes build/mars-bounds/bounds.json and prints a summary. Numbers, names and hashes only, never ROM bytes.

What it reads (vanilla GBA addresses; MARS keeps these pointer tables in place):
  sAreaDoorPointers 0x0879B894: per area, 12-byte door records (type, srcRoom, xStart, xEnd, yStart, yEnd,
      dstDoor, xExit, yExit), ending at type 0.
  sAreaRoomEntryPointers 0x0879B8BC: per area, 0x3C-byte room entries; +0x14 is the clipdata pointer.
  sAreaConnections: 3-byte records (srcArea, srcDoor, dstArea) ending at srcArea 0xFF. Vanilla 0x083C8B90; the
      code that reads it loads its address from a literal at 0x0806945C, which MARS's patcher repoints when it
      shuffles elevators. This script follows that literal.
  Clipdata: width, height, then two RLE passes (low bytes, high bytes); the block values are mf's Clipdata enum
      (ref/mf/include/constants/clipdata.h), parsed from the header at run time.
"""
import hashlib
import json
import os
import re
import struct
import sys
from collections import deque

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import verify_roms  # noqa: E402

B = 0x08000000
DOORS = 0x0879B894
ROOMS = 0x0879B8BC
CONN_LITERAL = 0x0806945C
AREAS = ["Main Deck", "Sector 1 (SRX)", "Sector 2 (TRO)", "Sector 3 (PYR)", "Sector 4 (AQA)", "Sector 5 (ARC)",
         "Sector 6 (NOC)"]
OUT = os.path.join(ROOT, "build", "mars-bounds")

# MARS's patcher tables (ref/mars-patcher-py src/mars_patcher/mf/connections.py), as (area, door) facts.
MARS_SHORTCUT_LEFT = [0x6B, 0x7F, 0x59, 0x6C, 0x02, 0x51]   # sector 1..6
MARS_SHORTCUT_RIGHT = [0x68, 0x82, 0x56, 0x6A, 0x53, 0x54]
MARS_ELEVATOR_DOORS = {(0, 0x1A), (0, 0x43), (0, 0x44), (0, 0x45), (0, 0x46), (0, 0x47), (0, 0x48), (0, 0x5E),
                       (0, 0xB2), (1, 0x41), (0, 0x19), (0, 0x32), (0, 0x9A), (0, 0xB1), (1, 0), (2, 0), (3, 0),
                       (4, 0), (5, 0), (6, 0)}


def clip_names():
    """Parse mf's Clipdata enum into {value: name}."""
    path = os.path.join(ROOT, "ref", "mf", "include", "constants", "clipdata.h")
    src = open(path, encoding="utf-8").read()
    body = src[src.index("MAKE_ENUM(u16, Clipdata)"):]
    body = body[body.index("{") + 1:body.index("};")]
    names, v = {}, -1
    for tok in body.split(","):
        tok = re.sub(r"//.*", "", tok).strip()
        if not tok:
            continue
        if "=" in tok:
            n, val = [s.strip() for s in tok.split("=")]
            v = int(val, 0)
        else:
            n, v = tok, v + 1
        if n.startswith("CLIPDATA_") and n != "CLIPDATA_COUNT":
            names[v] = n[len("CLIPDATA_"):]
    return names


CLIP = clip_names()


def category(v):
    """Coarse class of a clip value for Samus: air, solid, slope, hatch-L<n>, or the item that clears it."""
    n = CLIP.get(v, "UNKNOWN_%02X" % v)
    if v in (0x30, 0x31, 0x32, 0x33, 0x34, 0x35):
        return "hatch-L0"
    if 0x36 <= v <= 0x3B:
        return "hatch-L1"
    if 0x40 <= v <= 0x45:
        return "hatch-L2"
    if 0x46 <= v <= 0x4B:
        return "hatch-L3"
    if v in (0x3C, 0x3D, 0x3E, 0x4C, 0x4D, 0x4E):
        return "hatch-L4"
    if v == 0x3F:
        return "hatch-gray"
    if n.startswith("UNKNOWN"):
        return "unknown"
    if "SLOPE" in n:
        return "slope"
    if n in ("SOLID", "UNUSED_SOLID_1E", "UNUSED_SOLID_1F", "WET_GROUND", "DUSTY_GROUND", "BUBBLY_GROUND",
             "VERY_DUSTY_GROUND"):
        return "solid"
    if "SHOT_BLOCK" in n:
        return "beam"
    if "MISSILE_BLOCK" in n:
        return "missile"
    if "POWER_BOMB_BLOCK" in n:
        return "power-bomb"
    if "BOMB_BLOCK" in n or "BOMB_CHAIN" in n:
        return "bomb"
    if "SPEEDBOOST" in n:
        return "speed"
    if "SCREW" in n:
        return "screw"
    if n == "CRUMBLE":
        return "crumble"
    return "air"   # air, pass-through, transitions, ladders, water, tanks, stop-enemy, unused air


def rle(rom, o):
    passes = bytearray()
    half = None
    for p in range(2):
        if p == 1:
            half = len(passes)
        nb = rom[o]
        o += 1
        while True:
            amt = rom[o] if nb == 1 else (rom[o] << 8) | rom[o + 1]
            o += nb
            top = 0x80 if nb == 1 else 0x8000
            if amt == 0:
                break
            if amt & top:
                passes += bytes([rom[o]]) * (amt & (top - 1))
                o += 1
            else:
                passes += rom[o:o + amt]
                o += amt
    return [passes[i] | passes[half + i] << 8 for i in range(half)]


def ptr(rom, a):
    return struct.unpack_from("<I", rom, a - B)[0]


def doors(rom, area):
    t = ptr(rom, DOORS + 4 * area)
    out, i = [], 0
    while rom[t - B + 12 * i] != 0:
        o = t - B + 12 * i
        rec = list(rom[o:o + 7]) + list(struct.unpack_from("<bb", rom, o + 7))
        out.append(rec)
        i += 1
    return out


def room_entry(rom, area, room):
    a = ptr(rom, ROOMS + 4 * area) + 0x3C * room
    return a


def clip(rom, area, room):
    a = ptr(rom, room_entry(rom, area, room) + 0x14)
    w, h = rom[a - B], rom[a - B + 1]
    return w, h, rle(rom, a - B + 2), a


def conns(rom):
    a = ptr(rom, CONN_LITERAL) - B
    out, i = [], 0
    while rom[a + 3 * i] != 0xFF and i < 64:
        out.append(tuple(rom[a + 3 * i:a + 3 * i + 3]))
        i += 1
    term = rom[a + 3 * i] == 0xFF
    return a + B, out, term


PASS = {"air", "slope", "beam", "crumble", "hatch-L0"}
ITEM_SETS = [("none", set()), ("bomb", {"bomb"}), ("missile", {"missile"}), ("bomb+missile", {"bomb", "missile"}),
             ("power-bomb", {"power-bomb", "bomb"}), ("screw", {"screw"}), ("speed", {"speed"}),
             ("all", {"bomb", "missile", "power-bomb", "screw", "speed", "hatch-L1", "hatch-L2", "hatch-L3",
                      "hatch-L4"})]


def reach(w, h, cats, start, goal_cells, extra, tall):
    """Gravity-free flood fill: an UPPER bound on passability. tall=True needs two open cells stacked (standing
    Samus); tall=False is one cell (Morph Ball)."""
    ok = PASS | extra

    def free(x, y):
        if not (0 <= x < w and 0 <= y < h):
            return False
        if cats[y * w + x] not in ok:
            return False
        if tall:
            return (y > 0 and cats[(y - 1) * w + x] in ok) or (y + 1 < h and cats[(y + 1) * w + x] in ok)
        return True

    seen = set()
    q = deque(c for c in start if free(*c))
    seen.update(q)
    while q:
        x, y = q.popleft()
        if (x, y) in goal_cells:
            return True
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (x + dx, y + dy)
            if n not in seen and free(*n):
                seen.add(n)
                q.append(n)
    return False


def box(d, grow=0):
    """A door's trigger box in blocks, grown by `grow` blocks on every side (the trigger itself often sits in the
    room's edge or an elevator shaft cell that is solid in clipdata)."""
    return {(x, y) for x in range(d[2] - grow, d[3] + 1 + grow) for y in range(d[4] - grow, d[5] + 1 + grow)}


def door_dict(i, d):
    return {"index": i, "type": d[0], "room": d[1], "x": [d[2], d[3]], "y": [d[4], d[5]], "dst_door": d[6],
            "exit": [d[7], d[8]]}


def boundaries(vrom):
    """The 17 boundaries from the vanilla area-connection table, each as two ends (area, door)."""
    _, cs, _ = conns(vrom)
    tabs = {a: doors(vrom, a) for a in range(7)}
    seen, out = set(), []
    for sa, sd, da in cs:
        if sa > 6 or da > 6:
            continue
        dd = tabs[sa][sd][6]
        key = tuple(sorted([(sa, sd), (da, dd)]))
        if key in seen:
            continue
        seen.add(key)
        d = tabs[sa][sd]
        w, h = d[3] - d[2] + 1, d[5] - d[4] + 1
        kind = "elevator" if w > h else ("tube" if h > 1 else "passage")
        out.append({"kind": kind, "ends": [list(key[0]), list(key[1])]})
    return out


def room_report(rom, vrom, area, room, bdoor, deep=True):
    w, h, cv, _ = clip(vrom, area, room)
    w2, h2, cm, addr = clip(rom, area, room)
    cats = [category(v) for v in cm]
    diff = []
    if (w, h) == (w2, h2):
        for i, (a, b) in enumerate(zip(cv, cm)):
            if a != b:
                diff.append({"x": i % w, "y": i // w, "vanilla": CLIP.get(a, hex(a)), "now": CLIP.get(b, hex(b))})
    special = {}
    for i, c in enumerate(cats):
        if c not in ("air", "solid", "slope"):
            special.setdefault(c, []).append([i % w2, i // w2])
    td = doors(rom, area)
    start = box(td[bdoor], 2)
    others = [(i, d) for i, d in enumerate(td) if d[1] == room and i != bdoor]
    paths = []
    for i, d in others:
        res = {"door": i, "type": d[0] & 0xF}
        for tall in (True, False):
            need = None
            for name, s in ITEM_SETS:
                if reach(w2, h2, cats, start, box(d, 2), s, tall):
                    need = name
                    break
            res["stand" if tall else "morph"] = need or "unreachable"
        if deep and d[0] & 0xF != 1 and d[6] < len(td):
            nd = td[d[6]]
            res["next_room"] = room_report(rom, vrom, area, nd[1], d[6], deep=False)
            res["next_room"]["arrival_door"] = d[6]
        paths.append(res)
    ent = room_entry(rom, area, room)
    vent = room_entry(vrom, area, room)
    return {"area": area, "room": room, "size": [w2, h2], "size_changed": (w, h) != (w2, h2),
            "clip_ptr_moved": addr != ptr(vrom, vent + 0x14), "clip_changed_blocks": len(diff),
            "clip_changes": diff[:40],
            "entry_fields_changed": [o for o in range(0, 0x3C, 4) if rom[ent - B + o:ent - B + o + 4]
                                     != vrom[vent - B + o:vent - B + o + 4]],
            "bg1_ptr_moved": ptr(rom, ent + 0xC) != ptr(vrom, vent + 0xC),
            "bg2_ptr_moved": ptr(rom, ent + 0x10) != ptr(vrom, vent + 0x10),
            "special_blocks": {k: len(v) for k, v in special.items()},
            "special_cells": {k: v[:12] for k, v in special.items()},
            "from_boundary_door_to": paths}


def main(argv):
    vrom = verify_roms.verified_rom("fusion")
    roms = [("vanilla", None)]
    if argv:
        roms += [tuple(a.split("=", 1)) for a in argv]
    else:
        for lab in ("mars", "mars-demo", "mars-shuffle"):
            p = os.path.join(OUT, lab + ".gba")
            if os.path.isfile(p):
                roms.append((lab, p))
    bnds = boundaries(vrom)
    bdoors = {tuple(e) for b in bnds for e in b["ends"]}
    report = {"clip_enum_source": "ref/mf/include/constants/clipdata.h", "roms": {}, "boundaries": []}
    data = {}
    for lab, p in roms:
        r = vrom if p is None else open(p, "rb").read()
        data[lab] = r
        a, cs, term = conns(r)
        report["roms"][lab] = {"sha1": hashlib.sha1(r).hexdigest(), "area_conn_table": hex(a),
                               "area_conn_count": len(cs), "terminated": term,
                               "door_table_ptrs": [hex(ptr(r, DOORS + 4 * k)) for k in range(7)],
                               "variable_connections_on_boundary_doors": [
                                   list(r[0x083C8C68 - B + 4 * i:0x083C8C68 - B + 4 * i + 4]) for i in range(0x3C)
                                   if (r[0x083C8C68 - B + 4 * i], r[0x083C8C68 - B + 4 * i + 1]) in bdoors
                                   or (r[0x083C8C68 - B + 4 * i], r[0x083C8C68 - B + 4 * i + 3]) in bdoors]}
    for b in bnds:
        rec = {"kind": b["kind"], "ends": []}
        for area, door in b["ends"]:
            vd = doors(vrom, area)[door]
            end = {"area": area, "area_name": AREAS[area], "door": door, "room": vd[1],
                   "mars_list": ("elevator" if (area, door) in MARS_ELEVATOR_DOORS else
                                 "shortcut-left" if area and MARS_SHORTCUT_LEFT[area - 1] == door else
                                 "shortcut-right" if area and MARS_SHORTCUT_RIGHT[area - 1] == door else "none"),
                   "per_rom": {}}
            for lab, r in data.items():
                td = doors(r, area)
                _, cs, _ = conns(r)
                conn = [c[2] for c in cs if c[0] == area and c[1] == door]
                d = td[door]
                rr = room_report(r, vrom, area, d[1], door)
                end["per_rom"][lab] = {"door": door_dict(door, d), "door_changed": d != vd,
                                       "conn_dst_area": conn, "room": rr}
            rec["ends"].append(end)
        report["boundaries"].append(rec)
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "bounds.json"), "w") as f:
        json.dump(report, f, indent=1)
    # summary
    for lab, info in report["roms"].items():
        print(lab, info["area_conn_table"], "count", info["area_conn_count"], "terminated", info["terminated"],
              "varconn on boundary doors", info["variable_connections_on_boundary_doors"])
    for b in report["boundaries"]:
        print("==", b["kind"], " <-> ".join("%s r%d d%#x[%s]" % (e["area_name"].split(" (")[0], e["room"],
                                                                 e["door"], e["mars_list"]) for e in b["ends"]))
        for e in b["ends"]:
            for lab, x in e["per_rom"].items():
                rr = x["room"]
                print("   %-12s a%d r%-3d door_chg=%-5s dst=%s/%s clipchg=%-3d sp=%s paths=%s" % (
                    lab, e["area"], e["room"], x["door_changed"], x["door"]["dst_door"], x["conn_dst_area"],
                    rr["clip_changed_blocks"], rr["special_blocks"],
                    ";".join("d%d:%s/%s" % (p["door"], p["stand"], p["morph"]) for p in rr["from_boundary_door_to"])))
                for p in rr["from_boundary_door_to"]:
                    n = p.get("next_room")
                    if n:
                        print("      via d%d -> r%d (arrive d%d) clipchg=%d sp=%s paths=%s" % (
                            p["door"], n["room"], n["arrival_door"], n["clip_changed_blocks"], n["special_blocks"],
                            ";".join("d%d:%s/%s" % (q["door"], q["stand"], q["morph"])
                                     for q in n["from_boundary_door_to"])))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
